# 01 · Vision & Scope

Updated: 2026-10-07. Status: adopted architecture direction and design specification; implementation and proof gates remain pending. The user broadly accepted the desktop proposal and explicitly required direct external-AI operation without GUI automation. Candidate libraries and release gates are not claimed as tested.

## Product definition

NagiFlow is a desktop, project-based multimedia editor with integrated AI content generation and model customization. It manages images, audio, video, text/subtitles, animation, references, datasets and models through shared Assets and versions. Media editing works with existing material while AI engines are disconnected.

Two application modes:
1. **Media editing:** assets, preview, inspector, timeline, AI voice/image/animation production and model/dataset customization. Live2D asset generation has equal standing with other AI media generation.
2. **Real-time streaming:** live camera motion or LLM-generated script/dialogue drives character performance and voice. It shares assets/model profiles with editing, but does not require a finite timeline or complete script.

Live2D has two source families and two outputs: video/camera motion or script/dialogue context, producing reusable media or a live stream. All four combinations remain required workflow targets; see [11](11-feature-realtime-and-media-generation.md).

## Product interfaces

The desktop is the human-facing interface, not the only operating channel. External assistants and scripts have direct, discoverable, versioned commands through CLI and MCP. No pixel automation, internal chatbot, screen selection or modal wizard may be required for a supported production operation. Headless control may launch an offscreen renderer, but not require a visible desktop window.

Users should install and launch one product. Internally, core, UI, native media, AI engines and live runtime are isolated where their lifecycles differ. FastAPI is an optional transport; Qt/PySide6 is the first shell candidate subject to proof. Architecture details: [03](03-system-architecture.md).

## Acceptance scenario and value

The initial end-to-end scenario is the user's personal YouTube channel teaching introductory programming, AI and cybersecurity. The user is an adjunct lecturer at NTUA and controls curriculum, examples and production arrangement. The editor is not restricted to teaching videos.

The previous LitCTI competition film is only a barely acceptable quality floor. Its reported consumption of two full five-hour allowances is not an exact token count or ten hours of work. The target teaching-video reference is [the supplied Transformer animation](https://www.youtube.com/watch?v=jn7XU4OaIaE); prior inspection did not successfully review actual program playback, so no invented shot/audio analysis is adopted.

Quality improvement and lower repeated-production token cost are independent gates. Reusable scene/voice operations, deterministic timing/validation, compact AI context and local revision enable measurable savings. Changing GUI framework alone proves neither.

## Scope

Core: project switching; import/generate; shared assets; basic multitrack editing; versioned candidates; model/dataset preparation, one verified voice training path and custom image production; durable tasks/resources; preview/export; direct automation.

Complete stated-scope workflow targets: music separation/conversion/lyrics/mix and all four Live2D combinations. [15](15-roadmap-and-milestones.md) distinguishes usable preview milestones from the full-scope release candidate. The exact first-stable scope remains explicitly selectable; do not silently remove these targets.

Extension boundaries: 3D generation/rendering adapters, additional trainers, remote workers, cloud engines and broadcast transports. General 3D modeling/rigging, a full professional DAW, every NLE effect, collaborative editing and a broad plugin marketplace are not the initial implementation breadth. Existing persona/memory/multi-character work is preserved with explicit optional status, not made a mandatory editor dependency.

## Operating principles

**Interface-first modularity is the first principle.** Define contracts around
production needs before developing their modules. Editing, narration, generation,
training, visual rendering, capture, performance and output communicate through
versioned public interfaces. AI providers, model families, native engines and UI
frameworks implement those contracts; they do not define project identity or
force unrelated modules to change when their technology changes. NagiFlow-owned
source remains MIT. [NF-27](27-module-interface-catalogue.md) owns the contract
catalogue; [NF-06](06-module-and-extension-system.md) owns module lifecycle and
adoption policy. Modularity includes domain features and UI/transport boundaries,
not only wrappers around AI engines.

Windows first, with portable domain/project semantics and isolated capture/audio/GPU/packaging adapters. Local storage and no mandatory local account. Cloud routing is explicit. Preserve user data and approved media through UI/core replacement. NF-25 records useful behavior from the retired Vue/FastAPI prototype; it does not constrain the new design merely by having existed.
