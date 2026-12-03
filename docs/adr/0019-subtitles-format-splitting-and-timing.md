# ADR-0019: Storage, File Formats, Splitting and Timing of Subtitles

- Status: Accepted
- Date: 2026-12-03
- Deciders: project owner

## Context
When there is a narration script, subtitles are taken from it and timed to the speech; a subtitle has at most two lines of at most 16 characters, with no punctuation at the end of a line; a subtitle file is output; and when a narration sentence changes, its subtitle is updated or flagged (FR-5.2 in [03 Requirements](../03-requirements.md)). Recorded narration is timed by aligning its script to the recording (FR-5.9), and a recording without a script gets a draft from speech recognition (FR-5.10). A manuscript made from a recording carries a speaker for each sentence and is exported (FR-2.4, FR-2.5). Subtitles can be burned into the video (FR-5.13).

This record covers four technical choices: in what form subtitles are stored, which file formats are written, how a narration sentence is split into subtitles, and where the time of each subtitle comes from. How subtitles are edited on the screen, and presentation rules such as whether a comma inside a line is shown as a space, belong to the feature specifications.

The criteria: code loaded into the tool's own process is permissively licensed and an engine runs as a module in its own process ([ADR-0015](0015-licence-recording-and-reporting.md), [ADR-0003](0003-engine-module-execution.md)); the subtitle text is the script, unchanged; the text is Traditional Chinese; the tool works offline (NFR-4); the output is accepted by the video platform and by a browser; and the choices reuse the speech recognition of [ADR-0012](0012-recording-preparation-and-speech-recognition.md) and agree with the timeline of [ADR-0018](0018-timeline-format-preview-and-output.md).

What the sources say, as read on 2026-12-03:

