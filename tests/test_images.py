import numpy as np
import pytest
from PIL import Image

from evidenceguard.images import check_size, load_image


@pytest.mark.parametrize("color", [True, False])
def test_png_round_trip(tmp_path, crack, color):
    pixels = np.stack([crack, crack // 2, 255 - crack], axis=-1) if color else crack
    path = tmp_path / "surface.png"
    Image.fromarray(pixels).save(path)
    original = path.read_bytes()
    np.testing.assert_array_equal(load_image(path), pixels)
    assert path.read_bytes() == original


def test_oriented_jpeg(tmp_path, crack):
    path = tmp_path / "rotated.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.fromarray(crack).save(path, exif=exif)
    with Image.open(path) as image:
        expected = np.rot90(np.array(image), -1)
    np.testing.assert_array_equal(load_image(path), expected)


@pytest.mark.parametrize("mode", ["RGBA", "I;16", "P"])
def test_reject_unsupported(tmp_path, mode):
    path = tmp_path / "unsupported.png"
    Image.new(mode, (8, 8)).save(path)
    with pytest.raises(ValueError):
        load_image(path)


def test_invalid(tmp_path):
    path = tmp_path / "broken.jpg"
    path.write_bytes(b"invalid")
    with pytest.raises(ValueError):
        load_image(path)
    with pytest.raises(ValueError):
        check_size(5000, 5000)
