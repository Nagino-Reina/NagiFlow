# Architecture Decision Records (ADR)

One file per significant technical decision (database, framework, architectural pattern, etc.), with its own four-digit numbering: `0001-title.md`, incrementing, never reused.

## Status Flow

`Proposed → Accepted → (Superseded →ADR-XXXX / Deprecated)`.

**Supersede, don't rewrite**: when a decision changes, open a new ADR and mark the old one "Superseded (→ADR-XXXX)", keeping the old file so the reasoning behind the earlier decision stays readable.

## Format

```markdown
# ADR-0001: [Decision Title]

- Status: Proposed / Accepted / Deprecated / Superseded (→ADR-XXXX)
- Date: YYYY-MM-DD
- Deciders:

## Context
What problem are we solving? What constraints apply?

## Options Considered
1. Option A — pros / cons
2. Option B — pros / cons

## Decision
We chose ___, because ___.

## Consequences
- Positive:
- Negative / costs:
- Follow-ups:
```

## Project ADRs

The status of a record is stated in the record itself.

| # | Title |
|---|-------|
| 0001 | [Record Architecture Decisions](0001-record-architecture-decisions.md) |
| 0002 | [Licensing of Third-Party Engines, Components, Models and Assets](0002-third-party-licensing.md) |
| 0003 | [How Engine Modules Run](0003-engine-module-execution.md) |
| 0004 | [Backend Language, Server Framework and Installation](0004-backend-language-and-server.md) |
| 0005 | [Job Scheduling and Resource Monitoring](0005-job-scheduling.md) |
| 0006 | [Storage of Projects and Assets](0006-project-and-asset-storage.md) |
| 0007 | [Interface for AI Assistants](0007-assistant-interface.md) |
| 0008 | [Frontend Framework and Component Library](0008-frontend-framework.md) |
| 0009 | [Manuscript Import and Sentence Splitting](0009-manuscript-import.md) |
| 0010 | [First Speech Synthesis and Fine-Tuning Engines](0010-speech-synthesis-engines.md) |
| 0011 | [Joining, Encoding, Tagging and Loudness of Audio](0011-audio-output.md) |
| 0012 | [Preparation of Recordings, Speech Recognition and Sentence Checks](0012-recording-preparation-and-speech-recognition.md) |
| 0013 | [Waveform Display and Playback in the Browser](0013-waveform-and-playback.md) |
| 0014 | [Telling Speakers Apart](0014-speaker-diarization.md) |
| 0015 | [Licences Are Recorded and Reported, Not Judged](0015-licence-recording-and-reporting.md) |
| 0016 | [Feasibility of Image Generation, Refinement and LoRA Training](0016-image-engines-feasibility.md) |
| 0017 | [Sharing Graphics Memory and Ordering Tasks](0017-graphics-memory-sharing.md) |
| 0018 | [Data Format, Preview and Output of the Timeline](0018-timeline-format-preview-and-output.md) |
| 0019 | [Storage, File Formats, Splitting and Timing of Subtitles](0019-subtitles-format-splitting-and-timing.md) |
| 0020 | [The Form of Visuals Made by an AI Assistant](0020-visuals-made-by-an-assistant.md) |
| 0021 | [Feasibility of AI Video Generation](0021-video-generation-engines-feasibility.md) |
| 0022 | [Character Format, Motion, Automatic Techniques and Import for Character Animation](0022-character-animation.md) |
| 0023 | [Feasibility of Voice Conversion for Speech and Singing](0023-voice-conversion-feasibility.md) |
| 0024 | [Python Version of the Backend](0024-python-version-of-the-backend.md) |
| 0025 | [The Structure Shared by the Production Flows and How It Is Stored](0025-shared-structure-of-the-flows.md) |
| 0026 | [Choosing the Module That Runs a Step](0026-choosing-the-module-for-a-step.md) |
| 0027 | [Assets Held as Folders](0027-assets-held-as-folders.md) |
| 0028 | [Conventions of the HTTP API](0028-conventions-of-the-http-api.md) |
| 0029 | [Types and Server Data in the Interface](0029-types-and-server-data-in-the-interface.md) |
| 0030 | [When an Operation Asks for Confirmation](0030-when-an-operation-asks-for-confirmation.md) |
| 0031 | [How the Backend Uses the Database](0031-how-the-backend-uses-the-database.md) |
| 0032 | [How Files Enter and Leave the Data Folder](0032-how-files-enter-and-leave-the-data-folder.md) |
| 0033 | [A Project Has No Kind of Work](0033-a-project-has-no-kind-of-work.md) |
