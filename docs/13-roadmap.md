# 13 Roadmap & Milestones

> Doc ID: NF-13

This document lists the order in which the tool is built, so that each subsystem can be taken up as a bounded task with its basis, its open questions and its experiments known in advance. Each subsystem is designed and then built on the foundation in [04 System Architecture](04-architecture.md) and [05 Data Model & Storage](05-data-model.md). Progress itself is recorded in [the development handoff](development-handoff.md); the status column here changes only when a subsystem starts or ends.

## Milestones

The stages are those of [03 Requirements](03-requirements.md); a stage is complete when its kind of work passes its acceptance conditions.

| Stage | Content | Requirements covered | Status (as of 2026-12-10) |
|---|---|---|---|
| Foundation | Architecture and data model, ADR-0024 and ADR-0025 | FR-1, FR-7 as structure | Approved 2026-12-04 |
| 1 | Audiobooks in a particular person's voice | FR-1.1 to 1.5, 1.7, 1.9 to 1.11; FR-2.1, 2.3 to 2.5; FR-3.1 to 3.8, 3.11; FR-5.7; FR-7.1 to 7.9, 7.11, 7.12 | In progress: subsystem 1 built 2026-12-04; the trial of one sentence end to end run 2026-12-05 (04 section 8.1); subsystem 2 designed and built 2026-12-08; the design of subsystem 3 written and accepted 2026-12-08 and built 2026-12-10, its screens to be revised from use; the design of subsystem 4 written 2026-12-10 |
| 2 | AI images | FR-1.6, 1.8; FR-4 | Planned |
| 3 | Videos | FR-2.2; FR-5.1 to 5.4, 5.6, 5.8 to 5.16 | Planned |
| 4 | Character videos | FR-3.9; FR-6.1, 6.2, 6.4, 6.5 | Planned |
| 5 | 3D animation | FR-6.3 | Planned |

## The first version

The first version is what the project owner tries in real use before giving feedback. On 2026-12-10 the project owner set its scope as stages 1 to 3 and its bar as the average of comparable products or better, and left the choice of Should requirements to the agent on two grounds: a requirement whose absence would put the tool below comparable products is included, and so is one that would make the tool clearly better at a reasonable cost. Stages 4 and 5 follow the first version.

Every Must requirement of stages 1 to 3 is included. The Should requirements were compared on 2026-12-10 with the documentation of ElevenLabs Studio, Descript, ebook2audiobook, Pandrator, abogen, audiblez, GPT-SoVITS, Audacity, Stable Diffusion WebUI and Forge, ComfyUI, InvokeAI, SwarmUI, Fooocus, CapCut, DaVinci Resolve, Kdenlive and Clipchamp. The pages were read through a tool that summarises them, so "not found" means the page read did not say it.

| Should requirement | In the first version | Ground |
|---|---|---|
| FR-1.11 groups; FR-3.8 further audio formats; FR-5.7 loudness; FR-7.6 task overview; FR-7.11 downloads | Yes | Common among the products compared |
| FR-3.5 preparing recordings; FR-3.6 fine-tuning a voice model | Yes | GPT-SoVITS's own interface offers both, so leaving them out would offer less than the engine underneath |
| FR-2.4 manuscript from a recording; FR-5.10 subtitle draft by recognition; FR-5.13 burned-in subtitles; FR-5.8 lowering music under narration | Yes | Common among the editing products compared |
| FR-4.3 saved prompt elements, history and completion; FR-5.6 AI video generation | Yes | Common among the image tools compared |
| FR-3.7 checks before and after generation | Yes | Found only after generation and in two products; flags before generation were found in none |
| FR-1.9 and FR-5.15 licence list; FR-5.14 technical check | Yes | Found in none; the records they need exist already |
| FR-1.6 comparing and ranking; FR-5.9 timing subtitles from a script and a recording | Yes | Rare, and each rests on a structure the tool has anyway (candidates and selections; recognition) |
| FR-1.8 status and rating; FR-2.5 manuscript export; FR-7.7 system resources; FR-7.9 backup | Yes | Low cost |
| FR-3.11, FR-4.6, FR-4.7, FR-5.16, FR-7.12 | Yes | Added to the requirements on 2026-12-10 because the products compared commonly have them |
| FR-7.5 another host | After | Large; in the products compared it mostly means running the whole program elsewhere |
| FR-4.4 LoRA training | After | Large; found inside one of the image tools compared, as a separate project |
| FR-5.11 vertical short with its own layout | After | Large; the products compared crop or change the frame only |
| FR-4.5 external image editor; FR-5.12 thumbnails | After | Not found in the products compared; neither blocks a piece of work |
| FR-2.3 doc import | After | Found in one product; the file is saved as docx meanwhile |

