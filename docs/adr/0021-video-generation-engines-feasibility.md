# ADR-0021: Feasibility of AI Video Generation

- Status: Accepted
- Date: 2026-12-04
- Deciders: project owner

## Context
Stage 3 can generate a video clip from a text description or a reference image and use it as a visual (FR-5.6 in [03 Requirements](../03-requirements.md), Should). A generated clip can be placed on the timeline directly; if generation exceeds the baseline hardware of a graphics card with 8 GB of memory (NFR-2), it is labelled as such and can be assigned to another host.

This record does not choose an engine, for the reasons given in [ADR-0016](0016-image-engines-feasibility.md): engines are replaceable modules (FR-7.1), and models of this kind are replaced within months. It settles two things: whether at least one way to generate video is documented to run on the baseline hardware, and what engines of this kind need from the module framework. Licences are recorded and reported under [ADR-0015](0015-licence-recording-and-reporting.md) and are not a criterion here.

What the sources say, as read on 2026-12-03:

- Models within 8 GB. [Wan 2.2 TI2V-5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) is under the Apache-2.0 licence and generates from text or from an image; its publisher's [README](https://github.com/Wan-Video/Wan2.2/blob/main/README.md) states that it generates 720P video at 24 frames per second, that its own command runs on a graphics card with at least 24 GB, and that the publisher claims no rights over generated content. The [ComfyUI documentation](https://docs.comfy.org/tutorials/video/wan/wan2_2) states that this model should fit well on 8 GB with ComfyUI's own offloading. [CogVideoX-2B](https://huggingface.co/zai-org/CogVideoX-2b) is under the Apache-2.0 licence and generates from text only; its publisher's [README](https://github.com/zai-org/CogVideo/blob/main/README.md) gives a minimum of 4 GB with diffusers, a resolution of 720 by 480 at 8 frames per second, and notes that the memory figures were not tested outside NVIDIA A100 and H100 cards. The [README of Wan 2.1](https://github.com/Wan-Video/Wan2.1/blob/main/README.md) states that its 1.3B text-to-video model requires 8.19 GB and generates a 5-second 480P video on an RTX 4090 in about 4 minutes. [FramePack](https://github.com/lllyasviel/FramePack/blob/main/README.md) generates from an image, asks for at least 6 GB on Windows or Linux, reports 2.5 seconds per frame on an RTX 4090 and four to eight times slower on laptop cards, and downloads more than 30 GB of models.
- Programs. [diffusers 0.43.0](https://pypi.org/project/diffusers/) is under the Apache 2.0 licence; its [memory documentation](https://huggingface.co/docs/diffusers/main/en/optimization/memory) states that group offloading with streaming can need system memory of twice the size of the model, and its [callback guide](https://huggingface.co/docs/diffusers/main/en/using-diffusers/callback) reports each step and stops a generation by making the loop skip the remaining steps. [ComfyUI](https://github.com/Comfy-Org/ComfyUI/blob/master/README.md) is under the [GPL, version 3](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE), and states that it runs fully offline. Its [self-hosting guide](https://docs.comfy.org/development/deploy/self-hosting) states that any install is an API endpoint and that the server has no authentication by default. [WanGP](https://github.com/deepbeepmeep/Wan2GP/blob/main/LICENSE.txt) is under a licence of its own that forbids embedding it in a paid product.
- Services. The [Videos API of OpenAI](https://developers.openai.com/api/docs/guides/video-generation) was shut down on 2026-09-24 with no one-to-one replacement.

## Options Considered
1. Confirm feasibility and record what the module framework must provide; choose the engine before stage 3 starts — the choice is made with the models and measurements of that time. The workload of this function stays a rough estimate until then.
2. Choose the engine and model now — helpers reported that the models published in the year before this record need 14 GB to more than 32 GB and carry licences limited by revenue or territory, while the models within 8 GB are older. Not verified. Nothing was run on the baseline hardware, and no measured generation time on an 8 GB card was found.
3. Rely on a commercial service — no local hardware limit. It sends prompts and reference images off the machine, which NFR-4 does not allow as the only way, and a service can end, as the source above shows.

## Decision
We chose option 1.

1. **Feasible.** At least one model generates video from text and from an image within 8 GB according to documentation: Wan 2.2 TI2V-5B run through ComfyUI. CogVideoX-2B, the 1.3B model of Wan 2.1 and FramePack are further candidates. None of this was run.
2. **No engine is chosen.** The programs and models above are the starting list for the record that chooses, written before stage 3 starts. Generation time on the baseline hardware is a criterion of that choice.
3. **A module declares storage as well as memory.** Beside the graphics memory and system memory of [ADR-0017](0017-graphics-memory-sharing.md), a module states the storage its model files need, so that the tool can check it before downloading.
4. **Progress has two levels.** A model that generates a long clip in sections reports the section as well as the step.
5. **Cancellation waits for a step.** An engine stops between two steps, and one step can take tens of seconds. The module asks the engine to stop; the end of the process, as [ADR-0003](0003-engine-module-execution.md) decides, follows when that takes too long.
6. **An interrupted generation starts again.** No program read continues a generation from a step in the middle. A job that was interrupted is run again from its first step, with the same seed recorded.
7. **A module states what it returned.** Frame rate, number of frames, resolution and whether the clip has sound differ by model. The module returns them with the file, and the tool reads the file to confirm them.
8. **A clip is converted when it is placed.** A generated clip whose frame rate or resolution differs from the timeline's is converted by FFmpeg as [ADR-0018](0018-timeline-format-preview-and-output.md) decides for any clip. Models that add frames or raise the resolution are further modules, not part of this function.
9. **Exceeding the baseline.** A way of running whose declared need exceeds the baseline is labelled from the declaration of decision 3 and of ADR-0017, and is assigned to another host as ADR-0003 decides. A commercial service is not part of this record.

## Consequences
- Positive: the function is not blocked by the baseline hardware as far as the documentation read can show; the engine is chosen with the models of its time; what the module framework lacks for engines of this kind is known before the architecture is written.
- Negative / costs: the feasibility rests on what publishers and one program's documentation state, not on measurement; the one model that covers both text and image within 8 GB is documented for that only through a GPL-licensed program run as a separate process; generation on the baseline is expected to take minutes for a clip of a few seconds.
- Follow-ups:
  - Before stage 3 starts, one candidate is run on the baseline hardware and its time, graphics memory and system memory are measured; the list of models is read again.
  - Confidence is high that the function is feasible, and low for speed. If a clip of a few seconds takes more than about half an hour on the baseline, generation there serves only occasional use, and the acceptance of FR-5.6 is examined again.
  - The licences of the models that FramePack loads at run time were not read.
  - Helpers reported, not verified: one measurement on an RTX 4060 with 8 GB of 111 seconds for 33 frames at 480 by 480 with a four-step variant of Wan 2.2; that the acceleration packages flash-attn and triton publish no Windows builds and are optional; that commercial services share one form, a job that is submitted, polled and downloaded from an address that expires within an hour to two days; that Practical-RIFE (MIT) adds frames and Real-ESRGAN (BSD 3-Clause) raises resolution; that Pallaidium and LTX Desktop, two similar projects, generate locally by default and offer a remote service when the hardware falls short.
  - Recording that a clip was made by a generative model is covered by ADR-0015 and the vocabulary of the IPTC Digital Source Type; the disclosure a video platform asks for is left to the feature specifications.
  - Decisions 3, 4, 5 and 7 were written into [15 Module Protocol](../15-module-protocol.md) on 2026-12-04: the declaration's `storage` and `models`, progress by section and step, the declaration's `longest_step` as the basis of the time limit after a cancellation, and the properties returned with each file.
