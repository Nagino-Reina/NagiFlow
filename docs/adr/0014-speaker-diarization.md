# ADR-0014: Telling Speakers Apart

- Status: Accepted
- Date: 2026-11-27
- Deciders: project owner

## Context
A manuscript is produced from a recording of speech, each sentence with its time and its speaker, and the creator corrects the text and names the speakers (FR-2.4 in [03 Requirements](../03-requirements.md), Should). A manuscript is exported with one sentence per row (FR-2.5, Should). When recordings are prepared for fine-tuning a voice model and a recording holds more than one speaker, only the clips of a chosen speaker are kept (FR-3.5, Should). Both need to know who speaks when, which is called speaker diarization. A recording can last an hour or two.

This record covers the technical choices: the engine, the form in which its result is used, and where the step enters the preparation of recordings set in [ADR-0012](0012-recording-preparation-and-speech-recognition.md). How speakers are shown, chosen and renamed on a screen belongs to the feature specifications.

The criteria: the engine and model suggested by default allow commercial use, and code loaded into the tool's own process is permissively licensed ([ADR-0002](0002-third-party-licensing.md)); the tool can download the model for the creator from its source (FR-7.11), which a model that requires signing in to an account does not allow; the tool does not connect outward on its own (design principle 11); Windows 11 and a graphics card with 8 GB of memory (NFR-1, NFR-2); Mandarin first, with Japanese and English.

What the sources say, as read on 2026-11-27:

