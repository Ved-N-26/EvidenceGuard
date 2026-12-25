"""Fixed tile choices made before encoding, without reconstruction feedback."""

import numpy as np
from numpy.typing import NDArray

from evidenceguard.container import encode
from evidenceguard.images import Pixels, validate
from evidenceguard.tiles import grid


def _check_quality(value: int | None) -> None:
    if value is not None and (type(value) is not int or not 1 <= value <= 100):
        raise ValueError("Use JPEG quality 1..100 or None for PNG")


def uniform(pixels: Pixels, side: int, quality: int | None) -> bytes:
    validate(pixels)
    _check_quality(quality)
    height, width = pixels.shape[:2]
    return encode(pixels, side, [quality for _ in grid(width, height, side)])


def static_roi(pixels: Pixels, side: int, weights: NDArray[np.floating],
               background: int | None, foreground: int | None) -> bytes:
    """Select foreground encoding for any tile intersecting positive importance."""
    validate(pixels)
    _check_quality(background)
    _check_quality(foreground)
    height, width = pixels.shape[:2]
    if (weights.shape != (height, width) or weights.dtype.kind != "f"
            or not np.isfinite(weights).all() or weights.min() < 0 or weights.max() > 1):
        raise ValueError("Expected aligned finite floating-point importance in [0, 1]")
    plan = [foreground if weights[box.slices].any() else background
            for box in grid(width, height, side)]
    return encode(pixels, side, plan)
