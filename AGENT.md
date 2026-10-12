# Shared AI working agreement

Applies to Codex and Claude Code. Keep stable rules here, current progress in
`docs/development-handoff.md`, and detailed behavior in its owning specification.
The user's current instructions take precedence.

## Start each task

1. Read `README.md` and `docs/development-handoff.md`.
2. Inspect `git status --short` and the diff of files you will touch. Existing
   uncommitted work may belong to the user or other agent; preserve it.
3. Read the owning spec and applicable directory rules. For D1 start with
   `docs/24-d1-execution-plan.md`; follow relevant links instead of loading every
   historical document.
4. Identify the authorized outcome and required evidence. Continue routine work
   within scope without repeated confirmation. Resolve material product ambiguity
   before implementing dependent behavior.

Communicate with the user in Traditional Chinese. Write code, comments, new docs,
and commit messages in English; retain the language of existing non-English files.

## Source of truth

- NF-01 through NF-23 define target design and historical dispositions. NF-26
  records reference evidence; NF-27 owns the module interface catalogue. NF-24
  defines the current D1 slice and cannot silently weaken NF-22 acceptance.
- Source/tests show implementation; the handoff records observed evidence.
- OneDrive planning/reviews and old P0/P1/P2 labels are historical. They do not
  certify desktop editing.
- Distinguish required behavior, candidate implementation and verified results.
  Never turn missing engines into successful Echo/Silent production acceptance.

## Architecture invariants

- Interface-first modularity is the first principle. Define per-slice contracts,
  schemas and behavioral fixtures before module implementation. Domain features,
  providers, UI and transports depend on public ports, not private implementations;
  no candidate technology or model family defines the platform kernel.
- Desktop multimedia editing is primary. Qt/PySide6 and MLT are first candidates,
  subject to P01-P03. Windows first; do not build two complete alternative UIs.
- Python core imports neither Qt nor FastAPI. UI/CLI/MCP share handlers,
  validation, authorization, revision rules and results.
- One writer owns a workspace; workers never mutate its database directly.
- Pin AssetVersions and run inputs. Preserve candidates, approvals and exports;
  new results never silently replace selected content.
- Durable jobs, preview and live sessions have distinct lifecycles. Reconcile
  unknown work before retrying; lease expiry does not prove execution stopped.
- Raw frames/audio bypass JSON control traffic. Rational time and a shared
  composition compiler govern preview/export; never silently stretch speech.
- Preserve existing data and behavior tests. Migrate copies with matching-binary
  rollback evidence; never run old/new writers against the same live data.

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

Build the smallest coherent end-to-end slice. Use the extracted legacy behavior
record and Git history when adapting domain/provider behavior;
avoid directory-wide rewrites, speculative frameworks and unrelated cleanup.
Maintain schemas and behavior examples alongside their owning implementation.

D1 requires Python 3.12. Use its isolated `.logs/d1-env` environment; system
Python may differ. The retired Vue/FastAPI app is not a development entry point.

Run focused tests/lint for the changed behavior. Persistence, idempotency, timing
and recovery need failure-path evidence. Use isolated temporary workspaces and
synthetic media; load real models or train only when the task requires it.

Do not print `.env`, credentials, private recordings or raw account settings.
Do not modify personal tool settings to work around repository behavior.
Preserve existing user authorization; publication, new cloud destinations,
destructive purges and untrusted-code installation need the relevant scope.

Before finishing, inspect the final diff, update the shared handoff, and state
tested results and remaining unknowns. Do not commit, push or publish unless asked.
