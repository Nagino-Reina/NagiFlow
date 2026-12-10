# F05 Speech Generation and Review

> Doc ID: NF-F05　Traces to: FR-3.1, FR-3.2, FR-3.3, FR-1.4, FR-1.6 ([03 Requirements](../03-requirements.md))

## 1. Purpose

This feature lets the creator turn every sentence of a manuscript into speech in a chosen voice and get each one right with the least listening and the fewest clicks: set the voice once for the book, generate in bulk, then listen through, correct what is wrong in one sentence without touching the others, and apply a reading decided for the whole book (Flow 1 steps 5 to 8 of [02 User Flows](../02-user-flows.md)). It works on the screen of [F04 Manuscript](04-manuscript.md), on the same rows.

Not part of it: pauses between sentences, volume, joining and confirming a section, and output ([13 Roadmap & Milestones](../13-roadmap.md), subsystem 7; the fields for pause and volume are shown here because they belong to the sentence); fine-tuning a voice model and preparing recordings (FR-3.6, FR-3.7); checking a take against its text by speech recognition (FR-3.5); the scheduling of the generation ([F02](02-tasks-and-system-resources.md)).

## 2. Behavior

Four rules hold for every part:

- Listening is done from the keyboard, with the hands in one place.
- A take is never replaced. Generating again adds a take; the creator chooses which one counts (FR-1.4).
- Whether a sentence needs generating is worked out from what it would be generated from, and shown; nothing is regenerated without being asked ([ADR-0012](../adr/0012-recording-preparation-and-speech-recognition.md) decision 6).
- A setting is made once at the widest place it holds: for the book, then for the sentences that differ.

### 2.1 What the rows show

F05 adds to each row of F04 a state at its left and signs at its right.

```
│ Chapter 1 › Section 2          [All ▾]              [▶ Play on]  [Generate 37] │
│ ──────────────────────────────────────────────────────────────────────────── │
│  ✓ 12  ¶  Section 2                                              title        │
│  ● 13  ¶  It was a long road, and nobody had walked it since the autumn.      │
│  ↻ 14     "Are you sure?" she asked.                              Anna  ⚑     │
│  ○ 15  ¶  He was not sure.                                                     │
│  ⚠ 16     A sentence whose take failed a check.                    ⚐ Problem  │
```

| State | Meaning |
|---|---|
| ○ | No take |
| ◐ | Waiting or generating, with the progress of its task |
| ● | Has a take made from the sentence as it stands |
| ↻ | Needs generating again: its text, readings or voice changed since the selected take was made |
| ⚠ | The selected take failed a check, or the last generation failed; the tooltip gives the reason |
| ✓ | Passed by the creator |

Signs at the right: the name of the voice where it is not the book's; a mark with its name; ⚑ and ✎ of F04. The contents show for each part how many of its sentences are passed of all, and a part where every sentence is passed shows ✓.

The filter gains: without a take, needs generating again, failed a check, marked, not passed, may be read wrongly (section 2.6).

### 2.2 Setting the voice for the book

Serves FR-3.1 and Flow 1 step 5.

A **voice** is what a sentence is spoken with: a name, a voice model, a reference recording with its transcript, a language, a speed, and the further parameters the module offers. The creator makes a voice once and uses it for many sentences; changing a voice changes every sentence that uses it, which then show ↻.

- With nothing highlighted, the detail panel shows the settings of the manuscript ([07](../07-uiux.md) section 4): the voice for body text, the voice for headings, the list of voices, and the reading rules (section 2.5).
- "New voice…" opens the voice in the panel: the name; the model, chosen from the model assets whose format an installed module loads ([ADR-0026](../adr/0026-choosing-the-module-for-a-step.md)); the reference recording, chosen from the audio assets, with a play button and its transcript; the speed; and under "More", the module's own parameters as a form made from its schema (07 section 9). A parameter the chosen module does not support, such as speed, is disabled with the reason.
- A manuscript's first voice becomes its voice for body text and for headings. The heading voice is usually a copy with a slower speed; "Duplicate" on a voice makes one.
- "Try" on a voice generates the highlighted sentence, or the first sentence of the part shown when none is highlighted, as a take of that sentence with this voice, and plays it. Trying several voices on one sentence and comparing the takes is how a voice is chosen.
- A sentence, or several highlighted ones, is given another voice or another speed in the detail panel; the row then shows the voice's name.

