import numpy as np
import pytest

from evidenceguard.container import decode, encode, inspect
from evidenceguard.directional import RidgeSettings, segment_ridges
from evidenceguard.efficiency import compact, refine_efficient
from evidenceguard.policy import Limits
from evidenceguard.refinement import Controls
from evidenceguard.structural import compare_masks


def test_verified_png_replacement():
    image = np.random.default_rng(115).integers(125, 170, (64,128,3), dtype=np.uint8)
    image.flags.writeable = False
    source = encode(image,64,[None,None])
    settings = RidgeSettings(min_span=200)
    out, stats = compact(image, source, Controls(), Limits(), settings)
    assert len(out) < len(source)
    assert inspect(out).accounting.png_tiles == 0
    assert stats["probes"][0]["accepted"]
    assert not segment_ridges(decode(out), settings).pixels.any()
    with pytest.raises(ValueError):
        compact(image, source, Controls(), Limits(), settings, -1)


def test_reject_and_retain_strict_mask():
    image = np.random.default_rng(12).integers(120,180,(128,128),dtype=np.uint8)
    image[:, 36:39] = 50
    before = segment_ridges(image)
    source = encode(image,64,[None]*4)
    controls = Controls(64,5,5,ceiling=5)
    strict = Limits(1.,1.,0)
    out, stats = compact(image,source,controls,strict,RidgeSettings(),3)
    assert not stats["probes"][0]["accepted"]
    assert len(stats["probes"]) <= 3
    assert len(out) <= len(source)
    np.testing.assert_array_equal(segment_ridges(decode(out)).pixels,before.pixels)
    data, r = refine_efficient(image,controls,strict)
    assert r["verification"] == compare_masks(before,segment_ridges(decode(data)),64)
    assert r["accounting"]["total_bytes"] == len(data)


def test_entropy_only_same_pixels():
    image = np.full((64,128,3), 177, np.uint8)
    d = encode(image,64,[45,75])
    out, info = compact(image,d,Controls(),Limits(),RidgeSettings(),0)
    np.testing.assert_array_equal(decode(out),decode(d))
    assert info["entropy_saved"] == len(d)-len(out) > 0
    assert not info["probes"]


def test_replay_guard():
    from validation.efficiency import check_reduction
    old = dict(total_bytes=500, png_tiles=2, pass_standard=True, pass_relaxed=True)
    check_reduction(old, dict(old, total_bytes=450, png_tiles=1))
    for change in (dict(total_bytes=501), dict(png_tiles=3), dict(pass_standard=False)):
        with pytest.raises(ValueError):
            check_reduction(old, dict(old, **change))


def test_missing_method_has_no_common_mean():
    from validation.efficiency_summary import summarize
    row = dict(image="001",candidate="x",pass_standard=True,source_ratio=.9,
               png_tiles=2,total_bytes=100,gt_iou=.5,ssim=.99)
    points = [dict(image="001", candidate="x", method="adaptive",profile="standard",feasible=True)]
    summary = summarize([row], points, "fixture", "new")
    assert all(r["common_bytes"] is None for r in summary)
    assert summary[-1]["png_tiles"] == 2
