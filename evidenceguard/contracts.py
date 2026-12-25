"""Local job request schemas. File references are catalog identifiers only."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from pydantic.dataclasses import dataclass
from evidenceguard.directional import RidgeSettings
from evidenceguard.policy import Limits
from evidenceguard.protocol import CAPS, QUALITIES
from evidenceguard.refinement import Controls
from evidenceguard.segmentation import Settings

ID = Annotated[str, Field(pattern="^[a-f0-9]{32}$")]
Quality = Annotated[int, Field(strict=True, ge=1, le=100)]
Side = Annotated[int, Field(strict=True, ge=1, le=65500)]
Margin = Annotated[int, Field(strict=True, ge=0, le=65500)]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


@dataclass(frozen=True, config=ConfigDict(extra="forbid", allow_inf_nan=False))
class Classic(Settings):
    """The original untagged detector contract."""


@dataclass(frozen=True, kw_only=True, config=ConfigDict(extra="forbid", allow_inf_nan=False))
class Directional(RidgeSettings):
    detector: Literal["directional"]


class Detection(Request):
    settings: Classic | Directional = Classic()


class Single(Detection):
    image_id: ID


class Analysis(Single):
    kind: Literal["analysis"]
    annotation_id: ID | None = None
    margin: Margin = 8


class JPEG(Single):
    kind: Literal["jpeg"]
    quality: Quality = 75


class Uniform(Single):
    kind: Literal["uniform"]
    quality: Quality | None = 75
    tile_size: Side = 64


class Static(Single):
    kind: Literal["static"]
    tile_size: Side = 64
    quality: Quality = 45
    roi_quality: Quality | None = 65
    margin: Margin = 8


class Adaptive(Single):
    kind: Literal["adaptive"]
    controls: Controls = Controls()
    limits: Limits = Limits()


class Verify(Single):
    kind: Literal["verify"]
    reconstruction_id: ID
    annotation_id: ID | None = None
    min_iou: float = Field(default=0.1, gt=0, le=1)
    tile_size: Side = 64


class Benchmark(Detection):
    kind: Literal["benchmark"]
    image_ids: list[ID] = Field(min_length=1, max_length=32)
    annotation_ids: list[ID] | None = None
    qualities: list[Quality] = Field(default_factory=lambda: list(QUALITIES), min_length=1, max_length=100)
    caps: list[Annotated[int, Field(strict=True, gt=0)]] = Field(
        default_factory=lambda: list(CAPS), min_length=1, max_length=32)
    tile_size: Side = 64

    @model_validator(mode="after")
    def aligned(self) -> Self:
        if self.annotation_ids is not None and len(self.annotation_ids) != len(self.image_ids):
            raise ValueError("Supply one annotation per input")
        return self


Job = Annotated[Analysis | JPEG | Uniform | Static | Adaptive | Verify | Benchmark,
                Field(discriminator="kind")]


def inputs(job: Job) -> list[str]:
    if isinstance(job, Benchmark):
        return job.image_ids + (job.annotation_ids or [])
    ids = [job.image_id]
    if isinstance(job, (Analysis, Verify)) and job.annotation_id:
        ids.append(job.annotation_id)
    return ids