### 2.3 Generating

- **Generate n**, above the rows, creates one task that generates a take for each sentence of the part shown that has none or shows ↻; n is their number, and with none the button reads "Generate" and is disabled. Its menu offers the same for the chapter and for the whole manuscript.
- **Ctrl+Enter** generates one more take of each highlighted sentence, whatever its state: this is how the creator draws again. Each new take has a new seed; the settings of every take are kept with it (FR-1.2).
- The task appears in the status bar and the task overview (F02). Rows change to ◐ and then to their new state as their takes arrive; a new take of a sentence that had none is selected at once, and a new take of a sentence that had one is selected too, the earlier ones staying in its list.
- Generation that cannot start says why in place of the button: no voice yet ("Set a voice"), the model's format has no installed module, the module is not installed or lacks a setting, each with the link that resolves it ([F03](03-modules.md)).

### 2.4 Listening and correcting

Serves FR-3.2 and Flow 1 step 7. With the list focused:

| Key | Action |
|---|---|
| Space | Plays the selected take of the highlighted sentence, or stops |
| Shift+Space, or "Play on" | Plays on from the highlighted sentence through the part, with the pauses between sentences, the highlight following; any key or click stops at the current sentence |
| ↑ ↓ | The sentence before or after |
| ← → | The take before or after, of the highlighted sentence, played at once; the take reached is the selected one |
| Ctrl+Enter | One more take (section 2.3) |
| F2 | Edits the text (F04) |
| P | Marks the sentence as passed and moves to the next; again removes it |
| M | Puts the mark used last on the sentence, or removes it; Shift+M opens the marks to choose |

The single-letter keys act only while the list has the focus and never while a text is edited or composed with an input method.

The **lower panel** holds the player: the waveform of the selected take of the highlighted sentence, the position, and the time. A click in the waveform plays from there. A stretch dragged in the waveform can be given a mark with a note, which stays with the sentence and shows as a coloured stretch on later takes too, since it says what to listen for ([ADR-0013](../adr/0013-waveform-and-playback.md) decisions 5 and 6: one waveform, in this place).

The **detail panel** of one sentence, from top to bottom:

| Part | Content | Calls |
|---|---|---|
| Takes | Each take with a play button, when it was made, its length, and a warning sign with the reason if it failed a check. The selected one is marked; a click selects. A take's menu shows its settings and offers "Use these settings again" | `list_candidates`, `select_candidate` |
| Text sent to the engine | Shown when it differs from the sentence; "Change what is read" opens it. This is where a homophone replaces a character the engine reads wrongly, or the right character replaces a typo; the sentence's own text and anything made from it, such as subtitles, stay as they are | `update_manuscript_sentence` |
| Readings | The sentence with the reading above each character that has more than one reading or that a rule or the creator has set; a click on a character offers its readings and a field to type one (section 2.5) | `set_sentence_readings` |
| Voice, speed | The book's unless set here | `update_manuscript_sentence` |
| Pause after, volume | Set here, applied when the part is joined (subsystem 7); changing them does not need a new take | The same |
| Marks and note | The marks on the sentence and a note | `set_segment_marks` |
| Source | F04 | — |

With several sentences highlighted the panel shows what they share and sets voice, speed, pause, volume and marks for all, as [F01](01-projects-and-assets.md) section 2.4 does for assets.

- **Marks** are the creator's own: a name and a colour, made where they are used. The manuscript starts with one, "Problem". A mark says that a sentence needs attention; an AI assistant can be asked to redo every sentence with a given mark (Flow 1).
- **Passed** belongs to the sentence and stays when another sentence is redone (FR-3.2). A sentence that is passed and then changes shows ↻ and is no longer counted as passed until it is passed again.
- **A second choice.** A take can be starred as well as selected; starred takes are kept as the ranking of FR-1.6 and listed first.

### 2.5 Readings

Serves the reading part of FR-3.2, and FR-3.3.

