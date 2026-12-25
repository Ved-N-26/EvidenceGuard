import pytest
from pydantic import TypeAdapter, ValidationError

from evidenceguard.contracts import Job, inputs

ID = "a" * 32
schema = TypeAdapter(Job)


def test_defaults_and_round_trip():
    job = schema.validate_python(dict(kind="adaptive", image_id=ID, controls={"quality": 22}))
    assert job.controls.quality == 22 and job.controls.step == 10
    assert schema.validate_json(job.model_dump_json()) == job
    assert inputs(job) == [ID]
    batch = schema.validate_python(dict(kind="benchmark", image_ids=[ID], annotation_ids=[ID]))
    assert inputs(batch) == [ID, ID]


@pytest.mark.parametrize("request_data", [
    dict(kind="jpeg", image_id="../file"), dict(kind="jpeg", image_id=ID, quality=True),
    dict(kind="uniform", image_id=ID, tile_size=0), dict(kind="jpeg", image_id=ID, path="x"),
    dict(kind="benchmark", image_ids=[ID], annotation_ids=[]),
    dict(kind="adaptive", image_id=ID, controls={"step": 0}),
    dict(kind="analysis", image_id=ID, settings={"bad": 1}),
    dict(kind="adaptive", image_id=ID, limits={"max_length_error": -1}),
])
def test_bad_request(request_data):
    with pytest.raises(ValidationError):
        schema.validate_python(request_data)
