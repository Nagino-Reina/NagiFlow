# ADR-0032: How Files Enter and Leave the Data Folder

- Status: Proposed
- Date: 2026-12-08
- Deciders: project owner

## Context
A file from outside becomes an asset with its source and licence (FR-1.10 in [03 Requirements](../03-requirements.md)), and the files range from a recording of a few megabytes to a model of several gigabytes. An asset's file is kept in the data folder under a name the tool generates, is never changed, and its path is never used again ([ADR-0006](0006-project-and-asset-storage.md) decisions 3 and 5, [ADR-0027](0027-assets-held-as-folders.md)). Records and files are written "so that a record never points at a file that is not complete" ([04 System Architecture](../04-architecture.md) section 4). Removed content is deleted for good after a period or on request ([ADR-0030](0030-when-an-operation-asks-for-confirmation.md)), and [06 API Spec](../06-api.md) section 3.2 left open whether a large file is uploaded or read from a folder of the computer.

The database and the data folder are two stores with no transaction across them. The backend can stop between a change to one and the change to the other, so the order of the two decides what a restart finds.

What the sources say, as read on 2026-12-08:

- A page in a browser cannot learn the path of a file the creator picks; it gets the content. InvokeAI, whose interface is also a local web page, installs a model from the computer by taking a path as text: its source "can be a local path, repo_id, or remote URL" ([model_manager.py](https://github.com/invoke-ai/InvokeAI/blob/main/invokeai/app/api/routers/model_manager.py)). ComfyUI takes uploads as `multipart/form-data` and also scans folders of the computer.
- Starlette 1.10.0, as installed, writes an uploaded part of a multipart request into a temporary file once it passes 1 MB, in the temporary folder of the system, and sets no limit on the size of a file. Its file response answers requests for a range of bytes.
- The Fetch standard takes the stream of a file given as the body of a request, so a file is not read into memory first ([Fetch](https://fetch.spec.whatwg.org/#bodyinit-safely-extract)). Progress of an upload is reported by `XMLHttpRequest.upload`, which "can be observed to monitor an upload's progress" ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/XMLHttpRequest/upload)); a request with a streamed body made by `fetch` "will be rejected if the connection is HTTP/1.x" ([Chrome for Developers](https://developer.chrome.com/docs/capabilities/web-apis/fetch-streaming-requests)), which is what the backend speaks.

A trial on 2026-12-08 on the development computer sent a synthetic file of 4 GiB to a small FastAPI application on the same computer with curl, both stores on one solid-state disk. Hashing the file by itself took 4.9 s.

| Way | Total time | Written to disk |
|---|---|---|
| A part of a `multipart/form-data` request, then copied to its place and hashed | 27.4 s, of which 10.6 s for the copy | Twice: 4 GiB in the system's temporary folder, then 4 GiB in place |
| The file as the body of the request, written to its place and hashed as it arrives | 11.4 s | Once |

Both gave the right SHA-256. The trial did not use a browser.

## Options Considered
**How a file reaches the backend**

1. **Uploaded from the page as the body of a request** — one way for every size, with the browser's own file picker and dropping of files. A model of several gigabytes takes seconds on one computer, by the trial.
2. **Uploaded as `multipart/form-data`** — the details of the asset travel with the file in one request. The file is written twice, and the first copy lands in the system's temporary folder, which may be on a fuller disk than the data folder.
3. **Read from a path the creator types** — nothing passes through the browser. The creator has to find and paste a path, and the backend reads any path it is given.

**Which is changed first, the record or the file**

1. **File first when adding, record first when deleting** — a stop in between leaves a file that no record refers to, which a start of the backend can find and delete. A record never refers to a file that is missing or incomplete.
2. **Record first when adding, file first when deleting** — a stop in between leaves a record whose file is missing, which shows as a broken asset.

**The record of an asset deleted for good**, as put to the project owner on 2026-12-08

1. **The file goes and the record stays where something kept refers to it** — what a kept asset was made from can still be listed with its source and licence (FR-1.9). The name and source of deleted content stay in the database.
2. **The record goes too** — nothing is left. A kept asset can no longer say what it was made from.

## Decision
We chose option 1 under each heading; the project owner ruled on the third and on decision 7 on 2026-12-08.

1. **A file is uploaded as the body of one request.** The backend writes it into the data folder's `uploads/` as it arrives, under a generated name, and computes its SHA-256 on the way. The answer gives the upload's identifier, size and hash. The page sends the request in a way that reports progress.
2. **An asset takes its uploads.** The operation that creates the asset names the uploads it is made of. The backend moves each into its place under `assets/`, which is a rename inside the data folder, and then writes the asset's row. For an asset held as a folder, each upload takes the name its format lists, and the hash of the folder is the listing of ADR-0027 decision 4.
3. **File first when adding, record first when deleting.** A new asset's file or folder is complete in its place before its row is committed. Deleting for good commits the change to the records first and deletes the files afterwards. This holds for every writer, including a task that records the output of a module.
4. **A start of the backend clears what an interruption left.** Before it accepts requests it deletes every file in `uploads/`, and deletes every file or folder under `assets/` whose row is marked as deleted for good. A file or folder under `assets/` that has no row at all is not deleted at once, because a database put back from an older copy would make every newer file look like one: it is moved to the data folder's `unclaimed/` and deleted when it has been there for the period of removed content. A row whose file is missing is written to the log and shown as missing; it is not deleted.
5. **An upload nobody took** is also deleted when it is a day old, by the same check that ends the period of removed content.
6. **A deleted asset keeps its record where a kept record refers to it.** The row stays, marked with the time, with its source, licence and what it was made with; it appears nowhere but where the kept record shows what it refers to ([05 Data Model & Storage](../05-data-model.md) section 9).
7. **Deleting a project or a character for good spares what others use.** An asset of it that was not itself removed and that a record outside it refers to is kept whole and becomes a global asset. The question asked before the deletion names these assets.
8. **Room is checked first.** An upload whose stated size exceeds the free space of the data folder's disk is refused before any of it is written.
9. **Leaving.** An asset's content is read at an address of its own ([06](../06-api.md) section 3.2). Exporting an asset held as a file sends that file under the asset's name; exporting one held as a folder sends a ZIP archive of its files, written without compression as it is sent. Formats to convert to arrive with the subsystem that owns the conversion (FR-1.10).
10. **Reading from a path is not offered on the screen.** How an AI assistant, which has no file picker, hands over a file is designed with the interface for assistants.

## Consequences
- Positive: one way to import for every size and kind; a file is written once; an interruption leaves nothing a start cannot clear and never a record without its file; the list of what an asset was made from survives the deletion of its sources; another project keeps the assets it uses when their project is deleted.
- Negative / costs: importing is two steps for the interface, the upload and then the asset; the details of an asset do not travel with its file, so an upload has no meaning until an asset takes it; a file picked from the data folder's own disk is still copied, not moved; rows of deleted assets accumulate, and the name and source of deleted content remain until the last record that refers to it goes; the check at a start reads the names of every file under `assets/`, which grows with the library; deleting a project can leave global assets the creator did not expect, which the question has to make plain.
- Follow-ups:
  - The operations and their inputs are in 06; the screens in the feature specification of projects and assets.
  - Uploading through Edge was not part of the trial; time and memory of the page for a file of several gigabytes are measured when the import screen is built. If the page cannot send such a file, reading from a path is taken up again.
  - The time of the check at a start is measured on a library of several hundred thousand files; if it delays the start, it runs after the start instead, limited to months that changed.
  - This settles the question of 06 section 3.2 on large files, and the follow-up of ADR-0030 on when and in what order the backend deletes.
  - Confidence is high for the order of file and record and moderate for uploading as the only way, which rests on a trial without a browser.
