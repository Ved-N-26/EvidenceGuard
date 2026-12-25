"""Validated 8-bit images in display orientation."""

from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image, ImageOps

Pixels = NDArray[np.uint8]
MAX_PIXELS = 16_000_000


def validate(pixels: Pixels) -> None:
    if pixels.dtype != np.uint8 or not (
        pixels.ndim == 2 or (pixels.ndim == 3 and pixels.shape[2] == 3)
    ):
        raise ValueError("Expected uint8 grayscale or RGB pixels")
    check_size(*pixels.shape[:2])


def check_size(height: int, width: int) -> None:
    if min(height, width) < 1 or height * width > MAX_PIXELS or max(height, width) > 65500:
        raise ValueError("Invalid dimensions or image exceeds the Phase 1 size limit")


def load_image(path: Path) -> Pixels:
    with path.open("rb") as stream:
        header = stream.read(25)
        stream.seek(0)
        try:
            with Image.open(stream, formats=["JPEG", "PNG"]) as image:
                check_size(image.height, image.width)
                if image.format == "PNG" and header[24:25] != b"\x08":
                    raise ValueError("Expected 8-bit PNG samples")
                if (image.mode not in ("L", "RGB") or "transparency" in image.info
                        or getattr(image, "is_animated", False)):
                    raise ValueError("Expected a single opaque grayscale or RGB image")
                return np.array(ImageOps.exif_transpose(image))
        except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
            raise ValueError("Unreadable or unsupported JPEG/PNG") from exc
