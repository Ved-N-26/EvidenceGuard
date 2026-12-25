"""Read-only structural verification of one reconstructed image."""

import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
from time import perf_counter

import numpy as np

from evidenceguard.container import decode, inspect
from evidenceguard.egtc import read_container
from evidenceguard.directional import RidgeSettings, detect
from evidenceguard.images import load_image
from evidenceguard.metrics import fidelity
from evidenceguard.segmentation import Mask, Settings, segment
from evidenceguard.structural import compare_masks


def verify(source: Path, reconstruction: Path, *, annotation: Path | None = None,
           settings: Settings | RidgeSettings = Settings(), min_iou: float = 0.1, side: int = 64) -> dict:
    start = perf_counter()
    original = load_image(source)
    if reconstruction.suffix.lower() == ".egtc":
        data = read_container(reconstruction)
        rebuilt = decode(data)
        side = inspect(data).side
    else:
        rebuilt = load_image(reconstruction)
    if original.shape != rebuilt.shape:
        raise ValueError("Reconstruction must match original dimensions and color mode")

    before = detect(original, settings)
    after = detect(rebuilt, settings)
    comparisons = {"preservation": compare_masks(before, after, side, min_iou)}
    if annotation is not None:
        pixels = load_image(annotation)
        if pixels.shape != original.shape[:2] or not np.all((pixels == 0) | (pixels == 255)):
            raise ValueError("Expected a matching grayscale annotation using 0 and 255")
        truth = Mask(pixels == 255, "annotation")
        comparisons["annotation_vs_original"] = compare_masks(truth, before, side, min_iou)
        comparisons["annotation_vs_reconstruction"] = compare_masks(truth, after, side, min_iou)
    psnr, ssim = fidelity(original, rebuilt)
    return dict(source=str(source), reconstruction=str(reconstruction),
                annotation=str(annotation) if annotation else None,
                shape_rc=original.shape[:2], settings=asdict(settings),
                psnr_db="Infinity" if math.isinf(psnr) else psnr, ssim=ssim,
                comparisons=comparisons, elapsed_seconds=perf_counter() - start)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("reconstruction", type=Path)
    parser.add_argument("output", type=Path, help="New JSON file")
    parser.add_argument("--annotation", type=Path)
    parser.add_argument("--min-iou", type=float, default=0.1)
    parser.add_argument("--tile-size", type=int, default=64, help="JPEG/PNG grid only")
    for name, default in asdict(Settings()).items():
        parser.add_argument("--" + name.replace("_", "-"), type=int, default=default)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".json":
            raise ValueError("Use .json for the verification report")
        settings = Settings(args.radius, args.low, args.high, args.min_area)
        result = verify(args.source, args.reconstruction, annotation=args.annotation,
                        settings=settings, min_iou=args.min_iou, side=args.tile_size)
        data = json.dumps(result, indent=2, allow_nan=False)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(data)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(args.output)


if __name__ == "__main__":
    main()
