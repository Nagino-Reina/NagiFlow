# NagiFlow documentation

Updated: 2026-10-12. This directory is the authoritative target-design baseline following the accepted desktop architecture direction. It describes a project-based multimedia editor with integrated AI production/customization and an additional real-time streaming mode. Windows is first; macOS/Linux follow through platform adapters. This is the initial release, not a separate v2 product.

Media production uses **Edit, Models and Assets** workspaces over shared project
material and tasks. [13 UI](13-ui-ux-design.md) owns their responsibilities and the
own-voice teaching-video workflow; [18 Assets/projects](18-feature-assets-and-projects.md),
[07 Scripts](07-feature-script-management.md), [19 Customization](19-feature-model-customization.md)
and [20 Media/editing](20-media-engine-and-editing.md) own scene relationships,
text/timing, trial/training and local replacement behavior. These are target
requirements; the existing studio does not yet implement AI generation/training.

**External AI access is a first-class requirement.** Desktop UI, CLI and MCP clients use the same application commands. Editing, generation, validation and export must not require clicking the UI, running an internal chat agent or opening the main window. Read [21 Automation](21-automation-and-production-efficiency.md) and [05 Contracts](05-api-specification.md).

**Interface-first modularity is the first principle.** Define production needs,
versioned interfaces and conformance fixtures before developing modules. Read
[NF-27 Contracts](27-module-interface-catalogue.md), then the owning feature spec.
[NF-26 Reference review](26-reference-guided-design-plan.md) records why useful
competitor patterns were selected; it does not certify runtime adoption.

## Reading order

For current implementation work, start with the [development handoff](development-handoff.md)
and [NF-24 D1 execution plan](24-d1-execution-plan.md). The September 19 status
below records the design baseline; subsequent code proofs are tracked there.

| Area | Documents |
|---|---|
| Product and requirements | [01 Vision](01-vision-and-scope.md), [02 Requirements](02-requirements-specification.md) |
| Architecture and contracts | [03 Architecture](03-system-architecture.md), [04 Data](04-data-model-and-storage.md), [05 Contracts](05-api-specification.md), [06 Extensions](06-module-and-extension-system.md) |
| Modular design and reference evidence | [27 Interface catalogue](27-module-interface-catalogue.md), [26 Reference review](26-reference-guided-design-plan.md), [Pinned sources](reference-sources/2026-10-07.json) |
| Editing and shared production | [18 Assets/projects](18-feature-assets-and-projects.md), [20 Media/editing](20-media-engine-and-editing.md), [07 Scripts](07-feature-script-management.md), [19 Customization](19-feature-model-customization.md) |
| AI workspace execution | [28 Workspace/own-voice execution plan](28-ai-workspaces-execution-plan.md) (Traditional Chinese session plan; not implementation evidence) |
| Characters and streaming | [08 Characters](08-feature-character-management.md), [10 Affect](10-feature-emotion-and-affect.md), [11 Live/media](11-feature-realtime-and-media-generation.md), [09 Privacy/memory](09-feature-multiuser-memory-and-privacy.md) |
| Operations and experience | [12 Observability](12-feature-observability.md), [13 UI](13-ui-ux-design.md), [14 Runtime](14-runtime-and-deployment.md), [16 Security](16-security-and-threat-model.md), [21 Automation](21-automation-and-production-efficiency.md) |
| Delivery and reference | [15 Roadmap](15-roadmap-and-milestones.md), [22 Validation/migration](22-validation-and-migration.md), [17 Glossary](17-glossary.md), [23 Legacy dispositions](23-legacy-requirements-disposition.md), [25 Prototype extraction](25-legacy-prototype-extraction.md) |

## Status and authority

Confirmed product requirements, adopted architecture direction, candidate implementation and verified behavior are different statuses. Qt/PySide6 is the first desktop candidate, with Electron/Vue as a possible measured fallback, not a retained application. MLT is the first composition candidate. D1 evidence and limitations are in the handoff.

The previous Vue/FastAPI/chat/script source was retired after extracting its useful semantics in NF-25; Git `c5f413a` preserves the source. Old milestone completion labels do not certify the new editor. The original 18 repository documents were preserved with hashes in the OneDrive review package's `baseline-repository-docs` before replacement. Existing FR/NFR IDs are mapped in NF-23; current requirements and acceptance are in NF-02/NF-22. Historical research and the September review remain evidence, not competing normative specs.

The 2026-09-19 review package resides at `C:/Users/kevin/OneDrive/文件/香雪球資訊/06_PRD_產品/專案/進行中/NagiFlow/NagiFlow-架構審閱提案-2026-09-19`. Its detailed platform comparison and unexecuted proof plan remain useful. The repository README and agent guidance now describe the desktop proof.

## Maintenance

Keep stable NF numbers; append new documents instead of renumbering. Each behavior has one owning specification, linked elsewhere. Changes to requirements, contracts, delivery scope and tests must agree. Examples are proposals unless identified as generated from implemented schemas. Record proof results with exact versions/fixtures before calling a capability supported. Broad approval of architecture does not convert all optional features or proposed performance targets into measured release promises.
