"""Whether the data folder is somewhere a database should not be."""

import ctypes
import sys
from pathlib import Path

DRIVE_REMOTE = 4
CF_SYNC_ROOT_INFO_BASIC = 0


def location_warnings(folder: Path) -> list[str]:
    """`network_drive` when the folder is on a drive of another computer,
    `cloud_folder` when it is under a folder a program keeps in step with a
    cloud service. A program that registers no sync root is not recognised."""
    if sys.platform != "win32":
        return []
    found = []
    resolved = folder.resolve()
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        if kernel.GetDriveTypeW(ctypes.c_wchar_p(resolved.anchor)) == DRIVE_REMOTE:
            found.append("network_drive")
    except OSError:
        pass
    try:
        cloud = ctypes.WinDLL("cldapi")
        information = ctypes.create_string_buffer(64)
        returned = ctypes.c_ulong(0)
        result = cloud.CfGetSyncRootInfoByPath(
            ctypes.c_wchar_p(str(resolved)),
            ctypes.c_int(CF_SYNC_ROOT_INFO_BASIC),
            information,
            ctypes.c_ulong(len(information)),
            ctypes.byref(returned),
        )
        if result == 0:
            found.append("cloud_folder")
    except OSError, AttributeError:
        pass
    return found
