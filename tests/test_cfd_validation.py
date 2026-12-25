import numpy as np
import pytest

from validation.cfd import binary, pixel_scores
from validation.report import aggregate, retention
from evidenceguard.protocol import METHODS


def test_labels_preserve_narrow_cracks_exclude_enclosed_surface():
    labels = np.tile([1, 2, 3, 4], (320, 120))
    np.testing.assert_array_equal(binary(labels)[0, :4], [False, True, False, True])
    with pytest.raises(ValueError):
        binary(labels.T)
    labels[0, 0] = 0
    with pytest.raises(ValueError):
        binary(labels)


def test_retention_detects_replacement_at_equal_iou():
    truth = np.array([True, True, False, False])
    original = np.array([True, False, False, False])
    rebuilt = np.array([False, True, False, False])
    assert pixel_scores(truth, original) == pixel_scores(truth, rebuilt)
    assert retention(truth, original, rebuilt) == {"crack_retained": 0., "background_retained": 1.}
    assert retention(truth, ~truth, rebuilt) == {"crack_retained": None, "background_retained": None}


def test_paired_means_exclude_partial_coverage():
    rows = []
    for method in METHODS:
        for image, size in (("001", 100), ("011", 300)):
            row = dict(method=method, image=image, cap=32768, profile=None, total_bytes=size,
                       feasible=not (image == "011" and method == "adaptive"))
            for k in ("mask_iou", "skeleton_dice", "component_f1", "gt_iou", "gt_recall",
                      "gt_precision", "gt_dice", "gt_iou_change", "crack_retained", "background_retained", "ssim"):
                row[k] = 1
            rows.append(row)
    results = aggregate(rows)
    assert results[0]["available_total_bytes"] == 200
    assert results[0]["common_total_bytes"] == 100
    assert results[3]["feasible"] == 1
    assert results[4]["common_total_bytes"] is None
