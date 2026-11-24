# ADR-0003: How Engine Modules Run

- Status: Accepted
- Date: 2026-11-24
- Deciders: project owner

## Context
An external engine joins the tool as a module that takes input and parameters, runs once and returns the output (design principle 3 in [01 Vision & Scope](../01-vision.md)). FR-7.1 in [03 Requirements](../03-requirements.md) requires that a module declares what it needs and that replacing an engine leaves the production flows unchanged; FR-7.2 requires visible progress and cancelling; FR-7.5 requires that work can be assigned to another host. [ADR-0002](0002-third-party-licensing.md) requires that the tool and a module exchange inputs, parameters and outputs only.

Records of the earlier desktop proof in [the development handoff](../development-handoff.md) give three facts about real engines on the baseline hardware (NFR-2):

- Two speech engines tried in October 2026 needed Python 3.9.13 with Torch 2.0.0+cu118 and Python 3.13.13 with Torch 2.11.0+cu130. One environment cannot hold both.
- Loading a model took 25 to 83 seconds, and a sentence took 3 to 4 seconds afterwards. A module cannot be started anew for each sentence.
- One engine's peak Torch allocation was about 5.6 GiB on a graphics card with 8 GiB. Two engines cannot hold the card at once.

Four things are decided here: how each module's environment is isolated, how the tool calls a module, how work reaches another host, and where module code is kept. The criteria: it works on Windows 11 without a virtual machine (NFR-1); licences fit ADR-0002; nothing needs a network after installation (NFR-4); a model stays loaded across many requests; progress is visible and a job can be cancelled; and the code added to an engine's environment does not disturb the engine's pinned dependencies.

What the sources say, as read on 2026-11-24:

- [uv](https://github.com/astral-sh/uv) is licensed under either the Apache License 2.0 or the MIT licence. Its [platform policy](https://docs.astral.sh/uv/reference/policies/platforms/) lists Windows (x86_64) as Tier 1, with Windows 10 as the minimum. It [downloads the Python version a project asks for](https://docs.astral.sh/uv/guides/install-python/) without a system Python, and its [PyTorch guide](https://docs.astral.sh/uv/guides/integration/pytorch/) shows how to take Torch from the index of one CUDA version.
- Two similar projects build one environment per engine with uv: [Stability Matrix from v2.15.0](https://github.com/LykosAI/StabilityMatrix/releases/tag/v2.15.0) (2025-09-07), with a Python version chosen per package, and [Xinference](https://inference.readthedocs.io/en/latest/models/virtualenv.html), which creates a virtual environment per model by default.
- [Cog](https://github.com/replicate/cog) states that it works on Windows 11 with WSL 2 and uses Docker to create a container for the model. [Docker Desktop](https://docs.docker.com/subscription/desktop-license/) is free for personal use, education, non-commercial open source projects and small businesses, and needs a paid subscription otherwise.
- [LocalAI](https://raw.githubusercontent.com/mudler/LocalAI/master/docs/content/start/install/windows.md) runs each backend as its own process, and states that on Windows only its llama.cpp backend is available.
- The [Model Context Protocol](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), revision 2026-07-28, declares the parameters of a tool with JSON Schema and states that [protocol semantics are identical on every transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports). Its official Python package, [`mcp` 2.3.0](https://pypi.org/project/mcp/), requires Python 3.10 or later.

## Options Considered
**Isolating each module's environment**

1. One environment per module, built by uv from the module's own dependency list and lock file — meets every criterion, and two similar projects do the same. Adds one executable the tool has to obtain.
2. pixi or conda — not examined further once uv met the criteria. They remain the fallback for an engine that needs packages the Python package indexes do not carry.
3. The embeddable Python package for Windows — provides an interpreter without an environment manager, so installing and locking packages would be ours to build.
4. Containers through Docker Desktop — adds a virtualisation layer and a separately licensed product that every creator would have to install.

**Calling a module**

1. A protocol of our own on two open standards: JSON-RPC 2.0 messages and JSON Schema declarations — the module side needs only the Python standard library, so it runs in any engine's environment. Costs a protocol document of our own to write and maintain, and no ready-made tools for testing a module.
2. The Model Context Protocol as it stands — declarations, progress and cancelling are already specified. Its official Python package cannot be installed into an engine environment on Python 3.9, it would add packages to every engine's environment, and it has no way to declare the resources a module needs.
3. Cog — declares inputs and offers cancelling, but needs Docker and WSL 2 on Windows.
4. A gRPC interface shared by all modules, as LocalAI uses — typed and cancellable, but every engine environment would need the gRPC package and generated code, and LocalAI's own backends other than one are not available on Windows.

**Reaching another host**

1. The other host runs the same backend server and starts modules itself — modules never open a network port. The other host needs its own copy of the engines and models.
2. The backend server calls modules on another host directly — every module would need a network-facing interface with its own access control.

**Keeping module code**

1. One directory per module in the main repository, with module directories from elsewhere also accepted — one history to keep in step. A module that needs a licence of its own has to say so in its directory.
2. One repository per module, linked as submodules — the cleanest boundary, at the cost of aligning versions across repositories. No requirement asks for it as of 2026-11-24.

## Decision
We chose the first option under each heading, because together they meet every criterion on Windows 11 without a virtual machine and add nothing but standard-library code to an engine's environment.

1. **Environment.** Each module has an environment of its own inside its directory and declares how that environment is built. The default is uv with the module's dependency list and lock file. A module may instead name an interpreter that already exists, for example one shipped with an engine.
2. **Calling.** The backend server starts a module as a child process and keeps it running, so that a model is loaded once and serves many requests. The two exchange JSON-RPC 2.0 messages over the child's standard input and output. A module declares its inputs and parameters with JSON Schema and states the resources it needs, video memory among them. Progress and cancelling are notifications shaped like those of the Model Context Protocol; a module stops at its next safe point after a cancel. Outputs are written as files and returned as paths. The module side uses the Python standard library only. Stopping the child process releases its memory.
3. **Another host.** A host that takes work runs the same backend server and starts the modules it needs itself. The sending server checks assets marked as not to leave the machine before anything is sent (FR-1.3). Connecting a cloud service is decided in a record of its own when it is taken up.
4. **Module code.** A module is a directory in the main repository that states its licence (ADR-0002). A module directory from another source is accepted in the same way.

## Consequences
- Positive: engines with conflicting Python and Torch versions run side by side; a model is loaded once per session; a module never listens on the network; a new engine is added as one directory.
- Negative / costs: the protocol between the backend server and modules is ours to document and test; a host that takes work needs its own engines and models; an engine that prints to its standard output must have that output redirected by the module, since the same channel carries the messages.
- Follow-ups:
  - The methods of the protocol, the form of a module's declaration and how files move between hosts are written in the architecture stage.
  - How modules take turns on the graphics card and when an idle module is stopped is decided with job scheduling, in a later ADR.
  - Confidence is moderate. The decision rests on documentation and on the earlier measurements; nothing was run for it. Before the architecture document relies on it, one real engine is installed into a uv-built environment and driven through this exchange, with the project owner's consent for the experiment.
  - Not verified on 2026-11-24: whether uv provides Python 3.9 for Windows. A module that needs it and cannot get it from uv names an existing interpreter.
  - The decision is revisited if redirecting an engine's own output proves unreliable, in which case a connection open only on the local machine replaces standard input and output; or if every engine of the first batch runs on Python 3.10 or later and the Model Context Protocol's package installs beside it without conflict, in which case adopting that protocol as it stands is compared again.
