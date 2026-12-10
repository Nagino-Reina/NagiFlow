# Shared AI working agreement

Applies to Codex and Claude Code. Keep stable rules here, current progress in
`docs/development-handoff.md`, and detailed behavior in its owning specification.
The user's current instructions take precedence.

## Start each task

1. Read `README.md` and `docs/development-handoff.md`.
2. Inspect `git status --short` and the diff of files you will touch. Existing
   uncommitted work may belong to the user or other agent; preserve it.
3. Read the [documentation index](docs/README.md), the owning document and
   applicable directory rules. Work follows a fixed order: requirements, evaluation
   of existing solutions (ADRs), architecture, implementation. Do not start a stage
   before the documents of the stage before it are written; who approves them is
   set in [Working arrangement](#working-arrangement-until-the-first-version).
4. Identify the authorized outcome and required evidence. Continue routine work
   within scope without repeated confirmation. Resolve material product ambiguity
   before implementing dependent behavior.

Communicate with the user in Traditional Chinese. Write code, comments, new docs,
and commit messages in English; retain the language of existing non-English files.

## Source of truth

- `docs/01-vision.md` to `docs/03-requirements.md` define what to build. They are
  the engineering form of the approved product requirements document (PRD-NF,
  kept outside the repository). `docs/adr/` records technical decisions;
  `docs/04-architecture.md` and later documents define the design.
- The repository is public. Its documents state the purpose of the project and
  leave out the personal circumstances of the user, clients and specific jobs.
- The design documents of the earlier series (NF-01 to NF-28) were withdrawn on
  2026-11-23 and are in Git history at `0934ce5`. They, the OneDrive planning and
  reviews, and old P0/P1/P2 labels are historical: consult them when the user
  refers to them, not as a premise for new design.
- `tools/` and handoff entries dated before 2026-11-23 belong to the audiobook
  utilities. Source/tests show that implementation; the handoff records observed
  evidence. The earlier desktop proof left the working tree on 2026-12-04 and is
  in Git history at `768707d`; consult it when the user refers to it.
- Distinguish required behavior, candidate implementation and verified results.
  Never turn missing engines into successful Echo/Silent production acceptance.

## Design principles and architecture

- The product is built around the workflows of AI multimedia generation and is
  used through a browser interface with a backend server on the user's own
  computer. Its design principles are in `docs/01-vision.md`.
- The architecture is defined by `docs/04-architecture.md` and
  `docs/05-data-model.md` on the basis of accepted ADRs; parts they mark as
  provisional are not a premise until confirmed. No technology or model family
  outside the accepted ADRs is a premise; the Qt/PySide6 and MLT direction of the
  earlier design is historical.
- Subsystems follow the order in `docs/13-roadmap.md`. A subsystem's design is
  written, from sources that were looked up, before its code.
  Maintaining the audiobook utilities in `tools/` for production work in progress
  continues when the user asks for it.
- Preserve existing data and behavior tests. Work on copies; never run old and new
  writers against the same live data.

## Working arrangement until the first version

Set by the user on 2026-12-10. It holds until the first version is ready for the
user to operate; the user then gives feedback from real use.

- The first version covers stages 1 to 3 of `docs/03-requirements.md`:
  audiobooks, AI images and videos. Character videos and 3D animation follow it.
  `docs/13-roadmap.md` lists which Should requirements it includes and why.
- Its bar: at or above the average of comparable products, and it reads as a
  professional multimedia editing tool with the AI requirements implemented.
- A decision that affects the overall structure, where a wrong choice would mean
  redoing much work, is put to the user, gathered with others before the work
  they block. Every other design choice is made by the agent, following the
  design principles and the steps of `docs/13-roadmap.md`: sources are looked up
  before a design is written, and the design is written before its code. Plans
  and designs are not sent for approval.
- Allowed without asking: local commits, experiments, and downloading,
  installing and running engines and models on the development computer. A
  source that needs a sign-in or the acceptance of terms is handed to the user.
  Pushing to a remote is asked for first.

## Codex / Claude Code cooperation

Neither tool automatically supervises the other. Follow assigned scope; do not
launch another paid agent/session just because it is installed.

- Agree on file ownership before overlapping edits through the user/task channel
  or existing coordination mechanism. A handoff entry is not an atomic lock.
- Prefer separate worktrees for simultaneous implementation when appropriate.
  Uncommitted changes do not automatically transfer between worktrees.
- In a shared checkout, keep edits disjoint and re-read files before writing.
  Never reset, clean, stash, overwrite or broadly format another owner's work.
- Coordinate common schema/dependency/migration edits with active owners; pause
  only affected work when an overlap cannot be resolved.
- Hand off outcomes, paths, exact checks/results, limitations and the next bounded
  task. The receiving agent inspects the actual diff before continuing.
- Reviews report actionable findings with evidence. Do not claim another agent
  reviewed work unless that review actually happened.

## Implementation and verification

Build the smallest coherent end-to-end slice. Avoid directory-wide rewrites,
speculative frameworks and unrelated cleanup. Maintain schemas and behavior
examples alongside their owning implementation.

The new application uses Python 3.14 ([ADR-0024](docs/adr/0024-python-version-of-the-backend.md)).
The Qt audition utility in `tools/` runs in the ignored `.logs/d1-env`
environment with Python 3.12, created by `d1/setup.ps1` at `768707d`; the web
audition tool runs with the Python its engine needs, as its guide states. System
Python may differ. The retired Vue/FastAPI app is not a development entry point.

Run focused tests/lint for the changed behavior. Persistence, idempotency, timing
and recovery need failure-path evidence. Use isolated temporary workspaces and
synthetic media; load real models or train only when the task requires it.

Do not print `.env`, credentials, private recordings or raw account settings.
Do not modify personal tool settings to work around repository behavior.
Preserve existing user authorization; publication, new cloud destinations,
destructive purges and untrusted-code installation need the relevant scope.

Before finishing, inspect the final diff, update the shared handoff, and state
tested results and remaining unknowns. Do not push or publish unless asked; committing follows the
[working arrangement](#working-arrangement-until-the-first-version).
