"""Windows job objects that end a module's whole process tree when closed."""

import ctypes
import sys
from ctypes import wintypes

if sys.platform != "win32":
    raise ImportError("nagiflow.modules.jobs requires Windows")

CREATE_SUSPENDED = 0x00000004
CREATE_NO_WINDOW = 0x08000000

_PROCESS_TERMINATE = 0x0001
_PROCESS_SET_QUOTA = 0x0100
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_THREAD_SUSPEND_RESUME = 0x0002
_TH32CS_SNAPTHREAD = 0x4
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
_JOB_OBJECT_BASIC_PROCESS_ID_LIST = 3
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
_INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value
_RESUME_FAILED = 0xFFFFFFFF
_MAX_LISTED_PROCESSES = 1024

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class _BasicLimitInformation(ctypes.Structure):
    _fields_ = (
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    )


class _IoCounters(ctypes.Structure):
    _fields_ = tuple(
        (name, ctypes.c_uint64)
        for name in (
            "ReadOperationCount",
            "WriteOperationCount",
            "OtherOperationCount",
            "ReadTransferCount",
            "WriteTransferCount",
            "OtherTransferCount",
        )
    )


class _ExtendedLimitInformation(ctypes.Structure):
    _fields_ = (
        ("BasicLimitInformation", _BasicLimitInformation),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    )


class _ProcessIdList(ctypes.Structure):
    _fields_ = (
        ("NumberOfAssignedProcesses", wintypes.DWORD),
        ("NumberOfProcessIdsInList", wintypes.DWORD),
        ("ProcessIdList", ctypes.c_size_t * _MAX_LISTED_PROCESSES),
    )


class _ThreadEntry(ctypes.Structure):
    _fields_ = (
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ThreadID", wintypes.DWORD),
        ("th32OwnerProcessID", wintypes.DWORD),
        ("tpBasePri", wintypes.LONG),
        ("tpDeltaPri", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
    )


_HANDLE = wintypes.HANDLE
for _name, _argtypes, _restype in (
    ("CreateJobObjectW", (ctypes.c_void_p, wintypes.LPCWSTR), _HANDLE),
    (
        "SetInformationJobObject",
        (_HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD),
        wintypes.BOOL,
    ),
    (
        "QueryInformationJobObject",
        (
            _HANDLE,
            ctypes.c_int,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ),
        wintypes.BOOL,
    ),
    ("AssignProcessToJobObject", (_HANDLE, _HANDLE), wintypes.BOOL),
    ("OpenProcess", (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD), _HANDLE),
    ("OpenThread", (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD), _HANDLE),
    ("ResumeThread", (_HANDLE,), wintypes.DWORD),
    ("CloseHandle", (_HANDLE,), wintypes.BOOL),
    ("CreateToolhelp32Snapshot", (wintypes.DWORD, wintypes.DWORD), _HANDLE),
    ("Thread32First", (_HANDLE, ctypes.POINTER(_ThreadEntry)), wintypes.BOOL),
    ("Thread32Next", (_HANDLE, ctypes.POINTER(_ThreadEntry)), wintypes.BOOL),
):
    _function = getattr(_kernel32, _name)
    _function.argtypes = _argtypes
    _function.restype = _restype


def _check(ok: object, what: str) -> None:
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error(), what)


class JobObject:
    """A job object whose processes all end when its handle is closed.

    The handle is not inheritable, so only this process can end the job, and the
    processes in it also end when this process is ended outright.
    """

    def __init__(self) -> None:
        handle = _kernel32.CreateJobObjectW(None, None)
        _check(handle, "CreateJobObjectW")
        self._handle: int | None = handle
        info = _ExtendedLimitInformation()
        info.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        try:
            _check(
                _kernel32.SetInformationJobObject(
                    handle,
                    _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                    ctypes.byref(info),
                    ctypes.sizeof(info),
                ),
                "SetInformationJobObject",
            )
        except OSError:
            self.close()
            raise

    @property
    def closed(self) -> bool:
        return self._handle is None

    def assign(self, pid: int) -> None:
        process = _kernel32.OpenProcess(
            _PROCESS_SET_QUOTA | _PROCESS_TERMINATE, False, pid
        )
        _check(process, f"OpenProcess {pid}")
        try:
            _check(
                _kernel32.AssignProcessToJobObject(self._require_handle(), process),
                f"AssignProcessToJobObject {pid}",
            )
        finally:
            _kernel32.CloseHandle(process)

    def process_ids(self) -> list[int]:
        info = _ProcessIdList()
        _check(
            _kernel32.QueryInformationJobObject(
                self._require_handle(),
                _JOB_OBJECT_BASIC_PROCESS_ID_LIST,
                ctypes.byref(info),
                ctypes.sizeof(info),
                None,
            ),
            "QueryInformationJobObject",
        )
        return [
            int(info.ProcessIdList[i]) for i in range(info.NumberOfProcessIdsInList)
        ]

    def close(self) -> None:
        """End every process in the job. Closing twice does nothing."""
        handle, self._handle = self._handle, None
        if handle is not None:
            _kernel32.CloseHandle(handle)

    def _require_handle(self) -> int:
        if self._handle is None:
            raise ValueError("the job object is closed")
        return self._handle


def resume_process(pid: int) -> int:
    """Resume every thread of a process started with CREATE_SUSPENDED.

    asyncio does not expose the thread handle that CreateProcess returns, so the
    threads are found through a Toolhelp snapshot.
    """
    snapshot = _kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPTHREAD, 0)
    if snapshot == _INVALID_HANDLE_VALUE:
        raise ctypes.WinError(ctypes.get_last_error(), "CreateToolhelp32Snapshot")
    resumed = 0
    try:
        entry = _ThreadEntry()
        entry.dwSize = ctypes.sizeof(entry)
        more = _kernel32.Thread32First(snapshot, ctypes.byref(entry))
        while more:
            if entry.th32OwnerProcessID == pid:
                thread = _kernel32.OpenThread(
                    _THREAD_SUSPEND_RESUME, False, entry.th32ThreadID
                )
                _check(thread, f"OpenThread {entry.th32ThreadID}")
                try:
                    if _kernel32.ResumeThread(thread) == _RESUME_FAILED:
                        raise ctypes.WinError(ctypes.get_last_error(), "ResumeThread")
                finally:
                    _kernel32.CloseHandle(thread)
                resumed += 1
            more = _kernel32.Thread32Next(snapshot, ctypes.byref(entry))
    finally:
        _kernel32.CloseHandle(snapshot)
    if resumed == 0:
        raise OSError(f"process {pid} has no thread to resume")
    return resumed
