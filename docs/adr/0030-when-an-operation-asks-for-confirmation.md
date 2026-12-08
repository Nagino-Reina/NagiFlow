# ADR-0030: When an Operation Asks for Confirmation

- Status: Accepted
- Date: 2026-12-08
- Deciders: project owner

## Context
[ADR-0007](0007-assistant-interface.md) decision 3 made every operation that cannot be undone wait for the creator's confirmation, whether it came from the screen or from an AI assistant. While the shared layout was designed ([07 UI/UX Design](../07-uiux.md)), the project owner pointed out on 2026-12-08 that a rule in this form is read too strictly in practice: clearing away candidates that were never chosen cannot be undone either, and an assistant that has to stop for each such step cannot do the tedious work it is given ([02 User Flows](../02-user-flows.md), Flow 1). Confirmation is to be asked only when a change that cannot be undone is made to content that matters.

The same decision made every operation that sends something off the machine wait for confirmation. Content leaves the machine in two ways: work is assigned to another host or a cloud host (FR-7.5), and an AI assistant reads the content of an asset. The project owner ruled on 2026-12-08 that this half is narrowed as well: an assistant asked to send a chapter of sentences to a host the creator set up should not stop at each one.

What is already decided: new output never overwrites earlier output (FR-1.4), so generating again destroys nothing; removing an output changes its status and its path is never used again ([ADR-0006](0006-project-and-asset-storage.md) decision 5), so a removed asset still has its file; a generated asset records the model, settings and seed that produced it and can be generated again (FR-1.2); edits are undone and redone (FR-7.8); each operation declares its nature, and "cannot be undone" is one of the four (FR-7.3); an asset marked as not to leave the machine is refused for another host and yields only its identifier and description to an assistant (FR-1.3); the assistant interface is switched off until the creator switches it on (ADR-0007 decision 7).

What the sources say, as read on 2026-12-08:

