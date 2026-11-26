# ADR-0011: Joining, Encoding, Tagging and Loudness of Audio

- Status: Accepted
- Date: 2026-11-26
- Deciders: project owner

## Context
The speech of a section is generated sentence by sentence. For output, the sentences of a section are joined into one file with pauses set from the structure of the text and adjustable one by one, the volume can be adjusted, and the file is tagged and named with a sequence number and the section title; the output format is a set of options, of which m4a (AAC, 192 kbit/s, 48 kHz) is the first (FR-3.4 in [03 Requirements](../03-requirements.md)). Other formats follow (FR-3.8, Should). On output the audio is normalised to −16 LUFS with a true peak of at most −1.5 dBTP, and acceptance is a measurement of the output file (FR-5.7, Should). Engines produce audio at different sample rates, and one section can hold sentences from more than one engine.

The criteria: code loaded into the tool's own process is permissively licensed, or is unmodified LGPL or MPL code ([ADR-0002](0002-third-party-licensing.md)); Windows 11; works offline once installed; the pause between two sentences is exact; the result is the same on every run; and the tags are read by the players an audiobook is played in.

What the sources say, as read on 2026-11-26:

- FFmpeg [is licensed under the LGPL version 2.1 or later, and becomes subject to the GPL when its optional GPL parts are used](https://ffmpeg.org/legal.html). Version 9.1 was released on 2026-11-20, and [the project's download page](https://ffmpeg.org/download.html) links to two third-party sources of Windows builds.
- FFmpeg's [native `aac` encoder is its default AAC encoder, and setting a bit rate selects constant bit rate mode; `libfdk_aac` is incompatible with the GPL and needs a build configured as non-free](https://ffmpeg.org/ffmpeg-codecs.html).
- FFmpeg's MP4 writer [maps `title`, `artist`, `album_artist`, `composer`, `album` and `media_type` to the iTunes-style atoms `©nam`, `©ART`, `aART`, `©wrt`, `©alb` and `stik`, and writes track and disc numbers](https://github.com/FFmpeg/FFmpeg/blob/n9.1/libavformat/movenc.c). The file has no atom for a narrator.
- FFmpeg's [`loudnorm` filter reverts to its dynamic mode when the conditions of its linear mode are not met, and resamples to 192 kHz in dynamic mode; its `ebur128` filter measures true peak on an over-sampled copy of the signal. The `loudnorm` documentation states that the measurement of a mono file meant for playback on a stereo system is perceptually incorrect, and offers an option that compensates](https://ffmpeg.org/ffmpeg-filters.html).
- [Recommendation ITU-R BS.1770-5](https://www.itu.int/rec/R-REC-BS.1770) of November 2023 is the version in force for measuring programme loudness and true-peak level.
- Apple Podcasts [recommends an overall loudness of about −16 dB LKFS within 1 dB and a true peak of at most −1 dB FS, measured according to BS.1770-5 and applied before encoding; for WAV and FLAC sources it does not accept single-channel audio and asks for two identical channels](https://podcasters.apple.com/support/893-audio-requirements).
- Audiobookshelf's scanner [reads the `composer`, `album` and `artist` tags](https://github.com/advplyr/audiobookshelf/blob/master/server/scanner/AudioFileScanner.js).
- The Python bindings of FFmpeg, [PyAV 19.0.2](https://pypi.org/project/av/), declare the BSD-3-Clause licence; in [an issue reporting that the published wheels are in fact under the GPL](https://github.com/PyAV-Org/PyAV/issues/2270), a maintainer answered that the licence covers the source code, not the binary wheels.
- [mutagen 1.48.1](https://pypi.org/project/mutagen/), a library that writes tags, is under GPL-2.0-or-later. [soundfile 0.14.0](https://pypi.org/project/soundfile/), which reads and writes WAV files, is under the BSD 3-Clause licence and has a Windows wheel.
- On Windows, [a file name may not contain `< > : " / \ | ? *`, may not be a reserved device name such as `CON` or `NUL`, and should not end with a space or a period](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file).

## Options Considered
1. FFmpeg run as a separate program, with joining done by the tool — the tool reads the sentences, brings them to one sample rate, inserts the pauses, applies the volume and sends the result to FFmpeg, which encodes and writes the tags. Any build of FFmpeg can be used, since it is not loaded into the tool's process. Pauses are exact to the sample, and no list of thousands of files is involved. The tool carries the code for joining and resampling.
2. FFmpeg run as a separate program, with joining done by FFmpeg from a list of files — less code in the tool. A helper reported that the listed files must share one format and that silence has to be supplied as files or filters; five of six similar tools read were reported to work this way and one to send audio from Python to FFmpeg. Not verified.
3. FFmpeg loaded into the tool's process through PyAV — no separate program to find. The published wheels carry GPL components by the maintainers' own account, which ADR-0002 does not allow in the tool's process.
4. A tagging library in the tool's process — the libraries a helper found that write MP4 tags are under the GPL; mutagen's licence was read directly. Not needed when FFmpeg writes the tags in the same run.
5. Loudness with `loudnorm` — one filter that reaches a target. It changes to dynamic mode by itself when the target cannot be reached with one gain, which alters the level over time without the creator having asked for it.
6. Loudness measured in the tool's process — a helper reported that pyloudnorm has no true-peak measurement and that the bindings of libebur128 lack wheels for recent Python versions on Windows. Not verified.
7. Two identical channels by default — sounds as loud as a stereo programme at the same figure and matches what Apple Podcasts asks of WAV and FLAC sources; the bit rate is shared between two channels that carry the same signal.

## Decision
We chose option 1.

1. **FFmpeg is a separate program.** The tool runs the FFmpeg executable as a process of its own and does not load FFmpeg's libraries. The project does not distribute FFmpeg: the creator obtains it, and the tool finds it and reports when it is missing. No tagging library and no FFmpeg binding is loaded into the tool's process.
2. **Joining.** The tool reads the audio of each sentence, converts it to the output sample rate, inserts the pauses, applies the volume, and passes the joined audio to FFmpeg through its standard input.
3. **Encoding.** The first format is m4a with FFmpeg's native `aac` encoder at 192 kbit/s and 48 kHz. Further formats are further options on the same path. `libfdk_aac` is not used.
4. **Loudness.** Loudness and true peak are measured according to BS.1770-5 with FFmpeg's `ebur128` filter. One constant gain brings a section to the target. When that gain would put the true peak above the limit, a limiter is applied and the result says so. `loudnorm`'s dynamic mode is not used. Each section is normalised on its own. After encoding, the output file is decoded and measured again, and that measurement is the one reported. No loudness metadata is written.
5. **Channels.** The default output is one channel, and the target of −16 LUFS is the value measured on the file as it is. The number of channels is one of the settings of an output format.
6. **Tags.** FFmpeg writes the tags in the same run: the section title as `title`, the title of the book as `album`, the author as `artist`, the narrator as `composer`, the sequence number with the total as the track number, and the cover image when there is one.
7. **File names.** The sequence number comes first. Characters Windows does not allow are replaced, reserved device names are avoided, trailing spaces and periods are removed, and the length is limited.

## Consequences
- Positive: any build of FFmpeg serves, whatever its licence; one run encodes and tags; pauses are exact; the same input gives the same level on every run; any loudness meter confirms the figure on the output file.
- Negative / costs: FFmpeg is one more thing to install; joining and sample-rate conversion are code of the tool; a one-channel file at −16 LUFS sounds louder on two loudspeakers than a stereo programme at the same figure; a section whose peaks are high relative to its loudness gets a limiter.
- Follow-ups:
  - The library for sample-rate conversion is chosen in the architecture stage.
  - How often a limiter is needed, and by how much AAC encoding raises the true peak, are measured on real sections; no figures were found.
  - The size of the loudness difference between a one-channel file and the same audio in two channels was reported by a helper as about 3 LU, derived from BS.1770-5; the text of the Recommendation was not read.
  - That Audiobookshelf treats `composer` as the narrator is a helper's report; only the tag names in its scanner were read. Which tag version an MP3 file gets is decided when that format is added.
  - Platforms that state their requirement as an RMS level with a lower peak limit (a helper's report on audiobook retailers) are not covered; a further set of output settings would serve them.
  - Confidence is high for FFmpeg as a separate program and for the tags, and moderate for the loudness procedure until it has been measured. The decision is revisited if a permissively licensed way to encode AAC and write MP4 tags inside the tool's process appears, or if measurements show that one constant gain with a limiter gives audibly poor results.
