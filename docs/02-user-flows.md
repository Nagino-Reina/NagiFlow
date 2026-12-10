# 02 User Flows

> Doc ID: NF-02

This document describes, for each kind of work in [01 Vision & Scope](01-vision.md), what the creator does from start to finish. It states the creator's steps, not how the tool implements them. Wireframes are made during interface design and linked from here when they exist.

## Personas

| Role | Description | Primary Goal |
|------|-------------|--------------|
| Creator (the main user) | An independent creator working alone from planning to finished output | Produce every kind of work with less tool switching and less repeated effort |
| AI assistant | An external AI that operates the tool on the creator's instructions | Complete the work the creator hands over, using the same operations as the screen offers |
| Other creators and developers | People who get the project from GitHub | Install the tool from the documentation, point it at their own models and engines, and run it |

## Primary Flows

One practice is common to every flow: when the output of a step is ready, the creator checks it then and moves on only when it is as expected. A problem is fixed in the step where it is found, not after the final output. When several candidates have to be compared, every flow uses the same method of comparing and selecting (FR-1.6).

### Flow 1: Audiobook in a particular person's voice

Preconditions: recordings of the person whose voice is to be used, and the manuscript.
Outcome: one audio file per section, delivered, with earlier deliveries kept.

| # | Step | What the creator does |
|---|------|-----------------------|
| 1 | Intake | Receives the recordings and the manuscript and creates a project for the book |
| 2 | Prepare the recordings | Noise removal, reverb removal, cutting into clips and speech-to-text are done by the tool; the creator checks and corrects the result. When a recording holds more than one speaker, the creator chooses whose clips are kept |
| 3 | Fine-tune the voice model | Fine-tunes a voice model of that person from the prepared recordings, listens to samples and picks one clip as the reference recording |
| 4 | Prepare the manuscript | Imports the manuscript, which may come as one file per chapter, and divides it into chapters, sections, paragraphs and sentences. The link to the original text is kept; typos in the original are flagged, not silently changed |
| 5 | Fix the defaults for the book | Reads a short passage as a trial and fixes the default voice, reference recording and speeds, for example slower for titles and normal for body text. Any sentence can later be given its own voice and reference recording, for example another voice for dialogue or another reference recording for an agitated line. The trial passage can be output as a sample for the person who commissioned the book to confirm |
| 6 | Generate in bulk | Deals first with the sentences the tool flags as likely to go wrong; then one piece of speech is generated for each sentence |
| 7 | Review and correct, section by section | Listens and corrects: changes how a character is read, changes the text sent to the engine (for example to a homophone), adjusts speed, or draws several takes and picks one. Can leave markers and notes. Earlier takes are all kept |
| 8 | Apply book-wide reading rules | After deciding that a character or word is read one way throughout the book, finds the affected sentences and redoes them; other sentences are untouched |
| 9 | Confirm a section | Adjusts the pauses between sentences and the volume, listens to the section joined together, and marks it as passed |
| 10 | Add background music (optional) | Puts background music under the narration. Needs a source of music that may be used commercially |
| 11 | Output and delivery | Each section is merged into one audio file with tags such as the title, and delivered |
| 12 | Revision | After feedback, redoes only the parts with a problem and delivers again; earlier deliveries are kept |

The flow has to allow:

- Delivering before everything has been reviewed. For example the whole book is delivered at the deadline with a note of which chapters have been checked.
- Handing the tedious parts to an AI assistant. For example redoing every marked sentence one by one, or finding sentences that may have a problem (a dropped character, a wrong reading) so that the creator listens to those first.

Maps to: FR-1.1 to FR-1.11, FR-2.1, FR-2.3, FR-3.1 to FR-3.8, FR-3.11, FR-5.5, FR-5.7, FR-7.1 to FR-7.12

### Flow 2: Video

The principle is to prepare all the material first and then assemble the complete video once.

Preconditions: a topic, and a voice model for the narration.
Outcome: a video file, a subtitle file and a list of chapter times, all of the same version.

| # | Step | What the creator does |
|---|------|-----------------------|
| 1 | Topic and outline | Proposes the topic and a rough outline. The AI assistant suggests structure; the creator decides what to adopt and confirms the outline |
| 2 | Write the narration script | One sentence per row, each with a plain spoken description of what the picture shows for that sentence. Once the creator has checked and approved it, the content of the video is largely fixed |
| 3 | Prepare the material | Prepares three kinds of material in one go: narration, visuals, music and sound effects (see below). The creator checks each as it becomes ready |
| 4 | Assemble the video | Narration, visuals and music are placed on a timeline to form the complete video. Subtitles are taken directly from the narration script. The creator watches the whole video; a change redoes only the affected part |
| 5 | Output | The video file, the subtitle file and the list of chapter times. When needed, also a version with burned-in subtitles, a vertical short, a thumbnail, and the list of assets and licences |

The three kinds of material in step 3:

- **Narration**: generated sentence by sentence with the chosen voice model, then reviewed, corrected for readings and redrawn in the same way as in Flow 1. Narration the creator has recorded can be imported instead.
- **Visuals**: the creator describes them in plain speech and the AI assistant produces the matching diagrams, animation clips, code screens and so on; when a result is not satisfactory the creator asks for changes in plain speech again. Video clips can also be produced with AI video generation, from a text description or a reference image. Material such as screen recordings can be imported. An animation that has to match the length of the speech is made to the actual length of that narration sentence.
- **Music and sound effects**: placed where the video needs them, for example the opening, chapter cards and the ending.

About subtitles:

