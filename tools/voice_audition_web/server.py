"""Serve the audition page and its API, and run generation jobs one at a time.

Usage: server.py WORKSPACE [--port N] [--no-engine]
Run with the Python of the engine named in the workspace's audition-web.json.
See tools/voice-audition-web.md.
"""

import argparse
import json
from pathlib import Path
import queue
import secrets
import sys
import threading
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


class Jobs:
    def __init__(self, workspace, engine):
        self.workspace, self.engine = workspace, engine
        self.pending = queue.Queue()
        self.listed = []
        self.lock = threading.Lock()

    def run(self):
        engine = self.engine
        try:
            engine.load()
            engine.state = "verifying"
            self.verify()
        except Exception:
            engine.state, engine.detail = "failed", traceback.format_exc()
            traceback.print_exc()
            return
        while True:
            job = self.pending.get()
            job["status"] = "running"
            try:
                job["take"] = self.generate(job)
                job["status"] = "done"
            except Exception as error:
                traceback.print_exc()
                job["status"], job["error"] = "error", type(error).__name__ + ": " + str(error)
            job["finished"] = time.time()

    def verify(self):
        """Regenerate one unit whose parameters are recorded and compare it with the existing file."""
        workspace, engine = self.workspace, self.engine
        if not engine.reproducible:
            engine.state = "ready"
            return
        approved = set(workspace.state["approved"])
        for part in workspace.parts:
            for unit in part["units"]:
                known = workspace.original(unit["id"])
                recorded = known["seconds"] is not None and None not in known["parameters"].values()
                if part["id"] in approved or not recorded or known["seconds"] > 8:
                    continue
                target = workspace.root / "takes" / "reproduce-check.wav"
                target.parent.mkdir(exist_ok=True)
                for _ in range(engine.discard_first + 1):
                    record = engine.generate(target, known["text"], known["parameters"])
                    target.unlink()
                expected = workspace.file_hash(workspace.unit_path(unit["id"]))
                if record["sha256"] == expected:
                    engine.state, engine.detail = "ready", "Reproduced " + unit["id"]
                else:
                    engine.state = "mismatch"
                    engine.detail = "Regenerating %s gave %s, the existing file is %s" % (unit["id"], record["sha256"], expected)
                return
        engine.state, engine.detail = "ready", "No recorded unit to reproduce; existing audio was not compared"

    def generate(self, job):
        workspace = self.workspace
        entry = workspace.ensure(job["unit"])
        # An equal request reuses its take, but the readings depend on more than the request (a reading
        # table the engine loads), so with reading support the take must also record the same readings.
        readings = None
        if self.engine.supports_readings:
            readings = self.engine.recorded_readings(job["text"], job["overrides"])
        for take in entry["takes"]:
            if (
                take.get("text") == job["text"]
                and same(take.get("parameters"), job["parameters"])
                and same(take.get("overrides") or [], job["overrides"])
                and (readings is None or take.get("readings") == readings)
            ):
                take_id = take["id"]
                break
        else:
            target = workspace.root / "takes" / ("generating-%d.wav" % job["id"])
            target.parent.mkdir(exist_ok=True)
            record = self.engine.generate(target, job["text"], job["parameters"], job["overrides"])
            take_id = workspace.add_take(job["unit"], target, record, job["origin"])
        if job["select"]:
            workspace.select(job["unit"], take_id, changed=job["changed"])
        return take_id

    def submit(self, payload):
        workspace, engine = self.workspace, self.engine
        unit_id = payload["unit"]
        part = workspace.part_of[unit_id]
        if engine.state != "ready":
            raise ValueError("Generation is not available: " + engine.state)
        controls = engine.controls()
        current = workspace.current(unit_id)
        text = (payload.get("text") or current["text"]).strip()
        overrides = payload.get("overrides")
        if overrides is None:
            overrides = (current.get("overrides") or []) if text == current["text"] else []
        parameters = {control["key"]: control["default"] for control in controls}
        parameters.update({key: value for key, value in (current.get("parameters") or {}).items() if value is not None})
        parameters.update({key: value for key, value in (payload.get("parameters") or {}).items() if key in parameters})
        variants = [parameters]
        reroll = next((control for control in controls if control.get("reroll")), None)
        if reroll and payload.get("values"):
            variants = [dict(parameters, **{reroll["key"]: value}) for value in payload["values"]]
        elif reroll and payload.get("count"):
            key = reroll["key"]
            entry = workspace.entry(unit_id) or {}
            used = {(take.get("parameters") or {}).get(key) for take in entry.get("takes", [])}
            used |= {(current.get("parameters") or {}).get(key)}
            used |= {job["parameters"].get(key) for job in self.listed if job["unit"] == unit_id and job["status"] in ("queued", "running")}
            variants, candidate = [], reroll["default"]
            while len(variants) < min(int(payload["count"]), 10):
                candidate += 1
                if candidate not in used:
                    variants.append(dict(parameters, **{key: candidate}))
        created = []
        with self.lock:
            for variant in variants:
                job = {
                    "id": len(self.listed) + 1,
                    "unit": unit_id,
                    "part": part["id"],
                    "n": part["units"].index(workspace.by_id[unit_id]) + 1,
                    "text": text,
                    "parameters": variant,
                    "overrides": overrides,
                    "select": bool(payload.get("select")),
                    "changed": bool(payload.get("changed")),
                    "origin": str(payload.get("origin", "page")),
                    "status": "queued",
                    "take": None,
                    "error": None,
                }
                self.listed.append(job)
                self.pending.put(job)
                created.append(job)
        return created


