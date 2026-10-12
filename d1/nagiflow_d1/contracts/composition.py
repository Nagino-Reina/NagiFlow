"""Canonical fixed 30 fps composition contract; no provider or UI imports."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Layer(StrictModel):
    asset_id: str
    kind: Literal["video", "image", "audio"]
    start: int = Field(default=0, ge=0)
    source_in: int = Field(default=0, ge=0)
    duration: int = Field(ge=1, le=18000)
    gain_db: float = Field(default=0.0, ge=-60, le=12)
    opacity: float = Field(default=1.0, ge=0, le=1)
    fade_in: int = Field(default=0, ge=0)
    fade_out: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def check_fades(self):
        if self.fade_in + self.fade_out > self.duration:
            raise ValueError("Fades overlap outside the clip duration")
        if self.kind != "audio" and self.gain_db != 0:
            raise ValueError("Audio gain applies only to audio layers")
        if self.kind == "audio" and self.opacity != 1:
            raise ValueError("Opacity applies only to visual layers")
        return self


class Caption(StrictModel):
    text: str = Field(min_length=1, max_length=1000)
    start: int = Field(ge=0)
    duration: int = Field(ge=1)
    family: Literal["Microsoft JhengHei"] = "Microsoft JhengHei"
    size: int = Field(default=22, ge=8, le=128)


class Composition(StrictModel):
    schema_version: Literal[1] = 1
    width: int = Field(default=320, ge=16, le=1920)
    height: int = Field(default=180, ge=16, le=1080)
    fps_num: Literal[30] = 30
    fps_den: Literal[1] = 1
    duration: int = Field(ge=1, le=18000)
    layers: list[Layer] = Field(min_length=1, max_length=128)
    captions: list[Caption] = Field(default_factory=list, max_length=1000)

    @model_validator(mode="after")
    def check_ranges(self):
        if self.width % 2 or self.height % 2:
            raise ValueError("Proof composition dimensions must be even")
        if any(layer.start + layer.duration > self.duration for layer in self.layers):
            raise ValueError("Layer extends beyond the half-open sequence range")
        if any(
            caption.start + caption.duration > self.duration
            for caption in self.captions
        ):
            raise ValueError("Caption extends beyond the sequence range")
        return self


def preview_dimensions(composition: Composition, quality: Literal["full", "proxy"]):
    if quality == "full":
        return composition.width, composition.height
    scale = min(1.0, 640 / composition.width, 360 / composition.height)
    return (
        max(16, 2 * round(composition.width * scale / 2)),
        max(16, 2 * round(composition.height * scale / 2)),
    )