- The Nielsen Norman Group advises: "Use a confirmation dialog before committing to actions with serious consequences — such as destroying users’ work or costing large amounts of money", and "Do not use confirmation dialogs for routine actions", since people who are warned too often stop reading the question. It adds that a design should "go to great lengths to provide undo" ([Confirmation Dialogs Can Prevent User Errors — If Not Overused](https://www.nngroup.com/articles/confirmation-dialog/)).
- OWASP's guidance on excessive agency asks for "a human to approve high-impact actions before they are taken" ([LLM06](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/LLM06_ExcessiveAgency.md)). It speaks of high-impact actions, not of every action that cannot be reversed.
- Stores of files that keep removed items give them a limited time. Google Drive states: "Files you move to the Trash are deleted forever after 30 days" ([Delete and restore files in Google Drive](https://support.google.com/drive/answer/2375102?hl=en)). macOS offers a setting to "Automatically remove items from the Trash after 30 days" ([Delete files and folders on Mac](https://support.apple.com/guide/mac-help/delete-files-and-folders-on-mac-mchlp1093/mac)), and Windows lets the user choose after how long files in the Recycle Bin are deleted ([Manage drive space with Storage Sense](https://support.microsoft.com/en-us/windows/manage-drive-space-with-storage-sense-654f6ada-7bfc-45e5-966b-e24aded96ad5)).

## Options Considered
1. **Every operation that cannot be undone asks**, as ADR-0007 decision 3 states — one rule that needs no judgement. Routine clearing asks as often as the loss of a recording, the creator learns to agree without reading, and an assistant stops at steps that lose nothing of value.
2. **Each operation states whether it asks**, by the judgement of whoever writes it — flexible. Nothing keeps the judgements alike, and a cautious author makes the rule as strict as option 1.
3. **Removing stays reversible, deleting for good asks only for listed kinds of content, and a destination is agreed to once**, checked by the backend against the records — few things can be lost at all, and what asks is known in advance and the same for the screen and for assistants. The list has to be kept, and a kind of content left off it by mistake is deleted without a question.
4. **The backend never asks; the assistant's own consent rules decide** (design principle 10 of [01 Vision & Scope](../01-vision.md)) — nothing to build. The creator's work then depends on an assistant honouring a hint, which ADR-0007 set out to avoid.

## Decision
We chose option 3, as the project owner directed on 2026-12-08, because it removes most occasions for a question by making the change reversible, and keeps the question for the losses that cannot be made good. Decisions 9 to 11 apply the same thought to content that leaves the machine: the creator agrees once, when a destination is set up, and not at every sending. Together they replace the part of ADR-0007 decision 3 that says which operations wait for confirmation. What that decision says about how a confirmation is given stands: it is enforced in the backend, through the protocol's elicitation or on the tool's own screen, and no argument of a tool grants it.

1. **Removing is reversible.** An operation that removes a project, a character, an asset or a candidate marks it as removed and leaves its files and records in place. It can be restored, and it never asks for confirmation.
2. **Deleting for good is a separate operation.** Only an operation that deletes files or records for good, to free storage, declares that it cannot be undone. Generating again, changing a selection and removing do not.
3. **Removed content is deleted for good by the tool after a period**, 30 days from its removal unless the creator sets another length or switches this off, as the project owner added on 2026-12-08. The period is the time in which a removal can be reversed, for every kind of content, and its end asks no question. Restoring ends the count. The view of removed content shows when each item will be deleted.
4. **Deleting for good before the period ends asks only for the kinds of content in the first table below.** For anything in the second table it runs without a question, for an assistant as for the creator.
5. **The backend decides from the records.** It checks the items an operation is about to delete against the tables. The decision does not rest on the operation's declared nature alone, on what an assistant states, or on a judgement made for one operation.
6. **One question for one operation.** When some of the items need confirmation, the operation asks once and names those items; it does not ask for the others.
7. **The list changes only here.** A kind of content is added to or taken from the tables by a change to this record's successor or to [06 API Spec](../06-api.md) section 2.1, which holds the working list, not inside the design of a single operation.
8. **The declaration says when the operation asks.** The description of an assistant's tool states for which content it waits for confirmation, so that the consent rules of the external system need not be stricter than the tool's.
9. **Content is sent only to destinations the creator has set up.** A destination is another host or a cloud host added in the settings, or the assistant interface once it is switched on. No operation takes a destination from its own inputs.
10. **Setting up a destination is the confirmation.** Adding a host, changing where it points, or switching the assistant interface on waits for the creator's confirmation, whichever entry point it comes through, and the question states what kinds of content will be sent there. Sending to a destination that was set up asks no further question.
11. **Protected assets are refused as before.** An asset marked as not to leave the machine is never sent, and no confirmation overrides that (FR-1.3). An operation still declares that it sends something off the machine (FR-7.3).

| Asks before deleting for good ahead of the period | Why |
|---|---|
| Content that came from outside the tool, such as recordings, a manuscript, images or a model that was imported | The tool cannot make it again |
| Content edited by hand in the tool, such as the text and readings of a manuscript | The work is the creator's own |
| A model fine-tuned in the tool | Making it again takes hours and its training material may be gone |
| A candidate that is selected or ranked, and any output that was written for delivery | The creator chose it or handed it over; earlier deliveries are kept (02, Flow 1) |
| A whole project or character | It holds content of the kinds above |

| Does not ask | Why |
|---|---|
| A candidate that was never selected or ranked | It can be generated again from its recorded settings and seed (FR-1.2) |
| Files derived from an asset, such as waveform peaks and previews | They are made again from the asset |
| Logs, and the environments and caches of modules | They are rebuilt |

## Consequences
- Positive: an assistant clears unused candidates and rebuilds derived files without stopping; a question, when it comes, concerns something that cannot be had back, so it is worth reading; the rule is the same on the screen and through the assistant interface; work is assigned to a host the creator set up, sentence after sentence, without a question each time.
- Negative / costs: removed content keeps using storage until the period ends or it is deleted for good, so the creator needs a view of what is removed, how much space it holds and when it goes; content that an assistant removed and the creator did not notice is lost when the period ends, with no question at any point, so the removal has to be visible where the creator looks; the time of each removal has to be recorded; the tables are a list to keep right as kinds of work are added; deleting an unselected candidate for good loses that exact file when the engine does not give the same result for the same seed; once a destination is set up, content the creator forgot to mark as protected is sent there without a further question, so marking has to be easy and the setting-up has to say plainly what will be sent.
- Follow-ups:
  - The operations that remove, restore and delete for good, the view of removed content, the record of when something was removed, where the length of the period is set and when the backend carries out the deletion are designed with projects and assets. Designed on 2026-12-08: the records in [05 Data Model & Storage](../05-data-model.md) section 9, the order of deleting records and files in [ADR-0032](0032-how-files-enter-and-leave-the-data-folder.md), the operations in 06 section 9 and the view in the [feature specification of projects and assets](../features/01-projects-and-assets.md).
  - The screen that adds a host and the question it asks are designed with assigning work to another host; the question asked when the assistant interface is switched on, with the interface for assistants.
  - Confidence is high for making removal reversible and moderate for the content of the tables, which were written before the subsystems that own the content were designed. The tables are revisited when a subsystem finds a kind of content that fits neither.