- When there is a narration script, subtitles use its original text and no separate speech-to-text is done. They are timed to the speech of each sentence; for recorded narration the timing comes from aligning the script to the recording.
- For a recording or video without a narration script, speech recognition produces a draft that the creator corrects.
- A subtitle has at most two lines of at most 16 characters each, with no punctuation at the end of a line.
- Text rewritten for the sake of reading, which is sent only to the speech engine, never appears in the subtitles.

About text that starts as a recording:

- A recording of speech, for example an interview, can be turned into a manuscript by speech recognition, with the time and the speaker of each sentence. The creator corrects it and names the speakers.
- The manuscript can be exported as a file, or serve as material when the narration script is written.

Uploading to a video platform is done by the creator outside the tool (see [01 Vision & Scope](01-vision.md), non-goal 6).

Maps to: FR-1.1 to FR-1.11, FR-2.2, FR-2.4, FR-2.5, FR-3.1 to FR-3.3, FR-5.1 to FR-5.4, FR-5.6 to FR-5.16, FR-7.1 to FR-7.12

### Flow 3: Character video

The flow and the functions are the same as Flow 2. The one addition is the skeletal animation of the character, which an additional module handles:

- The mouth follows the speech; breathing and blinking are added automatically.
- Expressions and motions are applied from the notes in the script. The script is the narration script of Flow 2 with a note on each sentence for the character's expression or motion.
- The techniques that make a character move naturally, such as the physics of hair and clothing, a slight sway, the direction of the eyes and the change from one motion to the next, are applied automatically. Each can be switched off or adjusted with a simple control; the creator does not need to know how a character is rigged.
- Motions can come from other sources and are applied to the character.
- The creator can adjust the result after checking it.

The speech is generated with the character's voice model; generation and review work as in Flow 2. When generated speech does not carry the right tone, the creator can record the line and have it converted into the character's voice. The voice in an imported recording or video, speech or singing, can be converted in the same way; background music is separated first and put back afterwards.

Preconditions: the character model and the character's voice model are ready. How an external asset becomes a character the tool can use is a flow of its own, to be defined before work on this flow starts.
Outcome: as in Flow 2.

Maps to: the requirements of Flow 2, and FR-3.9, FR-6.1, FR-6.2

### Flow 4: AI images

Preconditions: an image model file, imported from outside. Merging models is not part of this flow.
Outcome: the selected images in the asset library, each with the model, prompt and parameters that produced it, and as output files.

| # | Step | What the creator does |
|---|------|-----------------------|
| 1 | Pick a preset | Picks one of the stored presets: an image model, a habitual set of parameters, and the quality words and negative prompt specific to that model. There is one preset per model in regular use; presets change rarely and are reused |
| 2 | Train a fine-tuned model for a character or theme (when needed) | For a new character or a popular theme, prepares about twenty pictures and trains a LoRA, which is then selected when generating |
| 3 | Write the prompt | Written as four elements: main character, scene, action, extra theme. There is also a negative prompt |
| 4 | Constrain composition or pose (when needed) | When composition or pose has to be exact and text is not enough, uses a reference image to control it, for example with ControlNet |
| 5 | Generate a batch and select | Generates four or six images per batch. Adjusts the settings, mainly the prompt, generates again, and picks the best |
| 6 | Refine the selected image | Raises the resolution; image-to-image; repaints part of the image. When a change has to be made by hand, sends the image to an external image editor and brings the result back |
| 7 | Store and output | The selected image goes into the asset library together with the model, prompt and parameters used, and is written to a file |

Maps to: FR-1.1 to FR-1.11, FR-4.1 to FR-4.7, FR-7.1 to FR-7.12

### Flow 5: 3D animation

This flow is provisional. As of 2026-11-23 it has not been validated by a finished piece of work and is to be revised after one has been made. Following design principle 1 in [01 Vision & Scope](01-vision.md), detailed work stays in Blender and the tool connects to it.

Preconditions: characters, costumes, motions, music and scenes in the asset library, each with a record of its source and licence.
Outcome: a finished video file.

| # | Step | What the creator does | Where |
|---|------|-----------------------|-------|
| 1 | Select material | Picks the character, costume, motion, music and scene from the asset library. The source and licence record of each asset is visible | This tool |
| 2 | Compose | Hands the selected material to Blender to build the scene, and looks at a preview | Started from this tool, run by Blender |
| 3 | Detailed adjustment | Expressions, the swing of hair and clothes, materials, lighting, camera. The AI assistant can be asked to operate; several candidates can be compared before choosing | Blender |
| 4 | Render | Renders a short preview first, then the full clip once it is confirmed. Runs in the background with visible progress | Started from this tool, run by Blender |
| 5 | Post-production and output | The rendered clips return to this tool for editing, subtitles, music and output | This tool |

Maps to: FR-1.1 to FR-1.11, FR-5.1 to FR-5.3, FR-6.3, FR-7.1 to FR-7.11

## Edge Cases & Exceptions

- **The tool is closed and opened again.** Every take, selection, marker and passed state is still there.
- **A change after assembly.** Changing one narration sentence leaves the other passed narration unchanged; the affected timing and subtitles update automatically or are flagged for the creator. Changing a visual does not regenerate narration.
- **Generation is interrupted.** Generation runs in the background with visible progress and continues after an interruption.
- **Work the computer cannot run.** A function that exceeds the baseline computer is labelled as such in the interface and can be assigned to another host or a cloud host, with the same flow and interface.
- **An asset marked as not to leave the machine.** Assigning work that contains it to anything outside the local computer is blocked with the reason shown; an AI assistant receives only an identifier and the description it needs.
- **No AI assistant is available.** Every step can be done on screen, except producing visuals from a spoken description in Flow 2.
- **No network.** Editing, management and local generation still work.
