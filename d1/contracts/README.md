# Executable D1 contracts

Define the first slice's wire formats before its implementations. Models/ports
live in `../nagiflow_d1/contracts/`; generated JSON Schemas and positive/negative
examples live here. This bounded contract retains the existing 30 fps SDR and
three-slot 48 kHz mono PCM proof, not the full future editor schema.

Use JSON Schema for interchange validation and strict Python models for semantic
checks (roles, half-open ranges, matching inputs and bridge sizes). Tuple fields
serialize as JSON arrays; validate external JSON with `model_validate_json`.
No extra fields or unsupported versions may be discarded. A schema-valid probe
is not production verification. Generated files must match the installed models.

Registry controls are process-local and owner/workspace-scoped. Accepted jobs
and preview sessions retain exact module bindings when new admissions switch or
stop. No provider may publish directly to workspace SQLite.

See [D1-C specification](../../docs/d1/2026-10-07-module-contracts.md) for behavior,
limits and qualification. Tests use two explicit test-only modules; neither is
installed by production bootstrap or eligible for media-quality acceptance.

## Own-voice narration v1

[Narration v1](narration-v1.md) defines authored segments, fixed voice inputs,
generation/candidate/review/selection, stable timeline occurrences and replacement
impact. Its separate speech ports, generated schemas, operation catalogue and
positive/negative fixtures establish NF-28 Session 1. The catalogue marks the
[Session 2 writer handlers](../../docs/d1/2026-10-12-narration-persistence.md)
implemented for explicit schema-3 workspaces. Timeline replacement entries remain
false; runtime discovery/MCP expose only installed handlers. Production bootstrap
has no qualified speech installation and never installs the synthetic doubles.
The same generator preserves media v1 schemas and regenerates narration schemas.
Tests use independent immediate/deferred synthetic WAV implementations, never
real own-voice generation. [Session 1 evidence](../../docs/d1/2026-10-12-narration-contracts.md)
records actual checks and read-only engine prerequisites.
