import math

import numpy as np
import pytest

from evidenceguard.fingerprint import fingerprint
from evidenceguard.segmentation import Mask, segment


def measure(binary):
    return fingerprint(Mask(binary, "annotation"))


def test_empty():
    f = measure(np.zeros((6, 7), bool))
    assert f.components == ()
    assert f.area == f.perimeter == f.component_count == f.euler == f.holes == 0
    assert f.length == f.junctions == f.endpoints == 0


def test_singleton():
    f = measure(np.ones((1, 1), bool))
    assert (f.area, f.perimeter, f.length, f.endpoints) == (1, 4, 0, 0)
    assert f.components[0].eccentricity == 0


def test_border_line():
    f = measure(np.ones((1, 12), bool))
    assert (f.component_count, f.euler, f.holes) == (1, 1, 0)
    assert (f.area, f.perimeter, f.length, f.endpoints, f.junctions) == (12, 26, 11, 2, 0)
    p = f.components[0]
    assert p.extent == p.eccentricity == 1
    assert p.bbox_rc == (0, 0, 1, 12)
    assert p.centroid_rc == (0, 5.5)


def test_diagonal():
    f = measure(np.eye(9, dtype=bool))
    assert f.length == pytest.approx(8 * math.sqrt(2))
    assert (f.endpoints, f.component_count, f.euler) == (2, 1, 1)


@pytest.mark.parametrize("cross", [False, True])
def test_branch(cross):
    binary = np.zeros((11, 11), bool)
    binary[5, :] = True
    binary[0 if cross else 5:, 5] = True
    f = measure(binary)
    assert f.junctions == 1
    assert f.endpoints == (4 if cross else 3)
    assert f.length == (20 if cross else 15)


def test_ring_with_island():
    binary = np.ones((13, 13), bool)
    binary[1:-1, 1:-1] = False
    binary[6, 6] = True
    f = measure(binary)
    assert (f.component_count, f.holes, f.euler) == (2, 1, 1)
    assert (f.area, f.perimeter) == (49, 100)
    assert f.components[0].euler == 0
    assert f.junctions == f.endpoints == 0
    assert f.source == "annotation"


def test_inferred(crack):
    mask = segment(crack)
    before = mask.pixels.copy()
    f = fingerprint(mask)
    assert f.source == "inferred"
    assert (f.component_count, f.junctions, f.endpoints) == (1, 1, 3)
    np.testing.assert_array_equal(mask.pixels, before)
