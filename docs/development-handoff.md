# Development handoff

Updated: 2026-11-26. This records implementation evidence and the next task;
it does not replace target specifications or authorize new scope.

## Restart from requirements (2026-11-23)

On 2026-11-23 the user decided to rebuild NagiFlow from requirements as a browser
interface with a backend server, treating it as a new project. The work order is
requirements, evaluation of existing solutions (ADRs), architecture, then
implementation; a stage starts after the documents of the stage before it are
approved.

- The product requirements document PRD-NF v1.0 was approved by the user on
  2026-11-23 and revised the same day up to v1.9 with additions the user ruled
  on one group at a time. It is written in Traditional Chinese and kept outside
  the repository.
- The user approved `docs/01-vision.md`, `docs/02-user-flows.md`,
  `docs/03-requirements.md` and `docs/14-glossary.md` on 2026-11-23. This closes
  the requirements stage.
- On branch `feature/docs-restart` the earlier design documents (`docs/01-…` to
  `docs/28-…`) were removed from the working tree; they remain at `0934ce5`.
  `docs/` holds the new documentation skeleton: the index, 01 to 04, 14,
  `adr/` with ADR-0001, and `features/`. `docs/01-vision.md`,
  `docs/02-user-flows.md`, `docs/03-requirements.md` and `docs/14-glossary.md`
  were written from PRD-NF on 2026-11-23. `docs/04-architecture.md` holds
  skeleton placeholders as of 2026-11-23; it is written in the architecture
  stage. `README.md`, `AGENT.md`,
  `CLAUDE.md` and `CHANGELOG.md` were updated to the new direction. No code
  changed and no tests were run, because only documents changed.
- Limitation: `d1/`, `docs/d1/` and the sections below cite the withdrawn
  documents by path and by the IDs NF-01 to NF-28. Those links do not resolve in
  the working tree, and those IDs do not refer to the new `docs/` files.
- The skeleton provides root files for a public repository that this repository
  lacks: `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md` and `.github/`
  (pull request template, issue templates, CODEOWNERS). They are to be added after
  the requirements documents are complete.
- Open points in `docs/03-requirements.md`: the acceptance conditions of FR-6.2
  and FR-6.3 and of the 3D animation stage are set later, as those rows state; the
  32 GB memory figure in NFR-2 is an estimate to be measured.
- On 2026-11-23 the requirements were compared with the files of earlier audiobook,
  image and video work and with earlier planning documents, and the gaps the user
  accepted were added to 02 and 03. Topics from that comparison left for later:
  - Feature specs to write in the design stage, at the user's request: asset
    management (the global, project and character scopes of FR-1.5, tags, status,
    usage), tasks and system resources (FR-7.2, FR-7.6, FR-7.7), and comparing
    and selecting candidates (FR-1.6).
  - Details to settle in those and other feature specs: entering readings by
    phonetic notation, filtering by review state, mapping feedback on a delivery
    to sentences, export formats for scripts, relinking moved asset files,
    retention and clean-up of candidates, how data sets are built.
  - For the revision of Flow 5 after a first 3D piece: asset status and
    compatibility checks before use, settings decided once per character or
    stage, a library of reference works, automatic measurements, the offset
    between music and motion.
  - For the character flow before stage 4 and for FR-8.3 and FR-8.4: persona,
    memory and emotion of a character, driving a character from a camera or a
    video, comparing two versions of a character model.
- On 2026-11-24 the user corrected the statement of what the product is: the
  tool is built around the workflows of AI multimedia generation, not a
  multimedia editor that AI generation extends. `README.md`, `AGENT.md`,
  `docs/README.md` and `docs/01-vision.md` (opening and design principle 1) were
  reworded; the rule about connecting external tools in principle 1 is unchanged.
  PRD-NF carried the earlier wording in its opening and in principle 1 of its
  section 2.3; both were reworded the same day as v1.10. Only documents
  changed, so no tests were run.
- The user approved the plan for the evaluation of existing solutions on
  2026-11-24. It lists nineteen decisions in five groups (overall framework,
  audiobooks, images, videos, character videos), taken one at a time: sources
  are re-read, the options are put to the user, and the ruling is recorded as an
  ADR. The engine choices for images, AI video generation and voice conversion
  are only checked for feasibility in this stage and are decided before their
  own stages start. Connecting Blender (FR-6.3), FR-5.5 and FR-8 are not
  evaluated. Desk research is the default; an experiment needs the user's
  consent each time. The plan is in Traditional Chinese and kept outside the
  repository.
- 2026-11-24, first decision of the evaluation: the user accepted
  [ADR-0002](adr/0002-third-party-licensing.md) on the licensing of third-party
  engines, components, models and assets. Sources read that day: the GNU
  licences FAQ, the Apache Software Foundation's third-party licence policy, the
  SwarmUI README and the Git submodule manual (each read directly), and Google's
  third-party licence categories, the CC BY-NC 4.0 text, the Creative Commons FAQ
  and the REUSE specification 3.3 (reported by a helper and not cited in the
  record). Not read: Blender's licence page, which refused the request. With the
  decision the user added FR-7.11, an optional download of engines, models and
  assets from the interface (Should, stage 1); NFR-4 and design principle 11 now
  name assets among the downloads, and PRD-NF is at v1.11. Only documents
  changed, so no tests were run.
- 2026-11-24, second decision: the user accepted
  [ADR-0003](adr/0003-engine-module-execution.md) on how engine modules run: one
  environment per module built by uv by default; the backend server keeps each
  module running as a child process and exchanges JSON-RPC 2.0 messages with it,
  with inputs and parameters declared in JSON Schema; another host runs the same
  backend server; module code is one directory per module in the main
  repository. The record cites only pages read directly that day. Three helpers
  also reported on pixi, conda, the embeddable Python package, the Open Inference
  Protocol, BentoML, Triton, MLflow, Gradio, gRPC, OpenAPI, SwarmUI, ComfyUI,
  Ollama, Open WebUI, RunPod and Modal; those reports were leads and are not
  cited. Nothing was run. Open: whether uv provides Python 3.9 for Windows, and
  an experiment that installs one real engine into a uv-built environment and
  drives it through the exchange, which needs the user's consent before it is
  made. Only documents changed, so no tests were run.
- 2026-11-24, third decision: the user accepted
  [ADR-0004](adr/0004-backend-language-and-server.md): the backend is written in
  Python as a FastAPI application served by Uvicorn in a single process, a
  module's process tree is ended through a Windows job object, and the backend
  is a Python package installed with uv with the built interface files inside
  it. The record cites only pages read directly that day; helper reports on
  Litestar, Django, aiohttp, Quart, Hypercorn, Granian, .NET, Node.js, Go, Rust
  and ten similar projects were leads. Nothing was run. Open: the exact Python
  version, fixed when the first-stage libraries are chosen. Only documents
  changed, so no tests were run.
- Working arrangement set by the user on 2026-11-24: each decision of the
  evaluation is put to the user once, for the ruling. After the ruling the ADR
  is written and committed and the research for the next decision starts
  without a further question. Pushing, experiments that install or run engines,
  and changes to the requirements still need the user's consent each time.
- 2026-11-26, fourth decision: the user accepted
  [ADR-0005](adr/0005-job-scheduling.md): the queue is written in the backend
  with a row per task and a row per item in the tool's database, a running task
  returns to waiting on restart and skips its finished items, the graphics card
  is held by one module at a time, progress is pushed as Server-Sent Events, and
  resource figures come from psutil and nvidia-ml-py. The record cites only
  pages and source files read directly on 2026-11-24; helper reports on ten
  other queue libraries, on SwarmUI, Open WebUI, Fooocus, Immich, Paperless-ngx
  and Jellyfin, and on the graphics counters of Windows were leads. Nothing was
  run. Only documents changed, so no tests were run.
- 2026-11-26, fifth decision: the user accepted
  [ADR-0006](adr/0006-project-and-asset-storage.md): one SQLite database for the
  installation in write-ahead log mode, accessed through SQLAlchemy with Alembic
  migrations; asset files in a separate data folder under generated UUID
  version 7 names with their SHA-256 recorded; immutable outputs with the
  selection recorded separately; undo records written per editing operation;
  backup through SQLite's backup interface; packages as ZIP archives laid out as
  BagIt. The record cites only pages and source files read directly that day;
  helper reports on DuckDB, embedded PostgreSQL, other Python database
  libraries, Audacity, Kdenlive, Immich, Stability Matrix, Blender, OCFL,
  RO-Crate and C2PA were leads. Nothing was run. Open: the Python version of
  ADR-0004 must ship SQLite 3.51.3 or later (or a backported version); a helper
  reported that Python 3.15 ships 3.53.4, which was not verified. Only documents
  changed, so no tests were run.
- 2026-11-26, sixth decision: the user accepted
  [ADR-0007](adr/0007-assistant-interface.md): the interface for AI assistants
  is a Model Context Protocol server inside the backend, reached over HTTP on
  the local address; the screen's API and the tools call one layer of
  operations, where each operation declares its four natures once; operations
  that cannot be undone or send something off the machine run only after the
  creator confirms; tools are designed by task; origin is recorded from the
  entry point; the interface is off until switched on. The record cites only
  pages and source files read directly that day; helper reports on the support
  of Codex, Cursor, VS Code, Gemini CLI and Claude Desktop, on OpenAPI, Agent
  Skills and A2A, and on the servers of Blender, Figma, Canva, Unity,
  Playwright and Notion were leads. Nothing was run. Only documents changed, so
  no tests were run.
- 2026-11-26, seventh decision: the user accepted
  [ADR-0008](adr/0008-frontend-framework.md): Vue 3 with TypeScript built by
  Vite, Vue Router, Pinia, Vuetify as the component library, Vue I18n with all
  messages bundled, system fonts and bundled SVG icons, nothing loaded from a
  content delivery network. React with Ant Design also met the criteria; the
  maintainers' working knowledge of Vue and Vuetify decided. The record cites
  only pages and source files read directly that day; helper reports on Svelte,
  Solid, Angular, other component libraries, drag-and-drop libraries and the
  specialised canvas, waveform and animation libraries were leads. Not
  verified: whether Vuetify has a split panel or drag-to-sort. Nothing was run.
  Only documents changed, so no tests were run. This closes the first group.
- 2026-11-26, eighth decision: the user accepted
  [ADR-0009](adr/0009-manuscript-import.md): a manuscript is a table with one
  sentence per row, with a UTF-8 CSV file as its file form; docx, PDF and doc
  are converters into it. docx is read by the tool's own reader with lxml; PDF
  through a permissively licensed library that gives each character's
  coordinates, with grouping done by the tool; doc through LibreOffice when
  installed; sentences are split by the tool's own rules on the character
  classes of UAX #29, with a check that the joined sentences equal the
  original. The sentence table as the base came from the user. The record cites
  only pages and source files read directly that day; helper reports on other
  docx and PDF libraries, text recognition engines, other sentence splitters
  and the splitters of nine speech projects were leads. Nothing was run. Only
  documents changed, so no tests were run.
- Open, to put to the user: two experiments that install and run software and
  so need consent. One is listed in ADR-0003 (an engine in a uv-built
  environment driven through the JSON-RPC exchange); the user was asked on
  2026-11-26 whether to run it after the ninth decision and has not answered.
  The other is listed in ADR-0009 (the two PDF libraries and LibreOffice's doc
  conversion on vertical Traditional Chinese pages).
- Noted, not a requirement: exporting a manuscript as the sentence table. The
  user said on 2026-11-26 that there is no need for it yet and that it may
  serve to carry a manuscript between devices later.
- 2026-11-26, ninth decision: the user accepted
  [ADR-0010](adr/0010-speech-synthesis-engines.md): GPT-SoVITS and VoxCPM2 are
  the first speech synthesis modules and GPT-SoVITS the first fine-tuning
  module; IndexTTS-2.5, CosyVoice, MOSS-TTS and BreezyVoice are candidates
  after each has been run on the baseline hardware. A Mandarin reading is
  stored as Hanyu Pinyin with a tone number, and the interface switches between
  Zhuyin and pinyin; both points came from the user. The record cites only
  pages and source files read directly that day and the October 2026
  measurements in this handoff; helper reports on some fifteen other engines,
  on audio.cpp, on the engines other tools support, on the OpenAI-compatible
  speech endpoint, PLS and Wyoming, and on pypinyin, g2pW and the Ministry of
  Education dictionaries were leads. Nothing was run. Only documents changed,
  so no tests were run.
