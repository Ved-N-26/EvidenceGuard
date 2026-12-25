import numpy as np
import pytest

from evidenceguard.baselines.tiled import static_roi, uniform
from evidenceguard.container import decode, inspect
from evidenceguard.importance import importance
from evidenceguard.segmentation import Mask


def test_roi_boundary(crack):
    binary = np.zeros_like(crack, dtype=bool)
    binary[63, 63] = True
    mask = Mask(binary, "annotation")
    for margin, expected in [(0, [None, 40, 40, 40]), (1, [None, None, None, 40]),
                             (2, [None] * 4)]:
        data = static_roi(crack, 64, importance(mask, margin), 40, None)
        assert [e.quality for e in inspect(data).entries] == expected
        assert decode(data)[63, 63] == crack[63, 63]


@pytest.mark.parametrize("quality", [None, 65])
def test_uniform_equivalence(crack, quality):
    weights = np.zeros(crack.shape, np.float32)
    assert static_roi(crack, 32, weights, quality, 99) == uniform(crack, 32, quality)
    assert static_roi(crack, 32, weights + 1, 40, quality) == uniform(crack, 32, quality)


@pytest.mark.parametrize("value", [np.nan, np.inf, -1, 1.1])
def test_invalid_weights(crack, value):
    weights = np.full(crack.shape, value, np.float32)
    with pytest.raises(ValueError):
        static_roi(crack, 32, weights, 30, 90)


def test_misaligned_or_invalid(crack):
    for weights in (crack, np.ones((2, 2))):
        with pytest.raises(ValueError):
            static_roi(crack, 32, weights, 30, 90)
    with pytest.raises(ValueError):
        static_roi(crack, 32, np.ones(crack.shape), 0, 90)
