import json

import numpy as np
import pytest

from evidenceguard.segmentation import Mask
from evidenceguard.structural import compare_masks


def compare(a, b):
    result = compare_masks(Mask(a, "annotation"), Mask(b, "inferred"), side=5)
    json.dumps(result, allow_nan=False)
    return result


def test_split_across_tiles():
    a = np.ones((1, 12), bool)
    b = a.copy()
    b[0, 5] = False
    r = compare(a, b)
    g = r["global"]
    assert g["mask"]["iou"] == pytest.approx(11 / 12)
    assert g["skeleton"]["dice"] == pytest.approx(22 / 23)
    assert g["errors"]["length"]["delta"] == -2
    assert g["errors"]["endpoints"]["absolute"] == 2
    assert g["errors"]["component_count"]["delta"] == g["errors"]["euler"]["delta"] == 1
    assert [t["mask"]["missing_pixels"] for t in r["tiles"]] == [0, 1, 0]
    assert r["tiles"][-1]["width"] == 2
    assert len(r["regions"]) == 2
    assert r["regions"][1]["reference"] is None


def test_broken_loop():
    ring = np.ones((13, 13), bool)
    ring[1:-1, 1:-1] = False
    broken = ring.copy()
    broken[0, 6] = False
    r = compare(ring, broken)
    assert r["global"]["errors"]["holes"]["delta"] == -1
    assert r["regions"][0]["errors"]["euler"]["delta"] == 1
    assert r["regions"][0]["errors"]["euler"]["relative"] is None
    assert r["regions"][0]["errors"]["endpoints"]["delta"] == 2


def test_branch_removal():
    a = np.zeros((11, 11), bool)
    a[5, :] = True
    b = a.copy()
    b[5:, 5] = True
    r = compare(b, a)
    assert r["global"]["errors"]["junctions"]["relative"] == 1
    assert r["regions"][0]["errors"]["length"]["absolute"] == 5
    assert r["regions"][0]["bbox_rc"] == [5, 0, 11, 11]


def test_equal_totals_hide_local_errors():
    a = np.zeros((15, 15), bool)
    a[1, :10] = a[13, :5] = True
    b = a[::-1].copy()
    r = compare(a, b)
    assert r["global"]["errors"]["length"]["absolute"] == 0
    assert [x["errors"]["length"]["delta"] for x in r["regions"]] == [-5, 5]
    assert [x["centroid_distance"] for x in r["regions"]] == [2.5, 2.5]
    assert sum(t["mask"]["false_positive_pixels"] for t in r["tiles"]) == 5


def test_absent():
    a = np.zeros((8, 10), bool)
    empty = compare(a, a)
    assert empty["global"]["mask"]["iou"] == empty["global"]["skeleton"]["dice"] == 1
    assert not empty["regions"]
    for x, y in ((a, ~a), (~a, a)):
        r = compare(x, y)
        assert r["global"]["mask"]["iou"] == r["global"]["skeleton"]["dice"] == 0
        assert r["regions"][0]["errors"]["area"]["absolute"] == 80
        assert r["regions"][0]["centroid_distance"] is None


def test_shifted_line():
    a = np.eye(9, dtype=bool)
    b = np.zeros_like(a)
    b[:-1, 1:] = np.eye(8, dtype=bool)
    r = compare(a, b)
    assert r["matching"]["missing"] == r["matching"]["false_positives"] == (1,)
    assert r["global"]["mask"]["missing_pixels"] == 9
    assert r["global"]["mask"]["false_positive_pixels"] == 8
    assert r["global"]["skeleton"]["dice"] == 0
