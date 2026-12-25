"""Reproduce the CrackForest validation with the unmodified Phase 6 engine."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.io import loadmat

from evidenceguard.benchmark import export_csv
from evidenceguard.images import load_image
from evidenceguard.segmentation import segment
from evidenceguard.trials import digest, measure

REV = "ed57c2d96754e6c7d105805cd29aeeb3a799f267"
IDS = tuple(f"{i:03}" for i in range(1, 119, 10))
QS = (5, 45, 85, 100)
CAPS = (32768, 65536, 131072, 262144, 524288)


def binary(labels: np.ndarray) -> np.ndarray:
    if labels.shape != (320, 480) or not np.isin(labels, [1, 2, 3, 4]).all():
        raise ValueError("Unexpected CFD segmentation")
    return np.isin(labels, [2, 4])


def pixel_scores(gt: np.ndarray, detected: np.ndarray) -> dict:
    tp = int(np.count_nonzero(gt & detected))
    fp = int(np.count_nonzero(~gt & detected))
    fn = int(np.count_nonzero(gt & ~detected))
    return dict(tp=tp, fp=fp, fn=fn, gt_iou=tp / (tp+fp+fn) if tp+fp+fn else 1.,
                gt_dice=2*tp / (2*tp+fp+fn) if tp+fp+fn else 1.,
                gt_precision=tp/(tp+fp) if tp+fp else None, gt_recall=tp/(tp+fn) if tp+fn else None)


def prepare(archive: Path, out: Path) -> None:
    inputs = out / "inputs"
    inputs.mkdir()
    manifest = []
    with ZipFile(archive) as z:
        if z.comment.decode() != REV:
            raise ValueError("Expected pinned GitHub archive")
        prefix = z.namelist()[0]
        for i in range(1, 119):
            key = f"{i:03}"
            image = z.read(prefix + "image/" + key + ".jpg")
            mat = z.read(prefix + "groundTruth/" + key + ".mat")
            labels = loadmat(BytesIO(mat), simplify_cells=True)["groundTruth"]["Segmentation"]
            truth = binary(labels)
            original, mask = inputs / (key + ".jpg"), inputs / (key + ".png")
            with original.open("xb") as f:
                f.write(image)
            with mask.open("xb") as f:
                Image.fromarray(truth.astype(np.uint8)*255).save(f, "PNG")
            pixels = load_image(original)
            if pixels.shape[:2] != truth.shape or not truth.any():
                raise ValueError(key)
            measured = pixel_scores(truth, segment(pixels).pixels)
            manifest.append(dict(image=key, selected=key in IDS, source_bytes=len(image),
                                 jpeg_sha256=digest(original), mat_sha256=sha256(mat).hexdigest(),
                                 mask_sha256=digest(mask), **measured))
    export_csv(out/"originals.csv", manifest)


def sweep(args: tuple[Path, str]) -> str:
    out, key = args
    src = out / "inputs" / (key + ".jpg")
    label = src.with_suffix(".png")
    folder = out/key
    rows = []
    for row in measure(src, label, folder, QS, 64):
        rows.append(row)
        if len(rows) % 6 == 0:
            print(key, len(rows), flush=True)
    with (folder/"rows.json").open("x") as f:
        json.dump(rows, f, allow_nan=False)
    return key


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    args.out.mkdir()
    prepare(args.archive, args.out)
    print("118 pairs verified", flush=True)
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(sweep, [(args.out, i) for i in IDS]))
