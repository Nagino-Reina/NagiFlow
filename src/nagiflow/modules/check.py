"""Check a module folder against the module protocol.

Usage: python -m nagiflow.modules.check FOLDER [--offline] [--interpreter PATH]
       [--function NAME] [--parameters FILE] [--settings FILE]

It builds the module's environment, starts the module as the backend does, sends
each method, a line that is not JSON, parameters that do not validate and a
cancellation, and compares every answer with the protocol. Exit code 0 when
nothing failed.
"""

import argparse
import asyncio
import itertools
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, TextIO

from nagiflow.modules import environment
from nagiflow.modules.declaration import Declaration, DeclarationError, read_declaration
from nagiflow.modules.process import (
    HandshakeMismatch,
    InvalidResult,
    ModuleEnded,
    ModuleProcess,
)
from nagiflow.modules.protocol import ErrorCode, ModuleError

_ANSWER_LIMIT = 10.0
_CANCEL_AFTER = 0.5
_LOG_LINES_SHOWN = 40


class _Report:
    def __init__(self, out: TextIO) -> None:
        self._out = out
        self.failed = 0

    def record(self, ok: bool | None, item: str, detail: str = "") -> None:
        status = "SKIP" if ok is None else "PASS" if ok else "FAIL"
        if ok is False:
            self.failed += 1
        self._out.write(f"{status}  {item}" + (f": {detail}" if detail else "") + "\n")


async def _expect_error(
    report: _Report, item: str, code: int, call: Any
) -> ModuleError | None:
    try:
        result = await call
    except ModuleError as exc:
        ok = exc.code == code
        report.record(ok, item, f"error {exc.code} {exc.message}")
        return exc if ok else None
    report.record(False, item, f"expected error {code}, got result {result!r}")
    return None


async def _exchange(
    module: ModuleProcess,
    declaration: Declaration,
    function: str,
    parameters: dict[str, Any] | None,
    settings: dict[str, Any] | None,
    scratch: Path,
    report: _Report,
) -> None:
    answer = await module.initialize(settings=settings)
    report.record(True, "initialize", json.dumps(answer, ensure_ascii=False))
    await module.ping(timeout=_ANSWER_LIMIT)
    report.record(True, "ping")

    error = await _expect_error(
        report,
        "initialize with an unknown protocol version",
        ErrorCode.UNSUPPORTED_PROTOCOL_VERSION,
        module.request(
            "initialize",
            {"protocolVersion": "0000-00-00", "settings": settings or {}},
            timeout=_ANSWER_LIMIT,
        ),
    )
    if error is not None and not (
        isinstance(error.data, dict) and isinstance(error.data.get("supported"), list)
    ):
        report.record(
            False, "error data lists the supported versions", repr(error.data)
        )

    await _expect_error(
        report,
        "unknown method",
        ErrorCode.METHOD_NOT_FOUND,
        module.request("nagiflow/no-such-method", timeout=_ANSWER_LIMIT),
    )

    await module.send_line(b"this line is not JSON\n")
    reply = await module.unmatched_response(timeout=_ANSWER_LIMIT)
    code = (reply.get("error") or {}).get("code")
    report.record(
        code == ErrorCode.PARSE_ERROR, "line that is not JSON", f"error {code}"
    )
    await module.ping(timeout=_ANSWER_LIMIT)
    report.record(True, "ping after the broken line")

    run_params = {"function": function, "parameters": parameters or {}}

    def outputs(name: str) -> Path:
        folder = scratch / name
        folder.mkdir()
        return folder

    await _expect_error(
        report,
        "run before load",
        ErrorCode.NOT_LOADED,
        module.request(
            "run",
            dict(run_params, outputFolder=str(outputs("before-load"))),
            timeout=_ANSWER_LIMIT,
        ),
    )

    graphics = max(mode.graphics_memory for mode in declaration.modes)
    system = max(mode.system_memory for mode in declaration.modes)
    loaded = await module.load(graphics, system)
    report.record(True, "load", f"mode {loaded.mode} in {loaded.seconds:g} s")

    spec = declaration.functions[function]
    if spec.parameter_errors({}) is None:
        report.record(None, "parameters that do not validate", "the schema accepts {}")
    else:
        await _expect_error(
            report,
            "parameters that do not validate",
            ErrorCode.INVALID_PARAMS,
            module.request(
                "run",
                {
                    "function": function,
                    "parameters": {},
                    "outputFolder": str(outputs("invalid")),
                },
                timeout=_ANSWER_LIMIT,
            ),
        )

    if parameters is None:
        report.record(
            None, "run", "no example in the parameter schema; pass --parameters"
        )
        report.record(None, "cancellation", "nothing to run")
    else:
        await _check_runs(module, declaration, function, parameters, outputs, report)

    clean = await module.shutdown()
    report.record(
        clean, "shutdown", "exited by itself" if clean else "ended by the job"
    )


