"""Write the OpenAPI description of the HTTP API to a file.

Usage: python -m nagiflow.api.export_openapi FILE
"""

import json
import sys
from pathlib import Path
from typing import Any

from nagiflow.api.app import create_app


def describe() -> dict[str, Any]:
    return create_app(interface_folder=None).openapi()


def render(description: dict[str, Any]) -> str:
    return json.dumps(description, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    Path(sys.argv[1]).write_text(render(describe()), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
