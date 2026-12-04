# Voice audition utility

The utility lets a creator locate problems in pinned experimental audio and keep
timestamped notes while comparing takes. It runs in the Qt environment of the
earlier desktop proof, `.logs/d1-env`, which is ignored by Git; the script that
creates it, `d1/setup.ps1`, is in Git history at `768707d`. It is a local
experiment tool, not part of the new application.

From the repository root, run:

```powershell
& .logs/d1-env/Scripts/pythonw.exe -I -B tools/voice_audition.py .logs/ai-workspaces/2026-10-13-audiobook-passage-01
```

When the environment was created by uv, its `pythonw.exe` starts the console
`python.exe` and a terminal window appears. To avoid it, run the base
interpreter's `pythonw.exe` (the `home` in `.logs/d1-env/pyvenv.cfg`) on a
script that adds `.logs/d1-env/Lib/site-packages` with `site.addsitedir` and
runs this utility with `runpy`.

An experiment must contain `script.txt`, `manifest.json` and `result.json` with
pinned PCM16 mono WAV paths, hashes, rates, sample counts and matching review-unit
text/time ranges. Optional `review.json` supplies previous overall feedback and
the user-preferred initial take. No model is loaded and audio files are read-only.

- Review units are shown by their position in the script ("第 3 句"), not by
  their unit ID. The waveform labels each unit's start with that number and
  skips a label that would overlap the previous one; the script list, marker
  list and marker status use the same number.
- Click a waveform position or script unit to seek. Space toggles playback;
  left/right arrows seek three seconds when focus is outside a text field.
- Switch takes to align the same review unit's elapsed time, clamped to the new
  unit's end. This is a convenient comparison position, not word alignment.
- Press M or the mark button to pause and capture the player's millisecond
  position. Choose a problem category and enter a note; edits save automatically.
- Select a marker to seek back, or delete the selected marker. Text fields keep
  their normal typing behavior instead of triggering playback shortcuts.
- Drag a diamond handle at the bottom of the waveform to adjust a marker. The
  preview does not write notes; releasing saves its new time and review unit
  while preserving its identity, category and note. Escape cancels the gesture.
- Transport, mark and delete actions use icons with tooltips and accessible
  names. Collapsed take/category dropdowns ignore the mouse wheel, including
  when focused; open the dropdown to intentionally select an option.

The default sidecar is `audition-notes.json` inside the experiment. `--notes PATH`
chooses a separate sidecar, useful for verification. Notes pin the script and take
hashes plus each marker's take, audio hash, time, unit, category and text. A Qt
lifetime lock prevents two tool instances writing the same notes. Atomic writes
preserve the last saved file, and unexpected external changes block saving.
Malformed or mismatched notes are rejected rather than reset. Playback begins
paused; point annotations do not change production approval or source audio.

The window supports a minimum size of 920×740 logical pixels. Use the installed
runtime directly; this utility does not install dependencies or qualify packages
on other machines. Native playback positions are review aids rather than a
sample-accurate alignment claim. Listen to assess audio quality yourself.
Use `--minimized` for a background restart that leaves focus with your current
application. UI verification should use a separate note file and an offscreen
Qt platform while the user is working.

Focused storage/mapping checks:

```powershell
& .logs/d1-env/Scripts/python.exe -I -B tools/test_voice_audition.py
```
