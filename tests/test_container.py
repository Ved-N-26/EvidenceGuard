from zlib import crc32

import numpy as np
import pytest

from evidenceguard.container import ENTRY, HEADER, decode, encode, inspect
from evidenceguard.baselines.jpeg import decode_jpeg, encode_jpeg


@pytest.mark.parametrize("color", [False, True])
@pytest.mark.parametrize("plan", [[None] * 4, [72] * 4, [None, 1, 100, None]])
def test_roundtrip(crack, color, plan):
    pixels = np.dstack((crack, crack // 2, 255 - crack)) if color else crack
    original = pixels.copy()
    data = encode(pixels, 64, plan)
    assert data == encode(pixels, 64, plan)
    assert data[:5] == b"EGTC\x01"
    directory = inspect(data)
    counts = directory.accounting
    assert counts.header_bytes == 20
    assert counts.index_bytes == 4 * 22
    assert counts.total_bytes == len(data) == 108 + counts.jpeg_bytes + counts.png_bytes
    assert counts.png_tiles == plan.count(None)
    assert counts.jpeg_tiles == 4 - counts.png_tiles
    rebuilt = decode(data)
    assert rebuilt.shape == pixels.shape
    for entry, q in zip(directory.entries, plan, strict=True):
        assert entry.quality == q
        tile = pixels[entry.box.slices]
        expected = tile if q is None else decode_jpeg(encode_jpeg(tile, q))
        np.testing.assert_array_equal(rebuilt[entry.box.slices], expected)
    np.testing.assert_array_equal(pixels, original)


def test_tiny_and_plan():
    pixels = np.array([[7]], np.uint8)
    np.testing.assert_array_equal(decode(encode(pixels, 128, [None])), pixels)
    for plan in ([], [1, 2], [0], [101], [True]):
        with pytest.raises(ValueError):
            encode(pixels, 128, plan)


def test_corrupt_stream(crack):
    data = encode(crack, 64, [80] * 4)
    for bad in (b"", data[:19], data[:40], data[:-1], data + b"x"):
        with pytest.raises(ValueError):
            decode(bad)
    for index in (0, 4, 5, 6, 12, 16, 20, -1):
        changed = bytearray(data)
        changed[index] ^= 1
        with pytest.raises(ValueError):
            decode(bytes(changed))


@pytest.mark.parametrize("field,value", [(0, 1), (1, 1), (2, 63), (3, 63), (4, 4),
                                         (5, 0), (5, 101), (6, 107), (6, 109),
                                         (7, 0), (7, 2**32 - 1)])
def test_malformed_index_with_valid_checksum(crack, field, value):
    data = bytearray(encode(crack, 64, [80] * 4))
    fields = list(ENTRY.unpack_from(data, 20))
    fields[field] = value
    ENTRY.pack_into(data, 20, *fields)
    header = HEADER.unpack_from(data)[:-1]
    HEADER.pack_into(data, 0, *header, 0)
    HEADER.pack_into(data, 0, *header, crc32(data[:108]))
    with pytest.raises(ValueError, match="geometry|bounds|codec"):
        decode(bytes(data))
