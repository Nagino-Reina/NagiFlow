# D1-C module contracts

Date: 2026-10-07. Purpose: make the first NF-27 interfaces executable without
replacing the existing D1 workspace writer or claiming full P14/editor acceptance.

## Dependency assessment and file scope

Before this slice, `jobs.py` imported the MLT compiler/process implementation,
`sessions.py` created MLT workers directly, and `composition.py` combined canonical
data with MLT XML. `core.py` used a mutable media-enabled flag, with no discoverable
module/version binding in its accepted snapshots. UI/CLI/MCP already shared core
handlers; preserve those commands, receipts and database tables.

The slice owns `d1/nagiflow_d1/contracts/`, `modules.py`, `assets.py`, the curated
MLT adapter, jobs/session/bootstrap integration, contract fixtures/tests and their
documentation. Native decoding behavior and GUI styling are not redesigned.
No dynamic third-party imports, model downloads or live-workspace migration.

## Contract v1 scope

The first media contract intentionally retains the D1 fixed 30 fps SDR composition,
48 kHz mono PCM and existing bounded formats. It is not NF-20's complete editor
schema. Reject unsupported schema versions/fields; preserve original stored
snapshots rather than translating unknown data lossily.

| Contract | Purpose / rules |
|---|---|
| ModuleManifest / ModuleBinding | Curated identity/version, contract major, environment identity, declared operations and explicit cancellation/reconciliation limits |
| ProbeReport | Installation readiness and probed operation subset; declaration/probe is not production verification |
| MediaSnapshot / RenderRequest | Explicit workspace/project/revision, pinned binding and scoped inputs; operation-specific frame/export request, no engine XML |
| AssetAccess | Read only the accepted managed asset IDs and matching hashes; no database or arbitrary caller paths |
| FiniteExecutor | Execute a frozen render request into host staging; typed role/metadata/path/hash result; core owns durable job transitions and publication |
| ExecutionControl | Track an owned process for bounded shutdown; no public cancellation/checkpoint promise |
| PreviewBackend / PreviewHandle | Open pinned transient state, frame/release/close; bounded RGBA/PCM descriptors instead of JSON media |

Registration inspects metadata only. Explicit probe validates readiness and
declared capability subset. Enable selects a compatible probed binding for new
admissions. Disable stops new admissions and drains accepted work on retained
bindings. Old versions remain registered for accepted work. The registry is
process-local; startup config comes from curated bootstrap, not imported projects.
Installation/uninstall and persistent profile updates are outside this slice.

Public `module.list/inspect/probe/enable/disable` operations share owner/workspace
validation across UI/CLI/MCP. These runtime controls have no durable receipt and
do not alter project revision. Finite submit and preview-open retain their existing
durable receipts. Retry an accepted intent before checking current module readiness
so disabling a module does not erase an existing receipt.

Recovery never substitutes today's default module for a pinned unavailable
binding. Complete evidence must match snapshot, output role, staging path and
hash. Incomplete execution stays unknown. Legacy completion manifests retain
their existing hash-bound reconciliation; legacy queued requests without a binding
are not silently submitted to a new module.

### Workspace compatibility boundary

New D1-C proof workspaces use marker schema 2; public commands retain protocol 1.
Both older/future workspace markers are refused before creating a lock or opening
SQLite. Earlier D1 binaries require marker 1 and therefore refuse new workspaces
instead of executing bound jobs through an unpinned implementation. Existing
schema 1 files are preserved and require the matching older binary. No live-data
migration is supplied. Legacy recovery fixtures are copied shapes inside isolated
schema 2 tests, not proof of a workspace upgrade or rollback.

### Implementation boundaries

`contracts/` owns strict types/ports; `d1/contracts/` owns generated JSON Schemas
and behavior examples. `modules.py` owns selection and binding resolution.
`assets.py` validates accepted input scope/hash and output staging/role/hash/size.
`jobs.py` and `sessions.py` call public ports; they do not import provider code.
Only `bootstrap.py` selects the curated MLT implementation under `adapters/mlt/`.
Adapters receive a copied render request, read-only asset port and separate
owned-process controller, never the SQLite writer or Store.

This is a trusted, curated adapter boundary, not a Python security sandbox.
The MLT environment identity fingerprints the renderer executable, `libmlt-7.dll`
and `ffprobe.exe`; it does not qualify every runtime/plugin DLL. Probe checks
presence/identity and leaves verified capabilities empty. Actual media tests are
separate dated evidence. No dependencies were upgraded or additional runtimes
downloaded; the already locked Pydantic version became a direct requirement.

## Required fixtures before integration

- Valid manifest/request/output examples and incompatible-major/extra-field/
  wrong-role/out-of-range examples under `d1/contracts/`.
- Two independent test-only implementations, neither importing MLT or the core.
  One common consumer test selects either without changing its commands.
