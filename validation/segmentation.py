"""Paired, exact-pixel CFD segmentation experiment. No codec runs."""
import argparse
import csv
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.io import loadmat

from evidenceguard.directional import RidgeSettings, ridge_mask, ridge_response, segment_ridges
from evidenceguard.segmentation import segment
from validation.cfd import REV, binary, pixel_scores

GRID = [RidgeSettings(*params) for params in (
    *product([.6, .9, 1.2, 1.5], [2, 3, 4], [16, 32]),
    *product([1.1, 1.15, 1.2, 1.25], [2.5, 3], [48, 64]),
)]
FIELDS = ("tp", "fp", "fn", "gt_iou", "gt_dice", "gt_precision", "gt_recall")


def averages(rows: list[dict]) -> dict:
    # Empty predictions on positive images receive zero precision for macro scoring.
    return {key: mean(r[key] or 0 for r in rows) for key in FIELDS}


def compare(rows: list[dict]) -> dict:
    base, new = ([r for r in rows if r["method"] == m] for m in ("baseline", "directional"))
    if not base or [r["image"] for r in base] != [r["image"] for r in new]:
        raise ValueError("Expected paired results")
    pairs = list(zip(base, new))
    return dict(n=len(base), baseline=averages(base), directional=averages(new),
                fp_reduction=1-sum(r["fp"] for r in new)/sum(r["fp"] for r in base),
                fewer_fp=sum(b["fp"] < a["fp"] for a, b in pairs),
                higher_iou=sum(b["gt_iou"] > a["gt_iou"] for a, b in pairs),
                lower_recall=sum(b["gt_recall"] < a["gt_recall"] for a, b in pairs),
                empty_predictions=sum(b["tp"] + b["fp"] == 0 for b in new))


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(archive: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    trials: dict[RidgeSettings, list[dict]] = {c: [] for c in GRID}
    rows = []
    with ZipFile(archive) as z:
        if z.comment.decode() != REV:
            raise ValueError("Expected pinned CFD archive")
        prefix = z.namelist()[0]
        for split, first in (("development", 1), ("test", 2)):
            for i in range(first, 119, 2):
                if i == 42:
                    continue
                key = f"{i:03}"
                jpg = z.read(prefix + f"image/{key}.jpg")
                mat = z.read(prefix + f"groundTruth/{key}.mat")
                with Image.open(BytesIO(jpg)) as im:
                    image = np.array(im.convert("RGB"))
                truth = binary(loadmat(BytesIO(mat), simplify_cells=True)["groundTruth"]["Segmentation"])
                if image.shape[:2] != truth.shape or not truth.any():
                    raise ValueError(key)
                if split == "development":
                    response = ridge_response(image)
                    for c in GRID:
                        trials[c].append(pixel_scores(truth, ridge_mask(response, c).pixels))
                for name, method in (("baseline", segment), ("directional", segment_ridges)):
                    result = method(image)
                    rows.append(dict(image=key, split=split, method=name, source=result.source,
                                     jpeg_sha256=sha256(jpg).hexdigest(), mat_sha256=sha256(mat).hexdigest(),
                                     **pixel_scores(truth, result.pixels)))
            if split == "development":
                grid = [dict(**asdict(c), **averages(scores)) for c, scores in trials.items()]
                write_csv(out/"development.csv", grid)
                winner = max((r for r in grid if r["gt_recall"] >= .65), key=lambda r: r["gt_iou"])
                if any(winner[k] != v for k, v in asdict(RidgeSettings()).items()):
                    raise ValueError("Development settings differ from frozen values")
    write_csv(out/"paired.csv", rows)
    summary = {s: compare([r for r in rows if r["split"] == s]) for s in ("development", "test")}
    summary.update(all_eligible=compare(rows), revision=REV, settings=asdict(RidgeSettings()))
    (out/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False), encoding="utf-8")
    print(summary["test"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    evaluate(args.archive, args.out)
