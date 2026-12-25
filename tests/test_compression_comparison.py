from copy import deepcopy

import pytest

from validation.compression_comparison import paired


def test_paired_only_when_both_eligible():
    fields = ("revision", "foreground", "images", "qualities", "caps", "tile_size", "margin",
              "min_component_iou", "profiles", "retention")
    stream = dict(image="001", method="jpeg", candidate="jpeg-full-q075", sha256="a")
    point = dict(**stream, profile="standard", feasible=True, total_bytes=50, pass_standard=True, gt_iou=.4)
    old = dict(metadata=dict.fromkeys(fields, 1), candidates=[stream], selections=[point])
    new = deepcopy(old)
    assert paired(old, new)[0]["delta_bytes"] == 0
    new["selections"][0].update(feasible=False, total_bytes=None, candidate=None)
    assert paired(old, new)[0]["delta_bytes"] is None
    new["candidates"][0]["sha256"] = "b"
    with pytest.raises(ValueError, match="bytes changed"):
        paired(old, new)
    new["metadata"]["margin"] = 9
    with pytest.raises(ValueError, match="Protocol mismatch"):
        paired(old, new)


def test_residual_context():
    import numpy as np
    from validation.residuals import context

    image = np.full((90, 90, 3), 180, np.uint8)
    blank = image.copy()
    image[:, 44:47] = 50
    assert context(image, image)["mask_changes"] == 0
    result = context(image, blank)
    assert result["mask_changes"] > 0
    assert result["unchanged_neighborhood"] == 0