- 2026-11-26, tenth decision: the user accepted
  [ADR-0011](adr/0011-audio-output.md): FFmpeg runs as a separate program that
  the creator obtains; the tool joins the sentences itself and passes the audio
  to FFmpeg, which encodes and writes the tags in one run; loudness is one
  constant gain measured with `ebur128`, with a limiter only when the true peak
  would exceed the limit, and the output file is measured again after encoding;
  the default output is one channel with −16 LUFS measured on the file as it
  is. The record cites only pages and source files read directly that day;
  helper reports on the text of BS.1770-5 and EBU R 128, on the requirements of
  audiobook retailers, on the licences of the Windows builds of FFmpeg, on
  FFmpeg's way of joining listed files, on other tagging and loudness libraries
  and on six similar tools were leads. Nothing was run. Only documents changed,
  so no tests were run.
- 2026-11-27, eleventh decision: the user accepted
  [ADR-0012](adr/0012-recording-preparation-and-speech-recognition.md): noise
  and reverb removal are optional steps, off by default; the tool cuts at
  silence itself; speech recognition is a module, first faster-whisper with
  Whisper large-v3, its Chinese output converted to Traditional Chinese with
  OpenCC; after generation the tool compares text and recognised text
  character by character, treats same-sounding characters as equal through
  pinyin, and flags without regenerating. The record cites only pages and
  source files read directly that day; helper reports on separation and noise
  removal models and the licences of their weights, on other recognition
  engines and voice activity detectors, on text normalisation libraries, on
  forced alignment and on the checks of other audiobook tools were leads.
  Nothing was run. Only documents changed, so no tests were run.
- 2026-11-27, requirements added at the user's request: FR-2.4 (a manuscript
  produced from a recording of speech, each sentence with its time and
  speaker) and FR-2.5 (exporting a manuscript, one sentence per row), both
  Should, stage 1; FR-3.5 now includes keeping only a chosen speaker's clips
  from a recording of several speakers. `docs/02-user-flows.md` follows, and
  PRD-NF is at v1.12. Summarising a transcript is not included. The note above
  on exporting a manuscript is replaced by FR-2.5. Telling speakers apart has
  not been evaluated: it is an added topic of the evaluation, after the
  twelfth decision, covering both uses and both ways of doing it (grouping
  the speakers and picking one, or comparing against a sample of the wanted
  voice), with recognition of long recordings. Its record states where the
  step enters the order of preparation set in ADR-0012. Only documents
  changed, so no tests were run.
- 2026-11-27, twelfth decision: the user accepted
  [ADR-0013](adr/0013-waveform-and-playback.md): sound is played through the
  Web Audio API by one shared player, with the sentences and pauses of a
  section scheduled on the audio clock; audio for review is sent in a lossless
  form at an address that identifies one version; the backend computes
  waveform peaks; wavesurfer.js draws the waveform and the tool's own player
  makes the sound. At the user's remark, where a waveform appears, what a row
  shows and the keys are left to the feature specifications as interface
  design; the record keeps one constraint, no waveform component per row of a
  long list. The record cites only pages and source files read directly that
  day; helper reports on browser format support, autoplay rules, other
  playback and waveform libraries, the review screens of other audiobook and
  transcription tools, and keyboard conventions were leads. Nothing was run.
  Only documents changed, so no tests were run.
- 2026-11-27, added decision on telling speakers apart: the user accepted
  [ADR-0014](adr/0014-speaker-diarization.md): diarization is a module, first
  sherpa-onnx with a segmentation model converted from pyannote's and the
  CAM++ embedding model; pyannote.audio and NVIDIA's Nemotron-3-Diarization are
  candidates; a speaker for training is chosen from the speakers found or by
  comparison with samples, both from the same embeddings, with uncertain clips
  left to the creator; overlapping speech is not used for training; speakers
  are told apart before cutting; a character takes the speaker that overlaps
  it longest; long recordings are recognised sequentially. The record cites
  only pages and source files read directly that day; helper reports on a
  dozen other diarization engines and embedding models, on thresholds, on the
  handling of long recordings and hallucination, on sentence cutting, on other
  transcription tools and on transcript formats were leads. Nothing was run.
  Only documents changed, so no tests were run.
- 2026-12-03, licensing revised by the user:
  [ADR-0015](adr/0015-licence-recording-and-reporting.md) supersedes ADR-0002.
  The rules for code in the repository or in the tool's own processes, for
  engines run as modules and for downloads are unchanged. A licence is no
  longer a criterion for choosing or suggesting a module, model or asset; the
  tool records licences and, for each output, lists what went into it and the
  conditions gathered from those licences, without judging a use (new FR-1.9,
  Should, stage 1; NFR-7 and FR-5.15 reworded). The engine choices of
  ADR-0010, ADR-0012 and ADR-0014 stand; candidates set aside there only for
  their licence are open to later modules. PRD-NF was revised to v1.13. No new
  sources were read for this record. Only documents changed, so no tests were
  run.
- 2026-12-03, requirements revised by the user: everything the tool takes in or
  produces is an asset, and any asset can be the goal (new design principle 12
  in `docs/01-vision.md`; "Asset" defined in the glossary). FR-1.2 now treats
  imported, generated and edited content alike and records the assets an
  asset was made from; new FR-1.10 (Must, stage 1) covers importing a file as
  an asset and exporting any asset on its own; FR-1.9 lists licences for any
  asset, where it said each output. ADR-0015 was written before this change
  and says "output"; read it as any asset. ADR-0006 was compared and needs no
  change: the record of what an asset was made from belongs to the record
  layout it leaves to the architecture. PRD-NF was revised to v1.14. Only
  documents changed, so no tests were run.
- 2026-12-03, thirteenth decision: the user accepted
  [ADR-0016](adr/0016-image-engines-feasibility.md): image generation, control
  by a reference image, upscaling, image-to-image, repainting and LoRA
  training each have a way to run that its documentation places within 8 GB;
  no engine is chosen until stage 2 starts; the record lists what the module
  framework and the asset records must provide. Three helpers researched it
  on 2026-11-27 and the key quotations were checked in the browser that day;
  the rest of their reports are leads. Nothing was run.
- 2026-12-03, scheduling revised by the user:
  [ADR-0017](adr/0017-graphics-memory-sharing.md) replaces decisions 4 and 5
  of ADR-0005. The graphics card and system memory are budgets: a module
  declares what each way of running needs, modules that fit stay loaded
  together, and the scheduler orders waiting tasks to keep reloads low and
  the card in use, within any order the creator set by hand. FR-7.2 and
  FR-7.6 were reworded; PRD-NF was revised to v1.15. No source on scheduling
  algorithms was read. Only documents changed, so no tests were run.
- 2026-12-03, fourteenth decision: the user left the choice to the
  recommendation, and
  [ADR-0018](adr/0018-timeline-format-preview-and-output.md) was written from
  it. A timeline is stored in a format of the tool's own with integer times
  and a version number; OpenTimelineIO is an export; FFmpeg computes the
  output from a filter graph; the preview is composited in the browser with
  WebCodecs and Mediabunny; text is drawn once into images used by both; the
  timeline as a screen element is drawn by the tool. Three helpers researched
  it and the key quotations were checked in the browser that day; the rest of
  their reports are leads. Nothing was run; decoding and scrubbing on the
  baseline computer are to be measured before stage 3. Only documents
  changed, so no tests were run.
- 2026-12-03, fifteenth decision: the user accepted
  [ADR-0019](adr/0019-subtitles-format-splitting-and-timing.md). Subtitles
  are data of the tool linked to their narration sentences; SRT and WebVTT
  are written by the tool's own code, with speakers as WebVTT voice spans; a
  sentence is split at punctuation and then at BudouX phrase boundaries;
  synthesised speech divides a sentence's time by character count; a
  recording is timed by recognition and matching of the script; a forced
  aligner is left to a test before stage 3, with Qwen3-ForcedAligner-0.6B as
  first candidate. Three helpers researched it and the key quotations were
  checked in the browser that day. Nothing was run. Only documents changed,
  so no tests were run.
- 2026-12-03, sixteenth decision: the user accepted
  [ADR-0020](adr/0020-visuals-made-by-an-assistant.md). A visual made by an
  AI assistant is a web page, rendered frame by frame by a module whose first
  implementation wraps HyperFrames with its usage data turned off; a page is
  untrusted and confined in the preview and in the renderer; the tool bundles
  no animation library, and GSAP, whose licence is not open source, is
  recorded as an asset when a page uses it; the rendered visual reaches the
  timeline with transparency and ADR-0018 stands. Three helpers researched
  it, interrupted once by a usage limit and resumed; the key quotations were
  checked in the browser that day. Nothing was run. Only documents changed,
  so no tests were run.
- 2026-12-04, seventeenth decision: the user accepted
  [ADR-0021](adr/0021-video-generation-engines-feasibility.md). AI video
  generation is feasible on the baseline hardware according to documentation
  (Wan 2.2 TI2V-5B through ComfyUI; CogVideoX-2B, Wan 2.1 1.3B and FramePack
  as further candidates); no engine is chosen; a module also declares
  storage, reports progress in two levels, and states what it returned; an
  interrupted generation starts again. Three helpers researched it on
  2026-12-03 and the key quotations were checked in the browser that day. One
  helper met instructions addressed to AI tools in two pages of a GPU rental
  service and did not follow them; those pages are not cited. Nothing was
  run. Only documents changed, so no tests were run.
- 2026-12-04, eighteenth decision: the user accepted
  [ADR-0022](adr/0022-character-animation.md) and widened the requirements. A
  character is stored as glTF 2.0 with the VRM 1.0 extensions, and what they
  lack is kept in the tool's own data; a 2D character is a set of flat meshes
  bound to bones in the same form; it is drawn in the browser with three.js
  and three-vrm; motions are stored as VRM Animation; mouth shapes come from
  the reading and timing of each sentence; the automatic techniques are
  computed by the tool from time and a seed; VRM and layered PSD images are
  imported first; Live2D, the Spine runtimes and Koikatsu are not read. New
  FR-6.4 (automatic techniques of skeletal animation) and FR-6.5 (import of
  motions), both Should in stage 4, a priority the user confirmed; Flow 3 was
  extended; PRD-NF was revised to v1.16.
  Five helpers researched it in two rounds and the key quotations were
  checked in the browser that day. Nothing was run. Only documents changed,
  so no tests were run.
- 2026-12-04, nineteenth decision: the user accepted
  [ADR-0023](adr/0023-voice-conversion-feasibility.md) and widened the
  requirements. Voice conversion is feasible within the constraints and no
  engine is selected; RVC and its continuations are the evidence for a
  trained voice, and the user reported having used RVC with an acceptable
  result. FR-3.9 covers imported audio and video, speech and singing, with
  background music separated and put back. New FR-3.10 (several voices each
  converted, Could): the assistant proposed it as Could in stage 4 and wrote
  it with no stage, because the requirements define Could as evaluated after
  the five stages; the user was told of that change in the same reply.
  Telling singers apart automatically and splitting simultaneous voices stay
  in FR-8.2. Flow 3 was extended; PRD-NF was revised to v1.17.
  Helpers researched it in two rounds and the key quotations were checked in
  the browser that day. A README read by a helper carried a passage addressed
  to agents; it was not acted on. Nothing was run. Only documents changed, so
  no tests were run.
- As of 2026-12-04 every topic of the evaluation plan has a record, and the
  open rulings and the trials each record asks for were put to the user as
  one list that day.
