import json

import numpy as np
import pytest
from PIL import Image

from evidenceguard.analyze import analyze
from evidenceguard.images import load_image


@pytest.mark.parametrize("annotated", [True, False])
def test_analysis(tmp_path, crack, annotated):
    src = tmp_path / "input.png"
    out = tmp_path / "features"
    Image.fromarray(crack).save(src)
    original = src.read_bytes()
    label = tmp_path / "label.png" if annotated else None
    expected = (crack == 15) if annotated else (crack < 50)
    if label:
        Image.fromarray(expected.astype(np.uint8) * 255).save(label)
    analyze(src, out, annotation=label)
    result = json.loads((out / "features.json").read_text())
    assert result["fingerprint"]["source"] == ("annotation" if annotated else "inferred")
    assert (result["segmentation"] is None) == annotated
    assert result["fingerprint"]["area"] == expected.sum()
    np.testing.assert_array_equal(load_image(out / "mask.png"), expected * 255)
    weights = np.load(out / "importance.npy")
    np.testing.assert_array_equal(weights == 1, expected)
    np.testing.assert_array_equal(load_image(out / "importance.png"), np.rint(weights * 255))
    with pytest.raises(FileExistsError):
        analyze(src, out)
    assert src.read_bytes() == original


def test_bad_annotation(tmp_path, crack):
    src = tmp_path / "image.png"
    Image.fromarray(crack).save(src)
    label = tmp_path / "label.png"
    for binary in (crack, np.zeros((2, 2), np.uint8)):
        Image.fromarray(binary).save(label)
        with pytest.raises(ValueError):
            analyze(src, tmp_path / "invalid", annotation=label)
    assert not (tmp_path / "invalid").exists()
