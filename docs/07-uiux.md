# 07 UI/UX Design

> Doc ID: NF-07

This document sets how the screens of the interface are organised and what every screen shares, so that the creator finds the same thing in the same place whatever kind of work is open, and each subsystem designs only what goes inside the regions. The layout of section 2 is the one the project owner specified on 2026-12-08. The components come from Vuetify ([ADR-0008](adr/0008-frontend-framework.md)); how the interface talks to the backend is in [06 API Spec](06-api.md).

The wireframes of a feature are in its feature specification ([features/](features/README.md)); they fill the regions defined here.

## 1. Screens and addresses

Every screen has an address, so that reloading the page, the browser's back button and a bookmark all return to the same screen.

| Address | Screen | Layout |
|---|---|---|
| `/` | Leads on to the project that was open last. With no project at all, the screen says so and offers to create one (FR-1.1) | Section 2 |
| `/projects/{id}` | Leads on to the step of the project where the creator last was | — |
| `/projects/{id}/{step}` | One step of a project | Section 2 |
| `/assets` | Assets looked at without a project, so that an asset can be the goal by itself (design principle 12 of [01 Vision & Scope](01-vision.md)) | Section 2, with the chosen asset in the work area |
| `/assets/{id}` | The same screen with one asset chosen | Section 2 |
| `/removed` | Removed content: what was removed, when it is deleted for good, restoring and deleting ([F01](features/01-projects-and-assets.md) section 2.6) | Full page |
| `/tasks` | The task overview: every long-running task of every project (FR-7.6) | Full page |
| `/settings/{section}` | Settings: the tool, modules, the interface for AI assistants, language and appearance, licences | Full page |

- **A project serves one piece of work** (FR-1.5) and offers every step the tool has; the creator decides which to use, and a project is not given a kind of work ([ADR-0033](adr/0033-a-project-has-no-kind-of-work.md)). The steps are named by the subsystems that build them, from the flows in [02 User Flows](02-user-flows.md), and are listed in the order the flows use them.
- **Steps are tabs, not a sequence to be completed in order**: the creator returns to an earlier step to correct something at any point of a flow (02). Every step of a project is reachable at any time; a step whose inputs are missing says what it needs.
- **A full page** keeps the main menu and the status bar of section 2 and uses the rest of the window, with a way back to where the creator was.

## 2. The shared layout

The layout puts what the creator works on in the centre and keeps what they pick from, the details of what they picked and the state of the system in fixed places around it.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Project ▾ │ Step │ Step │ Step │ Step │            ↶ ↷  Pending  ⚙ │  main menu
├────────────┬─────────────────────────────────────┬───────────────────┤
│            ║                                     ║                   │
│ Asset      ║ Work area                           ║ Detail panel      │
│ panel      ║ preview and the usual editing       ║ values and        │
│            ║ of the step's content               ║ settings of what  │
│            ║                                     ║ is highlighted    │
│            ╠═════════════════════════════════════╣                   │
│            ║ Lower panel                         ║                   │
│            ║ task log, timeline or waveform      ║                   │
├────────────┴─────────────────────────────────────┴───────────────────┤
│ CPU 23%  GPU 61%  Memory 14/32 GB    Running 1 · Waiting 3 · Failed 0 │  status bar
└──────────────────────────────────────────────────────────────────────┘
  ║ and ═ are dividers that can be dragged