- 2026-12-04, the two experiments the user consented to were run on the
  user's computer (RTX 3070, Windows 11); results are in the Follow-ups of
  [ADR-0003](adr/0003-engine-module-execution.md) and
  [ADR-0009](adr/0009-manuscript-import.md). No decision was overturned.
  - ADR-0009, workspace `.logs/ai-workspaces/2026-12-04-adr-0009-pdf-trial/`:
    `make_docs.ps1` wrote synthetic documents with an invisible Word
    instance; `uv run python compare.py` ran both PDF libraries
    (`out/results.json`); LibreOffice 26.2.7 was downloaded from
    download.documentfoundation.org, its SHA-256 checked, and unpacked with
    `msiexec /a` into the workspace without installing;
    `uv run python docx_compare.py` compared its docx output with Word's
    (`out/docx_compare.json`). The run favours `pypdfium2`; the user then left
    choices without a real trade-off to the assistant, and `pypdfium2` was
    recorded as the library.
  - ADR-0003, workspace `.logs/ai-workspaces/2026-12-04-adr-0003-module-trial/`:
    `uv lock` and `uv sync` built the environment from `pyproject.toml`;
    `module.py` wraps GPT-SoVITS inference and `driver.py` plays the backend
    (`run/results.json`). The first run hung for its ten-minute limit because
    standard input was left on the pipe; `probe.py 1 75` reproduces the hang
    and `probe.py 0 55` shows the correction.
  - The engine was read from the user's existing GPT-SoVITS folder, whose
    `git status` was the same before and after. No voice model, recording or
    manuscript of the user was used. Word, LibreOffice and the module left no
    process behind, and graphics memory returned to its earlier level. The
    generated audio was checked for format, length and non-silence, not by
    listening.
  - The workspaces hold about 7 GB (the environment of 5.5 GB and the
    unpacked LibreOffice) and can be deleted once the results are accepted.
- 2026-12-04: the three points the assistant had set without a ruling stay
  as written, on the same instruction: FR-3.10 is Could with no stage; the
  list of FR-6.4 is unchanged, since finger poses travel with a motion,
  facial expressions are FR-6.1 and camera movement is not part of a
  character; FR-7.6 orders tasks automatically and keeps positions the
  creator set by hand.
- 2026-12-04: the user approved the evaluation stage. ADR-0003 to ADR-0023
  are the basis of the architecture; ADR-0002 is superseded by ADR-0015.
- Next bounded task: plan the architecture stage in a new session, starting
  with `docs/04-architecture.md`, which may rely only on accepted records
  (ADR-0001). Points the records leave to this stage are in their Follow-ups;
  among them the layout of a module's declaration and messages, including
  whether a cancelled request is answered (ADR-0003), how the frontend
  obtains the backend's types (ADR-0008), the method for placing hands and
  feet and for fitting a motion to another body (ADR-0022), and what becomes
  of `d1/` and `tools/`. The plan is put to the user before any document is
  written, and no product code is written before the stage is approved.
- 2026-12-04: the user approved the plan of the architecture stage. Part one
  writes the foundation every subsystem follows: the core of the data model
  and how it is extended, the structure the five flows share, how operations
  are written for the screen and assistants alike, and how a step names a kind
  of module rather than an engine. The documents are, in order, ADR-0024
  (Python version), ADR-0025 (the shared flow structure and how it is stored),
  `docs/04-architecture.md`, `docs/05-data-model.md` and `docs/13-roadmap.md`;
  the user reviews 04 and 05 before 13 is written. Part two, after approval,
  first runs one sentence through a speech module into an asset played in the
  browser, then designs and builds one subsystem at a time, the module
  protocol first (`docs/15-module-protocol.md`).
- 2026-12-04, rulings of the user: "the design of the flows" means the shared
  structure, and `docs/02-user-flows.md` is not changed; on approval of the
  architecture stage, `d1/`, `docs/d1/`, `docs/reference-sources/` and
  `tools/d1_probe.py` leave the working tree after a local tag marks the last
  commit holding them, while `tools/voice_audition*` stays. The framework was
  agreed in conversation: each generated or imported output is one immutable
  asset with its provenance; manuscripts, timelines and presets are editable
  records with undo, and an output function (the word of 02 and 03, kept apart
  from exporting a single asset) produces the result asset from them; each
  step works on segments that hold candidates, a selection and a review
  state (names chosen later the same day, see ADR-0025).
- 2026-12-04: ADR-0024 fixes Python 3.14. uv 0.11.17 installed builds with
  SQLite 3.50.4, which fails the check of ADR-0006; uv 0.13.12 installed
  3.14.10 and 3.15.2 with SQLite 3.54.1. The check ran in
  `.logs/python-check/`; no engine was installed. OpenTimelineIO had no
  Windows package for 3.14 and is checked again before stage 3.
