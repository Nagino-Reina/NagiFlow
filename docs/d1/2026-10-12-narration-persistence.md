# NF-28 Session 2: narration persistence and commands

Purpose: preserve authored narration, fixed generation inputs, candidates and
explicit selection decisions across writer/transport restart. On 2026-10-12 the
bounded Session 2 acceptance passed on new synthetic workspaces. This does not
establish real own-voice synthesis, UI, timeline replacement, full D1 or release
qualification.

## Baseline and preservation

Read AGENTS/AGENT/README, development handoff, NF-28, Session 1 evidence,
narration v1, NF-05/27, NF-24 and the applicable D1 source/tests. The repository
remains at `c5f413a` with substantial pre-existing uncommitted work, including
legacy prototype removal, target documents and D1. No reset, clean, stash,
migration, commit, push, publication or existing review-workspace access occurred.

Repository-relative evidence root:
`.logs/ai-workspaces/2026-10-12-session-2-183920/`.
`before/`, `before-hashes.json`, `git-status-before.txt`, `git-diff-before.patch`
and `git-staged-before.patch` preserve the starting state. `plan.md` records the
bounded plan. `session-diff.patch`, `preservation.json`, `after-hashes.json` and
`checks.json` locate this session's edits, untouched baseline files and checks.
The Session 1 evidence and earlier review/native/package directories were not
used as writable test data.

## Delivered behavior

The [schema-3 narration writer](../../d1/nagiflow_d1/narration_store.py) extends
the existing lock/transaction/receipt owner with a separate domain module. The
default `Store` remains schema 2; only explicit `core --workspace-schema 3`
creates/opens narration workspaces. Both reject incompatible markers before
opening the DB or lock. Required features are `narration.v1` and
`timeline.occurrences.v1`; unsupported feature sets block opening, and retained
timeline sidecars block plain composition save pending the sidecar compiler.
There is no automatic migration or second DB writer.

Immutable script, segment, scene, profile, bundle, candidate, review and selection
records retain every revision. Current document positions differ from original
segment source positions: moving unchanged text retains its old snapshot; changing
speech creates a next segment/script revision. Original source slices are checked
against retained history. Scene links resolve within the project. Removed segments
and old voice revisions cannot admit new work or replace a current selection.
Project summaries provide bounded recent revision references, selection history
and review decisions with an explicit truncation flag; SQLite retains older data.

The generated [catalogue](../../d1/contracts/narration-operations.json) marks the
script, scene, profile, generation, candidate, review and selection operations
implemented for schema 3. Runtime discovery supplies input/output schemas,
permissions and revision/receipt policy. Narration command protocol, data contract
and media/composition remain version 1. Data shape/semantic acceptance was not
relaxed: JSON arrays use strict models' JSON decoding at core/MCP boundaries.
Only the catalogue's availability flag changed from constant false to boolean.
Media schemas and narration data schemas retain their baseline bytes.

Metadata edits advance project revision; generation checks it without advancing
editable state. Receipts pin effective input, principal, operation and key and
survive reconnect/restart. Replay precedes current-revision/engine admission;
changed input with the same key conflicts. Review authority comes from trusted
host grants, with the authenticated principal retained in the atomic event.
Automated acceptance and request-body actor claims are rejected. Synthetic output
cannot receive approved selection even with an accepted human review. This D1
transport grants its authenticated local OS owner the workspace; remote/project
subgrant provisioning is not claimed.

The [speech registry](../../d1/nagiflow_d1/speech.py) accepts curated exact binding,
environment, manifest, parameter validator and verified ModelBundle components.
It rechecks component bytes, effective settings and reference PCM16 metadata.
Profiles reference managed project audio versions; callers cannot fabricate paths,
bundle components or measurements. The host copies references to hash-checked,
read-only per-attempt staging. Production bootstrap has no qualified speech engine;
synthetic engines require an explicit test registry and retain `test_only` evidence.

The [speech coordinator](../../d1/nagiflow_d1/speech_jobs.py) persists intent, job,
attempt, fingerprint, installation/bundle snapshot and receipt before dispatch.
It commits dispatch ownership before external submission. Exceptions/lost
responses remain unknown; restart changes interrupted attempts to unknown and
looks up that same attempt. Unknown work never invokes submit. Missing installations
remain blocked/unknown; lookup without evidence never proves execution stopped.
Accepted jobs keep their frozen inputs even when editable source/profile changes.
Workers receive asset access/execution control, never SQLite or the store.

Complete collection verifies submission/attempt/input, speech role, WAV type,
owned-directory containment, size/hash, PCM16 decode and actual channels/rate/count.
Partial, corrupt, wrong-identity or escaped output cannot publish. Host collection
evidence is durable before candidate publication. Stable managed audio is verified
again before the SQLite candidate/job/event transaction. Repeated notification
returns the same candidate; conflicting output for an already published attempt
is rejected. An interrupted publication reconciles the retained collection without
another engine execution. Completion never changes selection or project revision.

