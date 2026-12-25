"""Audit decoded pixels and select feasible real-image comparisons offline."""

import argparse
import csv
from dataclasses import asdict
from importlib.metadata import version
import json
from pathlib import Path
import platform
from statistics import mean

import numpy as np
from PIL import features

from evidenceguard.benchmark import export_csv
from evidenceguard.container import decode, inspect
from evidenceguard.figures import chart
from evidenceguard.images import load_image
from evidenceguard.policy import violations
from evidenceguard.protocol import METHODS, PROFILES, selections
from evidenceguard.segmentation import Settings, segment
from evidenceguard.trials import digest
from validation.sensitivity import EXTRA
from validation.cfd import CAPS, IDS, QS, REV, pixel_scores

RETENTION = {"retain95": 0.95, "retain99": 0.99}


def retention(truth: np.ndarray, before: np.ndarray, after: np.ndarray) -> dict:
    """Score the same pixel positions, independently for two originally correct classes."""
    result = {}
    for label, pixels in (("crack", truth & before), ("background", ~truth & ~before)):
        n = int(pixels.sum())
        result[label + "_retained"] = float((after[pixels] == truth[pixels]).mean()) if n else None
    return result


def audit(root: Path, image: str, source: dict, extended: bool = False) -> list[dict]:
    path = root / "inputs" / image
    original = path.with_suffix(".jpg")
    mask = path.with_suffix(".png")
    assert digest(original) == source["jpeg_sha256"] and digest(mask) == source["mask_sha256"]
    original_pixels = load_image(original)
    truth = load_image(mask) == 255
    before = segment(original_pixels).pixels
    baseline = pixel_scores(truth, before)
    rows = json.loads((root/image/"rows.json").read_text())
    assert len(rows) == len({r["candidate"] for r in rows}) == 6*len(QS)
    if extended:
        rows.extend(json.loads((root/"extra"/image/"rows.json").read_text()))
        assert len(rows) == len({r["candidate"] for r in rows}) == 6*(len(QS)+len(EXTRA))
    for row in rows:
        file = root/row["path"]
        assert row["image"] == image and row["total_bytes"] == file.stat().st_size
        assert sum(row[k+"_bytes"] for k in ("header", "index", "jpeg", "png")) == row["total_bytes"]
        assert digest(file) == row["sha256"]
        pixels = load_image(file) if row["method"] == "jpeg" else decode(file.read_bytes())
        after = segment(pixels).pixels
        scores = pixel_scores(truth, after)
        assert scores["gt_iou"] == row["annotation_vs_reconstruction_mask_iou"]
        assert scores["fp"] == row["annotation_vs_reconstruction_extra_pixels"]
        assert scores["fn"] == row["annotation_vs_reconstruction_missing_pixels"]
        assert baseline["gt_iou"] == row["annotation_vs_original_mask_iou"]
        assert pixel_scores(before, after)["gt_iou"] == row["mask_iou"]
        record = json.loads(file.with_suffix(".json").read_text())
        details = record["verification"]["comparisons"]
        if (record.get("controls") or {}).get("policy") == "median_repair_v1":
            row["policy"] = "median_repair_v1"
            row["anchor"] = record["controls"]["anchor"]
            row["quality_levels"] = len({entry.quality for entry in inspect(file.read_bytes()).entries})
            row["initial_scale"] = record["history"][0]["decoded_scale"]
            row["final_scale"] = record["history"][-1]["decoded_scale"]
            row["source_scale"] = record["history"][0]["original_scale"]
        for k, limits in PROFILES.items():
            assert row["pass_"+k] == (not violations(details["preservation"], limits))
            row["annotation_pass_"+k] = not violations(details["annotation_vs_reconstruction"], limits)
        row.update(scores, **retention(truth, before, after),
                   gt_iou_change=scores["gt_iou"]-baseline["gt_iou"],
                   source_bytes=int(source["source_bytes"]), pixels_exact=bool(np.array_equal(original_pixels,pixels)))
        for k, limit in RETENTION.items():
            row["pass_"+k] = all(row[c] is not None and row[c] >= limit
                                 for c in ("crack_retained","background_retained"))
    return rows


