import json

from PIL import Image

from evidenceguard.protocol import METHODS
from evidenceguard.trials import digest, measure


def test_measure_all(tmp_path, crack):
    src = tmp_path / "input.png"
    label = tmp_path / "truth.png"
    Image.fromarray(crack).save(src)
    Image.fromarray((crack < 50).astype("uint8") * 255).save(label)
    before = digest(src)
    rows = list(measure(src, label, tmp_path / "case", (45,), 32))
    assert len(rows) == 6 and set(r["method"] for r in rows) == set(METHODS)
    for r in rows:
        f = tmp_path / r["path"]
        assert digest(f) == r["sha256"]
        assert f.stat().st_size == r["total_bytes"] == sum(r[k + "_bytes"] for k in
                                                          ("header", "index", "jpeg", "png"))
        details = json.loads(f.with_suffix(".json").read_text())
        assert r["pass_standard"] == (not details["failures"]["standard"])
        assert r["annotation_vs_original_mask_iou"] == 1
        assert r["reference"] == "inferred" and r["annotated"]
        assert r["encode_seconds"] >= 0 and r["verify_seconds"] >= 0
        if r["method"] == "adaptive":
            assert len(details["history"]) == r["iterations"] + 1
    assert digest(src) == before


def test_unlabelled_tiny(tmp_path):
    src = tmp_path / "tiny.png"
    Image.new("RGB", (1, 1), (128, 128, 128)).save(src)
    rows = list(measure(src, None, tmp_path / "case", (100,), 64))
    assert all(r["ssim"] is None and r["psnr_db"] == "Infinity" for r in rows)
    assert all(r["pass_standard"] and not r["annotated"] for r in rows)
    json.dumps(rows, allow_nan=False)
