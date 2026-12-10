# 03 Requirements

> Doc ID: NF-03 — project-wide traceability root. Code/tests/PRs reference `FR-x.y`.

This document lists what the tool has to do, as numbered requirements with a priority and a condition that can be checked. The requirements are derived from the flows in [02 User Flows](02-user-flows.md); the reasons behind them are in [01 Vision & Scope](01-vision.md).

## Numbering

`FR-<module>.<item>`, e.g. `FR-2.3`. Modules are the sections below. An ID is never reused or renumbered; a new requirement takes the next item number in its module.

## Priority and stage

- **Must**: without it, the kind of work it belongs to cannot be produced.
- **Should**: it will be built, but the work does not depend on it; until it exists an external tool or manual handling is used instead.
- **Could**: it may be built, and is evaluated after the five stages below.

The **Stage** column gives the earliest stage that needs the requirement. A stage is complete when its kind of work passes [Acceptance by kind of work](#acceptance-by-kind-of-work); Should requirements do not count towards that and may be finished in the stage or later.

| Stage | Kind of work |
|-------|--------------|
| 1 | Audiobooks in a particular person's voice |
| 2 | AI images |
| 3 | Videos |
| 4 | Character videos |
| 5 | 3D animation |

## FR-1 Projects and assets

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-1.1 | Each piece of work is a project. Switching projects keeps the working state of each. | Must | 1 | After switching to another project and back, the project shows the same takes, selections, markers and passed states as before. |
| FR-1.2 | Images, audio, video, text and models are kept in one asset library and shared across projects and kinds of work. Content imported from outside, content produced by a module and content produced by editing inside the tool are assets alike. Each asset records its source, its licence, the model and settings that produced it, and the assets it was made from. A generated asset (speech, image, video clip) also records its seed and can be generated again with the same settings. | Must | 1 | An asset made in one project can be used in another, for example a generated image placed on a video timeline, without exporting and importing. Opening an asset shows its source and licence, the assets it was made from and, for a generated asset, the model, settings and seed. Every generated asset offers generating again with the recorded settings. |
| FR-1.3 | An asset can be marked as not to leave the machine. | Must | 1 | Assigning work that contains a marked asset to another host or a cloud host is refused and the reason is shown. Through the interface for AI assistants, a marked asset yields only its identifier and description, never its content. |
| FR-1.4 | New output never overwrites earlier output. Which version is selected is recorded separately. | Must | 1 | After an item is generated again, the earlier output can still be opened and selected. |
| FR-1.5 | Every asset belongs to one of three scopes: global, a project, or a character. A project serves one piece of work. A character is independent of projects and can be used in several; the assets that belong to it, for example a voice model, images and a rig, go with the character. Global assets are available to every project. | Must | 1 | An asset can be assigned to the global scope, to a project or to a character. When a second project uses a character, the assets that belong to that character can be used there without copying or importing. |
| FR-1.6 | Candidates are compared and selected by one shared method for every type of asset: the best of several is picked, or the candidates are ranked, and the result is recorded. | Should | 2 | From a set of candidates of any asset type, the creator picks the best or produces a ranking, and the recorded result can be opened later. |
| FR-1.7 | Assets can be tagged, searched by name and tag, and looked up for where they are used. | Must | 1 | A search by a tag or part of a name returns the matching assets. For any asset, the works that use it are listed. |
| FR-1.8 | Assets can carry a status, for example finished or discarded, and a content rating, general or adult, and can be filtered by both. | Should | 2 | Setting a status and a rating on an asset and filtering by either shows only the matching assets. |
| FR-1.9 | For any asset the tool lists the modules, models and assets that went into it, each with its source and licence, and gathers the conditions of those licences into one statement. The tool does not judge whether a use is allowed and does not block an asset or its export on these grounds. | Should | 1 | The list of an asset names every module, model and asset used, including those behind the assets it was made from, with the source and licence recorded under FR-1.2. The statement says whether any item forbids commercial use, which items require attribution, and gives any other condition as recorded. An item with no recorded licence is listed as not known. The list can be exported. |
| FR-1.10 | A file of a kind the tool handles (text, audio, image, video, model) is imported as an asset, with its source and licence recorded at import. Any asset is exported as a file, in a format chosen from the options for its kind, whether or not it is part of a larger piece of work. Import and export of a kind arrive with the stage that introduces that kind. | Must | 1 | A file imported from outside appears in the asset library with the source and licence entered at import. A single asset, for example one generated sentence of speech, one generated image or a manuscript produced from a recording, is exported as a file without assembling a section, a book or a video. |
| FR-1.11 | Projects and assets can be sorted into groups the creator names, to arrange them the creator's own way, and browsed and filtered by group. For example, a series of MMD projects is kept in one group, and anime-style assets used by several projects are kept in another. A group only arranges: it does not change the scope of an asset (FR-1.5) or which assets a project can use. | Should | 1 | The creator makes a group with a name of their choosing and puts projects and assets in it. Browsing or filtering by that group shows only its projects or assets. |

## FR-2 Manuscripts and scripts

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-2.1 | A manuscript is imported, with several files joined in order into one book, and divided into chapters, sections, paragraphs and sentences, keeping the link to the original text. The file formats that can be imported are a set of options, not one fixed format; docx and PDF come first. | Must | 1 | A book supplied as one file per chapter is imported as one book in the given order. Every sentence can be traced to its place in the original. The imported text is identical to the original unless the creator edits it; a typo in the original is shown as a flag and the text stays unchanged. |
| FR-2.2 | A narration script holds one sentence per row. Each row can carry a plain spoken description of the picture and a note for the character's expression or motion. | Must | 3 | A row holds the sentence, an optional picture description and an optional expression or motion note, and all three are still there after the tool is closed and opened again. |
| FR-2.3 | A manuscript in the older doc format is imported. | Should | 1 | A doc file is imported in the same way as a docx file. Until this exists, the file is saved as docx first. |
| FR-2.4 | A manuscript is produced from a recording of speech, for example an interview, by speech recognition. Each sentence carries its time in the recording and its speaker. The creator corrects the text and names the speakers. The text is in Traditional Chinese. | Should | 1 | From a recording in which more than one person speaks, the tool produces a manuscript of sentences, each with its time and a speaker label. The text can be corrected and a speaker renamed, and playing a sentence plays its part of the recording. |
| FR-2.5 | A manuscript is exported as a file, one sentence per row with the fields it carries, such as time and speaker. | Should | 1 | An exported manuscript opens in a spreadsheet program with one sentence per row, and importing it again gives the same sentences. |

## FR-3 Speech

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-3.1 | Speech is generated sentence by sentence and in bulk. A sentence can be given its own voice model and reference recording; a sentence without them uses the defaults of the book. | Must | 1 | One sentence can be generated on its own. A section or a whole book can be generated in one request, producing one piece of speech per sentence. Within one book, two sentences can use different voice models and different reference recordings. |
| FR-3.2 | Speech is reviewed and corrected: several takes per sentence with one selected; the reading of a character changed; the text sent to the engine changed; the speed adjusted; markers and notes added. | Must | 1 | Changing the reading or the text of one sentence generates only that sentence again. Other sentences that have passed keep their audio and their state. |
| FR-3.3 | Reading rules apply to the whole project. When a rule changes, the affected sentences are found and done again. | Must | 1 | After a rule changes, the tool lists the sentences whose reading is affected and generates only those again; all other sentences are untouched. |
| FR-3.4 | Pauses are set automatically from the structure (inside a sentence, end of a sentence, end of a paragraph, a title) and can be adjusted at each place. Volume is adjusted, and a section is merged into one audio file with tags, named by sequence number and chapter title. The output file format is chosen from a set of options, not fixed to one; m4a (AAC, 192 kbit/s, 48 kHz) comes first. | Must | 1 | A section is output as one audio file carrying tags such as its title, with no audio joined by hand outside the tool. Pauses follow the structure unless changed at a place. The output format is picked from the options offered, which include m4a (AAC, 192 kbit/s, 48 kHz), and the file is named by sequence number and chapter title. |
| FR-3.5 | Recordings are prepared automatically: noise removal, reverb removal, cutting into clips and speech-to-text. Transcripts are in Traditional Chinese. When a recording holds more than one speaker, only the clips of a chosen speaker are kept. | Should | 1 | From raw recordings the tool produces clips with transcripts, which the creator can correct, without other software. From a recording of two people, choosing one of them leaves only that person's clips. |
| FR-3.6 | A voice model is fine-tuned from prepared recordings. The training data set is a versioned asset. One training run keeps the models of several training stages; they are compared, one is selected, and the selection is recorded. | Should | 1 | A voice model trained inside the tool can be selected for generation. The data set version and the training stage behind the selected model can be looked up. Whether training runs on the baseline hardware (NFR-2) depends on the engine. |
| FR-3.7 | Sentences are checked automatically. Before generation, sentences likely to go wrong are flagged: a long sentence that was cut, digits, English or symbols, unpaired quotation marks or brackets, and phonetic symbols. After generation, speech recognition is compared with the text to find dropped words, and silent or too-quiet sentences are flagged. | Should | 1 | Flagged sentences are listed before generation and after it, each with the reason, so that the creator can deal with them first. |
| FR-3.8 | The output format options of FR-3.4 include further formats, for example mp4. | Should | 1 | Picking another format among the options produces the section in that format. |
| FR-3.9 | Voice conversion: the voice in a recording, made by the creator or imported as audio or video, is converted into the voice of a chosen voice model, keeping the tone and rhythm of the source. Speech and singing are both covered. When the source has background music, the voice is separated from it, converted and put back; the backing vocals of a song stay as they are. | Should | 4 | A recorded line converted to a voice model appears as a take that can be reviewed, selected and used in a video, like generated speech. A song, or a clip of speech over music, comes back with the voice converted, the background unchanged and the timing of the original. |
| FR-3.10 | When the source of FR-3.9 holds several voices, each is converted to a voice model chosen for it, or left as it is. For speech the tool tells the speakers apart and the creator corrects the result; for a song the creator marks the stretches of each singer. Voices that sound at the same time are not split. | Could | — | From a clip of two people speaking in turn, each stretch comes back in the voice chosen for its speaker. In a song, the stretches the creator marked come back in the voice chosen for each. |
| FR-3.11 | A whole book is output as one audio file with a chapter mark at the start of each chapter, beside the one file per section of FR-3.4. m4b comes first among its formats. | Should | 1 | One file holds every section of the book in order. A player that reads chapter marks lists the chapters by title and jumps to each. |

## FR-4 Images

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-4.1 | Images are generated in batches and selected. Several named presets can be stored, each holding a model, its parameters, and the quality words and negative prompt specific to that model; one is picked when generating and then reused. | Must | 2 | More than one named preset can be stored, and switching presets switches the model, parameters, quality words and negative prompt together. Every later generation uses the picked preset without setting it again. The prompt is entered as main character, scene, action and extra theme, with a negative prompt. The batch size can be set and is remembered. Each image shows the model, fine-tuned model, prompt, parameters and reference image used, and can be generated again with the same settings. |
| FR-4.2 | A selected image is refined: composition or pose controlled by a reference image, resolution raised, image-to-image, and repainting of part of the image. | Must | 2 | Each of the four can be applied to an image inside the tool. |
| FR-4.3 | Prompt management: each element of a prompt (main character, scene, action, extra theme) can be saved on its own and reused. Prompts that were used are kept as history and can be marked as favourites, and tags are completed automatically while typing. | Should | 2 | A saved element, for example a character's appearance saved as a main character, can be picked when a later prompt is written. An earlier prompt can be found in the history and used again. Typing the start of a tag offers its completions. |
| FR-4.4 | A fine-tuned image model (LoRA) for a character or a theme is trained from a small set of pictures. The training data set is a versioned asset. One training run keeps the models of several training stages; they are compared, one is selected, and the selection is recorded. | Should | 2 | A LoRA trained inside the tool can be selected when generating. The data set version and the training stage behind the selected model can be looked up. Whether training runs on the baseline hardware (NFR-2) depends on the engine. |
| FR-4.5 | An image can be opened in an external image editor, and the edited result is brought back as a new version of that image. | Should | 2 | After editing in the external program and saving, the image in the tool has a new version, and the earlier version can still be opened. |
| FR-4.6 | An image is extended beyond its edges by generation, on any side and by a chosen amount. | Should | 2 | Extending an image gives a new candidate that is larger on the chosen sides, with the original picture unchanged inside it. |
| FR-4.7 | An exported image file carries the settings it was generated with, and an image file that carries such settings offers them when it is imported. | Should | 2 | An image exported from the tool and imported again shows the model, prompt, parameters and seed it was generated with, read from the file. |

## FR-5 Editing and output

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-5.1 | Narration, visuals and music are placed on a timeline, assembled into a video and previewed. On the timeline clips are split, trimmed and moved; text layers (an opening title, chapter cards, with shadow and outline) and picture-in-picture are added; fades are applied; and the volume of each track is adjusted. | Must | 3 | Each of these operations can be carried out on the timeline. The assembled video can be previewed before output. After assembly, changing one narration sentence leaves other passed narration unchanged, and the affected timing is updated automatically or flagged for the creator. Changing a visual does not generate narration again. |
| FR-5.2 | When there is a narration script, subtitles are taken from it and timed to the speech. A subtitle has at most two lines of at most 16 characters each, with no punctuation at the end of a line. A subtitle file is output. | Must | 3 | The subtitle text equals the narration script and no speech-to-text step is involved. No subtitle exceeds two lines of 16 characters or ends a line with punctuation. Text rewritten for the sake of reading does not appear in the subtitles. When a narration sentence changes, its subtitle is updated or flagged. |
| FR-5.3 | A video file and a list of chapter times are output. | Must | 3 | The video file, the subtitle file and the list of chapter times from one output belong to the same version. |
| FR-5.4 | Visuals are produced from a spoken description: an AI assistant, working through the tool, produces diagrams, animation clips and code screens and changes them on spoken request. | Must | 3 | Given a plain description, an AI assistant using the interface of FR-7.3 produces a visual that appears in the project and can be previewed. A follow-up request in plain words changes that visual. |
| FR-5.5 | Background music is put under an audiobook's narration. | Could | — | Set if the function is taken up. It needs a source of music that may be used commercially. |
| FR-5.6 | AI video generation: a video clip is generated from a text description or a reference image and used as a visual. | Should | 3 | A generated clip can be placed on the timeline directly. If generation exceeds the baseline hardware (NFR-2), it is labelled as such and can be assigned to another host. |
| FR-5.7 | Loudness is normalised on output to −16 LUFS with a true peak of at most −1.5 dBTP, for audiobooks and for videos. | Should | 1 | Measured on an output file, the integrated loudness is −16 LUFS and the true peak does not exceed −1.5 dBTP. |
| FR-5.8 | On the timeline, music is lowered automatically while narration plays. | Should | 3 | In the assembled video the music is quieter during narration and returns to its level in the gaps, without the creator setting each place. |
| FR-5.9 | Recorded narration is imported. The subtitle text comes from the narration script, and the timing is obtained by aligning the script to the recording. | Should | 3 | With a recording and its script, each subtitle shows the script text at the time the sentence is spoken in the recording. |
| FR-5.10 | For a recording or video that has no narration script, speech recognition produces a draft of the subtitles, which the creator corrects. | Should | 3 | A draft with timing is produced from the audio, can be edited, and the edited text is what the subtitle file contains. |
| FR-5.11 | A vertical short is made from selected scenes of a video, with the layout arranged again for the vertical frame, not cropped. | Should | 3 | Picking scenes of an assembled video produces a vertical video in which text and visuals are laid out for the vertical frame. |
| FR-5.12 | A thumbnail is made for a video, in several versions to choose from. | Should | 3 | More than one thumbnail version can be made for a video and one is selected. |
| FR-5.13 | A version of the video with the subtitles burned into the picture is output. | Should | 3 | Output offers a version with subtitles in the picture alongside the version without. |
| FR-5.14 | After output a technical check runs on frame rate, encoding, complete decoding and loudness, and its result is recorded. | Should | 3 | Each output has a record of the check stating the result of every item. |
| FR-5.15 | The list of FR-1.9 is exported with a video and covers everything placed on its timeline. | Should | 3 | The exported list names every asset placed on the video's timeline, and the modules and models behind them, with source and licence as recorded under FR-1.2. |
| FR-5.16 | Two neighbouring clips on a track can change from one to the other by a cross-dissolve of a chosen length, in picture and in sound. | Should | 3 | A cross-dissolve placed between two clips shows in the preview and in the output video with the same length. |

## FR-6 Characters and 3D

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-6.1 | An additional module animates a character's skeleton: the mouth follows the speech, breathing and blinking are automatic, and expressions and motions are applied from the notes in the script. | Must | 4 | The mouth matches the speech of every sentence. After a line is changed and its speech generated again, the mouth movement of that sentence is updated and other sentences are unaffected. Breathing and blinking appear without the creator setting each one. Expressions and motions follow the notes and can be adjusted at each place. |
| FR-6.2 | An external asset is imported or converted into a character the tool can use. | Must | 4 | A character brought in this way can be animated by FR-6.1. The flow and its detailed conditions are defined before stage 4 starts, and this row is revised then. |
| FR-6.3 | Blender is connected: material is selected in the tool, composing and rendering are started from it, and rendered clips are brought back. | Should | 5 | Set after Flow 5 in [02 User Flows](02-user-flows.md) has been carried out once and revised. |
| FR-6.4 | The advanced techniques of skeletal animation are applied to a character automatically, or through a simple control, without the creator needing to know how a character is rigged: physics of hair and clothing; natural sway added to a held pose and to a motion; the direction of the eyes; smooth change from one motion to the next, and a motion applied to part of the body over another; a hand or foot placed by position, with feet kept on the ground; a motion made for one body fitted to another. | Should | 4 | Each technique listed works on an imported character without a rigging step by the creator. Each can be switched off and has its strength adjusted. Output twice from the same state gives the same picture. The list is revised before stage 4 starts. |
| FR-6.5 | A motion is imported or converted from another source and applied to characters. | Should | 4 | An imported motion plays on a character other than the one it was made for. What a conversion could not carry over is reported at import. The motion is an asset with its source and licence (FR-1.2). |

## FR-7 Framework and interfaces

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-7.1 | External engines join as modules that declare what they need. Replacing or adding an engine does not change the production flows. | Must | 1 | Putting another engine behind a function requires adding a module only: the steps of the flows in [02 User Flows](02-user-flows.md) and the data of existing projects stay as they are. What a module needs is visible before it is run. |
| FR-7.2 | Generation is scheduled: it runs in the background with visible progress, continues after an interruption, can be cancelled while running or waiting, and shares the graphics card: modules whose memory needs fit together stay loaded together, the others run in turn, and waiting tasks are ordered so that models are reloaded as little as possible. | Must | 1 | A running generation shows its progress. A running or waiting task can be cancelled, and the items it already finished are kept. After the tool is restarted part-way, the remaining items continue and finished items are not done again. When two kinds of generation need the graphics card and do not fit on it together they run in turn, and the interface shows which modules hold it. A waiting task whose module is loaded runs before one that needs a reload, unless the creator has set the order. |
| FR-7.3 | AI assistants get an interface that offers the same operations as the screen. It states the nature of each operation, and every action records where it came from. | Must | 1 | Every operation used in the flows of [02 User Flows](02-user-flows.md) can be carried out through the interface without the screen. Each operation is labelled as read only, makes a change, cannot be undone, or sends something off the machine. The record of an action shows whether it came from the screen or from the interface. |
| FR-7.4 | Installation instructions are maintained, and the locations of models and engines are settings. | Must | 1 | On a computer other than the one the tool is developed on, following the instructions and setting that computer's own locations starts the tool. No setting shipped with the tool contains the path of a particular computer. |
| FR-7.5 | Work can be assigned to another host or a cloud host. | Should | 1 | Work assigned to another host runs there and its output returns to the project, with the same steps as work run locally. |
| FR-7.6 | A task overview lists every long-running task, such as AI generation and video output, in one place, where its progress can be seen and the order arranged. | Should | 1 | Tasks from every project appear in one list with their progress. Changing the order changes which waiting task runs next, and a position set by the creator is kept when the tool arranges the rest. |
| FR-7.7 | The interface shows the host's system resources: CPU, graphics card and memory usage, and whether storage space is sufficient. For a connected cloud service it shows the quota. | Should | 1 | The interface shows the host's CPU, graphics card and memory usage as they change, and the remaining storage space. When a cloud service is connected, its remaining quota is shown. |
| FR-7.8 | Editing operations can be undone and redone, for example changes to a manuscript, a prompt or the timeline. Generated results are not covered; their earlier versions are kept under FR-1.4. | Must | 1 | After an edit, undo restores the previous state and redo applies the edit again, for several steps in a row. |
| FR-7.9 | Projects and the asset library can be backed up to another location and restored from the backup. | Should | 1 | A project restored from a backup shows the same takes, selections, markers and passed states as when the backup was made. |
| FR-7.10 | A project is packaged together with the assets it uses, taken to another computer and imported there; models that are missing are listed. | Should | — | A package imported on another computer opens as the same project, and any model it needs that is absent is named. |
| FR-7.11 | The interface offers, as an option, to download the engine of a module, a model or an asset from its original source. | Should | 1 | At the creator's request the tool downloads the item from its original source, shows its licence before the download starts, and records the source and licence with the result (FR-1.2). Nothing is downloaded without that request. Where the source requires accepting terms or signing in, the creator does that. Until this exists, items are obtained by following the installation instructions (FR-7.4). |
| FR-7.12 | The interface lists its keyboard shortcuts, grouped by the screen they apply to. | Should | 1 | One key opens the list from any screen, and every shortcut the interface has is in it. |

## FR-8 Functions to consider

These are evaluated after the five stages. Acceptance conditions are set if a function is taken up.

| ID | Requirement | Priority | Stage | Acceptance |
|----|-------------|----------|-------|------------|
| FR-8.1 | Sending the picture to a streaming platform and switching scenes during a live stream, as software such as OBS does. | Could | — | Set if the function is taken up. |
| FR-8.2 | Music and singing voice, other than the conversion of FR-3.9 and FR-3.10. It includes telling the singers of a song apart automatically and splitting voices that sound at the same time. | Could | — | Set if the function is taken up. |
| FR-8.3 | A conversational AI assistant built into the tool. | Could | — | Set if the function is taken up. |
| FR-8.4 | A real-time interaction mode, in which a character streams live or converses as an assistant. Close in nature to FR-8.3. | Could | — | Set if the function is taken up. |

## Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-1 | Platform | The tool runs on Windows 11. For Linux, approaches that work only on Windows are avoided where that costs nothing extra; Linux is not tested and not promised. macOS is out of scope. |
| NFR-2 | Hardware | The baseline for local AI generation is an NVIDIA graphics card with 8 GB of video memory (the class of an RTX 3070) and 32 GB of system memory. Every Must requirement runs on this baseline. A function that exceeds it is labelled in the interface and can be assigned to another host (FR-7.5). Editing and management need no graphics card. The 32 GB figure is an estimate as of 2026-11-23; the memory each function uses is measured and recorded, and the figure is revised from the measurements. |
| NFR-3 | Browser | The interface runs in Edge and Chrome on a desktop or laptop computer. Other browsers are not tested and not promised. |
| NFR-4 | Offline operation | Editing, management and local generation work without a network. A network is needed only to download engines, models or assets and to assign work to a cloud host. The tool makes no outward connection on its own: it sends no usage data, and the scripts and fonts its screens use are installed with it. |
| NFR-5 | Privacy | The content of an asset marked as not to leave the machine is never sent outside the local computer, by any path (FR-1.3). |
| NFR-6 | Persistence | After the tool is closed and opened again, every version, selection, marker and passed state is still there. |
| NFR-7 | Licensing | The licence of every component in the repository or loaded into the tool's own processes allows the project to stay public under the MIT licence, and is recorded when the component is adopted. The licence of every module, engine, model and asset is recorded; the tool does not exclude or rank any of them by licence. The rules are in [ADR-0015](adr/0015-licence-recording-and-reporting.md). |
| NFR-8 | Single user | The tool is used by one person on their own computer; it has no accounts or permissions. |
| NFR-9 | Interface language | The interface is in Traditional Chinese and is built so that other languages can be added. An English interface has Should priority. |
## Acceptance by kind of work

A stage is complete when every condition of its kind of work holds. Conditions listed as Should are checked separately and do not hold the stage back.

### Audiobooks in a particular person's voice (stage 1)

- [ ] A book goes from preparing the manuscript to delivery (Flow 1, steps 4 to 12, without the optional step 10) entirely inside the tool, with no other software opened and no audio joined by hand.
- [ ] Changing the reading of one character or the text of one sentence generates only the affected sentences again; sentences that have passed are unaffected (FR-3.2, FR-3.3).
- [ ] After the tool is closed and opened again, every version, selection, marker and passed state is still there (NFR-6).
- [ ] An asset can belong to the global scope, a project or a character. Assets that belong to a character can be used directly in another project that uses the character (FR-1.5).
- [ ] Within one book, different sentences can use different voice models and reference recordings; a sentence without its own uses the defaults of the book (FR-3.1).
- [ ] Pauses are set automatically from the structure and can be adjusted at each place; the output file format is picked from options that include m4a (FR-3.4).
- [ ] Edits, for example to the manuscript, can be undone and redone (FR-7.8).
- [ ] Assets can be tagged and searched, and the works that use an asset are listed (FR-1.7).
- [ ] Every generated piece of speech shows the model, parameters and seed used and can be generated again with the same settings (FR-1.2).
- [ ] An audio or text file is imported as an asset with its source and licence, and a single asset, for example one generated sentence of speech, is exported as a file on its own (FR-1.10).
- [ ] A running or waiting task can be cancelled (FR-7.2).

Should, checked separately:

- [ ] Preparing the recordings and fine-tuning the voice model (Flow 1, steps 2 and 3) are done inside the tool, including keeping only one speaker's clips from a recording of several (FR-3.5, FR-3.6).
- [ ] A recording of speech becomes a manuscript with times and speaker labels that can be corrected, and a manuscript is exported with one sentence per row (FR-2.4, FR-2.5).
- [ ] Sentences likely to go wrong are flagged before generation, and sentences that may have dropped words or be silent or too quiet are flagged after it (FR-3.7).
- [ ] A manuscript in the older doc format is imported (FR-2.3), and the output format options include a format other than m4a (FR-3.8).
- [ ] The output audio has an integrated loudness of −16 LUFS and a true peak of at most −1.5 dBTP (FR-5.7).
- [ ] Projects and the asset library are backed up to another location and restored from it (FR-7.9).
- [ ] Every long-running task appears in one place with its progress, and the order can be arranged (FR-7.6).
- [ ] The interface shows the host's CPU, graphics card and memory usage and the remaining storage space (FR-7.7).
- [ ] At the creator's request the tool downloads an engine, a model or an asset from its original source, showing the licence first and recording the source and licence (FR-7.11).
- [ ] An asset lists the modules, models and assets that went into it with their sources and licences, and states the conditions gathered from them; an item with no recorded licence is listed as not known (FR-1.9).
- [ ] Projects and assets are put in groups the creator names, and browsing or filtering by a group shows only its projects or assets (FR-1.11).
- [ ] A whole book is output as one file whose chapters a player lists and jumps to (FR-3.11).
- [ ] One key opens the list of keyboard shortcuts from any screen (FR-7.12).

### AI images (stage 2)

- [ ] Writing the prompt through to output (Flow 4, steps 3 to 7) is done entirely inside the tool, including control by a reference image, raising the resolution, image-to-image and repainting part of an image (FR-4.1, FR-4.2).
- [ ] Several named presets can be stored; once one is picked, every later generation uses it without setting it again.
- [ ] The prompt is entered as main character, scene, action and extra theme.
- [ ] The number of images per batch can be set and is remembered.
- [ ] Every image shows the model, fine-tuned model, prompt, parameters and reference image used, and can be generated again with the same settings.
- [ ] A selected image can be used directly in another kind of work, for example placed on a video timeline, without exporting and importing (FR-1.2).

Should, checked separately:

- [ ] From a batch of candidates the best is picked or a ranking is produced, and the result is recorded (FR-1.6).
- [ ] Each element of a prompt can be saved on its own and reused; used prompts are found in the history and can be marked as favourites; tags are completed while typing (FR-4.3).
- [ ] A fine-tuned model is trained inside the tool, with a versioned data set, several training stages kept, and the selected one recorded (Flow 4, step 2; FR-4.4).
- [ ] An image edited in an external image editor comes back as a new version, and the earlier version is still there (FR-4.5).
- [ ] An image can carry a status and a content rating and be filtered by them (FR-1.8).
- [ ] An image is extended beyond its edges by generation; an exported image file carries its generation settings, and they are read back at import (FR-4.6, FR-4.7).

### Videos (stage 3)

- [ ] The narration script through to the output video (Flow 2, steps 2 to 5) is done entirely inside the tool; material for visuals may be imported.
- [ ] The output of each step can be previewed and checked in that step, without waiting for the video to be assembled.
- [ ] The creator describes a visual in plain speech, an AI assistant produces it through the tool, and changes it on a spoken request (FR-5.4).
- [ ] When there is a narration script, subtitles come directly from it without speech-to-text, and text rewritten for the sake of reading does not appear in them. No subtitle exceeds two lines of 16 characters or ends a line with punctuation (FR-5.2).
- [ ] On the timeline, clips are split, trimmed and moved, text layers and picture-in-picture are added, fades are applied and the volume of each track is adjusted (FR-5.1).
- [ ] After assembly, changing one narration sentence leaves other passed narration unchanged; the affected timing and subtitles are updated automatically or flagged (FR-5.1, FR-5.2).
- [ ] Changing a visual does not generate narration again (FR-5.1).
- [ ] The output video, subtitle file and list of chapter times belong to the same version (FR-5.3).

Should, checked separately:

- [ ] A clip made with AI video generation can be placed on the timeline directly (FR-5.6).
- [ ] The output video is normalised to −16 LUFS with a true peak of at most −1.5 dBTP, and music is lowered automatically while narration plays (FR-5.7, FR-5.8).
- [ ] With recorded narration, subtitle text comes from the script and its timing matches the recording (FR-5.9).
- [ ] For a recording without a script, speech recognition produces a subtitle draft, and the corrected text is the subtitle (FR-5.10).
- [ ] A vertical short with its own layout is made from selected scenes, and a thumbnail is made in several versions (FR-5.11, FR-5.12).
- [ ] A version with burned-in subtitles, the record of the technical check, and the list of assets and licences are output with the video (FR-5.13 to FR-5.15).
- [ ] A cross-dissolve between two clips shows alike in the preview and in the output (FR-5.16).

### Character videos (stage 4)

Every condition for videos applies, and in addition (FR-6.1):

- [ ] The character's mouth matches the speech of every sentence. After a line is changed and its speech generated again, the mouth movement of that sentence is updated and other sentences are unaffected.
- [ ] Breathing and blinking are added automatically; the creator does not set each one.
- [ ] Expressions and motions are applied from the notes in the script and can be adjusted at each place.

Should, checked separately:

- [ ] A recorded line can be converted into the character's voice, reviewed and selected like generated speech, and used in the video; the voice of an imported song or of speech over music is converted with the background unchanged (FR-3.9).
- [ ] Hair and clothing physics, natural sway, the direction of the eyes, the change between motions, placing a hand or foot, and fitting a motion to another body each work on an imported character without a rigging step, can be switched off and adjusted, and give the same picture when output twice (FR-6.4).
- [ ] A motion imported from another source plays on a character it was not made for, and what the conversion could not carry over is reported (FR-6.5).

### 3D animation (stage 5)

The conditions are set after Flow 5 has been carried out once and revised.
