# ADR-0012: Preparation of Recordings, Speech Recognition and Sentence Checks

- Status: Accepted
- Date: 2026-11-27
- Deciders: project owner

## Context
Recordings are prepared for fine-tuning a voice model: noise removal, reverb removal, cutting into clips and speech-to-text, with transcripts in Traditional Chinese that the creator can correct (FR-3.5 in [03 Requirements](../03-requirements.md), Should). Sentences are checked automatically: before generation, sentences likely to go wrong are flagged; after generation, speech recognition is compared with the text to find dropped words, and silent or too-quiet sentences are flagged, each with its reason (FR-3.7, Should). Speech recognition is used again for subtitles in a later stage (FR-5.9, FR-5.10), which a later record covers.

The criteria: code loaded into the tool's own process is permissively licensed, and the engine and model suggested by default allow commercial use ([ADR-0002](0002-third-party-licensing.md)); inference fits a graphics card with 8 GB of memory on Windows 11 (NFR-1, NFR-2); works offline once installed; Traditional Chinese as written in Taiwan, with Japanese and English; a clip keeps a sample rate suited to training; and a flagged sentence states what differs.

What the sources say, as read on 2026-11-27:

- GPT-SoVITS prepares recordings [in the order vocal separation, slicing, speech recognition and labelling; the heading of its noise removal tool is commented out and reads that the tool is unstable, should not be used yet and may degrade the model](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/webui.py). That tool [loads a model named for 16 kHz](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/tools/cmd-denoise.py). For speech recognition it offers [two FunASR models for Chinese and faster-whisper for other languages](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/tools/asr/config.py), and its faster-whisper script [hands audio detected as Chinese over to FunASR](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/tools/asr/fasterwhisper_asr.py).
- The documentation of Applio, a voice conversion tool, advises on a training data set: [avoid strong gating, compression, denoising or reverb removal simply because they are available, and apply noise reduction only where necessary](https://docs.applio.org/guides/how-create-datasets).
- faster-whisper is under the [MIT licence](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE). Its [README](https://github.com/SYSTRAN/faster-whisper/blob/master/README.md) reports 4525 MB of graphics memory for the large-v2 model at 16-bit precision on a card with 8 GB, offers word-level timestamps and a voice activity filter, and requires the cuBLAS and cuDNN libraries for CUDA 12, which on Windows are obtained separately. [faster-whisper 1.2.1](https://pypi.org/project/faster-whisper/) depends on [CTranslate2 4.9.1](https://pypi.org/project/ctranslate2/), MIT, which has a Windows wheel.
- The Whisper model [large-v3 is under the Apache-2.0 licence](https://huggingface.co/openai/whisper-large-v3); [large-v3-turbo is under the MIT licence and has 4 decoding layers instead of 32, which makes it faster at a minor cost in quality](https://huggingface.co/openai/whisper-large-v3-turbo).
- [Breeze ASR 25](https://huggingface.co/MediaTek-Research/Breeze-ASR-25) is a fine-tuned Whisper large-v2 under the Apache-2.0 licence, optimised for Taiwanese Mandarin and for Mandarin mixed with English; its languages are Chinese and English. Its model card reports an error rate of 7.97 on the Taiwanese Mandarin set of Common Voice 16.
- Qwen3-ASR [recognises 30 languages, and its companion aligner gives timestamps for up to 5 minutes of speech in 11 languages](https://github.com/QwenLM/Qwen3-ASR/blob/main/README.md).
- [OpenCC](https://github.com/BYVoid/OpenCC/blob/master/README.md) converts between Simplified and Traditional Chinese, with a configuration for the Taiwan standard; it is under the Apache License 2.0, and [OpenCC 1.4.2](https://pypi.org/project/OpenCC/) has a Windows wheel.
- audio-slicer is under the [MIT licence](https://github.com/openvpi/audio-slicer/blob/main/LICENSE), needs only NumPy, and [measures the level of each frame and cuts at the quietest frame inside a silent stretch](https://github.com/openvpi/audio-slicer/blob/main/README.md).
- [Silero VAD](https://github.com/snakers4/silero-vad/blob/master/README.md), a voice activity detector, is under the MIT licence, processes a chunk in under a millisecond on one processor thread, and takes audio at 8 or 16 kHz.
- The evaluation script of seed-tts-eval [recognises Chinese with Paraformer and English with Whisper large-v3, converts the recognised text to Simplified Chinese with zhconv, removes all punctuation and then measures the errors](https://github.com/BytedanceSpeech/seed-tts-eval/blob/main/run_wer.py). [zhconv](https://pypi.org/project/zhconv/) is under GPLv2 or later.
- An example in the CosyVoice repository [converts the reference text to pinyin with pypinyin before comparing](https://github.com/FunAudioLLM/CosyVoice/blob/main/examples/grpo/cosyvoice2/token2wav_asr_server.py). [pypinyin 0.55.0](https://pypi.org/project/pypinyin/) is under the MIT licence and is pure Python.
- [RapidFuzz 3.14.6](https://pypi.org/project/RapidFuzz/), which computes edit distances and the edit operations behind them, is under the MIT licence and has a Windows wheel.
- The checking tool of ebook2audiobook [reports sentences without regenerating them, and sets its thresholds from factors applied to values of the whole book, with a floor](https://github.com/DrewThomasson/ebook2audiobook/blob/main/tools/check_audiobook_hallucinations.py).

## Options Considered
1. Noise and reverb removal as optional steps, speech recognition as a module with faster-whisper first, and comparison done by the tool — follows the two sources that advise against routine noise removal; one recognition engine covers Chinese, Japanese and English; the comparison shows which characters differ. Whisper does not fix the script of its Chinese output (a helper's report), so a conversion step is needed.
2. Noise and reverb removal as fixed steps — what the wording of FR-3.5 suggests at first reading. The noise removal model GPT-SoVITS uses works at 16 kHz, and a helper reported that the dereverberation weights in common use are under the GPL or forbid commercial use, and that dereverberation by signal processing does little for a recording from one microphone. Not verified.
3. FunASR as the first recognition engine for Chinese — the choice of GPT-SoVITS and of the evaluation scripts read. A helper reported that its output appears to be Simplified Chinese, that the package has many dependencies, and that some of its models are under an agreement the publisher may revise. Not verified.
4. Breeze ASR 25 or Qwen3-ASR as the first engine — Breeze ASR 25 is made for Taiwanese Mandarin but has no Japanese and its graphics memory use is not documented; for Qwen3-ASR a helper found no statement on Windows or on graphics memory. Neither has been run on the baseline hardware.
5. Automatic regeneration of a failed sentence — a helper reported two audiobook tools that retry two or three times and keep the best take. The requirement asks for a list with reasons; regeneration costs time on the graphics card and stays the creator's decision.
6. Comparison through an evaluation library as the evaluation scripts do — they depend on zhconv, which ADR-0002 does not allow in the tool's process.

## Decision
We chose option 1.

1. **Order of preparation.** Vocal separation only when a recording has background music, then cutting into clips, speech recognition, and correction by the creator. Noise removal and reverb removal are optional steps and are off by default.
2. **Cutting.** The tool cuts at silence itself. The shortest and longest clip are declared by the fine-tuning module, since engines differ.
3. **Speech recognition is a module.** The first module uses faster-whisper with Whisper large-v3 as the suggested model. Breeze ASR 25, Qwen3-ASR and the FunASR models are candidates, each after it has been run on the baseline hardware.
4. **Script of the transcript.** Recognised Chinese is converted to Traditional Chinese of the Taiwan standard with OpenCC before it is shown or compared.
5. **Comparison after generation.** The tool brings the text and the recognised text to one script, removes punctuation, and compares them character by character, so that a flagged sentence states which characters are missing or added. Chinese characters that sound the same are not counted as differences; the comparison uses pinyin for that, the form in which readings are stored ([ADR-0010](0010-speech-synthesis-engines.md)).
6. **Flag, do not regenerate.** A sentence that fails a check is listed with its reason. Regenerating it is the creator's action.
7. **Other checks after generation.** Silence, low level and a length out of proportion to the text are measured by the tool. The threshold for length is relative to the other sentences of the same run.
8. **Checks before generation** are rules in the tool: no engine is involved.

## Consequences
- Positive: one recognition module serves the preparation of recordings and the check after generation; the default model and the code in the tool's process are permissively licensed; recordings are not altered by default; a transcript is in Traditional Chinese whichever engine produced it.
- Negative / costs: a creator with a poor recording decides about noise removal themselves; the graphics libraries faster-whisper needs on Windows are one more thing to obtain; the comparison and its normalisation are code of the tool; recognition errors cause false flags.
- Follow-ups:
  - The modules for vocal separation and noise removal are chosen when they are built. A helper reported candidates with permissive licences for code and weights (DeepFilterNet, the 48 kHz model of ClearerVoice-Studio) and a separation package under the MIT licence whose weights carry licences of their own (audio-separator). Not verified beyond the package licences on PyPI.
  - The error rate of Whisper large-v3 on read Traditional Chinese, and on synthesised speech, is measured before the thresholds are set; no figures were found.
  - How a sentence with digits is compared, since recognition may write a number in digits where the text has characters, is decided in the architecture stage after trying it.
  - The comparison of Japanese text, where one word can be written in kanji or kana, is not settled; a helper reported that the library other tools use for it is under the GPL.
  - Whether a voice activity detector is added to cutting at silence is decided when cutting is built; Silero VAD is the candidate.
  - Confidence is high for the order of preparation and the way of comparing, and moderate for the choice of model. The suggested model changes if a candidate proves clearly more accurate on Traditional Chinese on the baseline hardware; the form of the module does not.
