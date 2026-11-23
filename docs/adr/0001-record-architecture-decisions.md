# ADR-0001: Record Architecture Decisions

- Status: Accepted
- Date: 2026-11-23
- Deciders: project owner

## Context
NagiFlow restarts from requirements on 2026-11-23. Its design will combine external engines, libraries and file formats, and each choice has licensing and maintenance consequences for a public repository. The evaluation of existing solutions is a stage of its own, between requirements and architecture, and its results must remain readable after the architecture document is revised. The documentation structure this project follows includes an `adr/` directory for that purpose.

## Options Considered
1. One ADR file per significant technical decision — the context, the options that were rejected and the costs stay with the decision; a changed decision gets a new record that supersedes the old one. Costs one more file per decision.
2. Record decisions inside the architecture document — fewer files, but the reasoning for an earlier choice is overwritten when the document is revised.

## Decision
We chose option 1, because the reasons for a technology choice have to outlive revisions of the architecture document.

## Consequences
- Positive: each technology choice states its context, the options considered and what it costs.
- Negative / costs: one more file per decision; the table in [the ADR index](README.md) has to be kept in step.
- Follow-ups: each choice made while evaluating existing solutions is recorded as an ADR before the architecture document relies on it.
