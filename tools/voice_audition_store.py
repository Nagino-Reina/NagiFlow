"""Pin experimental audio and keep local audition annotations separate from approval."""

from array import array
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import uuid
import wave


KINDS = {
    "pronunciation": "發音／念錯字",
    "breath": "氣音／氣泡音／笑聲",
    "accent": "口音",
    "delivery": "語氣／節奏",
    "consistency": "聲音不一致",
    "other": "其他",
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clock(milliseconds):
    seconds, ms = divmod(max(0, int(milliseconds)), 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{seconds:02d}.{ms:03d}"


class AuditionBundle:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.result = json.loads((self.directory / "result.json").read_text("utf-8"))
        self.manifest = json.loads(
            (self.directory / "manifest.json").read_text("utf-8")
        )
        script_hash = digest(self.directory / "script.txt")
        if (
            script_hash != self.result["script_sha256"]
            or script_hash != self.manifest["script_sha256"]
        ):
            raise ValueError("Script hash does not match the experiment")
        self.takes = self.result["versions"]
        if not self.takes or len({take["name"] for take in self.takes}) != len(
            self.takes
        ):
            raise ValueError("Take identities must be non-empty and unique")
        self.peaks = {}
        for take in self.takes:
            path = Path(take["path"]).resolve()
            if (
                not path.is_relative_to(self.directory)
                or digest(path) != take["sha256"]
            ):
                raise ValueError("Audio path or hash does not match the experiment")
            with wave.open(str(path), "rb") as wav:
                if (
                    wav.getnchannels(),
                    wav.getsampwidth(),
                    wav.getframerate(),
                    wav.getnframes(),
                ) != (1, 2, take["sample_rate"], take["samples"]):
                    raise ValueError("Expected pinned PCM16 mono audio")
                samples = array("h", wav.readframes(wav.getnframes()))
                if os.sys.byteorder != "little":
                    samples.byteswap()
            stride = max(1, len(samples) // 700)
            self.peaks[take["name"]] = [
                max(abs(value) for value in samples[i : i + stride]) / 32768
                for i in range(0, len(samples), stride)
            ]
            take["duration_ms"] = round(take["samples"] * 1000 / take["sample_rate"])
            units = take["segments"]
            if [unit["segment"] for unit in units] != [
                unit["id"] for unit in self.manifest["segments"]
            ]:
                raise ValueError("Review units do not match the shared script")
            previous_end = 0
            for unit, expected in zip(units, self.manifest["segments"]):
                if unit["text"] != expected["text"] or not (
                    previous_end
                    <= unit["start_seconds"]
                    < unit["end_seconds"]
                    <= take["samples"] / take["sample_rate"]
                ):
                    raise ValueError("Invalid review unit text or time range")
                previous_end = unit["end_seconds"]
        self.by_name = {take["name"]: take for take in self.takes}
        self.identity = {
            "script_sha256": script_hash,
            "takes": {t["name"]: t["sha256"] for t in self.takes},
        }
        review = self.directory / "review.json"
        self.feedback = {}
        self.preferred_take = self.takes[0]["name"]
        if review.exists():
            review_data = json.loads(review.read_text("utf-8"))
            preferred = review_data.get("human_review", {}).get("preferred_take")
            if preferred in self.by_name:
                self.preferred_take = preferred
            self.feedback = {
                t["name"]: t.get("overall") or "尚無整體試聽評語"
                for t in review_data["versions"]
            }

    def unit_at(self, name, milliseconds):
        units = self.by_name[name]["segments"]
        return next(
            (
                unit
                for unit in reversed(units)
                if milliseconds >= round(unit["start_seconds"] * 1000)
            ),
            units[0],
        )

    def corresponding_position(self, old_name, new_name, milliseconds):
        old = self.unit_at(old_name, milliseconds)
        new = next(
            unit
            for unit in self.by_name[new_name]["segments"]
            if unit["segment"] == old["segment"]
        )
        offset = max(0, milliseconds - round(old["start_seconds"] * 1000))
        return min(
            round(new["start_seconds"] * 1000) + offset,
            round(new["end_seconds"] * 1000) - 1,
        )


class AnnotationStore:
    """Atomic JSON sidecar; the Qt host holds a lifetime QLockFile around this store."""

    def __init__(self, path, bundle):
        self.path = Path(path)
        self.bundle = bundle
        self.expected_hash = digest(self.path) if self.path.exists() else None
        self.data = (
            json.loads(self.path.read_text("utf-8"))
            if self.path.exists()
            else {
                "schema": 1,
                "bundle": bundle.identity,
                "markers": [],
            }
        )
        self.validate(self.data)

    def validate(self, data):
        if data.get("schema") != 1 or data.get("bundle") != self.bundle.identity:
            raise ValueError("Notes belong to a different audio bundle or schema")
        markers = data.get("markers")
        if not isinstance(markers, list) or len({m["id"] for m in markers}) != len(
            markers
        ):
            raise ValueError("Invalid or duplicate annotation identities")
        for marker in markers:
            take = self.bundle.by_name.get(marker["take"])
            if take is None or marker["audio_sha256"] != take["sha256"]:
                raise ValueError("Annotation audio identity does not match")
            if (
                type(marker["time_ms"]) is not int
                or not 0 <= marker["time_ms"] <= take["duration_ms"]
            ):
                raise ValueError("Annotation time is outside its audio")
            if (
                marker["segment"]
                != self.bundle.unit_at(marker["take"], marker["time_ms"])["segment"]
            ):
                raise ValueError("Annotation segment does not match its time")
            if (
                marker["kind"] not in KINDS
                or not isinstance(marker["note"], str)
                or len(marker["note"]) > 8000
            ):
                raise ValueError("Invalid annotation category or note")

    def save(self, data):
        self.validate(data)
        current = digest(self.path) if self.path.exists() else None
        if current != self.expected_hash:
            raise RuntimeError(
                "Notes changed outside this window; reopen before saving"
            )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.path.parent, delete=False
            ) as file:
                temporary = Path(file.name)
                json.dump(data, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
            self.expected_hash = digest(self.path)
            self.data = data
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

    def add(self, name, milliseconds, kind="pronunciation"):
        take = self.bundle.by_name[name]
        marker = {
            "id": uuid.uuid4().hex,
            "take": name,
            "audio_sha256": take["sha256"],
            "time_ms": milliseconds,
            "segment": self.bundle.unit_at(name, milliseconds)["segment"],
            "kind": kind,
            "note": "",
        }
        data = deepcopy(self.data)
        data["markers"].append(marker)
        self.save(data)
        return marker["id"]

    def edit(self, identity, kind, note):
        data = deepcopy(self.data)
        marker = next(marker for marker in data["markers"] if marker["id"] == identity)
        marker.update(kind=kind, note=note)
        self.save(data)

    def move(self, identity, milliseconds):
        data = deepcopy(self.data)
        marker = next(marker for marker in data["markers"] if marker["id"] == identity)
        marker.update(
            time_ms=milliseconds,
            segment=self.bundle.unit_at(marker["take"], milliseconds)["segment"],
        )
        self.save(data)

    def remove(self, identity):
        data = deepcopy(self.data)
        data["markers"] = [
            marker for marker in data["markers"] if marker["id"] != identity
        ]
        self.save(data)
