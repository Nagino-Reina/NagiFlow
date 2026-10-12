# 07 · Scripts, Narration & Review

Updated: 2026-10-12. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

## Role and data

Scripts are a specialized editor view linked to Assets, clips and scenes. A project may be created from ordinary media with no script or character. Preserve three text forms: source text, spoken text sent to synthesis, and displayed text/subtitles. Pronunciation substitutions must not corrupt code examples or visible terminology.

Document/Segment revisions preserve stable identity, original ranges, language, voice/profile revision, direction and pronunciation rules. Take is an immutable audio candidate with producing attempt and fixed inputs. Candidate comparison, review and current selection are separate operations.

## Authoring and import

Support pasted text and TXT/Markdown initially; machine-readable script/subtitle import/export has explicit schemas. Additional DOCX/EPUB/PDF importers preserve extraction provenance and review uncertain reading order. Audio/video assets may be transcribed by a supported ASR adapter, corrected and mapped to speakers. ASR, alignment, VAD, speaker diarization and singing-vocal separation are distinct capabilities.

Sentence splitting handles punctuation, quotations, abbreviations and paragraphs; preview before commit. Human review units may differ from engine generation chunks. Split/merge retains source mapping and earlier accepted takes. Do not merge distinct speakers/profiles automatically.

Script sentences, synthesis chunks, ASR segments and displayed subtitle cues
retain explicit mappings rather than sharing one interchangeable text/time row.
For example, source/display text may contain "2026" while spoken text uses an
engine-appropriate pronunciation form. Subtitle line breaks can differ from
narration sentence boundaries. Known text can use supported alignment to derive
timing; ASR transcription alone does not establish accurate word-level alignment.

Datasets select fixed audio ranges and corrected text explicitly. A training adapter can export its required format from the shared DatasetVersion rather than maintaining a separate training-only media library.

## Generation and review

Choose representative sample text and a fixed profile before a batch. Generate selected, failed, missing or stale units; show the actual scope and target. Snapshot text/profile/settings on submission. Edits while a job runs do not change its inputs; output attaches to the original revision and may be marked stale.

Allow sentence-level review and regeneration while providing neighboring context
or grouped short passages when the engine supports them. Do not force every
sentence into an isolated inference call. Grouped generation preserves the
mapping to review units and declares the actual regeneration scope; it cannot
silently replace adjacent approved takes.

A/B review includes waveform, adjacent context, actual settings, source/model versions and issue notes (pronunciation, omissions, tone, noise, pauses and consistency). Audition is not approval. ASR/loudness checks produce issues for review, not a claim that the user accepts the voice.

Candidates survive retries and project switching. Replacing a chosen take requires an explicit revision-checked selection. Unsupported provider errors cannot be hidden by Echo/Silent output.

## Editing and synchronization

Trim/gain/fades/pauses are non-destructive recipes. Assemble fixed selected takes and settings; changing a pause does not call TTS. Do not independently normalize every line to identical loudness and destroy intended dynamics.

Changing a sentence creates new text/take choices; selecting a different-length take produces timing impact with keep-slot/trim, ripple or reviewed retime choices. Captions, visual emphasis and animation use semantic anchors and preserve manual overrides. Unadaptable external clips are flagged for re-editing.

Formal exports report missing, stale or unapproved required content. A clearly labeled draft can use a less strict review policy. Preserve previous delivery snapshots.

## Direct operation

### Timed transcript editing

TranscriptRevision stores stable token/speaker IDs, source AssetVersion and
source-time ranges, language and original ASR evidence. Corrections create a
new text revision while retaining timing/evidence; manual correction does not
turn ASR confidence into measured certainty. Project a source token through each
clip's range/time mapping instead of storing one global timeline timestamp.
Reused clips have distinct occurrences. Chinese tokenization is not restricted
to whitespace; sentence/phrase selection can group timed units explicitly.

`transcript.correct` changes annotations/display text. `transcript.edit_media`
proposes mapped cut/reorder operations with affected clips, linked A/V, gaps,
anchors and ripple impact, then applies a revision-checked undoable edit.
`narration.replace` submits/selects a new speech candidate. These are separate
actions: deleting a word in a correction cannot silently delete media or run TTS.
Ambiguous/unmapped ranges require resolution before execution. Imported timed
transcripts support the first slice without assuming every ASR engine is installed.
Contract ownership: NF-27; E12 and AU02.

External clients use scene.inspect, narration.replace, generation.submit, candidate.review, selection.set, composition.patch and export.submit through the common dispatcher. They can retrieve audio/artifact handles and review issues without opening a script editor. Human approval may remain pending; the AI cannot impersonate a user's quality decision.

Legacy Script/ScriptLine IDs map to new revisions. take counters or overwritten prior audio do not reconstruct historical candidates. See [04](04-data-model-and-storage.md) and [21](21-automation-and-production-efficiency.md).
