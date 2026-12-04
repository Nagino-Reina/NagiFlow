# ADR-0010: First Speech Synthesis and Fine-Tuning Engines

- Status: Accepted
- Date: 2026-11-26
- Deciders: project owner

## Context
Speech is generated sentence by sentence and in bulk, and a sentence can be given its own voice model and reference recording (FR-3.1 in [03 Requirements](../03-requirements.md)). The reading of a character, the text sent to the engine and the speed can be changed for one sentence (FR-3.2), and reading rules apply to the whole project (FR-3.3). A voice model can be fine-tuned from prepared recordings (FR-3.6, Should). The baseline hardware has a graphics card with 8 GB of memory (NFR-2). An engine joins the tool as a module that can be replaced ([ADR-0003](0003-engine-module-execution.md)), so this record chooses which engines get a module first; it does not make any engine a premise of the design.

The criteria: the engine and model suggested by default allow commercial use of the result ([ADR-0002](0002-third-party-licensing.md)); inference fits the baseline hardware on Windows 11; a voice can be cloned from a reference recording; Traditional Chinese text read as Mandarin spoken in Taiwan, with Japanese and English; the reading of one character can be corrected; fine-tuning where the engine offers it; and continuing maintenance.

What the sources say, as read on 2026-11-26:

- GPT-SoVITS is under the [MIT licence](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/LICENSE). Its [README](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/README.md) describes cloning from a 5-second sample, fine-tuning with 1 minute of training data, an integrated package for Windows, and a real-time factor of 0.028 on an RTX 4060 Ti for one of its model versions. Its text front end [converts Traditional Chinese to Simplified Chinese before further processing](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/GPT_SoVITS/text/zh_normalization/text_normlization.py). The repository page shows it [as a fork of a repository under the bilibili organisation](https://github.com/RVC-Boss/GPT-SoVITS); no statement on the reason was found.
- VoxCPM2 is [released under the Apache-2.0 licence; its README states about 8 GB of video memory, full and LoRA fine-tuning from 5 to 10 minutes of audio, and Python 3.10 to 3.12 with PyTorch 2.5.0 or later](https://github.com/OpenBMB/VoxCPM/blob/main/README.md). Its usage guide accepts [pinyin with tone numbers in braces, such as `{ni3}{hao3}`, with text normalisation switched off](https://voxcpm.readthedocs.io/en/latest/usage_guide.html).
- Records of the earlier desktop proof in [the development handoff](../development-handoff.md), from October 2026 on an RTX 3070: for one passage, GPT-SoVITS generated in 24.47 seconds after 26.79 seconds of start-up with a peak Torch allocation of 1295.3 MiB; VoxCPM2 generated in 75.34 and 84.63 seconds after 39.47 seconds of start-up with a peak of 5895.6 MiB. The VoxCPM2 environment used Python 3.13.13 and Torch 2.11.0+cu130. On audition, one VoxCPM2 sample was judged comparable to GPT-SoVITS and another had a slight mainland accent towards its end.
- IndexTTS-2.5 was [released on 2026-08-10 for Chinese, English, Japanese, Spanish and Arabic, accepts a reading written beside a character, as in `<行|XING2>`, and has a speed control](https://github.com/index-tts/index-tts/blob/main/README.md). Its [licence is the bilibili Model Use License Agreement](https://github.com/index-tts/index-tts/blob/main/LICENSE): a separate licence is required above a revenue threshold, which the English text gives as RMB 1 billion and [the Chinese text](https://github.com/index-tts/index-tts/blob/main/LICENSE_ZH.txt) as RMB 100 million, with the Chinese text prevailing; the model may not be used to improve another AI model that is commercial.
- CosyVoice is under the [Apache-2.0 licence](https://github.com/FunAudioLLM/CosyVoice/blob/main/LICENSE) and [supports correcting pronunciation with Chinese pinyin and English CMU phonemes](https://github.com/FunAudioLLM/CosyVoice/blob/main/README.md); the same README carries a disclaimer that its content is for academic purposes only.
- BreezyVoice is [a voice-cloning system adapted for Taiwanese Mandarin with phonetic control through Zhuyin, written as `好[:ㄏㄠ3]`](https://github.com/mtkresearch/BreezyVoice/blob/main/README.md). Its [requirements](https://github.com/mtkresearch/BreezyVoice/blob/main/requirements.txt) include a package built for Linux only.
- MOSS-TTS states that [its models are under the Apache License 2.0 and that its 8B model fits on an 8 GB graphics card through its llama.cpp pipeline](https://github.com/OpenMOSS/MOSS-TTS/blob/main/README.md).
- [SSML 1.1](https://www.w3.org/TR/speech-synthesis11/), a W3C Recommendation of 2010, allows only `ipa`, values of a registry, and vendor-defined names as the alphabet of a pronunciation; its own Chinese example uses a vendor-defined name for pinyin.
- [ISO 7098:2015](https://www.iso.org/standard/61420.html), Romanization of Chinese, was reviewed and confirmed in 2026.
- [g2pW](https://github.com/GitYCC/g2pW/blob/master/README.md) converts Traditional Chinese sentences to Zhuyin with tone numbers by default, and to pinyin on request.

## Options Considered
1. GPT-SoVITS and VoxCPM2 first — both permissively licensed, both already run on the baseline hardware with measurements on record, and complementary: one is fast, light on memory and fine-tunes from little data, the other clones a voice without training. Their Python and Torch versions differ, which exercises the separate environments of ADR-0003. Neither is documented for Mandarin as spoken in Taiwan, and GPT-SoVITS has no documented way to write a reading inside a sentence.
2. IndexTTS-2.5 first — the most direct control of readings among the engines read. Its licence is a custom agreement, so it cannot be the default under ADR-0002; a helper reported no official training code.
3. CosyVoice, MOSS-TTS or BreezyVoice first — permissive licences and reading control, but none has been run on the baseline hardware, CosyVoice's installation guide covers Linux only (a helper's report), MOSS-TTS reaches 8 GB through one pipeline whose use on Windows was not found, and BreezyVoice depends on a Linux-only package.
4. Engines set aside on helpers' reports, not verified: Fish Speech and Higgs Audio (24 GB or more), F5-TTS, Spark-TTS, MaskGCT and XTTS-v2 (weights that forbid commercial use), VibeVoice (speech synthesis code removed by its publisher), Chatterbox (retired by its publisher), Qwen3-TTS (no way to give a reading), Kokoro (no voice cloning).
5. A runtime that serves many model families through one program (audio.cpp) — a helper reported that two audiobook tools adopted it. Not examined; a lead for a later module.

## Decision
We chose option 1.

1. **First modules.** GPT-SoVITS and VoxCPM2 are the first speech synthesis modules. GPT-SoVITS is also the first fine-tuning module. Neither is a premise: the production flows use the module interface only.
2. **Later candidates.** IndexTTS-2.5, CosyVoice, MOSS-TTS and BreezyVoice are candidates for further modules, each after it has been installed and run on the baseline hardware. A module whose engine or model does not allow commercial use, or is under a custom agreement, is labelled in the interface and is not suggested by default.
3. **Common parameters.** A speech module is given the text, the language, the voice model, the reference recording with its transcript, the speed, the seed and the readings of individual characters. Each module declares which of these it supports and adds parameters of its own, as ADR-0003 provides.
4. **Readings.** A Mandarin reading is stored as Hanyu Pinyin with a tone number. The interface shows and accepts readings in Zhuyin or in pinyin, and the creator switches between the two. Each module converts a stored reading into the form its engine accepts. Which reading a character has in Taiwan is a matter of the reading data, not of the notation. Readings in other languages are stored in a notation of that language.
5. **Text sent to the engine.** A conversion an engine needs, such as Traditional to Simplified characters, is done by its module on the text it sends; the manuscript is not changed.

## Consequences
- Positive: the default engines allow commercial use; both have run on the baseline hardware; one stored form of a reading serves engines that take pinyin and engines that take Zhuyin; the creator does not need to know pinyin.
- Negative / costs: correcting a reading in GPT-SoVITS is the module's work, since the engine has no syntax for it; VoxCPM2 leaves little headroom on 8 GB and is the slower of the two; no engine's documentation covers Mandarin as spoken in Taiwan, so accent is judged by listening.
- Follow-ups:
  - The exact spelling of a stored reading (the neutral tone, the vowel ü, the retroflex suffix) and the conversion table to and from Zhuyin are set in the architecture stage.
  - The source of reading suggestions is decided with FR-3.3; g2pW is a candidate, since a helper reported that the labels of its public model carry readings used in Taiwan. Not verified, and not run.
  - Whether VoxCPM2 honours a pinyin reading inside a Chinese sentence is checked when its module is written.
  - Fine-tuning VoxCPM2 on the baseline hardware is not assumed; a helper reported documentation figures well above 8 GB.
  - The experiment listed in ADR-0003 can use GPT-SoVITS.
  - Confidence is moderate to high. The decision is revisited if a candidate engine proves clearly better on the baseline hardware in quality and in control of readings, or if the licence or maintenance of a first module changes.
  - Warming up was settled on 2026-12-04 in [15 Module Protocol](../15-module-protocol.md) section 5: a module runs one short generation of its own while loading, before it reports ready, and the protocol has no field for it. The common parameters of decision 3 are the function `speech_synthesis` in section 11 of that document.