- [pyannote.audio 4.1.1](https://pypi.org/project/pyannote.audio/) is under the MIT licence. Its diarization pipeline [community-1 is under CC-BY-4.0 and its segmentation model under MIT; both are gated, so a download needs a Hugging Face account that has accepted the conditions](https://huggingface.co/pyannote/speaker-diarization-community-1). Its [README](https://github.com/pyannote/pyannote-audio/blob/main/README.md) reports error rates of 11.7 % on AISHELL-4 and 20.3 % on AliMeeting for community-1, a speed of 31 seconds per hour of audio on a data-centre graphics card, and a need for FFmpeg. The README calls telemetry optional, and says that the duration of each processed file and the speaker-count settings are tracked; the [configuration file in the source](https://github.com/pyannote/pyannote-audio/blob/main/src/pyannote/audio/telemetry/config.yaml) has it enabled.
- [sherpa-onnx 2.0.3](https://pypi.org/project/sherpa-onnx/) is under the Apache licence and has a Windows wheel. Its [diarization documentation](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html) offers a segmentation model converted from pyannote's segmentation model, whose [converted copy carries the MIT licence of the original](https://huggingface.co/csukuangfj/sherpa-onnx-pyannote-segmentation-3-0/blob/main/LICENSE), and points to separately published models for speaker embeddings.
- The speaker embedding model CAM++ of 3D-Speaker, trained on Chinese speech, is [under the Apache License 2.0](https://www.modelscope.cn/models/iic/speech_campplus_sv_zh-cn_16k-common). 3D-Speaker's own diarization recipe [uses pyannote's gated segmentation model to detect overlapping speech](https://github.com/modelscope/3D-Speaker/blob/main/egs/3dspeaker/speaker-diarization/README.md).
- NVIDIA's [Nemotron-3-Diarization](https://huggingface.co/nvidia/Nemotron-3-Diarization), created in September 2026, is not gated and is under the OpenMDW-1.1 licence.
- WhisperX [gives a segment and a word the speaker whose diarization segments overlap it longest](https://github.com/m-bain/whisperX/blob/main/whisperx/diarize.py).
- faster-whisper [splits Chinese and Japanese into units at character boundaries when it produces word timestamps, since these languages do not use spaces](https://github.com/SYSTRAN/faster-whisper/blob/master/faster_whisper/tokenizer.py). Its [batched mode omits timestamps by default and switches off conditioning on the previous text and the threshold against hallucination in silence; conditioning on previous text is documented as making the model more prone to getting stuck in a failure loop](https://github.com/SYSTRAN/faster-whisper/blob/master/faster_whisper/transcribe.py).
- The speaker identification example of sherpa-onnx [averages the embeddings of several recordings of one speaker and compares against a threshold that is an argument](https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification.py). The paper on ERes2NetV2 states that [speaker verification degrades significantly on short recordings](https://arxiv.org/abs/2406.02167).
- so-vits-svc-fork splits a recording of several speakers with pyannote and notes that [further manual classification may be necessary due to accuracy issues](https://github.com/voicepaw/so-vits-svc-fork/blob/main/README.md).
- WebVTT has [a voice tag whose annotation is the name of the speaker](https://www.w3.org/TR/webvtt1/). Vibe, a transcription tool, [exports CSV with the header `start,end,speaker,text` and keeps speakers as numbers with a table of names](https://github.com/thewh1teagle/vibe/blob/main/desktop/src/lib/transcript.ts).

## Options Considered
1. A diarization module, first with sherpa-onnx, the converted segmentation model and a Chinese-trained embedding model — permissive licences throughout, a Windows wheel, and, by a helper's report, models published where no sign-in is needed and small enough to run without a graphics card. No error rates are published for this combination.
2. pyannote.audio with community-1 first — the engine most tools read use, with published error rates on Mandarin meeting data. The creator must download the model with an account of their own, which the tool cannot do for them, and telemetry has to be switched off.
3. NVIDIA's diarization models — a helper reported the lowest published error rate on one Mandarin set for Nemotron-3-Diarization, a native runtime with a Windows installer, and a model card that lists only Linux. The text of its licence has not been read.
4. Engines whose weights forbid commercial use — a helper reported this for DiariZen, the first Sortformer and Reverb, DiariZen having the best published figures. They cannot be suggested by default.
5. A model that recognises speech and tells speakers apart in one pass — a helper reported two under permissive licences, limited to 60 and 90 minutes per pass, with no figures for 8 GB. It would bypass the recognition module of ADR-0012.
6. Choosing a speaker for training only by grouping, or only by comparing against a sample — grouping needs no sample but can confuse similar voices; comparing needs a sample and a threshold that differs by model. Both rest on the same speaker embeddings.

## Decision
We chose option 1, with both ways of option 6.

1. **Diarization is a module.** Given a recording, it returns the stretches of speech with a speaker label and, for each, a speaker embedding. The first module uses sherpa-onnx with the segmentation model converted from pyannote's and the CAM++ embedding model of 3D-Speaker.
2. **Candidates.** pyannote.audio with community-1 is a candidate module; its telemetry is switched off by the module, and the creator obtains the model with their own account. Nemotron-3-Diarization is a candidate once its licence has been read. Each is added after it has been run on the baseline hardware.
3. **Choosing a speaker for training.** The tool works from the embeddings in both cases: the speakers found by the module are offered for the creator to choose from, and when the creator supplies sample recordings of the wanted voice, clips are compared against the average of the samples. A clip that is neither clearly in nor clearly out is marked for the creator's review; the tool does not decide it.
4. **Overlapping speech.** A stretch in which two people speak at once is not used for training.
5. **Order of preparation.** Telling speakers apart is done on the whole recording before it is cut. The order of ADR-0012 becomes: vocal separation when there is background music, telling speakers apart when there is more than one, cutting, speech recognition, correction.
6. **Speakers of a manuscript.** Speech recognition returns a time for each word or character. Each takes the speaker whose stretches overlap it longest, and a sentence takes the speaker of most of its characters.
7. **Long recordings.** Recognition of a long recording runs sequentially with the voice activity filter and word timestamps. The batched mode is not the default.
8. **Stored and exported form.** A speaker is stored as an identifier with a table of names, so renaming changes one entry. The sentence table of [ADR-0009](0009-manuscript-import.md), when it carries time and speaker, names its columns `start`, `end`, `speaker` and `text`.

## Consequences
- Positive: the default engine and models allow commercial use and can be downloaded for the creator; one module and one set of embeddings serve the manuscript and the training data; nothing is sent outward; uncertain clips reach the creator instead of the training set.
- Negative / costs: the accuracy of the first module on the creator's recordings is unknown until measured; overlapping speech is lost to training and is attributed to one speaker in a manuscript; the comparison threshold must be calibrated for the embedding model in use.
- Follow-ups:
  - The first module is run on recordings of an hour or more before it is relied on: accuracy, time and memory. A helper reported that it holds the whole recording in memory and computes embeddings one stretch at a time. Not verified.
  - That the converted models are published where no sign-in is needed is a helper's report from checking the download addresses; the licence of each embedding file is taken from its original publisher.
  - The licence text of OpenMDW-1.1 is read before Nemotron-3-Diarization is offered.
  - No published error rate for Mandarin as spoken in Taiwan was found for any engine.
  - Whether the embedding model serves Japanese is not documented.
  - Cutting recognised text into sentences uses the tool's own rules (ADR-0009), with a pause in the speech as a further place to cut, since a helper reported that Whisper does not always write Chinese punctuation.
  - Export of a manuscript as subtitles, where WebVTT's voice tag names the speaker, is examined with subtitles.
  - Confidence is high for the module, the shared embeddings and the order, and moderate for the choice of the first engine. The suggested engine changes if measurements show it clearly less accurate than a candidate; the form of the module does not.
