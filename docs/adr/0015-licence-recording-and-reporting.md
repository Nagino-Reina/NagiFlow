# ADR-0015: Licences Are Recorded and Reported, Not Judged

- Status: Accepted
- Date: 2026-12-03
- Deciders: project owner

Supersedes [ADR-0002](0002-third-party-licensing.md).

## Context
ADR-0002 set two kinds of rule. One kind protects the project itself: what may be in the repository or loaded into the tool's own processes, so that the project stays under the MIT licence. The other kind made a judgment on the creator's behalf: the engine and model suggested by default had to allow commercial use of the result, and a module under other terms was labelled and not suggested. Later records used that second kind as a criterion when choosing engines ([ADR-0010](0010-speech-synthesis-engines.md), [ADR-0012](0012-recording-preparation-and-speech-recognition.md), [ADR-0014](0014-speaker-diarization.md)).

The project owner revised the second kind on 2026-12-03. Creators use the tool in different situations: private study, non-commercial publication, commercial delivery. A rule built for one of them narrows the others. What every situation needs is to know which terms apply to a finished piece of work. The tool therefore records the licence of each module, model and asset, and works out, for each output, the terms of what went into it. It does not decide for the creator what may be used, and it does not hold back or rank a module because of its licence.

The first kind of rule is unchanged, and so are the sources it rests on: the GNU licences FAQ on separate programs and on the output of a program, and the Apache Software Foundation's policy on optional components, as cited in ADR-0002 and read on 2026-11-24. [SwarmUI](https://github.com/mcmonkeyprojects/SwarmUI/blob/master/README.md), an MIT-licensed interface that starts a GPL-licensed engine as a separate process, states the same division in its README, read on 2026-11-27: the interface is under the MIT licence, some uses may be affected by the licences of connected projects, and any models used have their own licences.

## Options Considered
1. **Keep ADR-0002 as it stands** — the default suggestions are safe for commercial delivery. It excludes engines and models that suit other uses, and it has the project judge a question whose answer depends on the creator's situation.
2. **Record and report, without judging** — every engine and model can become a module; the creator sees the terms that apply to each output. The creator carries the decision, and the report is only as good as the records behind it.
3. **Record only, with no report per output** — the least to build. The creator would have to trace by hand which models and assets went into a piece of work.

## Decision
We chose option 2.

1. **Code in the repository or loaded into the tool's own processes** (backend dependencies, anything bundled into the browser interface) follows the rule of ADR-0002 unchanged, because it decides whether the project itself can stay under the MIT licence:
   - Allowed: permissive licences such as MIT, BSD, ISC and Apache-2.0.
   - Allowed with a condition: weak copyleft licences such as MPL-2.0 and LGPL, as an unmodified dependency installed as a package or linked dynamically, not copied into the source tree.
   - Not allowed: GPL, AGPL, licences that forbid commercial use, and proprietary licences.
2. **Engines run as modules in their own processes** follow the rule of ADR-0002 unchanged:
   - Any licence that lets the creator run the engine on their own computer is allowed.
   - The engine's code is not copied into the main repository. A submodule reference to the engine's own repository, or a download from its original source, is allowed.
   - The tool and a module exchange inputs, parameters and outputs only, not internal data structures.
   - Module code that loads an engine's code into its own process is released under a licence compatible with that engine's licence, and each module states its licence.
   - A release package that contains an engine is checked against the obligations of the engine's licence before it is published.
3. **A licence is not a criterion for choosing or offering a module, a model or an asset.** The project ships no models or assets; the creator obtains them. Which engine gets a module first, and which one the tool suggests, is decided on what the engine does and whether it runs on the baseline hardware. The licence is shown as information wherever the item is shown.
4. **What is recorded.** Each module, engine, model and asset carries its source and its licence: an SPDX licence identifier where one exists, otherwise the name of the licence and where its text is. With it are the conditions that bear on a finished piece of work, at least whether commercial use is allowed, forbidden, allowed under conditions or not known, and whether attribution is required. A model trained inside the tool records the model it started from and the data set it was trained on.
5. **What is reported for an output.** For each output (audio, image, video) the tool lists every module, model and asset that went into it, following generated assets back to the models and settings that produced them (FR-1.2), each with its source and licence, and gathers their conditions into one statement (FR-1.9).
6. **The report gathers; it does not conclude.** A condition that depends on the creator's circumstances, such as a limit on revenue, is given as recorded. An item with no recorded licence is listed as not known and is never counted as free of conditions. The tool does not block an output or a use on these grounds.
7. **Downloads started from the interface** (FR-7.11) follow the rule of ADR-0002 unchanged: only at the creator's request, from the original source, with the licence shown first and recorded with the result, and with any acceptance of terms or sign-in done by the creator.
8. **Earlier records.** The criterion that a default engine and model allow commercial use no longer applies. The choices made in ADR-0010, ADR-0012 and ADR-0014 stand; engines and models set aside there on that ground alone are open to later modules without restriction.

## Consequences
- Positive: the tool serves private, non-commercial and commercial use alike; every engine and model that runs can become a module; the creator sees, for each output, the terms that apply to it without tracing them by hand; the project keeps its MIT licence.
- Negative / costs: the creator, not the tool, decides whether an output may be used for a given purpose; the report is only as complete as the records, and many models carry licences written by their publishers that a person has to read; a default suggestion may now carry terms that do not suit commercial delivery, which the creator learns from the licence shown and from the report.
- Follow-ups:
  - Where the conditions of a model or asset come from (declared by a module, entered at download, entered by the creator) and how they are stored is set in the architecture.
  - The report is information, not legal advice, and its screen and export say so.
  - Confidence is high for the division between the project's own code and what the creator brings, which is unchanged from ADR-0002, and moderate for the set of conditions recorded, which is revised when a licence met in practice does not fit it.
  - The follow-ups of ADR-0002 on Blender's licence and on a module's communication with the tool carry over.
