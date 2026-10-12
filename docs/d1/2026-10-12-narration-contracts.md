# NF-28 Session 1: narration contracts and engine preflight

Purpose: establish a provider-independent own-voice narration boundary before
implementing persistence, UI or an actual speech engine. On 2026-10-12 this session
completed the bounded Session 1 contract/preflight acceptance. It does not pass
P05/P14/E19, full D1 or user voice/film-quality acceptance.

## Scope and baseline

Read root AGENTS/AGENT/README, handoff, NF-28, NF-07/13/18/19/20/22/24/27 and
NF-05; inspected existing media contracts/generator/tests, core revision/marker
handling and the NF-25 legacy VoxCPM source at Git `c5f413a`.
The repository remains at that HEAD with substantial existing uncommitted work,
including legacy source removal, target specifications and the D1 proof.
No reset, clean, stash, commit, push, publication or live-data migration occurred.

Evidence root (repository-relative):
`.logs/ai-workspaces/2026-10-12-session-1-174902/`.
`before-hashes.json`, `before/`, `git-status-before.txt`,
`git-diff-before.patch` and `git-staged-before.patch` retain the starting state.
The final `preservation.json`, `session-diff.patch` and `after-hashes.json`
locate this session's own changes and preserved pre-existing files.

## Delivered contracts

The [narration v1 contract](../../d1/contracts/narration-v1.md) owns the detailed
data, authority, revision, sample rounding, lifecycle and replacement rules.
[Models](../../d1/nagiflow_d1/contracts/narration.py),
[ports](../../d1/nagiflow_d1/contracts/narration_ports.py) and
[host checks](../../d1/nagiflow_d1/contracts/narration_validation.py) implement
strict shape/semantic validation without Qt, FastAPI, tensor packages or SQL.
The [generated catalogue](../../d1/contracts/narration-operations.json) supplies
typed inputs/outputs, permissions, effects and revision policies. Its operations
are not registered in production; every descriptor says `implemented: false`.

Script/segment source history and current document mappings are separate,
preserving unrelated segment revisions during local edits. Voice inputs pin
reference versions/ranges/transcript/consent, model bundle, binding/environment
and parameter-schema revision. Candidate publication, human review, logical
selection and timeline adoption remain separate. Late results retain old inputs
and cannot overwrite a newer selection. Stable occurrence/caption IDs replace
cross-workspace list indices; an atomic sidecar compiles to existing media v1.
Replacement plans pin old occurrence and current logical selection independently,
measure duration from samples, expire and recheck source/plan/conflict/review state.

Reserve workspace schema 3 and required features `narration.v1` /
`timeline.occurrences.v1` for Session 2. No current marker/schema/DB changes were
made. A synthetic marker-3 test proves the current schema-2 writer rejects it
before creating a lock/opening the opaque DB fixture. Actual schema-3 persistence
and matching-package compatibility remain future gates.

## Verification observed on 2026-10-12

Environment: isolated `.logs/d1-env`, Python 3.12.13, Pydantic 2.13.5 and existing
locked test/schema tools. No dependency/lock file was changed.

| Command/check | Observed result / evidence |
|---|---|
| `.logs/d1-env/Scripts/python.exe d1/contracts/generate.py` | Exit 0; nine media and 38 narration schemas generated; media bytes match baseline; `schema-generate-final.txt` |
| `python -m pytest d1/tests/test_narration_contracts.py -q --tb=short --basetemp <evidence>/pytest-focused-03` | Exit 0; 31 passed; `focused-03.txt` |
| `python -m pytest d1/tests -q --tb=short --basetemp <evidence>/pytest-full-scene-final` | Exit 0; 67 passed, including existing core/media/recovery/CLI-pipe tests; `full-suite-scene-final.txt` |
| `.logs/d1-env/Scripts/ruff.exe check d1` | Exit 0; `lint-scene-final.txt` |
| `.logs/d1-env/Scripts/ruff.exe format --check --exclude desktop.py d1` | Exit 0; 47 files formatted; pre-existing desktop exclusion retained, no new exclusions; `format-scene-final.txt` |
| Schema/fixture conformance within the suite | Generated schema/model/catalogue equality; Draft 2020-12 schema checks and positive fixture validation; strict positive/negative semantic cases |
| Repeated generation | Exit 0; all schema/catalogue bytes identical across regeneration; `schema-reproduction.json` |
| Scoped preservation/link/diff checks | `preservation.json` and `documentation-checks.json`; all changed local links resolved, unchanged baseline files/media schemas preserved |

The [tests](../../d1/tests/test_narration_contracts.py) and
[independent doubles](../../d1/tests/narration_fixtures.py) cover immediate and
deferred synthetic WAV execution through one consumer; lost-response attempt
lookup; unknown attempts without resubmission; repeated collection; missing
reference; wrong role/type/hash/rate/count/byte size; corrupt/truncated/partial
or outside-directory output; source/profile/binding/schema conflicts; late-result
retention; distinct reused occurrences; expired/stale replacement plans; manual
override conflict; keep-slot/resize/ripple and integer rounding; no automated
human approval or fixture production acceptance; import boundaries and old-writer
refusal. These are port/conformance checks, not narration CLI/MCP runtime parity.

