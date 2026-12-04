# ADR-0017: Sharing Graphics Memory and Ordering Tasks

- Status: Accepted
- Date: 2026-12-03
- Deciders: project owner

Replaces decisions 4 and 5 of [ADR-0005](0005-job-scheduling.md), and its follow-up on grouping tasks. The rest of ADR-0005 stands.

## Context
ADR-0005 gave the graphics card to one module at a time and ended that module's process before another module ran. It left open whether waiting tasks of the same engine are grouped, and made the order the creator sets authoritative.

Three things came up after it. Engines for images trade time for graphics memory inside their own process, so the memory a module needs is not one fixed figure ([ADR-0016](0016-image-engines-feasibility.md)). Some steps that follow each other use small models from different modules, for example telling speakers apart and then recognising speech ([ADR-0014](0014-speaker-diarization.md)), and reloading between them wastes time. And a use in which several modules answer within a moment of each other, such as the real-time mode of FR-8.4, cannot work at all if only one module may be loaded.

The project owner set the direction on 2026-12-03: the scheduler arranges the order of waiting tasks from the models they use and the graphics memory each is estimated to take, so that memory is neither held twice for the same thing nor left unused while work waits.

What is known, from earlier records and from sources read on 2026-11-27:

- One speech engine peaked at about 5.6 GiB on a card of 8 GiB ([ADR-0003](0003-engine-module-execution.md)). Reloading two speech engines took 25 and 83 seconds (ADR-0005).
- The graphics memory held by one process cannot be read under WDDM; whole-card figures can (ADR-0005).
- The [memory documentation of diffusers](https://github.com/huggingface/diffusers/blob/main/docs/source/en/optimization/memory.md) describes moving whole models or groups of layers between system memory and the graphics card. [ComfyUI](https://github.com/comfyanonymous/ComfyUI/blob/master/README.md) states that it runs large models on 4 GB of graphics memory with 8 GB of system memory. The [sd-scripts guide](https://github.com/kohya-ss/sd-scripts/blob/main/docs/train_SDXL-en.md) lists the options that bring LoRA training within 8 GB.

No source on scheduling algorithms was read for this record.

## Options Considered
1. Keep one module at a time — the simplest rule, and release is certain. Every change of module reloads a model, and several modules can never be loaded together.
2. Share the card by declared need and let the scheduler order the waiting tasks — reloads fall and small models stay loaded together. The scheduler has to trust what modules declare, since the memory of one process cannot be read, and the ordering is ours to write and test.
3. One memory manager in the tool that moves model parts for every engine — it would give engines that lack such a technique the same ability. It is not possible across processes: the technique needs the model's internal structure and has to run in the process that holds the model.
4. Rely on the graphics driver letting a process spill into system memory — it covers every program with no work. It is far slower than an engine's own technique, by helpers' reports of what other tools advise. Not verified.

## Decision
We chose option 2.

1. **A module declares what it needs.** For each way of running it supports, a module states the graphics memory and the system memory it is expected to use. The figures start as estimates and are corrected from the whole-card figure measured while the module runs alone.
2. **The scheduler gives a budget.** When a module starts work it is told how much graphics memory and system memory it may use, and runs in the fastest way it supports that fits. Techniques that trade time for memory remain the engine's own and run inside the module.
3. **Modules that fit together stay loaded together.** The graphics card and system memory are budgets, not a resource held by one module. Modules whose declared needs fit within them, with a margin, stay loaded at the same time.
4. **Release.** When a task needs more room than is free, the scheduler ends the processes of idle modules until it fits. Ending the process stays the means of release, for the reason given in ADR-0005.
5. **Order.** The scheduler orders the waiting tasks from the modules each needs and the memory they are expected to take: a task whose module is loaded runs before one that needs a reload, tasks whose modules fit together are placed together, and the card is not left idle while a task that fits is waiting. A task that depends on the result of another runs after it.
6. **The creator's order is kept.** A position the creator sets by hand (FR-7.6) is a limit the scheduler works within; it does not move such a task behind one the creator placed after it.
7. **When the estimate was wrong.** A task that fails for lack of memory is run again with the other modules ended, and the figure for its module is raised.
8. **When nothing fits.** A module that cannot run within the budget in any way it supports is offered with smaller model files where they exist, can be assigned to another host (FR-7.5), or is labelled as exceeding this computer (NFR-2).

## Consequences
- Positive: fewer reloads; small models from different modules work in sequence without waiting; a use that needs several modules loaded at once is not ruled out by the scheduler; a larger graphics card is used fully without a change of rule.
- Negative / costs: the scheduler depends on declared figures and on modules keeping to their budget; the ordering and its failure paths have to be written and tested; on the baseline card two large engines still alternate, so the gain there comes mainly from ordering; the order tasks run in can differ from the order they were added, which the task overview has to make understandable.
- Follow-ups:
  - The fields of the declaration, the size of the margin and the ordering algorithm are designed in the architecture stage.
  - FR-7.2 and the baseline section of the product requirements said that kinds of generation take turns on the graphics card; both are reworded to match this record.
  - The real-time mode of FR-8.4 is not evaluated at this stage. On the baseline card it may not fit whatever the scheduler does.
  - Whether system memory needs the same treatment as graphics memory in practice is checked with the first engine that moves model parts into it.
  - Confidence is high that sharing by budget is needed, and moderate for the rule on order, which is revised if tests show that orders the creator did not expect cause more trouble than the reloads they save.
  - The fields of the declaration were written on 2026-12-04 in [15 Module Protocol](../15-module-protocol.md): each way of running is an entry of `modes` with its graphics memory and system memory, the budget is a parameter of `load`, and lack of memory is the error `OutOfMemory`. Measured figures are kept in the table `module_memory` of [05 Data Model & Storage](../05-data-model.md). The margin and the ordering algorithm remain with the subsystem for tasks and scheduling.
