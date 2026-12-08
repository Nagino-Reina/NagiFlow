# ADR-0008: Frontend Framework and Component Library

- Status: Accepted
- Date: 2026-11-26
- Deciders: project owner

## Context
The interface runs in Edge and Chrome on a desktop or laptop computer (NFR-3 in [03 Requirements](../03-requirements.md)). The tool works without a network: scripts and fonts are installed with it and the interface loads nothing from outside (NFR-4). The interface is in Traditional Chinese and is built so that other languages can be added (NFR-9). The frontend is built into static files that ship inside the backend's Python package ([ADR-0004](0004-backend-language-and-server.md)).

The criteria: a licence that allows publication on GitHub (NFR-7); a component library that covers long tables, trees and dense layouts, so that few components are written from scratch; a Traditional Chinese locale for the library's own text; nothing fetched from a content delivery network; continuing maintenance; and no obstacle to the waveform, timeline and character animation views that later decisions cover.

What the sources say, as read on 2026-11-26:

- The npm registry lists [`vue`](https://www.npmjs.com/package/vue) 3.5.46 (2026-11-20, MIT), [`react`](https://www.npmjs.com/package/react) 19.3.1 (2026-10-14, MIT), [`vite`](https://www.npmjs.com/package/vite) 8.3.8 (2026-11-11, MIT), [`vuetify`](https://www.npmjs.com/package/vuetify) 4.3.4 (2026-11-18, MIT, requires Vue 3.5 or later), [`antd`](https://www.npmjs.com/package/antd) 6.7.2 (2026-11-23, MIT), [`vue-router`](https://www.npmjs.com/package/vue-router) 5.5.1 (MIT), [`pinia`](https://www.npmjs.com/package/pinia) 4.1.0 (MIT) and [`vue-i18n`](https://www.npmjs.com/package/vue-i18n) 11.4.24 (2026-11-26, MIT).
- Vue's quick start creates a project with [`create-vue`, the official scaffolding tool, whose build setup is based on Vite](https://vuejs.org/guide/quick-start). Vue's guide recommends [the officially supported Vue Router for most single-page applications](https://vuejs.org/guide/scaling-up/routing.html) and describes [Pinia as maintained by the Vue core team](https://vuejs.org/guide/scaling-up/state-management.html).
- React's documentation for building without a framework starts with [installing a build tool such as Vite](https://react.dev/learn/build-a-react-app-from-scratch) and leaves routing and the rest to libraries the project chooses.
- Vuetify's [virtual data table renders only a small portion of the rows and is described as well suited to large data sets; it sorts and filters but does not paginate](https://github.com/vuetifyjs/vuetify/blob/master/packages/docs/src/pages/en/components/data-tables/virtual-tables.md). It has a [treeview for nested data](https://github.com/vuetifyjs/vuetify/blob/master/packages/docs/src/pages/en/components/treeview.md), ships a [`zhHant` locale and integrates Vue I18n](https://vuetifyjs.com/en/features/internationalization/), and states that [an icon library must be included by the application, with the `mdi-svg` set recommended for production because only the icons in use enter the bundle](https://vuetifyjs.com/en/features/icon-fonts/).
- Vue I18n changes [the locale of the whole application through one global property](https://vue-i18n.intlify.dev/guide/essentials/scope), without a reload.
- Ant Design has a [`zh_TW` locale](https://github.com/ant-design/ant-design/blob/master/docs/react/i18n.en-US.md), [dark and compact theme algorithms](https://github.com/ant-design/ant-design/blob/master/docs/react/customize-theme.en-US.md), a [table with a virtual list and fixed columns](https://github.com/ant-design/ant-design/blob/master/components/table/index.en-US.md), and [prefers the system font](https://github.com/ant-design/ant-design/blob/master/docs/spec/font.en-US.md).
- [`@xzdarcy/react-timeline-editor`](https://www.npmjs.com/package/@xzdarcy/react-timeline-editor) 1.0.0 (2026-01-25, MIT) is a timeline component for React.
- [`primevue`](https://www.npmjs.com/package/primevue) 5.0.5 declares its licence in a file that states [a valid licence key is required to use the software](https://unpkg.com/primevue@5.0.5/LICENSE.md).
- Among comparable tools, the dependency lists show [InvokeAI on React](https://github.com/invoke-ai/InvokeAI/blob/main/invokeai/frontend/webv2/package.json), [ComfyUI on Vue with Pinia and Vue I18n](https://github.com/Comfy-Org/ComfyUI_frontend/blob/main/pnpm-workspace.yaml) and [Open WebUI on Svelte](https://github.com/open-webui/open-webui/blob/main/package.json); all three build with Vite.

## Options Considered
1. Vue with Vuetify — routing and state management are maintained by the framework's own team, and the official scaffold already is a single-page application built with Vite. Vuetify covers large tables, trees and density settings and has a Traditional Chinese locale. Icons have to be bundled by the application. A helper reported that Vuetify has no resizable split panel and no drag-to-sort component; the component overview read that day lists neither, but the overview is not complete, so this was not verified. No ready-made timeline component for Vue was found.
2. React with Ant Design — one library covers large tables, trees, split panels, themes and a Traditional Chinese locale, and uses the system font. A timeline component under the MIT licence exists for React. Routing, state management and translation each come from a third party that the project has to choose and keep compatible.
3. Vue with PrimeVue — rejected: the version read requires a licence key.
4. Svelte, Solid, Angular or no framework — helpers reported, for each, a gap against the criteria (no component library with both a large-data table and a Traditional Chinese locale, a very recent major version, or one build per language). None of this was verified, so these were set aside rather than rejected on evidence.
5. Writing the components without a library — rejected: the tables, trees, dialogs and their keyboard handling are exactly what the libraries already provide.

## Decision
We chose option 1. Options 1 and 2 both meet the criteria; existing working knowledge of Vue and Vuetify among the maintainers decided between them.

1. **Framework.** Vue 3 with TypeScript, built by Vite into a single-page application of static files. Vue Router handles navigation and Pinia holds shared state.
2. **Component library.** Vuetify. Long lists and tables use its virtual data table or virtual scroller.
3. **Languages.** Vue I18n holds the tool's own messages, connected to Vuetify so that the library's text follows the same locale. All messages are bundled with the application and the language changes without a reload. Traditional Chinese is the first locale.
4. **Fonts and icons.** The interface uses the fonts of the operating system and ships no web font. Icons are SVG paths bundled through the `mdi-svg` set. Nothing is loaded from a content delivery network.
5. **What Vuetify lacks.** A component Vuetify does not provide is taken from a library that does not depend on a framework, or written, when the design needs it.
6. **Specialised views.** The waveform, timeline and character animation views are chosen in their own decisions; libraries that do not depend on a framework are preferred for them.

## Consequences
- Positive: few parts have to be chosen and kept compatible, since routing and state come from the framework's team; the library's text and the tool's text change language together; nothing in the interface depends on a network.
- Negative / costs: the timeline has no ready-made Vue component to start from, so the timeline decision weighs writing it against wrapping a library that does not depend on a framework; split panels and drag-to-sort may need a further library; no statement of accessibility conformance was read for either component library.
- Follow-ups:
  - The architecture stage decides how the frontend obtains types for the backend's API, for example by generating them from the OpenAPI description FastAPI publishes, and how it fetches and caches server data. Decided on 2026-12-08 in [ADR-0029](0029-types-and-server-data-in-the-interface.md).
  - Whether Vuetify provides a split panel and drag-to-sort is checked against its API reference when the first screen that needs them is designed. Checked on 2026-12-08 against Vuetify 4.3.6, which has neither; what is done instead is in [07 UI/UX Design](../07-uiux.md) section 12.
  - Confidence is high that the choice meets the criteria and moderate that it is the cheaper of the two for the timeline. The decision is revisited if the timeline decision finds that the only workable base requires another framework.
