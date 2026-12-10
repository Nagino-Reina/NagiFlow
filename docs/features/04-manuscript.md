# F04 Manuscript

> Doc ID: NF-F04　Traces to: FR-2.1, FR-2.5 ([03 Requirements](../03-requirements.md))

## 1. Purpose

This feature lets the creator turn the files of a book into sentences that can be read aloud one by one, without losing the book: several files become one manuscript in a given order, divided into chapters, sections, paragraphs and sentences, each sentence traceable to its place in the original (Flow 1 step 4 of [02 User Flows](../02-user-flows.md)). It also sets up the screen on which every later step of the audiobook works, because the sentence is what the creator acts on from importing to confirming a section.

Not part of it: speech, readings, voices and review of a sentence, which [F05 Speech Generation and Review](05-speech-generation-and-review.md) adds to the same screen; joining and output; a manuscript made from a recording (FR-2.4) and the doc format (FR-2.3), which come later ([13 Roadmap & Milestones](../13-roadmap.md)); scanned PDF files ([ADR-0009](../adr/0009-manuscript-import.md) decision 4).

## 2. Behavior

Three rules hold for every part:

- The imported text is never changed by the tool. What the creator changes is marked as changed and can be compared with the original.
- The screen shows the book the way a reader meets it: chapters and sections to move by, sentences in order.
- Structure is corrected where it is seen: a wrong cut is fixed on the sentence, a missed heading on the row that is the heading.

### 2.1 The step and its screen

The step is the tab "Manuscript" of a project, at `/projects/{id}/manuscript`. It holds the text and, with F05, its speech. One step holds both because Flow 1 steps 4 to 9 all act on the same thing, the sentence: correcting a text while listening must not mean changing screens.

```
┌ Manuscript ────────────────────────────────────────────────────────────────────────┐
│ Contents            │ Chapter 1 › Section 2                   [All ▾]   [Import…] │
│ ▾ Chapter 1         │ ───────────────────────────────────────────────────────── │
│     Section 1       │  12  ¶  Section 2                                   title │
│   ▸ Section 2       │  13  ¶  It was a long road, and nobody had walked it       │
│ ▸ Chapter 2         │         since the autumn.                                  │
│ ▸ Chapter 3         │  14     "Are you sure?" she asked.                      ⚑ │
│                     │  15  ¶  He was not sure.                              ✎   │
└─────────────────────┴────────────────────────────────────────────────────────────┘
```

| Element | Content | Calls |
|---|---|---|
| Contents | The chapters and their sections as a tree. Choosing a part shows its sentences. The part shown and the sentence highlighted are in the address, so that a reload returns to them | `list_manuscript_parts` |
| Sentence rows | Of the chosen part, in order: the number of the sentence in the book, a paragraph sign on the first sentence of a paragraph, the text, and signs for a flag (⚑), a changed text (✎) and a heading | `list_manuscript_sentences` |
| Filter | All, flagged, changed. Shown once the manuscript has sentences | The same, with a query |
| Import… | Section 2.2. With no manuscript, the work area shows only this, as an empty state that says a manuscript is made from docx, PDF, text or CSV files | — |
| Manuscript menu | Only when the project has more than one manuscript: its name opens a menu of them. Otherwise the one manuscript is shown | `list_manuscripts` |

- A click highlights a sentence; Ctrl and Shift highlight several, as in the asset panel ([F01](01-projects-and-assets.md) section 2.3). The detail panel shows what is highlighted ([07](../07-uiux.md) section 4): for one sentence its text as imported where it was changed, its place in the original (the file and, for PDF, the page), its annotations such as a reading printed beside the text or a footnote, and its flags.
- ↑ and ↓ move the highlight; the list keeps the highlighted row in view.
- A chapter with sections shows its own sentences, such as its heading, before the first section.

### 2.2 Bringing a book in

Serves FR-2.1: several files, joined in order, in the formats on offer.

1. **Import…** opens a dialog with the files to import: files dropped on it or picked from the computer, which become assets of the project (F01 section 2.2), or text assets the project already has.
2. The dialog lists the files in the order they will be joined, sorted at first by name with numbers compared as numbers, so that "ch2" stands before "ch10". ↑ and ↓ on a row change the order.
3. For each file the row shows what the tool found before anything is imported: the format, the number of characters, the headings found, and anything that needs the creator's choice. The one choice in the first version: a docx file with tracked changes is read either as it would be with every change accepted or with every change rejected, and the row says how many changes there are (ADR-0009 decision 3).
4. **Import** makes the manuscript and shows its first part. The dialog names what was made: how many chapters, sections and sentences.
5. Files are added to an existing manuscript later through the same dialog, which then shows the files already in it and places the new ones after them.

