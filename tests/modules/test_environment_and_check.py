import io
import shutil
from pathlib import Path

import pytest

from nagiflow.modules import environment
from nagiflow.modules.check import check

TONE_SOURCE = Path(__file__).parent / "tone"


def test_a_stale_lock_file_stops_the_build(tmp_path):
    folder = tmp_path / "tone"
    shutil.copytree(TONE_SOURCE, folder, ignore=shutil.ignore_patterns(".venv"))
    pyproject = folder / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            'version = "1.0.0"', 'version = "1.0.1"'
        ),
        encoding="utf-8",
    )
    with pytest.raises(environment.EnvironmentBuildError, match="lockfile"):
        environment.build(folder, offline=True)


async def test_the_check_command_passes_the_test_module(tone_folder):
    report = io.StringIO()
    code = await check(tone_folder, offline=True, out=report)
    assert code == 0, report.getvalue()
    assert "FAIL" not in report.getvalue()
    assert "PASS  cancellation: error 1" in report.getvalue()