Functions the products compared commonly have and the requirements do not: keyframe animation, colour adjustment, editing a video through its transcript, keyboard shortcuts set by the creator and a canvas of layers for images. The project owner left them for after the first version on 2026-12-10.

## How each subsystem is done

Each subsystem is designed in one pass before any of its code is written, so that its API, screens and tables are derived from its data model and checked against it. Links between subsystems are looked for first: a link found late changes the data model, and with it everything designed on it.

1. Read the records it rests on, with their Follow-ups, and the parts of 04 and 05 it has to follow. Where the foundation does not suffice, propose a change to it rather than working around it.
2. Work out how the subsystem links to the subsystems before and after it and to the flows of [02 User Flows](02-user-flows.md): which records it reads, writes or shares with them. An open question that affects the overall structure is put to the project owner before the work it blocks; the others are settled in the design ([AGENT.md](../AGENT.md), working arrangement of 2026-12-10).
3. Run the experiments the design needs, in an ignored workspace, and record what was run and found.
4. Look up official documentation, authoritative guidance and similar projects for each choice of library or approach. A choice that affects the structure, a main quality requirement, or is hard to reverse becomes an ADR with its confidence and the conditions for revisiting it; the rest goes into the owning document.
5. Write the design in this order, each part resting on the one before:
   1. the data model: what the subsystem records and how it relates to the existing records, in 05;
   2. its operations and the HTTP API, in `docs/06-api.md`;
   3. wireframes of its screens, in a feature specification, placed in the organisation of screens of `docs/07-uiux.md`;
   4. the database tables: columns, types, constraints and indexes, in 05.

   A subsystem that has no screens or no API says so and writes the parts it has.

   Before any code, the design is checked once against what the creator needs: every table, operation and element of a screen names the step of a flow in [02 User Flows](02-user-flows.md) or the requirement in [03 Requirements](03-requirements.md) it serves, and every acceptance condition of the requirements it covers is walked through on the design. What serves no step or requirement is taken out; a condition the design cannot meet is a fault of the design. Then the design is questioned once more: whether the same need can be met better, with fewer or more direct actions for what the creator does most, or with the data shown in a form that is read at a glance. At least one other way is weighed for each screen and each main operation, and the feature specification records what was compared and why the chosen way won. The project owner asked for both checks on 2026-12-10, and their results are kept in the feature specification.
6. When a subsystem needs the data model of an earlier one changed, change 05 first, then check and correct the documents and code that rest on it before going on.
7. Write the code and its tests; update this document and the handoff.

`docs/08-dev-setup.md`, `docs/09-testing.md`, `docs/10-security.md` and `docs/11-config.md` are created by the first subsystem that has content for them and extended by later ones. The installation instructions of FR-7.4 grow the same way: each subsystem adds what it needs installed and set, without paths of a particular computer.

## Stage 1: subsystems in order

