# NagiFlow

A local-first desktop multimedia editor with integrated AI production, model
customization, and a separate real-time character streaming mode.

**Status: D1 architecture proof is in progress; the desktop editor is not complete.**
The isolated [D1 experiment](d1/README.md) connects Qt, CLI and MCP to one
durable core with native MLT preview/export. The retired Vue/FastAPI prototype
is preserved in Git history; its useful behavior and data meaning are recorded
in [NF-25](docs/25-legacy-prototype-extraction.md). Its historical P1 milestone
does not certify the new editor.
See [current handoff](docs/development-handoff.md) for evidence and the next task.

## Product direction

- Define stable, needs-based interfaces first; develop replaceable feature and execution modules afterward.
- Edit imported images, audio, video, and subtitles without an AI connection.
- Share versioned assets across editing, generation, and model datasets.
- Review candidates before replacing approved material.
- Let external AI use CLI and MCP through the same application commands as the UI.
- Isolate generation, training, export, and live execution from the UI lifecycle.
- Ship Windows first; preserve portable project semantics for later macOS/Linux.

The initial end-to-end acceptance scenario is a user-approved teaching video.
Music and all four Live2D workflows remain tracked targets; stable-release scope
and artistic acceptance are separate from architecture approval.

## Start here

| Purpose | Read |
|---|---|
| Shared Codex / Claude Code rules | [AGENT.md](AGENT.md) |
| Current progress, checks and next task | [Development handoff](docs/development-handoff.md) |
| Authoritative design and reading order | [Documentation index](docs/README.md) |
| Product requirements | [NF-01](docs/01-vision-and-scope.md), [NF-02](docs/02-requirements-specification.md) |
| Architecture and contracts | [NF-03](docs/03-system-architecture.md), [NF-04](docs/04-data-model-and-storage.md), [NF-05](docs/05-api-specification.md) |
| Milestones and acceptance | [NF-15](docs/15-roadmap-and-milestones.md), [NF-22](docs/22-validation-and-migration.md) |
| Current D1 work package | [NF-24](docs/24-d1-execution-plan.md) |
| Retired prototype extraction | [NF-25](docs/25-legacy-prototype-extraction.md) |
| Competitor evidence and modular contracts | [NF-26](docs/26-reference-guided-design-plan.md), [NF-27](docs/27-module-interface-catalogue.md) |

`AGENTS.md` is the Codex discovery entry; `CLAUDE.md` imports the shared
`AGENT.md`. Start either tool at this repository root. Changing progress belongs
in the handoff rather than competing tool-specific memories.

## Current implementation versus target

| Area | Existing code | Target / pending proof |
|---|---|---|
| Human interface | Bounded Qt studio demo with real preview, timeline selection, property edits and export | Complete editing, AI workflows and delivered desktop qualification |
| Core | UI-independent D1 SQLite command core | Shared UI/CLI/MCP production operations |
| Storage | D1 managed imports, snapshots and receipts | AssetVersions, approved candidates and migration |
| Execution | D1 finite jobs and preview sessions | Attempts, cancellation, recovery and resource admission |
| Media | MLT native preview/export and short mixed-media proof | P01-P03 qualification and sustained editing workload |
| Automation | D1 CLI/MCP command transport | Complete scoped operations and parity |

Do not begin a broad UI rewrite or legacy-data conversion before the relevant D1
proofs. Fallbacks are alternatives to test, not two complete applications to build.

## Repository layout

```text
docs/          Target design, D1 execution plan and shared handoff
tools/         Bounded development/proof utilities
d1/            Isolated Qt/core/MLT proof, dependency pins and verification harness
AGENT.md       Shared AI working agreement
AGENTS.md      Codex instruction entry
CLAUDE.md      Claude Code instruction entry
```

Keep operational workspaces separate from source/installation. Ignored legacy
workspaces and local settings remain in their old directories; never point proof
tools or new schemas at that data. OneDrive planning is historical evidence;
`docs/` governs the target design.

## Run the D1 proof

Use Python **3.12** and uv. See the [D1 setup and reproduction guide](d1/README.md).
`d1/setup.ps1` creates its own environment under ignored `.logs/d1-env` and
verifies the native runtime. It does not require Node, Vue, FastAPI or the
retired backend environment. Never commit secrets or user media.

## Development checks

From the repository root, after D1 setup:

```powershell
.\.logs\d1-env\Scripts\python.exe -m pytest d1/tests -q
.\.logs\d1-env\Scripts\ruff.exe check d1
.\.logs\d1-env\Scripts\ruff.exe format --check d1
```

Use focused checks during development and report pre-existing failures separately.
Proof commands and evidence are in [NF-24](docs/24-d1-execution-plan.md).

## Operable studio demonstration

The user-authorized [studio demonstration](docs/d1/2026-10-07-studio-design.md)
replaces the earlier frame-inspection presentation. It provides a local example
project, asset bin, program preview, contextual inspector, timeline, public module
controls and actual export. The generated Windows package includes a one-action
launcher and keeps demonstration data separate from preserved legacy workspaces.
See [the D1 guide](d1/README.md) for supported formats, commands and limits.

## License

[MIT](LICENSE) for NagiFlow source. Engines, codecs, SDKs, fonts, and models retain
their own distribution conditions. Candidate selection does not establish that a
distributable desktop package has passed qualification.
