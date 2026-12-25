"""Audit the paired directional-controller comparison without changing the selections."""
import argparse
import json
from pathlib import Path
from statistics import mean

from evidenceguard.benchmark import export_csv
from evidenceguard.container import inspect
from evidenceguard.protocol import METHODS
from validation.compression_comparison import load, paired, summarize


def check_controls(previous: dict, current: dict) -> None:
    if previous["metadata"]["settings"] != current["metadata"]["settings"]:
        raise ValueError("Detector changed")
    if previous["originals"] != current["originals"]:
        raise ValueError("Originals or inferred scores changed")
    old = {(r["image"], r["candidate"]): r for r in previous["candidates"]}
    for row in current["candidates"]:
        ref = old[row["image"], row["candidate"]]
        if row["method"] == "adaptive":
            if row["policy"] != "median_repair_v1":
                raise ValueError("Wrong adaptive policy")
        elif any(row[k] != v for k, v in ref.items() if k not in ("encode_seconds", "verify_seconds")):
            raise ValueError(f"Baseline changed: {row['image']} {row['candidate']}")


def audit_history(root: Path, row: dict) -> None:
    path = root/row["path"]
    detail = json.loads(path.with_suffix(".json").read_text())
    history = detail["history"]
    controls = detail["controls"]
    entries = inspect(path.read_bytes()).entries
    plan = [row["quality"]] * len(entries)
    if len(history) != row["iterations"] + 1 or row["iterations"] > controls["max_iterations"]:
        raise ValueError("Iteration bound")
    for i, record in enumerate(history):
        if record["iteration"] != i or (i and not history[i-1]["violations"]):
            raise ValueError("Invalid trajectory")
        for change in record["changes"]:
            idx = change["tile"]
            old, new = plan[idx], change["quality"]
            if old is None or old != change["previous"] or (new is not None and not old < new <= controls["ceiling"]):
                raise ValueError("Non-monotone update")
            plan[idx] = new
    if plan != [e.quality for e in entries] or history[-1]["total_bytes"] != row["total_bytes"]:
        raise ValueError("Final plan or byte count mismatch")
    if history[-1]["violations"] != detail["failures"][row["variant"]]:
        raise ValueError("Independent verification mismatch")


def winners(group: str, data: dict) -> list[dict]:
    candidates = {(r["image"], r["candidate"]): r for r in data["candidates"]}
    out = []
    for point in data["selections"]:
        if not point["feasible"] or point["method"] != "adaptive" or point["mode"] != "threshold":
            continue
        image = point["image"]
        r = candidates[image, point["candidate"]]
        other = {p["method"]: p for p in data["selections"] if p["image"] == image
                 and p["profile"] == point["profile"] and p["feasible"]}
        item = dict(group=group, profile=point["profile"])
        for key in ("image", "candidate", "total_bytes", "iterations", "png_tiles", "quality_levels",
                    "source_scale", "initial_scale", "final_scale", "gt_iou", "mask_iou", "ssim"):
            item[key] = r[key]
        for method in METHODS[:-1]:
            baseline = other.get(method)
            item[method+"_bytes"] = baseline["total_bytes"] if baseline else None
        item["same_as_uniform"] = ("uniform" in other and
            candidates[image, other["uniform"]["candidate"]]["sha256"] == r["sha256"])
        out.append(item)
    return out


def compare(previous: Path, root: Path) -> None:
    summary, selected = [], []
    for group in ("initial", "expanded", "held-out"):
        old, new = load(previous/group), load(root/group)
        check_controls(old, new)
        differences = paired(old, new)
        for row in differences:
            for key in list(row):
                if key.startswith("directional_"):
                    row["balanced_"+key[12:]] = row.pop(key)
        export_csv(root/f"paired-{group}.csv", differences)
        summary.extend(summarize("prior-"+group, old))
        summary.extend(summarize("balanced-"+group, new))
        selected.extend(winners(group, new))
        if group != "initial":
            for r in new["candidates"]:
                if r["method"] == "adaptive":
                    audit_history(root, r)
        print(group, "direct annotation passes",
              [sum(r["annotation_pass_"+p] for r in new["candidates"]) for p in ("standard", "relaxed")])
        for target in ("standard", "relaxed", "retain95", "retain99"):
            pool = [r for r in differences if r["method"] == "adaptive" and r["target"] == target]
            common = [r for r in pool if r["delta_bytes"] is not None]
            print(target, sum(r["previous_feasible"] for r in pool), sum(r["balanced_feasible"] for r in pool),
                  "paired means", [round(mean(r[k+"_total_bytes"] for r in common), 2)
                                   for k in ("previous", "balanced")] if common else [])
    export_csv(root/"comparison.csv", summary)
    export_csv(root/"adaptive-winners.csv", selected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("previous", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    compare(args.previous, args.root)