- 2026-12-04: ADR-0025, ruled by the user: one set of tables shared by every
  kind of work holds assets and provenance, segments, candidates, selections,
  review states and dependencies; each kind of work adds tables for its own
  content, each row referring to one segment. What needs redoing is computed
  by comparing a hash of a segment's inputs with that of its selected
  candidate. The user chose the names: a segment is what a step works on, and
  the parts of a task are subtasks (ADR-0005's items). The glossary has
  Candidate, Output, Segment, Selection and Subtask.
- 2026-12-04: `docs/04-architecture.md` and `docs/05-data-model.md` were
  written for the user's review. Choices made there on the evidence: media
  times in flicks (705,600,000 per second), the `src/nagiflow/`,
  `frontend/` and `modules/` folders, asset files under
  `assets/<year>/<month>/`, and where licence conditions come from (the
  module, the download, or the creator at import). Flow 1 was walked step
  by step against the core tables. Only documents changed; no tests ran.
- 2026-12-04: the user reviewed 04 and 05 and asked for the roadmap.
  `docs/13-roadmap.md` lists the stages with the requirements each covers,
  the subsystems of stage 1 in order with the records they rest on and the
  open points each settles, the experiments known in advance, what precedes
  stages 2 to 5, and follow-ups no subsystem takes up. Whether to record
  which output of a section was delivered, to whom and when, is listed there
  as a question for the user, not as a requirement. `README.md`, `AGENT.md`
  and the documentation index now point to 04, 05 and 13. Only documents
  changed; no tests ran.
- Next bounded task: the user decides on approval of the architecture stage.
  On approval, a local tag marks the last commit holding `d1/`, `docs/d1/`,
  `docs/reference-sources/` and `tools/d1_probe.py`; they leave the working
  tree with the handoff entries that describe only the desktop proof, and
  `README.md`, `AGENT.md`, `CLAUDE.md` and the documentation index drop what
  applies only to them. Then subsystem 1 of the roadmap, the module protocol.

The sections below predate the restart. The audiobook production request under
"Current objective" continues with the utilities in `tools/`.

## Current objective

### First production request: "我媽" audiobook (started 2026-11-10)

The user asked for an audiobook of `目標文稿/我媽/我媽_錄音版.pdf` in the yao
voice, due Friday 2026-11-13, in three steps: sentence sheet, per-sentence
audition with regeneration, then one merged file per chapter.

- The sentence sheet is `目標文稿/我媽/目標文稿分句.xlsx` in the user's OneDrive
  voice folder. It keeps the column layout of the earlier projects there and adds
  chapter, section, length, note and paragraph columns. Its text matches the PDF
  character for character, except that the bopomofo "ㄧ" used as the character
  "一" was replaced. Source typos are flagged in the note column.
- Work files are under `.logs/ai-workspaces/2026-11-10-wo-ma-audiobook/`:
  `export.py` (sheet to `segments.json`), `gpt/generate.py` (one WAV per unit,
  resumable, run from the GPT-SoVITS folder with its bundled Python),
  `assemble.py` (per-section bundle for the audition utility under `review/NN/`).
  Generation reuses the 2026-10-13 GPT-SoVITS setup: yaoV2 weights, the same
  reference clip, seed 43.
- The 2026-11-10 session generated the first section only and opened it in the
  audition utility; `gpt/progress.json`, `gpt/units.jsonl` and `review/` show how
  far generation and assembly have gone. Generating the remaining sections needs
  the user's go-ahead.
- Decisions made by the user on 2026-11-10: the reference clip is the
  "推開雅致的深色木門" slice of the yao training material; titles are read at
  0.8 speed and body text at 0.9; Taiwan readings replace mainland ones
  (`gpt/taiwan_readings.py`); pauses are evened at assembly (`pauses.py`); the
  merged output is one file per numbered section, not per chapter. Merging waits
  for the user's audition of each section. Keep a single audition window open.
- State when the 2026-11-10 session ended: every unit of all sections had been
  generated without failures (`gpt/units.jsonl`) and every section had a bundle
  under `review/NN/`. The user had auditioned sections 1 and 2 only. Section 1
  was corrected from the first round of markers (`review/01/notes-round1.json`);
  the corrected take had no new markers. Section 2 markers are in
  `review/02/audition-notes.json` and were not acted on; all four are readings:
  "姊妹" as jiě mèi, "奇葩" as qí pá, "只好藝術" with 好 as hào, and "衣服" with
  a full second tone on 服. Each is a word-level entry for
  `gpt/taiwan_readings.py`; check the other sections for the same words, then
  regenerate the affected units, reassemble, and move the old notes aside first
  because notes are pinned to the audio hash.
- 2026-11-11: the user auditioned section 3 (markers: 石頭 with an inaudible
  頭, 盡可能 read jǐn instead of jìn, 熟睡著 read zháo instead of zhe). The
  section 2 and 3 markers were fixed in `gpt/taiwan_readings.py` for the whole
  book: 姊 as jiě, 盡 as jìn except 儘管, 奇葩 as qí pá, 石頭 as shí tóu, 衣服
  with full-tone 服, 熟睡著 with neutral 著, and 只好藝術 sent to the engine
  as the homophone 止號藝術. The engine simplifies 盡 and 儘 to one character
  but leaves 著 unchanged. 74 units were regenerated; the takes from before the
  reading changes are in `units-before-readings-2/` and
  `units-before-readings-3/`. Sections 2–48 were reassembled, and the old
  markers were kept as `review/02/` and `review/03/notes-round1.json`. To find
  which units a reading change affects, compare the engine's phones for every
  unit before and after the change, and regenerate only the units whose phones
  differ. Next: the user re-auditions sections 2 and 3, then continues from
  section 4.
- 2026-11-11 correction: the first regeneration used the old 2026-10-13
  reference clip, because the user's chosen clip had been passed as an argument
  and `gpt/generate.py` still defaulted to the old one. Those takes had low,
  raspy phrase endings and are kept in `units-wrong-reference/`. The default
  now is the chosen clip, so regenerate with
  `runtime/python.exe -I <workspace>/gpt/generate.py FIRST LAST --only ID ...`
  from the GPT-SoVITS folder and no reference arguments. Before a bulk
  regeneration, regenerate one unchanged unit and confirm its hash matches the
  existing file. `gpt/generate.py --respell PHRASE=SPOKEN` tries a homophone
  for one run; `review/02-retake*/` hold the seed and homophone trials made
  with the wrong reference and can be deleted.
- After regenerating the 74 units with the chosen reference, their phrase
  endings measured like the earlier takes (share of loud frames without
  detectable pitch in the last 0.3 s of each phrase: 25% against 26%). Three
  units stayed well above their earlier takes, so they use another seed:
  `01…042` and `01…069` seed 47, `04母親的偏心044` seed 46 (candidates in
  `units-seedNN/`, the seed 43 takes in `units-seed43/`). `01…042` still
  measures 20% against 6% for its earlier take. Sections 2–48 were reassembled
  again. The user approved sections 2 and 3 after re-auditioning them on
  2026-11-11.
- Audition utility feedback from the user on 2026-11-11, while auditioning the
  "我媽" sections: the palette looks worse than a plain gray or black
  background such as Discord's; waveform labels show each unit ID and overlap
  until unreadable; each script row starts with a long unit ID of little use;
  the marker categories are too many and seem to overlap, and only a few are
  used. The user also has not yet heard VoxCPM2 with a LoRA. The user chose to
  fix the two label items before continuing; the palette, the categories and
  VoxCPM2 with a LoRA are deferred. Also deferred: the user finds it poor that
  the agent must close and reopen the window for every new bundle, and wants
  the utility to expose an API or MCP server so the agent can load bundles
  and read markers while one window stays open; launching it from the agent
  also opens an extra console window. Units are now labeled by their position
  in the script (see `tools/voice-audition.md`).
- Section 4 markers (2026-11-11) added Taiwan readings for 么 (sent to the
  engine as 幺), 屘, and 照顧 with full-tone 顧. In `01…087` the engine is
  sent 吼 for 齁 (hǒu), and its ending 嘴啦！ as 嘴，喇。 because the user wants
  two third tones: with 喇 directly after 嘴 the model reads 嘴 as a second
  tone even when the phones are both third tones. In `01…096` the quote's
  exclamation marks are sent as a full stop and a comma because they made it
  sound overexcited. Other 齁 and ～ in the book were not changed. 43 units changed phones and were
  regenerated (previous takes in `units-before-readings-4/`). Units whose
  phrase endings measured much rasper than before took the seed with the
  lowest share: `01…080` seed 47, `04…507` seed 46, `06…170` seed 45. From
  candidates the user picked `01…090` seed 46 and `01…087` seed 45; the other
  marked section 4 units keep seed 43. Seeds other than 43 are not recorded in
  `gpt/units.jsonl`, so regenerating these units needs `--seed`. Section 4 was
  reassembled with its first-round markers kept as
  `review/04/notes-round1.json`; `review/04-retake*/` were trial bundles. The
  second round (`review/04/notes-round2.json`) found quiet phrase endings; by
  the end level relative to the unit's median level the user picked
  `01…074` seed 49, `01…075` seed 47 and `01…080` seed 51, and section 4 was
  reassembled again.
- On 2026-11-11 the user approved section 4 and then stopped auditioning,
  because closing and reopening the window for every bundle was too slow. The
  user will rework the audition utility in a following session (API or MCP
  access, palette, marker categories) and then resume with section 5.
- A section 3 marker from 2026-11-11 found the 台 of 睡平台 in `01…067`
  (sentence 22) dropped. From candidates with seeds 44–48 the user picked
  seed 44; its seed 43 take is in `units-seed43/` and section 3 was
  reassembled.
- 2026-11-11, audition rework: the user found the mark-then-agent-fixes loop
  too slow and asked for fixes during audition, batch handling of repeated
  problems, and agent help only for tedious cases. A first draft of the
  [voice audition web tool](../tools/voice-audition-web.md) exists under
  `tools/voice_audition_web/`: a server in the GPT-SoVITS runtime keeps the
  model loaded and serves a page and an HTTP API; the page plays a section,
  edits single-character readings, the text sent to the engine and the pace,
  draws takes with other seeds, and selects takes. The user chose a browser
  page for this week only because it was quickest to build; a Qt window can
  do the same, and the product should get a Qt panel on the same commands.
  The user approved the direction, not the panel design: the panel is to be
  adjusted with the user on the real interface before the batch functions
  (book-wide reading rules, multi-selection, hints for suspicious units) are
  built. Checked on a scratch copy of sections 5 and 6 with the real model:
  `test_store.py` passed, an unadjusted assembly of section 5 equalled the
  `assemble.py` bundle byte for byte, requests without the token returned
  401 and with a foreign origin 403, and tone change, homophone lookup,
  generation, take selection, shortcuts, marking and pause adjustment worked
  in a muted Edge. Ruff check passed; Ruff format has not been applied. The
  first generation after loading the model differs in bytes from later ones,
  so the server discards one before its reproduction check. Workspace files
  added: `audition-web.json`, and once used `audition-state.json`, `takes/`,
  `audition-web.token`, `audition-web-url.txt`, `audition-web.log`.
- 2026-11-11, design correction from the user on that draft: the tool must
  not be bound to one engine, one assistant or this book's structure. It now
  has engine adapters under `tools/voice_audition_web/engines/` that declare
  their parameters and reading support (GPT-SoVITS is one module); a project
  file `audition-project.json` with an outline of any depth, pause names and
  roles, written for this book by the workspace's
  `build_audition_project.py`; and marks the user names, in place of fixed
  "problem" and "hand to the agent" states. Which mark asks the agent to act
  is agreed with the user in the session, not coded. After this change
  `test_store.py` passed again, the assembly of part 05 still equalled the
  `assemble.py` bundle, and readings, generation, rerolling with a changed
  speed, marks by button and key, `GET /api/marked`, pause adjustment and
  approval worked on a scratch copy in a muted Edge. The user reviews the
  interface in an Edge window with a scratch profile that the agent opened
  and left open at the user's request.
- 2026-11-11, first interface feedback from the user on that page: marks were
  edited through a prompt with comma-separated names, the generate buttons
  sat in the middle of the panel, and the waveform of the earlier Qt utility
  was gone although it is useful for a first look; the user also pointed out
  that the components had not been evaluated against the task before being
  built. The page was rebuilt from such an evaluation (what the user does
  while listening, how often, and where the control therefore belongs): a
  waveform under every sentence on one time scale per part with the playing
  position; a panel whose lower part stays in view with the takes (each with
  its waveform) directly above the generate row, which states the pending
  edits; marks added, renamed and removed in the panel, a rename keeping the
  mark on its sentences (`POST /api/marks` now takes `{marks: [{id, name}]}`);
  the note next to the marks; rarely used adjustments folded away; key G to
  generate. On further feedback the same day the play button of a take became
  a play/pause switch, and the two generate buttons became one button named
  "生成" with a count that defaults to one. The user then found that a
  reading set on 角 of 角色 in part 05 sentence 13 was still spoken as jue2
  in four takes although the take records show jiao3 was sent (sentence 12
  followed it); the agent's unverified explanation is that the engine also
  reads the characters. In response the homophone entry now replaces the
  character in the text sent instead of only setting the reading, a
  character's settings close on a second click, and the pace is shown and set
  in characters a minute through an adapter control marked `scales: "pace"`
  instead of the engine's factor. The user then pointed out that the reading
  display and the text box were still two places for one sentence and that
  the agent had again laid the panel out by the code's data instead of the
  user's task, after being told at the start not to. The two became one box:
  a text field with each reading drawn above its character; typing changes
  characters and punctuation, the label above a character sets its reading,
  and a set reading stays on its character through edits. A sweep of the page
  for the same kind of fault also made a click on a sentence waveform play
  (as on a take), removed the second approve button and the seed note beside
  the pace. The box was checked in the review Edge window on the real
  workspace without generating or saving: both text layers coincide over
  seven wrapped lines, and a set reading followed its character through three
  quick edits. Latin words carry no reading label; a reading over
  a whole word is not built, and Latin words are drawn with the wide letter
  spacing the labels over Chinese characters need. The GPT-SoVITS adapter
  finds each character in the typed text by aligning it with the engine's
  normalized text (longest common subsequence), because the engine adds
  numerals for digits, leaves out Latin words and swaps two characters before
  it looks up readings. Run of 2026-11-11 against every sentence of the book
  (1341 sentences, 63 with letters or digits): each of the 53359 Chinese
  characters got a label and none sat on a different character. The rule the
  agent now follows is in its project memory (`design-from-user-task`).
  Checked in the same window, muted and without generating or saving: a draft
  sentence with digits and English words labelled all 19 Chinese characters;
  slower by one step showed 244 to about 234 characters a minute and kept the
  reroll value; the generate row has one button with a count of 1; the play
  button of the take in use paused and resumed from the same place; a click on
  a sentence waveform selected the sentence and played; one approve button;
  no console errors. `test_store.py` was not rerun after the adapter changes
  (the store is unchanged). Decided by the user on 2026-11-11: reading
  labels over English words, with word spacing for Latin text, wait until
  after the audiobook delivery; until then an English word is changed by
  retyping it in the box. Later the same day the user reported that the year
  in "1959那年" was read with yao1 for the 1 and that a digit offered no
  reading to change. Digits now show the engine's readings above them, each
  changed like the reading of a character. Checked on 2026-11-11 against
  every sentence of the book: the 47 stretches of digits all carry their
  readings, no reading is left unplaced, and every Chinese character keeps
  its own label; in the review window, muted and as a draft only, the first
  reading of 1959 was set to yi1, stayed through an edit elsewhere, and
  rewriting the year in characters gave yi1 jiu3 wu3 jiu3 from the engine
  itself. Not checked: whether the model follows a reading set on a digit.
  Readings the engine sends for other numbers that may be worth the user's
  ear, none verified by sound: "11" as shi2 yi4 or shi2 yi2 (three
  sentences), "15年" as yi4 wu3, and the last digit of "0.01" as yi4.
  The user then reported text leaving the sentence box. Cause, reproduced on
  2026-11-11: opening the settings of a reading or the other adjustments made
  the panel's scrollbar appear, the box became 15 px narrower, the text
  wrapped onto one more line and the box kept its old height. The panel now
  keeps the scrollbar's place, and the box is fitted again whenever its width
  changes. Checked in a background tab of the review window on eight
  sentences of part 06, through opening and closing both, narrowing the
  panel, and lengthening and restoring the text: no text or label outside
  the box, no console errors.
  Checked on the scratch copy with the real
  model in the review window with page audio muted: `test_store.py` passed
  with the new rename and waveform checks, every sentence and take drew a
  waveform, generating by key, rerolling, playing a take from the middle of
  its waveform, selecting it, seeking by a click on a sentence waveform, and
  renaming, adding, refusing a duplicate and removing a mark all worked, with
  no console errors. Not checked by the agent: sound, and whether the user
  finds the new layout right; further feedback is expected.
- Helper scripts for this workflow are in the workspace's `review-tools/`;
  each states its usage at the top. `launch_audition.py` opens the utility
  without a console window when run with the base `pythonw.exe` named by
  `home` in `.logs/d1-env/pyvenv.cfg` (the environment's own `pythonw.exe`
  starts the console `python.exe`). `build_retake.py` builds a bundle that
  compares candidate takes; `dump_phones.py` lists the engine's phones per
  unit to find units a reading change affects; `creak_pairs.py`,
  `phrase_pitch.py`, `final_pitch.py` and `phrase_end_level.py` measure
  raspy, rising or quiet phrase endings; `shot_audition.py` screenshots the
  window offscreen. Trial folders that can be deleted once the user agrees:
  `review/02-retake*`, `review/03-retake`, `review/04-retake*`, and the
  workspace's `units-t5*` to `units-t9*`, `units-s4-seed*`, `units-x-seed*`
  and `units-seedNN` folders other than `units-seed43`.
- 2026-11-12: the user decided that 嫉 is read ji4 throughout the book (as in
  嫉妒), so `gpt/taiwan_readings.py` maps 嫉 to ji4 and the audition server
  was restarted to load it; `POST /api/readings` then gave ji4 for 嫉 in
  `02母親的廚藝013` and `04母親的偏心232`. A plain regeneration of those two
  units returned the old take 000 without generating, because the server
  reuses a take whose text, parameters and overrides match the request and
  the reading table is not part of that comparison. Requested again with an
  explicit 嫉 ji4 override, both got take 001 (seed 43, other parameters as
  take 000), now in use and shown as changed and not heard. Not checked by
  ear. On the user's request the server was then fixed: with an adapter
  that reports readings, an equal request reuses a take only when the
  readings the adapter would use now (`recorded_readings`) equal those
  recorded with the take, so a reading table change, or a take registered
  without recorded readings, leads to generation. Checks: the dry readings
  equalled the recorded readings of all 56 takes that record them; a script
  with a stand-in engine and workspace passed reuse, no reuse without
  recorded readings, generation after a table change, and reuse without
  reading support; after a restart, a request equal to take 001 of
  `02母親的廚藝013` returned 001 without adding a take. Ruff check passed.
  Not run on the real model: the generating branch after a table change.
- 2026-11-12: the user could not enter the reading ㄅㄧㄚˋ. The reading box
  accepted only pinyin, and bia is missing from the engine's syllable table,
  so both `bia4` and `ㄅㄧㄚˋ` were refused with `Unknown reading`. The
  GPT-SoVITS adapter now also accepts bopomofo and builds a syllable missing
  from the table from an initial and a final the table uses (bia from b and
  ia); see the adapter section of the tool document. Checked without the
  model: eleven pinyin and bopomofo inputs gave the expected symbols, and
  ㄅㄧㄛˋ was refused with a message that the engine cannot spell it.
- 2026-11-12: the user decided that 高麗菜 is read gao1 li4 cai4 throughout
  the book, so `gpt/taiwan_readings.py` lists it as a word reading; 高麗
  alone keeps li2. After a server restart `POST /api/readings` gave li4 in
  `02母親的廚藝056`, the only unit with the word. A plain request with the
  parameters of its original take (seed 43, no overrides) then generated
  take 001 with gao1 li4 cai4 instead of reusing take 000, which confirms
  on the real model that the reuse fix above generates after a table
  change; take 001 is in use, shown as changed and not heard, not checked
  by ear.
- 2026-11-12: the user decided that 阿公 is read a2 gong1 and 阿嬤 a2 ma4
  throughout the book, as the user had already set by hand on three units
  (`02母親的廚藝013`, `047`, `051`); both are word readings in
  `gpt/taiwan_readings.py`. After a restart `POST /api/readings` gave these
  readings for all 30 occurrences in the 20 units that contain the words.
  The takes in use of those three units already have them; the other 17
  units predate the change, two of them (`02母親的廚藝048`, `049`) in the
  approved part 08. At the user's request all 17 were regenerated.
- 2026-11-12, first delivery: the user had checked chapters 1 and 2
  (parts 01 to 11) and, short of time, asked to deliver the whole book now
  with a note that only those two chapters were checked; the rest will be
  checked later. All 48 parts were assembled through `GET /api/part/audio`
  (takes in use, gain and pauses) and encoded to
  `生成結果/我媽/NN我媽（…）.m4a` (AAC 192 kbit/s, 48 kHz stereo, as the
  earlier projects there; title, album and track tags), about 219 minutes
  in all. Checks: every file decodes, each m4a has the length of its
  assembled WAV, and the unit files of all 73 units with a chosen take
  equal that take. Six sentences of chapter 2 were regenerated for reading
  changes after the user's check and are not yet heard (parts 07, 08 and
  10 for 嫉妒 and 阿公/阿嬤, part 09 for 高麗菜). A later re-delivery
  overwrites these files only after the user agrees.
