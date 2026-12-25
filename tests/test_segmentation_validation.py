import pytest

from validation.cfd import pixel_scores
from validation.segmentation import GRID, compare, RidgeSettings
import numpy as np


def test_paired_scoring_with_missed_crack():
    gt = np.array([[True, False]])
    base = dict(image="001", method="baseline", **pixel_scores(gt, np.ones_like(gt)))
    new = dict(image="001", method="directional", **pixel_scores(gt, np.zeros_like(gt)))
    summary = compare([base, new])
    assert summary["directional"]["gt_precision"] == 0
    assert summary["lower_recall"] == summary["empty_predictions"] == 1
    assert summary["higher_iou"] == 0
    assert summary["fp_reduction"] == 1
    with pytest.raises(ValueError):
        compare([base, dict(new, image="002")])


def test_search_space():
    assert len(set(GRID)) == 40
    assert RidgeSettings() in GRID
