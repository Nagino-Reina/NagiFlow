"""One running module process: start, messages, progress, cancelling and ending."""

import asyncio
import logging
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Self

from nagiflow.modules.declaration import Declaration, Function
from nagiflow.modules.jobs import (
    CREATE_NO_WINDOW,
    CREATE_SUSPENDED,
    JobObject,
    resume_process,
)
from nagiflow.modules.protocol import (
    MAX_LINE,
    RUNTIME_FOLDER,
    ErrorCode,
    ModuleError,
    decode,
    encode,
)

logger = logging.getLogger(__name__)

DEFAULT_START_LIMIT = 60.0
DEFAULT_CANCEL_MARGIN = 10.0
DEFAULT_SHUTDOWN_LIMIT = 10.0
DEFAULT_PING_LIMIT = 5.0
_UNMATCHED_KEPT = 100
_DRAIN_CHUNK = 65536

ProgressCallback = Callable[[dict[str, Any]], None]


class ModuleEnded(Exception):
    """The module process has ended, or the backend has ended it."""


class HandshakeMismatch(Exception):
    pass


class InvalidParameters(ValueError):
    pass


class InvalidResult(ValueError):
    pass


@dataclass(frozen=True)
class LoadResult:
    mode: str
    seconds: float


@dataclass(frozen=True)
class OutputFile:
    path: Path
    properties: dict[str, Any]


@dataclass(frozen=True)
class RunResult:
    files: tuple[OutputFile, ...]
    settings: dict[str, Any]


