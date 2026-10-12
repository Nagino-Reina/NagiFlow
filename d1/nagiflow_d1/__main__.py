"""One executable, explicit isolated roles. Product launcher remains unchanged."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="role", required=True)
    worker = sub.add_parser("native-worker")
    worker.add_argument("--native", type=Path, required=True)
    worker.add_argument("--xml", type=Path, required=True)
    worker.add_argument("--buffer", type=Path, required=True)
    core = sub.add_parser("core")
    core.add_argument("--workspace", type=Path, required=True)
    core.add_argument("--import-root", type=Path, action="append", default=[])
    core.add_argument("--ready", type=Path)
    core.add_argument("--native", type=Path)
    core.add_argument("--workspace-schema", type=int, choices=(2, 3), default=2)
    command = sub.add_parser("command")
    command.add_argument("--workspace", type=Path, required=True)
    command.add_argument("--input", type=Path)
    stop = sub.add_parser("stop")
    stop.add_argument("--workspace", type=Path, required=True)
    mcp = sub.add_parser("mcp")
    mcp.add_argument("--workspace", type=Path, required=True)
    desktop = sub.add_parser("desktop")
    desktop.add_argument("--workspace", type=Path, required=True)
    desktop.add_argument("--project", required=True)
    desktop.add_argument("--frame", type=int, default=0)
    desktop.add_argument("--self-test", type=Path)
    desktop.add_argument("--playback-test", type=Path)
    demo = sub.add_parser("demo")
    demo.add_argument("--workspace", type=Path, required=True)
    demo.add_argument("--native", type=Path)
    demo.add_argument("--self-test", type=Path)
    args = parser.parse_args()
    try:
        if args.role == "demo":
            from .demo import launch

            native = args.native or Path(sys.executable).parent / "native" / "Shotcut"
            return launch(args.workspace, native, args.self_test)
        if args.role == "native-worker":
            from .mlt_worker import run

            return run(args.native, args.xml, args.buffer)
        if args.role == "desktop":
            from .desktop import run

            return run(
                args.workspace,
                args.project,
                args.frame,
                args.self_test,
                args.playback_test,
            )
        if args.role == "mcp":
            from .mcp_adapter import make_server

            make_server(args.workspace).run(transport="stdio")
            return 0
        if args.role == "core":
            from .transport import serve

            serve(
                args.workspace,
                args.import_root,
                args.ready,
                args.native,
                args.workspace_schema,
            )
            return 0
        from .transport import call

        body = (
            {"control": "shutdown"}
            if args.role == "stop"
            else json.loads(
                args.input.read_text(encoding="utf-8")
                if args.input
                else sys.stdin.read(1024 * 1024 + 1)
            )
        )
        result = call(args.workspace, body)
        print(json.dumps(result, ensure_ascii=True))
        return 0 if result["status"] == "ok" else 2
    except (OSError, ValueError, TimeoutError) as exc:
        print(
            json.dumps(
                {
                    "status": "error",
                    "error": {"code": "transport_error", "message": str(exc)},
                }
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
