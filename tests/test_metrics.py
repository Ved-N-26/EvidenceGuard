import math

import numpy as np
import pytest

from evidenceguard.metrics import fidelity


def test_exact(crack):
    assert fidelity(crack, crack) == (math.inf, 1.0)


@pytest.mark.parametrize("side", [3, 4, 6, 7, 18])
def test_black_white(side):
    black = np.zeros((side, 13), np.uint8)
    psnr, score = fidelity(black, 255 - black)
    assert psnr == 0
    assert score == pytest.approx(0.01**2 / (1 + 0.01**2))


def test_rgb():
    black = np.zeros((13, 11, 3), np.uint8)
    red = black.copy()
    red[..., 0] = 255
    psnr, score = fidelity(black, red)
    assert psnr == pytest.approx(10 * math.log10(3))
    assert score == pytest.approx((2 + 0.0001 / 1.0001) / 3)


def test_small_and_invalid(crack):
    assert fidelity(crack[:2], crack[:2]) == (math.inf, None)
    with pytest.raises(ValueError):
        fidelity(crack, crack[1:])
    with pytest.raises(ValueError):
        fidelity(crack, crack.astype(float))
