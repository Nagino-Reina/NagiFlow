"""The model formats that are a folder of several files, with the files
each holds."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FormatFile:
    name: str
    description: str


@dataclass(frozen=True)
class ModelFormat:
    name: str
    function: str
    files: tuple[FormatFile, ...]


MODEL_FORMATS = {
    format.name: format
    for format in (
        ModelFormat(
            name="gpt-sovits-v2",
            function="speech_synthesis",
            files=(
                FormatFile("gpt.ckpt", "The weights of the GPT stage"),
                FormatFile("sovits.pth", "The weights of the SoVITS stage"),
            ),
        ),
    )
}
