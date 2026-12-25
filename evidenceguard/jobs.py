"""File-backed engine adapter. Only generated identifiers form directory names."""

import json
import logging
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from PIL import Image

from evidenceguard import analyze, benchmark
from evidenceguard.__main__ import run as jpeg
from evidenceguard.baselines.tiled import static_roi, uniform
from evidenceguard.contracts import Adaptive, Analysis, Benchmark, Job, JPEG, Static, Uniform, Verify
from evidenceguard.egtc import reconstruct, summary
from evidenceguard.directional import detect
from evidenceguard.images import load_image
from evidenceguard.importance import importance
from evidenceguard.refine import run as adaptive
from evidenceguard.storage import Catalog
from evidenceguard.trials import digest
from evidenceguard.verify import verify

MAX_UPLOAD = 64 * 1024 * 1024


class TooLarge(ValueError):
    pass


def upload(db: Catalog, stream: BinaryIO, filename: str) -> dict:
    key = uuid4().hex
    path = db.images / key
    with path.open("xb") as out:
        try:
            while chunk := stream.read(1024 * 1024):
                if out.tell() + len(chunk) > MAX_UPLOAD:
                    raise TooLarge("Upload exceeds 64 MiB")
                out.write(chunk)
        except Exception:
            out.close()
            path.unlink(missing_ok=True)
            raise
    try:
        pixels = load_image(path)
        h, w = pixels.shape[:2]
        db.register(dict(id=key, name=Path(filename).name[:255], size=path.stat().st_size,
                         sha256=digest(path), width=w, height=h,
                         mode="L" if pixels.ndim == 2 else "RGB"))
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return db.image(key)


def encoded(db: Catalog, key: str) -> Path:
    record = db.run(key)
    if record["kind"] not in ("jpeg", "uniform", "static", "adaptive"):
        raise ValueError("Expected a compression run")
    if record["status"] != "completed":
        raise ValueError("Reconstruction is not ready")
    return db.artifact(key, "result.jpg" if record["kind"] == "jpeg" else "result.egtc")


def _json(path: Path, data: dict) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, allow_nan=False)


def execute(db: Catalog, key: str, job: Job) -> dict:
    dest = db.runs / key
    if isinstance(job, Benchmark):
        result = benchmark.run(dest, [db.images / i for i in job.image_ids],
                               [db.images / i for i in job.annotation_ids] if job.annotation_ids else None,
                               tuple(job.qualities), tuple(job.caps), job.tile_size, settings=job.settings)
        return dict(candidates=len(result["candidates"]), selections=len(result["selections"]))
    source = db.images / job.image_id
    if isinstance(job, (Analysis, Verify)):
        label = db.images / job.annotation_id if job.annotation_id else None
        if isinstance(job, Analysis):
            analyze.analyze(source, dest, job.settings, job.margin, label)
            features = json.loads((dest / "features.json").read_text(encoding="utf-8"))
            return {k: v for k, v in features["fingerprint"].items() if k != "components"}
        dest.mkdir()
        result = verify(source, encoded(db, job.reconstruction_id), annotation=label,
                        settings=job.settings, min_iou=job.min_iou, side=job.tile_size)
        _json(dest / "verification.json", result)
        return result["comparisons"]["preservation"]["global"]

    output = dest / "result.egtc"
    if isinstance(job, Adaptive):
        report = adaptive(source, dest, job.controls, job.limits, job.settings)
        stats = {k: report[k] for k in ("constraints_met", "stop_reason", "iterations",
                                        "psnr_db", "ssim", "accounting")}
    else:
        dest.mkdir()
        if isinstance(job, JPEG):
            output = dest / "result.jpg"
            stats = jpeg(source, output, job.quality)
        else:
            pixels = load_image(source)
            if isinstance(job, Uniform):
                data = uniform(pixels, job.tile_size, job.quality)
            elif isinstance(job, Static):
                weights = importance(detect(pixels, job.settings), job.margin)
                data = static_roi(pixels, job.tile_size, weights, job.quality, job.roi_quality)
            else:
                raise ValueError("Unsupported operation")
            with output.open("xb") as f:
                f.write(data)
            stats = summary(data)
            if output.stat().st_size != len(data):
                raise OSError("Incorrect container size")
        _json(dest / "report.json", stats)
    preview = dest / "reconstruction.png"
    if isinstance(job, JPEG):
        with preview.open("xb") as f:
            Image.fromarray(load_image(output)).save(f, format="PNG")
    else:
        reconstruct(output, preview)
    return dict(**stats, encoded_bytes=output.stat().st_size, sha256=digest(output))


def process(db: Catalog, key: str, job: Job) -> None:
    db.start(key)
    try:
        db.finish(key, execute(db, key, job))
    except ValueError as exc:
        db.finish(key, error=str(exc))
    except Exception:
        logging.exception("Engine run %s failed", key)
        db.finish(key, error="Processing failed. Check the local service log.")
