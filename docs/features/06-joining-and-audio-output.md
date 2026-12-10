# F06 Joining and Audio Output

> Doc ID: NF-F06　Traces to: FR-3.4, FR-3.8, FR-3.11, FR-5.7 ([03 Requirements](../03-requirements.md))

## 1. Purpose

This feature lets the creator turn the reviewed sentences of a section into one audio file that can be delivered as it is: pauses that follow the structure of the text, an even loudness, tags, and a name that sorts in order, with no audio joined by hand outside the tool (Flow 1 steps 9, 11 and 12 of [02 User Flows](../02-user-flows.md)). It also shows which sections have been confirmed and which outputs no longer match their sentences, so that a revision redoes only what changed.

Not part of it: background music under the narration (FR-5.5); the loudness of a video (stage 3 uses the same measurement); a record of what was delivered to whom ([13 Roadmap & Milestones](../13-roadmap.md)); output settings for the submission rules of audiobook retailers ([ADR-0011](../adr/0011-audio-output.md) Follow-ups).

## 2. Behavior

Three rules hold for every part:

- What is heard when a part is played on in the manuscript step is what the joined file holds: the same takes, pauses and volumes. A section is confirmed by listening there, without waiting for a file.
- An output is never replaced. Outputting again adds a file; earlier ones stay with the section (FR-1.4, Flow 1 step 12).
- Whether an output still matches its sentences is worked out and shown; nothing is output again without being asked.

### 2.1 Pauses and volume

Serves the first half of FR-3.4.

| Place | Pause | Set |
|---|---|---|
| Inside a sentence | Silence at the ends of a take is trimmed, and the silences inside it are brought to a length by the punctuation they follow, when the take is recorded | Fixed values ([11](../11-config.md)); a single place is changed through the punctuation of the text sent to the engine |
| After a sentence that ends a clause, such as one ending in a comma | 0.3 s | The manuscript's settings |
| After a sentence | 0.5 s | The same |
| After the last sentence of a paragraph | 0.9 s | The same |
| Before and after a heading | 1.2 s | The same |
| After one sentence in particular | As set on the sentence ("Pause after" in its detail panel, [F05](05-speech-generation-and-review.md) section 2.4) | The sentence |
| Start and end of a file | 0.5 s and 1 s of silence | The manuscript's settings |

- The four values are those a book was produced with in the audition tool. The manuscript's settings show them as four fields under "Pauses"; a change shows at once when a part is played on.
- A sentence's volume is changed with "Volume" in its detail panel, in decibels. The loudness of the whole file is set on output (section 2.4).
- Neither a pause nor a volume needs a new take.

### 2.2 Confirming a section

Serves Flow 1 step 9.

- A section is listened to with "Play on" in the manuscript step (F05 section 2.4).
- "Confirmed" on a part marks it: from the part's menu in the contents, with Shift+P while the list has the focus, or with the tick in the output step. The contents show ✓ beside the count of passed sentences.
- A part can be confirmed while some of its sentences are not passed; the count stays visible. A confirmed part in which a sentence later changes stays confirmed and shows that its output is out of date, since what was confirmed was the section as heard then.

### 2.3 The output step

The step is the tab "Output" of the project, at `/projects/{id}/output`.

