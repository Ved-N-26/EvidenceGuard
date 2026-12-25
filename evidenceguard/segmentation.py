"""Dark ridge detection and explicit mask provenance."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from PIL import Image
from scipy import ndimage as ndi

from evidenceguard.images import Pixels, check_size, validate

Binary = NDArray[np.bool_]
CONNECTIVITY = np.ones((3, 3), dtype=bool)


@dataclass(frozen=True)
class Mask:
    pixels: Binary
    source: Literal["inferred", "annotation"]

    def __post_init__(self) -> None:
        if self.source not in ("inferred", "annotation"):
            raise ValueError("Specify inferred or annotation")
        if self.pixels.ndim != 2 or self.pixels.dtype != np.bool_:
            raise ValueError("Masks must be 2-D boolean arrays")
        check_size(*self.pixels.shape)


@dataclass(frozen=True)
class Settings:
    radius: int = 5
    low: int = 32
    high: int = 40
    min_area: int = 5

    def __post_init__(self) -> None:
        if any(type(x) is not int for x in (self.radius, self.low, self.high, self.min_area)):
            raise ValueError("Segmentation parameters must be integers")
        if not (1 <= self.radius <= 65500 and self.min_area >= 1
                and 1 <= self.low <= self.high <= 255):
            raise ValueError("Require radius 1..65500, area >= 1 and 1 <= low <= high <= 255")


def segment(image: Pixels, config: Settings = Settings()) -> Mask:
    """Keep weak responses only in sufficiently large regions with a strong seed."""
    validate(image)
    gray = image if image.ndim == 2 else np.asarray(Image.fromarray(image).convert("L"))
    response = ndi.black_tophat(gray, size=2 * config.radius + 1, mode="reflect")
    labels, count = ndi.label(response >= config.low, structure=CONNECTIVITY)
    keep = np.zeros(count + 1, dtype=bool)
    keep[labels[response >= config.high]] = True
    keep &= np.bincount(labels.ravel(), minlength=count + 1) >= config.min_area
    keep[0] = False
    return Mask(keep[labels], "inferred")
