import numpy as np
import pytest

import evidenceguard.container as codec


@pytest.mark.parametrize("color", [False, True])
def test_replace_only_selected_tiles(crack, color, monkeypatch):
    pixels = np.dstack([crack, 255 - crack, crack // 2]) if color else crack
    original = codec.encode(pixels, 64, [30, 60, None, 15])
    expected = codec.encode(pixels, 64, [30, 85, None, None])
    calls = []
    real = codec.encode_tile

    def record(tile, quality):
        calls.append(quality)
        return real(tile, quality)

    monkeypatch.setattr(codec, "encode_tile", record)
    revised = codec.replace_tiles(original, pixels, {1: 85, 3: None})
    assert revised == expected
    assert calls == [85, None]
    assert codec.inspect(revised).accounting.total_bytes == len(revised)
    np.testing.assert_array_equal(codec.decode(revised)[64:], pixels[64:])


@pytest.mark.parametrize("changes", [{-1: 80}, {4: 70}, {0: 30}, {1: 1}, {2: 100},
                                      {1: 101}, {False: 50}, {1: 40.5}])
def test_bad_replacement(crack, changes):
    data = codec.encode(crack, 64, [30, 40, None, 80])
    with pytest.raises(ValueError):
        codec.replace_tiles(data, crack, changes)
    with pytest.raises(ValueError):
        codec.replace_tiles(data, crack[:-1], {0: 80})
