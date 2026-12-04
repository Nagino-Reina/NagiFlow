import ctypes
import json
import shutil
from collections.abc import AsyncIterator, Callable
from ctypes import wintypes
from pathlib import Path
from typing import Any

import pytest

from nagiflow.modules import environment
from nagiflow.modules.declaration import Declaration, read_declaration
from nagiflow.modules.process import ModuleProcess

TONE_SOURCE = Path(__file__).parent / "tone"

_SYNCHRONIZE = 0x00100000
_PROCESS_TERMINATE = 0x0001
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_WAIT_TIMEOUT = 0x102

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
_kernel32.OpenProcess.restype = wintypes.HANDLE
_kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
_kernel32.WaitForSingleObject.restype = wintypes.DWORD
_kernel32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
_kernel32.TerminateProcess.restype = wintypes.BOOL
_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)


def _alive(pid: int) -> bool:
    handle = _kernel32.OpenProcess(
        _SYNCHRONIZE | _PROCESS_QUERY_LIMITED_INFORMATION, False, pid
    )
    if not handle:
        return False
    try:
        return _kernel32.WaitForSingleObject(handle, 0) == _WAIT_TIMEOUT
    finally:
        _kernel32.CloseHandle(handle)


def _kill(pid: int) -> None:
    handle = _kernel32.OpenProcess(_PROCESS_TERMINATE, False, pid)
    if handle:
        _kernel32.TerminateProcess(handle, 1)
        _kernel32.CloseHandle(handle)


@pytest.fixture
def alive() -> Callable[[int], bool]:
    return _alive


@pytest.fixture
def kill() -> Callable[[int], None]:
    return _kill


@pytest.fixture(scope="session")
def tone_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of the test module with its environment built offline."""
    folder = tmp_path_factory.mktemp("modules") / "tone"
    shutil.copytree(
        TONE_SOURCE, folder, ignore=shutil.ignore_patterns(".venv", "__pycache__")
    )
    environment.build(folder, offline=True)
    return folder


@pytest.fixture
def tone(tone_folder: Path) -> Declaration:
    return read_declaration(tone_folder)


@pytest.fixture
def write_declaration(tmp_path: Path) -> Callable[..., Path]:
    """Write a variant of the test module's declaration into a new folder."""

    def write(
        folder_name: str = "variant", remove: tuple[str, ...] = (), **changes: Any
    ) -> Path:
        content = json.loads((TONE_SOURCE / "module.json").read_text(encoding="utf-8"))
        content.update(changes)
        for key in remove:
            del content[key]
        folder = tmp_path / folder_name
        folder.mkdir(parents=True)
        (folder / "module.json").write_text(json.dumps(content), encoding="utf-8")
        return folder

    return write


@pytest.fixture
async def start_module(
    tone: Declaration, tone_folder: Path, tmp_path: Path
) -> AsyncIterator[Callable[..., Any]]:
    started: list[ModuleProcess] = []

    async def start(
        declaration: Declaration | None = None, **options: Any
    ) -> ModuleProcess:
        module = await ModuleProcess.start(
            declaration or tone,
            environment.interpreter(tone_folder),
            tmp_path / "logs" / "tone.log",
            **options,
        )
        started.append(module)
        return module

    yield start
    for module in started:
        await module.terminate()
