"""GPT-SoVITS adapter: one loaded model, Mandarin readings that can be replaced per character.

Runs inside the GPT-SoVITS runtime Python. Settings (under "engine" in audition-web.json):
folder, t2s_weights, vits_weights, ref_audio, ref_text, seed, speed, top_k, temperature,
support_folder (workspace folder holding taiwan_readings.py and the engine config) and
records (glob of JSON-lines generation records with id, text, seed, speed_factor, sha256).
"""

import hashlib
import json
import os
from collections import Counter
from pathlib import Path
import re
import sys
import threading
import time

TONE_MARKS = {"1": "", "2": "ˊ", "3": "ˇ", "4": "ˋ"}
TONE_NAMES = [("1", "一聲"), ("2", "二聲 ˊ"), ("3", "三聲 ˇ"), ("4", "四聲 ˋ"), ("5", "輕聲 ˙")]
BOPOMOFO_TONES = {"ˉ": "1", "ˊ": "2", "ˇ": "3", "ˋ": "4", "˙": "5"}
CONSONANTS = "ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙ"
BOPOMOFO = CONSONANTS + "ㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦㄧㄨㄩ"
# Characters the engine's text normalization swaps for another before it looks up readings.
ENGINE_REPLACES = {"嗯": "恩", "呣": "母"}
# Text the engine reads in words of its own: digits, some symbols, and the marks inside a number.
READ_BY_ENGINE = re.compile(r"[\d%％‰+=×÷<>℃°$￥€£]|(?<=\d)[-~～.:：,/](?=\d)")
# How the page names a character the engine made, where the simplified form differs.
AS_WRITTEN = {"点": "點", "万": "萬", "两": "兩", "亿": "億", "负": "負"}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Adapter:
    name = "GPT-SoVITS"
    reproducible = True
    discard_first = 1  # the first generation after loading differs in bytes from all later ones
    supports_readings = True
    reading_hint = "拼音加聲調數字或注音，例如 hao4、ㄏㄠˋ"

    def __init__(self, settings, workspace):
        self.settings = settings
        self.workspace = Path(workspace)
        self.support = self.workspace / settings.get("support_folder", "gpt")
        self.local = threading.local()
        self.lock = threading.Lock()
        self.state, self.detail = "loading", ""
        self._records = None
        sys.path.insert(0, str(self.support))
        import taiwan_readings

        self.taiwan = taiwan_readings

    def controls(self):
        settings = self.settings
        return [
            {
                "key": "speed",
                "label": "語速",
                "type": "number",
                "min": 0.6,
                "max": 1.3,
                "step": 0.05,
                "default": settings.get("speed", 1.0),
                "scales": "pace",
            },
            {"key": "seed", "label": "種子", "type": "integer", "default": settings.get("seed", 43), "reroll": True},
            {
                "key": "temperature",
                "label": "temperature",
                "type": "number",
                "min": 0.3,
                "max": 1.5,
                "step": 0.1,
                "default": settings.get("temperature", 1.0),
                "advanced": True,
            },
            {
                "key": "top_k",
                "label": "top_k",
                "type": "integer",
                "min": 1,
                "max": 50,
                "step": 1,
                "default": settings.get("top_k", 15),
                "advanced": True,
            },
        ]

    def defaults(self):
        return {control["key"]: control["default"] for control in self.controls()}

    # Existing audio

    def records(self):
        if self._records is None:
            by_hash, by_unit = {}, {}
            for path in sorted(self.workspace.glob(self.settings.get("records", "gpt/*.jsonl"))):
                for line in path.read_text(encoding="utf-8").splitlines():
                    record = json.loads(line)
                    if "sha256" in record:
                        by_hash[record["sha256"]] = record
                        by_unit[record["id"]] = record if path.name == "units.jsonl" else by_unit.get(record["id"], record)
            self._records = by_hash, by_unit
        return self._records

    def describe(self, unit, sha256, defaults=None):
        by_hash, by_unit = self.records()
        parameters = dict(self.defaults(), **(defaults or {}))
        record = by_hash.get(sha256)
        known = record is not None
        record = record or by_unit.get(unit["id"])
        if record:
            parameters["speed"] = record.get("speed_factor", parameters["speed"])
            parameters["seed"] = record.get("seed") if known else None
            return {"text": record["text"], "parameters": parameters, "seconds": record.get("seconds") if known else None}
        parameters["seed"] = None
        return {"text": self.taiwan.respell(unit.get("spoken") or unit["text"]), "parameters": parameters, "seconds": None}

    # Model

    def load(self):
        settings = self.settings
        engine = Path(settings["folder"])
        os.environ.update(
            HF_HUB_OFFLINE="1",
            TRANSFORMERS_OFFLINE="1",
            HF_HUB_DISABLE_TELEMETRY="1",
            PYTHONDONTWRITEBYTECODE="1",
            NUMBA_CACHE_DIR=str(self.support / "numba-cache"),
        )
        sys.dont_write_bytecode = True
        sys.path[:0] = [str(engine / "GPT_SoVITS"), str(engine)]
        os.chdir(engine)

        import numpy
        from pypinyin import Style, pinyin
        from pypinyin.style.bopomofo import BopomofoConverter
        import soundfile
        import text.chinese2 as chinese
        from text.symbols2 import symbols
        from text.zh_normalization.char_convert import tranditional_to_simplified
        import torch
        from TTS_infer_pack.TTS import TTS, TTS_Config

        self.numpy, self.soundfile, self.torch = numpy, soundfile, torch
        self.simplify = tranditional_to_simplified
        self._pinyin = lambda character: pinyin(
            character, style=Style.TONE3, heteronym=True, neutral_tone_with_five=True
        )[0]
        self._bopomofo = BopomofoConverter().to_bopomofo
        self.to_symbols = {key: value.split(" ") for key, value in chinese.pinyin_to_symbol_map.items()}
        self.symbols = set(symbols)
        self.to_pinyin = {}
        for key, value in self.to_symbols.items():
            self.to_pinyin.setdefault(tuple(value), key)
        self._learn_spellings()

        self.taiwan.install()
        torch.set_num_threads(4)
        config = TTS_Config(
            {
                "custom": {
                    "version": "v2",
                    "device": "cuda",
                    "is_half": True,
                    "t2s_weights_path": settings["t2s_weights"],
                    "vits_weights_path": settings["vits_weights"],
                    "bert_base_path": str(engine / "GPT_SoVITS/pretrained_models/chinese-roberta-wwm-ext-large"),
                    "cnhuhbert_base_path": str(engine / "GPT_SoVITS/pretrained_models/chinese-hubert-base"),
                }
            }
        )
        config.configs_path = str(self.support / "tts_infer.yaml")
        self.pipeline = TTS(config)
        self._install_hooks(chinese)

    def _install_hooks(self, chinese):
        """Track character positions through the engine's own text preprocessing.

        Overrides apply only inside preprocess() of the target text, so the reference
        text is untouched. Positions count the characters of every normalized text
        the Chinese front end receives, in order.
        """
        local = self.local
        preprocessor = self.pipeline.text_preprocessor
        original_g2p = chinese.g2p
        original_preprocess = preprocessor.preprocess
        original_phones = preprocessor.get_phones_and_bert
        original_bert = preprocessor.get_bert_inf
        torch = self.torch

        def g2p(norm_text):
            phones, word2ph = original_g2p(norm_text)
            cursor = getattr(local, "cursor", None)
            if cursor is None:
                return phones, word2ph
            offset = 0
            for index, character in enumerate(norm_text):
                width = word2ph[index]
                entry = {"i": cursor + index, "char": character, "reading": ""}
                if width == 2:
                    wanted = local.overrides.get(cursor + index)
                    if wanted:
                        if wanted["char"] != character:
                            raise ValueError("Reading override does not match the text at position %d" % (cursor + index))
                        phones[offset : offset + 2] = self.symbols_for(wanted["reading"])
                        entry["overridden"] = True
                    entry["reading"] = self.pinyin_of(phones[offset], phones[offset + 1])
                local.captured.append(entry)
                offset += width
            local.cursor = cursor + len(norm_text)
            return phones, word2ph

        def get_phones_and_bert(text, language, version, final=False):
            if getattr(local, "cursor", None) is not None:
                if final:
                    # The engine retries very short texts with a prefix; drop the first attempt.
                    local.cursor = local.base
                    del local.captured[local.base_length :]
                else:
                    local.base, local.base_length = local.cursor, len(local.captured)
            return original_phones(text, language, version, final)

        def get_bert_inf(phones, word2ph, norm_text, language):
            if getattr(local, "dry", False):
                return torch.zeros((1024, len(phones)), dtype=torch.float32)
            return original_bert(phones, word2ph, norm_text, language)

        def preprocess(text, lang, text_split_method, version="v2"):
            if getattr(local, "armed", False):
                local.cursor, local.captured = 0, []
            try:
                return original_preprocess(text, lang, text_split_method, version)
            finally:
                local.cursor = None

        chinese.g2p = g2p
        preprocessor.get_phones_and_bert = get_phones_and_bert
        preprocessor.get_bert_inf = get_bert_inf
        preprocessor.preprocess = preprocess

    # Readings: a reading is pinyin with a tone digit; its label is bopomofo. Input may also be bopomofo.

    def _learn_spellings(self):
        """Learn from the engine's syllable table how initials and finals are spelled, in pinyin and bopomofo."""
        self.initials, self.final_of_spelling = set(), {}
        self.from_bopomofo, self.initial_of_bopomofo, self.spelling_of_bopomofo = {}, {}, {}
        for base, (initial, final) in self.to_symbols.items():
            bopomofo = self._bopomofo(base + "1")
            self.from_bopomofo.setdefault(bopomofo, base)
            if initial in ("y", "w") or not base.startswith(initial):
                continue
            spelling = base[len(initial) :]
            self.initials.add(initial)
            self.final_of_spelling.setdefault(spelling, Counter())[final] += 1
            if bopomofo[0] in CONSONANTS:
                self.initial_of_bopomofo[bopomofo[0]] = initial
                self.spelling_of_bopomofo.setdefault(bopomofo[1:], Counter())[spelling] += 1

    def compose(self, base):
        """Initial and final symbols of a syllable missing from the table, such as bia, or None."""
        for initial in sorted(self.initials, key=len, reverse=True):
            finals = self.final_of_spelling.get(base[len(initial) :]) if base.startswith(initial) else None
            if finals:
                return initial, finals.most_common(1)[0][0]
        return None

    def parse_reading(self, reading):
        """Pinyin syllable and tone digit of a reading written in pinyin or bopomofo."""
        value = reading.strip().lower().replace("ü", "v").replace("u:", "v")
        if any(char in BOPOMOFO for char in value):
            tone = next((BOPOMOFO_TONES[char] for char in value if char in BOPOMOFO_TONES), "1")
            core = "".join(char for char in value if char in BOPOMOFO)
            base = self.from_bopomofo.get(core)
            if base is None and core[:1] in self.initial_of_bopomofo:
                spellings = self.spelling_of_bopomofo.get(core[1:])
                if spellings:
                    base = self.initial_of_bopomofo[core[0]] + spellings.most_common(1)[0][0]
            if base is None:
                raise ValueError("引擎的聲母與韻母拼不出這個讀音：" + reading)
            value = base + tone
        match = re.fullmatch(r"([a-z]+)([1-5])", value)
        if not match:
            raise ValueError("讀音要寫成拼音加聲調數字（例如 hao4）或注音（例如 ㄏㄠˋ）：" + reading)
        return match.group(1), match.group(2)

    def normalized(self, reading):
        return "".join(self.parse_reading(reading))

    def symbols_for(self, reading):
        base, tone = self.parse_reading(reading)
        pair = self.to_symbols.get(base) or self.compose(base)
        if not pair or pair[1] + tone not in self.symbols:
            raise ValueError("引擎的聲母與韻母拼不出這個讀音：" + reading)
        self.to_pinyin.setdefault(tuple(pair), base)
        return [pair[0], pair[1] + tone]

    def pinyin_of(self, initial, final):
        return self.to_pinyin[(initial, final[:-1])] + final[-1]

    def label(self, reading):
        if not reading:
            return ""
        base, tone = reading[:-1], reading[-1]
        symbols = self._bopomofo(base + "1")
        return "˙" + symbols if tone == "5" else symbols + TONE_MARKS[tone]

    def character_readings(self, character):
        """Readings a character can supply, the Taiwan reading first."""
        simplified = self.simplify(character)
        found = []
        for reading in [self.taiwan.READINGS.get(character), self.taiwan.READINGS.get(simplified)] + list(
            self._pinyin(character)
        ):
            reading = (reading or "").replace("ü", "v")
            if re.fullmatch(r"[a-z]+[1-5]", reading) and reading[:-1] in self.to_symbols and reading not in found:
                found.append(reading)
        return [{"reading": reading, "label": self.label(reading)} for reading in found]

    @staticmethod
    def language(text):
        return "zh" if re.search(r"[A-Za-z]", text) else "all_zh"

    def _arm(self, overrides, dry):
        local = self.local
        local.overrides = {}
        for item in overrides or []:
            self.symbols_for(item["reading"])
            local.overrides[int(item["i"])] = dict(item, reading=self.normalized(item["reading"]))
        local.armed, local.dry, local.captured = True, dry, []

    def _disarm(self):
        self.local.armed = self.local.dry = False
        self.local.cursor = None

    def readings(self, text, overrides=None):
        """Final reading of every normalized character, without using the GPU."""
        self._arm(overrides, dry=True)
        try:
            self.pipeline.text_preprocessor.preprocess(text, self.language(text), "cut0", "v2")
            captured = self.local.captured
        finally:
            self._disarm()
        for entry in captured:
            reading = entry["reading"]
            entry["label"] = self.label(reading)
            entry["shown"] = entry["char"]
            entry["choices"] = [
                {"label": name, "reading": reading[:-1] + tone} for tone, name in TONE_NAMES
            ] if reading else []
        # Find each character in the text as written. The engine works on simplified text, leaves out what
        # it reads by other rules (words in Latin letters) and adds characters of its own (numerals for
        # digits), so the two are aligned as a longest common subsequence. Walking back from the end puts a
        # written numeral on the last equal character, because numerals made from digits come before it.
        written = [
            (at, ENGINE_REPLACES.get(char, self.simplify(char)))
            for at, char in enumerate(text)
            if "㐀" <= char <= "鿿" or char == "〇"
        ]
        spoken = [entry for entry in captured if entry["reading"]]
        table = [[0] * (len(spoken) + 1) for _ in range(len(written) + 1)]
        for row, (_, char) in enumerate(written):
            for column, entry in enumerate(spoken):
                table[row + 1][column + 1] = (
                    table[row][column] + 1 if char == entry["char"] else max(table[row][column + 1], table[row + 1][column])
                )
        row, column = len(written), len(spoken)
        while row and column:
            at, char = written[row - 1]
            if char == spoken[column - 1]["char"]:
                spoken[column - 1]["at"] = at
                spoken[column - 1]["shown"] = text[at]
                row, column = row - 1, column - 1
            elif table[row][column - 1] >= table[row - 1][column]:
                column -= 1
            else:
                row -= 1
        # Readings left over belong to text the engine reads in its own words, such as digits. They are
        # placed together on that stretch of the text between the written characters on either side.
        start, group = 0, []
        for entry in spoken + [None]:
            if entry is not None and "at" not in entry:
                group.append(entry)
                continue
            if group:
                self.place_group(text, start, len(text) if entry is None else entry["at"], group)
                group = []
            if entry is not None:
                start = entry["at"] + 1
        return captured

    @staticmethod
    def joined(captured):
        return " ".join(entry["reading"] or entry["char"] for entry in captured)

    def recorded_readings(self, text, overrides=None):
        """The readings a take generated now from this text and these overrides would record."""
        return self.joined(self.readings(text, overrides))

    @staticmethod
    def place_group(text, start, end, group):
        """Give the readings the engine made from text[start:end] the stretch they come from."""
        runs = []
        for match in READ_BY_ENGINE.finditer(text, start, end):
            if runs and runs[-1][1] == match.start():
                runs[-1][1] = match.end()
            else:
                runs.append([match.start(), match.end()])
        if not runs:
            return
        digits = [sum(char.isdecimal() for char in text[first:last]) for first, last in runs]
        if len(runs) > 1 and sum(digits) == len(group):
            shares = digits
        else:
            runs, shares = [[runs[0][0], runs[-1][1]]], [len(group)]
        entries = iter(group)
        for (first, last), share in zip(runs, shares):
            for part in range(share):
                entry = next(entries)
                entry.update(at=first, span=last - first, part=part, shown=AS_WRITTEN.get(entry["char"], entry["char"]))

    # Generation

    def generate(self, target, text, parameters, overrides=None):
        """Write one take to target and return its record."""
        settings = self.settings
        values = dict(self.defaults(), **{key: value for key, value in parameters.items() if value is not None})
        request = {
            "text": text,
            "text_lang": self.language(text),
            "ref_audio_path": settings["ref_audio"],
            "prompt_text": settings["ref_text"],
            "prompt_lang": "all_zh",
            "seed": int(values["seed"]),
            "top_k": int(values["top_k"]),
            "top_p": 1.0,
            "temperature": float(values["temperature"]),
            "text_split_method": "cut0",
            "batch_size": 1,
            "speed_factor": float(values["speed"]),
            "streaming_mode": False,
            "parallel_infer": False,
            "repetition_penalty": 1.35,
        }
        numpy, soundfile = self.numpy, self.soundfile
        with self.lock:
            clock = time.monotonic()
            self._arm(overrides, dry=False)
            try:
                output = list(self.pipeline.run(request))
                captured = self.local.captured
            finally:
                self._disarm()
            if len(output) != 1:
                raise RuntimeError("Expected one complete output")
            rate, samples = output[0]
            target = Path(target)
            soundfile.write(str(target), samples, rate, subtype="PCM_16")
            decoded, actual_rate = soundfile.read(str(target), dtype="float32")
            peak = float(numpy.max(numpy.abs(decoded)))
            level = float(numpy.sqrt(numpy.mean(decoded**2)))
            if not (numpy.isfinite(decoded).all() and 0.01 < peak <= 1 and level > 0.001):
                target.unlink()
                raise RuntimeError("Silent or invalid audio")
            return {
                "text": text,
                "parameters": {
                    "speed": round(float(values["speed"]), 3),
                    "seed": int(values["seed"]),
                    "temperature": float(values["temperature"]),
                    "top_k": int(values["top_k"]),
                },
                "overrides": [
                    {"i": int(item["i"]), "char": item["char"], "reading": self.normalized(item["reading"])}
                    for item in overrides or []
                ],
                "readings": self.joined(captured),
                "seconds": round(len(decoded) / actual_rate, 3),
                "generation_seconds": round(time.monotonic() - clock, 3),
                "sha256": digest(target),
            }
