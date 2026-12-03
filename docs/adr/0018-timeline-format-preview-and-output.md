# ADR-0018: Data Format, Preview and Output of the Timeline

- Status: Accepted
- Date: 2026-12-03
- Deciders: project owner

## Context
Narration, pictures and music are placed on a timeline to form a video that is previewed while it is edited: clips are split, trimmed and moved; there are text layers with shadow and outline, picture-in-picture, fades and a volume per track; and changing one narration sentence leaves other passed narration unchanged (FR-5.1 in [03 Requirements](../03-requirements.md)). A video file is output with a list of chapter times (FR-5.3), optionally with subtitles burned in (FR-5.13), and the output file is checked for frame rate, encoding, complete decoding and loudness (FR-5.14). Music is lowered under narration (FR-5.8) and a vertical short is laid out again from selected scenes (FR-5.11).

This record covers three technical choices: the format in which a timeline is stored, how the picture is produced in the browser while editing, and what computes the output file. The layout of the timeline on the screen, what a clip shows and which keys do what are interface design and belong to the feature specifications.

The criteria: code loaded into the tool's own process or bundled into the browser interface is permissively licensed, and anything else runs as a separate program ([ADR-0015](0015-licence-recording-and-reporting.md)); the tool runs on Windows 11 and works offline (NFR-1, NFR-4); the graphics card of the baseline computer is shared with the engines ([ADR-0017](0017-graphics-memory-sharing.md)); open standards are preferred where they can carry the content (design principle 4 in [01 Vision & Scope](../01-vision.md)); what is previewed matches what is output; an edit shows its result without a noticeable wait; and the choices agree with the storage of [ADR-0006](0006-project-and-asset-storage.md), the audio output of [ADR-0011](0011-audio-output.md) and the playback of [ADR-0013](0013-waveform-and-playback.md).

What the sources say, as read on 2026-12-03:

- OpenTimelineIO 0.18.1 was [uploaded to PyPI on 2025-11-09 under the Apache 2.0 licence](https://pypi.org/project/opentimelineio/). Its [feature matrix](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/docs/tutorials/feature-matrix.rst) marks tracks, clips, gaps, markers, nesting and transitions as supported by the format and audio and video effects as not supported. Its documentation of the timeline structure states that [the format says nothing about the impact of an effect on a clip](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/docs/tutorials/otio-timeline-structure.md). Its [file format specification](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/docs/tutorials/otio-file-format-specification.md) calls itself a draft as of Beta 13, gives each data type its own version instead of a version of the file, and provides a metadata dictionary that the core only carries along and that is grouped by namespace. Its time type [holds a value and a rate that are both floating-point numbers](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/src/opentime/rationalTime.h).
- Kdenlive 25.04 [imports and exports OpenTimelineIO and notes that effects, filters and transitions are not exported, as each application uses its own standard](https://kdenlive.org/news/releases/25.04.0/).
- FFmpeg 9.1 was [released on 2026-11-20](https://ffmpeg.org/download.html). It is [under the LGPL version 2.1 or later, and the GPL applies to all of it when its optional GPL parts are used](https://ffmpeg.org/legal.html). In its [filter documentation](https://ffmpeg.org/ffmpeg-filters.html), the `xfade` filter requires both inputs to have a constant frame rate and the same resolution, pixel format, frame rate and timebase; the `concat` filter requires every segment to start at timestamp 0 and corresponding streams to have the same parameters; the `subtitles` and `ass` filters draw with the libass library and accept a directory of fonts; and the default curve of the `afade` filter is linear. In its [format documentation](https://ffmpeg.org/ffmpeg-formats.html), the concat demuxer requires all files to have the same streams, and the `ffmetadata` format holds chapters with a start, an end and a title. Its [command documentation](https://ffmpeg.org/ffmpeg.html) describes loading a filter graph from a file and an output mode that duplicates and drops frames to reach a constant frame rate.
- MDN marks the WebCodecs video decoder as [of limited availability, available only in secure contexts and available in dedicated workers](https://developer.mozilla.org/en-US/docs/Web/API/VideoDecoder), and states that [seeking to a time requires finding the preceding key frame and decoding every frame up to the target](https://developer.mozilla.org/en-US/docs/Web/API/WebCodecs_API/Video_processing_concepts).
- Mediabunny 1.66.5 is [under the MPL-2.0 and declares no runtime dependencies besides type declarations](https://www.npmjs.com/package/mediabunny). Its [README](https://github.com/Vanilagy/mediabunny/blob/main/README.md) describes it as written in TypeScript for reading and writing media files in the browser, and states that modifications must be published only when modified source is distributed.
- The Kdenlive manual states that its [timeline preview rendering works in chunks of 25 frames, covers only the video, and speeds up playback, not editing](https://docs.kdenlive.org/en/tips_and_tricks/tips_and_tricks/timeline_preview_rendering.html).
- Shotcut, on introducing a low-resolution preview, stated that [preview scaling does not provide perfect fidelity](https://shotcut.org/blog/new-release-200217/).
- HyperFrames, which renders a web page frame by frame in a headless browser, states that [fonts and Chrome versions differ between computers, so a render can shift by a pixel from one machine to the next](https://hyperframes.heygen.com/concepts/determinism).
- YouTube requires of chapters that [the first starts at 00:00, there are at least three, and each lasts at least 10 seconds](https://support.google.com/youtube/answer/9884579).

## Options Considered
The stored format:

1. A format of the tool's own, with OpenTimelineIO as an export — carries everything FR-5.1 names; the open format is used where it can carry the content. The tool maintains the format and its versions.
2. OpenTimelineIO as the stored format — an open format read by several editing programs. It has no fields for text, position and scale, volume or keyframes, so these would sit in metadata that no other program interprets, and its times are floating-point.
3. MLT XML — expressive enough, but its meaning is that of the modules of the MLT engine, which this record does not choose.
4. FCPXML — a helper reported that it has elements for nearly everything needed. It is a format owned by one vendor and described by that vendor as covering only part of a project. Not verified.
5. EDL or AAF — a helper reported that EDL holds a single video track and that the AAF specifications date from 2005. Not verified.

What computes the output file:

1. FFmpeg run as a separate program with a filter graph built from the timeline — the same program as [ADR-0011](0011-audio-output.md); its documentation covers cross-fades, overlays, chapters and burned-in subtitles.
2. A web page captured frame by frame in a headless browser, then encoded by FFmpeg — the preview and the output run the same code. A browser and its runtime are added to the installation, and the result still depends on the fonts and browser version of the computer.
3. Encoding in the browser with WebCodecs — the same code as the preview, but the output depends on the browser and its tab staying open, outside the background jobs of [ADR-0005](0005-job-scheduling.md).
4. The `melt` program of MLT, or GStreamer Editing Services — a helper reported that MLT describes `melt` as a test tool and publishes no Windows build of it. Not verified.
5. A Python video library (MoviePy, Movis) — a helper reported that MoviePy is slower than FFmpeg used directly and is looking for maintainers, and that Movis has had no release since 2023. Not verified.
6. Remotion — its licence is not an open-source licence and it requires React, while the interface uses Vue ([ADR-0008](0008-frontend-framework.md)). Reported by helpers; not verified.

How the preview is produced:

1. Composited in the browser, decoding video with WebCodecs and drawing on a canvas — an edit shows at once, and a frame is fetched by its time. The preview and the output are then two programs.
2. Video elements drawn onto a canvas — the least code. A helper reported that a video element does not guarantee seeking to an exact frame. Not verified.
3. Rendered by FFmpeg on the backend in segments and played in the browser — the preview is the output. A change shows only after its segment is rendered again, and no ready open-source implementation for the browser was found by a helper.
4. FFmpeg compiled to WebAssembly — a helper reported that its core is under the GPL and that it runs at a small fraction of native speed. Not verified.

For the timeline itself as a screen element, a helper found no mature component that is permissively licensed, independent of React and built for clips on tracks: the Vue components found were at version 0.1, and the others were under the AGPL or a custom licence. Not verified.

## Decision
1. **A timeline is stored in a format of the tool's own**, in the project database of [ADR-0006](0006-project-and-asset-storage.md). A clip records which asset it uses and the range of that asset; the asset itself is not changed. Replacing one narration sentence therefore changes one reference.
2. **Times are stored as integers, not as floating-point seconds.** The frame rate of a timeline is stored as two integers, so that 30000/1001 is exact. The unit of the integers is set in the architecture stage.
3. **The format carries a version number**, and a timeline stored in an older version is converted when it is read.
4. **OpenTimelineIO is an export format.** The backend writes it with the official Python package. Tracks, clips, gaps, cross-fades between clips, markers and asset paths are carried; text, position and scale, volume and fades of sound are not interpreted by other programs.
5. **The output file is computed by FFmpeg**, run as a separate program as in ADR-0011, from a filter graph that the backend builds from the timeline and passes in a file. The audio of the whole timeline is computed once, as ADR-0011 decides, and is not encoded in segments. Chapters are written into the file through the `ffmetadata` format.
6. **The preview is composited in the browser.** Video is decoded with WebCodecs and drawn on a canvas; Mediabunny, unmodified, reads the files; sound plays through the shared player of [ADR-0013](0013-waveform-and-playback.md). When an asset is too heavy to decode smoothly, the backend makes a lower-resolution copy with FFmpeg for the preview.
7. **Text is drawn once.** The backend draws each text layer, and burned-in subtitles, into images with transparency, and both the preview and the output use those images. What remains for the two programs to agree on is position, scale, opacity and fades, which the format defines numerically.
8. **The timeline as a screen element is drawn by the tool itself**; no timeline component is adopted.
9. **The output file is checked with `ffprobe` and FFmpeg** (FR-5.14), and the chapter list is checked against the rules YouTube publishes before it is output.

## Consequences
- Positive: editing shows its result at once; the output uses the program already chosen for audio, with no browser or second runtime added to the installation; the stored format holds everything the requirements name and is not bound to an engine; other editing programs can open the cut through an open format.
- Negative / costs: the preview and the output are two programs that must be kept in agreement, and each new kind of layer or transition is implemented twice; the tool maintains its own format and the conversion between its versions; a timeline exported to OpenTimelineIO loses its text and picture-in-picture unless those are first rendered into video; WebCodecs is not available in every browser, so the supported browsers of the preview are narrower than those of the rest of the interface.
- Follow-ups:
  - Confidence: high for the stored format, moderately high for the output, moderate for the preview. No measurement was found of how many videos a browser decodes at once on the baseline computer, or of how smoothly a timeline scrubs; this is measured on the baseline computer before stage 3 starts. Whether `localhost` counts as a secure context for WebCodecs is confirmed in the same measurement.
  - Revisit the output and the preview if the topic on pictures made by an AI assistant from a spoken description (FR-5.4) chooses web pages as the form of those pictures: a headless browser would then be part of the output anyway, and option 2 of the output is compared again.
  - Revisit decision 7 if drawing text into images proves too slow or too large for the subtitles of a long video.
  - Which library draws the text images, the unit of time, how a variable frame rate is handled on import, and whether the picture is rendered in segments so that only the changed part is computed again are left to the architecture stage. Helpers reported that similar tools convert variable-frame-rate sources on import and cache rendered segments by a hash of their content.
  - The licence of the FFmpeg build that is downloaded is recorded as ADR-0015 requires; a helper reported that common Windows builds that include libx264 are under the GPL, which the tool may run as a separate program.