- 2026-11-12: the user could not set 熟 to shou2 in `03母親的理財041`. The
  server accepted the reading, but the page offered only the tones of the
  current syllable. The reading settings now also list the readings
  `GET /api/character` returns for the character. Checked in Edge on that
  unit: the settings showed ㄕㄨˊ and ㄕㄡˊ, and choosing ㄕㄡˊ set the
  override shou2. The user then decided that 熟 is read shou2 throughout the
  book, since Taiwan speech almost never reads it shu2; it is a character
  reading in `gpt/taiwan_readings.py`. After a restart `POST /api/readings`
  gave shou2 in all 11 units with 熟, and all 11 were regenerated with the
  parameters of their take in use: take 001 of each is in use, records
  shou2, and is shown as changed and not heard. Three of them are in the
  delivered and checked parts 03, 08 and 11, so the first delivery still
  has shu2 there.
- 2026-11-12: in `03母親的理財047` (part 13) the model never speaks the
  opening clause 我的實驗結果出爐. Transcribed with the paraformer model
  shipped with GPT-SoVITS, takes 000 to 003 and test takes 006 to 018 start
  at 果然 (other seeds, temperature 0.7, top_k 5, speed 0.9, other commas);
  the readings of the clause are correct, and the clause alone (015) is
  spoken. Takes that contain it: 005 (full stop after the clause, seed
  44), 019 (於是 added in front), 020 (。 in front) and 022 (…… in front);
  the recogniser heard 出爐 as 出，如 in 005, 020 and 022, which needs the
  user's ear. Test takes 004 to 027 are not in use. Whether other units
  drop an opening clause is unknown. Cause tests, seed 43 unless noted:
  with 當然 for 果然 the clause is spoken (024; seed 45: 025); with 成績
  for 結果 it is still dropped (026); the first two clauses alone are
  spoken (027). The trigger is therefore not identified; a repeated
  syllable is consistent with 024 to 026 but not with 027.
- 2026-11-12: the user decided that 差 is mostly read cha1 in Taiwan, not
  cha4. `gpt/taiwan_readings.py` gained `READING_SWAPS`, which replaces a
  reading only when the engine chose the listed one, so 差 cha4 becomes
  cha1 while chai1 (出差, 兼差) stays. After a restart the 13 units read
  cha4 before now read cha1, and the four units with cha1 or chai1 kept
  them. The 13 were regenerated with the parameters of their take in use
  and the new takes put in use, shown as changed and not heard, except
  `03母親的理財047`: the user had put take 020 (。 in front) in use, which
  still has cha4, so take 028 repeats it with cha1 and is not in use; the
  recogniser hears its opening clause.
- Open items: auditioning resumes at section 5; the note label for
  sentences cut at a comma in the sheet is to be reworded once the user closes
  the file in Excel (rewrite only that column if the user has edited the sheet);
  the merged files go to `生成結果/我媽/` as one m4a per section, named like
  the earlier projects there. The sentence-splitting scripts and the extracted
  PDF text are in `segmentation-scripts.tgz` in the workspace. Deferred by the
  user on 2026-11-11: whether the other 齁 in the book should also be sent as
  吼 (hǒu), as in `01…087`; decide when it comes up in the audition or before
  the final merge. Also deferred on 2026-11-11, to be raised only after the
  audition utility rework: whether ～ in the book should be sent as a comma
  so the pause is audible (as in `01…087`); whether to move the console-free
  launch into the repository; whether to delete the trial folders listed
  above; and committing the audition utility files under `tools/` and this
  handoff.

The latest bounded audition-tool update adds **draggable point markers and icon
actions**. Waveform-bottom diamond handles can be selected or dragged. Dragging
pauses playback and previews the new time; release atomically saves the time and
matching review unit while preserving marker ID, audio identity, category and
note. Escape cancels; failed saves restore the original marker and seek target.
The gesture clamps to the native audio duration. Playback/pause, backward/forward,
mark and delete buttons now have icons, tooltips and accessible names.

The user found accidental category changes caused by the mouse wheel. Collapsed
take/category dropdowns now ignore wheel input even when focused; explicit popup
selection remains available. The user corrected the first GPT-SoVITS marker at
25.724 seconds to pronunciation rather than delivery. After normally closing the
old window to flush edits and acquiring the note lock, that one category was
corrected. Verification confirms every other field and the second marker at
42.551 seconds remained unchanged; both notes have no explanatory text yet.

Eight focused tests and Ruff check/format passed. Independent Windows UI checks
verified handle selection, preview without writes, cross-unit drop, identity/note
preservation, audio endpoints, Escape, failed-save restoration, reopen, wheel
guards, intentional dropdown selection and icon transport behavior. Screenshots
were inspected and audio hashes preserved. Evidence, earlier failing test cases
and user-note backups are under
`.logs/ai-workspaces/2026-10-13-audition-ui-02/`. Two initial GUI-check assertions
were corrected (a target in a between-unit gap and popup test input), before the
successful result. These were not passing checks.

The visible test windows interrupted the user's input. Subsequent UI verification
must use an offscreen Qt platform and separate notes while the user is working.
The actual utility was restarted with `--minimized`, without foreground
activation. `user-window-minimized.json` confirms its note-lock owner's window is
minimized and the verification did not change foreground focus. The user can
restore it from the taskbar. No force-kill, new voice generation, engine change,
commit or push occurred. The utility remains a preliminary experiment aid.

### Initial audition utility (2026-10-13)

The immediate need is **timestamped audition of the existing voice experiment**.
On 2026-10-13 the user found the passage's GPT-SoVITS seed 43 take best and stable,
with small areas still needing polish. VoxCPM2 seed 43 was poor, including
mispronunciation of "飯糰" and "雨勢"; seed 44 improved but still mispronounced
some words. Both had audible delivery changes that the user did not regard as
a quality benefit. `review.json` records this bounded feedback without invented
timestamps or a quantified reroll rate. The prior unequal-training and small
sample limits still apply; these judgments do not settle engine-wide ability.

The new [Qt audition utility](../tools/voice-audition.md) reads this experiment's
pinned WAVs and provides click-to-seek waveforms, six script units, native
millisecond position capture, take switching within the same unit, problem
categories and editable notes. Marking pauses playback; point markers and notes
save to a separate `audition-notes.json`, with audio/script identity checks,
atomic writes, external-change protection and a Qt lifetime single-writer lock.
Reopening restores annotations; source audio and production approvals are not
mutated. It uses the existing D1 PySide6 runtime and Reina palette as a local
experiment utility, not an additional product frontend or production provider.

Six focused storage/mapping tests and Ruff check/format passed. Visible Windows
Qt checks loaded all three actual WAVs, advanced the playback clock, sought via
waveform/script/markers, captured an M shortcut marker at 3456 ms, verified
auto-save and text-entry shortcut isolation, switched unit-relative positions,
reopened notes, deleted a test marker and blocked a duplicate writer. Normal and
920×740 logical-pixel screenshots were inspected; compact controls do not overlap.
Test playback was muted, so clock/decode evidence is not an acoustic audition.
All three complete audio hashes remained unchanged. Test notes are separate
from user notes. The first UI-check failure was a test-cursor placement mistake,
corrected before successful runs; initial sandbox temporary-file errors and
evidence are not passing checks.

The saved Traditional Chinese plan, test notes, logs, visible checks and images
are under `.logs/ai-workspaces/2026-10-13-audition-ui-01/`. Only the new utility,
its store/tests/usage guide and the existing handoff are tracked changes. No
engine adjustment, new generation, training, install, migration, commit or push
occurred in this tool slice. Full D1/product integration and Session 4 acceptance
are not claimed. Next: collect localized human observations with this tool before
choosing another engine experiment.

The user-facing utility window was launched with GPT-SoVITS seed 43 selected and
left open intentionally for audition. `user-window-visible.json` verifies the
visible NagiFlow window belongs to the note-lock owner. This retained window is
user-controlled; proof windows have closed. No synthetic test annotations were
inserted into the user sidecar.

### Passage comparison preparation (2026-10-13)

This voice study is a **preliminary assessment**, as explicitly clarified by
the user on 2026-10-13. The preceding short-sentence trials use one reference
and two authored texts. Preserve per-take listening observations without
treating them as engine-wide conclusions or ruling out other references,
settings or LoRA.

The user approved a newly authored audiobook passage on 2026-10-13 for the next
bounded comparison. The exact text and six fixed review units are saved under
`.logs/ai-workspaces/2026-10-13-audiobook-passage-01/`. GPT-SoVITS uses trained
yaoV2 weights and seed 43; VoxCPM2 uses the same reference without LoRA, the exact
preferred calm narration instruction and seeds 43/44. Each unit is generated
independently using one voice for both narration and dialogue. Complete takes
preserve native samples/rates and add only 250 ms between units, with
individual candidates retained. This tests an assembled audiobook workflow;
it does not qualify single-request long-form coherence or character casting.

All eighteen generated units passed finite/non-silent decode checks, and the
three assembled PCM16 mono WAVs preserve their unit samples byte-for-byte with
fixed gaps. VoxCPM2 seed 43 lasts 62.21 seconds (48 kHz), seed 44 lasts 53.73
seconds (48 kHz), and GPT-SoVITS seed 43 lasts 57.47 seconds (32 kHz). Their total
unit generation times were 75.34, 84.63 and 24.47 seconds, excluding respective
runtime initialization of 39.47 seconds for VoxCPM2 and 26.79 for GPT-SoVITS.
Peak Torch allocation was 5895.6 MiB for VoxCPM2 and 1295.3 MiB for GPT-SoVITS;
these figures exclude other GPU allocations. Both owned processes exited 0.
No retry, denoise, gain adjustment, crossfade, time stretch or resampling was
applied. Different native rates/loudness and unequal training remain comparison
limits; seeds are not equivalent across engines.

