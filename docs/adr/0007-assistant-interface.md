# ADR-0007: Interface for AI Assistants

- Status: Accepted
- Date: 2026-11-26
- Deciders: project owner

## Context
AI assistants get an interface that offers the same operations as the screen. It states the nature of each operation — read only, makes a change, cannot be undone, or sends something off the machine — and every action records whether it came from the screen or from the interface (FR-7.3 in [03 Requirements](../03-requirements.md)). Through this interface an asset marked as not to leave the machine yields only its identifier and description, never its content (FR-1.3, NFR-5). The backend is a single FastAPI process ([ADR-0004](0004-backend-language-and-server.md)) that makes no outward connection on its own (NFR-4).

The criteria: assistants in common use can connect without extra software; the nature of an operation can be declared in a form assistants read; the rules that protect the creator's work hold even when an assistant ignores what is declared; the origin of an action can be recorded; no further process has to run; and a public standard is preferred (design principle 4 in [01 Vision & Scope](../01-vision.md)).

What the sources say, as read on 2026-11-26:

- The [current revision of the Model Context Protocol is 2026-07-28](https://modelcontextprotocol.io/specification/versioning); each request declares the revision it uses and the server accepts or rejects it on its own.
- A tool can carry [four annotations](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts): `readOnlyHint` (it does not modify its environment), `destructiveHint` (it may perform destructive rather than only additive updates), `idempotentHint`, and `openWorldHint` (it may interact with external entities). The specification states that [clients must treat annotations as untrusted unless the server is trusted, and that a human should be able to deny a tool invocation](https://modelcontextprotocol.io/specification/2026-07-28/server/tools). No annotation states that an operation cannot be undone or where data is sent; [a draft that would add both is marked experimental](https://github.com/modelcontextprotocol/experimental-ext-tool-annotations/blob/main/specification/draft/action-metadata.mdx).
- For the HTTP transport, [a server must validate the `Origin` header, and when running locally should bind to localhost only and authenticate connections](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http). [Authorization through OAuth is optional](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization).
- [The name a client reports is not verified and should not be relied on for security decisions](https://modelcontextprotocol.io/specification/2026-07-28/basic).
- A server can ask the user for confirmation through elicitation, and [must handle a client that declines, cancels or does not support it](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation).
- The official Python SDK, [`mcp`](https://pypi.org/project/mcp/) 2.3.0 (2026-10-02, MIT), declares annotations per tool and states that [they are hints, not security](https://py.sdk.modelcontextprotocol.io/servers/tools/). Its server [mounts inside an existing ASGI application](https://py.sdk.modelcontextprotocol.io/run/asgi/).
- Home Assistant declares the nature of each internal tool in one place, with [defaults that describe the least safe case](https://github.com/home-assistant/core/blob/dev/homeassistant/helpers/llm.py), copies them into the annotations, and offers [a read-only setting that removes every tool not marked read only](https://github.com/home-assistant/core/blob/dev/homeassistant/components/mcp_server/server.py).
- n8n passes [the caller's context from each tool to the services the screen also uses, so that the audit events name the caller](https://github.com/n8n-io/n8n/blob/master/packages/cli/src/modules/mcp/mcp.service.ts).
- GitHub's server deletes a repository only [after the user confirms through elicitation](https://github.com/github/github-mcp-server/blob/main/pkg/github/repositories.go). The ComfyUI server's risky tools [fail closed when the request is not approved, and no tool argument grants the approval](https://github.com/Comfy-Org/comfy-mcp/blob/main/README.md).
- FastMCP's documentation states that [models perform significantly better with designed tools than with tools converted automatically from an OpenAPI description](https://github.com/PrefectHQ/fastmcp/blob/main/docs/integrations/openapi.mdx), and recommends the conversion for prototyping only.
- OWASP's guidance on excessive agency recommends [human approval of high-impact actions, and authorization enforced in the downstream system rather than left to the model](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md).

## Options Considered
1. The Model Context Protocol, served by the backend over HTTP on the local machine, with tools designed by hand — a helper reported that Claude Code, Codex, Cursor, VS Code and Gemini CLI connect to such a server; of these only the Claude Code documentation was read directly. The nature of an operation has standard fields, and no further process runs. Two of the four natures have no standard field, and the protocol's latest revision is recent, so assistants differ in which revision they speak.
2. No dedicated interface: assistants call the HTTP API written for the browser, guided by documentation — nothing more to build. Only assistants that can run commands can use it, and no assistant reads a declaration of an operation's nature from it.
3. Tools converted automatically from the HTTP API — the least work. The documentation of the library that offers the conversion advises against it for this purpose, and a helper reported that the conversion carries no annotations.

## Decision
We chose option 1, because it is the one interface that the assistants in use already speak and that has a place to state what an operation does, and because the backend can serve it from the process it already runs.

1. **One layer of operations.** The HTTP API and the assistant's tools both call the same layer of operations in the backend. That the interface offers what the screen offers follows from this structure.
2. **Nature declared once.** Each operation declares its four natures in that layer. An operation that declares nothing is treated as the least safe case. The protocol's annotations are generated from the declaration, and the four natures are also written out in each tool's description, since two of them have no standard field.
3. **Enforced in the backend.** An operation that cannot be undone, or that sends something off the machine, runs only after the creator confirms it: through the protocol's elicitation where the assistant supports it, otherwise on the tool's own screen. No argument of a tool grants the confirmation, and without it nothing is done.
4. **Tools designed by task.** Tools are written by hand and grouped by task rather than converted from the HTTP API. A test checks that every operation used in the flows of [02 User Flows](../02-user-flows.md) can be carried out through them. There is no tool that runs arbitrary code.
5. **Origin.** The record of an action takes its origin from the entry point it came through, the HTTP API or the assistant interface. The name the assistant reports is kept as an unverified note.
6. **Protected assets.** The filter is applied in the layer of operations: for an asset marked as not to leave the machine, the interface returns the identifier and description only.
7. **Local access.** The interface is switched off until the creator switches it on. It listens on the local address only, validates the `Origin` header and requires a token the tool generates. A setting limits it to read-only operations.

## Consequences
- Positive: one definition of each operation serves the screen and assistants; the protections do not depend on an assistant honouring a hint; origin is recorded from a fact the backend observes.
- Negative / costs: the tools are a second surface to design and keep in step with the flows; assistants that cannot show an elicitation send the creator to the screen for confirmation; the SDK brings its own dependencies into the backend process, and its issues on Windows were not examined beyond their titles.
- Follow-ups:
  - When the protocol gains standard fields for an operation that cannot be undone and for where data is sent, the annotations use them.
  - An assistant that can only start a server as a child process needs a small bridging program; it is added when such an assistant is to be supported.
  - The form in which an assistant produces visuals (FR-5.4) is a separate decision.
  - Decision 3 was narrowed on 2026-12-08 by [ADR-0030](0030-when-an-operation-asks-for-confirmation.md): removing is reversible and never asks, removed content is deleted for good after a period, and deleting it for good before then asks only for listed kinds of content; content is sent off the machine only to destinations the creator has set up, setting one up is confirmed, and sending to it is not asked again. How a confirmation is given stands as written above.
  - The list of tools is designed in the architecture and API documents. The names the tools share with the HTTP API were set on 2026-12-08 in [ADR-0028](0028-conventions-of-the-http-api.md) decision 3.
  - Confidence is high for the protocol and moderate for how the two natures without a standard field are expressed. The decision is revisited if the assistants in use stop connecting to a local HTTP server.