```

| Region | Purpose | Holds | Designed by |
|---|---|---|---|
| Main menu (top) | Moving between projects and between the steps of the open project, and reaching what applies everywhere | Left: the project's name, which opens the list of projects as a menu, from which a project is opened or created ([F01](features/01-projects-and-assets.md) section 2.1). Centre: the steps of the project as tabs. Right: undo and redo (FR-7.8), the operations waiting for the creator's confirmation ([ADR-0007](adr/0007-assistant-interface.md) decision 3), settings | This document sets the places; each kind of work names its steps; undo and redo with projects and assets; pending operations with the interface for assistants |
| Asset panel (left) | Finding an asset to look at or to use in the step | The assets, with a switch between the scopes of FR-1.5: this project, global, a character. Present when no project is open | Projects and assets |
| Work area (centre) | Doing the step's work | The preview of the step's content and the editing done most often | Each subsystem |
| Detail panel (right) | Reading and setting the values of one thing without leaving the work area | The values and settings of what is highlighted (section 4) | Each subsystem, by the rule of section 4 |
| Lower panel (below the work area) | Following what the step is doing over time | By step: the log of a task, a timeline, a waveform. The shared player ([ADR-0013](adr/0013-waveform-and-playback.md) decision 1) has its controls here | Tasks and scheduling; speech generation and review; later the video subsystems |
| Status bar (bottom) | Seeing at a glance whether the computer and the queue are healthy | Left: usage of CPU, graphics card and memory, and a warning when storage runs short (FR-7.7). Right: how many tasks are running, waiting and failed (FR-7.6); selecting it opens the task overview | Tasks and scheduling sets the figures and how often they change |

## 3. Sizes of the regions

The creator sizes the regions to the work at hand, and a laptop screen has to stay usable.

| Rule | Value |
|---|---|
| Dividers | Three: between the asset panel and the work area, between the work area and the detail panel, and between the work area and the lower panel. Dragging one resizes its panel |
| Collapsing | The asset panel, the detail panel and the lower panel each collapse to nothing and open again from a control that stays visible; the work area never collapses |
| Starting sizes | Asset panel 280 px, detail panel 320 px, lower panel 240 px |
| Limits | A panel is no smaller than 200 px wide or 120 px high and no larger than half the window |
| A narrow window | A side panel takes space from the work area only while the work area keeps 480 px of width. Below that, an opened side panel lies over the work area and closes when the creator returns to the work area |
| Remembered | The size and the collapsed state of each panel, kept in the browser (section 10) |

The main menu and the status bar have a fixed height. The interface is for a desktop or laptop browser (NFR-3); it has no arrangement for a phone.

## 4. What the detail panel shows

The detail panel follows the creator's attention, so that the place to read or change a value is always the same.

| State of the work area | The detail panel shows |
|---|---|
| One thing is highlighted | The values and settings of that thing |
| Several things are highlighted | What they have in common, and the settings that can be changed for all of them at once |
| Nothing is highlighted | The settings of the step itself, such as the settings of a new training task |

- A value changed in the panel takes effect when the field is left or Enter is pressed, and is undone with undo (FR-7.8). There is no separate button to save.
- A form that creates something or starts long work, such as a new task, has one button that does so, at the foot of the panel.
- A highlight in the asset panel counts as well: highlighting an asset there shows its details in the detail panel without changing the work area.

## 5. Telling the creator what happened

A message appears where the creator is looking when it matters and does not interrupt otherwise.

| Case | Shown | Component |
|---|---|---|
| The creator's own action succeeded | The result itself in its place, with a short message that disappears by itself | Snackbar |
| The creator's own action failed | The reason next to the control that was used, staying until the next attempt; a field that was refused shows the reason under it | Alert; the field's own message |
| An item of background work failed | The reason on that item, and the count of failed tasks in the status bar. No dialog and no message over the work | The item's own state |
| The backend cannot be reached, or the event stream is down | A banner under the main menu that stays until the connection returns | Banner |
| An operation that deletes content that matters for good, or that sets up a place outside the computer to send content to | The dialog of section 6 | Dialog |

- The text of an error comes from its code ([06](06-api.md) section 5). The interface has a message in each of its languages for every code it can receive.
- A region that is loading shows a progress line at its top and keeps its last content; it does not go blank.
- An empty list says what belongs there and offers the action that fills it.
- A message that disappears by itself never carries the only copy of something the creator needs: the result or the reason is also in its place on the screen.

## 6. Confirming an operation

A confirmation makes sure the creator knows what is about to be lost or sent, and is kept rare so that it is read. It is asked in two cases only: deleting for good, ahead of its period, content that cannot be had back, as listed in [06](06-api.md) section 2.1, and setting up a place outside the computer that content will be sent to: another host, a cloud host, or the interface for AI assistants ([ADR-0030](adr/0030-when-an-operation-asks-for-confirmation.md)). Nothing else asks:

- Sending content to a place that was set up runs at once. An asset marked as not to leave the machine is refused, and the reason is shown (FR-1.3).
- An edit is undone instead (FR-7.8).
- Removing something is reversed by restoring it; the message that reports the removal offers the restoring and states after how many days the content is deleted for good. The view of removed content shows the date for each item.
- The end of that period deletes without a question.
- Deleting for good what can be made again, such as candidates that were never selected, runs at once.

| Part | Rule |
|---|---|
| Title | The action and its object, such as “Delete the voice model 〈name〉 for good” |
| Body | What is lost, or what kinds of content will be sent to the new place, in one or two sentences. When an operation deletes several things, only those that need the confirmation are named |
| Buttons | One named after the action, one that cancels. Cancelling has the focus when the dialog opens |
| Closing | Escape and selecting outside the dialog cancel |

The same dialog shows an operation that an assistant asked for and that waits for the creator; those are listed under the pending operations of the main menu.

## 7. Density, appearance and language

| Property | Value | Basis |
|---|---|---|
| Density | Vuetify's `compact` for every component | The work is long tables and many small controls on a desktop screen |
| Appearance | Dark, light, or following the system; dark at first | Vuetify's themes. The editing and generation tools the product is compared with ([13 Roadmap](13-roadmap.md), The first version) open dark, so that the picture or waveform stands out from the controls |
| Colours and shapes | The work area is the darkest layer and the panels around it one step lighter; regions are told apart by borders, with no shadows; corners have Vuetify's `sm` radius; one accent colour marks what is selected and the main action of a screen; the base text size is 13 px | Set once as theme colours and component defaults in `frontend/src/plugins/vuetify.ts`, so that no screen sets colours of its own |
| Language | Traditional Chinese first, with Vuetify's `zhHant` messages; every text of the interface is a message of Vue I18n, none is written in a component | NFR-9; ADR-0008 decision 3 |
| Fonts and icons | The fonts of the operating system; icons shipped with the interface | NFR-4; ADR-0008 decision 4 |
| Dates and numbers | Formatted by Vue I18n for the chosen language | — |

Appearance and language are changed in the settings and kept in the browser (section 10).

## 8. Keyboard and structure

Everything that can be done with the pointer can be done from the keyboard, since reviewing a book is hours of repeated actions.

| Rule | Value |
|---|---|
| Regions | Each region of section 2 is a landmark with a name of its own: the main menu a banner, the asset panel and the detail panel complementary regions, the work area the main region, the status bar the page's footer ([WAI-ARIA: landmark regions](https://www.w3.org/WAI/ARIA/apg/practices/landmark-regions/)) |
| Dividers | Each is a `separator` that takes the focus. The arrow keys move it, Enter collapses its panel and opens it again, Home and End go to the smallest and largest size ([WAI-ARIA: window splitter](https://www.w3.org/WAI/ARIA/apg/patterns/windowsplitter/)) |
| Shortcuts | A shortcut is never the only way to do something, and the control it belongs to shows it. The shortcuts of a step are set in its feature specification |
| Focus | Opening a dialog moves the focus into it, and closing it returns the focus to where it was |

## 9. Forms made from a schema

A module's settings are entered at Settings → Modules (`/settings/modules`), in a form built from the JSON Schema the module declares ([15 Module Protocol](15-module-protocol.md) section 2; [11 Configuration](11-config.md)), so that a new module needs no screen written for it.

| In the schema | In the form |
|---|---|
| `title`, `description` | The field's label and the hint under it |
| `required` | The field is marked, and the form cannot be saved without it |
| `default` | The value shown until the creator sets one |
| A string | A text field |
| A string with `"format": "directory"` or `"format": "file"` | A text field for a path on the computer |
| A string with `enum` | A selection list |
| A boolean | A switch |
| An integer or a number | A number field, with `minimum` and `maximum` as its limits |
| Anything else | A field that takes the value as JSON |

The backend checks the values against the schema when they are saved, and a refused value is shown under its field from the `errors` of the answer (06 section 5). The same form serves the parameters of a module's functions where a step offers them. The list of modules on that page, and what it shows of each, is designed with tasks and scheduling ([13 Roadmap & Milestones](13-roadmap.md)).

## 10. What the browser keeps

The interface's own preferences are kept in the browser's local storage and not in the database, so the HTTP API has no operation for them and this part of the interface has no table.

| Kept | Scope |
|---|---|
| Language and appearance | The browser |
| Size and collapsed state of each panel | The browser |
| The step where the creator last was | Each project |

A preference is lost when the browser's data is cleared or another browser is used; the interface then starts from the values of sections 3 and 7. The working state that FR-1.1 requires a project to keep, such as selections and markers, is not a preference: it is held in the database with the project ([05](05-data-model.md)), so switching projects cannot lose it.

## 11. Functions beyond the baseline hardware

A function that needs more than the baseline computer of NFR-2 is labelled before the creator starts it, so that a task is not started that the computer cannot run.

- The label is one shared component: a small tag with the text “Beyond the baseline hardware” in the interface's language, on the control that starts the function. Its tooltip states what the function needs.
- The need comes from the module's declaration (15). How it is compared with the computer, and the offer to assign the work to another host (FR-7.5), are designed with the subsystems that own them.

## 12. Components Vuetify does not have

Vuetify 4.3.6 was searched on 2026-12-08: its folders of components and of components under development hold no split panel and no list sorted by dragging, and its navigation drawer has no property for resizing by dragging. A further component follows ADR-0008 decision 5: a library that does not depend on a framework, or one written for the tool.

| Need | First used by | What is done |
|---|---|---|
| Dividers that resize the panels of section 3 | The shared layout | A small component written for the tool, following the window splitter pattern of section 8. Of the libraries looked at, Split.js has had no release since 2022 and Splitpanes works with Vue only |
| Sorting a list | The order of tasks (FR-7.6) | Buttons that move an item first, up and down, with Alt+↑ and Alt+↓, following the rearrangeable listbox of the WAI-ARIA Authoring Practices; no library. Dragging was weighed on 2026-12-10 and left out: SortableJS and the other libraries read have no keyboard support of their own, so the buttons are needed in any case, and no comparable tool was found that sorts its queue by dragging ([F02](features/02-tasks-and-system-resources.md) section 2.4). It is taken up again if use shows long lists rearranged often |
