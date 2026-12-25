import json

import numpy as np
import pytest

from evidenceguard.container import decode, encode, inspect
from evidenceguard.policy import Limits, violations
from evidenceguard.refinement import Controls, refine
from evidenceguard.segmentation import segment
from evidenceguard.structural import compare_masks


def scene():
    image = np.full((96, 128), 190, np.uint8)
    image[4:28, 8:30] = np.arange(22, dtype=np.uint8) + 172
    image[np.arange(4, 28), np.arange(4, 28)] = 10
    return image


EXACT = Limits(1, 1, 0)


def test_bounded_failure_and_recheck(crack):
    c = Controls(32, 5, 5, step=1, max_iterations=2, fallback=False)
    data, r = refine(crack, c, EXACT)
    assert not r["constraints_met"] and r["stop_reason"] == "iteration_limit"
    assert len(r["history"]) == 3 and r["iterations"] == 2
    assert r["history"][0]["changes"] == []
    for row in r["history"][1:]:
        assert row["changes"]
        assert all(x["quality"] == x["previous"] + 1 for x in row["changes"])
    actual = compare_masks(segment(crack), segment(decode(data)), 32)
    assert r["verification"] == actual
    assert r["unmet"] == violations(actual, EXACT)
    assert r["accounting"]["total_bytes"] == len(data)
    json.dumps(r, allow_nan=False)


def test_no_refinement_needed():
    image = np.full((7, 7), 128, np.uint8)
    data, r = refine(image)
    assert r["iterations"] == 0 and r["constraints_met"]
    assert r["initial_qualities"] == [45]
    assert data == encode(image, 64, [45])


def test_local_fallback():
    image = scene()
    original = image.copy()
    c = Controls(32, 5, 10, margin=0, max_iterations=1)
    data, r = refine(image, c, EXACT)
    assert r["initial_qualities"] == [10] + [5] * 11
    assert r["final_qualities"] == [None] + [5] * 11
    assert r["constraints_met"] and r["iterations"] == 1
    assert r["unmet"] == {}
    assert r["history"][0]["violations"] and not r["history"][-1]["violations"]
    assert inspect(data).accounting.png_tiles == 1
    np.testing.assert_array_equal(decode(data)[:32, :32], image[:32, :32])
    np.testing.assert_array_equal(image, original)


def test_ceiling_and_determinism(crack):
    c = Controls(32, 5, 5, ceiling=7, step=10, max_iterations=6)
    first, r = refine(crack, c, EXACT)
    second, repeated = refine(crack, c, EXACT)
    assert first == second and r["history"] == repeated["history"]
    assert all(v["quality"] == 7 for v in r["history"][1]["changes"])
    assert any(v["quality"] is None for v in r["history"][2]["changes"])
    assert r["constraints_met"]
    assert r["final_qualities"] == [e.quality for e in inspect(first).entries]


@pytest.mark.parametrize("count,reason", [(0, "iteration_limit"), (3, "no_eligible_tiles")])
def test_stop_without_action(crack, count, reason):
    c = Controls(32, 5, 5, ceiling=5, max_iterations=count, fallback=False)
    data, r = refine(crack, c, EXACT)
    assert r["iterations"] == 0 and r["stop_reason"] == reason
    assert r["unmet"] and not r["constraints_met"]
    assert data == encode(crack, 32, [5] * 12)


def test_rgb_and_odd_edges(crack):
    rgb = np.dstack((crack, crack, crack))
    data, r = refine(rgb, Controls(31, 5, 5, ceiling=5), EXACT)
    assert r["constraints_met"]
    assert decode(data).shape == rgb.shape
    assert r["verification"] == compare_masks(segment(rgb), segment(decode(data)), 31)


@pytest.mark.parametrize("kw", [dict(quality=70), dict(roi_quality=101), dict(ceiling=64),
                                dict(max_iterations=-1), dict(max_iterations=101), dict(step=0),
                                dict(fallback=1), dict(min_iou=0), dict(tile_size=True)])
def test_bad_controls(kw):
    with pytest.raises(ValueError):
        Controls(**kw)


@pytest.mark.parametrize("rounds,met", [(1, False), (2, True)])
def test_actual_neighbor_after_png_at_seam(rounds, met):
    from evidenceguard.segmentation import Settings

    image = np.full((16, 48), 200, np.uint8)
    image[:, 15] = 130
    image[:, 16:32] = 175
    controls = Controls(16, 5, 5, margin=0, ceiling=5, max_iterations=rounds)
    settings = Settings(radius=2)
    data, result = refine(image, controls, settings=settings)
    first = result["history"][1]
    assert first["changes"] == [dict(tile=0, reason="direct", previous=5, quality=None)]
    assert first["violations"]
    assert result["constraints_met"] is met
    assert result["final_qualities"][-1] == 5
    if met:
        assert result["history"][2]["changes"] == [
            dict(tile=1, reason="neighbor", previous=5, quality=None)]
    else:
        assert result["stop_reason"] == "iteration_limit" and result["unmet"]
    np.testing.assert_array_equal(decode(data)[:, :16], image[:, :16])
    assert result["verification"] == compare_masks(segment(image, settings),
                                                   segment(decode(data), settings), 16)
