import math

import numpy as np
import pytest

from evidenceguard.importance import importance
from evidenceguard.segmentation import Mask, segment


def test_euclidean_border():
    binary = np.zeros((7, 8), bool)
    binary[0, 0] = True
    weights = importance(Mask(binary, "annotation"), 2)
    assert weights.dtype == np.float32
    assert weights[0, 0] == 1
    assert weights[1, 1] == pytest.approx(1 - math.sqrt(2) / 3)
    assert weights[0, 2] == pytest.approx(1 / 3)
    assert weights[1, 2] == weights[-1, -1] == 0
    assert np.count_nonzero(weights) == 6


@pytest.mark.parametrize("value", [True, False])
def test_uniform(value):
    mask = Mask(np.full((6, 7), value), "annotation")
    np.testing.assert_array_equal(importance(mask), mask.pixels)


def test_overlap():
    mask = Mask(np.array([[True, False, True]]), "annotation")
    np.testing.assert_allclose(importance(mask, 1), [[1, 0.5, 1]])


def test_nested_margins(crack):
    mask = segment(crack)
    zero = importance(mask, 0)
    np.testing.assert_array_equal(zero, mask.pixels)
    small, large = importance(mask, 2), importance(mask, 6)
    assert np.all((zero <= small) & (small <= large) & (large <= 1))
    np.testing.assert_array_equal(large == 1, mask.pixels)


@pytest.mark.parametrize("margin", [-1, 1.5, True, 65501])
def test_invalid_margin(crack, margin):
    with pytest.raises(ValueError):
        importance(segment(crack), margin)
