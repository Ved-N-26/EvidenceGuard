from xml.etree import ElementTree

import pytest

from evidenceguard.figures import chart
from evidenceguard.protocol import selections


@pytest.mark.parametrize("mode", ["budget", "threshold"])
def test_chart(tmp_path, mode):
    point = dict(image="x & y", method="jpeg", candidate="q", total_bytes=1245,
                 mask_iou=0.9, skeleton_dice=0.77, component_f1=1,
                 pass_standard=False, pass_relaxed=True, psnr_db=31, ssim=.9, encode_seconds=1)
    path = tmp_path / "results.svg"
    chart(selections([point], (1000, 1500)), mode, path)
    root = ElementTree.parse(path).getroot()
    text = " ".join(root.itertext())
    assert "No fit" in text and "1,245 B" in text and "x & y" in text
    if mode == "budget":
        assert "0.770" in text
    with pytest.raises(FileExistsError):
        chart(selections([point], (1500,)), mode, path)
