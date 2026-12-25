import numpy as np
import pytest

from evidenceguard.matching import match
from evidenceguard.segmentation import Mask


def compare(a, b, cutoff=0.1):
    return match(Mask(a, "annotation"), Mask(b, "inferred"), cutoff)


def test_split_and_merge():
    line = np.ones((1, 11), bool)
    broken = line.copy()
    broken[0, 6] = False
    split = compare(line, broken)
    assert split.splits == {1: [1, 2]} and not split.merges
    assert split.pairs[0].iou == pytest.approx(6 / 11)
    assert split.false_positives == (2,) and not split.missing
    assert (split.precision, split.recall, split.f1) == (0.5, 1, 2 / 3)
    merge = compare(broken, line)
    assert merge.merges == {1: [1, 2]} and merge.missing == (2,)


def test_displacement_threshold_and_no_overlap():
    a = np.zeros((6, 10), bool)
    a[0, :6] = True
    b = np.roll(a, 2, axis=1)
    assert compare(a, b, 0.5).pairs[0].iou == 0.5
    assert not compare(a, b, 0.51).pairs
    shifted = compare(a, np.roll(a, 1, axis=0))
    assert shifted.missing == shifted.false_positives == (1,)
    assert shifted.f1 == 0


def test_optimal_assignment_avoids_greedy_loss():
    # A overlaps X and Y, B only overlaps X. A-X has the largest overlap.
    a = np.zeros((7, 12), bool)
    a[0, :] = True
    a[6, :3] = True
    b = np.zeros_like(a)
    b[0, :8] = b[:, 0] = b[6, :3] = b[0, 9:] = True
    result = compare(a, b)
    assert [(p.reference, p.reconstructed) for p in result.pairs] == [(1, 2), (2, 1)]
    assert result.f1 == 1
    assert result.splits and result.merges


def test_empty():
    a = np.zeros((3, 3), bool)
    empty = compare(a, a)
    assert empty.f1 == 1 and empty.precision is empty.recall is None
    assert compare(~a, a).missing == (1,)
    assert compare(a, ~a).false_positives == (1,)


@pytest.mark.parametrize("cutoff", [0, -1, 1.1, np.nan, True])
def test_invalid(cutoff):
    a = np.zeros((3, 3), bool)
    with pytest.raises(ValueError):
        compare(a, a, cutoff)
    with pytest.raises(ValueError):
        compare(a, a[:1])