`script.txt`, shared `manifest.json`, engine inputs/results/logs, all units,
complete takes, assembly/verification scripts and `checks.json` retain the
experiment evidence. `review-guide.md` maps six units to each take's time ranges;
`review.json` initially left human quality/reroll judgments unset. Verification confirms
all eighteen unit hashes, the three assembly hashes/bytes, the ten earlier audio
hashes, original reference/yaoV2 weights and the original GPT engine config.
The subsequent user audition is recorded above; no quantified reroll rate,
automated ASR/text-fidelity validation, production provider integration or full
Session 4 acceptance is claimed. No
additional installation, model download, training, cloud upload, commit or push
occurred. Only the handoff is a tracked change; experiment artifacts remain
under ignored `.logs/`.

### Previous short-sentence VoxCPM2 trials (2026-10-13)

An authorized **VoxCPM2 comparison smoke test** passed its local generation and
signal/decode checks on 2026-10-13. Four short samples reuse the preceding
GPT-SoVITS reference/transcript and authored texts: hi-fi narration, instructed
calm narration, uninstructed dialogue and instructed restrained-angry dialogue.
On 2026-10-13 the user auditioned these samples and preferred
`narration-controlled43`, finding it comparable to GPT-SoVITS despite no LoRA.
`narration-hifi43` sounded slightly worse, and `dialogue-restrained42` had poor
quality. `dialogue-neutral42` was good overall with a slight mainland Mandarin
accent toward the end. These judgments identify a preferred comparison sample;
they do not qualify general quality, emotion reliability or audiobook reroll cost.

The isolated `.logs/voxcpm2-env/` uses Python 3.13.13, VoxCPM 2.0.3, Torch /
torchaudio 2.11.0+cu130, Transformers 5.19.0 and SoundFile 0.14.0. The installer
reused cached Torch and installed dependencies without changing D1, GPT-SoVITS or
Forge. Inference uses the existing VoxCPM2 snapshot
`bffb3df5a29440629464e5e839f4d214c8714c3d` offline on RTX 3070 in bfloat16.
This exact runtime is empirically tested; it does not qualify other combinations
or override the older README's Python recommendations.

All four outputs are finite, non-silent PCM16 48 kHz WAVs, lasting 8.00, 6.40,
7.04 and 5.92 seconds. Generation took 30.36, 16.47, 18.58 and 16.06 seconds;
runtime/import/model initialization took 82.76 seconds. Peak Torch allocation
was approximately 5.59 GiB; observed total GPU usage during generation was
7876 MiB, including other activity. Compile acceleration, denoising, normalization
and automatic retries were disabled. Seeds use explicit Python/NumPy/Torch RNG
initialization because the released 2.0.3 API lacks a seed argument.

The experiment is under `.logs/ai-workspaces/2026-10-13-voxcpm2-basic-01/`, with
inputs/results, four WAVs, runner, engine log and dependency freeze/install log.
The hi-fi mode uses reference plus transcript; style instructions use reference
only, following the documented mode distinction. GPT-SoVITS's baseline uses
trained yaoV2 weights while VoxCPM2 uses reference conditioning without LoRA, so
this is a practical workflow comparison rather than equal-training model ranking.
Original reference and GPT output hashes are preserved, and the owned process
exited 0. No speech model download, training, cloud upload, upstream WebUI/server,
application provider implementation, workspace migration, commit or push occurred.
The bounded follow-up under
`.logs/ai-workspaces/2026-10-13-voxcpm2-basic-02/` probes two short instructions:
Taiwan Mandarin with a plain delivery, and Taiwan Mandarin with mild displeasure.
Both reuse the neutral dialogue's text, reference, seed 42 and inference settings;
only the instruction prefix changes. Both outputs passed finite/non-silent decode,
PCM16 mono 48 kHz and SHA-256 checks; they last 7.20 and 6.40 seconds and took
10.95 and 7.66 seconds to generate. Initialization took 17.57 seconds, with peak
Torch allocation about 5.59 GiB. The owned process exited 0, and all preceding
GPT-SoVITS/VoxCPM2 output hashes and the reference remain unchanged. Regional
accent control and the reason for the earlier restrained-dialogue failure remain
empirical questions. On 2026-10-13 the user found both follow-up outputs
unsatisfactory, describing some vocal fry or breathy delivery. Preserve these
reviewed candidates; neither is a preferred replacement in this small trial.
The instructions share the Taiwan Mandarin phrase but also change other delivery
terms, so the cause is not isolated. No additional runtime/model installation, LoRA training or
production integration occurred.

The latest bounded instruction-transfer probe is under
`.logs/ai-workspaces/2026-10-13-voxcpm2-basic-03/`: one dialogue sample reuses the
exact instruction from preferred `narration-controlled43`, with the original
dialogue/reference/seed 42/settings unchanged. This checks whether the preferred
narration direction transfers to dialogue; it does not assert an accent fix or
broader emotion reliability. The 6.08-second PCM16 mono 48 kHz output passed
finite/non-silent decode and hash checks; generation took 14.90 seconds after
38.82 seconds of initialization, with 5611.1 MiB peak Torch allocation. The owned
process exited 0. All retained output hashes and the reference remain unchanged.
On 2026-10-13 the user described this take as average and slightly odd. Retain
controlled narration and uninstructed dialogue as the current preferred
comparison inputs, without generalizing their settings to other passages.
Accent/emotion control, unwanted vocal events and long-form consistency remain
open assessment areas. These takes neither establish nor disprove broader
prompt reliability or the benefit of LoRA. No further generation was performed
when recording this feedback.

### Previous GPT-SoVITS smoke test (2026-10-13)

An authorized **basic legacy audiobook smoke test** passed on 2026-10-13 using
one approximately six-second audio/transcript pair and the supplied yaoV2 GPT /
SoVITS weights. The existing GPT-SoVITS runtime generated two takes of an authored
Chinese narration sentence (seeds 42/43) and one authored dialogue sentence.
No new speech runtime, model download, training or cloud call was needed.

The three PCM16 32 kHz WAVs decode as finite, non-silent signals and last 6.94,
7.06 and 5.70 seconds. Observed generation times were 11.97 seconds for the first
take and 4.14/3.00 seconds afterward; model initialization took 25.33 seconds.
Torch's peak allocated device memory was approximately 1.26 GiB, not total GPU
usage. Different seeds yielded different files; this is not a reroll-rate or
determinism qualification. On 2026-10-13 the user auditioned all three outputs
and found the basic results broadly acceptable: narration-seed43 was slightly
better than narration-seed42, and dialogue-seed42 was slightly odd but acceptable.
Retain narration-seed43 as the preferred comparison sample, without treating
seed 43 as generally superior. The dialogue issue has no diagnosed cause.
This is bounded human smoke-test acceptance; no ASR/text-fidelity, systematic
emotion, unwanted-vocal-event or long-form quality qualification was performed.

Inputs and scripts, separate experiment config, engine log, outputs and
`result.json` live under `.logs/ai-workspaces/2026-10-13-basic-voice-01/`.
Hashes confirm the selected original audio, both weights and original engine
config stayed unchanged. Source/transcript are from the user-authorized old
materials; the reference speaker is not asserted to be the user's own voice.
The test ran the underlying TTS class directly, without the upstream WebUI or
server, and its process exited 0. The initial sandbox strict-path failure was
followed by an approved OS-access run. NagiFlow's production speech port/provider,
own-voice acceptance, VoxCPM2/LoRA and cross-engine quality comparison are still
unqualified. No application code, existing workspaces, commit or push changed.

### Previous environment evaluation objective (2026-10-13)

NF-28 Session 4 has begun with **environment evaluation and market research only**
on 2026-10-13. No production speech provider or real-generation acceptance is
delivered. The dated inventory, primary-source URLs, findings, limits and next
comparison are retained in
`.logs/ai-workspaces/2026-10-13-session4-preflight-01/research.json`.

The user's audiobook baseline is GPT-SoVITS. Evaluation must measure emotional
direction, voice consistency, unexpected laughter/breathy output, rerolls and
human review/edit time. Engine/model technology belongs behind NagiFlow's own
contracts and production workflow; upstream project structure/UI is reference
only. Singing is an advanced extension: existing-performance voice conversion
and lyrics/score-conditioned singing generation remain distinct capabilities.

Observed hardware: RTX 3070 with 8 GiB VRAM and about 47.7 GiB physical RAM.
GPT-SoVITS's Python 3.9.13 / Torch 2.0.0+cu118 recognizes the GPU; model inference
is untested. VoxCPM2 cache files are present but no qualified runtime is installed.
RVC's retained venv cannot launch because its configured Python 3.10 executable
is missing. No listeners were observed on the eight known speech ports; this is
not a claim about every possible service. D1 remains free of tensor/TTS packages.

The research shortlist retains exact GPT-SoVITS inputs as a baseline and evaluates
VoxCPM2 cloning/LoRA and IndexTTS-2.5 emotion/phonetic controls as challengers.
Qwen3-TTS 0.6B Base and Fun-CosyVoice3 0.5B are memory-oriented alternatives;
Base cloning and instruction-driven stock voices must not be conflated.
Official VoxCPM2 estimates put inference near 8 GB and LoRA near 20 GB under its
documented training settings; reduced-batch 8 GB training is not qualified.
Current cloud candidates include Eleven V4, Sonic 3.6, Gemini 3.8 Flash TTS,
Inworld TTS-2 and Fish S2.1 Pro. English controlled-voice arena rankings are not
evidence of Taiwan Mandarin quality or lower audiobook reroll cost.

Next: explicitly select creator reference/transcript and the baseline profile,
qualify isolated runtimes, then compare fixed passages with retained failed takes
before deciding adoption or LoRA training. No engine install/update/start, model
load/download, private recording access, inference, training, cloud submission,
commit, push or user-workspace change occurred in this evaluation.

### Previous workspace UI objective (2026-10-12)

NF-28 **Session 3 is complete within its bounded workspace UI acceptance** on
2026-10-12. [The Session 3 record](d1/2026-10-12-ai-workspaces-ui.md) owns exact
commands, visible Windows evidence, retained failures and limits. Edit, Models
and Assets share the existing Qt/MLT studio and Reina Theme. Narration controls
invoke Session 2 public handlers; project/clip origin, selections, scroll and
pending text survive page changes and writer/GUI restart. External revisions
preserve drafts and require explicit resolution. Stale/test-only candidates
retain their identity and cannot become approved replacements.

Models separates pinned model references, fixed voice inputs and execution
modules; unavailable dataset preparation, training, evaluation and publication
entries explain their missing implementation. Shared tasks show actual jobs,
states/errors/artifacts and labeled test evidence; unknown resource/progress/ETA
and total elapsed time stay unknown. Schema 3 has only small additive read-only
job summary/inspection fields. There is no new writer, provider or second frontend.

Actual starting Git state was clean at `49fccad`, with `73038ba` / `69dba37`
preceding it. The snapshot/plan/logs/diff live under
`.logs/ai-workspaces/2026-10-12-session-3-01/`. Final D1 regression: 103 passed;
Ruff check/format (existing desktop exclusion) and affected QML lint passed.
`visible-06/check/result.json` records 16 interaction groups on the visible
Windows platform, including real MLT preview/export and compact controls.
`visible-06/reopen-result.json` verifies restarted writer/GUI data, both drafts,
origin/page and actual QML text/scroll restoration. Normal/compact screenshots for
all three pages are linked in the record. The synthetic fixture is explicitly
`test_only`; production contains no synthetic speech installation.

Work stops at Session 3. Real own-voice generation still requires the qualified
engine/API/model environment and explicitly selected creator reference/transcript
for Session 4. Voice registration is an advanced contract JSON entry; guided
input setup, real training, narration insertion/replacement, full D1 and a new
package are not delivered. Existing review workspaces/packages/shortcuts remain
preserved. No migration, download, training, commit, push or publication occurred.
All proof-owned processes have stopped; fresh synthetic workspaces/evidence remain.

### Session 3 commit planning (2026-10-13)

The user requested grouping the remaining work into commits. The
[Session 3 commit plan](d1/2026-10-13-commit-plan.md) defines two sequential
groups: job/context queries, workspace and inspector drafts plus consumer tests;
then complete QML/desktop integration, visible proof tools and documentation.
Existing history stayed intact. At planning time HEAD was `49fccad` and the
index was empty.

