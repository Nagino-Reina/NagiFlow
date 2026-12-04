"""Building a module's environment with uv and finding its interpreter."""

import os
import shutil
import subprocess
from pathlib import Path


class EnvironmentBuildError(RuntimeError):
    pass


def interpreter(folder: Path) -> Path:
    """The interpreter of the environment that uv builds in a module folder."""
    path = Path(folder) / ".venv" / "Scripts" / "python.exe"
    if not path.is_file():
        raise EnvironmentBuildError(
            f"{path} does not exist; build the environment first"
        )
    return path


def build(folder: Path, *, offline: bool = False, uv: str | None = None) -> Path:
    """Run `uv sync --locked` in the module folder and return its interpreter.

    With offline, uv uses only what it has cached.
    """
    executable = uv or shutil.which("uv")
    if executable is None:
        raise EnvironmentBuildError("uv was not found on PATH")
    command = [executable, "sync", "--locked"]
    if offline:
        command.append("--offline")
    environment = dict(os.environ)
    # Both would point uv at an environment other than the module folder's .venv.
    environment.pop("UV_PROJECT_ENVIRONMENT", None)
    environment.pop("VIRTUAL_ENV", None)
    completed = subprocess.run(
        command,
        cwd=folder,
        env=environment,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", "replace").strip()
        raise EnvironmentBuildError(
            f"uv sync failed in {folder} with exit code {completed.returncode}: {detail}"
        )
    return interpreter(folder)
