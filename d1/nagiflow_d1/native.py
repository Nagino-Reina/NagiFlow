"""Isolated native MLT process adapter. GUI/core never load Shotcut's DLLs."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess


def contain(process: subprocess.Popen):
    """Keep native children in a Windows kill-on-owner-exit job."""
    if os.name == "nt":
        import win32api
        import win32job

        job = win32job.CreateJobObject(None, "")
        info = win32job.QueryInformationJobObject(
            job, win32job.JobObjectExtendedLimitInformation
        )
        info["BasicLimitInformation"]["LimitFlags"] = (
            win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        )
        win32job.SetInformationJobObject(
            job, win32job.JobObjectExtendedLimitInformation, info
        )
        child = win32api.OpenProcess(0x0100 | 0x0001, False, process.pid)
        try:
            win32job.AssignProcessToJobObject(job, child)
        except BaseException:
            process.kill()
            process.wait(timeout=5)
            raise
        finally:
            child.Close()
        process._containment_job = job


def runtime_env(runtime: Path) -> dict[str, str]:
    env = os.environ.copy()
    # PyInstaller and the host Qt installation must not select each other's DLLs/plugins.
    for key in ("QT_PLUGIN_PATH", "QML2_IMPORT_PATH", "QML_IMPORT_PATH", "PYTHONPATH"):
        env.pop(key, None)
    env["PATH"] = (
        str(runtime)
        + os.pathsep
        + str(Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32")
    )
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["QT_PLUGIN_PATH"] = str(runtime / "lib/qt6")
    env["QT_QPA_FONTDIR"] = str(
        Path(os.environ.get("SystemRoot", "C:/Windows")) / "Fonts"
    )
    return env


def melt_path(runtime: Path) -> Path:
    for name in ("qmelt.exe", "melt.exe"):
        path = runtime / name
        if path.is_file():
            return path
    raise FileNotFoundError("Verified native runtime has no qmelt.exe or melt.exe")


def start(runtime: Path, arguments: list[str]) -> subprocess.Popen:
    # Restore the default Windows DLL search path only while creating the external
    # process. Native dependencies live beside its executable. It is a child with
    # a distinct Qt build, not a plugin of the PySide6 process.
    import ctypes

    old_path = ctypes.create_unicode_buffer(32768)
    if os.name == "nt":
        ctypes.windll.kernel32.GetDllDirectoryW(len(old_path), old_path)
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    try:
        process = subprocess.Popen(
            [str(melt_path(runtime)), "-quiet", *arguments],
            cwd=runtime,
            env=runtime_env(runtime),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        contain(process)
        return process
    finally:
        if os.name == "nt":
            ctypes.windll.kernel32.SetDllDirectoryW(old_path.value or None)


def render_frame(
    runtime: Path,
    composition: Path,
    frame: int,
    width: int,
    height: int,
    *,
    control=None,
) -> bytes:
    process = start(
        runtime,
        [
            str(composition),
            f"in={frame}",
            f"out={frame}",
            "-consumer",
            "avformat:pipe:1",
            "f=rawvideo",
            "vcodec=rawvideo",
            "pix_fmt=rgba",
            "mlt_image_format=rgba",
            "an=1",
            "real_time=-1",
            "threads=1",
        ],
    )
    if control is not None:
        control.track_process(process)
    try:
        data, error = process.communicate(timeout=30)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        raise
    if process.returncode or len(data) != width * height * 4:
        raise RuntimeError(
            f"MLT frame failed ({process.returncode}, {len(data)} bytes): "
            + error.decode("utf-8", errors="replace")[-2000:]
        )
    return data


def export(runtime: Path, composition: Path, output: Path) -> subprocess.Popen:
    if output.exists():
        raise FileExistsError(output)
    return start(
        runtime,
        [
            str(composition),
            "-consumer",
            f"avformat:{output}",
            "f=matroska",
            "vcodec=ffv1",
            "acodec=pcm_s16le",
            "pix_fmt=bgra",
            "mlt_image_format=rgba",
            "ar=48000",
            "ac=1",
            "real_time=-1",
            "threads=1",
        ],
    )
