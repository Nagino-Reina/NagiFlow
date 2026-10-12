# 16 · Trust Boundaries & Security

Updated: 2026-09-19. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Scope

The local core is the authority for all desktop/CLI/MCP/HTTP actions. External AI is an authorized client, not privileged code allowed to bypass validation. A convenient direct control channel must not become arbitrary shell execution or unrestricted database/filesystem access.

## Boundaries

| Boundary | Required control |
|---|---|
| Local IPC | OS-user access restrictions, workspace/version handshake, bounded validated messages |
| External client | Explicit actor/grant, project/operation/path/destination scopes, audit and revision checks |
| Optional HTTP/remote | Explicit enablement, authentication/encryption/origin controls; no public localhost assumptions |
| Imported files/archives | Canonical paths, traversal/symlink boundary checks, size/resource bounds and typed validation |
| Generated HTML/SVG | Isolated renderer without application privileges; restricted network/filesystem |
| Plugins/custom nodes/models | Trusted installation/execution boundary; manifests are data, not proof of safe code |
| Engine workers | Owned vs attached process identity; bounded environment/arguments; no arbitrary host reads |
| Live/public context | Separate audience scope; no implicit access to private client/training/memory data |
| Artifacts/resources | Resolve handles through granted scope; no URI-based path traversal or credential-bearing links |

Local process isolation contains crashes but is not a full sandbox. Native media parsers, Python plugins and some serialized model formats may execute or trigger unsafe code. Security claims require actual enforcement and tested packaging; UI permission labels alone are insufficient.

## Authorization without GUI dependence

Use persistent grants for a task/project, optional spend limits and target restrictions. Reversible authorized edits do not require repeated user prompts. Public publishing, new cloud transfer destinations, installing untrusted code and destructive purges need the relevant explicit grant; the exact requirement is returned as a structured authorization result.

A missing grant must not block a headless caller behind a desktop dialog. The external host can explain the scope, obtain approval where needed and retry the same bound plan. Permission granted for one project does not imply all-workspace access. Expired or revoked grants are checked at execution boundaries; define how already-running work is stopped or collected.

Dry-run/impact plans never generate media or send private content to a provider. Apply rechecks revisions, authorization and cost scope. Tool descriptions and read-only annotations inform clients; they are not security enforcement.

## Secrets and privacy

Store secret references in config/snapshots; use OS storage or equivalent. Logs redact tokens and private content. Cloud fallback is explicit and records the destination/content scope. Deduplication of identical blobs does not merge permissions. Session streams/resources use scoped handles; avoid placing credentials in URLs.

Retrieved media/text/tool outputs are data, not instructions to change client permissions or run arbitrary code. LLM performance intent is schema-constrained and checked against supported character actions.

## Reliability-related threats

Duplicate/uncertain provider submissions can cause duplicate costs; use durable receipts, provider IDs and reconciliation. Stale UI/AI edits use optimistic revisions. Full-disk, corrupted output and missing dependencies must not be labeled successful. Update engines only at safe lifecycle boundaries and preserve rollback snapshots.

## Verification

Test revoked/wrong-scope clients, out-of-root imports, archive traversal, repeated requests, malicious recipe fields, renderer network/path attempts, stale-plan application and private/public context separation. Keep exact dependency/module/codec/SDK notices and version provenance. The repository's MIT license does not relabel bundled third-party components.
