"""Compare audited CFD benchmark tables, pairing only identical images and targets."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree

from evidenceguard.benchmark import export_csv
from validation.report import match


def check_grid(old: dict, new: dict) -> None:
    for key in ("revision", "foreground", "images", "qualities", "caps", "tile_size", "margin",
                "min_component_iou", "profiles", "retention"):
        if old["metadata"][key] != new["metadata"][key]:
            raise ValueError(f"Protocol mismatch: {key}")
    previous = {(r["image"], r["candidate"]): r for r in old["candidates"]}
    if len(previous) != len(new["candidates"]):
        raise ValueError("Incomplete grid")
    for r in new["candidates"]:
        ref = previous.pop((r["image"], r["candidate"]))
        if r["method"] in ("jpeg", "uniform") and r["sha256"] != ref["sha256"]:
            raise ValueError("Detector-independent bytes changed")


def load(folder: Path) -> dict:
    result = json.loads((folder/"results.json").read_text())
    for name in ("budget", "threshold"):
        ElementTree.parse(folder/(name+".svg"))
    for name in ("candidates", "originals", "selections", "summary"):
        with (folder/(name+".csv")).open(newline="") as f:
            rows = list(csv.DictReader(f))
        expected = [{k: "" if v is None else str(v) for k, v in r.items()} for r in result[name]]
        if rows != expected:
            raise ValueError(f"CSV mismatch in {folder}/{name}")
    if match(result["candidates"]) != result["selections"]:
        raise ValueError("Selection mismatch")
    return result


def summarize(label: str, data: dict) -> list[dict]:
    points = data["selections"]
    rows = []
    for item in data["summary"]:
        target, method = item["target"], item["method"]
        selected = [p for p in points if (p["profile"] or p["cap"]) == target
                    and p["method"] == method and p["feasible"]]
        if len(selected) != item["feasible"]:
            raise ValueError("Summary mismatch")
        rows.append(dict(run=label, target=target, method=method, feasible=len(selected),
                         common=item["common"], standard=sum(p["pass_standard"] for p in selected),
                         relaxed=sum(p["pass_relaxed"] for p in selected),
                         smaller_than_source=sum(p["source_ratio"] > 1 for p in selected),
                         exact_masks=sum(p["mask_iou"] == 1 for p in selected),
                         png_used=sum(p["png_tiles"] > 0 for p in selected),
                         **{k: item["available_"+k] for k in ("total_bytes", "mask_iou",
                            "skeleton_dice", "component_f1", "gt_iou", "gt_iou_change", "ssim")}))
    return rows


def paired(old: dict, new: dict) -> list[dict]:
    check_grid(old, new)
    def index(data: dict) -> dict:
        return {(r["image"], r["method"], r["profile"] or r["cap"]): r
                for r in data["selections"]}
    a, b = index(old), index(new)
    if a.keys() != b.keys():
        raise ValueError("Different selection targets")
    rows = []
    for key, left in a.items():
        right = b[key]
        delta = right["total_bytes"]-left["total_bytes"] if left["feasible"] and right["feasible"] else None
        item = dict(image=key[0], method=key[1], target=key[2], delta_bytes=delta)
        for label, row in (("previous", left), ("directional", right)):
            for field in ("candidate", "feasible", "total_bytes", "pass_standard", "gt_iou"):
                item[label+"_"+field] = row[field]
        rows.append(item)
    return rows


def main(previous: Path, root: Path) -> None:
    runs = {}
    for name in ("initial", "expanded"):
        old = runs["previous-"+name] = load(previous/("cfd-"+name))
        new = runs["directional-"+name] = load(root/name)
        export_csv(root/("paired-"+name+".csv"), paired(old, new))
    runs["held-out"] = load(root/"held-out")
    hashes = {r["image"]: (r["jpeg_sha256"], r["mask_sha256"], r["mat_sha256"])
              for r in runs["previous-expanded"]["originals"]}
    summary = []
    for name, data in runs.items():
        ids = set(data["metadata"]["images"])
        if ids != {r["image"] for r in data["candidates"]}:
            raise ValueError("Incorrect cohort")
        for r in data["originals"]:
            if hashes[r["image"]] != (r["jpeg_sha256"], r["mask_sha256"], r["mat_sha256"]):
                raise ValueError("Input changed")
        print(name, "original IoU", mean(float(r["gt_iou"]) for r in data["originals"] if r["image"] in ids),
              "direct annotation passes", [sum(r["annotation_pass_"+p] for r in data["candidates"])
                                           for p in ("standard", "relaxed")])
        summary.extend(summarize(name, data))
    export_csv(root/"comparison.csv", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("previous", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    main(args.previous, args.root)