Initial default pytest temp allocation failed under the Windows sandbox (7 passed,
16 setup errors). A fresh repository-local basetemp fixed focused testing.
The first full sandbox run retained 22 failures, 45 passes and three errors:
Windows path/named-pipe restrictions plus an existing assertion expecting only
media schemas at the schema directory root. Narration schemas were moved into
their own generated family subdirectory, preserving the existing assertion.
The log-print wrapper also encountered cp950 encoding; the final wrapper uses
UTF-8. `full-suite-01.txt` and `initial-checks.json` retain these failures.
The final complete suite ran with approved local OS access and a new basetemp,
passing without changing existing core/media tests. `checks.json` records exact
commands and exit codes. No QML, native render, package or real model proof was
needed for this contract-only change or claimed as rerun.

## Read-only engine preflight

`engine-inventory.json` records inspected paths, cached-model revision/file sizes,
package metadata, configured GPT-SoVITS weight presence and hashes of inspected
non-private source/config/model README. Only known TTS configuration keys were
whitelisted; no key values were present. Legacy defaults are source evidence,
not current runtime configuration. No credentials or private audio were printed
or opened. Model payloads were not loaded or executed.

| Path | Observed availability / compatibility | Required before real acceptance |
|---|---|---|
| VoxCPM2 | HF cache snapshot `bffb3df5a29440629464e5e839f4d214c8714c3d` has model/config/tokenizer/audio-VAE files; neither D1 nor inspected system/known engine environments contains a VoxCPM distribution | Qualified isolated VoxCPM/PyTorch/audio environment or verified local API; validated complete model bundle/hash/dependencies; selected own-voice sample/transcript |
| GPT-SoVITS | Existing source, runtime interpreter and configured weight files; metadata shows Torch 2.0.0+cu118, SoundFile 0.12.1, FastAPI 0.112.1; local `api_v2.py` declares `/tts` and required reference path | Verify actual runtime/API/model combination and scoped input access; determine durable attempt lookup/cancel semantics; selected own-voice sample/transcript |
| RVC | Existing source/venv; Torch 2.0.1+cu117 and audio packages; inspected API handles device/config/start/stop conversion, rather than reference-conditioned text synthesis | Separate conversion adapter/input audio route; not interchangeable with this TTS capability |

Existing GPT/RVC environments retain earlier PyTorch/CUDA package versions and
have not been qualified for VoxCPM. GPU/driver/VRAM compatibility, dynamic model
loading and complete model-cache integrity remain untested. File presence/size
and package metadata are preflight evidence, not successful inference.

Initial sandbox TCP access returned PermissionError. Approved read-only loopback
probes at 127.0.0.1 ports 9880, 9872, 9874, 6242 and 7865 all timed out;
`local-service-probe.json` records results. Health/OpenAPI GETs were conditional on
TCP reachability and therefore none ran. A timeout establishes no usable API
through this probe, **not** proof that all services are absent. Port 9880 is also
GPT-SoVITS's documented local default; it cannot identify a VoxCPM server by itself.
No broad port scan, service start/stop, generation POST, model download, training
or engine environment modification occurred.

The official [VoxCPM usage guide](https://voxcpm.readthedocs.io/en/latest/usage_guide.html)
distinguishes reference-only cloning from transcript-paired continuation.
This bounded contract chooses explicitly selected reference + corrected transcript;
the choice does not restrict all future engine modes. The official
[quick start](https://voxcpm.readthedocs.io/en/latest/quickstart.html) supplies runtime
setup guidance; installed compatibility still needs proof. These sources were
checked on 2026-10-12. The retired server adapter's `/v1/audio/speech` assumption
is unverified and cannot be reused as an observed current API.

No qualified callable own-voice path was established. Prefer the existing VoxCPM2
cache as the future candidate if a compatible isolated runtime/local API is
qualified; retain GPT-SoVITS as a distinct installed candidate. Do not install or
load either in core/GUI, and do not substitute synthetic output as real success.
No unresolved product decision blocks Session 2's provider-independent writer.

## Next bounded task and lifecycle

Session 1 stops here. Session 2 should implement new schema-3 workspaces, the
catalogue's single-writer handlers, immutable script/profile/candidate/selection
records, intent/attempt/receipt publication and actual CLI/MCP parity using new
fixture workspaces. It must prove durable idempotency, duplicate notification,
lost response/restart reconciliation and retained matching schema-2 data before
moving to UI or real speech. Keep current review packages/workspaces untouched.

Real own-voice generation additionally requires qualified service/environment,
model provenance and explicitly selected creator sample/transcript; none is
pretended complete. No human voice-quality acceptance was obtained. Test-created
cores exit through suite teardown; no engine/service/UI/review instance was
started by this session. Synthetic fixtures and evidence remain in its new
ignored run directory; existing review instances retain their own lifecycle.