- A reading is shown and typed in Zhuyin or in Hanyu Pinyin with a tone number; a switch in the manuscript's settings chooses which, and both are accepted in any field ([ADR-0010](../adr/0010-speech-synthesis-engines.md) decision 4).
- **For one sentence**: a click on a character in the Readings line lists the readings that character can have, the one common in Taiwan first where it is known, and takes a typed one. The reading set is shown in the accent colour.
- **For the whole book**: "Add a rule…" in the manuscript's settings, or "Always read it this way…" from a character's readings in a sentence, makes a rule: the word or phrase it applies to, and either the reading of one of its characters or other text to send to the engine in its place. Before it is saved the dialog says how many sentences contain the phrase, and afterwards those sentences show ↻; "Generate again (n)" on the rule regenerates exactly them (FR-3.3). Sentences without the phrase are untouched.
- A rule of the second kind, other text in place of a phrase, is the book-wide form of "Change what is read".
- A reading set on a sentence wins over a rule, and a longer phrase over a shorter one.
- Where the chosen module cannot take readings, the Readings line says so and offers "Change what is read" instead.

### 2.6 Sentences that may go wrong

Serves Flow 1 step 6, which deals first with the sentences likely to be read wrongly.

Before generation the tool lists, under the filter "may be read wrongly", the sentences that match one of its rules (ADR-0012 decision 8), each with the reason on the row's tooltip: digits, Latin letters, a symbol that is read differently by context, a sentence longer than the limit, a character with several readings for which no rule or reading is set. The list is advice: generation does not wait for it.

After generation each take is checked by measurement (ADR-0012 decision 7): silence, a level too low, and a length out of proportion to its text compared with the other takes of the same run. A take that fails shows ⚠ with the reason and is listed under "failed a check". The tool does not generate again by itself.

### 2.7 Where this comes from

Read on 2026-12-10 by helpers through a tool that summarises pages.