All pre-planning source/document hashes match the Session 3 accepted version.
The isolated first tree passed 102 tests with one optional matching-binary case
skipped because its package was not copied; the final source passed all 103,
including that binary case. Both trees passed Ruff checks/format (the first keeps
the untouched desktop exclusion); affected final QML lint passed. Initial sandbox
path/pipe failures and successful OS-access retries are retained under
`.logs/commit-planning/2026-10-13-session3-plan/`. No visible GUI/native proof was
rerun, and no stage, commit, push, packaging or Session 4 implementation occurred.

### Session 3 local commits (2026-10-13)

The user subsequently authorized executing both planned commits. The workspace
data/draft foundation is `e3ff9f4`; the following desktop integration commit
contains QML, desktop wiring, proof tools, Session 3 evidence and this handoff.
Git history provides the second identity without a self-referential hash here.
The two groups retain the plan's complete-file boundaries.

Pre-stage checks matched every planned file to the tested hashes. Staged and
committed Git blobs were checked against the working files, with normal Git
line-ending conversion. Source stayed unchanged; only the plan and this handoff
received execution records, whose local links and whitespace were checked.
The already verified first-tree 102-pass/one-skip and final 103-pass results,
Ruff and QML checks remain applicable; no identical suite or visible/native proof
was rerun for this commit-only task. Execution snapshots, diffs and commit
verification records are under `.logs/commit-execution/2026-10-13-session3-01/`.
No push, tag, publication, packaging, model run or workspace migration occurred.
The next implementation slice remains NF-28 Session 4.

### Previous narration persistence objective (2026-10-12)

NF-28 **Session 2 is complete within its persistence/command boundary** on
2026-10-12. [The Session 2 record](d1/2026-10-12-narration-persistence.md)
owns actual commands, evidence, failure injections and limits. New schema-3
workspaces expose narration v1 script/scene/profile/generation/candidate/review/
selection handlers through the single writer, CLI and typed MCP stdio tools.
The explicit `core --workspace-schema 3` entry keeps the schema-2 default and
matching review binary usable; no existing review workspace or live data changed.

Immutable source/profile history, verified fixed model/reference/settings inputs,
read-only staged references, durable receipts and pre-dispatch intent/attempts are
implemented. Unknown work reconciles the same attempt without submission; output
validation and publication deduplicate candidates and preserve explicit selection.
Public project summaries retain bounded revision/selection/review history. Missing
speech installations report unavailable while stored scripts/profiles/candidates
remain readable. Production bootstrap installs no synthetic speech engine.

Observed verification: the complete D1 suite passed, including real CLI/pipe/MCP
parity and schema-3 reopen without a speech installation. The retained schema-2
Reina package created/reopened a new fixture and refused schema 3 without changing
its files. Exact final counts/checks are in the Session 2 record and
`.logs/ai-workspaces/2026-10-12-session-2-183920/`; modified-file snapshots, scoped
diffs and preservation hashes are retained there. No commit, push or publication
occurred during that implementation session.

Work stops at Session 2. Session 3 (workspace UI) is the next bounded stage when
requested. Timeline insertion/compiler/replacement remains Session 5;
`narration.replace.preview` / `narration.replace` are unimplemented and absent from
runtime discovery/MCP. Unsupported sidecar saves are blocked. Non-null
pronunciation-artifact/origin links need their retained artifact handler before
admission. Real own-voice generation still needs the Session 1 qualified engine,
verified model/runtime and explicitly selected creator reference/transcript; no
human voice-quality acceptance or full D1/package qualification is claimed.
All test cores, MCP adapters and matching-package fixture processes were stopped;
new synthetic workspaces/evidence are retained. Existing review instances retain
their original lifecycle. No model download, training, UI or service changes.

### Local commit organization (2026-10-12)

After Session 2, the user authorized the [three-stage commit plan](d1/2026-10-12-commit-plan.md).
The desktop foundation is `69dba37`; the narration v1 contract is `73038ba`.
The following persistence/transport commit groups the schema-3 implementation,
generated availability metadata, tests and this updated handoff. Git history
provides its identity without requiring a self-referential commit hash here.
Execution evidence is retained under `.logs/commit-execution/2026-10-12-01/`.

The reconstructed first two versions passed 36 and 67 tests, respectively, plus
lint, format and schema reproduction checks. Persistence source matches the
Session 2 version with 94 passing tests; only this handoff received an additional
documentation update. Snapshot versions were staged without restoring the current
working files. Existing workspaces and ignored data remain outside these commits.
No push, tag, publication or migration is part of this local commit operation.

### Previous narration contract objective (2026-10-12)

NF-28 **Session 1 is complete within its contract/preflight boundary** on
2026-10-12. The user authorized only that session, preserving all existing
uncommitted work and review workspaces. [The Session 1 record](d1/2026-10-12-narration-contracts.md)
owns actual results and engine prerequisites;
[narration v1](../d1/contracts/narration-v1.md) owns the executable data/operation/
lifecycle/timing rules. No Session 2 persistence or runtime handler was started.

Delivered: script/segment/source mappings, optional scene links, fixed voice/model/
reference/settings revisions, intents/attempts, candidates, separate human review
and logical selection, stable timeline occurrences/captions and expiring replacement
impact. The catalogue's operations remain `implemented: false` pending Session 2.
Schema generation preserves media v1; new persistence reserves schema 3 and
required narration/occurrence features. Current core/schema-2 review data is unchanged.

Observed verification: 31 narration tests and the full 67-test D1 suite passed;
Ruff check and format (existing desktop exclusion) passed. Nine media schemas
retain baseline bytes; 38 narration schemas regenerate consistently, and positive/
negative fixtures plus two independent synthetic speech-port implementations pass.
Evidence/snapshots/logs/scoped diff are in
`.logs/ai-workspaces/2026-10-12-session-1-174902/`. Earlier sandbox/temp/schema-root
failures are retained and the final suite uses a fresh local basetemp with approved
OS access. No QML/native/package/real-generation proof was rerun or claimed.

Read-only preflight found a VoxCPM2 cache and existing GPT-SoVITS/RVC installations,
but no qualified callable own-voice path. Known loopback ports timed out; this
does not establish service absence. D1 has no speech/tensor runtime installed;
VoxCPM requires an isolated qualified environment/API and verified model bundle.
Creator voice sample/transcript has not been explicitly selected. No model was
loaded/downloaded, no private recording opened and no generation/training started.
Test cores belong only to fresh fixture workspaces; review/engine instances were
not started or changed. No commit, push or publication occurred.

### Previous planning objective (2026-10-12)

The user asked whether the three-workspace/own-voice round trip can be completed
within one session, authorizing implementation if suitable or a saved handoff plan
otherwise. Inspection of the current media-only contracts, core schemas and studio
confirmed that generation contracts, durable script/candidate data, provider
integration and synchronization still need separate bounded work. The chosen
outcome is the saved [NF-28 execution plan](28-ai-workspaces-execution-plan.md),
with sequential contract, core, UI, real-generation and synchronization/package
stages. The plan uses Traditional Chinese for the user's saved-plan preference;
implementation docs/code retain English. No implementation stage was started.
The next session starts with NF-28 Session 1 and rechecks the actual tree/evidence.

Plan-document verification: 65 local links across the plan, index and handoff
resolved; the five sequential stage sections, code fences and whitespace checks
passed. The scoped diff/snapshot is retained under
`.logs/docs/2026-10-12-ai-plan-diff.txt` and
`.logs/docs/2026-10-12-ai-plan-before/`. No application tests or model runs were
performed for this documentation-only task.

### Workspace conclusions recorded (2026-10-12)

On 2026-10-12 the user requested recording the discussion's conclusions in the
existing project documents. This is documentation work only. NF-13 now defines
Edit, Models and Assets as the three primary media-production workspaces and
records the own-voice teaching-video workflow. NF-18 owns optional scene links;
NF-07 separates text, synthesis/review units and caption timing; NF-19 records
trial-first optional customization and model/engine/tool distinctions; NF-20
records local replacement impact. NF-02 and the documentation index point to
these requirements; NF-22 extends E02/E04/E09 acceptance expectations without
claiming execution. Existing studio/code/runtime evidence remains unchanged.

The recommended next design slice is one passage of own-voice narration:
generate, compare/select, insert into the timeline, regenerate one sentence and
review synchronization impact. Models should show data preparation, training and
evaluation as the related reusable capability lifecycle. This recommendation
does not authorize implementation or replace existing D1/release proof gates.

Documentation verification on 2026-10-12: local links in the changed documents
resolved, requirement IDs were unique, whitespace checks passed and the scoped
before/after diff was inspected. The retained snapshot/diff is under
`.logs/docs/2026-10-12-workspaces-before/` and
`.logs/docs/2026-10-12-workspaces-diff.txt`. No application tests, generation or
training were run; no code, runtime, commit or publication changed.

### Previous studio implementation objective (2026-10-07)

The user rejected the earlier preview presentation and explicitly authorized a
professional interface/style redesign plus an operable demonstration. The bounded
Qt studio replaces the frame-only QML, passes explicit view models to components,
and retains the public core/module seams established in D1-C. The
[studio record](d1/2026-10-07-studio-design.md) owns tokens, original lesson art,
professional references, implementation scope and observed evidence. Full D1/D2,
P14 and a general UI contribution SDK remain incomplete. The earlier
[D1-C record](d1/2026-10-07-module-contracts.md) retains its dated evidence.

The user subsequently accepted the layout and requested a Nagino Reina-derived
theme. Coat charcoal, cream-gold actions, soft-white text and eye-blue/lilac
tracks now replace the navy/cyan theme. Presentation tokens remain centralized;
core/module/data contracts are unchanged. The studio record owns the palette
interpretation and its dated evidence.

### Previous implementation objective (2026-09-23)

The user authorized retiring the unused Vue/FastAPI source after extracting its
useful information. [NF-25](25-legacy-prototype-extraction.md) records the
legacy behavior, data meaning, source revision and baseline checks. D1 remains
an architecture proof, not a complete editor.

## Repository state

- Current host repository: `D:/PycharmProjects/NagiFlow`.
- Starting HEAD: `c5f413a`; pre-existing modifications to NF-01 through NF-17 and
  `docs/README.md`, with untracked NF-18 through NF-23 and `.claude/`.
  Preserve those changes. No commit was requested.
- The legacy prototype source has been retired from the current tree. Its
  ignored workspace data and local settings remain untouched under the old
  directories. The source remains recoverable from Git `c5f413a`.
- Root guidance now distinguishes existing behavior from the target.
  `AGENT.md` owns shared rules; `AGENTS.md` and `CLAUDE.md` are entry points.
- OneDrive holds historical research; formal target design lives in `docs/`.

## D1 status

In progress; **D1-01 preparation is complete**. D1-02 through D1-05 now have a
working local proof in [d1/](../d1/README.md), but P01-P04 and full AU01/AU02 have
not passed. See [NF-24](24-d1-execution-plan.md),
[fixture evidence](d1/2026-09-20-preparation.md) and
[current runtime evidence](d1/2026-09-23-core-native-proof.md).

Implemented: one SQLite workspace writer, durable idempotency receipts, explicit
scope/revision contracts, authenticated JSON pipe, managed asset copies, pinned
composition jobs, native MLT preview/export, output reconciliation, CLI/MCP and
a Qt frame inspection window. A newer local proof also has bounded persistent
preview and a short audio-clock playback path; see the caveat below.

October 7 adds provider-independent media schemas/ports, host-owned input/output
validation, explicit module discovery/probe/enable/disable, pinned module/version/
environment snapshots, disable/drain and blocked unavailable bindings. Only
curated bootstrap selects MLT. Test-only alternatives exercise unchanged public
consumers and are never production fallbacks. New proof workspaces use marker
schema 2; schema 1 requires its matching earlier binary and is rejected without
modifying its files. There is no automatic migration. Command protocol remains 1.

Installed only in the isolated proof environment: Python 3.12.13, PySide6 6.11.2,
MCP 2.2.0, PyInstaller 6.22.3 and pinned test tools. The SHA-verified Shotcut 26.8.1
runtime provides MLT 7.41.0. Setup/build scripts and reproduction commands are in
`d1/`; generated environments and bundles remain under ignored `.logs/`.

