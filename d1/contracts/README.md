# Executable D1 media contract v1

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
