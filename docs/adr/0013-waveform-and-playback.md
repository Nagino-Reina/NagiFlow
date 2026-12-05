# ADR-0013: Waveform Display and Playback in the Browser

- Status: Accepted
- Date: 2026-11-27
- Deciders: project owner

## Context
Speech is reviewed and corrected sentence by sentence: several takes per sentence with one selected, and markers and notes added (FR-3.2 in [03 Requirements](../03-requirements.md)). A section is listened to joined together while its pauses and volume are adjusted, before it is output (FR-3.4). A book holds thousands of sentences, each a short piece of audio. The interface runs in a browser and loads nothing from outside ([ADR-0008](0008-frontend-framework.md)); the backend serves the files ([ADR-0004](0004-backend-language-and-server.md)).

This record covers the technical choices: how sound is played, in what form audio reaches the browser, where waveform data is computed, and which library draws it. Where a waveform appears on a screen, what a row of the sentence list shows and which keys do what are interface design and belong to the feature specifications.

The criteria: a library loaded in the browser is permissively licensed ([ADR-0002](0002-third-party-licensing.md)); what is heard when a section is played matches the file that is output ([ADR-0011](0011-audio-output.md)); a sentence starts playing without a noticeable wait; memory and the number of page elements stay bounded for a book of thousands of sentences; and the choice does not close off the video timeline of a later stage.

What the sources say, as read on 2026-11-27:

