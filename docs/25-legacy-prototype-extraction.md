# 25 · Legacy prototype extraction and retirement

Updated: 2026-09-23. The user no longer uses the Vue/FastAPI prototype and
authorized retiring its source after extracting useful information. This record
describes retained behavior and data meaning; it does not certify that the new
desktop editor implements those features.

## Provenance and baseline

- Last committed prototype source: Git `c5f413a` (`backend/` and `web/`). No
  pre-existing working changes were present in either source directory when
  retirement began. Git history is the source-level rollback path.
- Before removal, `backend/tests` passed: **52 tests**. `web` type-check and
  production build passed. These are legacy behavior baselines, not desktop
  acceptance.
- NF-23 maps all 119 earlier FR/NFR requirements to the target documents. The
  original repository documents are separately hash-preserved in the OneDrive
  architecture review. NF-01 through NF-22 remain the target design.
- The D1 experiment is separate. Its source, environment, native runtime and
  proof workspaces are not part of the retired prototype.

## Retained product and data semantics

| Source area at `c5f413a` | Information to carry forward | Target owner / caution |
|---|---|---|
| `models/script.py`, `schemas/script.py`, `services/script_service.py`, `tests/test_scripts.py` | A script has ordered lines with speaker or raw name, text, optional start/end, style, speech rate, reference audio, post-line pause, language, notes, take and confidence. Reorder must name exactly the current line IDs. Empty text/speaker and same-speaker overlap are warnings; start after end is an error. Duplication copies line values with new IDs. | NF-07 and NF-04. Use revisions and immutable candidate media in the new model; old `take` is a counter, not candidate history. Preserve original IDs when migrating a copy. |
| `models/character.py`, `services/character_service.py`, `services/voice_service.py` | Character identity, portrait, persona, language and five 0–100 personality scores; separately stored voice profiles with kind, provider, reference keys, parameters, status and a default selection. A zero-shot reference needs its transcript. | NF-08/NF-19. A voice model record does not prove the model is installed or usable. Do not overwrite approved references or generated output. |
| `services/personality.py`, `tests/test_personality.py` | Five score bands split at 20/40/60/80; 50 is balanced, not absent. Temperature, top-p and speech rate use bounded continuous adjustments. Prompt directives and voice-style tags are explainable outputs. | NF-08/NF-10. This is reference behavior for character features, not a compulsory editor dependency. Revalidate artistic behavior before porting it. |
| `providers/base.py`, `providers/llm/ollama.py`, `providers/tts/voxcpm.py`, `providers/tts/voxcpm_server.py` | Capability flags and typed LLM/TTS requests; streaming Ollama `/api/chat` with token counts; VoxCPM lazy load, zero-shot clip/transcript and WAV output; a separate server adapter. Missing engines report unavailable capability. | NF-06/NF-19. The in-process adapter blocks on model load/generation and was sent to a thread; isolate it as a worker in the new architecture. The server API and actual voice quality still require proof. Echo/silent substitutes never establish production capability. |
| `models/media.py`, `core/workspace.py`, `models/usage.py` | Media storage keys are workspace-relative. Media rows track kind, source and duration; usage rows track provider/model, tokens, audio seconds and correlation. | NF-04/NF-12. Hash and verify actual files when creating AssetVersions. A mutable legacy MediaAsset is not already an approved AssetVersion. Unknown cost remains unknown. |
| `models/conversation.py`, `services/orchestrator.py`, `services/affect.py` | Character dialogue retained messages, relationship affect and prompt context. The P1 orchestrator used a recent-turn window and best-effort TTS. | NF-09/NF-10/NF-11. Keep as optional later character/live behavior; do not make chat, login or FastAPI prerequisites for editing. |
| `jobs/runner.py` | In-memory asyncio job tracking and cancellation was only a skeleton. | NF-04/NF-21. D1 durable jobs supersede it; do not transplant its volatile state machine. |
| `web/src/locales`, Vue pages and components | Traditional Chinese/English terminology and flows for scripts, characters, voice and status. | NF-07/NF-08/NF-13. Reuse wording selectively in Qt; the old chat-first navigation and login gate are superseded. |

## Legacy data boundary

The ignored `backend/workspace/` held a SQLite database and media files; the
ignored `web/workspace/` held a SQLite database at retirement. Their contents,
along with local `.env` files, are **not source code** and must remain untouched.
Do not log secrets or media. The source removal does not run a migration, open a
live workspace with the D1 writer, or claim imported user data.

If legacy data is later needed, work from a copy. Inventory tables, row counts,
IDs, relative storage keys and hashes; map Script/ScriptLine, MediaAsset, voice
profiles and character relationships as specified in NF-04/NF-22. Preserve
missing-file and unknown-approval states honestly. Verify a representative
playback and restore the matching old binary **with the original data snapshot**
for rollback. The old source can be recovered from `c5f413a` without retaining
the Vue/FastAPI application in the current tree.

## Retirement boundary

Removed 169 versioned files under `backend/` and `web/`, including FastAPI
routes, Vue source, old migrations, dependencies and tests. Removed generated
backend/frontend environments, bundles and caches. Preserved eight ignored
workspace/media/settings files; their SHA-256 values were unchanged after
retirement, with the local manifest under ignored `.logs/`. D1 setup now selects
Python 3.12 independently of `backend/.venv`. Agent guidance and the README no
longer launch the retired app. After removal, all 13 D1 tests and Ruff check
passed, the source end-to-end proof passed, and 130 local links across 35 Markdown
files resolved. These checks do not claim D1 acceptance.

A future HTTP integration is a fresh adapter to the shared command dispatcher,
not restoration of the old FastAPI service.
