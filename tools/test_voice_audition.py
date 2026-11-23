"""Focused annotation identity, persistence and playback-position mapping checks."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

sys.path.insert(0, str(Path(__file__).resolve().parent))
from voice_audition_store import AnnotationStore, AuditionBundle, clock, digest


class AuditionTests(unittest.TestCase):
    def setUp(self):
        self.temp_parent = Path(__file__).resolve().parent.parent / ".logs"
        self.temp_parent.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=self.temp_parent)
        self.root = Path(self.temp.name)
        (self.root / "script.txt").write_text("A\n\nB\n", encoding="utf-8")
        units = [{"id": "01", "text": "A"}, {"id": "02", "text": "B"}]
        manifest = {
            "script_sha256": digest(self.root / "script.txt"),
            "segments": units,
        }
        self.takes = []
        for name, spans in (("a", [(0, 1), (1.25, 2)]), ("b", [(0, 1.5), (1.75, 2.5)])):
            audio = self.root / (name + ".wav")
            with wave.open(str(audio), "wb") as wav:
                wav.setparams((1, 2, 1000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\x01\x00" * int(spans[-1][1] * 1000))
            self.takes.append(
                {
                    "name": name,
                    "path": str(audio),
                    "sample_rate": 1000,
                    "samples": int(spans[-1][1] * 1000),
                    "sha256": digest(audio),
                    "segments": [
                        {
                            "segment": u["id"],
                            "text": u["text"],
                            "start_seconds": span[0],
                            "end_seconds": span[1],
                        }
                        for u, span in zip(units, spans)
                    ],
                }
            )
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.write_result(manifest)
        self.bundle = AuditionBundle(self.root)
        self.path = self.root / "notes.json"
        self.store = AnnotationStore(self.path, self.bundle)

    def write_result(self, manifest):
        (self.root / "result.json").write_text(
            json.dumps(
                {"script_sha256": manifest["script_sha256"], "versions": self.takes}
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        assert self.root.resolve().is_relative_to(self.temp_parent.resolve())
        self.temp.cleanup()

    def test_mark_edit_reopen_delete_without_touching_audio(self):
        before = digest(self.root / "a.wav")
        identity = self.store.add("a", 1456)
        self.store.edit(identity, "pronunciation", "word needs correction")
        reopened = AnnotationStore(self.path, self.bundle)
        self.assertEqual(reopened.data["markers"][0]["time_ms"], 1456)
        self.assertEqual(reopened.data["markers"][0]["segment"], "02")
        self.assertEqual(reopened.data["markers"][0]["note"], "word needs correction")
        reopened.remove(identity)
        self.assertEqual(AnnotationStore(self.path, self.bundle).data["markers"], [])
        self.assertEqual(digest(self.root / "a.wav"), before)

    def test_switch_maps_unit_offset_and_clamps_shorter_unit(self):
        self.assertEqual(self.bundle.corresponding_position("a", "b", 1456), 1956)
        self.assertEqual(self.bundle.corresponding_position("b", "a", 1490), 999)
        self.assertEqual(self.bundle.unit_at("a", 1100)["segment"], "01")
        self.assertEqual(clock(65432), "01:05.432")

    def test_move_preserves_identity_note_and_updates_unit_after_reopen(self):
        identity = self.store.add("a", 500, "delivery")
        self.store.edit(identity, "delivery", "Keep this note")
        original = dict(self.store.data["markers"][0])
        self.store.move(identity, 1456)
        moved = AnnotationStore(self.path, self.bundle).data["markers"][0]
        self.assertEqual(moved["time_ms"], 1456)
        self.assertEqual(moved["segment"], "02")
        for field in ("id", "take", "audio_sha256", "kind", "note"):
            self.assertEqual(moved[field], original[field])
        for endpoint in (0, 2000):
            self.store.move(identity, endpoint)
            self.assertEqual(self.store.data["markers"][0]["time_ms"], endpoint)

    def test_invalid_or_failed_move_keeps_existing_marker(self):
        identity = self.store.add("a", 500)
        original = self.path.read_bytes()
        for position in (-1, 2001, True, 1.2):
            with self.assertRaises(ValueError):
                self.store.move(identity, position)
            self.assertEqual(self.path.read_bytes(), original)
        with patch("voice_audition_store.os.replace", side_effect=OSError("locked")):
            with self.assertRaises(OSError):
                self.store.move(identity, 1500)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(self.store.data["markers"][0]["time_ms"], 500)

    def test_reject_out_of_range_or_wrong_audio_identity(self):
        for time in (-1, 2001, 1.2, True):
            with self.assertRaises(ValueError):
                self.store.add("a", time)
        self.assertFalse(self.path.exists())
        self.store.add("a", 500)
        data = json.loads(self.path.read_text("utf-8"))
        data["markers"][0]["audio_sha256"] = "bad"
        self.path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(ValueError):
            AnnotationStore(self.path, self.bundle)

    def test_external_changes_preserved_and_in_memory_state_not_advanced(self):
        self.store.add("a", 500)
        external = self.path.read_bytes() + b"\n"
        self.path.write_bytes(external)
        with self.assertRaises(RuntimeError):
            self.store.add("b", 800)
        self.assertEqual(len(self.store.data["markers"]), 1)
        self.assertEqual(self.path.read_bytes(), external)

    def test_failed_replace_preserves_notes_and_cleans_temporary_file(self):
        self.store.add("a", 500)
        previous = self.path.read_bytes()
        filenames = set(self.root.iterdir())
        with patch("voice_audition_store.os.replace", side_effect=OSError("locked")):
            with self.assertRaises(OSError):
                self.store.add("b", 800)
        self.assertEqual(self.path.read_bytes(), previous)
        self.assertEqual(len(self.store.data["markers"]), 1)
        self.assertEqual(set(self.root.iterdir()), filenames)

    def test_reject_changed_audio_script_and_corrupt_notes(self):
        (self.root / "a.wav").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            AuditionBundle(self.root)
        (self.root / "script.txt").write_text("changed", encoding="utf-8")
        with self.assertRaises(ValueError):
            AuditionBundle(self.root)
        self.path.write_text("{bad", encoding="utf-8")
        with self.assertRaises(ValueError):
            AnnotationStore(self.path, self.bundle)


if __name__ == "__main__":
    unittest.main()
