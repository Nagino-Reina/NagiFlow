# ADR-0002: Licensing of Third-Party Engines, Components, Models and Assets

- Status: Superseded (→[ADR-0015](0015-licence-recording-and-reporting.md))
- Date: 2026-11-24
- Deciders: project owner

## Context
NagiFlow is released under the MIT licence in a public repository. The engines, libraries, models and assets it works with carry other licences: some are copyleft, some forbid commercial use, some are proprietary. NFR-7 in [03 Requirements](../03-requirements.md) requires that the licence of everything the project uses allows use in a public repository and is recorded when adopted. Design principle 3 in [01 Vision & Scope](../01-vision.md) makes each external engine a module that takes input and parameters, runs once and returns the output.

This record sets the rule that every later choice of a component is checked against. The criteria:

- the project stays under the MIT licence;
- engines under copyleft licences can still be used, because the requirements already depend on one (FR-6.3 connects Blender);
- a creator can deliver finished work commercially;
- the rule can be applied to a new component without legal analysis each time.

What the sources say, as read on 2026-11-24:

- The [GNU licences FAQ](https://www.gnu.org/licenses/gpl-faq.en.html#MereAggregation) permits distributing separate programs together as an aggregate whatever the licences of the other programs. It names pipes, sockets and command-line arguments as mechanisms normally used between two separate programs, adds that exchanging complex internal data structures can still make two parts one program, and states that where the line falls is a legal question that judges decide. Under [#GPLPlugins](https://www.gnu.org/licenses/gpl-faq.en.html#GPLPlugins) a plug-in invoked by a simple fork and exec without intimate communication is a separate program, while dynamic linking with shared data structures forms a single combined program. Under [#IfInterpreterIsGPL](https://www.gnu.org/licenses/gpl-faq.en.html#IfInterpreterIsGPL) an interpreted program that uses GPL-covered facilities through bindings must be released in a GPL-compatible way. Under [#WhatCaseIsOutputGPL](https://www.gnu.org/licenses/gpl-faq.en.html#WhatCaseIsOutputGPL) the output of a program is in general not covered by the copyright on its code.
- The [Apache Software Foundation's third-party licence policy](https://www.apache.org/legal/resolved.html#optional) lets a project rely on a component under a licence it may not distribute when the component serves an optional feature, and then requires instructions on how to obtain and install it.
- [SwarmUI](https://github.com/mcmonkeyprojects/SwarmUI), an MIT-licensed interface for image generation, states in its README that it can install a GPL-licensed engine automatically, that some uses may be affected by the licences of connected projects, and that models have their own licences.
- A [Git submodule](https://git-scm.com/docs/gitsubmodules) is tracked by its superproject through a gitlink entry and an entry in `.gitmodules`; it keeps its own history.

## Options Considered
1. **A rule by how the item is combined with the tool** — different rules for code inside the tool's own processes, for engines run as separate processes, and for models and assets. Keeps the MIT licence and keeps copyleft engines usable. Costs a check of every module's boundary, and rests on a boundary that the GNU FAQ itself calls a legal question.
2. **Release the project under the GPL, version 3 or later** — GPL code could then be loaded into the tool's own processes. Changes the existing licence and narrows how others may reuse the project. No requirement needs it as of 2026-11-24.
3. **Permissive licences only, engines included** — the simplest rule to state. Excludes GPL-licensed engines, and with them Blender, which FR-6.3 requires.
4. **Adopt the Apache Software Foundation policy as it stands** — a published rule with no wording of our own. It forbids distributing LGPL components for reasons specific to that foundation, and its allowance for forbidden licences covers optional features only, while here engines serve required functions.

## Decision
We chose option 1, because it keeps the project under the MIT licence while leaving engines under copyleft licences usable, and because the boundary it relies on is the one design principle 3 already draws around a module.

**Code in the repository or loaded into the tool's own processes** (backend dependencies, anything bundled into the browser interface):

- Allowed: permissive licences such as MIT, BSD, ISC and Apache-2.0.
- Allowed with a condition: weak copyleft licences such as MPL-2.0 and LGPL, as an unmodified dependency installed as a package or linked dynamically, not copied into the source tree.
- Not allowed: GPL, AGPL, licences that forbid commercial use, and proprietary licences.

**Engines run as modules in their own processes:**

- Any licence that lets the creator run the engine on their own computer is allowed, GPL and AGPL included.
- The engine's code is not copied into the main repository. A submodule reference to the engine's own repository, or a download from its original source, is allowed.
- The tool and a module exchange inputs, parameters and outputs only, not internal data structures.
- Module code that loads an engine's code into its own process is released under a licence compatible with that engine's licence. Each module states its licence, and may live in a directory of its own or in a repository of its own.
- A release package that contains an engine distributes it. That is permitted as an aggregate, and each such package is checked against the obligations of the engine's licence before it is published.

**Models and assets:**

- The project ships none. The creator obtains them, and the asset library records the source and licence of each (FR-1.2).
- A model or asset whose licence forbids commercial use can be used and is labelled as such in the interface.
- The engine and model the project suggests by default for a Must requirement allow commercial use of the result.

**Downloads started from the interface** (FR-7.11):

- A download starts only at the creator's request.
- The item comes from its original source; the project keeps no copy to hand out.
- The licence is shown before the download starts, and the source and licence are recorded with the result.
- Where the source requires accepting terms or signing in, the creator does that.

**Recording:** each adopted component and engine is recorded with its name, version, SPDX licence identifier, source and the date it was checked. Until the repository layout is set in [04 System Architecture](../04-architecture.md), the ADR that adopts a component carries this record.

## Consequences
- Positive: the project keeps its MIT licence; engines under the GPL can be modules; every later ADR has one rule to check a candidate against.
- Negative / costs: every module's boundary and licence has to be checked when the module is written; a library under the GPL cannot be loaded into the tool's own processes, which removes some candidates from later decisions; a release package that includes an engine needs its own check.
- Follow-ups:
  - Whether module code is kept in the main repository or in repositories of its own is decided with the way modules run, in a later ADR.
  - Confidence is moderate to high. This record rests on the published explanations cited above and is not legal advice.
  - The decision is revisited if a later evaluation finds that a required function can only be built by loading GPL code into the tool's own processes, or if legal advice finds that a module's communication makes it one program with the tool.
  - Blender's own licence page could not be read on 2026-11-24 and is read before the connection to Blender (FR-6.3) is designed.
