"""Speech engine adapters of the audition web tool.

The server, the store and the page know no engine. An adapter module in this
package defines a class Adapter with:

    name                    shown on the page
    state, detail           "loading", "verifying", "ready", "failed" or "mismatch", and an explanation
    reproducible            True when equal requests give equal bytes
    discard_first           generations to discard after loading before bytes are comparable
    supports_readings       True when the adapter can show and replace single-character readings
    load()                  load the model; may take long
    controls()              the adjustable parameters, each a dict with key, label, type ("number" or
                            "integer"), default, and optionally min, max, step, advanced, reroll, scales.
                            The control marked reroll is the one whose other values give other takes.
                            A control with scales "pace" changes the speaking rate in proportion to
                            its value; the page then shows and sets the rate itself, in spoken
                            characters or words a minute, and converts it to this control.
    describe(unit, sha256)  {"text", "parameters", "seconds"} of the existing audio of a unit, from
                            the engine's own records when the hash is known, else the request the
                            adapter would send for the unit; unknown parameter values are None
    generate(target, text, parameters, overrides)
                            write one take as PCM16 mono WAV and return
                            {"text", "parameters", "overrides", "seconds", "sha256", ...}
    readings(text, overrides), character_readings(character)
                            only when supports_readings. A reading entry carries "at", the index of
                            its character in the given text, when that character can be located.
                            Readings the engine made from a stretch of the text, such as the numerals
                            for digits, share the "at" of the start of the stretch and carry "span",
                            its length, and "part", their place among the readings of that stretch.
    recorded_readings(text, overrides)
                            only when supports_readings: the "readings" value that generate() would
                            record for this text and these overrides. A request equal to an earlier
                            take reuses that take only when its recorded readings are the same.

The workspace's audition-web.json names the adapter module and holds its settings under "engine".
"""

import importlib


def create(settings, workspace):
    module = importlib.import_module("engines." + settings["adapter"])
    return module.Adapter(settings, workspace)


class NoEngine:
    """Stands in when no engine is loaded: existing audio can be played, marked and adjusted."""

    name = "none"
    reproducible = False
    discard_first = 0
    supports_readings = False

    def __init__(self, detail="No engine"):
        self.state, self.detail = "failed", detail

    def controls(self):
        return []

    def describe(self, unit, sha256):
        return {"text": unit["text"], "parameters": {}, "seconds": None}
