# Development handoff

Updated: 2026-12-08. This records implementation evidence and the next task;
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
- Limitation: the sections below the restart, and the files removed on
  2026-12-04 (Git tag `d1-final`), cite the withdrawn documents by path and by
  the IDs NF-01 to NF-28. Those links do not resolve in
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
  the local address; the HTTP API and the tools call one layer of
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
- 2026-12-04: the user approved the architecture stage. The local annotated
  tag `d1-final` marks `768707d`, the last commit holding `d1/`, `docs/d1/`,
  `docs/reference-sources/` and `tools/d1_probe.py`; those 143 files left the
  working tree, with the handoff sections that described only the desktop
  proof (the D1 status, NF-28 Sessions 1 to 3, the studio, and the planning and
  preparation entries from 2026-09-20 to 2026-10-12). The audiobook sections
  stay. The tag is not pushed. The voice audition utilities in `tools/` import
  nothing from `d1/`; the Qt utility runs in the ignored `.logs/d1-env`
  environment, which stays on disk. `README.md`, `AGENT.md`, `CLAUDE.md`,
  `.gitignore` and the documentation index dropped what applied only to the
  removed files. Only documents and ignore rules changed; no tests ran.
- Next bounded task: subsystem 1 of [the roadmap](13-roadmap.md), the module
  protocol. Following its "How each subsystem is done", it starts by putting
  the understanding of the subsystem and its open points to the user.
- 2026-12-04: subsystem 1 started. The understanding of the module protocol
  and its open points was put to the user, who raised no correction and ruled
  on the one question asked: the model decides the module. A model asset
  records which modules can load it, so choosing a model chooses the module;
  only when several modules can load it does the function's default decide,
  held in the database for the whole tool and overridable per project. The
  other points went to the user as leanings, to be written into
  `docs/15-module-protocol.md` with their sources:
  - A module's declaration is a JSON file in its folder, readable before the
    module runs or its environment is built (acceptance of FR-7.1, storage
    check of ADR-0021 decision 3). Figures the tool measures are kept in the
    database, not written back into that file.
  - The protocol's version is a date string checked when the exchange
    starts, as the Model Context Protocol does.
  - A cancelled request is always answered: with an error once the safe point
    is reached, or with its result if it finished first. Errors for
    cancellation and for lack of memory are distinguishable (ADR-0017
    decision 7). The time limit before the process tree is ended comes from
    the longest interval between safe points that the module declares.
  - The module warms up while loading, before it reports ready; the protocol
    has no field for it. Identical output across processes was not tested,
    so regenerating (FR-1.2) promises the same settings, not the same bytes.
  - Names without an equivalent in the Model Context Protocol (the
    declaration file, the loading and running methods) are put to the user
    as candidates in the design document.
- 2026-12-04: the user approved the plan for the design of subsystem 1,
  which included one trial and committing documents without asking each
  time.
  - Sources: three helpers read the specifications of JSON-RPC 2.0, MCP
    (revisions 2026-07-28 and 2025-11-25), the Language Server Protocol 3.17,
    the Debug Adapter Protocol and JSON Lines; the Python, uv and Microsoft
    Learn pages on subprocesses, encodings and job objects; and how Jupyter,
    Cog, Xinference, InvokeAI, ComfyUI, Visual Studio Code, Stability Matrix
    and Ollama describe modules and choose engines. Four more helpers re-read
    the pages of every quotation used. MCP 2026-07-28 has dropped the
    `initialize` handshake and `ping`, and forbids any message for a
    cancelled request; the design follows MCP 2025-11-25, LSP and DAP there.
    None of the similar tools declares memory or disk needs in its file.
  - Trial in `.logs/ai-workspaces/2026-12-04-module-launch-check/` (148 KB),
    run with `C:\Python314\python.exe driver.py` after `uv lock --offline`
    and `uv sync --locked --offline`; results in `run/results.json` and the
    Follow-ups of ADR-0003. A module has to be started suspended, assigned to
    its job object and then resumed, because the environment's `python.exe`
    is a launcher that starts the interpreter at once. No process was left
    behind; no model was loaded and nothing was downloaded.
  - The user accepted the naming table and ADR-0026 as proposed: the
    declaration is `module.json`; the methods are `initialize`, `load`,
    `run`, `ping` and `shutdown`; ways of running are `modes`; the interval
    between two points where a module checks for a cancellation is
    `longest_step`; functions and model formats are named like
    `speech_synthesis` and `gpt-sovits-v2`; the new tables of 05 are `model`,
    `function_default` and `module_memory`. With no default set, the creator
    is asked once and the answer is kept; a recorded module that is missing
    is never replaced on its own.
  - Written: [15 Module Protocol](15-module-protocol.md),
    [ADR-0026](adr/0026-choosing-the-module-for-a-step.md), the tables above
    and the `module` fields in 05, links in 04 with the two settled items
    removed from its section 8, Declaration and Model format in the glossary,
    the index, the status of the foundation and stage 1 in 13, and Follow-ups
    in ADR-0003, 0010, 0017 and 0021. Only documents changed; no tests ran.
  - Not covered by the trial: an environment built by Python's own `venv`,
    an interpreter named directly, an engine with job objects of its own, and
    Ctrl+C in a console.
