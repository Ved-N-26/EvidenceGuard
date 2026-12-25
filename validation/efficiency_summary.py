"""Paired byte, PNG and decision checks for the efficiency replay."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

from evidenceguard.benchmark import export_csv
from evidenceguard.efficiency import refine_efficient
from evidenceguard.images import load_image
from evidenceguard.protocol import METHODS, PROFILES
from evidenceguard.refinement import Controls
from evidenceguard.trials import _encode
from validation.compression_comparison import load
from validation.efficiency import SETS, check_reduction
from validation.revalidate import Experiment, directional_protocol


def audit_group(previous: Path, root: Path, key: str, data: dict) -> None:
    pixels = load_image(previous/"inputs"/(key+".jpg"))
    with directional_protocol(balanced=True):
        for row in data["candidates"]:
            if row["image"] != key or row["method"] == "adaptive":
                continue
            stream, _ = _encode(pixels,64,row["quality"],row["method"],row["variant"])
            if sha256(stream).hexdigest() != row["sha256"]:
                raise ValueError("Re-encoded baseline differs")
    # Exercise the full controller on each standard winner, not just its cached input.
    point = next(r for r in data["selections"] if r["image"] == key and r["method"] == "adaptive"
                 and r["profile"] == "standard")
    candidate = next(r for r in data["candidates"] if r["image"] == key and r["candidate"] == point["candidate"])
    q = candidate["quality"]
    ceiling = max(95, q)
    controls = Controls(64, q, min(q+20, ceiling), ceiling=ceiling)
    final, result = refine_efficient(pixels, controls, PROFILES[candidate["variant"]], Experiment())
    if not result["constraints_met"] or final != (root/candidate["path"]).read_bytes():
        raise ValueError("Cold controller replay differs")


def summarize(rows: list[dict], points: list[dict], dataset: str, version: str) -> list[dict]:
    lookup = {(r["image"],r["candidate"]):r for r in rows}
    result = []
    for target in dict.fromkeys(p["profile"] or p["cap"] for p in points):
        group = [p for p in points if (p["profile"] or p["cap"]) == target and p["feasible"]]
        shared = set.intersection(*[{p["image"] for p in group if p["method"] == m} for m in METHODS])
        for method in METHODS:
            pool = [lookup[p["image"],p["candidate"]] for p in group if p["method"] == method]
            common = [r for r in pool if r["image"] in shared]
            result.append(dict(dataset=dataset, version=version, target=target, method=method,
                               feasible=len(pool), common=len(common),
                               standard=sum(r["pass_standard"] for r in pool),
                               smaller_source=sum(r["source_ratio"]>1 for r in pool),
                               png_images=sum(r["png_tiles"]>0 for r in pool),
                               png_tiles=sum(r["png_tiles"] for r in pool),
                               mean_bytes=mean(r["total_bytes"] for r in pool) if pool else None,
                               common_bytes=mean(r["total_bytes"] for r in common) if common else None,
                               mean_gt_iou=mean(r["gt_iou"] for r in pool) if pool else None,
                               mean_ssim=mean(r["ssim"] for r in pool) if pool else None))
    return result


def run_checks(previous: Path, root: Path, key: str) -> str:
    data = json.loads((root/"results"/"results.json").read_text())
    audit_group(previous, root, key, data)
    return key


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("previous", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tables = []
    for dataset in ("CrackForest", "DeepCrack"):
        old_rows, new_rows, old_points, new_points = [], [], [], []
        for folder, group, name in SETS:
            if (dataset=="DeepCrack") != (name=="deepcrack"):
                continue
            old = load(args.previous/folder/group)
            current = load(args.output/name/"results")
            if old["metadata"]["profiles"] != current["metadata"]["profiles"]:
                raise ValueError("Profile drift")
            with ProcessPoolExecutor(4) as pool:
                for key in pool.map(run_checks, repeat(args.previous/folder), repeat(args.output/name),
                                    current["metadata"]["images"]):
                    print("Re-encoded", key, flush=True)
            old_rows.extend(old["candidates"])
            new_rows.extend(current["candidates"])
            old_points.extend(old["selections"])
            new_points.extend(current["selections"])
        tables.extend(summarize(old_rows,old_points,dataset,"previous"))
        tables.extend(summarize(new_rows,new_points,dataset,"efficient"))
        prior = {(r["image"],r["candidate"]):r for r in old_rows}
        counts = Counter()
        for row in new_rows:
            source = prior[row["image"],row["candidate"]]
            if row["method"] == "adaptive":
                check_reduction(source,row)
                counts["input_bytes"] += source["total_bytes"]
                counts["output_bytes"] += row["total_bytes"]
                counts["entropy_saved"] += row["entropy_saved"]
                counts["input_png"] += source["png_tiles"]
                counts["output_png"] += row["png_tiles"]
                counts["adaptive"] += 1
            elif source["sha256"] != row["sha256"]:
                raise ValueError("Baseline drift")
            for profile in PROFILES:
                counts["annotation_pass_"+profile] += row["annotation_pass_"+profile]
        (args.output/(dataset+".json")).write_text(json.dumps(counts,indent=2),encoding="utf-8")
    export_csv(args.output/"datasets.csv",tables)


if __name__ == "__main__":
    main()