```
┌ Output ───────────────────────────────────────────────────────────────────────────────┐
│ m4a · AAC 192 kbit/s · 48 kHz · mono                    [Download all]  [Output 3 ▾] │
│ ──────────────────────────────────────────────────────────────────────────────────── │
│  #   Part                      Sentences   Length   Confirmed   Output                │
│  01  Chapter 1 › Section 1     42 / 42     6:12     ✓           ● −16.0 LUFS    ⭳    │
│  02  Chapter 1 › Section 2     37 / 40     5:48     ✓           ↻ out of date   ⭳    │
│  03  Chapter 2 › Section 1     0 / 55      —        ☐           ○ 12 sentences have  │
│                                                                   no take             │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

| Element | Content | Calls |
|---|---|---|
| Rows | The parts that are output as one file each, in order, with their sequence number; passed sentences of all; the length of the joined audio; the tick of section 2.2; the state of the output | `list_output_parts` |
| Output state | ○ none; ◐ in work with its progress; ● current, with the measured loudness; ↻ out of date: a take, a pause, a volume, a tag or the format changed since; ⚠ failed, with the reason. A part with a sentence that has no take cannot be output; the row says how many and links to the manuscript step with that filter | The same |
| Output n | Creates one task that outputs every part whose output is missing or out of date and that can be output. Its menu: only the highlighted rows; the whole book as one file (section 2.5) | `output_audio` |
| ⭳ and Download all | Downloads the current output of the row; all of them as one ZIP archive | `get_asset_content`; `download_outputs` |
| Format line | The format in use; a click opens the settings | — |

- With nothing highlighted the detail panel holds the output settings: the format, from a list (section 2.4); the tags of the book: title, author, narrator and a cover image chosen from the project's image assets; the pauses of section 2.1.
- With a part highlighted it lists the part's outputs, newest first: when it was made, its format, its measured loudness and true peak, whether a limiter was applied, a play button and a download; and the selected one is the one "Download all" takes. The lower panel plays the highlighted output with its waveform.
- The trial passage of Flow 1 step 5: "Output as a sample" in the menu of highlighted sentences in the manuscript step makes one file of those sentences with the same settings, kept as an asset of the project.

### 2.4 What an output is

Serves the second half of FR-3.4, FR-3.8 and FR-5.7; the method is that of ADR-0011.

1. The selected take of each sentence is read, converted to the output sample rate, given a short fade at both ends, and placed with its volume and the pause after it.
2. The loudness and the true peak of the joined audio are measured. One gain brings it to −16 LUFS. When that gain would put the true peak above −1.5 dBTP, a limiter is applied, and the output says so.
3. FFmpeg encodes the audio and writes the tags in the same run: the part's title as title, the book as album, the author as artist, the narrator as composer, the sequence number with the total, and the cover.
4. The file written is decoded and measured again, and those values are the ones shown. When the true peak of the file exceeds the limit, the gain is lowered by the excess and the file is written once more.
5. The file is recorded as an asset and becomes the selected output of the part. Its name is the sequence number, padded so that names sort, and the title: `02 Chapter 1 - Section 2.m4a`, made safe for Windows by the rules of ADR-0011 decision 7.

Formats on offer: m4a (AAC, 192 kbit/s, 48 kHz), the first; MP3 at 192 kbit/s; FLAC; WAV. Each is one channel unless the settings say two.

FFmpeg is found by the path set in the tool's settings, then on the system's search path. When it is missing the step says so in place of the button, with where to set the path.

### 2.5 The whole book as one file

Serves FR-3.11.

"Whole book as one file" outputs every part in order into one file with a chapter mark at the start of each chapter, titled by the chapter; m4b is its format. The audio of each part is joined and brought to the target loudness as in section 2.4, so that the book and the separate files sound the same. The file is an output of the manuscript and is listed above the rows when there is one. Both kinds of chapter mark that FFmpeg writes into such a file are written, since players differ in which they read.

### 2.6 Where this comes from

Read on 2026-12-10 by a helper through a tool that summarises pages.

| Element | Source |
|---|---|
| Settings beside a list of what is output, with earlier outputs kept and downloadable | [ElevenLabs Studio](https://elevenlabs.io/docs/product-guides/products/studio): export by chapter or project, one file or a ZIP of chapters, a history of exports; the Deliver page of DaVinci Resolve, by a secondary description: settings at the left, the render queue at the right |
| A check of the audio against a loudness target with the result shown | Hindenburg Narrator's [ACX validation](https://hindenburg.uservoice.com/knowledgebase/articles/2023005-acx-recommendations-and-how-narrator-helps-you-m) |
| Pauses by structure, as numbers the user sets | Azure's [`mstts:silence`](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-structure), which sets the silence at sentence boundaries and at commas for a whole text; the values are the audition tool's |
| A short fade at the ends of a clip | [Audacity's manual](https://manual.audacityteam.org/man/fade_and_crossfade.html): short fades avoid clicks at the start of a clip. It gives no length; the length here is provisional until heard |
| Chapter marks | [FFmpeg's formats documentation](https://ffmpeg.org/ffmpeg-formats.html): a metadata file with `[CHAPTER]` sections; by default both Nero chapters and a QuickTime chapter track are written |
| Sample-rate conversion | [python-soxr](https://python-soxr.readthedocs.io/en/stable/soxr.html), LGPL-2.1-or-later, used unmodified as a package ([ADR-0002](../adr/0002-third-party-licensing.md)); its quality `HQ` |

### 2.7 Checks of this design

**Against the needs.**

| Element | Serves |
|---|---|
| Pauses by structure, a pause on a sentence | FR-3.4 acceptance: "Pauses follow the structure unless changed at a place" |
| Playing on equals the file | Flow 1 step 9: "listens to the section joined together" |
| Confirmed | Flow 1 step 9: "marks it as passed"; Flow 1's delivering "with a note of which chapters have been checked" |
| Sentences n of m, and output of unconfirmed parts | Flow 1: "Delivering before everything has been reviewed" |
| Output n, out of date | Flow 1 step 12: "redoes only the parts with a problem and delivers again" |
| Earlier outputs listed | Flow 1 outcome: "earlier deliveries kept" |
| Tags, names, formats | FR-3.4 acceptance; FR-3.8 |
| Measured loudness on the row | FR-5.7 acceptance: "Measured on an output file" |
| Whole book | FR-3.11 |
| Download all | Flow 1 step 11: delivered |

Dropped as serving none: a queue of outputs of its own, since outputs are tasks like any other ([F02](02-tasks-and-system-resources.md)); a preview render before output, since playing on is the preview; controls for the limiter.

**Whether a better design meets the same need.**

- *Output inside the manuscript step*, as a button on each part, would save a tab. It was weighed and kept as a step of its own: delivery is about the whole book at once, which parts are ready and which files are out of date, and that table has no place beside the sentences. Confirming, which is done while listening, is in the manuscript step.
- *Writing the files into a folder the creator names* would save the download. The interface offers no reading or writing by path ([ADR-0032](../adr/0032-how-files-enter-and-leave-the-data-folder.md) decision 10); one archive of every file is one click.
- *Normalising the book as a whole* instead of each section would keep quiet chapters quiet. ADR-0011 decision 4 normalises each section, which is what a listener who plays files one by one needs.

## 3. Edge Cases & Failures

| Scenario | Behavior |
|----------|----------|
| FFmpeg is missing, or fails | Missing: output is refused in place of the button. Failing: the part's subtask fails with the last lines FFmpeg wrote; the other parts go on |
| A sentence of the part has no selected take | The part cannot be output; the row says how many |
| A part's output is in work when a sentence changes | The file is finished and shown as out of date |
| Two parts have the same title | The sequence number keeps the names apart |
| A title holds characters Windows does not allow | They are replaced in the file name; the tag holds the title as it is |
| The limiter had to be applied | The output's details say so with the gain that was reduced; the row shows the measured values |
| The book has more than 255 chapters | The QuickTime chapter track holds all; the Nero list holds the first 255, its limit in FFmpeg |
| The disk is short of room for the files | The task fails with `insufficient_storage` before it writes |
| The cover image asset is removed | Outputs go on without a cover, and the settings say the cover is missing |

## 4. Interface / Contract

- Records: the output fields of `manuscript` and `manuscript_part` in [05](../05-data-model.md) section 12; a part's output is a candidate of its segment, which depends on the segments of its sentences (05 section 5).
- Operations: [06](../06-api.md) section 9.5.
- **What an output is made from.** The hash of a part's inputs covers, for each sentence in order, the content hash of its selected take, the pause after it and its volume; the silence at both ends; the format with its settings; the tags and the cover's hash; the loudness target; and the version of the joining routine.
- Libraries of the backend: soxr for sample-rate conversion, NumPy for joining, and the FFmpeg executable (ADR-0011 decisions 1 and 2).
- Components come from Vuetify; each text is a message of Vue I18n (NFR-9).

## 5. Configuration

- Settings of the tool ([11](../11-config.md) section 4): the path of FFmpeg.
- Fixed values (11 section 3): the lengths of the trimmed ends and of the pauses inside a sentence, the length of the fade, the loudness target and the limit of the true peak.
- With the manuscript: the pauses, the silence at both ends, the format and the tags.

## 6. Acceptance

- [ ] A section is output as one m4a file (AAC, 192 kbit/s, 48 kHz) whose tags hold its title, the book, the author and its number, named by sequence number and title (FR-3.4).
- [ ] The pause after a sentence, a paragraph and a heading in the file equals the manuscript's settings; a pause set on one sentence is the one in the file (FR-3.4).
- [ ] Measured on the file with FFmpeg's `ebur128`, the integrated loudness is −16 LUFS within 0.5 and the true peak does not exceed −1.5 dBTP (FR-5.7).
- [ ] Choosing MP3 produces the section as an MP3 file (FR-3.8).
- [ ] After one sentence of an output section gets another take, only that section shows as out of date, and "Output n" outputs only it; the earlier file is still listed and plays (Flow 1 step 12, FR-1.4).
- [ ] A part is confirmed; the contents and the output step show it after a restart.
- [ ] The whole book is output as one m4b file; a player that reads chapter marks lists the chapters by title (FR-3.11).
- [ ] "Download all" gives one archive with the current file of every part.

## Related

[ADR-0002](../adr/0002-third-party-licensing.md), [ADR-0011](../adr/0011-audio-output.md), [ADR-0025](../adr/0025-shared-structure-of-the-flows.md), [ADR-0032](../adr/0032-how-files-enter-and-leave-the-data-folder.md); [05](../05-data-model.md), [06](../06-api.md), [11](../11-config.md); [F02](02-tasks-and-system-resources.md), [F04](04-manuscript.md), [F05](05-speech-generation-and-review.md).
