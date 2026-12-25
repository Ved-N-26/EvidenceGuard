"""Replay frozen streams, change only the final adaptive coding pass, audit and reselect."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from evidenceguard.benchmark import export_csv
from evidenceguard.container import decode, inspect
from evidenceguard.directional import segment_ridges
from evidenceguard.efficiency import compact
from evidenceguard.images import load_image
from evidenceguard.median_repair import residual, scale
from evidenceguard.policy import violations
from evidenceguard.protocol import PROFILES
from evidenceguard.refinement import Controls
from evidenceguard.trials import _metrics, digest
from evidenceguard.verify import verify
from validation import report
from validation.cfd import pixel_scores
from validation.compression_comparison import load, paired, summarize
from validation.repair_comparison import audit_history, winners
from validation.revalidate import Experiment, directional_protocol

SETS = (("cfd-balanced","expanded","cfd-a"), ("cfd-balanced","held-out","cfd-b"),
        ("deepcrack","expanded","deepcrack"))


def check_reduction(old: dict, new: dict) -> None:
    if new["total_bytes"] > old["total_bytes"] or new["png_tiles"] > old["png_tiles"]:
        raise ValueError("Stream grew or added PNG")
    for name in PROFILES:
        if old["pass_"+name] and not new["pass_"+name]:
            raise ValueError("Lost passing profile")


def replay(args: tuple[Path, Path, dict, list[dict]]) -> list[dict]:
    root, out, source, old = args
    key = source["image"]
    src = root/"inputs"/(key+".jpg")
    label = src.with_suffix(".png")
    original, gt = load_image(src), load_image(label) == 255
    before = segment_ridges(original).pixels
    destination = out/"streams"/key
    destination.mkdir()
    prior = {r["candidate"]: r for r in old}
    with directional_protocol(balanced=True):
        rows = report.audit(root, key, source, True)
        cache = {}
        for r in rows:
            ref = prior[r["candidate"]]
            if any(ref[k] != v for k, v in r.items()):
                raise ValueError("Previous measurements differ from audited input")
            r.update(input_sha256=r["sha256"], input_bytes=r["total_bytes"], input_png=r["png_tiles"],
                     entropy_saved=0, probes=0, compact_seconds=0., cached=False)
            if r["method"] != "adaptive":
                continue
            audit_history(root, r)
            path = root/r["path"]
            detail = json.loads(path.with_suffix(".json").read_text())
            controls = Controls(**{k:detail["controls"][k] for k in Controls.__dataclass_fields__})
            limits = PROFILES[r["variant"]]
            if not r["pass_"+r["variant"]]:
                raise ValueError("Expected previously successful adaptive inputs")
            # Same stream and ceiling protect the same set of satisfied limits.
            cache_key = (r["sha256"], controls.ceiling)
            if cache_key not in cache:
                start = perf_counter()
                final, stats = compact(original, path.read_bytes(), controls, limits, Experiment())
                cache[cache_key] = (final, stats, perf_counter()-start)
            else:
                r["cached"] = True
            data, stats, elapsed = cache[cache_key]
            saved = destination/path.name
            with saved.open("xb") as stream:
                stream.write(data)
            if saved.read_bytes() != data:
                raise ValueError("Write mismatch")
            directory = inspect(data)
            check = verify(src, saved, annotation=label, settings=Experiment(), side=64)
            comparisons = check["comparisons"]
            measured = comparisons["preservation"]
            for name, policy in PROFILES.items():
                r["pass_"+name] = not violations(measured, policy)
                r["annotation_pass_"+name] = not violations(comparisons["annotation_vs_reconstruction"],policy)
            for field in ("annotation_vs_original","annotation_vs_reconstruction"):
                r.update({field+"_"+k:v for k,v in _metrics(comparisons[field]).items()})
            pixels = decode(data)
            after = segment_ridges(pixels).pixels
            scores = pixel_scores(gt, after)
            if scores["gt_iou"] != r["annotation_vs_reconstruction_mask_iou"]:
                raise ValueError("Annotation score mismatch")
            r.update(**asdict(directory.accounting), **_metrics(measured), **scores,
                     **report.retention(gt,before,after), gt_iou_change=scores["gt_iou"]-r["annotation_vs_original_mask_iou"],
                     path=saved.relative_to(out).as_posix(), sha256=digest(saved),
                     source_ratio=src.stat().st_size/len(data), raw_ratio=original.nbytes/len(data),
                     compact_seconds=elapsed, verify_seconds=check["elapsed_seconds"],
                     probes=len(stats["probes"]), entropy_saved=stats["entropy_saved"],
                     policy="verified_compaction_v1", quality_levels=len({e.quality for e in directory.entries}),
                     final_scale=scale(residual(pixels)), pixels_exact=bool(np.array_equal(original,pixels)),
                     psnr_db=check["psnr_db"], ssim=check["ssim"])
            for name, threshold in report.RETENTION.items():
                r["pass_"+name] = all(r[k] is not None and r[k]>=threshold for k in
                                      ("crack_retained","background_retained"))
            check_reduction(ref,r)
            saved.with_suffix(".json").write_text(json.dumps(dict(verification=check, compaction=stats),
                                                          allow_nan=False),encoding="utf-8")
    print("Verified",out.name,key,len(rows),flush=True)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("previous",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--workers",type=int,default=4)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable stream audit assertions")
    args.output.mkdir()
    summaries, selected = [], []
    with ProcessPoolExecutor(args.workers) as pool:
        for folder, group, name in SETS:
            root, dest = args.previous/folder, args.output/name
            (dest/"streams").mkdir(parents=True)
            old = load(root/group)
            meta = old["metadata"]
            sources = {r["image"]: r for r in old["originals"]}
            jobs = [(root,dest,sources[key],[r for r in old["candidates"] if r["image"]==key])
                    for key in meta["images"]]
            rows = [r for result in pool.map(replay,jobs) for r in result]
            provenance = {k:meta[k] for k in ("source","revision","license","foreground","excluded_baseline",
                                              "archive_sha256","split","sampling") if k in meta}
            provenance.update(controller="verified_compaction_v1", baseline_root=str(root),
                              timing="encode_seconds is historical. compact_seconds includes probes, reused for cache hits.")
            with directional_protocol(balanced=True):
                report.write_tables(dest/"results",old["originals"],rows,True,tuple(meta["images"]),provenance)
            data = load(dest/"results")
            changes = paired(old,data)
            for row in changes:
                for k in list(row):
                    if k.startswith("directional_"):
                        row["efficient_"+k[12:]] = row.pop(k)
            export_csv(dest/"paired.csv",changes)
            summaries.extend(summarize("previous-"+name,old))
            summaries.extend(summarize("efficient-"+name,data))
            selected.extend(winners(name,data))
    export_csv(args.output/"comparison.csv",summaries)
    export_csv(args.output/"adaptive-winners.csv",selected)


if __name__ == "__main__":
    main()
