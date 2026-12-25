"""Measure independent complete streams with the same Phase 4 verifier."""

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from typing import Iterator

from evidenceguard.baselines.jpeg import encode_jpeg
from evidenceguard.baselines.tiled import static_roi, uniform
from evidenceguard.container import inspect
from evidenceguard.directional import RidgeSettings, detect
from evidenceguard.efficiency import refine_efficient
from evidenceguard.images import Pixels, load_image
from evidenceguard.importance import importance
from evidenceguard.policy import violations
from evidenceguard.protocol import PROFILES
from evidenceguard.refinement import Controls, refine
from evidenceguard.segmentation import Settings, segment
from evidenceguard.verify import verify


def digest(path: Path) -> str:
    with path.open("rb") as f:
        from hashlib import file_digest
        return file_digest(f, "sha256").hexdigest()


def _encode(pixels: Pixels, side: int, q: int, method: str, variant: str,
            settings: Settings | RidgeSettings | None = None) -> tuple[bytes, dict]:
    if method == "jpeg":
        return encode_jpeg(pixels, q), {}
    if method == "uniform":
        return uniform(pixels, side, q), {}
    ceiling = max(q, 95)
    roi = min(ceiling, q + 20)
    if method == "static":
        weights = importance(detect(pixels, settings) if settings is not None else segment(pixels), 8)
        return static_roi(pixels, side, weights, q, None if variant == "png" else roi), {}
    if method != "adaptive":
        raise ValueError("Unknown benchmark method")
    controls = Controls(side, q, roi, ceiling=ceiling)
    if isinstance(settings, RidgeSettings):
        return refine_efficient(pixels, controls, PROFILES[variant], settings)
    if settings is not None:
        return refine(pixels, controls, PROFILES[variant], settings)
    return refine(pixels, controls, PROFILES[variant])


def _metrics(comparison: dict) -> dict:
    g, links = comparison["global"], comparison["matching"]
    metrics = dict(mask_iou=g["mask"]["iou"], skeleton_dice=g["skeleton"]["dice"],
                   component_f1=links["f1"], precision=links["precision"], recall=links["recall"],
                   missing_pixels=g["mask"]["missing_pixels"],
                   extra_pixels=g["mask"]["false_positive_pixels"])
    metrics.update({k: len(links[k]) for k in ("pairs", "missing", "false_positives", "splits", "merges")})
    metrics.update({k + "_error": v["absolute"] for k, v in g["errors"].items()})
    return metrics


def measure(source: Path, label: Path | None, folder: Path, qualities: tuple[int, ...],
            side: int, *, settings: Settings | RidgeSettings | None = None) -> Iterator[dict]:
    pixels = load_image(source)
    folder.mkdir()
    variants = (("jpeg", "full"), ("uniform", "grid"), ("static", "jpeg"), ("static", "png"),
                *(("adaptive", name) for name in PROFILES))
    for q in qualities:
        for method, variant in variants:
            name = f"{method}-{variant}-q{q:03}"
            path = folder / (name + (".jpg" if method == "jpeg" else ".egtc"))
            start = perf_counter()
            data, control = _encode(pixels, side, q, method, variant, settings)
            elapsed = perf_counter() - start
            with path.open("xb") as f:
                f.write(data)
            size = path.stat().st_size
            if size != len(data) or digest(path) != sha256(data).hexdigest():
                raise OSError("Saved candidate differs from encoded bytes")
            verification = verify(source, path, annotation=label, side=side,
                                  **({"settings": settings} if settings is not None else {}))
            comparisons = verification["comparisons"]
            measured = comparisons["preservation"]
            failures = {k: violations(measured, v) for k, v in PROFILES.items()}
            if control and (measured != control["verification"] or failures[variant] != control["unmet"]):
                raise ValueError("Independent verification disagrees with controller")
            annotations = {}
            for key in ("annotation_vs_original", "annotation_vs_reconstruction"):
                if key in comparisons:
                    annotations.update({key + "_" + k: v for k, v in _metrics(comparisons[key]).items()})
            counts = (asdict(inspect(data).accounting) if method != "jpeg" else
                      dict(total_bytes=size, header_bytes=0, index_bytes=0, jpeg_bytes=size,
                           png_bytes=0, png_tiles=0, jpeg_tiles=0))
            row = dict(image=folder.name, candidate=name, method=method, variant=variant,
                       quality=q, path=path.relative_to(folder.parent).as_posix(),
                       sha256=sha256(data).hexdigest(), **counts,
                       source_ratio=source.stat().st_size / size, raw_ratio=pixels.nbytes / size,
                       encode_seconds=elapsed, verify_seconds=verification["elapsed_seconds"],
                       psnr_db=verification["psnr_db"], ssim=verification["ssim"],
                       reference="inferred", annotated=label is not None,
                       iterations=control.get("iterations"), stop_reason=control.get("stop_reason"),
                       **_metrics(measured), **annotations,
                       **{"pass_" + k: not reasons for k, reasons in failures.items()})
            if isinstance(settings, RidgeSettings):
                compact = control.get("controls", {}).get("compaction", {})
                row.update(detector="directional", policy=control.get("controls", {}).get("policy"),
                           input_bytes=compact.get("input_bytes"), input_png=compact.get("input_png"),
                           entropy_saved=compact.get("entropy_saved"), probes=len(compact.get("probes", [])))
            detail = dict(verification=verification, failures=failures,
                          history=control.get("history"), controls=control.get("controls"))
            with path.with_suffix(".json").open("x", encoding="utf-8") as stream:
                json.dump(detail, stream, allow_nan=False)
            yield row
