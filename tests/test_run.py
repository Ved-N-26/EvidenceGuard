import json
import subprocess
import sys

import pytest
from PIL import Image

from evidenceguard.__main__ import run
from evidenceguard.images import load_image
from evidenceguard.metrics import fidelity


def test_cli(tmp_path, crack):
    source = tmp_path / "input sample.png"
    output = tmp_path / "out.jpg"
    Image.fromarray(crack).save(source)
    before = source.read_bytes()
    result = subprocess.run(
        [sys.executable, "-m", "evidenceguard", source, output, "-q", "82"],
        check=True, capture_output=True, text=True,
    )
    report = json.loads(result.stdout)
    size = len(output.read_bytes())
    assert report["jpeg_bytes"] == size
    assert report["source_bytes"] == len(before)
    assert report["raw_bytes"] == crack.nbytes
    assert report["source_to_jpeg_ratio"] == len(before) / size
    assert report["raw_to_jpeg_ratio"] == crack.nbytes / size
    assert report["quality"] == 82
    assert report["elapsed_seconds"] >= 0
    assert (report["psnr_db"], report["ssim"]) == fidelity(crack, load_image(output))
    assert source.read_bytes() == before


def test_protect_files(tmp_path, crack):
    source = tmp_path / "input.jpg"
    Image.fromarray(crack).save(source)
    before = source.read_bytes()
    other = tmp_path / "existing.jpg"
    other.write_bytes(b"keep")
    for target in (source, other):
        with pytest.raises(FileExistsError):
            run(source, target, 70)
    assert source.read_bytes() == before
    assert other.read_bytes() == b"keep"
    with pytest.raises(ValueError):
        run(source, tmp_path / "out.png", 75)


def test_tiny_json(tmp_path):
    source = tmp_path / "tiny.png"
    Image.new("L", (1, 1), 128).save(source)
    report = run(source, tmp_path / "tiny.jpg", 75)
    assert report["psnr_db"] == "Infinity"
    assert report["ssim"] is None
    json.dumps(report, allow_nan=False)
