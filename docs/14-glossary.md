# 14 Glossary

> Doc ID: NF-14

This is the source of truth for project terminology. A proper term is defined once here when it appears in other documents. Terms the project itself defines are listed first; terms that come from outside the project follow.

## Project terms

| Term | Definition |
|------|------------|
| Asset | Any piece of content the tool holds: text, audio, an image, video or a model. Content imported from outside, content produced by a module and content produced by editing inside the tool are assets alike, and any asset can be imported, exported and used on its own. See FR-1.2 and FR-1.10 in [03 Requirements](03-requirements.md). |
| Candidate | One of the assets made for a segment, for example one take of a sentence or one image of a batch. Candidates are never replaced; one of them is selected. See FR-1.6 in [03 Requirements](03-requirements.md) and [ADR-0025](adr/0025-shared-structure-of-the-flows.md). |
| Character | A figure that appears in works, with assets of its own such as a voice model, images and a rig. A character is independent of projects and can be used in several. See FR-1.5 in [03 Requirements](03-requirements.md). |
| Declaration | The file `module.json` in a module's folder, which states what the module is, the functions it provides with their parameters, the model formats it loads, its licences, and the memory and storage it needs. It is read without running the module. See [15 Module Protocol](15-module-protocol.md). |
| Engine | External software that performs AI generation or training, for example a speech synthesis or image generation program. The project uses an engine's computation as it is and does not reuse the engine's own interface or usage flow. |
| Model format | The name of a kind of model file, by engine and version of its weights, such as `gpt-sovits-v2`. A model asset records its format, and a module declares the formats it loads, so the model chooses the module. See [ADR-0026](adr/0026-choosing-the-module-for-a-step.md). |
| Module | The form in which an engine joins the tool. A module provides one thing: given input and parameters, run once and return the output. See design principle 3 in [01 Vision & Scope](01-vision.md) and FR-7.1 in [03 Requirements](03-requirements.md). |
| Output | Producing a file from content the creator edits in the tool, as it stands: a manuscript as a CSV file, a section as one audio file from its selected takes and pauses, a timeline as a video. The file is a new asset. Distinct from exporting, which writes one existing asset to a file (FR-1.10). See [ADR-0025](adr/0025-shared-structure-of-the-flows.md). |
| Project | The container for one piece of work, holding its working state and the assets that belong only to it. See FR-1.1 and FR-1.5 in [03 Requirements](03-requirements.md). |
| Prompt management | Saving each element of an image prompt (main character, scene, action, extra theme) on its own so that it can be reused in later prompts. See FR-4.3 in [03 Requirements](03-requirements.md). |
| Segment | What a step of a flow works on and checks: a sentence of narration, the visual of a row of a narration script, a subtitle, an image being worked on, a training run, a section to be output. A segment has candidates, one selection and a review state. Screens name a segment by what it is. Elsewhere in the records, "segment" also keeps its ordinary meaning of a stretch of audio or video. See [ADR-0025](adr/0025-shared-structure-of-the-flows.md). |
| Selection | The record of which candidate of a segment is used, kept apart from the candidates so that changing it keeps them all. See FR-1.4 in [03 Requirements](03-requirements.md). |
| Subtask | One part of a long-running task, for example generating one sentence; it produces a candidate for one segment. See [ADR-0005](adr/0005-job-scheduling.md) and [ADR-0025](adr/0025-shared-structure-of-the-flows.md). |
## External terms

