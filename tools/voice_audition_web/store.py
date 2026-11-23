"""Project outline, unit state, takes and assembly of the audition web tool.

The project file describes any outline: nodes with a title and children, and
leaf nodes ("parts") with units. A part plays, and later exports, as one file.
The audio file of a unit is always the take in use; every take is kept under
takes/ID/. This module imports neither an engine nor the web framework.
"""

import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import threading
import time
import wave

UNIT_FIELDS = {"note": str, "gain_db": float, "heard": bool, "changed": bool}
DEFAULT_MARKS = [{"id": "m1", "name": "有問題", "color": "#e5645d"}]
MARK_COLORS = ["#e5645d", "#e2a336", "#5b8def", "#3fa866", "#b07ce8", "#4fb3bf", "#d98cb3", "#9aa0a8"]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class PlainSource:
    """Describes existing audio when no engine is attached."""

    def describe(self, unit, sha256, defaults=None):
        return {"text": unit.get("spoken") or unit["text"], "parameters": dict(defaults or {}), "seconds": None}


class Workspace:
    def __init__(self, root, settings=None, engine=None):
        self.root = Path(root)
        if settings is None:
            settings = json.loads((self.root / "audition-web.json").read_text(encoding="utf-8"))
        self.settings = settings
        self.engine = engine or PlainSource()
        self.project = json.loads((self.root / "audition-project.json").read_text(encoding="utf-8"))
        self.parts, self.part_by_id, self.by_id, self.part_of = [], {}, {}, {}
        self._walk(self.project["outline"], [])
        self.audio_pattern = self.project.get("audio", "units/{id}.wav")
        self.pauses = self.project.get("pauses", {})
        self.roles = self.project.get("roles", {})
        self.processor = None
        if settings.get("unit_processor"):
            # MODULE:FUNCTION in the workspace; called as function(samples, rate, text) -> (samples, report).
            module, function = settings["unit_processor"].split(":")
            sys.path.insert(0, str(self.root))
            self.processor = getattr(importlib.import_module(module), function)
        import numpy

        self.numpy = numpy
        self.lock = threading.RLock()
        self.revision = 0
        self.state_path = self.root / "audition-state.json"
        if self.state_path.exists():
            self.state = json.loads(self.state_path.read_text(encoding="utf-8"))
        else:
            self.state = {
                "version": 2,
                "units": {},
                "approved": [str(part) for part in settings.get("approved", [])],
                "marks": [dict(mark) for mark in settings.get("marks", DEFAULT_MARKS)],
            }
        self._hashes = {}
        self._assembled = {}

    def _walk(self, nodes, path):
        for node in nodes:
            if "units" in node:
                part = {"id": str(node["id"]), "title": node.get("title", ""), "path": path, "units": node["units"]}
                if part["id"] in self.part_by_id:
                    raise ValueError("Duplicate part id: " + part["id"])
                self.parts.append(part)
                self.part_by_id[part["id"]] = part
                for unit in node["units"]:
                    if unit["id"] in self.by_id:
                        raise ValueError("Duplicate unit id: " + unit["id"])
                    self.by_id[unit["id"]] = unit
                    self.part_of[unit["id"]] = part
            else:
                self._walk(node.get("children", []), path + [node.get("title", "")])

    # Files

    def unit_path(self, unit_id):
        if unit_id not in self.by_id:
            raise KeyError(unit_id)
        return self.root / self.audio_pattern.format(id=unit_id)

    def take_path(self, unit_id, take_id):
        if unit_id not in self.by_id or not re.fullmatch(r"\d{3,}", take_id):
            raise KeyError("Unknown take")
        return self.root / "takes" / unit_id / (take_id + ".wav")

    def file_hash(self, path):
        stat = os.stat(path)
        key = (str(path), stat.st_mtime_ns, stat.st_size)
        if key not in self._hashes:
            self._hashes[key] = digest(path)
        return self._hashes[key]

    def save(self):
        with self.lock:
            temporary = self.state_path.with_suffix(".json.tmp")
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(self.state, handle, ensure_ascii=False, indent=1)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.state_path)
            self.revision += 1

    # Unit state

    def entry(self, unit_id):
        return self.state["units"].get(unit_id)

    def _entry(self, unit_id):
        if unit_id not in self.by_id:
            raise KeyError(unit_id)
        return self.state["units"].setdefault(
            unit_id, {"marks": [], "note": "", "gain_db": 0.0, "takes": [], "selected": None}
        )

    def original(self, unit_id):
        """Text and parameters of the audio file of a unit, as the engine describes it."""
        unit = self.by_id[unit_id]
        defaults = self.roles.get(unit.get("role"), {}).get("parameters")
        described = self.engine.describe(unit, self.file_hash(self.unit_path(unit_id)), defaults)
        return dict(described, overrides=[])

    def ensure(self, unit_id):
        """Register the audio file of a unit as a take unless it already is the take in use."""
        with self.lock:
            entry = self._entry(unit_id)
            current = self.file_hash(self.unit_path(unit_id))
            selected = next((take for take in entry["takes"] if take["id"] == entry["selected"]), None)
            if selected is None or selected["sha256"] != current:
                origin = "original" if not entry["takes"] else "external"
                record = dict(self.original(unit_id), sha256=current)
                entry["selected"] = self._store_take(unit_id, self.unit_path(unit_id), record, origin, copy=True)
                self.save()
            return entry

    def _store_take(self, unit_id, source, record, origin, copy=False):
        entry = self.state["units"][unit_id]
        take_id = "%03d" % len(entry["takes"])
        target = self.take_path(unit_id, take_id)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            raise FileExistsError(str(target))
        if copy:
            shutil.copyfile(source, target)
        else:
            os.replace(source, target)
        take = {key: value for key, value in record.items() if key != "id"}
        take.update(id=take_id, origin=origin, created=round(time.time()))
        entry["takes"].append(take)
        return take_id

    def add_take(self, unit_id, source, record, origin):
        with self.lock:
            self.ensure(unit_id)
            take_id = self._store_take(unit_id, source, record, origin)
            self.save()
            return take_id

    def select(self, unit_id, take_id, changed=False):
        with self.lock:
            entry = self.ensure(unit_id)
            take = next(take for take in entry["takes"] if take["id"] == take_id)
            source = self.take_path(unit_id, take_id)
            if digest(source) != take["sha256"]:
                raise ValueError("Take file does not match its record")
            temporary = self.unit_path(unit_id).with_suffix(".selecting.wav")
            shutil.copyfile(source, temporary)
            os.replace(temporary, self.unit_path(unit_id))
            entry["selected"] = take_id
            if changed:
                entry["changed"], entry["heard"] = True, False
            self.save()

    def update(self, unit_id, fields):
        with self.lock:
            entry = self._entry(unit_id)
            for key, value in fields.items():
                if key == "gap_after":
                    entry[key] = None if value is None else max(0.0, min(10.0, float(value)))
                elif key == "marks":
                    defined = {mark["id"] for mark in self.state["marks"]}
                    entry[key] = [mark for mark in value if mark in defined]
                elif key in UNIT_FIELDS:
                    entry[key] = UNIT_FIELDS[key](value)
            self.save()

    def set_marks(self, definitions):
        """Define the marks as [{"id", "name"}] in order.

        An existing id keeps its units, so giving it another name renames the mark. An entry
        without an id is a new mark. Marks left out are taken off every unit. An existing mark
        whose new name is empty or already taken is refused instead of being left out.
        """
        with self.lock:
            existing = {mark["id"] for mark in self.state["marks"]}
            used = set(existing)
            marks = []
            for definition in definitions:
                name = str(definition.get("name", "")).strip()
                mark_id = definition.get("id")
                kept = mark_id in existing and all(mark["id"] != mark_id for mark in marks)
                if not name or any(mark["name"] == name for mark in marks):
                    if kept:
                        raise ValueError("A mark needs a name that no other mark has")
                    continue
                if not kept:
                    number = 1
                    while "m%d" % number in used:
                        number += 1
                    mark_id = "m%d" % number
                    used.add(mark_id)
                marks.append({"id": mark_id, "name": name})
            for index, mark in enumerate(marks):
                mark["color"] = MARK_COLORS[index % len(MARK_COLORS)]
            kept = {mark["id"] for mark in marks}
            for entry in self.state["units"].values():
                entry["marks"] = [mark for mark in entry.get("marks", []) if mark in kept]
            self.state["marks"] = marks
            self.save()

    def approve(self, part_id, approved):
        with self.lock:
            if part_id not in self.part_by_id:
                raise KeyError(part_id)
            listed = set(self.state["approved"])
            (listed.add if approved else listed.discard)(part_id)
            self.state["approved"] = [part["id"] for part in self.parts if part["id"] in listed]
            self.save()

    def current(self, unit_id):
        """Text, parameters and overrides of the take in use."""
        entry = self.entry(unit_id)
        if entry and entry.get("selected") is not None:
            take = next(take for take in entry["takes"] if take["id"] == entry["selected"])
            if take["sha256"] == self.file_hash(self.unit_path(unit_id)):
                return take
        return self.original(unit_id)

    # Assembly

    PEAKS_PER_SECOND = 50

    def peaks(self, samples, rate):
        """Loudest sample of each short window, 0 to 100, for drawing a waveform."""
        numpy = self.numpy
        size = rate // self.PEAKS_PER_SECOND
        count = len(samples) // size
        if not count:
            return []
        windows = numpy.abs(samples[: count * size].astype(numpy.int32)).reshape(count, size).max(axis=1)
        return numpy.minimum(100, windows * 100 // 32768).astype(int).tolist()

    def take_peaks(self, unit_id, take_id):
        """Waveform of one take, processed like the unit at assembly but without its gain."""
        path = self.take_path(unit_id, take_id)
        key = ("peaks", self.file_hash(path))
        if key not in self._hashes:
            with wave.open(str(path), "rb") as wav:
                rate = wav.getframerate()
                samples = self.numpy.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
            if self.processor:
                samples, _ = self.processor(samples, rate, self.by_id[unit_id]["text"])
            self._hashes[key] = {"peaks": self.peaks(samples, rate), "seconds": round(len(samples) / rate, 3)}
        return self._hashes[key]

    def assemble(self, part_id):
        """Return (wav bytes, rows, signature) of a part built from the takes in use."""
        numpy = self.numpy
        units = self.part_by_id[part_id]["units"]
        with self.lock:
            adjustments = []
            for unit in units:
                entry = self.entry(unit["id"]) or {}
                adjustments.append((float(entry.get("gain_db") or 0.0), entry.get("gap_after")))
            signature = hashlib.sha256(
                json.dumps(
                    [[self.file_hash(self.unit_path(unit["id"])), adjustments[index]] for index, unit in enumerate(units)]
                ).encode()
            ).hexdigest()[:16]
            cached = self._assembled.get(part_id)
            if cached and cached[2] == signature:
                return cached
        audio = bytearray()
        rate = None
        rows = []
        for index, unit in enumerate(units):
            with wave.open(str(self.unit_path(unit["id"])), "rb") as wav:
                if (wav.getnchannels(), wav.getsampwidth()) != (1, 2):
                    raise ValueError("Expected PCM16 mono: " + unit["id"])
                rate = rate or wav.getframerate()
                if wav.getframerate() != rate:
                    raise ValueError("Sample rate differs: " + unit["id"])
                frames = wav.readframes(wav.getnframes())
            samples = numpy.frombuffer(frames, dtype="<i2")
            seconds = len(samples) / rate
            report = {}
            if self.processor:
                samples, report = self.processor(samples, rate, unit["text"])
            gain, gap = adjustments[index]
            if gain:
                samples = numpy.clip(samples.astype(numpy.float64) * 10 ** (gain / 20), -32768, 32767)
            start = len(audio) // 2
            audio += samples.astype("<i2").tobytes()
            row = {
                "id": unit["id"],
                "start": round(start / rate, 3),
                "end": int(len(audio) / 2 / rate * 1000) / 1000,
                "seconds": round(seconds, 3),
                "peaks": self.peaks(samples, rate),
                "report": {key: value for key, value in report.items() if isinstance(value, (bool, int, float, str))},
            }
            if index + 1 < len(units):
                default = float(self.pauses.get(unit.get("pause"), 0.0))
                row["default_gap"] = default
                audio += bytes(2 * round((default if gap is None else gap) * rate))
            rows.append(row)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(bytes(audio))
        result = (buffer.getvalue(), rows, signature)
        with self.lock:
            self._assembled[part_id] = result
        return result

    # Views for the API

    def book(self):
        with self.lock:
            approved = set(self.state["approved"])
            parts = []
            for part in self.parts:
                entries = [self.entry(unit["id"]) or {} for unit in part["units"]]
                counts = {}
                for entry in entries:
                    for mark in entry.get("marks", []):
                        counts[mark] = counts.get(mark, 0) + 1
                parts.append(
                    {
                        "id": part["id"],
                        "title": part["title"],
                        "path": part["path"],
                        "units": len(part["units"]),
                        "approved": part["id"] in approved,
                        "heard": sum(bool(entry.get("heard")) for entry in entries),
                        "changed": sum(bool(entry.get("changed")) for entry in entries),
                        "marks": counts,
                    }
                )
            return {"title": self.project.get("title", ""), "parts": parts, "marks": self.state["marks"]}

    def part(self, part_id):
        _, rows, signature = self.assemble(part_id)
        part = self.part_by_id[part_id]
        with self.lock:
            units = []
            for position, (unit, row) in enumerate(zip(part["units"], rows), 1):
                entry = self.entry(unit["id"]) or {}
                current = self.current(unit["id"])
                view = dict(row, n=position, text=unit["text"], role=unit.get("role", ""))
                view.update(
                    emphasis=bool(self.roles.get(unit.get("role"), {}).get("emphasis")),
                    marks=entry.get("marks", []),
                    note=entry.get("note", ""),
                    gain_db=float(entry.get("gain_db") or 0.0),
                    gap_after=entry.get("gap_after"),
                    heard=bool(entry.get("heard")),
                    changed=bool(entry.get("changed")),
                    selected=entry.get("selected"),
                    takes=entry.get("takes", []),
                    current={key: current.get(key) for key in ("text", "parameters", "overrides")},
                )
                units.append(view)
            return {
                "id": part_id,
                "title": part["title"],
                "path": part["path"],
                "approved": part_id in self.state["approved"],
                "audio": signature,
                "units": units,
            }

    def marked(self, mark=None):
        """Units carrying a mark (by id or name), or any mark."""
        with self.lock:
            wanted = {item["id"] for item in self.state["marks"] if mark in (None, item["id"], item["name"])}
            names = {item["id"]: item["name"] for item in self.state["marks"]}
            found = []
            for part in self.parts:
                for position, unit in enumerate(part["units"], 1):
                    entry = self.entry(unit["id"])
                    if entry and wanted.intersection(entry.get("marks", [])):
                        current = self.current(unit["id"])
                        found.append(
                            {
                                "part": part["id"],
                                "n": position,
                                "id": unit["id"],
                                "text": unit["text"],
                                "marks": [names[item] for item in entry["marks"]],
                                "note": entry.get("note", ""),
                                "current": {key: current.get(key) for key in ("text", "parameters", "overrides")},
                            }
                        )
            return found