| Element | Source |
|---|---|
| Takes kept per unit of text, with an earlier one restored by choosing it | [ElevenLabs Studio](https://elevenlabs.io/docs/product-guides/products/studio): a generation history for each paragraph; [Descript](https://help.descript.com/script-editing/fix-take): Play, Keep, Retry and Revert after regenerating |
| Play this line, the line before and after, on single keys and arrows | Aegisub, [`default_hotkey.json`](https://raw.githubusercontent.com/TypesettingTools/Aegisub/master/src/libresrc/default_hotkey.json): Space plays the selection, further keys move to the next and previous line; [Subtitle Edit](https://subtitleedit.github.io/subtitleedit/reference/keyboard-shortcuts.html): Space for play and pause, Alt+↓ and Alt+↑ for the next and previous line |
| Ctrl+Enter generates | [Invoke](https://invoke.ai/), as [ADR-0033](../adr/0033-a-project-has-no-kind-of-work.md) cites |
| Single-letter keys only while the list has the focus | [WCAG 2.1.4](https://www.w3.org/WAI/WCAG22/Understanding/character-key-shortcuts.html) |
| A rule is either a reading of the phrase or other text spoken in its place | The Pronunciation Lexicon Specification as ElevenLabs and Azure use it: [ElevenLabs](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices) (alias and phoneme rules), [Azure](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-pronunciation) (alias and phoneme in a lexicon), [SSML 1.1](https://www.w3.org/TR/speech-synthesis11/) (`sub` and `phoneme`) |
| Text changed by a rule is marked as needing generation | ElevenLabs, [creating a pronunciation dictionary](https://elevenlabs.io/docs/api-reference/studio/create-pronunciation-dictionaries.md): `invalidate_affected_text` marks the affected text of a project for reconverting |
| A voice changed for many paragraphs at once, with the number affected shown first | [ElevenLabs Studio](https://elevenlabs.io/docs/help-center/product/studio/studio/how-can-i-change-the-voice-and-settings-across-multiple-paragraphs-in-studio) |
| A list of words likely to be read wrongly, before recording | [Pozotron Script Prep](https://support.pozotron.com/helpcenter/introduction-to-script-prep-features) |
| The marks, the pause after a sentence, the volume of a sentence, takes that are never overwritten | The web audition tool in `tools/`, with which a book was produced ([handoff](../development-handoff.md)): these are the parts of it that the production used throughout |

Not found: a speech tool that lists before generation the sentences likely to go wrong, or one that shows how far the review of a chapter has come; both are this tool's own, from Flow 1.

### 2.8 Checks of this design

**Against the needs.**

| Element | Serves |
|---|---|
| Voices, the book's two defaults, a voice on a sentence | FR-3.1 acceptance: "Within one book, two sentences can use different voice models and different reference recordings"; a sentence without its own uses the defaults of the book |
| Try | Flow 1 step 5: "Reads a short passage as a trial and fixes the default voice" |
| Generate n | Flow 1 step 6 |
| Takes, selecting, Ctrl+Enter | FR-3.2: "several takes per sentence with one selected"; FR-1.4 acceptance: the earlier output "can still be opened and selected" |
| Text sent to the engine | FR-3.2: "the text sent to the engine changed" |
| Readings on a sentence | FR-3.2: "the reading of a character changed" |
| Rules, the count, "Generate again (n)" | FR-3.3 acceptance: the tool "lists the sentences whose reading is affected and generates only those again" |
| Marks and notes, stretches in the waveform | FR-3.2: "markers and notes added" |
| Passed, and the counts in the contents | FR-3.2 acceptance: "Other sentences that have passed keep their audio and their state"; Flow 1: delivering "with a note of which chapters have been checked" |
| ↻ | [ADR-0025](../adr/0025-shared-structure-of-the-flows.md) decision 6 |
| The filters | Flow 1 steps 6 and 7; handing marked sentences to an assistant |
| The star | FR-1.6 |

Dropped as serving none: a waveform on every row (ADR-0013 decision 6); a button on every row for each action, since the keys and the panel cover them and the row stays readable; an emotion setting, which neither the requirements nor the protocol have.

**Whether a better design meets the same need.**

- *Keep or revert as a question after each regeneration*, as Descript asks, was weighed against selecting the new take at once. A new take is nearly always wanted, since it was just asked for, and ← returns to the earlier one in one key; no question is asked.
- *Setting the voice on every sentence* against *voices as named things*: with voices, a dialogue voice is made once and applied to its lines, and a change to it marks its sentences by itself.
- *A dialog for readings* against *the line in the panel*: the line shows what will be read for the whole sentence at a glance, so a wrong reading is seen before it is heard.
- *Playing on move*, where moving to a sentence plays it, would save a key per sentence. It is left out at first because moving is also done to edit; it is a candidate once use shows the proportion.

## 3. Edge Cases & Failures

| Scenario | Behavior |
|----------|----------|
| A sentence's generation fails | The row shows ⚠ with the module's reason; the task goes on with the other sentences (F02) |
| The reference recording is shorter or longer than the module accepts | The voice shows the reason when it is saved, and generation with it is refused in place of the button |
| A voice's model or reference asset is removed | Sentences using it cannot be generated; the voice names what is missing. Their existing takes stay |
| A voice is changed while its sentences are being generated | Takes already made keep the settings they were made with and show ↻ |
| The text of a sentence is changed while its take is being generated | The take arrives and the row shows ↻ |
| A sentence with takes is split or joined (F04) | The new sentences have no take. The old takes remain assets of the project, listed in the asset panel |
| A reading is typed that is not a syllable | It is refused under the field |
| A rule's phrase overlaps another's | The longer phrase applies; the dialog shows the rules that already cover the phrase |
| The module chosen for a voice changes version | The sentences show ↻, since the module is part of what a take is made from; the creator decides whether to regenerate |
| The same seed gives another file | Generating again promises the same settings, not the same bytes ([15](../15-module-protocol.md) section 5) |
| Audio cannot be played because the browser has not yet allowed sound | The first key that plays is a user action, which allows it; if a play was asked by other means, the player says to press Space |
| A part of several thousand sentences is played on | Audio is decoded a few sentences ahead and released behind (ADR-0013 decision 2) |

## 4. Interface / Contract

- Records: `speech_voice`, `reading_rule`, `sentence_reading`, `mark_kind`, `audio_peaks` and the speech fields of `manuscript` and `manuscript_sentence` in [05](../05-data-model.md) section 12; `segment`, `candidate`, `selection`, `review`, `segment_mark`, `generation` of its core.
- Operations: [06](../06-api.md) section 9.4.
- The module function is `speech_synthesis` ([15](../15-module-protocol.md) section 11.1). The step reads from the module's declaration which common parameters it supports.

**What a take is made from** (ADR-0025 decision 6). The hash of a sentence's inputs covers: the text sent to the engine; the readings in force, after rules and the sentence's own; the voice's model, reference recording and its transcript, language and speed, with the sentence's own speed in place of the voice's where set; the module's name and version; the module's further parameters; and the version of the routine that trims a take and evens the pauses inside it when it is recorded ([F06](06-joining-and-audio-output.md) section 2.1). It does not cover the seed, so that drawing again does not make a sentence look changed, nor the pause and the volume, which are applied when the part is joined.

**Readings as stored.** Hanyu Pinyin in ASCII with the tone as a digit from 1 to 5, 5 being the neutral tone, and `v` for ü: `hao3`, `lv4`, `de5`. Positions count characters of the text sent to the engine; a module converts positions and spelling to what its engine takes (ADR-0010 decision 4). Zhuyin is shown and read by converting with pypinyin, the library the audition tool used. Suggested readings of a character come from pypinyin's data, with the reading that Unihan's `kMandarin` gives for Traditional Chinese of Taiwan placed first ([UAX #38](https://www.unicode.org/reports/tr38/)); that data gives one preferred reading per character and is a hint, not a dictionary.

**Audio for review** is the take's own file, sent whole with a response marked as unchanging (ADR-0013 decision 3); the browser decodes it at the sample rate of its audio context, so review hears a resampled sound and output never uses it.

**Waveform peaks** are computed when a take is recorded: 100 points a second, each the lowest and highest sample of its stretch as signed 8-bit values, for the first channel. The interface gives them to wavesurfer.js as numbers between −1 and 1 with the length of the audio.

- Components: Vuetify's as in F04; wavesurfer.js with its regions plugin in the lower panel (ADR-0013 decision 5); Vuetify's `useHotkey` for the keys, which leaves keys alone while a field has the focus or text is being composed.
- Each text is a message of Vue I18n (NFR-9).

## 5. Configuration

Fixed values in [11](../11-config.md) section 3: the limits of the checks after generation, the sentence length of the check before it, and how many sentences are decoded ahead when playing on. The switch between Zhuyin and pinyin is kept with the manuscript.

## 6. Acceptance

- [ ] A voice is made from a model asset and a reference recording, tried on a sentence, and set for the book; a second voice is given to one sentence, and both sentences are generated with their own (FR-3.1).
- [ ] "Generate n" generates the sentences of a part without a take; the rows show their progress and then their takes, without reloading (FR-3.1, FR-7.2).
- [ ] Ctrl+Enter adds a take; ← and → move between takes; every take stays listed and playable after the tool is restarted (FR-3.2, FR-1.4).
- [ ] After a reading of one character is set on a sentence, only that sentence shows ↻ (FR-3.2).
- [ ] After the text sent to the engine is changed, the sentence's own text is unchanged and the sentence shows ↻ (FR-3.2).
- [ ] A rule for a word shows how many sentences contain it; "Generate again (n)" regenerates exactly those, and the takes, marks and passed states of the others are as before (FR-3.3).
- [ ] A sentence is passed with P; after another sentence is regenerated it is still passed; after its own text changes it is not (FR-3.2).
- [ ] A mark and a note are put on a sentence and on a stretch of its waveform, and are still there after a restart; the filter lists marked sentences (FR-3.2).
- [ ] A take that is silent is flagged with the reason and nothing is regenerated by itself (ADR-0012).
- [ ] A part is listened through with Shift+Space and Space alone, with no click.
- [ ] A take is starred, and the star is still there after a restart (FR-1.6).

## Related

[ADR-0010](../adr/0010-speech-synthesis-engines.md), [ADR-0012](../adr/0012-recording-preparation-and-speech-recognition.md), [ADR-0013](../adr/0013-waveform-and-playback.md), [ADR-0025](../adr/0025-shared-structure-of-the-flows.md), [ADR-0026](../adr/0026-choosing-the-module-for-a-step.md); [05](../05-data-model.md), [06](../06-api.md), [07](../07-uiux.md), [15](../15-module-protocol.md); [F02](02-tasks-and-system-resources.md), [F03](03-modules.md), [F04](04-manuscript.md).