| # | Subsystem | Design written in | Rests on | Open points settled here |
|---|---|---|---|---|
| 1 | Module protocol and management | `docs/15-module-protocol.md` | [ADR-0003](adr/0003-engine-module-execution.md), [ADR-0004](adr/0004-backend-language-and-server.md), [ADR-0010](adr/0010-speech-synthesis-engines.md), [ADR-0015](adr/0015-licence-recording-and-reporting.md), [ADR-0017](adr/0017-graphics-memory-sharing.md), [ADR-0021](adr/0021-video-generation-engines-feasibility.md); FR-7.1 | The messages and the declaration, including memory and storage needs; the protocol's own version number; whether a cancelled request is answered; whether a module warms up before its first request; which module serves a function and where that choice is held |
| — | Trial of one sentence end to end | 04 section 8.1 | 15, ADR-0010, [ADR-0013](adr/0013-waveform-and-playback.md), [ADR-0027](adr/0027-assets-held-as-folders.md) | A trial, not product code: one sentence through the GPT-SoVITS module, played in the browser, checks that the chosen technologies connect before the designs below rely on them. It writes no database tables and no HTTP API; what it finds goes into the designs of subsystems 2 to 6. The GPT-SoVITS module is kept |
| 2 | HTTP API and the shared layout of the interface | The conventions of `docs/06-api.md`; the organisation of screens and the layout they share in `docs/07-uiux.md` | [ADR-0007](adr/0007-assistant-interface.md), [ADR-0008](adr/0008-frontend-framework.md), ADR-0004, [ADR-0028](adr/0028-conventions-of-the-http-api.md), [ADR-0029](adr/0029-types-and-server-data-in-the-interface.md) | How the HTTP API names operations, reports an error and lets the interface follow a task; how the interface obtains the backend's types and fetches and caches server data; where the creator enters a module's settings; whether Vuetify has a split panel and drag-to-sort |
| 3 | Projects and assets | [F01 Projects and Assets](features/01-projects-and-assets.md); additions to 05, 06 and 11 | [ADR-0006](adr/0006-project-and-asset-storage.md), ADR-0015, ADR-0027, [ADR-0031](adr/0031-how-the-backend-uses-the-database.md), [ADR-0032](adr/0032-how-files-enter-and-leave-the-data-folder.md); FR-1.1 to 1.5, 1.7, 1.10, 1.11, 7.8 | Whether the backend calls the database from worker threads or through SQLAlchemy's asynchronous extension; undo and redo on the first operations that change data; groups of projects and assets; removing, restoring and deleting for good, the period after which removed content is deleted and where its length is set, and the view of removed content ([ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md)) |
| 4 | Tasks and scheduling, with the management of modules | 04 section 4; [F02 Tasks and System Resources](features/02-tasks-and-system-resources.md); [F03 Modules](features/03-modules.md); additions to 05, 06 and 11 | [ADR-0005](adr/0005-job-scheduling.md), ADR-0017, ADR-0003; FR-7.1, 7.2, 7.4, 7.6, 7.7 | The ordering algorithm and the memory margin; the content of progress events; how the modules found in the module folders are kept in the database and their environments built, and the page that lists them (the form for their settings is in 07 section 9); the library for sorting a list by dragging (07 section 12) |
| 5 | Manuscript import | 05 section 12; [F04 Manuscript](features/04-manuscript.md); 06 section 9.3 | [ADR-0009](adr/0009-manuscript-import.md), [ADR-0014](adr/0014-speaker-diarization.md) decision 8; FR-2.1, 2.3, 2.5 | The columns of the manuscript's table and of its CSV file |
| 6 | Speech generation and review | [F05 Speech Generation and Review](features/05-speech-generation-and-review.md); 05 section 12; 06 section 9.4 | ADR-0010, [ADR-0013](adr/0013-waveform-and-playback.md); FR-3.1 to 3.3, FR-1.6 | The spelling of stored readings and the Zhuyin table; the source of reading suggestions; the inputs that enter the hash of a sentence; the format and density of waveform peaks and the audio sent for review; comparing and selecting candidates (FR-1.6, brought forward from stage 2) |
| 7 | Joining sections and audio output | [F06 Joining and Audio Output](features/06-joining-and-audio-output.md); 05 section 12; 06 section 9.5 | [ADR-0011](adr/0011-audio-output.md); FR-3.4, 3.8, 5.7 | The library for sample-rate conversion; measuring how often a limiter is needed |
| 8 | Interface for AI assistants | The tool section of 06 | ADR-0007; FR-7.3 | The list of tools; the confirmation flow |
| 9 | Should items of stage 1, one at a time | Each its own feature specification | [ADR-0012](adr/0012-recording-preparation-and-speech-recognition.md), ADR-0014, ADR-0003, ADR-0015; FR-2.4, 3.5 to 3.7, 7.5, 7.9, 7.11, 1.9 | Recording preparation; speech recognition and sentence checks, including how sentences with digits are compared; telling speakers apart, run first on recordings of an hour or more; fine-tuning; another host and how files move to it; backup; downloads; the licence report |

