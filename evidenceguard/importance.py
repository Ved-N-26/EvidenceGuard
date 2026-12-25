"""Euclidean distance weighting around critical pixels."""

import numpy as np
from numpy.typing import NDArray
from scipy.ndimage import distance_transform_edt

from evidenceguard.segmentation import Mask


def importance(mask: Mask, margin: int = 8) -> NDArray[np.float32]:
    """Return unit weight on the mask and a linear taper through the margin."""
    if type(margin) is not int or not 0 <= margin <= 65500:
        raise ValueError("Margin must be an integer in 0..65500 pixels")
    if margin == 0 or not mask.pixels.any():
        return mask.pixels.astype(np.float32)
    distance = distance_transform_edt(~mask.pixels)
    weights = np.zeros(mask.pixels.shape, dtype=np.float32)
    inside = distance <= margin
    weights[inside] = 1 - distance[inside] / (margin + 1)
    return weights
