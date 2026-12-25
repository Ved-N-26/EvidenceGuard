import json

import numpy as np
import pytest
from PIL import Image

from evidenceguard.baselines.jpeg import encode_jpeg
from evidenceguard.baselines.tiled import uniform
from evidenceguard.container import decode
from evidenceguard.segmentation import segment
from evidenceguard.verify import main, verify


@pytest.mark.parametrize("quality", [None, 5])
def test_from_container(tmp_path, crack, quality):
    original = tmp_path / "image.png"
    stream = tmp_path / "out.egtc"
    Image.fromarray(crack).save(original)
    data = uniform(crack, 32, quality)
    stream.write_bytes(data)
    result = verify(original, stream)
    json.dumps(result, allow_nan=False)
    assert set(result["comparisons"]) == {"preservation"}
    r = result["comparisons"]["preservation"]
    assert r["tile_size"] == 32 and len(r["tiles"]) == 12
    a, b = segment(crack).pixels, segment(decode(data)).pixels
    assert r["global"]["mask"]["iou"] == np.count_nonzero(a & b) / np.count_nonzero(a | b)
    assert r["reference_source"] == r["reconstructed_source"] == "inferred"
    if quality is None:
        assert result["psnr_db"] == "Infinity" and result["ssim"] == 1
        assert r["global"]["skeleton"]["dice"] == r["matching"]["f1"] == 1
        assert all(v["absolute"] == 0 for v in r["global"]["errors"].values())
    else:
        assert r["global"]["mask"]["iou"] < 1
    assert stream.read_bytes() == data


def test_annotation_distinguishes_segmentation_error(tmp_path, crack):
    src = tmp_path / "source.png"
    Image.fromarray(crack).save(src)
    label = tmp_path / "truth.png"
    Image.new("L", (127, 93)).save(label)
    comparisons = verify(src, src, annotation=label)["comparisons"]
    assert comparisons["preservation"]["global"]["mask"]["iou"] == 1
    assert comparisons["annotation_vs_original"] == comparisons["annotation_vs_reconstruction"]
    annotated = comparisons["annotation_vs_reconstruction"]
    assert annotated["reference_source"] == "annotation"
    assert annotated["matching"]["false_positives"] == (1,)
    assert annotated["global"]["mask"]["iou"] == 0


def test_jpeg_command_and_protection(tmp_path, crack, monkeypatch):
    src, dst, out = [tmp_path / name for name in ("a.png", "b.jpg", "c.json")]
    Image.fromarray(crack).save(src)
    dst.write_bytes(encode_jpeg(crack, 80))
    monkeypatch.setattr("sys.argv", ["verify", str(src), str(dst), str(out),
                                    "--min-iou", "0.4", "--tile-size", "30"])
    main()
    data = out.read_bytes()
    r = json.loads(data)["comparisons"]["preservation"]
    assert r["min_component_iou"] == 0.4 and r["tile_size"] == 30
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert out.read_bytes() == data


def test_reject_inputs(tmp_path, crack):
    src, dst = tmp_path / "a.png", tmp_path / "b.png"
    Image.fromarray(crack).save(src)
    Image.fromarray(crack[:-1]).save(dst)
    with pytest.raises(ValueError):
        verify(src, dst)
    with pytest.raises(ValueError):
        verify(src, src, annotation=src)
    bad = tmp_path / "bad.egtc"
    bad.write_bytes(b"bad")
    with pytest.raises(ValueError):
        verify(src, bad)


def test_rgb_blank(tmp_path):
    src = tmp_path / "a.png"
    Image.new("RGB", (1, 1)).save(src)
    result = verify(src, src)
    assert result["ssim"] is None
    assert result["comparisons"]["preservation"]["matching"]["f1"] == 1