- Missing/unready/incompatible module, wrong workspace, scoped asset access,
  corrupt output, disable/drain, retained old version and lost/repeated receipt.
- Dependency checks ensure contracts/kernel/orchestrators import no provider/UI
  implementation; bootstrap alone selects the curated implementation.
- Actual native import/composition/preview/export and CLI/MCP evidence uses the
  existing synthetic fixtures. Test doubles never certify media quality.

## Verification status

Observed on 2026-10-07 with Python 3.12.13, Pydantic 2.13.5, PySide6 6.11.2,
MCP 2.2.0, PyInstaller 6.22.3 and the existing MLT 7.41.0 runtime:

- 34 D1 tests passed, including schema/example parity, dependency boundaries,
  independent finite/interactive substitutions, disable/drain, missing pinned
  binding, changed inputs, corrupt outputs, completion reconciliation, durable
  receipts, commit-boundary process death and incompatible workspace preservation.
- `ruff check d1` passed. `ruff format --check --exclude desktop.py d1` passed
  for 38 files. The untouched `desktop.py` retains its pre-existing format issue.
- Final source proof passed: real CLI/MCP module discovery and inspect parity;
  MCP disable rejects a new export, probe/enable restores admission; receipt and
  project results match CLI. Finite preview frames match export; 120 persistent
  frames and PCM segments match export; export has 192,000 expected audio samples.
  Qt offscreen capture passed and the core exited 0.
- The source mixed proof passed for CJK captions, layered opacity/fades, source
  trims, consecutive clips and audio gain/fades: all 120 frames/PCM segments plus
  eleven random seeks match export. This intermediate source run predates the
  isolated-controller/workspace-marker guard; final package checks repeat native
  behavior with the final code.
- Final package 03 passed the same CLI/MCP module-control and native preview/
  export proof with developer PATH removed and execution outside the source tree.
  Its mixed proof also matched all 120 sequential video/PCM segments and eleven
  random seeks. Four-second audio-clock playback presented 120 frames with zero
  drops/underrun ticks; the core exited 0. The frame-50 capture visibly includes
  the Traditional Chinese caption. This is same-host/offscreen evidence, not a
  clean Windows VM, physical presentation or public-distribution qualification.
- Verification resolved 159 local links; extracted MLT compiler function ASTs
  match the pre-edit compiler; the untouched desktop source and dependency
  versions/hashes remain unchanged. Source and evidence hashes are retained in
  the local verification record.

P01-P04, full P14/E19, UI contribution SDK, arbitrary modules and
the remaining production families require their own later qualification. The
ten-minute reference/seek performance measurements remain the September 23
baseline; this contract slice does not improve or requalify their targets.

### Reproduction and retained evidence

Run from the repository root in its isolated environment, using a new output name
for each proof. The existing fixture manifest is
`.logs/d1/2026-09-20-02-同步素材/manifest.json`.

```powershell
.\.logs\d1-env\Scripts\python.exe -m pytest d1/tests -q -p no:cacheprovider --basetemp=.logs/d1-c/2026-10-07/pytest-workspace-final
.\.logs\d1-env\Scripts\ruff.exe check d1
.\.logs\d1-env\Scripts\ruff.exe format --check --exclude desktop.py d1
.\.logs\d1-env\Scripts\python.exe d1/prove.py --native .logs/d1-native/verified/Shotcut --fixture .logs/d1/2026-09-20-02-同步素材 --output .logs/d1-c/2026-10-07/source-proof-final
.\d1\build.ps1 -Output .logs/d1-c/2026-10-07/package-03 -Work .logs/d1-c/2026-10-07/build-03
.\.logs\d1-env\Scripts\python.exe d1/prove.py --exe .logs/d1-c/2026-10-07/package-03/NagiFlowD1/NagiFlowD1.exe --native .logs/d1-c/2026-10-07/package-03/NagiFlowD1/native/Shotcut --fixture .logs/d1/2026-09-20-02-同步素材 --output .logs/d1-c/2026-10-07/package-proof-final
.\.logs\d1-env\Scripts\python.exe d1/media_proof.py mixed --exe .logs/d1-c/2026-10-07/package-03/NagiFlowD1/NagiFlowD1.exe --native .logs/d1-c/2026-10-07/package-03/NagiFlowD1/native/Shotcut --fixture .logs/d1/2026-09-20-02-同步素材 --output .logs/d1-c/2026-10-07/package-mixed-final
```

Local logs, result manifests, Qt captures and test workspaces remain under ignored
`.logs/d1-c/2026-10-07/`; each native proof retains `evidence.json`. `baseline/`
preserves pre-edit files; `implementation.diff` and `verification.json` identify
this slice's changes/checks separately from pre-existing uncommitted work.
Intermediate packages 01/02 are retained for provenance and are not the final
working package. No commit, push, publication or live-workspace migration occurred.
