from math import inf, log10

import numpy as np
from skimage.metrics import structural_similarity

from evidenceguard.images import Pixels, validate


def fidelity(reference: Pixels, decoded: Pixels) -> tuple[float, float | None]:
    """Return PSNR in dB and mean SSIM, undefined below 3 pixels per axis."""
    validate(reference)
    validate(decoded)
    if reference.shape != decoded.shape:
        raise ValueError("Reference and reconstruction shapes must match")

    delta = np.subtract(reference, decoded, dtype=np.float64)
    np.square(delta, out=delta)
    mse = float(delta.mean())
    del delta
    psnr = inf if mse == 0 else 10 * log10(255**2 / mse)

    side = min(reference.shape[:2])
    if side < 3:
        return psnr, None
    window = min(7, side if side % 2 else side - 1)
    score = structural_similarity(
        reference, decoded, data_range=255, win_size=window,
        channel_axis=-1 if reference.ndim == 3 else None,
        gaussian_weights=False, use_sample_covariance=True,
    )
    return psnr, float(score)
