import json

import numpy as np
from PIL import Image

from evidenceguard import trials
from evidenceguard.segmentation import segment
from validation import cfd
from validation.revalidate import HELD_OUT, directional_protocol


def test_separate_images():
    assert len(set(HELD_OUT)) == 12
    assert not set(HELD_OUT).intersection(cfd.IDS)
    assert all(int(i) % 2 == 0 and i != "042" for i in HELD_OUT)


def test_directional_replay(tmp_path):
    image = np.full((96, 128), 180, np.uint8)
    image[10:14, 10:14] = 50
    image[10:85, 90:93] = 55
    src = tmp_path/"input.png"
    label = tmp_path/"gt.png"
    Image.fromarray(image).save(src)
    Image.fromarray((image < 100).astype(np.uint8)*255).save(label)
    assert segment(image).pixels[11, 11]
    with directional_protocol():
        assert not trials.segment(image).pixels[11, 11]
        rows = list(trials.measure(src, label, tmp_path/"001", (45,), 64))
        assert len(rows) == 6
        for row in rows:
            saved = json.loads((tmp_path/row["path"]).with_suffix(".json").read_text())
            assert saved["verification"]["settings"]["detector"] == "directional"
            assert row["annotation_vs_original_missing_pixels"] >= 16
    assert trials.segment is segment
