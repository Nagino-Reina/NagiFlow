# Voice audition web tool

The tool lets a creator fix generated speech while listening to it: correct a
reading, change a generation parameter, draw new takes and choose one, without
a round trip of editing rules, reloading a model and rebuilding a bundle. Other
programs can use the same HTTP API, for example to work through the sentences
the creator has marked.

The tool is not built around one speech engine, one book structure or one
assistant. Engines plug in as adapters, a project file describes any outline,
and marks are names the user defines. The
[Qt audition utility](voice-audition.md) remains available for timestamped
notes on pinned audio.

## Why a web page

The user chose a browser page for the week of the first audiobook delivery
(decision of 2026-11-11) because it was the quickest to build; a Qt window can
provide the same functions. The generation process and its commands are the
durable part and the page is a replaceable layer. Review of generated speech in
NagiFlow itself is designed as a subsystem of the
[roadmap](../docs/13-roadmap.md), not built on this tool.

## Parts of the tool

- `voice_audition_web/store.py` owns the project outline, the unit state, the
  takes and the assembly. It imports neither an engine nor the web framework.
- `voice_audition_web/engines/` holds one module per speech engine. The
  package docstring states what an adapter provides: its adjustable parameters,
  which parameter gives other takes, whether single-character readings can be
  shown and replaced, how existing audio is described, and generation.
- `voice_audition_web/server.py` serves the page and the API and runs
  generation jobs one at a time.
- `voice_audition_web/index.html` is the page; it needs no build step. It
  draws the generation controls and reading choices the adapter declares.

## Start

Run with the Python that the workspace's engine needs:

```powershell
& PYTHON -I tools/voice_audition_web/server.py WORKSPACE
```

The server prints the page address, writes it to `audition-web-url.txt` in the
workspace, and then sends all further output to `audition-web.log` there. It
listens on 127.0.0.1 only. Every request needs the token from
`audition-web.token` (created on the first start and kept, so the address stays
the same across restarts), and requests whose `Host` or `Origin` is not the
tool's own address are refused. `--no-engine` serves the page for listening,
marking and adjusting without loading an engine.

When the adapter says its output is reproducible, the server regenerates one
unit whose parameters are recorded and compares the result with the existing
file before it accepts generation requests. If the bytes differ, generation
stays disabled and the page says so.

## Workspace files

`audition-project.json` describes the content in the tool's own format:

- `title`, and `audio`, the path pattern of the unit files, by default
  `units/{id}.wav` (PCM16 mono WAV, one sample rate per part).
- `outline`: a tree of any depth. A node has a `title` and `children`, or it is
  a part with `id`, `title` and `units`. A part plays, and later exports, as
  one file.
- A unit has `id` and `text`, and optionally `spoken` (the text to send to the
  engine when it differs), `role` and `pause`.
- `pauses` maps the pause names used by units to the seconds of silence after
  the unit; `roles` maps role names to `emphasis` (shown bold) and default
  engine `parameters`. The names are the project's own.

A book's own rules, such as how chapters map to parts or which pause follows a
paragraph, belong in the script that writes this file, not in the tool.

`audition-web.json` holds the tool settings: `port`; `approved`, the part ids
approved before the tool was used; `marks`, the initial marks; optionally
`unit_processor`, a `MODULE:FUNCTION` in the workspace called as
`function(samples, rate, text)` and returning `(samples, report)`, applied to
every unit at assembly; and `engine`, with `adapter` naming a module in
`engines/` and that adapter's own settings.

The tool adds:

- `audition-state.json`: the marks; the approved parts; and per unit its marks,
  note, takes with their text, parameters and reading overrides, the take in
  use, gain and the pause after the unit. Only the server writes it,
  atomically.
- `takes/ID/NNN.wav`: every take. Takes are never overwritten or deleted.

The unit file always holds the take in use, so programs that read the unit
files keep working. Before the first new take of a unit is stored, the existing
file is registered as take `000`. If a unit file was changed by something else,
the changed file is registered as a new take instead of being overwritten.

