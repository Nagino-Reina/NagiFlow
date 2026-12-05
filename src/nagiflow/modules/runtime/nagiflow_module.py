"""Module side of the NagiFlow module protocol.

Standard library only, for Python 3.9 and later, so that it runs inside any
engine's environment. The backend puts this file's folder first on PYTHONPATH
when it starts a module; a module subclasses Module and calls serve().
"""

from __future__ import annotations

import enum
import json
import os
import queue
import sys
import threading
import time
import traceback
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, BinaryIO

PROTOCOL_VERSION = "2026-12-05"
MAX_LINE = 1024 * 1024


class ErrorCode(enum.IntEnum):
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    CANCELLED = 1
    OUT_OF_MEMORY = 2
    UNSUPPORTED_PROTOCOL_VERSION = 3
    NOT_LOADED = 4
    BUSY = 5
    UNSUPPORTED_MODEL = 6
    ENGINE_FAILED = 7


class ModuleError(Exception):
    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.code = int(code)
        self.message = message
        self.data = data

    def to_json(self) -> dict:
        error: dict = {"code": self.code, "message": self.message}
        if self.data is not None:
            error["data"] = self.data
        return error


def _reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not valid JSON")


def encode(message: dict) -> bytes:
    line = (
        json.dumps(
            message, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode("utf-8")
        + b"\n"
    )
    if len(line) > MAX_LINE:
        raise ValueError(f"a message of {len(line)} bytes exceeds {MAX_LINE} bytes")
    return line


def decode(line: bytes) -> dict:
    message = json.loads(line.decode("utf-8"), parse_constant=_reject_constant)
    if not isinstance(message, dict):
        raise ValueError("a message must be a JSON object")  # noqa: TRY004
    return message


class _Connection:
    def __init__(self, reader: BinaryIO, writer: BinaryIO) -> None:
        self._reader = reader
        self._writer = writer
        self._lock = threading.Lock()

    def readline(self) -> bytes:
        return self._reader.readline()

    def send(self, message: dict) -> None:
        data = encode(message)
        with self._lock:
            self._writer.write(data)
            self._writer.flush()

    def respond(self, request_id: Any, result: Any) -> None:
        self.send({"jsonrpc": "2.0", "id": request_id, "result": result})

    def respond_error(self, request_id: Any, error: ModuleError) -> None:
        self.send({"jsonrpc": "2.0", "id": request_id, "error": error.to_json()})


class Request:
    """A request in progress, as given to Module.run."""

    def __init__(self, connection: _Connection, request_id: int, params: dict) -> None:
        self.id = request_id
        self.params = params
        meta = params.get("_meta")
        self._token = meta.get("progressToken") if isinstance(meta, dict) else None
        self._connection = connection
        self._cancelled = threading.Event()

    @property
    def cancelled(self) -> bool:
        return self._cancelled.is_set()

    def check_cancelled(self) -> None:
        if self._cancelled.is_set():
            raise ModuleError(ErrorCode.CANCELLED, "Cancelled")

    def progress(
        self,
        progress: float,
        total: float | None = None,
        *,
        section: int | None = None,
        sections: int | None = None,
        message: str | None = None,
    ) -> None:
        if self._token is None:
            return
        params: dict = {"progressToken": self._token, "progress": progress}
        for key, value in (
            ("total", total),
            ("section", section),
            ("sections", sections),
            ("message", message),
        ):
            if value is not None:
                params[key] = value
        self._connection.send(
            {"jsonrpc": "2.0", "method": "notifications/progress", "params": params}
        )


class Module:
    """Base class of a module. Import the engine in load(), not before serve().
    The settings sent with initialize are in self.settings before load()."""

    name = ""
    version = ""
    settings: Mapping[str, Any] = MappingProxyType({})

    def load(self, budget: dict) -> str:
        """Load within budget["graphicsMemory"] and budget["systemMemory"] (MiB),
        warm up, and return the name of the mode chosen."""
        raise NotImplementedError

    def run(
        self, request: Request, function: str, parameters: dict, output_folder: str
    ) -> dict:
        """Write files into output_folder and return {"files": [...], "settings": {...}}.
        Call request.check_cancelled() at each point where the work can stop."""
        raise NotImplementedError


def take_standard_streams() -> _Connection:
    """Keep private copies of standard input and output for the messages, and
    point descriptors 0 and 1 at the null device, so that an engine's prints and
    reads cannot reach or block the messages."""
    fd_in = os.dup(0)
    fd_out = os.dup(1)
    os.set_inheritable(fd_in, False)
    os.set_inheritable(fd_out, False)
    null = os.open(os.devnull, os.O_RDWR)
    os.dup2(null, 0)
    os.dup2(null, 1)
    os.close(null)
    sys.stdin = open(os.devnull, encoding="utf-8")  # noqa: SIM115
    sys.stdout = open(os.devnull, "w", encoding="utf-8", errors="replace")  # noqa: SIM115
    return _Connection(os.fdopen(fd_in, "rb"), os.fdopen(fd_out, "wb"))


def serve(module: Module) -> None:
    """Answer the backend's requests until shutdown or the end of standard input."""
    _Server(module, take_standard_streams()).serve()


class _Server:
    def __init__(self, module: Module, connection: _Connection) -> None:
        self._module = module
        self._connection = connection
        self._queue: queue.Queue = queue.Queue()
        self._lock = threading.Lock()
        self._current: Request | None = None
        self._loaded = False

    def serve(self) -> None:
        threading.Thread(target=self._read, name="nagiflow-reader", daemon=True).start()
        while True:
            item = self._queue.get()
            if item is None:
                return
            method, request = item
            try:
                stop = self._handle(method, request)
            finally:
                with self._lock:
                    self._current = None
            if stop:
                return

    def _read(self) -> None:
        try:
            while True:
                line = self._connection.readline()
                if not line:
                    break
                self._receive(line)
        finally:
            with self._lock:
                current = self._current
            if current is not None:
                current._cancelled.set()
            self._queue.put(None)

    def _receive(self, line: bytes) -> None:
        try:
            message = decode(line)
        except ValueError as exc:
            self._connection.respond_error(
                None, ModuleError(ErrorCode.PARSE_ERROR, "Parse error", str(exc))
            )
            return
        method = message.get("method")
        request_id = message.get("id")
        params = message.get("params", {})
        if "id" not in message:
            if method == "notifications/cancelled" and isinstance(params, dict):
                self._cancel(params.get("requestId"))
            return
        valid_id = isinstance(request_id, int) and not isinstance(request_id, bool)
        if (
            message.get("jsonrpc") != "2.0"
            or not isinstance(method, str)
            or not valid_id
        ):
            self._connection.respond_error(
                request_id if valid_id else None,
                ModuleError(ErrorCode.INVALID_REQUEST, "Invalid request"),
            )
            return
        if not isinstance(params, dict):
            self._connection.respond_error(
                request_id,
                ModuleError(ErrorCode.INVALID_PARAMS, "params must be an object"),
            )
            return
        if method == "ping":
            self._connection.respond(request_id, {})
            return
        request = Request(self._connection, request_id, params)
        with self._lock:
            busy = self._current is not None
            if not busy:
                self._current = request
        if busy:
            self._connection.respond_error(
                request_id, ModuleError(ErrorCode.BUSY, "Busy")
            )
            return
        self._queue.put((method, request))

    def _cancel(self, request_id: Any) -> None:
        with self._lock:
            current = self._current
        if current is not None and current.id == request_id:
            current._cancelled.set()

    def _handle(self, method: str, request: Request) -> bool:
        try:
            if method == "initialize":
                result = self._initialize(request.params)
            elif method == "load":
                result = self._load(request.params)
            elif method == "run":
                result = self._run(request)
            elif method == "shutdown":
                self._connection.respond(request.id, {})
                return True
            else:
                raise ModuleError(
                    ErrorCode.METHOD_NOT_FOUND, "Method not found", method
                )
        except ModuleError as exc:
            self._connection.respond_error(request.id, exc)
        except MemoryError as exc:
            traceback.print_exc()
            self._connection.respond_error(
                request.id,
                ModuleError(
                    ErrorCode.OUT_OF_MEMORY, "Out of memory", {"detail": str(exc)}
                ),
            )
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self._connection.respond_error(
                request.id,
                ModuleError(
                    ErrorCode.ENGINE_FAILED,
                    "Engine failed",
                    {"detail": f"{type(exc).__name__}: {exc}"},
                ),
            )
        else:
            self._connection.respond(request.id, result)
        return False

    def _initialize(self, params: dict) -> dict:
        requested = params.get("protocolVersion")
        if requested != PROTOCOL_VERSION:
            raise ModuleError(
                ErrorCode.UNSUPPORTED_PROTOCOL_VERSION,
                "Unsupported protocol version",
                {"supported": [PROTOCOL_VERSION], "requested": requested},
            )
        settings = params.get("settings", {})
        if not isinstance(settings, dict):
            raise ModuleError(ErrorCode.INVALID_PARAMS, "settings must be an object")
        self._module.settings = settings
        return {
            "protocolVersion": PROTOCOL_VERSION,
            "name": self._module.name,
            "version": self._module.version,
        }

    def _load(self, params: dict) -> dict:
        budget = params.get("budget")
        if not isinstance(budget, dict) or not all(
            isinstance(budget.get(key), (int, float))
            for key in ("graphicsMemory", "systemMemory")
        ):
            raise ModuleError(
                ErrorCode.INVALID_PARAMS,
                "budget needs graphicsMemory and systemMemory in MiB",
            )
        started = time.monotonic()
        mode = self._module.load(budget)
        self._loaded = True
        return {"mode": mode, "seconds": round(time.monotonic() - started, 3)}

    def _run(self, request: Request) -> dict:
        if not self._loaded:
            raise ModuleError(ErrorCode.NOT_LOADED, "Not loaded")
        params = request.params
        function = params.get("function")
        parameters = params.get("parameters")
        output_folder = params.get("outputFolder")
        if not (
            isinstance(function, str)
            and isinstance(parameters, dict)
            and isinstance(output_folder, str)
        ):
            raise ModuleError(
                ErrorCode.INVALID_PARAMS,
                "run needs function, parameters and outputFolder",
            )
        return self._module.run(request, function, parameters, output_folder)
