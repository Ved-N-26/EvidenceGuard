import numpy as np
import pytest

from evidenceguard.policy import Limits, targets, violations
from evidenceguard.segmentation import Mask, Settings, segment
from evidenceguard.structural import compare_masks
from evidenceguard.tiles import grid


def test_global_cancellation():
    a = np.zeros((20, 32), bool)
    a[2, :10] = a[15, :5] = True
    b = np.zeros_like(a)
    b[2, :5] = b[15, :10] = True
    report = compare_masks(Mask(a, "inferred"), Mask(b, "inferred"), 8)
    assert violations(report, Limits(0, 0, 4)) == {"region/0": ["length"], "region/1": ["length"]}
    assert not violations(report, Limits(0, 0, 5))


def test_missing_feature():
    a = np.eye(10, dtype=bool)
    report = compare_masks(Mask(a, "inferred"), Mask(~a & a, "inferred"))
    assert violations(report, Limits())["matching"] == ["missing"]


def test_neighbor_only_when_pixel_change_can_affect_exact_tile():
    # One dark column ends at a tile seam. Widening it in the next tile
    # suppresses the black top-hat response on both sides of the seam.
    original = np.full((8, 24), 200, np.uint8)
    original[:, 7] = 0
    rebuilt = original.copy()
    rebuilt[:, 8:10] = 0
    rebuilt[:, 23] = 199
    settings = Settings(radius=1)
    a, b = segment(original, settings), segment(rebuilt, settings)
    report = compare_masks(a, b, 8)
    failed = violations(report, Limits())
    boxes = list(grid(24, 8, 8))
    args = (a.pixels ^ b.pixels, original, rebuilt, 1)
    assert targets(report, failed, boxes, {0, 1, 2}, *args) == ([], [1])
    assert targets(report, failed, boxes, {2}, *args) == ([], [])
    assert targets(report, {}, boxes, {0, 1, 2}, *args) == ([], [])


def test_local_only():
    a = np.zeros((8, 24), bool)
    a[2, 1:6] = True
    b = a.copy()
    b[2, 5] = False
    report = compare_masks(Mask(a, "inferred"), Mask(b, "inferred"), 8)
    original = a.astype(np.uint8)
    rebuilt = b.astype(np.uint8)
    rebuilt[:, 8:] = 10
    assert targets(report, violations(report, Limits()), list(grid(24, 8, 8)),
                   {0, 1, 2}, a ^ b, original, rebuilt, 1) == ([0], [])


@pytest.mark.parametrize("options", [dict(min_mask_iou=-1), dict(min_skeleton_dice=1.1),
                                     dict(max_length_error=np.nan), dict(max_endpoint_error=-1),
                                     dict(max_topology_error=True), dict(max_junction_error=1.5)])
def test_bad_limits(options):
    with pytest.raises(ValueError):
        Limits(**options)
