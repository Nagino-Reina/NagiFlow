"""Minimal frozen MLT worker with no PySide6 or application UI imports."""

import argparse
from multiprocessing import freeze_support
from pathlib import Path

from nagiflow_d1.mlt_worker import run


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--xml", type=Path, required=True)
    parser.add_argument("--buffer", type=Path, required=True)
    arguments = parser.parse_args()
    return run(arguments.native, arguments.xml, arguments.buffer)


if __name__ == "__main__":
    freeze_support()
    raise SystemExit(main())
