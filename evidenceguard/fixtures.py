"""Deterministic synthetic stress cases with separate construction masks."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def fixtures(directory: Path) -> list[tuple[Path, Path]]:
    directory.mkdir()
    y, x = np.indices((192, 256))
    rng = np.random.default_rng(610)
    samples = []
    for name in ("branch", "texture", "ring"):
        label = Image.new("L", (256, 192))
        draw = ImageDraw.Draw(label)
        if name == "branch":
            surface = Image.new("L", label.size, 190)
            for target, a, b in ((label, 255, 255), (surface, 20, 50)):
                pen = ImageDraw.Draw(target)
                pen.line([(40, 0), (98, 103), (119, 191)], fill=a)
                pen.line([(98, 103), (166, 129)], fill=b)
        elif name == "texture":
            draw.line([(20, 35), (82, 67), (107, 122), (215, 155)], fill=255)
            draw.line([(82, 67), (118, 52), (150, 14)], fill=255)
            draw.line([(24, 145), (46, 178)], fill=255)
            gray = 158 + x // 8 + (7 * x + 11 * y) % 23
            surface = Image.fromarray(np.where(np.asarray(label), 60, gray).astype(np.uint8))
        else:
            draw.ellipse((67, 53, 136, 118), outline=255, width=2)
            draw.line([(136, 82), (170, 73), (202, 113)], fill=255)
            draw.line([(14, 15), (54, 32)], fill=255)
            gray = 160 + y // 7 + rng.integers(-13, 14, size=x.shape)
            surface = Image.fromarray(np.where(np.asarray(label), gray - 55, gray).astype(np.uint8))
        source = directory / f"{name}.png"
        annotation = directory / f"{name}-mask.png"
        for path, image in ((source, surface), (annotation, label)):
            with path.open("xb") as f:
                image.save(f, format="PNG")
        samples.append((source, annotation))
    return samples