September 23 checks: 15 D1 tests and Ruff check pass. Format check for changed
`composition.py`, `mlt_worker.py`, `sessions.py`, `media_proof.py` and
`test_composition.py` passes; whole-D1 format still flags `desktop.py` and
`jobs.py`. Actual source and packaged CLI/MCP return the same summary and
create receipt; the final package proof is
`.logs/d1-proof/2026-09-23-package-core-final-01/evidence.json`. Its Qt window
is offscreen, on the same host with developer PATH removed, not clean-machine.

October 7 final checks: 34 D1 tests passed; Ruff check passed and scoped format
check passed for 38 files with the untouched `desktop.py` excluded. Nine generated
schemas match their models; positive/negative fixtures and dependency boundaries
passed. Final source and package CLI/MCP verify module list/inspect parity,
disable/probe/enable, rejected new admissions and matching durable receipts.
Both native proofs match 120 persistent video/PCM segments with export. The final
package mixed proof matches sequential output and eleven random seeks with CJK
captions/layers/audio; four-second playback has zero drops/underrun ticks. The
frame-50 capture visibly includes the caption. All final proof cores exited 0.
Compiler ASTs match the pre-edit implementation; locked versions/hashes and
untouched desktop bytes match the snapshot; 159 local links resolve. Details and
reproduction are in [D1-C evidence](d1/2026-10-07-module-contracts.md).

D1-C package tested before the studio redesign:
`.logs/d1-c/2026-10-07/package-03/NagiFlowD1/`; evidence is under
`source-proof-final/`, `package-proof-final/` and `package-mixed-final/` in that
dated run directory. Intermediate packages 01/02 remain for provenance. This is
same-host/offscreen proof, not clean-machine or sustained-performance acceptance;
the September 23 ten-minute workload was not rerun. New schema 2 workspaces must
not be opened by the older schema 1 package. No commit, publication, installation
or live-data migration occurred. Existing uncommitted changes were preserved.

October 7 studio delivery: the professional pane/timeline redesign and original
twelve-second ocean lesson are operable. 36 D1 tests, Ruff check/format for 43
files and warning-free QML lint passed. Source and package offscreen checks passed
twelve interaction groups, including caption/opacity/gain edits, undo/redo,
managed import/insertion, module controls, actual export and idle heartbeat.
Final package 03 repeated all groups in an actual Windows desktop window with
explicit Microsoft JhengHei UI control typography. The mixed source regression
and packaged CLI/MCP/native parity proof passed; all test cores stopped.
MLT images now use qimage after a real cross-still seek failure, and the adapter
version is 0.1.1. This does not pass full D1/D2 or clean-machine acceptance.

Previous user-review package: `.logs/studio/2026-10-07/package-03/NagiFlowD1/`.
The one-action launcher owns its separate `Workspace`; proof workspaces are not
the review project. A fresh review instance was opened through the shipped launcher
after verification; preserve its workspace and do not use it for further tests.
The reviewer closes its GUI to stop its owned core. Captures/results are in `desktop-font-final/check/` and
other dated run directories. [The studio record](d1/2026-10-07-studio-design.md)
contains design sources, exact commands, limitations and retained failures.
Module controls remain process-local; general trimming/dragging and AI/training/
streaming remain pending. No commit, publication or live-data migration occurred.

Current Reina-themed review package:
`.logs/reina-theme/2026-10-07/package-03/NagiFlowD1/`. Its new review workspace
is distinct from the preserved previous review workspace and all test projects.
The OneDrive shortcut targets the themed package. 23 token contrast pairs and
warning-free QML lint passed; the changed Qt harness passes Ruff check/format.
Source diagnostic and final actual Windows package each passed twelve interaction
groups, including native export. Captures/results are in that run's
`desktop-final/check/`; palette/hash/scoped-diff evidence is alongside it.
The harness now uses visible scene controls after layout rendering instead of
clicking transient coordinates following timeline model resets. Intermediate
failures remain retained. Core tests and sustained workload were not rerun for
this theme revision; full D1/D2, clean-machine and accessibility qualification
remain pending. No commit, dependency installation or publication occurred.

The initial 10-minute reference failed near frame 5,006 from sustained
rendering underruns. Grouping consecutive clips into playlists and using an
explicit 640x360 proxy for the 1920x1080 composition let the source and first
isolated-worker package complete all 18,000 frames, with zero drops and
underrun ticks and 300 resize/panel changes. The package also needed a
separate native worker because PySide6's Qt DLLs shadowed MLT's `qtext`
plugin, removing Chinese captions. The short packaged mixed proof then
matched preview/export video and audio.

A direct UI seek revealed a second issue: a fresh or backward MLT seek could
show a stale video frame although sequential preview/export matched. The
worker now reopens the tractor for discontinuous seeks and decodes from a
lead-in or active visual fade start. The final source and packaged mixed
proofs compare all 120 sequential frames/audio segments and eleven out-of-order
video/PCM samples with export; all matched. A packaged Qt window captured
frame 50 with its Chinese caption at
`.logs/d1-proof/2026-09-23-package-mixed-11seek-01/ui-frame-50/window.png`.
The matching source evidence is
`.logs/d1-proof/2026-09-23-source-mixed-11seek-01/evidence.json`.
The final 4-second MP4 demo is in the same proof directory. Details and
retained failures are in [the measured evidence](d1/2026-09-23-reference-playback.md).

The correctness fix makes reference proxy random seeks slower: final source
seek-only p95 is 609 ms across 60 positions, above NF-22's proposed 300 ms;
cold seek is 1,000 ms and command acknowledgement p95 16 ms. The final
package measured warm p95 625 ms. Its 10-minute reference playback passed:
18,000 frames, no drops or underrun ticks, 300 resize/panel changes and a
600-second processed audio clock; see
`.logs/d1-proof/2026-09-23-package-reference-final-01/evidence.json`.
Full P01-P04 remain unpassed.

Legacy retirement checks: 52 old backend tests and the old Vue type-check/build
passed before removal. The 169 tracked prototype files and generated environments
were removed; eight ignored data/settings files stayed byte-identical. After
removal, 13 D1 tests, Ruff check and the D1 source end-to-end proof passed at
`.logs/d1-proof/2026-09-23-after-retirement-01/evidence.json`. Documentation
verification resolved 130 local links across 35 Markdown files. NF-25 holds the
extracted behavior and rollback provenance. No commit or data migration occurred.

## Next handoff

Latest contributor: Codex. No Claude Code task has been dispatched or claimed.

The next bounded AI-workspace task is **NF-28 Session 2**, starting from the
[completed Session 1 record](d1/2026-10-12-narration-contracts.md) and typed catalogue.
Implement only new schema-3 workspace persistence, single-writer handlers, pinned
jobs/candidates/selection history, failure/restart/idempotency validation and real
CLI/MCP transport parity. Preserve all schema-2 review packages/workspaces and
matching binaries. The engine preflight gap does not block provider-independent
core work; real own-voice acceptance remains Session 4 with its explicit inputs.
Do not jump to UI/model installation/training or treat doubles as production.

### Earlier D1 and studio follow-up

The user-facing studio demonstration is the immediate review surface. Inspect
the actual desktop and collect feedback on hierarchy, editing flow and controls
before broadening UI scope. Do not equate its working timeline selection and
property edits with full dragging/trimming, AI, training or streaming acceptance.
The bounded **D1-C media contract/registry/fixture foundation** is implemented;
full NF-27 families, UI contributions, installer/persistent profiles and P14/E19
qualification are future work. Continue **D1-04 proxy seek performance and broader
random-seek conformance** through these ports. The ten-minute proxy playback failure was addressed locally,
but warm seek p95 is still over NF-22's proposed target and only the mixed
short composition has byte-for-byte random-seek comparison. Then complete
D1-05 real worker/core/UI failure injection and P01 clean-machine/lifecycle/DPI.
Keep preserved legacy data untouched. Do not start a broad D2 UI
rewrite or claim D1 acceptance from the current partial evidence.

Known limits: hash-only import validation, no public cancel/retry or Attempt/lease
model, explicit core start/stop,
owner-only grants, and no native-child containment after abrupt core death.
Valid manifests reconcile; incomplete work remains unknown without automatic retry.

Previous September 23 tested package: `.logs/d1-package/2026-09-23-random-seek-01/NagiFlowD1/`.
Its short core and mixed-media evidence are
`.logs/d1-proof/2026-09-23-package-core-final-01/evidence.json` and
`.logs/d1-proof/2026-09-23-package-mixed-11seek-01/evidence.json`.
Its sustained reference evidence is
`.logs/d1-proof/2026-09-23-package-reference-final-01/evidence.json`.
An actual copy to `.logs/d1-relocated/搬移驗證-01/NagiFlowD1/` also passed;
see `.logs/d1-proof/2026-09-23-relocated-03/evidence.json`. All proof cores stopped.
The relocation result predates the final package; repeat it before any P01
claim. Documentation links added this turn target existing local files.
Build PATH is sanitized because the first package accidentally included an
incompatible developer-tool ICU DLL. Keep the failing evidence when comparing.
Do not use the earlier `中文封裝-01` package as the working baseline.

## Reference and modularity planning handoff (2026-10-07)

NF-26 records fixed-revision source findings and MIT-preserving reference roles;
NF-27 defines platform ports, feature/execution/UI families, capability/version
rules, lifecycle/drain and incremental contract-first delivery. NF-01/02/03/06
and shared guidance make modularity the first principle. Owning specs add
transcript-linked edits, raster canvas/recipes, proxies, portable packages,
teaching cues, qualified OTIO, provider recovery and compatibility floors.
NF-15/24 order contracts before module development; NF-22 adds P13/P14 and
E11-E19 without removing or passing prior gates. FilmCraft is a primary reference
and bounded comparison candidate, not an adopted replacement.

Evidence is pinned in `docs/reference-sources/2026-10-07.json`. Research inputs,
pre-edit documentation snapshots, this slice's own diff and verification report
remain under ignored `.logs/reference-study/2026-10-07/`. Retrieved source files
are a targeted sample, not a full audit. Documentation verification checks local
links, unique requirements/gate references, cited paths and retrieved hashes.
No application code, user media, runtime environment or previous proof result was
changed; application tests/performance/quality were not rerun. No commit,
installation, migration or publication occurred. Existing uncommitted work was
preserved. Detailed machine-check results are recorded in `verification.json`.

## Previous preparation handoff (2026-09-20)

- Rewrote root README; added shared AGENT plus Codex/Claude entry files.
- Added NF-24 and this handoff; linked them from the docs index.
- Added `tools/d1_probe.py` using only the standard library and existing FFmpeg.
  It does not import application code, use user media or change dependencies.
- Generated a 4-second 320x180 fixture in a CJK path. Actual decoded checks:
  120 video frames; audio/video markers at 0/30/60/90; maximum video timestamp
  quantization error 0.334 ms; 108 VFR frames; PNG alpha 128.
- Missing executable and existing-output tests returned structured failures
  (exit 2); no existing file changed and missing-tool output was not created.
- Ruff check and format check passed for the new tool. Application code was not
  changed; the full backend/frontend suites, agent startup, native UI, packaging,
  model integration and P01-P04 were not tested in this slice.
- Final documentation check resolved 114 local file links across 31 Markdown
  files; the Claude shared-guide import and all final fixture/source hashes matched.
- Added only a tool bytecode-cache ignore rule; generated media stays under the
  already ignored `.logs/` directory. No commit, installation or migration occurred.

Reproduction commands live in NF-24. The final local fixture manifest is
`.logs/d1/2026-09-20-02-同步素材/manifest.json`; it is intentionally not committed.
The earlier `2026-09-20-01-同步素材` pack retains the negative-test evidence context.
Matroska container hashes can differ between runs; compare decoded properties
and pin the chosen manifest instead of expecting universal byte identity.

## Previous document assessment

24 formal Markdown files read; 87 local file links resolved; all 119 historical
requirement IDs have dispositions; all 18 archived hashes matched. These are
documentation checks, not runtime acceptance. Lesson/style/voice selection and
final stable-release breadth do not block technical fixtures or core work.
