"""Summarize only measured DeepCrack outputs, with explicit paired denominators."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from statistics import mean

from PIL import Image

from evidenceguard.protocol import METHODS
from validation.compression_comparison import load


def original_scores(records: list[dict]) -> dict:
    return dict(images=len(records), unique_rgb=len({r["rgb_sha256"] for r in records}),
                empty_predictions=sum(r["gt_precision"] is None for r in records),
                no_overlap=[r["image"] for r in records if not r["tp"]],
                **{k: mean(r[k] or 0 for r in records) for k in
                   ("source_bytes", "gt_iou", "gt_dice", "gt_precision", "gt_recall")})


def compare_sizes(points: list[dict], profile: str, method: str) -> dict:
    def sizes(name: str) -> dict[str, int]:
        return {r["image"]: r["total_bytes"] for r in points
                if r["profile"] == profile and r["method"] == name and r["feasible"]}
    adaptive, other = sizes("adaptive"), sizes(method)
    common = sorted(adaptive.keys() & other.keys())
    return dict(profile=profile, baseline=method, common=len(common),
                smaller=sum(adaptive[i] < other[i] for i in common),
                tied=sum(adaptive[i] == other[i] for i in common),
                adaptive_bytes=mean(adaptive[i] for i in common) if common else None,
                baseline_bytes=mean(other[i] for i in common) if common else None)


def table_matches(root: Path, records: list[dict]) -> dict:
    tables = {}
    for q in range(1, 101):
        stream = BytesIO()
        Image.new("RGB", (8, 8)).save(stream, "JPEG", quality=q)
        with Image.open(stream) as image:
            tables[str(image.quantization)] = str(q)
    matches = Counter()
    for row in records:
        with Image.open(root/"inputs"/(row["image"]+".jpg")) as source:
            matches[tables.get(str(source.quantization), "other")] += 1
    return dict(matches)


def analyze(root: Path) -> dict:
    data = load(root/"expanded")
    records, points, rows = data["originals"], data["selections"], data["candidates"]
    subset = [r for r in records if r["selected"]]
    if len(records) != 237 or len(subset) != 24 or len(rows) != 864 or len(points) != 864:
        raise ValueError("Incomplete DeepCrack validation")
    lookup = {(r["image"], r["candidate"]): r for r in rows}
    if len(lookup) != len(rows) or set(r["image"] for r in subset) != {r["image"] for r in rows}:
        raise ValueError("Duplicate or mismatched cases")
    for point in points:
        if point["feasible"]:
            if point["cap"] and point["total_bytes"] > point["cap"]:
                raise ValueError("Cap exceeded")
            if point["profile"] and not lookup[point["image"],point["candidate"]]["pass_"+point["profile"]]:
                raise ValueError("Unmet profile")
    adaptive = [r for r in rows if r["method"] == "adaptive"]
    chosen = [lookup[p["image"],p["candidate"]] for p in points
              if p["method"] == "adaptive" and p["profile"] == "standard" and p["feasible"]]
    return dict(test=original_scores(records), sample=original_scores(subset),
                quantization_tables=table_matches(root, subset),
                direct_passes={p: sum(r["annotation_pass_"+p] for r in rows) for p in ("standard","relaxed")},
                stop_reasons=dict(Counter(r["stop_reason"] for r in adaptive)),
                adaptive_standard=dict(images=len(chosen), mixed=sum(r["quality_levels"]>1 for r in chosen),
                    exact_pixels=sum(r["pixels_exact"] for r in chosen),
                    exact_masks=sum(r["mask_iou"] == 1 for r in chosen),
                    all_png=sum(r["jpeg_tiles"] == 0 for r in chosen),
                    any_png=sum(r["png_tiles"] > 0 for r in chosen),
                    smaller_than_source=sum(r["source_ratio"] > 1 for r in chosen)),
                pairs=[compare_sizes(points, p, m) for p in ("standard","relaxed","retain95","retain99")
                       for m in METHODS if m != "adaptive"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    folder = parser.parse_args().root
    summary = analyze(folder)
    with (folder/"audit.json").open("x") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