What is taken for structure:

| In the file | Becomes |
|---|---|
| A docx paragraph with outline level 1, by its own setting or its style's | The heading of a chapter |
| A docx paragraph with a deeper outline level | The heading of a section |
| A PDF line in a font larger than the body text | A heading: of a chapter for the largest size, of a section for the others. Provisional: it rests on one trial with synthetic pages (ADR-0009 Follow-ups) and is corrected by hand where wrong |
| A file with no heading of a chapter | One chapter named after the file; the name is not a sentence |
| A paragraph | A paragraph, cut into sentences by the rules of ADR-0009 decision 6 |
| A CSV file with the columns of section 4 | Its rows as they stand, not cut again (ADR-0009 decision 1) |
| A reading printed beside characters (ruby) | An annotation of the sentence; the text holds the base characters only |
| A footnote | An annotation at its place in the sentence; it is not read aloud |
| Text that is hidden, a header, a footer, a page number | Left out |

### 2.3 Correcting the structure and the text

The structure the tool found is a first guess; these corrections are each one action on the row concerned, from its menu (right-click, ⋯, Shift+F10) or its key.

| Wanted | Action | Calls |
|---|---|---|
| Cut a sentence in two | In the text being edited, place the cursor and press Ctrl+Enter | `split_manuscript_sentence` |
| Join a sentence to the one before | "Join to the sentence before" on the row | `merge_manuscript_sentences` |
| Change a text | F2 or a double click edits it in place; Enter or leaving the field saves, Escape leaves it unchanged. The row shows ✎ and the detail panel the text as imported, with "Restore the imported text" | `update_manuscript_sentence` |
| A chapter or a section starts here | "Start a chapter here" or "Start a section here" on the row; the row becomes its heading when the creator ticks "This sentence is the heading" | `split_manuscript_part` |
| This is not a heading; join the part to the one before | "Join to the part before" on the heading row or in the contents | `merge_manuscript_parts` |
| Rename a part | F2 on it in the contents; a part whose heading is a sentence takes its name from the sentence | `update_manuscript_part` |
| A paragraph starts here, or does not | "Start a paragraph here" / "Join to the paragraph before" on the row | `update_manuscript_sentence` |
| Add a sentence, or remove one | "Add a sentence after" on a row; Delete on highlighted rows, with the message offering undo | `create_manuscript_sentence`, `delete_manuscript_sentences` |

Each of these is undone with undo (FR-7.8). An edit of several sentences is one step.

### 2.4 Flagging what is wrong in the original

Serves the last part of FR-2.1: a typo is flagged, the text stays.

- "Flag…" on a row, or the key `F` with characters selected in a text being edited, adds a flag to the sentence: the characters it concerns, where given, and a note such as the character that was meant. The row shows ⚑, and the filter lists flagged sentences.
- A flag changes no text. What is read aloud instead of a typo is the text sent to the engine, which F05 lets the creator set for the sentence.
- Flags come from the creator and from an AI assistant working through the tool's interface (FR-7.3); the first version has no detector of its own. The detectors found on 2026-12-10 that run on the computer under a permissive licence work on Simplified Chinese with models of several hundred megabytes and more (pycorrector and the models published with it), which ADR-0009's criterion against large models rules out.
- A flag is removed from the detail panel when it is dealt with.

### 2.5 Taking the manuscript out

Serves FR-2.5.

"Export as CSV" in the manuscript's menu writes the whole manuscript as a file of the form in section 4 and offers it for download. The file is a new asset that records the manuscript and the state it was written from (05 section 5). Importing that file again gives the same parts, paragraphs and sentences with their texts.

### 2.6 Where this screen comes from

Read on 2026-12-10 by helpers through a tool that summarises pages; each line names what the source shows.