## Verification observed on 2026-10-12

Environment: existing `.logs/d1-env`, Python 3.12.13 and the locked D1 dependencies.
No dependency, model environment, Qt/QML, MLT adapter or model payload changed.

| Check | Observed result / evidence |
|---|---|
| `python -m pytest d1/tests/test_narration_contracts.py d1/tests/test_narration_writer.py d1/tests/test_narration_transport.py -q --tb=short --basetemp <run>/pytest-focused-05` | Exit 0, 49 passed at that intermediate stage; `focused-05.txt` |
| `python -m pytest d1/tests -q --tb=short --basetemp <run>/pytest-full-staged` | Exit 0, final 94 passed; `full-staged.txt` |
| `ruff check d1` | Exit 0; `lint-final.txt` |
| `ruff format --check --exclude desktop.py d1` | Exit 0, existing desktop exclusion retained; `format-final.txt` |
| `python d1/contracts/generate.py` and byte comparison | Exit 0; reproducible generated files, nine media schemas unchanged, narration data schemas unchanged; `schema-final.txt`, `schema-reproduction.json` |
| Actual CLI/authenticated pipe/MCP stdio | All Session 2 operations and job inspect/wait match results; mutations replay exact receipts; `pytest-full-staged/test_all_session2_operations_c0/transport-evidence.json` |
| Actual schema-3 CLI restart without speech installation | Authored data/candidates/selection survive; accepted generation receipt replays without engine/resubmission; same fixture's `restart-evidence.json` |
| Retained schema-2 executable | New fixture create/reopen returns identical receipt; schema 3 rejected without file changes; `pytest-full-staged/test_matching_schema2_package_0/matching-binary-evidence.json` |
| Preservation/documentation checks | `preservation.json`, `documentation-checks.json`, `session-diff.patch` |

The matching executable is the retained
`.logs/reina-theme/2026-10-07/package-03/NagiFlowD1/NagiFlowD1.exe`; its actual hash
is recorded in binary evidence. It was executed only against newly created
schema-2/schema-3 fixture directories. Existing review workspaces were never opened
or copied into a new writer. This is same-host matching-binary evidence, not a
new package build or clean-machine qualification. The binary test reports a skip
on hosts without this optional retained package; this host's final run passed it.

The [writer tests](../../d1/tests/test_narration_writer.py) additionally cover
exclusive ownership; metadata rollback; receipt replay/key conflicts;
source movement/removal/edit and voice revision changes; unrelated project edits;
staged reference/model byte changes; capability/settings/scope/authority rejection;
two independent pulse/ramp speech engines; restart with a fresh durable-lookup
double after lost submission response; missing lookup evidence without submission;
duplicate/conflicting notifications; interrupted publication; invalid hash,
sample count, path, provider identity, partial and corrupt WAV; stale selection
rejection; retained old selections; unavailable engine inspection; and unsupported
feature/sidecar preservation. Existing contract negative-role/type/rate/size and
media/core/recovery/editor/transport tests also remain passing.

The initial sandbox writer run encountered Windows `Path.resolve(strict=True)`
permission restrictions (one pass, three failures, twelve setup errors). Final
tests use approved local OS access and unique repository-local basetemps.
`writer-02.txt`, `writer-03.txt` and `focused-04.txt` retain early implementation
failures: strict tuple decoding, injected lost-response exception classification,
and a test request's mismatched expected revision. These were corrected by proper
JSON decoding and exact fixture envelopes, not schema weakening. The initial
documentation updater hit the host's cp950 default before making edits; its saved
replacement uses explicit UTF-8. Earlier successful/intermediate suites remain
in `full-06.txt` / `full-final.txt`; the final staged-input suite is authoritative.

## Limits and next boundary

Session 2 stops here. No real model inference, own-voice likeness, creator sample,
human voice/film approval, UI interaction, new package, native render or clean
Windows proof is claimed. Existing Qt/MLT architecture and schema-2 behavior remain
in place. No model download, training, service start/stop or private recording
access occurred. All host-created test/MCP/package-fixture processes exited;
synthetic artifacts and new workspaces remain in the evidence directory.

Next bounded stage is NF-28 Session 3 when authorized. It can consume the installed
public script/scene/profile/candidate/selection commands and project summaries.
Session 4 still requires a qualified engine/API, validated model/runtime and an
explicitly selected creator reference/transcript. Host synthetic lookup tests do
not prove an actual speech service's crash/cancel behavior or physical isolation.

Timeline insertion, occurrence/caption compilation, replacement preview/apply and
timing delivery remain Session 5. Their catalogue entries remain false and are
absent from runtime discovery/MCP. Scene occurrence/caption links, generation
origin occurrences and pronunciation-artifact revisions require retained owning
artifacts before use; this writer rejects missing artifacts rather than accepting
fabricated identities. `job.wait` is an immediate bounded event snapshot, not
long polling; cancel/retry/pause/resume/training are not exposed as successful
operations. There is no live-data migration or schema-2 review-package upgrade.
