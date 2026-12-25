import json

import numpy as np
import pytest
from PIL import Image

from evidenceguard.container import decode
from evidenceguard.egtc import compress, main, reconstruct
from evidenceguard.images import load_image


def test_commands(crack, tmp_path, monkeypatch, capsys):
    src = tmp_path / "source.png"
    dst = tmp_path / "tiles.egtc"
    out = tmp_path / "decoded.png"
    roi = tmp_path / "importance.npy"
    Image.fromarray(crack).save(src)
    before = src.read_bytes()
    weights = np.zeros(crack.shape, np.float32)
    weights[0, 0] = 1
    np.save(roi, weights)
    monkeypatch.setattr("sys.argv", ["egtc", "encode", str(src), str(dst), "--importance",
                                    str(roi), "--roi-quality", "png", "--quality", "50"])
    main()
    report = json.loads(capsys.readouterr().out)
    size = dst.stat().st_size
    assert report["total_bytes"] == size == 20 + 88 + report["jpeg_bytes"] + report["png_bytes"]
    assert report["source_to_egtc_ratio"] == len(before) / size
    assert report["raw_to_egtc_ratio"] == crack.nbytes / size
    assert (report["jpeg_tiles"], report["png_tiles"]) == (3, 1)
    monkeypatch.setattr("sys.argv", ["egtc", "inspect", str(dst)])
    main()
    assert json.loads(capsys.readouterr().out)["total_bytes"] == size
    monkeypatch.setattr("sys.argv", ["egtc", "decode", str(dst), str(out)])
    main()
    np.testing.assert_array_equal(load_image(out), decode(dst.read_bytes()))
    np.testing.assert_array_equal(load_image(out)[:64, :64], crack[:64, :64])
    with pytest.raises(FileExistsError):
        reconstruct(dst, src)
    with pytest.raises(FileExistsError):
        compress(src, dst, 32, "png", None, None)
    assert src.read_bytes() == before


def test_file_lossless(crack, tmp_path):
    src = tmp_path / "source.png"
    dst = tmp_path / "tiles.egtc"
    Image.fromarray(crack).save(src)
    report = compress(src, dst, 32, "png", None, None)
    assert report["jpeg_bytes"] == 0
    np.testing.assert_array_equal(decode(dst.read_bytes()), crack)


def test_bad_arguments(tmp_path):
    src = tmp_path / "input.png"
    Image.new("L", (1, 1)).save(src)
    for name, q, roi in [("bad.jpg", "50", None), ("bad.egtc", "0", None),
                         ("bad.egtc", "90", "png")]:
        with pytest.raises(ValueError):
            compress(src, tmp_path / name, 32, q, None, roi)
        assert not (tmp_path / name).exists()