| Element | Source |
|---|---|
| Text and its generated speech worked on in one screen, with the unit of text as the unit of regeneration | [ElevenLabs Studio](https://elevenlabs.io/docs/product-guides/products/studio): a chapter's text in paragraphs, each with a mark for whether it is generated; [Descript](https://help.descript.com/getting-started/edit-like-a-doc.md): the transcript is edited like a document |
| Chapters taken from headings, corrected by hand afterwards | ElevenLabs Studio (chapters from Heading 1 of a document); [Scrivener](https://www.literatureandlatte.com/blog/merge-and-split-files-in-the-scrivener-binder) (splitting at the outline on import, then merging and splitting in the Binder); [calibre](https://manual.calibre-ebook.com/conversion.html) (chapters detected from headings by a rule that can be changed) |
| One row per unit with the original beside it, and a state on the row | The translation editor of [memoQ](https://docs.memoq.com/current/en/Workspace/translation-editor.html): a grid with one segment per row |
| A problem marked on the text with the correction beside it, applied only by the person | [Grammarly](https://support.grammarly.com/hc/en-us/articles/360003474732-Accept-or-dismiss-a-suggestion) and tracked changes in [Word](https://support.microsoft.com/en-us/office/track-changes-in-word-197ba630-0f5f-4a8e-9a77-3712475e806a). Here the flag has no "accept", since the original is not changed |
| Outline level as what makes a paragraph a heading | ISO/IEC 29500-1 as given in Microsoft's [Open XML SDK reference](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.outlinelevel?view=openxml-3.0.1); the documentation of [python-docx](https://python-docx.readthedocs.io/en/latest/dev/analysis/features/styles/index.html) notes that a style's identifier is not stable, so names of styles are not relied on |

Not found: a speech tool that lists one sentence per row; those read work by paragraph or block. The row per sentence is this tool's own, required by FR-3.1 and FR-3.2, and the nearest model is the translation editor above. Also not found: a screen for importing several files as one book in a chosen order.

### 2.7 Checks of this design

**Against the needs.**

| Element | Serves |
|---|---|
| The dialog with files in order | FR-2.1 acceptance: one file per chapter, "imported as one book in the given order" |
| What was found in each file, before importing | ADR-0009 decision 3: how tracked changes are resolved is shown, not decided silently |
| Contents | FR-2.1: chapters and sections; Flow 1 step 9, which confirms section by section |
| Paragraph signs | FR-2.1: paragraphs; the pause after a paragraph differs from the pause after a sentence (F05) |
| The place in the original, in the detail panel | FR-2.1 acceptance: "Every sentence can be traced to its place in the original" |
| ✎ and the imported text | FR-2.1 acceptance: the text is "identical to the original unless the creator edits it" |
| Flags | FR-2.1 acceptance: "a typo in the original is shown as a flag and the text stays unchanged" |
| Splitting, joining, starting a part | Flow 1 step 4, "divides it into chapters, sections, paragraphs and sentences": the division has to be correctable |
| Export as CSV | FR-2.5 |

Dropped as serving none: a view of the original file's pages beside the sentences, since the place in the original answers the question and the file itself is an asset that can be opened; settings of the cutting rules in the dialog, which stay at their defaults until a book needs otherwise (section 5); a column for every stored field.

**Whether a better design meets the same need.**

- *A separate step for the manuscript and another for speech* is how the flow lists them. It was weighed and refused: review sends the creator back to the text constantly (Flow 1 step 7), and two lists of the same sentences would need the same navigation twice. One screen, with the parts of F05 appearing once there is a voice to generate with.
- *Text as one flowing document*, as ElevenLabs Studio and Descript show it, reads better than rows. It was refused because every sentence carries state of its own (a take, a flag, a reading, passed) that a row shows at a fixed place and a paragraph of running text cannot; paragraph signs keep the paragraph visible.
- *Structure as a table of parts kept apart from the sentences*, edited in a dialog, was weighed against acting on the row. Acting on the row needs no second screen and shows the result where the eye is.

## 3. Edge Cases & Failures

| Scenario | Behavior |
|----------|----------|
| A file cannot be read: damaged, protected by a password, a scanned PDF with no text | Its row in the dialog says so and the file is left out; the others can be imported |
| A docx file is unusually large when unpacked | It is refused with the reason, before it is read (section 5) |
| The sentences of a paragraph, joined, do not equal the paragraph | The import of that file stops with the place of the difference; nothing of it is kept (ADR-0009 decision 6) |
| A CSV file lacks the `text` column, or a row has more fields than the header | The file is refused, naming the row |
| A PDF's headings were guessed wrongly | The creator corrects them as in section 2.3; the dialog's count of headings shows the guess before importing |
| The same file is imported twice into one manuscript | It is imported again, after a warning in the dialog that names the file |
| A sentence that has speech is split or joined | The resulting sentences have no take; the takes of the old sentence stay with the project as assets (F05) |
| The last sentence of a part is removed, or a part is joined away | The part goes with it; undo brings both back |
| A sentence is edited in two tabs | The later save is refused with `manuscript_sentence_changed`, and the tab shows the current text beside what was typed |
| A manuscript of tens of thousands of sentences | The contents load at once; sentences are read one part at a time |
| The asset of a source file is removed | The manuscript stays; the place in the original names the file as removed |

## 4. Interface / Contract

- Records: `manuscript`, `manuscript_source`, `manuscript_part`, `manuscript_sentence`, `manuscript_flag` in [05](../05-data-model.md) section 12.
- Operations: [06](../06-api.md) section 9.3. Every element of section 2 names the one it calls.
- Address of 07 section 1: `/projects/{id}/manuscript`, with the part and the sentence as query parameters.
- Libraries of the backend: lxml for docx, pypdfium2 for PDF (ADR-0009 decisions 3 and 4), and the package `regex` for the character classes of UAX #29, which Python's own `unicodedata` does not have.
- Components come from Vuetify: the tree for the contents, the virtual scroller for the sentences, the dialog. Rows have one height for a line of text and grow with longer text.
- Each text of the screen is a message of Vue I18n (NFR-9).

**The CSV file** follows RFC 4180 in UTF-8 with a byte order mark, which Excel needs to read UTF-8 (ADR-0009 decision 1). Its first row names the columns; only `text` is required when a file is imported, and columns the tool does not know are ignored with a notice.

| Column | Content |
|---|---|
| `chapter` | Name of the chapter the row belongs to; empty continues the chapter of the row before |
| `section` | Name of the section; empty for a row of the chapter itself |
| `paragraph` | Number of the paragraph within its part, from 1 |
| `kind` | `title` for the heading of its part, otherwise empty |
| `text` | The sentence |
| `imported_text` | The text as imported, when the creator changed it; otherwise empty |
| `flags` | The notes of its flags, separated by ` / ` |
| `start`, `end`, `speaker` | Times in seconds and the speaker, for a manuscript made from a recording ([ADR-0014](../adr/0014-speaker-diarization.md) decision 8); empty otherwise |

F05 adds the columns of what it stores for a sentence. A text is written exactly as it is. The practice of putting a quote before a cell that begins with `=`, `+`, `-` or `@`, advised against formulas in spreadsheet programs ([OWASP](https://owasp.org/www-community/attacks/CSV_Injection)), would change such a sentence and break FR-2.5's "importing it again gives the same sentences"; the file holds the creator's own book, and the export says in its dialog that it is opened as text.

## 5. Configuration

Fixed values in [11](../11-config.md) section 3: the size above which an unpacked docx file is refused, and the length above which a sentence is cut again at secondary punctuation. The two choices of ADR-0009 decision 6, whether a terminator inside quotation marks and whether an ellipsis end a sentence, are kept with the manuscript (05) with their defaults; the first version offers no control for them.

## 6. Acceptance

- [ ] Three docx files, one per chapter, are imported as one manuscript in the order set in the dialog; changing the order before importing changes the order of the chapters (FR-2.1).
- [ ] A docx file with headings of two levels gives chapters and sections; a PDF file with vertical Traditional Chinese text and readings gives its sentences in reading order with the readings as annotations (FR-2.1, ADR-0009).
- [ ] For every imported file, the sentences of each paragraph joined together equal the paragraph in the file (FR-2.1, ADR-0009 decision 6).
- [ ] A sentence shows the file and place it came from. After its text is changed, the imported text is still shown and can be restored (FR-2.1).
- [ ] A flag on a typo leaves the text unchanged and lists the sentence under the filter (FR-2.1).
- [ ] A sentence is split and joined, a section is started and joined away, and each is undone and redone (FR-7.8).
- [ ] A docx file with tracked changes shows their number before import and is read as chosen.
- [ ] The exported CSV opens in a spreadsheet program with one sentence per row; importing it gives the same parts, paragraphs and sentences (FR-2.5).

## Related

[ADR-0009](../adr/0009-manuscript-import.md), [ADR-0014](../adr/0014-speaker-diarization.md), [ADR-0025](../adr/0025-shared-structure-of-the-flows.md); [05](../05-data-model.md), [06](../06-api.md), [07](../07-uiux.md); [F01](01-projects-and-assets.md), [F05](05-speech-generation-and-review.md).
