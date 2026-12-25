from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from evidenceguard.baselines.jpeg import decode_jpeg, encode_jpeg


@pytest.mark.parametrize("quality", [1, 75, 100])
@pytest.mark.parametrize("color", [True, False])
def test_codec(crack, quality, color):
    pixels = np.dstack((crack, 255 - crack, crack // 3)) if color else crack
    before = pixels.copy()
    encoded = encode_jpeg(pixels, quality)
    assert encoded.startswith(b"\xff\xd8") and encoded.endswith(b"\xff\xd9")
    assert encode_jpeg(pixels, quality) == encoded
    decoded = decode_jpeg(encoded)
    with Image.open(BytesIO(encoded)) as image:
        assert image.format == "JPEG"
        np.testing.assert_array_equal(decoded, np.array(image))
    assert decoded.shape == pixels.shape and decoded.dtype == np.uint8
    np.testing.assert_array_equal(pixels, before)


@pytest.mark.parametrize("quality", [0, 101, 3.4, True])
def test_invalid_quality(crack, quality):
    with pytest.raises(ValueError):
        encode_jpeg(crack, quality)


def test_bad_data(crack):
    for pixels in (crack.astype(float), crack[:0], crack[..., None]):
        with pytest.raises(ValueError):
            encode_jpeg(pixels, 80)
    with pytest.raises(ValueError):
        decode_jpeg(encode_jpeg(crack, 75)[:-50])
