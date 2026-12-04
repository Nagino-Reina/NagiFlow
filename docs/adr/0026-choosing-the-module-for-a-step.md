# ADR-0026: Choosing the Module That Runs a Step

- Status: Accepted
- Date: 2026-12-04
- Deciders: project owner

## Context
A step of a flow names a function, such as speech synthesis, and a module provides it ([04 System Architecture](../04-architecture.md), section 3.2). More than one module can provide the same function: GPT-SoVITS and VoxCPM2 are both first modules for speech synthesis ([ADR-0010](0010-speech-synthesis-engines.md) decision 1). Something has to decide which of them runs a given step, and that choice has to be held somewhere. [ADR-0003](0003-engine-module-execution.md) left it to the architecture stage, and 04 section 8 lists it as open.

Two requirements constrain the answer. FR-3.1 in [03 Requirements](../03-requirements.md) accepts that "within one book, two sentences can use different voice models"; a voice model made by fine-tuning one engine is that engine's weights, so two sentences of one book can need two different modules. FR-7.1 requires that putting another engine behind a function adds a module only, leaving the steps of the flows and the data of existing projects unchanged.

The project owner ruled on 2026-12-04 that the model decides the module: a model asset records which modules can load it, so choosing a model chooses the module, and a default for the function decides only when several modules can load it, held in the database for the whole tool and overridable per project.

What similar projects do, as read on 2026-12-04:

- InvokeAI records, for each model, "the base model that the model is compatible with", its type and its format, and [looks up the loader registered for that combination](https://raw.githubusercontent.com/invoke-ai/InvokeAI/main/invokeai/backend/model_manager/load/model_loader_registry.py), falling back to a loader registered for any base. Its [model manager documentation](https://invoke.ai/development/architecture/model-manager) states that registering a second loader for the same model type raises an exception, so there is never more than one candidate.
- Xinference runs one model with one of several engines. Its [getting-started guide](https://inference.readthedocs.io/en/latest/getting_started/using_xinference.html) states that since v0.11.0 the engine has to be specified before a language model is launched; its [launch guide](https://inference.readthedocs.io/en/latest/user_guide/launch.html) recommends an engine by platform, where "installed engines are preferred".
- Jupyter records the kernel's name in each notebook; when [no kernel of that name exists on the machine, a kernel for the same language is used](https://jupyter-client.readthedocs.io/en/latest/kernels.html).
- ComfyUI sorts model files into folders by kind, and the node the creator picks decides how a file is loaded; it reads a model's architecture from the names inside its weights (read from its source code by a helper, not checked again).

## Options Considered
1. **The model decides; a default decides between equals** — a step that uses a model always runs on a module that can load it, and sentences of one book can use different engines. Each model asset needs a recorded format, and formats need names that modules share.
2. **One module per function per project** — the simplest to build and to explain. Two sentences of one book could not use voice models of two engines, which FR-3.1 allows.
3. **The step or segment names the module** — explicit and flexible. The creator has to think in engines, which design principle 3 of [01 Vision & Scope](../01-vision.md) keeps behind the module interface, and every segment carries a choice that is usually the same.
4. **The tool reads the format from the file's contents**, as ComfyUI does — no format to record. The tool would need code for every format of every engine, which FR-7.1 keeps inside modules.

## Decision
We chose option 1, as the project owner ruled, because it is the only option under which two sentences of one book can use voice models of different engines while the steps name only a function.

1. **Modules declare the formats they load.** A module's declaration lists, for each function it provides, the model formats it can load. A format is a name that every module loading that format uses alike; the names are kept in [15 Module Protocol](../15-module-protocol.md).
2. **A model asset records its format.** The format is set when the model enters the tool: chosen by the creator at import from the formats the installed modules declare (FR-1.10), recorded with a download (FR-7.11), or returned by the module that trained the model (FR-3.6).
3. **The model chooses among the modules.** The modules that provide the step's function and load the model's format are the candidates. With one candidate, it runs the step.
4. **A default decides between several.** With several candidates, the default module for the function decides: the project's, where the creator has set one, otherwise the tool's. Where no default is set, the creator is asked and the answer is kept as the default. A step whose module brings its own model, with no model chosen by the creator, uses the same default.
5. **Where the choice is held.** The tool's defaults and each project's overrides are rows in the database, as [05 Data Model & Storage](../05-data-model.md) lays out; the module that actually ran is recorded with each generated asset (FR-1.2).
6. **A recorded module that is missing.** Generating again with the same settings (FR-1.2) when the recorded module is not installed does not switch modules on its own: the creator is shown the missing module and the installed modules that load the same format, and choosing one is the creator's action. Unlike Jupyter's fallback, a different engine would make a different output under the same settings.
7. **No candidate.** A step whose model no installed module can load does not run; the step shows the format it needs.

## Consequences
- Positive: sentences of one book can use different engines; adding an engine adds a module and, if its weights are new, a format name; the creator chooses voices and other models, not engines; the module that made each output stays on record.
- Negative / costs: every model asset needs a format, so importing a model asks one more question; format names have to be agreed across modules; a default has to be set once per function where several modules load the same format.
- Follow-ups:
  - The names of the formats, the fields of the declaration and the tables of the defaults are written in [15 Module Protocol](../15-module-protocol.md) and 05.
  - Image models need more than a format: a LoRA or a refinement model works only with the base model it was made for, which InvokeAI records as the base. Whether a format name carries the base, or a field of its own is added, is decided before stage 2.
  - Decisions 4 and 6 were proposed with the record and accepted by the project owner on 2026-12-04.
  - Confidence is high for the rule, which the project owner ruled; moderate for recording a single format per model, which is revisited if one model file proves loadable by modules that need different settings for it.
