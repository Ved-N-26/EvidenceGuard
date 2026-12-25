import numpy as np

from evidenceguard.median_repair import MedianRepair, balance, contributions, residual
from evidenceguard.tiles import grid


def test_signed_counts_and_balance():
    boxes = list(grid(6, 2, 2))
    a = np.array([[1,1,1,1,1,1],[3,3,3,3,3,3]])
    b = np.array([[1,1,1,1,3,1],[1,1,1,3,3,3]])
    assert contributions(a, b, boxes) == [2, 1, -1]
    assert balance([2, 1, -1], {0, 1, 2}) == [0]
    assert balance([2, -2], {0, 1}) == []


def test_remote_normalization_repair():
    image = np.random.default_rng(31).integers(0, 200, (64, 192), dtype=np.uint8)
    rebuilt = image.copy()
    rebuilt[:, 128:] = 100
    mismatch = np.zeros_like(image, bool)
    mismatch[12, 12] = True
    repair = MedianRepair(residual(image), 70, set())
    args = list(grid(192, 64, 64)), [None, None, 20], image, rebuilt, mismatch
    assert repair.propose(*args, 0, False, True, 10, 95) == {2: (70, "median_repair")}
    assert repair.propose(*args, 0, True, True, 10, 95) == {2: (None, "global_fallback")}


def test_balanced_stream_and_strict_limits():
    from evidenceguard.refinement import Controls, refine_balanced
    from evidenceguard.policy import Limits
    from evidenceguard.container import decode, inspect
    from evidenceguard.directional import segment_ridges
    from evidenceguard.structural import compare_masks

    image = np.random.default_rng(121).integers(130, 185, (97, 123), dtype=np.uint8)
    image[:, 25:28] = 70
    image.flags.writeable = False
    exact = Limits(1., 1., 0)
    for fallback in (False, True):
        controls = Controls(32, 5, 25, max_iterations=1, fallback=fallback)
        data, result = refine_balanced(image, controls, exact)
        assert result["iterations"] == 1
        assert result["history"][0]["violations"]
        assert result["verification"] == compare_masks(segment_ridges(image), segment_ridges(decode(data)), 32)
        assert inspect(data).accounting.total_bytes == len(data)
        if fallback:
            assert result["constraints_met"]
        else:
            assert not inspect(data).accounting.png_tiles
    data, result = refine_balanced(image, Controls(32, 5, 25, max_iterations=0), exact)
    assert not result["constraints_met"] and result["stop_reason"] == "iteration_limit"


def test_balanced_no_work_when_already_valid():
    from evidenceguard.refinement import refine_balanced
    image = np.full((128, 128, 3), 190, np.uint8)
    _, result = refine_balanced(image)
    assert result["iterations"] == 0 and result["constraints_met"]
    assert result["controls"]["anchor"] is None


def test_balanced_trial_binding(tmp_path):
    from validation.revalidate import directional_protocol
    from evidenceguard import trials
    from PIL import Image
    import json

    image = np.random.default_rng(3).integers(130, 180, (96, 128, 3), dtype=np.uint8)
    image[:, 21:24] = 60
    source = tmp_path/"sample.png"
    Image.fromarray(image).save(source)
    previous = trials.refine
    with directional_protocol(balanced=True):
        rows = list(trials.measure(source, None, tmp_path/"001", (45,), 64))
    assert trials.refine is previous
    for row in rows[-2:]:
        detail = json.loads((tmp_path/row["path"]).with_suffix(".json").read_text())
        assert detail["controls"]["policy"] == "median_repair_v1"
        assert detail["history"][-1]["original_scale"] >= 2


def test_unchanged_static_required():
    import pytest
    from validation.repair_comparison import check_controls
    row = dict(method="static", image="001", candidate="roi", sha256="a", encode_seconds=1)
    prior = dict(metadata=dict(settings={}), originals=[], candidates=[row])
    check_controls(prior, dict(prior, candidates=[dict(row, encode_seconds=2)]))
    with pytest.raises(ValueError, match="Baseline changed"):
        check_controls(prior, dict(prior, candidates=[dict(row, sha256="b")]))