### Experiments known in advance

Until 2026-12-10 each needed the project owner's consent before it ran; since then they run under the working arrangement of [AGENT.md](../AGENT.md).

| Experiment | For | Source |
|---|---|---|
| Error rate of Whisper large-v3 on read Traditional Chinese and on synthesised speech | Thresholds of the sentence checks | ADR-0012 |
| The diarization module on recordings of an hour or more: accuracy, time, memory | Subsystem 9 | ADR-0014 |
| Whether VoxCPM2 honours a pinyin reading inside a Chinese sentence | Subsystem 6 | ADR-0010 |
| How often a limiter is needed and how much AAC raises the true peak, on real sections | Subsystem 7 | ADR-0011 |

## Before stages 2 to 5

Before each stage, the trials and choices its records schedule are made, and the rules of 05 for adding a kind of work are checked against it; then its subsystems are done one at a time as above.

| Stage | To do before it starts | Source |
|---|---|---|
| 2 Images | Run generation, ControlNet and LoRA training once each; the ADR that chooses the engines; whether NFR-2 gains a class for work that runs but is markedly slower | [ADR-0016](adr/0016-image-engines-feasibility.md) |
| 3 Videos | Measure decoding and scrubbing in the browser; the library that draws text into images, the handling of variable frame rates, whether the picture is rendered in parts; trials of BudouX, the aligner and script matching; a trial of HyperFrames and the rules for visual pages; a trial of video generation and the choice of engine; whether OpenTimelineIO has a package for Python 3.14 | [ADR-0018](adr/0018-timeline-format-preview-and-output.md), [ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md), [ADR-0020](adr/0020-visuals-made-by-an-assistant.md), ADR-0021, [ADR-0024](adr/0024-python-version-of-the-backend.md) |
| 4 Character videos | Trials of layered images and VRM; the method for placing hands and feet, keeping feet on the ground and fitting a motion to another body; which parts are modules; a trial of voice conversion and the choice of engine; the flow of FR-6.2; the revision of the list in FR-6.4 | [ADR-0022](adr/0022-character-animation.md), [ADR-0023](adr/0023-voice-conversion-feasibility.md) |
| 5 3D animation | Read Blender's licence pages; revise Flow 5 after it has been carried out once | ADR-0015; FR-6.3 |

## Not scheduled

Taken up when needed:

- A bridging program for an assistant that can start a server only as a child process (ADR-0007).
- The remaining quota of a connected cloud service (ADR-0005).
- Listening at a changed speed without a change of pitch (ADR-0013).
- The format of a project package (ADR-0006); FR-7.10 has no stage.
- How releases are built, and `docs/12-operations.md` (ADR-0004).
- A record of which output of a section was delivered, to whom and when. Flow 1 keeps earlier deliveries, which the candidates of a section already do; a record of the delivery itself is not a requirement as of 2026-12-04 and is put to the project owner if it is wanted.

## Ordering rationale

- **The module protocol comes first** because the trial of one sentence needs its smallest part (start, declaration, one request, progress, cancelling), and every generating subsystem depends on it.
- **The trial of one sentence comes next** because it shows, before the designs that rely on them, that a module running a real engine, progress reaching the browser and playback connect. It is a trial so that no table or API is written before the subsystem that owns it is designed.
- **The conventions of the HTTP API and the shared layout come before projects and assets** because every subsystem's design writes its API and wireframes on them.
- **Projects and assets, then scheduling, come next** because every later subsystem stores assets and runs tasks.
- **Manuscripts, speech and output follow the order of Flow 1**, so that each can be tried on the output of the one before it.
- **The assistant interface comes after the operations it exposes exist**, since its tools are designed by task over them (ADR-0007 decision 4).
- **Should items come last in the stage**, since the stage's acceptance does not depend on them.
