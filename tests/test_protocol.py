import pytest

from evidenceguard.protocol import selections


def point(name, size, score, passed=False, image="one"):
    return dict(image=image, method="jpeg", candidate=name, total_bytes=size,
                mask_iou=score, skeleton_dice=score, component_f1=1,
                pass_standard=passed, pass_relaxed=score >= .9, ssim=None,
                psnr_db="Infinity", encode_seconds=0.1)


def test_budget_and_threshold_differ():
    rows = [point("over", 101, 1, True), point("fits", 100, .95),
            point("small", 80, .92), point("other", 1, 1, True, "two")]
    result = selections(rows, (50, 100, 120))
    assert len(result) == 40
    assert not result[0]["feasible"] and result[0]["candidate"] is None
    assert result[1]["candidate"] == "fits" and result[1]["slack"] == 0
    assert result[2]["candidate"] == "over" and result[2]["slack"] == 19
    assert result[3]["candidate"] == "over"
    assert result[4]["candidate"] == "small"
    assert not result[5]["feasible"]
    assert result[20]["candidate"] == "other"


def test_stable_selection():
    rows = [point("z", 100, 1), point("b", 90, 1), point("a", 90, 1)]
    assert selections(rows, (100,)) == selections(rows[::-1], (100,))
    assert selections(rows, (100,))[0]["candidate"] == "a"
    assert not selections(rows, (100,))[1]["feasible"]


@pytest.mark.parametrize("caps", [(), (-1,), (2.5,), (True,)])
def test_bad_caps(caps):
    with pytest.raises(ValueError):
        selections([], caps)