def create_app(workspace, engine, jobs, token, port):
    from fastapi import Body, FastAPI, Request
    from fastapi.responses import JSONResponse, Response

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    hosts = {"127.0.0.1:%d" % port, "localhost:%d" % port}
    origins = {"http://" + host for host in hosts}

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.headers.get("host") not in hosts:
            return JSONResponse({"error": "Unexpected host"}, status_code=403)
        origin = request.headers.get("origin")
        if origin and origin not in origins:
            return JSONResponse({"error": "Unexpected origin"}, status_code=403)
        supplied = request.headers.get("x-audition-token") or request.query_params.get("token") or ""
        if not secrets.compare_digest(supplied, token):
            return JSONResponse({"error": "Missing or wrong token"}, status_code=401)
        return await call_next(request)

    @app.exception_handler(KeyError)
    async def missing(request, error):
        return JSONResponse({"error": "Not found: " + str(error)}, status_code=404)

    @app.exception_handler(ValueError)
    async def invalid(request, error):
        return JSONResponse({"error": str(error)}, status_code=400)

    @app.exception_handler(StopIteration)
    async def absent(request, error):
        return JSONResponse({"error": "Not found"}, status_code=404)

    def audio(data):
        return Response(data, media_type="audio/wav", headers={"Cache-Control": "no-store"})

    def need_readings():
        if not engine.supports_readings:
            raise ValueError("This engine does not expose readings")
        if engine.state in ("loading", "failed"):
            raise ValueError("The engine is " + engine.state)

    @app.get("/")
    def page():
        return Response(
            (HERE / "index.html").read_bytes(), media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-store"}
        )

    @app.get("/api/status")
    def status():
        return {
            "engine": {
                "name": engine.name,
                "state": engine.state,
                "detail": engine.detail,
                "readings": bool(engine.supports_readings),
                "reading_hint": getattr(engine, "reading_hint", ""),
                "controls": engine.controls(),
            },
            "revision": workspace.revision,
            "jobs": jobs.listed[-60:],
        }

    @app.get("/api/book")
    def book():
        return workspace.book()

    @app.get("/api/part")
    def part(id: str):
        return workspace.part(id)

    @app.get("/api/part/audio")
    def part_audio(id: str):
        return audio(workspace.assemble(id)[0])

    @app.get("/api/take/audio")
    def take_audio(unit: str, take: str):
        return audio(workspace.take_path(unit, take).read_bytes())

    @app.get("/api/take/peaks")
    def take_peaks(unit: str, take: str):
        return workspace.take_peaks(unit, take)

    @app.post("/api/readings")
    def readings(payload: dict = Body(...)):
        need_readings()
        text = (payload.get("text") or workspace.current(payload["unit"])["text"]).strip()
        return {"text": text, "characters": engine.readings(text, payload.get("overrides"))}

    @app.get("/api/character")
    def character(c: str):
        need_readings()
        return {"readings": engine.character_readings(c[:1])}

    @app.post("/api/generate")
    def generate(payload: dict = Body(...)):
        return {"jobs": jobs.submit(payload)}

    @app.post("/api/select")
    def select(payload: dict = Body(...)):
        workspace.select(payload["unit"], payload["take"])
        return {"ok": True}

    @app.post("/api/update")
    def update(payload: dict = Body(...)):
        workspace.update(payload["unit"], {key: value for key, value in payload.items() if key != "unit"})
        return {"ok": True}

    @app.post("/api/marks")
    def marks(payload: dict = Body(...)):
        workspace.set_marks(payload["marks"])
        return {"marks": workspace.state["marks"]}

    @app.post("/api/approve")
    def approve(payload: dict = Body(...)):
        workspace.approve(str(payload["part"]), bool(payload["approved"]))
        return {"ok": True}

    @app.get("/api/marked")
    def marked(mark: str = None):
        return {"units": workspace.marked(mark)}

    return app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace")
    parser.add_argument("--port", type=int)
    parser.add_argument("--no-engine", action="store_true", help="Serve the page without loading an engine")
    args = parser.parse_args()
    root = Path(args.workspace).resolve()
    settings = json.loads((root / "audition-web.json").read_text(encoding="utf-8"))
    port = args.port or settings.get("port", 8765)
    token_path = root / "audition-web.token"
    if not token_path.exists():
        token_path.write_text(secrets.token_urlsafe(24), encoding="ascii")
    token = token_path.read_text(encoding="ascii").strip()
    address = "http://127.0.0.1:%d/?token=%s" % (port, token)
    (root / "audition-web-url.txt").write_text(address, encoding="ascii")
    print(address, flush=True)
    # Engines print text the console code page cannot encode.
    sys.stdout = sys.stderr = (root / "audition-web.log").open("a", encoding="utf-8", buffering=1)

    import engines
    from store import Workspace
    import uvicorn

    if args.no_engine or not settings.get("engine"):
        engine = engines.NoEngine("Started without an engine")
    else:
        engine = engines.create(settings["engine"], root)
    workspace = Workspace(root, settings, engine)
    jobs = Jobs(workspace, engine)
    if not isinstance(engine, engines.NoEngine):
        threading.Thread(target=jobs.run, daemon=True).start()
    uvicorn.run(create_app(workspace, engine, jobs, token, port), host="127.0.0.1", port=port, access_log=False)


if __name__ == "__main__":
    main()
