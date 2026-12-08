# ADR-0029: Types and Server Data in the Interface

- Status: Accepted
- Date: 2026-12-08
- Deciders: project owner

## Context
The interface is a Vue application written in TypeScript, with Pinia for shared state ([ADR-0008](0008-frontend-framework.md) decision 1). ADR-0008 left two questions to this stage: how the interface obtains the types of the backend's API, and how it fetches and caches the data it shows. Both have to be settled before the first subsystem with screens is designed ([13 Roadmap & Milestones](../13-roadmap.md), subsystem 2), since every screen after it reads and changes server data the same way.

The constraints: the backend publishes an OpenAPI description, in which each operation carries its name as the operation ID ([ADR-0028](0028-conventions-of-the-http-api.md) decision 3); data changes without the page asking, when a task makes progress or an assistant acts, and the page learns of it from one event stream (ADR-0028 decision 5); the interface loads nothing from outside (NFR-4); and every component has a licence that lets the project stay public (NFR-7). TypeScript stays on the 6.0 line ([04 System Architecture](../04-architecture.md) section 8.1).

What the sources say, as read on 2026-12-08:

- FastAPI's guide to [generating clients](https://fastapi.tiangolo.com/advanced/generate-clients/) states that "For **TypeScript clients**, Hey API is a purpose-built solution", and that the names of the generated functions come from the operation IDs.
- The npm registry lists [`@hey-api/openapi-ts`](https://www.npmjs.com/package/@hey-api/openapi-ts) 0.99.0 (2026-06-22, MIT). Its [documentation](https://heyapi.dev/openapi-ts/get-started) states: "This package is in initial development. Please pin an exact version so you can safely upgrade when you're ready."
- [`openapi-typescript`](https://www.npmjs.com/package/openapi-typescript) 7.13.0 (2026-02-11, MIT) is the generator InvokeAI uses. Its maintainer announced on 2026-09-19 that it "is in maintenance mode and won’t be getting any more updates", security patches included ([issue 2874](https://github.com/openapi-ts/openapi-typescript/issues/2874)).
- FastAPI's page on [extending OpenAPI](https://fastapi.tiangolo.com/how-to/extending-openapi/) describes the application's `.openapi()` method, which returns the description without a request. InvokeAI [writes the description to a file with it](https://github.com/invoke-ai/InvokeAI/blob/435c886c0a5581cf374e63889991ebf0c3e269b4/scripts/generate_openapi_schema.py) and generates its types from that file.
- Vue's guide to [state management](https://vuejs.org/guide/scaling-up/state-management.html) recommends Pinia, which "is maintained by the Vue core team". Neither Vue's nor Pinia's documentation recommends a library for data fetched from a server.
- [`@pinia/colada`](https://www.npmjs.com/package/@pinia/colada) 2.0.1 (2026-12-07, MIT) is written by the author of Pinia and builds on it. Version 1.0.0 was published on 2026-03-06 and 2.0.0 on 2026-11-30. Its [query cache](https://pinia-colada.esm.dev/advanced/query-cache.html) offers `setQueryData(key, data)` and `invalidateQueries(filters)`, and its guide states that `invalidateQueries()` "invalidates all queries (both active and inactive) but only refetches active queries".
- [`@tanstack/vue-query`](https://www.npmjs.com/package/@tanstack/vue-query) 5.108.6 (2026-12-06, MIT) offers functions of the same names. InvokeAI's newer frontend uses the React edition and writes queue events into its cache (reported by a helper from its source code, not checked again).
- ComfyUI's frontend uses no such library: it keeps server data in Pinia stores that it fills itself (reported by a helper from its source code, not checked again).

A trial on 2026-12-08 on the development computer, with FastAPI 0.165.2, `@hey-api/openapi-ts` 0.99.0, TypeScript 6.0.3, Vue 3.5.47, Pinia 4.1.0 and `@pinia/colada` 2.0.1:

- The generator read a description written to a file and produced types and one function per operation, named in camel case from the operation's name. The generated files passed the type check.
- The type of an error reached the generated functions only once the description stated it under `application/problem+json` (ADR-0028).
- A query made with Pinia Colada fetched again when the event stream carried a notice for its key, and showed a record created outside the page.

## Options Considered

**Types**

1. **Generate them with `@hey-api/openapi-ts`** — the tool FastAPI's documentation names for TypeScript; it also produces a function per operation over the browser's `fetch`. It describes itself as in initial development, and its release marked as latest on npm dates from 2026-06-22.
2. **Generate them with `openapi-typescript`** — types only, with no code at run time. It receives no more updates, and it does not declare support for TypeScript 6.
3. **Write the types by hand** — no tool. The types and the backend drift apart without anything noticing.

**Server data**

1. **Pinia Colada** — builds on Pinia, which is already chosen, and needs Vue 3.5, which the interface uses. Its second major version was published on 2026-11-30, under nine months after its first.
2. **TanStack Query for Vue** — the same functions for this purpose, in a fifth major version that has been in use for years. It adds a dependency of its own that exists to support Vue 2.
3. **No library: Pinia stores filled by hand** — nothing added. Each subsystem writes its own loading and error states, joining of duplicate requests and refetching.

## Decision
We chose the first option under each heading. For server data the project owner ruled on 2026-12-08: TanStack Query has no function this interface needs that Pinia Colada lacks, and Pinia Colada builds on the library already chosen.

1. **Types are generated.** The backend writes its OpenAPI description to a file without starting a server, and `@hey-api/openapi-ts` generates the types and one function per operation from that file. The version of the generator is pinned exactly.
2. **Generated files are kept in the repository**, and a test fails when generating again changes them, so that a change of the API that was not carried to the interface is noticed.
3. **Only the generator's types and functions are used.** Its plugins that generate code for a data library are not, since the one for Pinia Colada is labelled for an earlier version.
4. **Server data is read and changed through Pinia Colada**, pinned exactly: a query per operation that reads, a mutation per operation that changes.
5. **The event stream updates the cache.** A notice of a change invalidates the queries of what changed; a progress event is written into the cached data it belongs to. After the stream reconnects, every query is invalidated.
6. **Pinia holds what is the interface's own**: what is selected, what is open, the state of the player. Data that comes from the backend is not copied into stores.

How this is laid out in the interface's sources is in [06 API Spec](../06-api.md).

## Consequences
- Positive: the interface cannot call an operation with the wrong inputs without the type check failing; loading, errors and refetching are written once; a change made elsewhere reaches every open page by one rule.
- Negative / costs: two young libraries are pinned and each upgrade is read and tested; the generated client is a layer between the interface and `fetch` whose behaviour is the generator's; the description has to be generated again whenever an operation changes.
- Follow-ups:
  - The generator's plugin for Pinia Colada is looked at again when it states support for the version in use.
  - Confidence is high that generated types are right and moderate for both libraries, because of their age. The generator is replaced if it stops being published or fails on a description FastAPI produces; hand-written calls typed by the generated types are the fallback. Pinia Colada is replaced by TanStack Query, whose functions are close, if it stops being maintained or an upgrade costs more than the change.
