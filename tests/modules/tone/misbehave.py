"""Breaks the protocol on purpose; started by tests in place of module.py.

Usage: misbehave.py long_line | not_json | hang_on_shutdown
It answers initialize and load like module.py, then misbehaves.
"""

import json
import sys
import time

BEHAVIOUR = sys.argv[1]
reader = sys.stdin.buffer
writer = sys.stdout.buffer


def respond(request_id, result):
    writer.write(
        json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result}).encode()
    )
    writer.write(b"\n")
    writer.flush()


for line in reader:
    message = json.loads(line)
    method = message.get("method")
    request_id = message.get("id")
    if method == "initialize":
        respond(
            request_id,
            {"protocolVersion": "2026-12-05", "name": "tone", "version": "1.0.0"},
        )
    elif method == "load":
        respond(request_id, {"mode": "small", "seconds": 0})
    elif method == "run" and BEHAVIOUR == "long_line":
        writer.write(
            b'{"jsonrpc":"2.0","method":"x","params":"' + b"x" * (2 << 20) + b'"}\n'
        )
        writer.flush()
    elif method == "run" and BEHAVIOUR == "not_json":
        writer.write(b"this is not JSON\n")
        writer.flush()
    elif method == "shutdown" and BEHAVIOUR == "hang_on_shutdown":
        time.sleep(120)
    elif request_id is not None:
        respond(request_id, {})
