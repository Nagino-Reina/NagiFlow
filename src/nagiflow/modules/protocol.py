"""Constants and message encoding shared by the backend and the module side."""

from pathlib import Path

from nagiflow.modules.runtime import nagiflow_module
from nagiflow.modules.runtime.nagiflow_module import (
    MAX_LINE,
    PROTOCOL_VERSION,
    ErrorCode,
    ModuleError,
    decode,
    encode,
)

SUPPORTED_VERSIONS = frozenset({PROTOCOL_VERSION})
RUNTIME_FOLDER = Path(nagiflow_module.__file__).resolve().parent

COMMON_PARAMETERS: dict[str, frozenset[str]] = {
    "speech_synthesis": frozenset(
        {"text", "language", "model", "reference", "speed", "seed", "readings"}
    ),
}

__all__ = [
    "COMMON_PARAMETERS",
    "MAX_LINE",
    "PROTOCOL_VERSION",
    "RUNTIME_FOLDER",
    "SUPPORTED_VERSIONS",
    "ErrorCode",
    "ModuleError",
    "decode",
    "encode",
]
