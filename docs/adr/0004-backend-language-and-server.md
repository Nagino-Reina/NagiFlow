# ADR-0004: Backend Language, Server Framework and Installation

- Status: Accepted
- Date: 2026-11-24
- Deciders: project owner

## Context
The tool is a browser interface with a backend server on the creator's own computer. The backend serves the interface and its API, starts engine modules as child processes and exchanges messages with them ([ADR-0003](0003-engine-module-execution.md)), and pushes progress to the browser (FR-7.2 in [03 Requirements](../03-requirements.md)). FR-7.4 requires that someone else can install the tool from the instructions on their own computer; NFR-4 requires that it works without a network and makes no outward connection on its own; NFR-1 sets Windows 11 as the platform.

The criteria: it runs on Windows 11; it can manage several long-running child processes, ending a process together with the processes it started; it can push progress to the browser; libraries exist for the document and audio work of the first stage; an official SDK exists for the Model Context Protocol, which the interface for AI assistants (FR-7.3) is likely to use; the licences of everything loaded into the backend process fit [ADR-0002](0002-third-party-licensing.md); and installation needs as few separately installed programs as possible.

What the sources say, as read on 2026-11-24:

- [FastAPI](https://pypi.org/project/fastapi/) 0.165.0 (2026-11-18) is under the MIT licence and requires Python 3.11 or later. It supports [Server-Sent Events](https://fastapi.tiangolo.com/tutorial/server-sent-events/) from version 0.135.0. Its [interactive documentation pages load their files from a CDN by default](https://fastapi.tiangolo.com/how-to/custom-docs-ui-assets/), and the same page shows how to serve those files locally.
- [Uvicorn](https://pypi.org/project/uvicorn/) 0.54.0 (2026-09-25) is under the BSD-3-Clause licence. [On Windows it uses ProactorEventLoop in single-process mode and SelectorEventLoop when run with `--reload` or several workers](https://uvicorn.dev/concepts/event-loop/).
- The Python documentation states that [on Windows ProactorEventLoop supports subprocesses and SelectorEventLoop does not](https://docs.python.org/3/library/asyncio-platforms.html).
- Per the [Python release status page](https://devguide.python.org/versions/), 3.14 and 3.15 receive bug fixes, and 3.11 to 3.13 receive security fixes only, 3.12 until October 2028.
- Two similar projects declare FastAPI and Uvicorn as dependencies: [Open WebUI](https://raw.githubusercontent.com/open-webui/open-webui/main/pyproject.toml) and [Xinference](https://raw.githubusercontent.com/xorbitsai/inference/main/pyproject.toml). The [InvokeAI launcher](https://raw.githubusercontent.com/invoke-ai/launcher/main/README.md) bundles uv and calls it to install Python, create the environment and run the application.
- The Model Context Protocol lists [official SDKs for TypeScript, Python, C#, Go, Rust and Ruby at Tier 1](https://modelcontextprotocol.io/docs/sdk). The Python SDK's server [can be mounted inside an existing ASGI application](https://py.sdk.modelcontextprotocol.io/run/asgi/).
- uv [installs a Python package with a command-line interface into an isolated environment that is kept](https://docs.astral.sh/uv/concepts/tools/), with the Python version chosen by an option.
- .NET provides [`Process.Kill(entireProcessTree)`](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.process.kill), which ends a process and its descendants.

## Options Considered
**Language**

1. Python — the modules are Python programs, so the backend and the module side of the exchange share one language and one set of tests; uv, already chosen for module environments, installs the backend as well; the libraries for documents, audio and speech recognition that later decisions draw on are mostly Python libraries. Its standard library offers no call that ends a whole process tree.
2. C# on .NET — the one candidate whose standard library ends a process tree, and it can be published as a self-contained program. It would add a second language and a second toolchain beside the Python modules.
3. Go, Rust, or TypeScript on Node.js — each has a Tier 1 Model Context Protocol SDK and can serve the interface. None showed an advantage that outweighs adding a second language beside the modules. A helper reported gaps in their libraries for documents and media; those reports were not verified.

**Framework and server**

1. FastAPI on Uvicorn — WebSockets and Server-Sent Events are built in, the API description is generated, two similar projects use the pair, and the Model Context Protocol's Python server mounts into the same application. FastAPI is still at version 0.
2. Litestar, Django, aiohttp, Quart — not examined beyond a helper's report once the first option met the criteria.

**Installation**

1. The backend is a Python package installed with uv, with the built interface files inside it — one tool to install; no Python has to be installed first.
2. A desktop launcher or an installer program, as several similar projects ship — friendlier for a first-time user, and a second program to build, sign and maintain. FR-7.4 asks for instructions that work, and [01 Vision & Scope](../01-vision.md) states that no support is promised.

## Decision
We chose the first option under each heading, because the modules are Python programs and uv is already part of the tool, so this choice adds no second language and no second installer.

1. **Language.** The backend is written in Python. One minor version is pinned. It is not older than 3.12 and is fixed once the libraries of the first stage are chosen.
2. **Framework and server.** The backend is a FastAPI application served by Uvicorn as a single process. It does not run with `--reload` or with several workers, because child processes need the event loop of single-process mode on Windows. The interactive documentation pages are served from local files or switched off, so that nothing is fetched from outside (NFR-4).
3. **Child processes.** A module's process is ended together with the processes it started by placing it in a Windows job object. The behaviour is covered by tests of the failure paths.
4. **Installation.** The backend is a Python package that contains the built interface files. The installation instructions have the creator install uv and run one command; uv provides Python and an isolated environment in a location the creator can write to. The tool does not check for updates on its own; updating is a command the creator runs.

## Consequences
- Positive: one language for the backend and the modules; one tool installs Python, the backend and every module environment; the API description is generated from the code.
- Negative / costs: ending a process tree is ours to build and test on Windows; development cannot rely on the server's automatic reload while modules are running; FastAPI versions are pinned and each upgrade is tested; the interface files have to be built before the package is assembled.
- Follow-ups:
  - How releases are built and published is written in the operations document when there is something to release.
  - The exact Python version is recorded when the first-stage libraries are chosen. Recorded on 2026-12-04 in [ADR-0024](0024-python-version-of-the-backend.md): Python 3.14.
  - The paths, names and error format of the HTTP API the server offers were set on 2026-12-08 in [ADR-0028](0028-conventions-of-the-http-api.md).
  - Confidence is moderate to high. The decision is revisited if, in implementation, job objects fail to end an engine's descendant processes reliably and that prevents engines from taking turns on the graphics card (FR-7.2); C# on .NET is then compared again.
