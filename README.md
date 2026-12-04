# NagiFlow

A production tool for independent creators, built around the workflows of AI
multimedia generation.
It gives audiobooks, videos, character videos, AI images and 3D animation
one interface and one way of working, and offers a stable operation interface so
that AI assistants can do the same work through conversation.

**Status as of 2026-12-04: the project is being rebuilt from requirements as a
browser interface with a backend server. The requirements and the evaluation of
existing solutions are approved; the architecture, data model and roadmap are
written and await approval. The new application has no code yet.** The code in this repository
belongs to the earlier desktop proof and to audiobook production utilities; see
[Earlier implementation](#earlier-implementation).

## Direction

- Built around the workflows of AI multimedia generation. The tool provides their
  functions itself by default; only functions that are hard to make compatible, or
  too large and complex, are done by connecting an existing external tool such as
  Blender.
- The project defines its own framework, flows and interfaces. An external engine
  becomes a module that does one thing: take input and parameters, run once, return
  the output.
- Generation runs on the user's own computer; another host or a cloud host is
  optional.
- Assets can be marked so that they never leave the machine.
- Open standards and formats are preferred where they meet the need.

Work follows a fixed order: requirements, evaluation of existing solutions,
architecture, implementation.

## Start here

| Purpose | Read |
|---|---|
| Shared Codex / Claude Code rules | [AGENT.md](AGENT.md) |
| Documentation index and reading order | [Documentation index](docs/README.md) |
| Vision, user flows and requirements | [01 Vision & Scope](docs/01-vision.md), [02 User Flows](docs/02-user-flows.md), [03 Requirements](docs/03-requirements.md) |
| Technical decisions | [Architecture Decision Records](docs/adr/README.md) |
| Architecture, data model and order of work | [04 System Architecture](docs/04-architecture.md), [05 Data Model & Storage](docs/05-data-model.md), [13 Roadmap & Milestones](docs/13-roadmap.md) |
| Progress record and next task | [Development handoff](docs/development-handoff.md) |

`AGENTS.md` is the Codex discovery entry; `CLAUDE.md` imports the shared
`AGENT.md`. Start either tool at this repository root. Changing progress belongs
in the handoff rather than competing tool-specific memories.

## Repository layout

```text
docs/          Requirements, decisions and design; records of the earlier implementation
d1/            Earlier desktop proof (Qt, core, MLT), kept unchanged
tools/         Audiobook production utilities and proof tools of the earlier implementation
AGENT.md       Shared AI working agreement
AGENTS.md      Codex instruction entry
CLAUDE.md      Claude Code instruction entry
```

Keep operational workspaces separate from source/installation. Ignored legacy
workspaces and local settings remain in their old directories; never point proof
tools or new schemas at that data. Never commit secrets or user media.

## Earlier implementation

Before 2026-11-23 the project targeted a desktop editor built on Qt/PySide6 and
MLT. Its isolated proof is in `d1/`, unchanged; it leaves the working tree when
the architecture stage is approved and stays in Git history. See the [D1 guide](d1/README.md) for setup,
supported formats, commands and limits. Its design documents were withdrawn and
remain in Git history at `0934ce5`; the [documentation index](docs/README.md)
shows how to read them. The Vue/FastAPI prototype that preceded it is in Git
history at `c5f413a`.

The D1 proof uses Python **3.12** and uv. `d1/setup.ps1` creates its own
environment under ignored `.logs/d1-env`. Checks, from the repository root after
D1 setup:

```powershell
.\.logs\d1-env\Scripts\python.exe -m pytest d1/tests -q
.\.logs\d1-env\Scripts\ruff.exe check d1
.\.logs\d1-env\Scripts\ruff.exe format --check d1
```

## License

[MIT](LICENSE) for NagiFlow source. Engines, codecs, SDKs, fonts, and models retain
their own distribution conditions.
