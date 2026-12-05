"""NagiFlow module: speech synthesis with GPT-SoVITS version 2.

The engine is an existing GPT-SoVITS installation named by the setting
engine_folder; its shared Chinese RoBERTa and HuBERT models are read from there.
A voice is a folder holding gpt.ckpt and sovits.pth (model format gpt-sovits-v2).
"""

import json
import os
import random
import sys
import tempfile
import wave
from pathlib import Path

import nagiflow_module as nm

HERE = Path(__file__).resolve().parent
FLICKS_PER_SECOND = 705_600_000
REFERENCE_SECONDS = (3.0, 10.0)
ENGINE_LANGUAGES = {"zh": "all_zh", "en": "en", "ja": "all_ja"}
PRETRAINED_V2 = (
    "gsv-v2final-pretrained/s1bert25hz-5kh-longer-epoch=12-step=369668.ckpt",
    "gsv-v2final-pretrained/s2G2333k.pth",
)
WARM_UP_TEXT = "你好。"


def engine_language(tag):
    return ENGINE_LANGUAGES[tag.split("-")[0].lower()]


class GptSovits(nm.Module):
    name = "gpt-sovits"
    version = "0.1.0"

    def __init__(self):
        declaration = json.loads((HERE / "module.json").read_text(encoding="utf-8"))
        self.mode = declaration["modes"][0]
        self.tts = None
        self.weights = (None, None)
        self.scratch = Path(tempfile.mkdtemp(prefix="nagiflow-gpt-sovits-"))

    def load(self, budget):
        if (
            self.mode["graphics_memory"] > budget["graphicsMemory"]
            or self.mode["system_memory"] > budget["systemMemory"]
        ):
            raise nm.ModuleError(
                nm.ErrorCode.OUT_OF_MEMORY, "No mode fits the budget", budget
            )
        engine = Path(self.settings["engine_folder"]).resolve()
        # The engine opens its own files by paths relative to its folder.
        os.chdir(engine)
        sys.path[:0] = [str(engine / "GPT_SoVITS"), str(engine)]
        import librosa
        import numpy
        from TTS_infer_pack.TTS import TTS, TTS_Config

        self.librosa = librosa
        self.numpy = numpy
        models = engine / "GPT_SoVITS" / "pretrained_models"
        gpt, sovits = (str(models / name) for name in PRETRAINED_V2)
        config = TTS_Config(
            {
                "custom": {
                    "version": "v2",
                    "device": "cuda",
                    "is_half": True,
                    "t2s_weights_path": gpt,
                    "vits_weights_path": sovits,
                    "bert_base_path": str(models / "chinese-roberta-wwm-ext-large"),
                    "cnhuhbert_base_path": str(models / "chinese-hubert-base"),
                }
            }
        )
        # Keep the engine from rewriting the configuration in its own folder.
        config.configs_path = str(self.scratch / "tts_infer.yaml")
        self.tts = TTS(config)
        self.weights = (gpt, sovits)
        self._warm_up()
        return self.mode["name"]

    def _warm_up(self):
        reference = self.scratch / "warm-up.wav"
        rate = 32000
        noise = (
            self.numpy.random.default_rng(0).standard_normal(rate * 4) * 300
        ).astype(self.numpy.int16)
        with wave.open(str(reference), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(rate)
            audio.writeframes(noise.tobytes())
        for _ in self.tts.run(
            self._inputs(WARM_UP_TEXT, "all_zh", str(reference), "", "all_zh", 0, 1.0)
        ):
            pass

    def _inputs(self, text, text_lang, ref_path, ref_text, ref_lang, seed, speed):
        return {
            "text": text,
            "text_lang": text_lang,
            "ref_audio_path": ref_path,
            "prompt_text": ref_text,
            "prompt_lang": ref_lang,
            "seed": seed,
            "speed_factor": speed,
            "top_k": 15,
            "top_p": 1.0,
            "temperature": 1.0,
            "text_split_method": "cut5",
            "batch_size": 1,
            "streaming_mode": False,
            "return_fragment": True,
            "parallel_infer": False,
            "repetition_penalty": 1.35,
        }

    def run(self, request, function, parameters, output_folder):
        if function != "speech_synthesis":
            raise nm.ModuleError(
                nm.ErrorCode.INVALID_PARAMS, f"Unknown function {function}"
            )
        missing = [
            name for name in ("text", "model", "reference") if name not in parameters
        ]
        reference = parameters.get("reference")
        if not missing and not (isinstance(reference, dict) and "path" in reference):
            missing = ["reference.path"]
        if missing:
            raise nm.ModuleError(
                nm.ErrorCode.INVALID_PARAMS,
                "Required parameters are missing",
                {"missing": missing},
            )
        model = Path(parameters["model"])
        gpt, sovits = str(model / "gpt.ckpt"), str(model / "sovits.pth")
        missing = [
            Path(path).name for path in (gpt, sovits) if not Path(path).is_file()
        ]
        if missing:
            raise nm.ModuleError(
                nm.ErrorCode.INVALID_PARAMS,
                "The model folder lacks files of the format gpt-sovits-v2",
                {"missing": missing},
            )
        if not Path(reference["path"]).is_file():
            raise nm.ModuleError(
                nm.ErrorCode.INVALID_PARAMS, "The reference recording does not exist"
            )
        seconds = self.librosa.get_duration(path=reference["path"])
        low, high = REFERENCE_SECONDS
        if not low <= seconds <= high:
            raise nm.ModuleError(
                nm.ErrorCode.INVALID_PARAMS,
                "The reference recording must last 3 to 10 seconds",
                {"minimum": low, "maximum": high, "actual": round(seconds, 2)},
            )
        language = parameters.get("language", "zh")
        reference_language = reference.get("language", language)
        seed = parameters.get("seed")
        if seed is None:
            seed = random.SystemRandom().randrange(2**32)
        speed = parameters.get("speed", 1.0)

        if gpt != self.weights[0]:
            self.tts.init_t2s_weights(gpt)
        if sovits != self.weights[1]:
            self.tts.init_vits_weights(sovits)
        self.weights = (gpt, sovits)

        inputs = self._inputs(
            parameters["text"],
            engine_language(language),
            reference["path"],
            reference.get("text", ""),
            engine_language(reference_language),
            seed,
            speed,
        )
        pieces, rate = [], None
        for index, (rate, samples) in enumerate(self.tts.run(inputs), 1):
            request.check_cancelled()
            pieces.append(samples)
            request.progress(index, message=f"fragment {index}")
        request.check_cancelled()
        audio = self.numpy.concatenate(pieces).astype(self.numpy.int16)
        with wave.open(str(Path(output_folder) / "speech.wav"), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(rate)
            handle.writeframes(audio.tobytes())
        return {
            "files": [
                {
                    "path": "speech.wav",
                    "properties": {
                        "sampleRate": rate,
                        "channels": 1,
                        "duration": len(audio) * FLICKS_PER_SECOND // rate,
                    },
                }
            ],
            "settings": dict(
                parameters,
                language=language,
                reference=dict(reference, language=reference_language),
                seed=seed,
                speed=speed,
            ),
        }


if __name__ == "__main__":
    nm.serve(GptSovits())
