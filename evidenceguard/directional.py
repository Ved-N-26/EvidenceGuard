"""Opt-in directional detector for long, dark pavement cracks."""
from dataclasses import dataclass
from math import isfinite

import numpy as np
from numpy.typing import NDArray
from PIL import Image
from scipy import ndimage as ndi

from evidenceguard.images import Pixels, validate
from evidenceguard.segmentation import CONNECTIVITY, Mask, Settings, segment

Response = NDArray[np.float32]


@dataclass(frozen=True)
class RidgeSettings:
    low: float = 1.15
    high: float = 3.0
    min_span: int = 48

    def __post_init__(self) -> None:
        if not (0 < self.low <= self.high and isfinite(self.high)):
            raise ValueError("Require finite 0 < low <= high")
        if type(self.min_span) is not int or self.min_span < 1:
            raise ValueError("Require positive integer component span")


def ridge_response(image: Pixels) -> Response:
    """Compare each 11-sample strip with both parallel flanks four pixels away."""
    validate(image)
    gray = np.asarray(Image.fromarray(image).convert("L"), dtype=np.float32)
    detail = ndi.gaussian_filter(gray, 0.85)
    residual = ndi.gaussian_filter(gray, 4) - detail
    # Robust texture scale with a noise floor for flat surfaces.
    scale = max(2.0, float(np.median(np.abs(residual))) * 1.4826)
    padded = np.pad(detail, 12, mode="symmetric")
    h, w = gray.shape

    def shift(x: float, y: float) -> Response:
        i, j = 12 + round(y), 12 + round(x)
        return padded[i:i+h, j:j+w]

    best = np.zeros_like(gray)
    for angle in np.arange(8) * np.pi / 8:
        x, y = np.cos(angle), np.sin(angle)
        mid = sum(shift(t*x, t*y) for t in range(-5, 6))
        a = sum(shift(t*x-4*y, t*y+4*x) for t in range(-5, 6))
        b = sum(shift(t*x+4*y, t*y-4*x) for t in range(-5, 6))
        # A one-sided step edge should not receive a strong line score.
        np.maximum(best, (np.minimum(a, b) - mid) / 11, out=best)
    return (0.75 * best + 0.25 * residual) / scale


def ridge_mask(score: Response, config: RidgeSettings) -> Mask:
    """Filter 8-connected weak components by seed and bounding-box extent."""
    labels, count = ndi.label(score >= config.low, CONNECTIVITY)
    keep = np.zeros(count + 1, bool)
    keep[labels[score >= config.high]] = True
    for index, box in enumerate(ndi.find_objects(labels), 1):
        if keep[index] and max(s.stop - s.start for s in box) < config.min_span:
            keep[index] = False
    return Mask(keep[labels], "inferred")


def segment_ridges(image: Pixels, config: RidgeSettings = RidgeSettings()) -> Mask:
    """Return an inferred mask without modifying image or consulting annotations."""
    return ridge_mask(ridge_response(image), config)


def detect(image: Pixels, config: Settings | RidgeSettings) -> Mask:
    """Use the detector selected for this run without global state."""
    if isinstance(config, RidgeSettings):
        return segment_ridges(image, config)
    return segment(image, config)