- The [Web Audio API specification](https://www.w3.org/TR/webaudio-1.1/) lists sample-accurate scheduled playback among its features, and states that the start time given to a source is used exactly, without rounding to a sample frame. The playback rate of a buffer source is the speed at which the audio is rendered; the specification gives it no pitch correction.
- MDN describes the buffer source as [especially useful for audio with stringent timing requirements that can be kept in memory; a source plays once, and creating one is inexpensive](https://developer.mozilla.org/en-US/docs/Web/API/AudioBufferSourceNode). An audio buffer [is meant for snippets of typically less than 45 seconds and holds 32-bit floating point samples](https://developer.mozilla.org/en-US/docs/Web/API/AudioBuffer). Decoding [needs the complete file and resamples it to the sample rate of the audio context](https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData).
- A media element [corrects the pitch by default when its playback rate changes](https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/playbackRate).
- wavesurfer.js 8.1.1 is [under the BSD-3-Clause licence, has no runtime dependencies and ships its own type declarations](https://github.com/katspaugh/wavesurfer.js/blob/main/package.json). It [accepts pre-computed peaks with a duration, plays through a media element by default, and has a method that sets the position](https://github.com/katspaugh/wavesurfer.js/blob/main/src/wavesurfer.ts). Its [regions plugin](https://github.com/katspaugh/wavesurfer.js/blob/main/src/plugins/regions.ts) gives a region content that can be edited and dragged. Its [README](https://github.com/katspaugh/wavesurfer.js/blob/main/README.md) describes it as a player with a waveform visualisation and recommends pre-computed peaks for large files.
- [peaks.js 4.0.0](https://www.npmjs.com/package/peaks.js), released in August 2025, is under the LGPL-3.0.
- The audio component of Gradio [depends on wavesurfer.js](https://github.com/gradio-app/gradio/blob/main/js/audio/package.json).
- Pandrator, an audiobook tool, [mounts one shared audio player for the active row, noting that a player per row costs thousands of page elements and hundreds of media elements](https://github.com/lukaszliniewicz/Pandrator/blob/main/web/src/lib/SegmentAudioPreview.svelte), and [plays the segments of a list in sequence with one audio object](https://github.com/lukaszliniewicz/Pandrator/blob/main/web/src/lib/generation-playback.svelte.ts).
- Starlette's `FileResponse` [supports HTTP Range requests since version 0.39.0, with a security fix to its parsing in 0.49.1](https://github.com/Kludex/starlette/blob/main/docs/release-notes.md).
- MDN describes as a [best practice for static resources to put a version or hash in the address and never modify the resource, which allows the `immutable` directive](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cache-Control).
- [signalsmith-stretch 1.3.2](https://www.npmjs.com/package/signalsmith-stretch), a library that changes speed without changing pitch, is under the MIT licence.

## Options Considered
1. Playback through the Web Audio API with decoded buffers, one shared player — sentences and pauses are scheduled on the audio clock, so a section played in the browser matches the output file; a decoded sentence starts at once. Decoded audio occupies memory, and changing the speed changes the pitch.
2. Playback through media elements — what the similar tools read do; little code, and speed changes keep the pitch. A media element has no scheduled start, so a pause between sentences depends on a timer of the page.
3. A playback library (Howler.js, Tone.js) — a helper reported that Howler.js has had no release since 2023 and no scheduled start, and that Tone.js schedules precisely but is built around musical time. Not verified beyond the release date and licence of Howler.js.
4. wavesurfer.js for the waveform — permissive, without dependencies, typed, with regions for markers, and it draws from peaks without the audio file. It is designed to play the audio itself, so driving it from another player is not its usual use.
5. peaks.js — LGPL-3.0, with unsettled questions when such a library is bundled into the frontend's files, and no release for over a year.
6. Drawing the waveform on a canvas in the tool's own code — full control, and the work of zooming and of dragging markers. The fallback if wavesurfer.js does not fit.
7. Computing peaks in the browser — needs the whole file downloaded and decoded for every waveform shown.

## Decision
We chose options 1 and 4.

1. **Playback.** Sound is played through the Web Audio API from decoded buffers by one player shared by the page. When a section is played, the sentences and the pauses between them are scheduled on the clock of the audio context.
2. **Memory.** Decoded audio is kept for the section being reviewed and released when the creator moves on.
3. **Audio sent to the browser.** Audio for review is sent in a lossless form the browser decodes, without the padding a lossy encoder adds. The address of an audio file identifies one version of one output; since output is never overwritten (FR-1.4), the response is marked as unchanging.
4. **Waveform data.** The backend computes the peaks of a piece of audio when it is produced and keeps them with it. The browser draws from the peaks and does not need the audio file to show a waveform.
5. **Waveform component.** wavesurfer.js draws the waveform, with its regions plugin for markers. It is used for display; the sound comes from the player of point 1, which sets the position shown.
6. **Constraint on the interface design.** A waveform component is not created for every row of a long list; the feature specifications decide where a waveform appears.

## Consequences
- Positive: what is heard when a section is played matches the output file; one way of playing serves a single sentence, a section and, later, several tracks against a picture; a waveform appears without downloading audio; the libraries in the browser are permissively licensed.
- Negative / costs: the player, its scheduling and its memory handling are code of the tool; listening at a higher speed changes the pitch unless a further library is added; the peaks are one more thing stored with each piece of audio.
- Follow-ups:
  - Listening at a changed speed without a change of pitch is not a requirement; signalsmith-stretch is a candidate if it becomes one. Not run.
  - How well wavesurfer.js works when it is driven by another player is found out when the review screen is built. If it does not fit, the tool draws the waveform itself from the same peaks.
  - The sample format and density of the peaks, and the file format sent for review, are set in the architecture stage. A helper reported that Chromium does not list 24-bit WAV among the formats it decodes; not verified.
  - The rule of browsers that sound may start only after the creator has acted on the page applies to the audio context; a helper's report, not verified in the original language of the source. Confirmed on 2026-12-05 in the original: "If an AudioContext is created before the document receives a user gesture, it will be created in the "suspended" state" ([Chrome autoplay policy](https://developer.chrome.com/blog/autoplay)), and MDN's [Web Audio best practices](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Best_practices) advise creating or resuming the context inside a user gesture.
  - Playback of several tracks against a picture is examined with the timeline.
  - Confidence is high for playback through the Web Audio API and moderate for wavesurfer.js. The decision on the component is revisited if its licence or maintenance changes, or if the timeline's record chooses a component that also covers this use.
