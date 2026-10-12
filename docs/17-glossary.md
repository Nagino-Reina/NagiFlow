# 17 · Glossary

Updated: 2026-09-19. Status: target design; implementation and validation pending. Related requirements: [02](02-requirements-specification.md); acceptance: [22](22-validation-and-migration.md).

| Term | Meaning |
|---|---|
| Workspace | One local core's library/configuration/metadata/storage boundary |
| Project | A work's organization and editable compositions; not the only possible scope for a global model/session |
| Asset | Stable reusable media/resource identity, independent of workspace view |
| AssetVersion | Immutable chosen content/manifest and provenance |
| Blob | Content-addressed bytes, possibly shared without merging asset rights |
| Locator / Installation | Where bytes/models exist on a target; distinct from logical identity |
| Usage | Project, clip, reference, dataset or other relationship to a fixed AssetVersion |
| Candidate / Take | An alternative output; Take is a narration-specific candidate |
| Review / Selection | Approval evidence versus which candidate is currently adopted |
| Working revision | Editable state changed through commands with concurrency checks |
| Checkpoint / Snapshot | Fixed saved state or production inputs; not a second competing database |
| Composition / Timeline | When media appears and how it is combined |
| Recipe | Versioned transformation/settings and dependency definition |
| Asset lineage | Sources of a derived result |
| Job graph | Execution dependencies, distinct from timeline or engine nodes |
| Engine workflow | Provider-specific node/process graph with mapped inputs/outputs |
| Command / Query | Validated state-changing intent versus scoped retrieval |
| Receipt | Durable operation identity/outcome, including idempotency and changed revisions |
| Plan / Dry-run | No-side-effect impact description bound to input revisions |
| IPC | Private interprocess control transport, not raw media transport |
| CLI | Direct script/terminal access to the same application operations |
| MCP | External AI tool/resource adapter to those operations; not an internal chatbot or UI automation |
| Headless | Core/automation usable without the main editor window; rendering may still use GPU/offscreen/output resources |
| Capability | A specific supported operation and constraints, not an engine brand name |
| Adapter / Instance / Target | Protocol translator, configured service and execution host/device |
| ModelBundle / Profile | Model dependencies versus reusable voice/style/character configuration |
| DatasetVersion | Fixed chosen sample versions/ranges/labels/preparation |
| Job / Attempt | Finite intent versus one actual execution |
| Lease | Time-bounded ownership/resource claim, not proof a remote process stopped |
| PreviewSession | Transient interactive playback context |
| LiveSession | Ongoing input/performance/output lifecycle; no finite percent-complete |
| Source family | Video/camera motion or script/dialogue context |
| Output mode | Reusable media asset or real-time stream |
| Performance / Mapping | Layered timed intent versus rig-specific parameter translation |
| Proxy | Derived playback representation, not replacement source identity |
| Semantic anchor | Stable segment/event reference plus offset used for synchronization |
| Rational time | Integer values with explicit rational rate/time base, avoiding cumulative floating-point timing drift |
| Resource attribution | Measured task use; distinct from whole-host utilization |
| Confirmed / Proposed / Verified | User requirement, design candidate and measured implementation evidence respectively |
| E / V / M / L / AU / P | Editor, teaching-video, music, Live2D, automation acceptance and technical proof identifiers |
