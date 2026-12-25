import numpy as np
import pytest

from validation.deepcrack import sample, truth_mask


def test_fixed_independent_sample():
    keys = [f"{i:03}" for i in reversed(range(237))]
    chosen = sample(keys)
    assert len(set(chosen)) == 24
    assert chosen[0] == "004" and chosen[-1] == "232"
    assert chosen == sample(sorted(keys))
    with pytest.raises(ValueError):
        sample(["a"]*24)


def test_deepcrack_labels():
    image = np.zeros((2, 3, 3), dtype=np.uint8)
    mask = np.array([[0, 255, 0], [255, 0, 0]], dtype=np.uint8)
    np.testing.assert_array_equal(truth_mask(image, mask), mask.astype(bool))
    for invalid in (mask.T, mask//255, np.zeros_like(mask)):
        with pytest.raises(ValueError):
            truth_mask(image, invalid)


def test_compare_only_joint_successes():
    from validation.deepcrack_summary import compare_sizes

    rows = [dict(image=i, profile="standard", method=m, total_bytes=v, feasible=v is not None)
            for i, m, v in [("a", "adaptive", 10), ("a", "jpeg", 20),
                            ("b", "adaptive", 100), ("b", "jpeg", None)]]
    result = compare_sizes(rows, "standard", "jpeg")
    assert result["common"] == result["smaller"] == 1
    assert result["adaptive_bytes"] == 10
    assert compare_sizes(rows, "relaxed", "jpeg")["baseline_bytes"] is None
