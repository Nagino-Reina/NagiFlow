# ADR-0005: Job Scheduling and Resource Monitoring

- Status: Accepted; decisions 4 and 5 replaced by [ADR-0017](0017-graphics-memory-sharing.md)
- Date: 2026-11-26
- Deciders: project owner

## Context
Generation and other long-running work has to run in the background with visible progress, be cancellable while running or waiting with finished items kept, continue after a restart without redoing finished items, and take turns on the graphics card (FR-7.2 in [03 Requirements](../03-requirements.md)). Every long-running task appears in one list where its order can be arranged (FR-7.6). The interface shows the host's CPU, graphics card and memory usage and the remaining storage space (FR-7.7). Modules are child processes that stay running and declare the graphics memory they need ([ADR-0003](0003-engine-module-execution.md)); the backend is a single FastAPI process on Windows 11 ([ADR-0004](0004-backend-language-and-server.md)).

The criteria: no separately installed service (FR-7.4, NFR-4); it runs on Windows 11 (NFR-1); the state of a task and of each of its items survives a restart; a running task can be cancelled; the order of waiting tasks can be changed after they are queued; one kind of work at a time holds the graphics card; and everything loaded into the backend process fits [ADR-0002](0002-third-party-licensing.md).

What the sources say, as read on 2026-11-24:

- [Celery does not support Windows](https://docs.celeryq.dev/en/stable/faq.html), and [RQ workers run only on systems that implement `fork()`](https://python-rq.org/docs/).
- [Huey](https://huey.readthedocs.io/en/latest/consumer.html) 3.5.4 can store its queue in SQLite. Its documentation states that tasks being executed are lost when the consumer is terminated, and that [a task can be cancelled only before it starts](https://huey.readthedocs.io/en/latest/guide.html).
- [DBOS Transact](https://pypi.org/project/dbos/) 3.6.0 (2026-11-17, MIT) [uses SQLite by default and recommends Postgres for production](https://docs.dbos.dev/python/integrating-dbos). [An interrupted workflow recovers from its last completed step](https://docs.dbos.dev/python/tutorials/workflow-tutorial), and the workflow function must be deterministic. [Cancelling interrupts a workflow at the beginning of its next step](https://docs.dbos.dev/python/tutorials/workflow-management). [Priority is a number given when a workflow is queued](https://docs.dbos.dev/python/tutorials/queue-tutorial).
- InvokeAI keeps its queue in a database table with a status column and, [on startup, sets every item that was in progress to cancelled](https://github.com/invoke-ai/InvokeAI/blob/main/invokeai/app/services/session_queue/session_queue_default.py). Pandrator has [its own job queue with worker leases and skips jobs whose resources are occupied](https://github.com/lukaszliniewicz/Pandrator/blob/main/pandrator/web/jobs.py), the graphics card being [one named resource](https://github.com/lukaszliniewicz/Pandrator/blob/main/pandrator/web/resource_keys.py). ComfyUI keeps [its queue in memory only](https://github.com/comfyanonymous/ComfyUI/blob/master/execution.py).
- NVIDIA's NVML reports [the used, free and total memory of a device for all products](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html); a device with a display attached must run in WDDM mode, and [under WDDM the memory used by each process is always reported as not available](https://docs.nvidia.com/deploy/nvml-api/latest/api/structnvmlProcessInfo__t.html).
- [psutil](https://pypi.org/project/psutil/) 7.2.2 (2026-01-28) is under the BSD-3-Clause licence. [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) 13.615.71 (2026-09-25), NVIDIA's Python binding to NVML, states its licence as BSD.

## Options Considered
1. A queue written in the backend, with its state in database tables — the approach of the two similar projects whose queues survive a restart. Reordering, per-item completion and turn-taking on the graphics card are built to the requirements, and no service is added. Repair after a restart and the edge cases of cancellation are ours to write and test.
2. DBOS Transact — recovery from the last completed step is ready-made, it needs no service, and it runs inside a FastAPI application. Its documentation recommends Postgres for production; the order of queued work cannot be changed afterwards; and it manages functions in the backend process, so loading and ending modules and turn-taking on the graphics card would still be ours to build.
3. Huey — stores its queue in SQLite, and loses running tasks on termination, cannot cancel a started task and does not support coroutine tasks, each of which FR-7.2 needs.
4. Other queue libraries (Celery, RQ, Dramatiq, ARQ, Taskiq, Procrastinate, SAQ, APScheduler, Temporal, Prefect) — a helper reported that each needs a separate service or its own server, does not support Windows, or has its SQLite support marked as not recommended. Apart from the two entries cited above, those reports were not verified.

## Decision
We chose option 1, because the three requirements that shape the scheduler — reordering, per-item continuation and taking turns on the graphics card — are not offered together by any library examined, and what remains is a table and a loop in a process we already run.

1. **Records.** A task is one row and each item of a task, for example one sentence, is one row, in the tool's database. An item is marked finished only after its output file is written.
2. **Restart.** On startup, a task that was running returns to waiting. Its finished items are skipped and the remaining items continue.
3. **Cancellation.** A waiting task is marked cancelled. A running task is sent the cancellation notification of ADR-0003; if the module does not stop within a time limit, its process tree is ended through the job object of ADR-0004. Finished items are kept.
4. **Order.** Each waiting task has a position that the creator can change; the task with the first position whose resources are free runs next.
5. **Graphics card.** The graphics card is a resource held by one module at a time. When the next task needs another module, the process of the module holding the card is ended first, because the memory a process holds cannot be read under WDDM and ending the process is the one release that is certain.
6. **Progress.** Progress events are written to a table and pushed to the browser as Server-Sent Events, so that a browser that reconnects continues from the last event it received.
7. **Resource display.** CPU, memory and storage figures come from psutil; whole-card graphics figures come from nvidia-ml-py. For a graphics card that NVML does not cover, the interface shows the figures as not available.

## Consequences
- Positive: no service to install; one list and one set of states for every kind of long-running work; the scheduler's behaviour is defined by the requirements rather than by a library's model.
- Negative / costs: recovery and cancellation need tests of their failure paths; each change of engine reloads a model, which earlier measurements in this project put at 25 and 83 seconds for two speech engines; graphics figures are shown for NVIDIA cards only.
- Follow-ups:
  - Which database holds the tables is decided with project and asset storage.
  - From 2026-12-04 the items of a task are called subtasks ([ADR-0025](0025-shared-structure-of-the-flows.md) decision 9). The decisions above are unchanged.
  - Whether the scheduler groups waiting tasks of the same engine to avoid reloads is decided in the architecture stage; the order the creator sets stays authoritative.
  - The remaining quota of a connected cloud service (FR-7.7) is designed with the first such service.
  - The graphics counters of Windows itself were not evaluated; no reference documentation for them was found.
  - Confidence is moderate to high. The decision is revisited if assigning work across several hosts makes the scheduler markedly more complex, in which case DBOS Transact is compared again, or if NVML cannot read whole-card figures on the baseline graphics card.
