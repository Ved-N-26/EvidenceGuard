import numpy as np
import pytest

from evidenceguard.segmentation import Mask, Settings, segment


@pytest.mark.parametrize("color", [False, True])
def test_textured_branch(crack, color):
    image = np.repeat(crack[..., None], 3, axis=2) if color else crack
    original = image.copy()
    result = segment(image)
    assert result.source == "inferred"
    np.testing.assert_array_equal(result.pixels, crack < 50)
    np.testing.assert_array_equal(image, original)


def test_hysteresis_area_and_border():
    image = np.full((40, 50), 200, np.uint8)
    image[:15, 0] = 168
    image[0, 0] = 160
    image[20, 20:29] = 168
    image[30, 30] = 0
    expected = np.zeros_like(image, dtype=bool)
    expected[:15, 0] = True
    np.testing.assert_array_equal(segment(image).pixels, expected)
    assert segment(image, Settings(high=32, min_area=1)).pixels.sum() == 25


def test_scale():
    image = np.full((31, 31), 200, np.uint8)
    image[:, 12:17] = 0
    assert not segment(image, Settings(radius=1)).pixels.any()
    np.testing.assert_array_equal(segment(image).pixels, image == 0)


@pytest.mark.parametrize("shape", [(1, 1), (35, 26)])
def test_constant(shape):
    assert not segment(np.full(shape, 122, np.uint8)).pixels.any()


@pytest.mark.parametrize("args", [dict(low=0), dict(high=256), dict(low=41),
                                  dict(min_area=0), dict(radius=0), dict(radius=1.5)])
def test_invalid(args):
    with pytest.raises(ValueError):
        Settings(**args)


def test_mask_validation(crack):
    assert Mask(crack < 50, "annotation").source == "annotation"
    with pytest.raises(ValueError):
        Mask(crack, "annotation")
    with pytest.raises(ValueError):
        Mask(crack < 50, "unknown")
