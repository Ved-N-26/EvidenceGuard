"""Inspect Phase 2 features for one image, without compression."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np
from PIL import Image

from evidenceguard.fingerprint import fingerprint
from evidenceguard.directional import RidgeSettings, detect
from evidenceguard.images import load_image
from evidenceguard.importance import importance
from evidenceguard.segmentation import Mask, Settings


def analyze(source: Path, output: Path, config: Settings | RidgeSettings = Settings(),
            margin: int = 8, annotation: Path | None = None) -> None:
    image = load_image(source)
    if annotation is None:
        mask = detect(image, config)
    else:
        binary = load_image(annotation)
        if binary.shape != image.shape[:2] or not np.all((binary == 0) | (binary == 255)):
            raise ValueError("Expected a matching grayscale annotation using 0 and 255")
        mask = Mask(binary == 255, "annotation")
    weights = importance(mask, margin)
    report = {
        "input": str(source), "shape_rc": image.shape[:2],
        "annotation": str(annotation) if annotation else None,
        "segmentation": asdict(config) if annotation is None else None,
        "margin": margin, "weighted_pixels": int(np.count_nonzero(weights)),
        "fingerprint": asdict(fingerprint(mask)),
    }
    data = json.dumps(report, allow_nan=False, indent=2)
    output.mkdir()
    with (output / "mask.png").open("xb") as stream:
        Image.fromarray(mask.pixels.astype(np.uint8) * 255).save(stream, format="PNG")
    with (output / "importance.npy").open("xb") as stream:
        np.save(stream, weights, allow_pickle=False)
    with (output / "importance.png").open("xb") as stream:
        preview = np.rint(weights * 255).astype(np.uint8)
        Image.fromarray(preview).save(stream, format="PNG")
    with (output / "features.json").open("x", encoding="utf-8") as stream:
        stream.write(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New directory under an existing parent")
    parser.add_argument("--annotation", type=Path, help="Use an aligned 0/255 mask instead of segmentation")
    parser.add_argument("--margin", type=int, default=8)
    defaults = Settings()
    for name, value in asdict(defaults).items():
        parser.add_argument("--" + name.replace("_", "-"), type=int, default=value)
    args = parser.parse_args()
    try:
        config = Settings(args.radius, args.low, args.high, args.min_area)
        analyze(args.source, args.output, config, args.margin, args.annotation)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(args.output / "features.json")


if __name__ == "__main__":
    main()
