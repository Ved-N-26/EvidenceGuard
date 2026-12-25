import numpy as np
import pytest

from evidenceguard.fixtures import fixtures
from evidenceguard.images import load_image


def test_repeatable_fixtures(tmp_path):
    a, b = fixtures(tmp_path / "a"), fixtures(tmp_path / "b")
    assert len(a) == 3
    for (src, label), (src2, label2) in zip(a, b, strict=True):
        assert src.read_bytes() == src2.read_bytes()
        assert label.read_bytes() == label2.read_bytes()
        assert load_image(src).shape == load_image(label).shape == (192, 256)
        assert set(np.unique(load_image(label))) == {0, 255}
    assert np.count_nonzero(load_image(a[0][1])) == 260
    with pytest.raises(FileExistsError):
        fixtures(tmp_path / "a")