async def _check_runs(
    module: ModuleProcess,
    declaration: Declaration,
    function: str,
    parameters: dict[str, Any],
    outputs: Any,
    report: _Report,
) -> None:
    progress: list[dict[str, Any]] = []
    try:
        result = await module.run(
            function, parameters, outputs("run"), on_progress=progress.append
        )
    except (ModuleError, InvalidResult) as exc:
        report.record(False, "run", str(exc))
    else:
        files = ", ".join(file.path.name for file in result.files)
        report.record(True, "run", f"{files}; {len(progress)} progress notifications")
        increasing = all(
            later["progress"] > earlier["progress"]
            for earlier, later in itertools.pairwise(progress)
            if later.get("section") == earlier.get("section")
        )
        report.record(increasing, "progress increases within a section")

    cancel = asyncio.Event()
    timer = asyncio.get_running_loop().call_later(_CANCEL_AFTER, cancel.set)
    loop = asyncio.get_running_loop()
    started = loop.time()
    try:
        await module.run(
            function,
            parameters,
            outputs("cancelled"),
            on_progress=lambda _: cancel.set(),
            cancel=cancel,
        )
    except ModuleError as exc:
        report.record(
            exc.code == ErrorCode.CANCELLED,
            "cancellation",
            f"error {exc.code} after {loop.time() - started:.2f} s",
        )
    else:
        report.record(True, "cancellation", "finished before the cancellation arrived")
    finally:
        timer.cancel()
    await module.ping(timeout=_ANSWER_LIMIT)
    report.record(True, "ping after the cancellation")


async def check(
    folder: Path,
    *,
    offline: bool = False,
    interpreter: Path | None = None,
    function: str | None = None,
    parameters: dict[str, Any] | None = None,
    settings: dict[str, Any] | None = None,
    out: TextIO = sys.stdout,
) -> int:
    report = _Report(out)
    try:
        declaration = read_declaration(folder)
    except DeclarationError as exc:
        report.record(False, "declaration", str(exc))
        return 1
    report.record(True, "declaration", f"{declaration.name} {declaration.version}")
    if problem := declaration.settings_errors(settings):
        report.record(False, "settings", problem)
        return 1
    function = function or next(iter(declaration.functions))
    if function not in declaration.functions:
        report.record(False, "function", f"the declaration has no function {function}")
        return 1
    if parameters is None and declaration.functions[function].examples:
        parameters = declaration.functions[function].examples[0]

    if declaration.environment == "uv":
        try:
            python = environment.build(folder, offline=offline)
        except environment.EnvironmentBuildError as exc:
            report.record(False, "environment", str(exc))
            return 1
    elif interpreter is None:
        report.record(False, "environment", "the module names an existing interpreter")
        return 1
    else:
        python = interpreter
    report.record(True, "environment", str(python))

    with tempfile.TemporaryDirectory(prefix="nagiflow-check-") as name:
        scratch = Path(name)
        log = scratch / "module.log"
        module = await ModuleProcess.start(declaration, python, log)
        try:
            await _exchange(
                module, declaration, function, parameters, settings, scratch, report
            )
        except (ModuleEnded, HandshakeMismatch, ModuleError) as exc:
            report.record(False, "exchange stopped", str(exc))
        finally:
            await module.terminate()
        if report.failed:
            lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
            out.write(f"Last lines of the module's standard error ({log.name}):\n")
            out.writelines(f"  {line}\n" for line in lines[-_LOG_LINES_SHOWN:])
    return 1 if report.failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m nagiflow.modules.check",
        description="Check a module folder against the module protocol.",
    )
    parser.add_argument("folder", type=Path)
    parser.add_argument("--offline", action="store_true", help="build without network")
    parser.add_argument(
        "--interpreter", type=Path, help="for a module of kind interpreter"
    )
    parser.add_argument("--function", help="function to run; the first one by default")
    parser.add_argument(
        "--parameters",
        type=Path,
        help="JSON file of run parameters; the schema's first example by default",
    )
    parser.add_argument(
        "--settings", type=Path, help="JSON file of the values of the module's settings"
    )
    args = parser.parse_args(argv)
    parameters, settings = (
        json.loads(path.read_text(encoding="utf-8")) if path else None
        for path in (args.parameters, args.settings)
    )
    return asyncio.run(
        check(
            args.folder,
            offline=args.offline,
            interpreter=args.interpreter,
            function=args.function,
            parameters=parameters,
            settings=settings,
        )
    )


if __name__ == "__main__":
    sys.exit(main())