| Term | Definition |
|------|------------|
| AAC | Advanced Audio Coding: a lossy audio coding format, the one inside an m4a file. |
| Alembic | A tool that applies versioned changes to a database schema; the companion of SQLAlchemy. |
| BagIt | A folder layout for transferring files together with a manifest of their checksums, defined in RFC 8493. The layout of a project package; see [ADR-0006](adr/0006-project-and-asset-storage.md). |
| BudouX | A library published by Google that finds the places where a line of Chinese, Japanese or Thai text can break without splitting a phrase. Subtitles are split with it; see [ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md). |
| Byte order mark (BOM) | The three bytes `EF BB BF` at the start of a UTF-8 file that mark its encoding. Excel needs it to open a UTF-8 CSV file correctly. |
| ControlNet | A technique that conditions image generation on a reference image, used to fix composition or pose. |
| CSV | Comma-separated values: a text file holding a table, one row per line, described in RFC 4180. The file form of a manuscript's sentence table; see [ADR-0009](adr/0009-manuscript-import.md). |
| Elicitation | The part of the Model Context Protocol through which a server asks the person using the assistant for input or confirmation. |
| FastAPI | A Python framework for building web APIs. The backend server is written with it; see [ADR-0004](adr/0004-backend-language-and-server.md). |
| FFmpeg | A program that converts, encodes and measures audio and video. The tool runs it as a separate program to encode and tag output files; see [ADR-0011](adr/0011-audio-output.md). |
| Fine-tuning | Further training of an existing model on a small data set, for example a speech model on one person's recordings. |
| Forced alignment | Finding, for a recording and the text spoken in it, the time at which each word or character is spoken. See [ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md). |
| glTF | An open standard of the Khronos Group for 3D models: meshes, a skeleton, morph targets and animation in one file. A character is stored in it; see [ADR-0022](adr/0022-character-animation.md). |
| Hanyu Pinyin | The romanization of Mandarin Chinese described in ISO 7098. With a tone number after each syllable, as in `hang2`, it is the form in which a Mandarin reading is stored; see [ADR-0010](adr/0010-speech-synthesis-engines.md). |
| Headless browser | A browser run without a window, driven by a program, here to draw a web page frame by frame. See [ADR-0020](adr/0020-visuals-made-by-an-assistant.md). |
| HTTP API | The requests over HTTP through which the browser interface calls the backend's operations. The assistant interface is a second entry point to the same operations; see [ADR-0007](adr/0007-assistant-interface.md). |
| HyperFrames | An open-source tool that renders a web page into video one frame at a time with a headless browser and FFmpeg. The first module for visuals made by an AI assistant wraps it; see [ADR-0020](adr/0020-visuals-made-by-an-assistant.md). |
| Inverse kinematics (IK) | Computing how the joints of a limb bend so that its end, such as a hand or a foot, reaches a given position. |
| IPTC Digital Source Type | A vocabulary of the International Press Telecommunications Council that states how a piece of media came to be, with a term for media created by a generative model. |
| ITU-R BS.1770 | The Recommendation of the International Telecommunication Union that defines how programme loudness and true-peak level are measured. |
| Job object | A Windows facility that groups processes so that they can be ended together. Used to end a module's process with the processes it started. |
| JSON-RPC 2.0 | A specification for remote procedure calls written as JSON messages: requests, responses and notifications. Used between the backend server and a module; see [ADR-0003](adr/0003-engine-module-execution.md). |
| JSON Schema | A standard for describing the structure of JSON data: types, ranges and default values. A module declares its inputs and parameters with it. |
| LoRA | Low-Rank Adaptation: a small fine-tuned add-on to an image model, trained for a character or a theme and selected at generation time. |
| LUFS | Loudness units relative to full scale: the unit of programme loudness measured according to ITU-R BS.1770, also written LKFS. A difference of one loudness unit (LU) equals one decibel. |
| Model Context Protocol (MCP) | An open protocol through which an AI system calls tools that a program offers, with each tool's parameters declared in JSON Schema. The interface for AI assistants uses it; see [ADR-0007](adr/0007-assistant-interface.md). |
| Mediabunny | A JavaScript library that reads and writes media files in the browser. The preview of the timeline reads files with it; see [ADR-0018](adr/0018-timeline-format-preview-and-output.md). |
| MMD | MikuMikuDance: a 3D character animation program, and the model and motion formats associated with it. |
| Morph target | A second shape stored for the same mesh, blended in by a weight from 0 to 1, for example an open mouth. Also called a shape key or blend shape. |
| NVML | NVIDIA Management Library: the interface of the NVIDIA graphics driver that reports a graphics card's memory and utilisation. Read through the Python package nvidia-ml-py; see [ADR-0005](adr/0005-job-scheduling.md). |
| OpenAPI | A standard format for describing an HTTP API: its paths, inputs and answers. FastAPI writes the description of the HTTP API in it, and the types of the interface are generated from that description; see [ADR-0029](adr/0029-types-and-server-data-in-the-interface.md). |
| OpenCC | A library that converts Chinese text between Simplified and Traditional characters, with regional standards such as Taiwan's. |
| OpenTimelineIO (OTIO) | An open format, maintained under the Academy Software Foundation, for exchanging the cut of a timeline between editing programs: tracks, clips, gaps, transitions and markers. The tool exports to it; see [ADR-0018](adr/0018-timeline-format-preview-and-output.md). |
| Pinia | The state management library maintained by the Vue core team. |
| Pinia Colada | A library built on Pinia that fetches data from a server, caches it and refreshes it. The interface reads and changes server data through it; see [ADR-0029](adr/0029-types-and-server-data-in-the-interface.md). |
| Problem details | The JSON format for reporting an error of an HTTP API that RFC 9457 defines, sent as `application/problem+json`. The HTTP API reports errors in it; see [06 API Spec](06-api.md) section 5. |
| psutil | A Python library that reports CPU, memory and storage usage of the host. |
| RVC | Retrieval-based Voice Conversion: an open-source voice conversion program in which a voice is trained before use. |
| Ruby | A small annotation placed beside a character to give its reading, such as Zhuyin beside a Chinese character or furigana beside a kanji. |
| Server-Sent Events | A web standard in which a server pushes a stream of events to the browser over one HTTP connection. Used to push task progress. |
| Shared worker | A script of a web page that runs once for all the tabs of a browser that open the same site, and that every tab can exchange messages with. The interface holds its one connection to the event stream in it; see [ADR-0028](adr/0028-conventions-of-the-http-api.md). |
| SHA-256 | A standard hash function that turns a file's content into a 256-bit value; a changed file gives a different value. Recorded for every asset file. |
| sherpa-onnx | A library that runs speech models in the ONNX format, among them models for speaker diarization. |
| Skeletal animation | Animating a character by moving a hierarchy of bones to which its artwork or mesh is attached. |
| Speaker diarization | Finding who speaks when in a recording of several people. See [ADR-0014](adr/0014-speaker-diarization.md). |
| Speaker embedding | A list of numbers computed from a stretch of speech that is similar for stretches spoken by the same person, used to group or compare voices. |
| SPDX licence identifier | A short standard name for a licence, for example `MIT` or `GPL-3.0-or-later`, taken from the licence list of the SPDX project. Used when the licence of a component, module, model or asset is recorded; see [ADR-0015](adr/0015-licence-recording-and-reporting.md). |
| Spring bone | A chain of bones that swings by inertia and returns to its rest direction, used for hair and clothing; defined by an extension of VRM. |
| SQLAlchemy | A Python library through which a program reads and writes a relational database. |
| SQLite | A relational database kept in one file and run inside the program that uses it, with no server. It holds the tool's records; see [ADR-0006](adr/0006-project-and-asset-storage.md). |
| SRT (SubRip) | A plain-text subtitle file format: numbered entries, each with a start time, an end time and text. The tool writes it for upload to a video platform; see [ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md). |
| three.js | A JavaScript library that draws 3D scenes in the browser. Characters are drawn with it; see [ADR-0022](adr/0022-character-animation.md). |
| True peak | The highest level of the audio waveform between as well as at its samples, estimated by over-sampling and written in dBTP (decibels relative to full scale, true peak). |
| TypeScript | JavaScript with declared types, checked before the program runs. The frontend is written in it. |
| UAX #29 | Unicode Standard Annex #29, Unicode Text Segmentation: the rules and character classes for finding the boundaries of characters, words and sentences. |
| UUID version 7 | A 128-bit identifier defined in RFC 9562 whose value is ordered by the time it was created. |
| uv | A tool that installs a chosen Python version and builds an isolated environment with locked package versions. The default way a module's environment is built; see [ADR-0003](adr/0003-engine-module-execution.md). |
| Uvicorn | A Python server program that runs the backend's FastAPI application. |
| Vite | A build tool that turns a frontend's source files into the static files a browser loads. |
| Vue | A JavaScript framework for building browser interfaces from components. The interface is written with it; see [ADR-0008](adr/0008-frontend-framework.md). |
| Vue I18n | A library that holds an interface's messages in several languages for a Vue application and switches between them while it runs. |
| Vue Router | The officially supported library that maps addresses to screens in a Vue application. |
| Vuetify | A library of ready-made interface components for Vue, such as tables, trees and dialogs. |
| Voice activity detection (VAD) | Finding the stretches of a recording in which someone is speaking. |
| Voice conversion | Changing the voice of a recording into another voice while keeping what is said or sung and how. See [ADR-0023](adr/0023-voice-conversion-feasibility.md). |
| VRM | A file format for humanoid 3D characters built on glTF, maintained by the VRM Consortium. It names the bones, expressions and spring bones of a character and carries the terms of use of a model; VRM Animation is its format for motions. See [ADR-0022](adr/0022-character-animation.md). |
| wavesurfer.js | A JavaScript library that draws the waveform of a piece of audio in the browser. |
| Web Audio API | The browser interface for decoding, scheduling and mixing audio in a page. The tool plays sound through it; see [ADR-0013](adr/0013-waveform-and-playback.md). |
| WebCodecs | The browser interface that decodes and encodes single frames of video and audio. The preview of the timeline decodes video with it; see [ADR-0018](adr/0018-timeline-format-preview-and-output.md). |
| WebVTT | Web Video Text Tracks: the W3C subtitle file format that browsers play, in which a voice span names the speaker of a subtitle. The tool writes it; see [ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md). |
| Whisper | A family of speech recognition models published by OpenAI that covers many languages. Run through faster-whisper, it is the first speech recognition module; see [ADR-0012](adr/0012-recording-preparation-and-speech-recognition.md). |
| Write-ahead log (WAL) | A mode of SQLite in which changes are first appended to a separate log file, so that reading and writing do not block each other. |
| Zero-shot voice cloning | Generating speech in the voice of a short reference recording without training a model on that voice. |
| Zhuyin (Bopomofo) | The phonetic symbols used in Taiwan to write the sounds of Mandarin, as in ㄏㄤˊ. A reading can be shown and typed in it. |