- YouTube [recommends SubRip (`.srt`) among its basic file types, supports only basic versions of it with no style information, and requires plain UTF-8; it describes its support of WebVTT as an initial implementation](https://support.google.com/youtube/answer/2734698).
- WebVTT is a [W3C Candidate Recommendation Draft of 20 May 2026; a voice span, written `<v Name>`, carries the name of the speaker](https://www.w3.org/TR/webvtt1/). MDN states that [the text tracks of a `<track>` element are in WebVTT format](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/track).
- The [Chinese (Traditional) Timed Text Style Guide of Netflix](https://partnerhelp.netflixstudios.com/hc/en-us/articles/215994807) sets 16 characters per line and at most two lines, prefers one line unless the limit is exceeded and a longer bottom line when there are two, forbids a comma or any period at the end of a line, uses no periods, requires question marks, and limits reading speed to 9 characters per second for adult programmes. Its [general requirements](https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617) set a minimum duration of five-sixths of a second and a maximum of 7 seconds for a subtitle.
- BudouX 0.10.5 was [uploaded to PyPI on 2026-12-02 under the Apache-2.0 licence with no required dependencies](https://pypi.org/project/budoux/). Its [README](https://github.com/google/budoux/blob/main/README.md) describes it as standalone, with no dependency on a word segmenter, and lists Traditional Chinese among its languages with a parser of its own.
- The documentation of Subtitle Edit states that [a forced aligner places exactly the words it is given, so a line whose text differs from what is said is placed confidently in the wrong place; its remedy is to transcribe first, pair the distinctive words that occur in both the subtitle and the transcription, and let the aligner refine from there](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/improve-time-codes.md).
- Qwen3-ForcedAligner-0.6B is [under the Apache-2.0 licence and was created on 2026-01-28](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B). Its model card states that it predicts timestamps within up to 5 minutes of speech in 11 languages and gives a table of alignment error in milliseconds measured by its authors.
- stable-ts 2.19.1 is [under the MIT licence and was uploaded to PyPI on 2025-08-16](https://pypi.org/project/stable-ts/). Its [README](https://github.com/jianfch/stable-ts/blob/main/README.md) states that audio can be aligned with plain text at word level and shows loading a faster-whisper model.

## Options Considered
Storage and file formats:

1. Subtitles as data of the tool, each linked to its narration sentence, with files as exports written by the tool — a changed sentence finds its subtitles; the speaker is a field; SRT and WebVTT are short formats. The tool writes and tests the two writers.
2. A subtitle file format as the stored form (ASS, as some subtitle editors do) — a helper reported that Aegisub and pysubs2 use the structure of ASS internally. A file format has no link from a subtitle to a narration sentence. Not verified.
3. A library for reading and writing (pysubs2, webvtt-py, pycaption, ttconv) — helpers reported that all are permissively licensed, and that only webvtt-py keeps the speaker of a voice span while the others drop it or flatten it into text. Not verified.
4. TTML as an output — a standard with a speaker element, accepted by YouTube in part; nothing in the requirements needs its styling.

Splitting a sentence into subtitles:

1. Rules: at punctuation first, then at the phrase boundaries given by BudouX — runs in the tool's process without a model on the graphics card and never changes the text. The quality of its boundaries on Traditional Chinese has no published figure.
2. A word segmenter (jieba, CKIP Transformers) — a helper reported that jieba has had no release since 2020 and that CKIP Transformers and its models are under the GPL-3.0, so it could only be a module. Not verified.
3. A large language model that inserts break marks, checked by comparing the text — a helper reported that two similar tools do this and fall back to rules. It needs a language model present for every split.
4. Breaking between any two characters, as the Unicode line-breaking rules allow — splits words.

Timing against a recording:

1. Speech recognition, then matching the script to the recognised text — uses the recognition module already chosen, tolerates speech that departs from the script, and gives the time of each sentence.
2. A forced aligner over the whole recording — gives the time of each character, but places every word it is given, and no candidate has a published accuracy for Traditional Chinese as spoken in Taiwan. Helpers reported, not verified: the alignment model of WhisperX for Chinese knows only Simplified characters; the default models of torchaudio and ctc-forced-aligner forbid commercial use; Montreal Forced Aligner expects short pre-cut files and installs through conda; aeneas is under the AGPL and unmaintained; the alignment of sherpa-onnx was released two weeks before this record.
3. Aligning with the Whisper model itself through stable-ts — no further model, but a helper reported that it brings PyTorch into a module that otherwise does not need it. Not verified.

## Decision
1. **Subtitles are stored as data of the tool.** A subtitle records its text, start, end, speaker and the narration sentence it comes from. When that sentence changes, its subtitles are made again or flagged. Times follow the integer representation of ADR-0018.
2. **Two file formats are written, by the tool's own code: SRT and WebVTT.** SRT, in UTF-8 without markup, is the file for the video platform. WebVTT is what the browser plays and what carries speakers, as voice spans. No subtitle library is adopted.
3. **The limits of FR-5.2 are those of the Netflix guide for Traditional Chinese**, which is the reference for further checks: reading speed, and the shortest and longest duration of a subtitle. Which checks are shown and at what values is set in the feature specifications.
4. **A sentence is split by rules.** A break is placed at punctuation first; where a part is still too long, at a phrase boundary given by BudouX with its Traditional Chinese model, pinned to a version. The text is never changed by splitting.
5. **Synthesised speech needs no alignment.** The start and end of each sentence are known from joining the audio ([ADR-0011](0011-audio-output.md)); when a sentence becomes several subtitles, its time is divided in proportion to their character counts.
6. **A recording with a script is timed by recognition and matching.** The recording is recognised by the module of ADR-0012, the script is matched to the recognised text, and each sentence takes its time from the matched words. A sentence that cannot be matched is flagged, not placed by guess.
7. **A recording without a script** takes the text and times of the recognition as a draft, split by the same rules.
8. **A forced aligner is not chosen in this record.** Where the time of each character is needed, it is a module of its own; the first candidate is Qwen3-ForcedAligner-0.6B, decided after a test on real recordings before stage 3 starts.

## Consequences
- Positive: no new engine and one small library are added; subtitles follow their narration sentences; speakers are kept in an open format; the same splitting serves synthesised speech, recordings and drafts.
- Negative / costs: the tool writes and tests its own SRT and WebVTT writers, including the escaping WebVTT requires; times within a sentence divided by character count ignore pauses at punctuation; the times of a recording are only as fine as the recognition; how YouTube shows a WebVTT voice span is not documented, so a speaker that viewers must see on that platform is written into the text.
- Follow-ups:
  - Confidence: high for storage and file formats, moderately high for splitting, moderate for timing against a recording.
  - BudouX is tried on real manuscripts before stage 3 starts. Revisit decision 4 if its boundaries are poor: fall back to punctuation only, or use a segmenter as a module.
  - The recognition-and-matching of decision 6 is measured on real recordings in the same test as the aligner of decision 8. Revisit decision 6 if the starts or ends of sentences are often off by half a second or more.
  - No subtitle guideline of an authority in Taiwan was found by a helper in two rounds of searching; the Netflix guide is used until one is.
  - A helper reported that the Chinese model of BudouX was retrained in October 2026 and that the Japanese and Thai models retrained with it were reverted after splitting inside words. Not verified; it is the reason the version is pinned.
  - How the matching of decision 6 is computed, and whether weights at punctuation improve decision 5, are left to the architecture stage and to measurement.