def module_environment(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    environment = dict(os.environ)
    environment.update(extra or {})
    environment["PYTHONIOENCODING"] = "utf-8"
    existing = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = str(RUNTIME_FOLDER) + (
        os.pathsep + existing if existing else ""
    )
    return environment


class ModuleProcess:
    """A module's process inside a job object of its own; use start()."""

    def __init__(
        self,
        declaration: Declaration,
        process: asyncio.subprocess.Process,
        job: JobObject,
        cancel_margin: float,
    ) -> None:
        self.declaration = declaration
        self._process = process
        self._job = job
        self._cancel_margin = cancel_margin
        self._next_id = 1
        self._next_token = 1
        self._pending: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self._progress: dict[str, ProgressCallback] = {}
        self._unmatched: asyncio.Queue[dict[str, Any]] = asyncio.Queue(_UNMATCHED_KEPT)
        self._write_lock = asyncio.Lock()
        self._closing = False
        self._ended: str | None = None
        self._reader = asyncio.get_running_loop().create_task(self._read())

    @classmethod
    async def start(
        cls,
        declaration: Declaration,
        interpreter: Path,
        log_path: Path,
        *,
        extra_env: Mapping[str, str] | None = None,
        cancel_margin: float = DEFAULT_CANCEL_MARGIN,
    ) -> Self:
        """Start suspended, assign to a new job object, then resume.

        The interpreter of a uv environment is a launcher that starts the real
        interpreter at once; only a process assigned before it runs keeps every
        process it starts inside the job.
        """
        job = JobObject()
        try:
            log_path = Path(log_path)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("ab") as log:  # noqa: ASYNC230
                process = await asyncio.create_subprocess_exec(
                    str(interpreter),
                    *declaration.start,
                    cwd=declaration.folder,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=log,
                    env=module_environment(extra_env),
                    creationflags=CREATE_SUSPENDED | CREATE_NO_WINDOW,
                    limit=MAX_LINE,
                )
            try:
                job.assign(process.pid)
                resume_process(process.pid)
            except BaseException:
                process.kill()
                await process.wait()
                raise
        except BaseException:
            job.close()
            raise
        return cls(declaration, process, job, cancel_margin)

    @property
    def pid(self) -> int:
        return self._process.pid

    @property
    def job(self) -> JobObject:
        return self._job

    @property
    def ended(self) -> str | None:
        """Why the process ended, or None while it runs."""
        return self._ended

    @property
    def returncode(self) -> int | None:
        return self._process.returncode

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.shutdown()

    async def initialize(
        self,
        *,
        settings: Mapping[str, Any] | None = None,
        timeout: float = DEFAULT_START_LIMIT,
    ) -> dict[str, Any]:
        try:
            result = await self.request(
                "initialize",
                {
                    "protocolVersion": self.declaration.protocol,
                    "settings": dict(settings or {}),
                },
                timeout=timeout,
            )
        except ModuleError:
            await self.terminate("initialize failed")
            raise
        expected = {
            "protocolVersion": self.declaration.protocol,
            "name": self.declaration.name,
            "version": self.declaration.version,
        }
        actual = (
            {key: result.get(key) for key in expected}
            if isinstance(result, dict)
            else result
        )
        if actual != expected:
            reason = (
                f"initialize answered {actual!r}; the declaration says {expected!r}"
            )
            await self.terminate(reason)
            raise HandshakeMismatch(reason)
        return result

    async def load(
        self, graphics_memory: int, system_memory: int, *, timeout: float | None = None
    ) -> LoadResult:
        result = await self.request(
            "load",
            {
                "budget": {
                    "graphicsMemory": graphics_memory,
                    "systemMemory": system_memory,
                }
            },
            timeout=timeout,
        )
        names = {mode.name for mode in self.declaration.modes}
        if (
            not isinstance(result, dict)
            or result.get("mode") not in names
            or not isinstance(result.get("seconds"), int | float)
        ):
            reason = f"load answered {result!r}, which names no mode of the declaration"
            await self.terminate(reason)
            raise ModuleEnded(reason)
        return LoadResult(result["mode"], float(result["seconds"]))

    async def run(
        self,
        function: str,
        parameters: dict[str, Any],
        output_folder: Path,
        *,
        on_progress: ProgressCallback | None = None,
        cancel: asyncio.Event | None = None,
    ) -> RunResult:
        """Run one request. Setting cancel sends notifications/cancelled; the
        module answers with ModuleError CANCELLED, or with its result if it had
        finished, or is ended after longest_step plus the cancel margin."""
        spec = self.declaration.functions.get(function)
        if spec is None:
            raise ValueError(
                f"module {self.declaration.name} does not provide {function}"
            )
        if problem := spec.parameter_errors(parameters):
            raise InvalidParameters(problem)
        folder = Path(output_folder)
        if not folder.is_dir() or any(folder.iterdir()):
            raise ValueError(f"{folder} must be an existing empty folder")
        token = f"run-{self._next_token}"
        self._next_token += 1
        if on_progress is not None:
            self._progress[token] = on_progress
        try:
            message = await self._run(function, parameters, folder, token, cancel)
        finally:
            self._progress.pop(token, None)
        return self._check_result(spec, self._result(message), folder)

    async def ping(self, *, timeout: float = DEFAULT_PING_LIMIT) -> None:
        await self.request("ping", timeout=timeout)

    async def shutdown(self, *, timeout: float = DEFAULT_SHUTDOWN_LIMIT) -> bool:
        """Ask the module to exit; end the job if it has not exited within timeout.

        Return whether the module answered and exited by itself in time.
        """
        clean = False
        if self._ended is None:
            self._closing = True
            loop = asyncio.get_running_loop()
            deadline = loop.time() + timeout
            try:
                await self.request("shutdown", timeout=timeout)
                await asyncio.wait_for(
                    self._process.wait(), max(0.0, deadline - loop.time())
                )
                clean = True
            except (ModuleEnded, ModuleError, TimeoutError) as exc:
                logger.warning(
                    "module %s did not shut down cleanly: %s",
                    self.declaration.name,
                    exc,
                )
        await self.terminate("shut down")
        return clean

    async def terminate(self, reason: str = "ended by the backend") -> None:
        """End the whole process tree at once by closing the job object."""
        self._end(reason)
        stdin = self._process.stdin
        if stdin is not None and not stdin.is_closing():
            stdin.close()
        await self._process.wait()
        await self._reader

    async def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float | None = None,
    ) -> Any:
        """Send any request and return its result; raise ModuleError for an error."""
        _, future = await self._send_request(method, params or {})
        return self._result(await self._await(future, method, timeout))

    async def send_line(self, data: bytes) -> None:
        """Write bytes as they are; checks of the protocol use it for broken lines."""
        if self._ended is not None:
            raise ModuleEnded(self._ended)
        stdin = self._process.stdin
        assert stdin is not None
        async with self._write_lock:
            try:
                stdin.write(data)
                await stdin.drain()
            except OSError as exc:
                reason = f"writing to the module failed: {exc}"
                self._end(reason)
                raise ModuleEnded(reason) from exc

    async def unmatched_response(self, *, timeout: float) -> dict[str, Any]:
        """The next response whose id matches no request, such as a parse error."""
        return await asyncio.wait_for(self._unmatched.get(), timeout)

    async def _run(
        self,
        function: str,
        parameters: dict[str, Any],
        folder: Path,
        token: str,
        cancel: asyncio.Event | None,
    ) -> dict[str, Any]:
        request_id, future = await self._send_request(
            "run",
            {
                "function": function,
                "parameters": parameters,
                "outputFolder": str(folder),
                "_meta": {"progressToken": token},
            },
        )
        try:
            if cancel is not None:
                cancelled = asyncio.ensure_future(cancel.wait())
                try:
                    await asyncio.wait(
                        {future, cancelled}, return_when=asyncio.FIRST_COMPLETED
                    )
                finally:
                    cancelled.cancel()
                if not future.done():
                    await self._write(
                        {
                            "jsonrpc": "2.0",
                            "method": "notifications/cancelled",
                            "params": {"requestId": request_id},
                        }
                    )
                    return await self._await(
                        future,
                        f"run {request_id} after cancelling",
                        self.declaration.longest_step + self._cancel_margin,
                    )
            return await future
        except asyncio.CancelledError:
            self._end("the backend stopped waiting for a run")
            raise

    async def _send_request(
        self, method: str, params: dict[str, Any]
    ) -> tuple[int, asyncio.Future[dict[str, Any]]]:
        if self._ended is not None:
            raise ModuleEnded(self._ended)
        request_id = self._next_id
        self._next_id += 1
        future: asyncio.Future[dict[str, Any]] = (
            asyncio.get_running_loop().create_future()
        )
        self._pending[request_id] = future
        try:
            await self._write(
                {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
            )
        except BaseException:
            self._pending.pop(request_id, None)
            raise
        return request_id, future

    async def _write(self, message: dict[str, Any]) -> None:
        await self.send_line(encode(message))

    async def _await(
        self,
        future: asyncio.Future[dict[str, Any]],
        what: str,
        timeout: float | None,
    ) -> dict[str, Any]:
        try:
            return await asyncio.wait_for(future, timeout)
        except TimeoutError:
            reason = f"no answer to {what} within {timeout:g} s"
            self._end(reason)
            raise ModuleEnded(reason) from None

    @staticmethod
    def _result(message: dict[str, Any]) -> Any:
        error = message.get("error")
        if error is None:
            return message.get("result")
        if not isinstance(error, dict):
            error = {}
        code = error.get("code")
        raise ModuleError(
            code if isinstance(code, int) else ErrorCode.INTERNAL_ERROR,
            str(error.get("message", "")),
            error.get("data"),
        )

    def _check_result(self, spec: Function, result: object, folder: Path) -> RunResult:
        if (
            not isinstance(result, dict)
            or not isinstance(result.get("files"), list)
            or not isinstance(result.get("settings"), dict)
        ):
            raise InvalidResult(f"run answered {result!r}; it needs files and settings")
        root = folder.resolve()
        files = []
        for item in result["files"]:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                raise InvalidResult(f"{item!r} is not a file entry")
            path = (root / item["path"]).resolve()
            if path == root or not path.is_relative_to(root):
                raise InvalidResult(f"{item['path']} is not inside the output folder")
            if not path.is_file():
                raise InvalidResult(f"{item['path']} was not written")
            if problem := spec.property_errors(item.get("properties")):
                raise InvalidResult(f"{item['path']}: {problem}")
            files.append(OutputFile(path, item["properties"]))
        return RunResult(tuple(files), result["settings"])

    async def _read(self) -> None:
        stdout = self._process.stdout
        assert stdout is not None
        while self._ended is None:
            try:
                line = await stdout.readline()
            except ValueError:
                self._end(f"the module sent a line longer than {MAX_LINE} bytes")
                break
            if not line:
                self._end(
                    "the module shut down"
                    if self._closing
                    else "the module closed its standard output"
                )
                break
            try:
                message = decode(line)
            except ValueError as exc:
                self._end(f"the module sent a line that is not a JSON message: {exc}")
                break
            self._dispatch(message)
        # Read to the end so that the pipe closes once the job has ended the process.
        try:
            while await stdout.read(_DRAIN_CHUNK):
                pass
        except OSError, ValueError:
            pass

    def _dispatch(self, message: dict[str, Any]) -> None:
        method = message.get("method")
        if isinstance(method, str):
            params = message.get("params")
            if method == "notifications/progress" and isinstance(params, dict):
                callback = self._progress.get(params.get("progressToken"))
                if callback is not None:
                    try:
                        callback(params)
                    except Exception:
                        logger.exception("a progress callback failed")
            else:
                logger.warning(
                    "module %s sent %s, which the protocol does not define",
                    self.declaration.name,
                    method,
                )
            return
        request_id = message.get("id")
        future = (
            self._pending.pop(request_id, None) if isinstance(request_id, int) else None
        )
        if future is None:
            if self._unmatched.full():
                self._unmatched.get_nowait()
            self._unmatched.put_nowait(message)
        elif not future.done():
            future.set_result(message)

    def _end(self, reason: str) -> None:
        if self._ended is not None:
            return
        self._ended = reason
        logger.info("module %s ended: %s", self.declaration.name, reason)
        self._job.close()
        for future in self._pending.values():
            if not future.done():
                future.set_exception(ModuleEnded(reason))
        self._pending.clear()
