# ADR-0033: A Project Has No Kind of Work

- Status: Accepted
- Date: 2026-12-10
- Deciders: project owner

## Context
[05 Data Model & Storage](../05-data-model.md) gave a project a kind of work, set when the project was created and not changed, and [07 UI/UX Design](../07-uiux.md) section 1 let that kind decide the steps the project offers. While audiobooks were the only kind, the backend filled the value in and no screen showed it; how a kind is chosen was left to the stage that adds the second one ([F01 Projects and Assets](../features/01-projects-and-assets.md) section 2.1).

The first version covers audiobooks, AI images and videos ([13 Roadmap & Milestones](../13-roadmap.md)), so the question came up before any of their screens were designed. The flows overlap: a video needs narration that is generated and reviewed as in Flow 1 and may use generated images ([02 User Flows](../02-user-flows.md), Flow 2 step 3), and any asset can be the goal on its own (design principle 12 in [01 Vision & Scope](../01-vision.md)).

What comparable tools do, as read on 2026-12-10:

- DaVinci Resolve: "DaVinci Resolve is divided into "pages", each of which gives you a dedicated workspace and tools for a specific task." and "All it takes is a single click to switch between tasks!" ([product page](https://www.blackmagicdesign.com/products/davinciresolve)). The page lists Media, Photo, Cut, Edit, Fusion, Color, Fairlight and Deliver. No sentence was found there that ties the pages to a type of project.
- Kdenlive offers five layouts of its window, Logging, Editing, Audio, Effects and Color: "These workspaces aim to improve the layout for each stage of video production:" ([manual, Workspace Layouts](https://docs.kdenlive.org/en/user_interface/workspace_layouts.html)).
- Invoke names layouts and panels for generating, the canvas, upscaling, video and workflows within one interface ([user guide](https://invoke.ai/users-guide/image-generation/introduction/)).

## Options Considered
1. **Every project offers every step, and a project has no kind** — the creator decides which steps to use. A book can gain a cover image or become a video without a second project. Screens have to stay readable when most steps of a project are unused.
2. **A kind chosen at creation only sets which steps are shown first** — the same freedom, with a tidier start. It keeps a field and a choice whose only effect is a default.
3. **A fixed kind decides the steps** — the simplest screens. Work that crosses kinds needs several projects that share material through the asset library, and the kind has to be chosen before the creator knows where the work will go.

## Decision
The project owner chose option 1 on 2026-12-10: a project is not given a kind of work, and the creator decides which flows and operations to use.

1. **`project.kind` is removed.** Creating a project asks for its name only.
2. **Every step the tool has is offered in every project**, as tabs of the main menu in the order the flows use them. A step that has nothing in it yet says what belongs there and offers the action that starts it (07 section 5).
3. **The tables of a kind of work are unchanged** ([ADR-0025](0025-shared-structure-of-the-flows.md)): a project may hold a manuscript, image work and a timeline at once, each in the tables of its kind, all referring to segments of that project. "Kind of work" keeps its meaning for those tables and for the stages of the requirements; it is no longer a property of a project.
4. **The step where the creator last was** is still kept for each project (07 section 10), so a project opens where it was left.

## Consequences
- Positive: work that crosses kinds stays in one project; no choice is asked for before it can be made; adding a kind of work adds steps and tables and changes no existing project.
- Negative / costs: the row of tabs grows with every kind of work, so its length has to be watched as stages 2 and 3 add steps; a project can no longer be listed or filtered by kind, which groups (FR-1.11) cover when the creator wants it.
- Follow-ups:
  - 05 (`project`), 07 section 1 and F01 section 2.1 were changed with this record; the column is dropped by migration `0002`.
  - Whether steps the creator never uses in a project can be hidden from its tabs is decided from use of the first version.
  - Confidence is high: the option removes a constraint, and a default set of steps per project could be added later without changing stored data.