def match(rows: list[dict]) -> list[dict]:
    points = selections(rows, CAPS)
    by_key = {(r["image"],r["candidate"]): r for r in rows}
    for image in sorted({r["image"] for r in rows}):
        for method in METHODS:
            pool = [r for r in rows if r["image"] == image and r["method"] == method]
            for name in RETENTION:
                eligible = [r for r in pool if r["pass_"+name]]
                winner = min(eligible, key=lambda r:(r["total_bytes"],r["candidate"]), default=None)
                points.append(dict(image=image, method=method, mode="retention", profile=name, cap=None,
                                   eligible=len(eligible), feasible=bool(winner), slack=None,
                                   candidate=winner["candidate"] if winner else None))
    for p in points:
        row = by_key.get((p["image"], p["candidate"]))
        for k in ("total_bytes","source_ratio","psnr_db","ssim","mask_iou","skeleton_dice",
                  "component_f1","gt_iou","gt_dice","gt_precision","gt_recall","gt_iou_change",
                  "crack_retained","background_retained","pass_standard","pass_relaxed",
                  "annotation_pass_standard","annotation_pass_relaxed","pass_retain95","pass_retain99",
                  "pixels_exact","png_tiles","encode_seconds"):
            p[k] = row[k] if row else None
    return points


def aggregate(points: list[dict]) -> list[dict]:
    result = []
    for target in (*CAPS,*PROFILES,*RETENTION):
        group = [p for p in points if (p["profile"] or p["cap"]) == target]
        matched = set.intersection(*[{p["image"] for p in group if p["method"] == method and p["feasible"]}
                                     for method in METHODS])
        for method in METHODS:
            valid = [p for p in group if p["method"] == method and p["feasible"]]
            paired = [p for p in valid if p["image"] in matched]
            item = dict(target=target, method=method, feasible=len(valid), common=len(paired))
            for prefix, values in (("available",valid),("common",paired)):
                for k in ("total_bytes","mask_iou","skeleton_dice","component_f1","gt_iou","gt_recall",
                          "gt_precision","gt_dice","gt_iou_change","crack_retained","background_retained","ssim"):
                    x = [v[k] for v in values if v[k] is not None]
                    item[prefix+"_"+k] = mean(x) if x else None
            result.append(item)
    return result


def report(root: Path, output: Path, extended: bool = False) -> None:
    with (root/"originals.csv").open(newline="") as f:
        originals = list(csv.DictReader(f))
    for r in originals:
        r["included_in_baseline"] = r["image"] != "042"
    index = {r["image"]:r for r in originals}
    assert len(index) == 118
    rows = [row for key in IDS for row in audit(root, key, index[key], extended)]
    write_tables(output, originals, rows, extended, IDS,
                 dict(source="https://github.com/cuilimeng/CrackForest-dataset", revision=REV,
                      license="Non-commercial research only", foreground=[2,4], excluded_baseline=["042"]))


def write_tables(output: Path, originals: list[dict], rows: list[dict], extended: bool,
                 images: tuple[str, ...], provenance: dict) -> None:
    """Export audited trials using the supplied dataset identity and image list."""
    if any("policy" in row for row in rows):
        for row in rows:
            for field in ("policy", "anchor", "quality_levels", "initial_scale", "final_scale", "source_scale"):
                row.setdefault(field, None)
    points = match(rows)
    summary = aggregate(points)
    output.mkdir()
    metadata = dict(**provenance, images=images, qualities=sorted(QS+EXTRA) if extended else QS, sensitivity=extended, caps=CAPS, tile_size=64, margin=8, min_component_iou=0.1,
                    settings=asdict(Settings()), profiles={k:asdict(v) for k,v in PROFILES.items()},
                    retention=RETENTION, python=platform.python_version(), jpeg=features.version("libjpeg_turbo"),
                    packages={p:version(p) for p in ("scipy","numpy","scikit-image","pillow")},
                    code={str(p):digest(p) for d in ("evidenceguard","validation") for p in Path(d).glob("*.py")})
    tables = dict(originals=originals,candidates=rows,selections=points,summary=summary)
    for name, items in tables.items():
        export_csv(output/(name+".csv"), items)
    for mode in ("threshold", "budget"):
        chart(points,mode,output/(mode+".svg"))
    with (output/"results.json").open("x") as f:
        json.dump(dict(metadata=metadata,**tables),f,allow_nan=False,indent=2)
    print("Audited",len(rows),"candidates and",len(points),"selection rows.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--extended", action="store_true")
    args = parser.parse_args()
    report(args.root,args.output,args.extended)