## Page

The outline is on the left, the sentences of the open part in the middle, and
the panel for the selected sentence on the right. A part plays as one file
assembled from the takes in use, so what is heard is what a later export
contains.

Each sentence shows its waveform under the text, so pauses, length and loudness
can be judged before listening. All waveforms of a part share one time scale,
the playing position moves across the sentence being played, and a click on a
waveform plays from there, as it does on the waveform of a take. The part is
approved with the button in its heading, which stays in view.

Keys, when focus is outside a text field: Space plays or pauses, Up and Down
move between sentences, Enter plays the sentence alone, M adds the first mark
to the sentence being played and pauses, 1 to 9 switch the mark with that
position, and G generates. The header has a button that lists the keys.

The panel puts each control where the listening task needs it. The layout
follows the user's feedback of 2026-11-11 and changes with further feedback.

The upper part of the panel scrolls and holds what is edited:

- Marks and note: any number of marks per sentence. The user defines the
  names; the tool gives them no meaning. Which mark asks for whose attention
  is an agreement between the people and programs working on the project.
  Marks are added, renamed and removed in the panel itself; a renamed mark
  stays on its sentences, and removing a mark that sentences carry asks once
  more.
- The text to speak, in one box, because to the user the sentence is one
  thing: typing in the box changes characters and punctuation, and each
  character carries above it the reading the engine will use, when the engine
  reports readings. The project text is not changed. Substituting a homophone
  by typing is the dependable way to change a reading, since character and
  reading then agree. A tone or a reading can also be set on a character as
  written, from the label above it (a second click closes the settings); the
  settings list every reading the character can supply, such as both readings
  of 熟, beside the tones of the current one; but
  an engine that also reads the characters may not follow it (observed with
  GPT-SoVITS on 2026-11-11: the requested reading of 角 in 角色 was sent and
  spoken as asked in one sentence and not in four takes of another). A reading
  set on a character stays on it when the text around it is edited.
  A label needs the adapter to say where in the typed text its character is.
  Text the engine reads in words of its own, such as digits, shows those
  readings together above that stretch of the text, each one changed like the
  reading of a character; they move into free space beside the stretch when
  they are wider than it. Rewriting the stretch in characters is the
  dependable way to change such a reading, and the settings of the reading
  say so.
  Text the adapter gives no reading for carries no label; with the GPT-SoVITS
  adapter that is words in Latin letters. Showing a reading over a whole
  word, as a language written in words needs, is not built (decision of
  2026-11-11: after the first audiobook delivery).
- Speaking rate, when an engine control scales it: shown and set in spoken
  characters a minute (words, for scripts written with spaces), measured as
  the count in the text sent divided by the length of the take. A new target
  is converted to the engine's control from the rate measured on the take in
  use, so the result is approximate. The engine's own value is not shown in
  the panel; a take shows it in its tooltip.
- The engine's other main parameters.
- Other adjustments, folded away: the engine's advanced parameters, and gain
  and pause after the sentence, which apply at assembly without regeneration.

The lower part stays in view and holds the result and the main action:

- Takes, oldest first, so a new take appears next to the generate row. Each
  shows its waveform on a scale shared by the takes of the sentence, plays from
  a click on the waveform, and can be put in use.
- The generate row: one button and the number of takes to make, one by
  default. Edits that have not been generated yet are generated first with the
  reroll value of the take in use, so that take differs only by the edits;
  every other take gets a reroll value the sentence has not used. The row
  states which edits a press applies and whether the reroll value is kept, or
  why generation is unavailable.

## API

All paths need the header `X-Audition-Token` (or `?token=`). Bodies are JSON.