- Next bounded task: the user's approval of `docs/15-module-protocol.md` as
  the design of subsystem 1; then plan its code (roadmap step 6): the module
  manager, the check script of section 14 and a first module, before the
  end-to-end run of one sentence.
- 2026-12-04: the user approved `docs/15-module-protocol.md` and then the plan
  for its code, with consent to update uv, to download Python 3.14 and the
  packages below, and to commit once the tests pass.
  - Environment: uv went from 0.11.17 to 0.13.12 (`uv self update`); uv
    installed Python 3.14.10, whose SQLite is 3.54.1. The backend package is
    `nagiflow` 0.3.0.dev0 at the root (`pyproject.toml`, `.python-version`,
    `uv.lock`), created with `uv init --package`; 0.1.0 and 0.2.0 belong to the
    retired prototype in `CHANGELOG.md`. The authors field that `uv init`
    filled from the Git settings was removed, since the repository is public.
    Locked: jsonschema 4.26.0, pytest 9.2.0, pytest-asyncio 1.5.0, ruff
    0.17.6. The defaults in the settings tables of the plan were confirmed
    in the installed sources of pytest and pytest-asyncio and in
    `ruff config`, with one correction: `ruff check --isolated
    --show-settings` lists D419 as the only docstring rule enabled by
    default, so the planned `lint.ignore = ["D"]` was not kept.
  - Written: `src/nagiflow/modules/` (`protocol`, `declaration` with
    `declaration.schema.json`, `jobs`, `environment`, `process`, `manager`,
    `check`, and `runtime/nagiflow_module.py` for the module side);
    `tests/modules/` with the module `tone` (Python 3.10) and `misbehave.py`;
    [08](08-dev-setup.md) and [09](09-testing.md); the index, 04 section 7,
    the status of stage 1 in 13, and README.
  - Changes to 15, approved with the plan: the check of section 14 is the
    command `python -m nagiflow.modules.check`, which reuses the backend's
    code; section 4.2 describes the module-side file. Settled while writing
    the code and recorded in 15: the parts of the declaration's fields
    (`common_parameters`, `parameters`, `model_formats`, `file_properties`,
    the forms of a licence, `engine` and `models` optional), `examples` in a
    parameter schema as what the check runs, `Busy` for any request but
    `ping` while another is in progress, and that every folder of a
    duplicated name is set aside.
  - Checks: `uv run pytest tests/modules` passed 43 tests in about 15 s, four
    runs in a row; `uv run ruff check src tests` and
    `uv run ruff format --check src tests` passed (`tools/` does not pass
    ruff's default rules and was left as it is); the check command passed all 16 items on a copy of `tone` in
    3.2 s. Afterwards no process had `module.py`, `misbehave.py` or
    `holder.py` in its command line; the same search found a sleeping
    process started for the purpose. `tools/` tests were not run, since
    nothing there changed.
  - Found: a `uv sync --locked` that fails leaves `.venv` with an interpreter
    and no packages (15 section 3 now says the backend records a successful
    build); with `--offline`, a dependency missing from the cache fails in
    resolution before the lock file is compared.
  - Not covered: those in 09 section 2, among them Python 3.9 for the module
    side and a real engine. The default margin after a cancellation (10 s)
    and the time limits for answers are the backend's own and unmeasured.
- Next bounded task: the end-to-end run of one sentence (13, stage 1). Open
  points to settle first: how a module learns where its engine and model
  files are (the trial used an environment variable); where module logs live
  in the data folder (05 section 6); storing modules, defaults, model formats,
  licences and successful builds in the database; and a GPT-SoVITS module
  built from the trial's wrapper.
- 2026-12-05: the run of one sentence end to end started. The user confirmed
  its scope and ruled that the sentence goes through a GPT-SoVITS module
  (automated tests keep the module `tone`), and that a model of several files
  is one asset held as a folder. The user then approved the plan for its
  design, with the names it proposed (`settings`, `held_as` value `folder`,
  `gpt.ckpt` and `sovits.pth`, the prefix `NAGIFLOW_`, `modules/gpt-sovits/`).
  - Written: [ADR-0027](adr/0027-assets-held-as-folders.md), committed on its
    own; [04](04-architecture.md) section 6 (fonts as ADR-0008 decision 4
    states, failures of long work, logs) and section 8.1 (the design of the
    run, with what is provisional: database access, API errors, the page);
    [05](05-data-model.md) (`held_as` `folder`, `module.settings`,
    `module.environment_built_at`, `subtask.error`, `logs/` and folders in
    the data folder); [15](15-module-protocol.md) (`settings` in the
    declaration and in `initialize`, `reference` as an object, model formats
    held as folders with `gpt-sovits-v2`, limits of an engine checked by the
    module, protocol version `2026-12-05`); [11](11-config.md), created;
    Follow-ups of ADR-0006 and ADR-0013; the index and 13.
  - Sources were read by helpers on 2026-12-05, each fact with its address;
    the main ones are cited in 04 section 8.1, 15 and ADR-0027.
  - Only documents changed; no tests ran. On 2026-12-05 the code spoke
    protocol `2026-12-04` (`src/nagiflow/modules/runtime/nagiflow_module.py`,
    the module `tone`, a test) and its check command had no `--settings`
    option; both change with the code of the run.
  - Not known yet: the licences of the Chinese RoBERTa and HuBERT models
    GPT-SoVITS loads (recorded as not known if not found); whether Chromium
    decodes the 32 kHz 16-bit WAV GPT-SoVITS writes; how long importing a
    folder asset of about 260 MB takes.
  - Later on 2026-12-05 the user found two levels of year and month too
    deep and ruled, after an evaluation, that every asset has a folder of
    its own at `assets/<year>-<month>/<id>/`, named by the identifier alone.
    The evaluation kept one level by month because the default data folder
    is on the system volume, where 8.3 short names are generated and
    Microsoft documents slower creation in folders of 300,000 or more
    entries whose names begin alike. ADR-0027 was revised the same day, with
    05 section 6 and the Follow-up of ADR-0006; derived files such as
    waveform peaks are kept outside asset folders, where subsystem 6 puts
    them. Creating that many folders was not measured.
  - Later still on 2026-12-05 the user ruled that an asset of one file gets
    no folder: it is `assets/<year>-<month>/<id>.<extension>`, and only a
    model of several files is a folder `<id>/`. ADR-0027, 05 section 6 and
    the Follow-up of ADR-0006 were revised.
  - The same day the user added a requirement: projects and assets can be
    sorted into groups the creator names, such as a series of MMD projects
    or anime-style assets shared by projects. It is FR-1.11 (Should, stage 1)
    in 03 and item 66 of PRD-NF, revised to v1.18; the priority was proposed
    by the assistant because a book can be produced without it; the user
    kept it at Should. Its design, including whether a group can hold
    groups, belongs to subsystem 3.
  - The user asked that each subsystem be designed in one pass of data
    model, API, wireframes and database tables before its code, to avoid
    rework when links between subsystems change the data model, and then
    accepted the assistant's proposal for it. 13 now has that pass (with the
    links to other subsystems and flows worked out first, and a rule for
    changing an earlier data model); the HTTP API's conventions and the
    shared layout of the interface became subsystem 2, before projects and
    assets (now 3, with FR-1.11); and the run of one sentence became a
    trial that writes no tables and no HTTP API, whose server and page are
    discarded, while the GPT-SoVITS module is kept. 04 section 8.1 and the
    Follow-up of ADR-0025 were revised to match.
