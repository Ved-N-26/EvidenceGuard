import numpy as np
import pytest

from evidenceguard.directional import RidgeSettings, ridge_mask, segment_ridges
from evidenceguard.segmentation import segment


@pytest.mark.parametrize("color", [False, True])
def test_crack_and_gravel(color):
    gray = np.full((96, 128), 180, np.uint8)
    gray[10:85, 65:68] = 55
    gray[10:14, 10:14] = 50
    image = np.repeat(gray[..., None], 3, axis=2) if color else gray
    image.flags.writeable = False
    assert segment(image).pixels[11, 11]
    result = segment_ridges(image)
    assert result.source == "inferred"
    assert not result.pixels[:, :30].any()
    assert result.pixels[12:83, 66].all()
    np.testing.assert_array_equal(result.pixels, segment_ridges(gray).pixels)


def test_diagonal_seed_and_span():
    scores = np.eye(48, dtype=np.float32) * 2
    assert not ridge_mask(scores, RidgeSettings()).pixels.any()
    scores[0, 0] = 3
    assert ridge_mask(scores, RidgeSettings()).pixels.sum() == 48
    assert not ridge_mask(scores, RidgeSettings(min_span=49)).pixels.any()


def test_flat_and_invalid():
    assert not segment_ridges(np.zeros((1, 1), np.uint8)).pixels.any()
    with pytest.raises(ValueError):
        segment_ridges(np.zeros((8, 9)))
    for kwargs in (dict(low=4), dict(high=np.inf), dict(min_span=0)):
        with pytest.raises(ValueError):
            RidgeSettings(**kwargs)
