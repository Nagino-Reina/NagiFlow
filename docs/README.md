# Documentation Index — NagiFlow

NagiFlow is a production tool for independent creators, built around the workflows of AI multimedia generation: one interface and one way of working for audiobooks, videos, images and character animation, operable by AI assistants through conversation. It runs as a browser interface with a backend server on the creator's own computer.

Documents are grouped below by **reading order**. Numbers are stable file IDs: a new document takes the highest number plus one, and nothing is renumbered. Doc ID format: `NF-NN`.

Work follows a fixed order: requirements, evaluation of existing solutions (recorded as ADRs), architecture, implementation. A stage starts after the documents of the stage before it are approved.

## Foundation (why / what)
| # | Title |
|---|-------|
| 01 | [Vision & Scope](01-vision.md) |
| 02 | [User Flows](02-user-flows.md) |
| 03 | [Requirements](03-requirements.md) |

These three are the engineering form of the product requirements document, which is kept outside this repository.

## Design (how to build)
| # | Title |
|---|-------|
| 04 | [System Architecture](04-architecture.md) |
| 05 | [Data Model & Storage](05-data-model.md) |
| — | [Architecture Decision Records](adr/README.md) (own `NNNN` numbering) |

## Planning & Reference
| # | Title |
|---|-------|
| 13 | [Roadmap & Milestones](13-roadmap.md) |
| 14 | [Glossary](14-glossary.md) |

## Reserved numbers
The documentation skeleton this project follows assigns the numbers below. Each gets a file when the document is written; the numbers are not reused for anything else.

| # | Title |
|---|-------|
| 06 | API Spec |
| 07 | UI/UX Design |
| 08 | Dev Environment & Onboarding |
| 09 | Test Strategy |
| 10 | Security & Privacy |
| 11 | Configuration |
| 12 | Deployment & Operations |

## Feature Specs
Collected under [`features/`](features/README.md), independently numbered, each tracing to `FR-x.y`.

## Records of the earlier implementation
Before 2026-11-23 the project targeted a desktop editor. The files below record that work and are kept as they were.

| Path | Content |
|------|---------|
| [development-handoff.md](development-handoff.md) | Shared progress record. Entries dated before 2026-11-23 describe the desktop proof in `d1/` and the audiobook utilities in `tools/`. |
| [d1/](d1/) | Dated design and evidence notes of the desktop proof. |
| [reference-sources/](reference-sources/2026-10-07.json) | Pinned versions of the projects reviewed for the earlier design. |

The design documents of the earlier series (`01-vision-and-scope.md` through `28-ai-workspaces-execution-plan.md`) were withdrawn on 2026-11-23 and are not a premise for the new design. They remain in Git history:

```
git ls-tree --name-only 0934ce5 docs/
git show 0934ce5:docs/02-requirements-specification.md
```

The records above, and the code in `d1/` and `tools/`, cite those documents by path and by the IDs NF-01 to NF-28. In those files an `NF-NN` refers to the earlier series, not to a document in this index, and the path links no longer resolve in the working tree.

## Maintenance
- **Stable IDs**: file numbers and Doc IDs never change; a new document takes the highest number plus one. Reading order is the grouping above.
- **Feature specs are a separate series**: the next one takes the highest number in `features/` plus one.
- **File names and content are in English.** Cross-references use `[NN Title](path)`, with the number matching the target file.
- **Record major decisions as [ADRs](adr/README.md)**; supersede, do not rewrite.
- **Withdrawn documents** leave this index and stay in Git history.