- Later on 2026-12-05 the trial of one sentence ran, with the user's
  approval of its plan (downloads, the GPT-SoVITS environment, loading the
  model on the graphics card). Its results are in 04 section 8.1.
  - Commits: `2f07ba1` (subsystem 1 speaks protocol `2026-12-05`: `settings`
    in the declaration and in `initialize`, `--settings` in the check
    command); `efd5183` (an engine's prints in any character on Windows);
    `c5ff769` (the module `modules/gpt-sovits/`). The trial's server and page
    are in the ignored `.logs/ai-workspaces/2026-12-05-one-sentence-trial/`
    and are discarded with it.
  - Checks: `uv run pytest tests/modules` passed 47 tests; ruff check and
    format were clean; the check command passed `modules/gpt-sovits` with the
    real engine (`--offline`, settings and parameters from JSON files), every
    step from `load` to `shutdown`. Stopping the trial server left no process
    of the module.
  - Copying the model folder of 249 MB took 0.2 s with the file cache warm;
    a cold copy was not measured.
  - Not known yet: why the same seed gives a different file for the second
    request in one process (FR-1.2, subsystem 6); the licences of the Chinese
    RoBERTa and HuBERT models GPT-SoVITS loads.
  - Left to subsystem 4: settings changed while a module runs take effect
    when the module is idle and has been stopped; the manager keeps the
    running process.
- The next bounded task then was the design pass of subsystem 2, the HTTP
  API's conventions and the shared layout of the interface (13); see the
  entry of 2026-12-08 below.
- 2026-12-08: at the user's request the name used for the API the browser
  interface calls was replaced, since it was not a common term. It is the HTTP
  API, the term ADR-0007 already used in its options; 04, 13, ADR-0007
  decisions 1 and 5 and this handoff were reworded, and
  [14](14-glossary.md) has an entry for it. Only documents changed, so no
  tests were run.
- 2026-12-08: the design pass of subsystem 2 was written and waits for the
  user's approval. No product code was written.
  - Written: [ADR-0028](adr/0028-conventions-of-the-http-api.md) (paths under
    `/api`, one name per operation, errors as RFC 9457 problem details, one
    event stream shared by tabs) and
    [ADR-0029](adr/0029-types-and-server-data-in-the-interface.md) (types
    generated with `@hey-api/openapi-ts`, server data through Pinia Colada);
    [06 API Spec](06-api.md) and [07 UI/UX Design](07-uiux.md). 04 section 8,
    11, 13, 14, the index and the follow-ups of ADR-0004, 0007 and 0008 point
    to them.
  - Rulings of the user on 2026-12-08: Pinia Colada rather than TanStack
    Query; the shared layout of 07 section 2 (main menu on top, asset panel
    left, work area in the centre, detail panel right, a lower panel for the
    task or operation at hand, a status bar with system resources and a
    summary of tasks).
  - Proposed in the plan the user approved, without a separate answer: the
    management of modules (keeping the modules found in the database, building
    their environments, the page that lists them) is designed with subsystem
    4; 13 says so. Subsystem 2 has no tables: the interface's preferences are
    kept in the browser (07 section 10).
  - Trial on 2026-12-08 in
    `.logs/ai-workspaces/2026-12-08-api-conventions-trial/` (ignored), with
    FastAPI 0.165.2, `@hey-api/openapi-ts` 0.99.0, TypeScript 6.0.3, Pinia
    4.1.0, `@pinia/colada` 2.0.1 and Edge 158: function names became operation
    ids and camel-case client functions, and `vue-tsc --build` exited 0; a
    missing record, an invalid request and an unknown path were answered as
    `application/problem+json`, and the error type reached the generated
    functions once the description stated that media type; eight tabs shared
    one event stream through a shared worker, one connection per browser
    context; a record created with curl appeared in the page after a notice
    of the change.
  - A page with made-up data shows the layout of 07 in the same folder
    (`web/src/Shell.vue`, `PaneDivider.vue`). Checked in Edge at 1600, 1280
    and 900 px: the regions are where 07 places them, dragging and the arrow
    keys resize a panel and the size is kept, side panels lie over the work
    area in a narrow window, and the confirmation dialog opens with the focus
    on Cancel. `vue-tsc --build` exited 0. It is discarded after the review.
  - Not tested: reconnection of the event stream through the shared worker,
    and what a tab that closes without notice leaves in the worker. Only
    documents changed in the repository, so no tests were run.
- 2026-12-08: the user confirmed that the management of modules belongs with
  subsystem 4, and asked that confirmation be required only when a change
  that cannot be undone is made to content that matters, since a rule covering
  every such operation is read too strictly (clearing unused candidates, for
  example). [ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md)
  narrows ADR-0007 decision 3: removing is reversible and never asks; deleting
  for good asks only for listed kinds of content, which the backend checks
  against the records. 04 section 2.1, 06 section 2.1 and 07 sections 5 and 6
  follow it. The user added the same day that removed content is deleted for
  good by the tool after a period, for example 30 days; ADR-0030 decision 3
  sets 30 days as the default, adjustable and able to be switched off, with
  confirmation applying to deletion ahead of the period. Recording the time
  of removal (05 has only `asset.removed`) and where the period is set are
  left to subsystem 3. The user confirmed that the period applies to every kind of
  content alike, and accepted the lists of content the assistant wrote. The user also ruled that the confirmation before
  sending something off the machine is narrowed: ADR-0030 decisions 9 to 11
  let content go only to destinations the creator has set up (another host, a
  cloud host, the assistant interface once switched on), ask when a
  destination is set up and not at each sending, and keep refusing protected
  assets. Only documents changed, so no tests were run.
- 2026-12-08: the user approved the design of subsystem 2: 06, 07, ADR-0028,
  ADR-0029 and ADR-0030. The trial's servers and browser were closed; its
  folder under `.logs/ai-workspaces/` remains.
- 2026-12-08: the code of subsystem 2 was written from an approved plan.
  - Backend, in `src/nagiflow/`: `api/app.py` (`create_app()`), `api/problems.py`
    (the error format and four handlers), `api/events.py` (the event stream and
    `send_changed`), `api/about.py` (`get_about`), `api/export_openapi.py`,
    `settings.py`, `logs.py`, `__main__.py` and the command `nagiflow`. The
    dependency is `fastapi[standard-no-fastapi-cloud-cli]`. FastAPI's telemetry
    exports only when `FASTAPI_OTEL_AUTO_CONFIGURE=true` and an OTLP endpoint
    are both set in the environment (read in `fastapi/telemetry/_runtime.py` of
    0.165.2); the application passes `auto_configure: False` as well. Requests
    whose `Host` is not `127.0.0.1` or `localhost` are refused.
  - Interface, in `frontend/`: created with create-vue 3.24.0; the shared
    layout with three dividers, the status bar, the banner for a lost
    connection, Settings → Tool and Settings → Appearance, the page for an
    unknown address, the shared worker for the event stream, the generated
    client in `src/api/`. The regions have no content yet and show their
    names.
  - Differences from the plan: vue-router 5.6.1 names Pinia Colada 1.x as an
    optional peer, so `package.json` carries an override ([08](08-dev-setup.md)
    section 6); create-vue installed Vitest 4.1.12, not 5; Vue I18n runs with
    its message compiler because of Vuetify's own messages; Vuetify 4 has the
    text styles of Material Design 3 only; `get_about` is shown at Settings →
    Tool, not in the status bar. Found in the browser and corrected: through
    the development server the page did not learn of a lost event stream and
    saw a returned one up to 15 seconds late (06 section 6, 08 section 6).
  - Checks: `uv run pytest tests/api` 10 passed; `uv run ruff check src tests`
    and `uv run ruff format --check src tests` clean; in `frontend/`,
    `npm run type-check` and `npm run lint` clean, `npm run test:unit -- --run`
    26 passed, `npm run build` succeeded. `tests/modules` was not run; nothing
    it covers changed. In Edge, with the backend serving the built interface
    and through the development server: the items of [09](09-testing.md)
    section 4.
  - Not verified: a `changed` notice from a real operation reaching a screen
    (no operation sends one yet; the parts are tested separately on each
    side); the `progress` event and `Last-Event-ID`; a tab that closes without
    announcing it, in a browser; Chrome; a browser without shared workers.
  - Known: `npm audit` reports advisories in development tools only (08
    section 6). The folder of the conventions trial under
    `.logs/ai-workspaces/` remains.
- 2026-12-08: the design of subsystem 3, projects and assets, was written
  from an approved plan; no product code changed. The user accepted it on
  2026-12-08 as the base to build on, with the screens open to change (last
  item below).
  - Rulings by the user with the plan: an asset deleted for good keeps its
    record where a kept record refers to it; undo has one line for each
    project and one for everything outside projects, covers edits and
    removals, and does not cover importing, creating or deleting for good;
    files are imported by upload from the page only; deleting a project for
    good keeps the assets other projects use and makes them global.
  - Written: [ADR-0031](adr/0031-how-the-backend-uses-the-database.md)
    (worker threads, one session for a request, one writer at a time by a
    lock, the checks at a start) and
    [ADR-0032](adr/0032-how-files-enter-and-leave-the-data-folder.md) (upload
    as the body of a request, file first when adding and record first when
    deleting, what a start clears), both Proposed; 05 (removal by time,
    groups, `setting`, `action.changes`, sections 9 to 11); 06 (uploads in
    section 3.2, operations on several records, section 9.1); the feature
    specification [F01](features/01-projects-and-assets.md); 07 section 1; 11
    section 4.
  - Trials, in `.logs/ai-workspaces/2026-12-08-projects-assets-trial/`:
    eight threads writing one SQLite database (`writers.py`; five writes in
    six failed without a lock, none with it) and a synthetic file of 4 GiB
    sent with curl (`upload_app.py`; 27.4 s as a form part, 11.4 s as the
    body). The figures are in the two records.
  - Not verified: an upload of several gigabytes from a browser; the time of
    a name search and of the check at a start on a large library; which
    cloud synchronising programs register a sync root with Windows. Only
    documents changed, so no tests were run.
  - A demo page of the screens with made-up data (`frontend/demo-f01.html`
    and `frontend/src/demo-f01/`, not committed, deleted after the review)
    was checked in Edge at 1600, 1280 and 900 px. Found there in the shared
    layout of subsystem 2, not fixed: at 900 px the toggle of the collapsed
    detail panel reaches 6 px past the right edge of the window, which gives
    the page a horizontal scroll bar on every screen that uses the panels.
  - The user rejected the screens of that design on 2026-12-08: the list of
    projects took the work area and opened a project in three clicks, a field
    for the kind of work had nothing to choose, and the screens gave each
    operation a control instead of following what the creator does. The
    cause was that the references read for the first plan covered data and
    storage and no comparable tool's screens. Section 2 of F01 was rewritten
    from a second approved plan, after reading how comparable tools switch
    projects and keep a library (F01 section 2.9); 05, 06 and the two ADRs
    kept their content.
  - Rulings by the user with the second plan: projects are switched from a
    menu under the project's name in the main menu, and `/` leads to the
    project opened last (07 section 1 changed); the kind of work is on no
    screen while there is one, and `create_project` fills it in; dropped
    files become assets at once, and their source and licence are asked for
    in the detail panel directly afterwards, not in a form before the
    import; the group filter of the menu of projects shows once a project is
    in a group.
  - The demo page was rebuilt to the second design and checked in Edge at
    the same three widths. For the code: the text of the page for an unknown
    address in `frontend/src/locales/` still speaks of a list of projects.
  - On seeing the second design the user said that it still has many
    problems, did not name them, and chose to leave them to be corrected
    from real use. The screens of F01 section 2 are therefore a first
    version to build and then revise, not a settled design; ADR-0031 and
    ADR-0032 were set to Accepted. The demo page was deleted.
- The plan for the code of subsystem 3 ([13](13-roadmap.md)) followed, built so
  that the screens are cheap to change. Its backend was committed on
  2026-12-08 (`c229d23`, `df228be`, `337724d`: the database and migrations,
  projects, characters, groups, settings, undo and redo, uploads, assets,
  licences, tags and deleting for good, with tests under `tests/api/`). The
  session that wrote it ended with the screens part-written and not committed,
  and without an entry here.
- 2026-12-10: the user changed the working arrangement; it is in
  [AGENT.md](../AGENT.md) under "Working arrangement until the first version".
  The first version covers stages 1 to 3; the agent designs and builds without
  sending plans or designs for approval and puts only decisions that affect the
  overall structure to the user; local commits, experiments and installing
  engines and models are allowed without asking. Should requirements within
  scope are chosen by the agent: those whose absence would put the tool below
  comparable products, and those that would make it clearly better at a
  reasonable cost. The user handed the uncommitted screens of subsystem 3 to
  the agent. Checked that day on those files as found: `npm run type-check`
  clean, `npm run test:unit -- --run` 36 passed, `npm run lint` clean.
- 2026-12-10, rulings on the structural decisions gathered that day:
  - A project is not given a kind of work; the creator decides which flows
    and operations to use ([ADR-0033](adr/0033-a-project-has-no-kind-of-work.md)).
    `project.kind` left 05, 06, 07 section 1 and F01 section 2.1; migration
    `0002` drops the column; `frontend/openapi.json` and `frontend/src/api/`
    were generated again.
  - Five functions that comparable products commonly have were added as
    Should: FR-3.11 (a whole book as one file with chapter marks), FR-4.6
    (extending an image beyond its edges), FR-4.7 (generation settings in an
    exported image file), FR-5.16 (cross-dissolve between clips) and FR-7.12
    (a list of keyboard shortcuts). PRD-NF was revised to v1.19. Keyframe
    animation, colour adjustment, editing a video through its transcript,
    shortcuts set by the creator and a canvas of layers stay out of the first
    version.
  - [13](13-roadmap.md) has a section on the first version with the Should
    requirements chosen for it and the ground for each, and its steps no
    longer wait for approval. At the user's request it also has two checks of
    every design before its code: each table, operation and screen element
    names the flow step or requirement it serves, and at least one other way
    of meeting the same need is weighed.
  - Sources: two helpers read the documentation of the comparable products
    through a tool that summarises pages; the three quotations in ADR-0033
    were read again on their pages. Adobe's help pages refused the requests.
    Three pages carried text addressed to AI tools (the ElevenLabs and ComfyUI
    documentation headers and Descript's help centre); it was not acted on.
  - Checks: `uv run pytest tests/api -q` 47 passed; ruff check and format
    clean. Commit `70aa776`.
  - The visual direction, chosen by the agent from the same reading: dark by
    default with near greys for layers, no shadows, small corner radius,
    compact text, one accent colour, and the keys comparable tools share
    (Space, J/K/L, Ctrl+Enter). Not built as of this entry.
- 2026-12-10, screens of subsystem 3 (F01 sections 2 and 3) and the dark
  theme ([07](07-uiux.md) section 7):
  - `frontend/src/library/` holds the asset panel, the detail panel and the
    work area of `/assets`; `frontend/src/history/` the History tab;
    `frontend/src/pages/RemovedPage.vue` and `pages/settings/` the removed
    items and their time limit. The theme and component defaults are in
    `frontend/src/plugins/vuetify.ts`.
  - Checks: `npm run type-check` clean, `npm run lint` clean,
    `npm run test:unit -- --run` 63 passed, `npm run build` succeeded.
  - Observed in Edge at 1600 by 900 against a backend with a temporary data
    folder: dropping two files on the asset panel made two assets, marked
    both and put the cursor in the source field; one row marked showed its
    fields in the detail panel; the row menu opened on a right-click;
    removing gave a message with an undo button, and the asset was listed at
    `/removed` with its deletion date; the History tab listed the actions.
    The browser console stayed empty.
  - Not observed: importing a model, tags and groups from the detail panel,
    several rows with Ctrl and Shift, reading further pages of a long list,
    exporting, deleting for good, the light theme, a narrow window.
  - Where F01 and the API differ, found while writing the screens: deleting
    for good has no confirmation round with the backend (the page asks from
    `asks` of the listed items); the assets kept as global are known only
    after the deletion; the description cannot be changed for several assets
    at once; the kind of an asset cannot be corrected after import; a model
    asset does not list its stored files; no control leads to `/assets`.
    These are settled before subsystem 5 uses the panels.
  - SPDX identifiers are suggested from a short list in
    `frontend/src/library/spdx.ts`; the package F01 section 4 names is not
    installed.
- 2026-12-10, design of subsystem 4 (tasks, scheduling, system resources and
  the modules page), written without code:
  - [F02](features/02-tasks-and-system-resources.md) and
    [F03](features/03-modules.md); [04](04-architecture.md) sections 4.1 to
    4.6; `task`, `task_dependency`, `subtask` and `progress_event` in 05;
    [06](06-api.md) section 9.2 and the `resources` event; fixed values and
    two settings in 11; 07 section 12.
  - Decided there: tasks with a graphics module run one at a time; the
    scheduler chooses within the creator's order and changes no place; the
    margin is 600 MiB; a task is moved with buttons and no library for
    dragging is added; an installation is a task.
  - Both checks of 13 step 5 are recorded in section 2.4 of F02 and section
    2.5 of F03.
  - Sources were read by a helper through a tool that summarises pages, so
    source files are cited by function name without line numbers. Not
    confirmed and to be checked against the installed packages when the code
    is written: the Python name of NVML's call for the busy share of a card,
    and psutil's memory call in the installed version.
- 2026-12-10, design of subsystems 5 and 6 (manuscript; speech generation and
  review), written without code while the code of subsystem 4 was in work:
  - [F04](features/04-manuscript.md) and
    [F05](features/05-speech-generation-and-review.md); 05 section 12; 06
    sections 9.3 and 9.4; fixed values in 11.
  - Decided there: one step, "Manuscript", holds the text and its speech,
    with one row per sentence; a voice is a named record of the manuscript;
    readings are stored as Hanyu Pinyin with a tone digit; a reading rule is
    a reading or other text for a phrase; the seed, the pause and the volume
    are outside the hash of a sentence; marks are the creator's own; the
    first version has no typo detector; a text is exported to CSV unchanged.
  - Both checks of 13 step 5 are in F04 section 2.7 and F05 section 2.8.
  - Not confirmed, to settle when the code is written: `regex` matching
    `\p{Sentence_Break=STerm}` under Python 3.14; pypinyin on Python 3.14;
    how a Chinese edition of Word names heading styles (outline level is
    used); the direction of vertical PDF text from character origins. The
    GPT-SoVITS module has to declare `readings` and its own parameters, and
    its cut method inside the engine differs from the one a book was
    produced with.
- 2026-12-10, design of subsystem 7 (joining and audio output), without code:
  [F06](features/06-joining-and-audio-output.md); output fields of
  `manuscript` in 05 section 12; 06 section 9.5; `ffmpeg_path` and fixed
  values in 11. Decided there: playing a part on in the manuscript step is
  the preview of the joined file; the output of a part is a candidate of the
  part's segment and "out of date" is the hash comparison; pauses inside a
  sentence are evened when a take is recorded; outputs leave as downloads,
  one archive for all; soxr converts the sample rate. To settle by
  listening: the 5 ms fade. Not confirmed from an official page: which
  chapter marks Apple's players read (both kinds are written).
- Next bounded task: the code of subsystem 4, backend first (the scheduler
  with a kind of work for installing a module, the figures of the computer,
  the operations of 06 section 9.2), then the status bar, `/tasks` and
  `/settings/modules`; then the code of subsystems 5 to 7.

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

