"""Regenerate the bounded D1 JSON Schemas from their strict Python models."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "d1"))

from nagiflow_d1.contracts import media  # noqa: E402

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
    print(f"Generated {len(MODELS)} D1 contract schemas")


if __name__ == "__main__":
    main()
