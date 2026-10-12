"""Regenerate the bounded D1 JSON Schemas from their strict Python models."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "d1"))

from nagiflow_d1.contracts import media, narration  # noqa: E402

MODELS = (
    "ArtifactResult",
    "AssetReference",
    "FrameDescriptor",
    "MediaSnapshot",
    "ModuleBinding",
    "ModuleManifest",
    "ProbeReport",
    "RenderRequest",
    "ReleaseResult",
)


def main():
    destination = Path(__file__).resolve().parent / "schemas"
    destination.mkdir(exist_ok=True)
    for name in MODELS:
        (destination / (name + ".json")).write_text(
            json.dumps(
                getattr(media, name).model_json_schema(), ensure_ascii=False, indent=2
            )
            + "\n",
            encoding="utf-8",
        )
    narration_models = tuple(dict.fromkeys(narration.SCHEMA_MODELS))
    narration_destination = destination / "narration"
    narration_destination.mkdir(exist_ok=True)
    for model in narration_models:
        (narration_destination / (model.__name__ + ".json")).write_text(
            json.dumps(model.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    (destination.parent / "narration-operations.json").write_text(
        json.dumps(
            narration.operation_catalogue().model_dump(mode="json"),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        f"Generated {len(MODELS)} media and {len(narration_models)} narration schemas"
    )


if __name__ == "__main__":
    main()
