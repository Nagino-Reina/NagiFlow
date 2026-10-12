# 09 · Client Scopes, Memory & Privacy

Updated: 2026-09-19. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Default identity

Local editing uses the OS user and a selected workspace; a local login/guest conversation is not a prerequisite. External AI is a distinct client principal with grants for workspace/project, operations, import roots, cloud destinations and optional spend/resource bounds. Core enforcement applies to desktop, CLI and MCP equally.

Multiple clients may attach to one writer; they do not bypass optimistic revisions. Public remote services, multiple application users and guest chat are retained optional deployment capabilities. They require explicit authentication/authorization, resource limits and tested isolation before enablement.

## Memory remains optional

Preserve existing character/user/relationship memory and inspect/delete functions as scoped data. It is not the project Asset library, a prerequisite for live script generation or an automatic store of every imported client recording.

If memory retrieval is enabled, namespaces distinguish character-general, character/user and explicitly permitted cross-character context. Shared bytes or tags do not grant cross-scope access. Scope restrictions are enforced in retrieval/storage, not only in an LLM prompt.

Public streaming has an explicit public context scope. Private client projects, training recordings, credentials and earlier private conversations are not automatically included. Sensitive-mode filters and prompt guidance supplement access boundaries; do not promise that a prompt alone proves zero disclosure.

## Permission model

| Operation | Local desktop / automation behavior |
|---|---|
| Query assets/project | Only granted scopes; paged fields and safe artifact resolution |
| Reversible editing | Allowed under persistent grant; audited by actor/receipt |
| Generate/train | Requires compatible capability and granted target/data/cost scope |
| Cloud transfer | Destination and content scope must be allowed; no silent fallback |
| Publish/start external output | Explicit configured destination and action grant |
| Purge shared source/history | Separate destructive operation with impact and authorization |
| Read private memory | Separate scope, never implied by general project access |

A previously granted task scope remains usable across related actions; do not require one modal prompt per edit. An unauthorized request returns a machine-readable requirement and pending plan rather than forcing the user/AI to click a dialog. Client disconnection does not remove an accepted job's ownership or erase its audit.

## Data lifecycle

Memory/user deletion, export and retention honor references and privacy. Guest scopes, if implemented, are time/resource bounded and garbage-collected according to explicit policy. Character export excludes user-linked memory by default. Logs redact sensitive content and remain local absent opt-in.

Existing auth/memory data is archived/migrated without claiming that every old user-facing route remains in the initial editor. Historical requirements and current disposition: [23](23-legacy-requirements-disposition.md). Security boundaries: [16](16-security-and-threat-model.md).