| Request | Purpose |
|---|---|
| `GET /api/status` | Engine name, state, parameters and capabilities; state revision; generation jobs |
| `GET /api/book` | Title, parts with their path, counts and approval, and the marks |
| `GET /api/part?id=ID` | Units of a part with times, waveform, state and takes |
| `GET /api/part/audio?id=ID` | Assembled part as WAV |
| `GET /api/take/audio?unit=ID&take=NNN` | One take as WAV |
| `GET /api/take/peaks?unit=ID&take=NNN` | Waveform and length of one take |
| `POST /api/readings` | Final readings for `{unit, text, overrides}` |
| `GET /api/character?c=字` | Readings a character can supply |
| `POST /api/generate` | Queue takes: `{unit, text, overrides, parameters, count, values, select, changed, origin}` |
| `POST /api/select` | Use a take: `{unit, take}` |
| `POST /api/update` | Change `marks`, `note`, `gain_db`, `gap_after`, `heard`, `changed` of `{unit}` |
| `POST /api/marks` | Define the marks in order: `{marks: [{id, name}]}` |
| `POST /api/approve` | Approve or reopen a part: `{part, approved}` |
| `GET /api/marked?mark=NAME` | Units carrying a mark, or any mark when none is named |

A waveform is a list with one value for each fiftieth of a second, the loudest
sample of that window on a scale of 0 to 100.

In `POST /api/marks`, an entry with the `id` of an existing mark keeps that
mark on its units, so a new `name` renames it; an entry without `id` adds a
mark; a mark left out is taken off every unit. A rename to an empty name or to
a name another mark has is refused.

In `POST /api/generate`, `count` draws that many unused values of the reroll
parameter and `values` names them; `select` puts the new take in use and
`changed` then shows the unit as changed and not yet heard; `origin` is a free
label stored with the take. A request with the text, parameters and overrides
of an earlier take puts that take to use instead of generating, but when the
adapter reports readings, only if the readings it would use now equal those
recorded with the take; a changed reading table therefore leads to a new
take, and so does an existing file registered without recorded readings.
An override names the position of a character in
the normalized text, the character and the reading, for example
`{"i": 3, "char": "好", "reading": "hao4"}`. Positions come from
`POST /api/readings`.

## GPT-SoVITS adapter

`engines/gpt_sovits.py` runs in the GPT-SoVITS runtime Python and sends the
request parameters of the "我媽" workspace's `gpt/generate.py`. Readings are
pinyin with a tone digit, labelled in bopomofo, and replace the engine's
result after its tone changes. A reading can be typed in pinyin or in
bopomofo. A syllable missing from the engine's syllable table
(`opencpop-strict.txt`), such as bia (ㄅㄧㄚ), is built from an initial and
a final the table uses elsewhere (b as in ba, ia as in dia); the model was
not trained on such a combination, so the result is to be judged by ear.
Readings that no initial and final of the table can spell are refused. Its parameters are speed, seed (the reroll
parameter), temperature and top_k; the engine has no pitch parameter.

The engine reads normalized text: simplified characters, numerals in place of
digits, no words in Latin letters (it reads those by its English rules), and
two characters swapped for others. The adapter finds each normalized character
in the typed text by aligning the two as a longest common subsequence, so a
label sits on the character as written and a numeral written after digits,
as in "5萬", keeps its own label. Readings left without a character are the
engine's own words for digits and some symbols; the adapter reports them on
the stretch of digits they come from, split between stretches only when each
digit has one reading, as in "4、5".

The first generation after the model loads differs in a few bytes from every
later one (observed 2026-11-11: same length, different hash, identical from the
second run on), so the adapter asks the server to discard one generation
before the reproduction check.

## Checks

```powershell
& PYTHON -I tools/voice_audition_web/test_store.py WORKSPACE PART_ID [EXPECTED_WAV]
```

The check copies one part into a temporary folder and verifies the outline,
the state round trip, the registration of existing audio before a take replaces
it, the handling of audio changed outside the tool, marks, and an interrupted
save. With `EXPECTED_WAV` it also verifies that an unadjusted assembly equals
an assembly made by another program from the same unit files.
