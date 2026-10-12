# 14 · Runtime, Packaging & Deployment

Updated: 2026-10-07. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Runtime modes

| Mode | Behavior |
|---|---|
| Desktop | One product launch starts/attaches workspace core and opens UI; selected engines/media workers start on demand |
| Headless core | Same project/asset/job logic without main window or internal LLM; required for external AI and scripts |
| CLI | Attach to authorized workspace core; structured command, inspect/wait/artifact results |
| MCP stdio | External host launches a thin MCP adapter; it attaches/starts core and translates typed tools |
| Optional HTTP/remote | Explicit authenticated gateway/worker setup, not a default public server |
| Development | Source builds and diagnostics; must not become the user's required installation workflow |

Illustrative target commands, not implemented CLI claims:
```text
nagiflow desktop --workspace <path>
nagiflow core serve --workspace <path>
nagiflow command --workspace <path> --input request.json --json
nagiflow mcp serve --workspace <path>
```

Do not require Node/Vite/dev servers to launch the proposed native release. Headless means no visible editor requirement; GPU/offscreen rendering and an explicit program-output window may still be required by a selected capability.

## Startup and single-writer ownership

Resolve workspace and permissions → acquire/check workspace lock → verify schema/protocol → connect existing core or start owned core → backup/migrate only when permitted and quiescent → reconcile attempts → expose capabilities → optionally open UI.

Clients perform a version handshake. Stale lock/socket recovery verifies process identity instead of killing an arbitrary PID. All clients of a workspace share one authoritative writer. Multiple windows/CLI/MCP clients do not each create a DB service.

## Lifecycle

The core owns a registry of spawned processes; external attached engines remain independently owned. UI crash/restart does not imply cancellation of accepted jobs. A CLI/MCP disconnect ends that request/connection, not durable work.

Desktop close can continue jobs behind a visible tray/background indicator. Full exit handles active sessions, stops future dispatch and requests supported checkpoint/cancel/drain. Reconcile unknown external results on next start. Core-heartbeat loss triggers bounded watchdog behavior for owned media/live workers; never promise that lease expiry stopped a cloud run.

Headless jobs have a documented idle/shutdown policy; no hidden orphan process indefinitely survives merely because an MCP host exited. Process ownership and durable job state remain separately inspectable.

## Package design

Windows-first installer or portable folder bundles the app runtime, selected Qt components and verified media binaries. Optional AI engines/models use distinct managed environments or attached existing installations. Do not pull every PyTorch/CUDA/model into the core package.

Qt deployment tooling can help, but clean-machine proof must include the native bridge, exact modules/codecs/fonts, CJK paths, DPI, installed data location, startup/shutdown and missing optional models. [Qt deployment](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html).

Use immutable/pinned engine profiles and separate app/engine/model updates. Do not replace a renderer during export or a live session. Record full dependency build provenance/notices and compatible versions.

## Configuration and credentials

Layer built-in defaults, workspace config and explicit runtime/client overrides under validated schemas. Secrets live in OS credential storage/equivalent and are referenced by ID. No credentials in projects, command receipts, export archives or log URLs. Grants specify project/path/operation/destination/cost bounds independently of UI login.

## Remote and cross-platform

Remote workers use authenticated encrypted connections, content manifests and verified transfer/cache; the host DB is not shared. ModelInstallation maps preinstalled weights per target. Interactive preview remains local unless a distinct remote-media proof is completed.

Later macOS/Linux replace IPC, capture/audio/output/GPU and packaging adapters. Portable projects contain locators and rational times, not Windows handles/drive-letter assumptions. Framework portability does not prove every model, driver or OBS/output path works.

## Updates and rollback

Module identity, interface/artifact schemas, execution environment and model
bundle versions are tracked independently (NF-27). Optional modules install into
isolated pinned profiles; a trainer dependency upgrade must not force an upgrade
of the application kernel or unrelated voice/media modules. Capability probes
refer to the exact resolved profile, not just its display name.

Enable/disable/update use admission and drain policies. Retain old environments
for pinned active work or finish draining before replacement. Uninstall first
reports active jobs/sessions and retained dependencies; it cannot silently purge
them. The editor reopens supported material with an optional module missing and
retains incompatible artifacts without rewriting them. A base editor package
still qualifies P01; isolation does not excuse an unusable installation workflow.

Consistent metadata/content backup precedes schema migration. Validate counts, IDs, sample playback and profile bindings; restore matching binary/data snapshot on failure. Preserve old data, never launch old/new writers concurrently against the migrated DB. See [22](22-validation-and-migration.md).
