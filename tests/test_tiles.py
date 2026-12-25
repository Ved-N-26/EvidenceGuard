import numpy as np
import pytest

from evidenceguard.baselines.jpeg import decode_jpeg, encode_jpeg
from evidenceguard.tiles import Box, decode_tile, encode_tile, grid


def test_grid():
    boxes = list(grid(17, 9, 8))
    assert len(boxes) == 6
    assert boxes[-1] == Box(16, 8, 1, 1)
    counts = np.zeros((9, 17), int)
    for box in boxes:
        counts[box.slices] += 1
    assert np.all(counts == 1)


@pytest.mark.parametrize("side", [0, -1, True, 1.5, 65501, 1])
def test_bad_grid(side):
    with pytest.raises(ValueError):
        list(grid(300, 300, side))


@pytest.mark.parametrize("quality", [None, 1, 80, 100])
@pytest.mark.parametrize("color", [True, False])
def test_independent_tiles(crack, quality, color):
    source = np.dstack((crack, 255 - crack, crack // 2)) if color else crack
    for box in grid(127, 93, 46):
        tile = source[box.slices]
        payload = encode_tile(tile, quality)
        decoded = decode_tile(payload, box, 3 if color else 1, quality is None)
        expected = tile if quality is None else decode_jpeg(encode_jpeg(tile, quality))
        np.testing.assert_array_equal(decoded, expected)


def test_invalid_tile(crack):
    payload = encode_tile(crack, None)
    box = Box(0, 0, 127, 93)
    for args in [(payload, box, 3, True), (payload, box, 1, False),
                 (payload[:-1], box, 1, True), (payload, Box(0, 0, 1, 1), 1, True)]:
        with pytest.raises(ValueError):
            decode_tile(*args)
