from io import BytesIO
import json

import numpy as np
from PIL import Image
from pydantic import TypeAdapter
import pytest

from evidenceguard.contracts import Job, inputs
from evidenceguard.container import decode
from evidenceguard.images import load_image
from evidenceguard.jobs import encoded, process, upload
from evidenceguard.storage import Catalog


@pytest.fixture
def sample(tmp_path, crack):
    db = Catalog(tmp_path)
    buf = BytesIO()
    Image.fromarray(crack).save(buf, format="PNG")
    raw = buf.getvalue()
    img = upload(db, BytesIO(raw), "../source.png")
    assert img["name"] == "source.png" and (db.images / img["id"]).read_bytes() == raw
    return db, img["id"]


def submit(db, **values):
    job = TypeAdapter(Job).validate_python(values)
    key = db.create(job.model_dump(), inputs(job))
    process(db, key, job)
    return db.run(key)


@pytest.mark.parametrize("kind", ["jpeg", "uniform", "static", "adaptive"])
def test_compression_and_verify(sample, kind):
    db, image_id = sample
    row = submit(db, kind=kind, image_id=image_id)
    assert row["status"] == "completed"
    path = encoded(db, row["id"])
    assert row["summary"]["encoded_bytes"] == path.stat().st_size
    expected = load_image(path) if kind == "jpeg" else decode(path.read_bytes())
    np.testing.assert_array_equal(load_image(db.artifact(row["id"], "reconstruction.png")), expected)
    check = submit(db, kind="verify", image_id=image_id, reconstruction_id=row["id"])
    assert check["status"] == "completed"
    assert "mask" in check["summary"]


def test_analysis_failure_and_batch(sample):
    db, key = sample
    a = submit(db, kind="analysis", image_id=key)
    assert a["summary"]["source"] == "inferred"
    failed = submit(db, kind="analysis", image_id=key, annotation_id=key)
    assert failed["status"] == "failed" and failed["artifacts"] == []
    batch = submit(db, kind="benchmark", image_ids=[key], qualities=[65], caps=[10000])
    assert batch["summary"] == {"candidates": 6, "selections": 12}
    assert db.artifact(batch["id"], "budget.svg").is_file()
    assert len(json.loads(db.artifact(batch["id"], "results.json").read_text())["candidates"]) == 6


def test_unmet(sample):
    db, key = sample
    row = submit(db, kind="adaptive", image_id=key,
                 controls=dict(quality=5, roi_quality=5, max_iterations=0))
    assert row["status"] == "completed"
    assert row["summary"]["constraints_met"] is False
    assert row["summary"]["stop_reason"] == "iteration_limit"
