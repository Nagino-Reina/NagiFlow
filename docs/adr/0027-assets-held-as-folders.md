# ADR-0027: Assets Held as Folders

- Status: Accepted
- Date: 2026-12-05
- Deciders: project owner

## Context
[ADR-0006](0006-project-and-asset-storage.md) decision 5 makes each output "one immutable record and one file", and [05 Data Model & Storage](../05-data-model.md) gave each asset one file at `assets/<year>/<month>/<id>.<extension>`. The speech synthesis parameter `model` of [15 Module Protocol](../15-module-protocol.md) section 11.1 is the path of one voice model.

A voice model of GPT-SoVITS, the first speech synthesis module ([ADR-0010](0010-speech-synthesis-engines.md) decision 1), is two files: the weights of its GPT stage (`.ckpt`) and of its SoVITS stage (`.pth`). The engine's own interface lets the creator pick the two separately, and its programming interface changes them with two requests, `/set_gpt_weights` and `/set_sovits_weights` ([api_v2.py](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/api_v2.py)). Its training saves the two stages under a shared experiment name, but each with its own epoch number, so the pairing of two files is the creator's choice. Other models are also several files: image models stored in the diffusers layout are a folder of components.

FR-1.2 in [03 Requirements](../03-requirements.md) requires that a generated asset records the model that produced it and can be generated again with the same settings, and [ADR-0026](0026-choosing-the-module-for-a-step.md) chooses the module by the format a model asset records. Both assume that one voice is one asset.

The project owner ruled on 2026-12-05 that a model of several files is one asset, held as a folder; then, on the same day, that assets are kept in one level of folders named by year and month, and that a folder is named by the asset's identifier alone. A first revision gave every asset a folder of its own; the project owner then ruled, the same day, that an asset of one file gets no folder, since a folder holding one file adds nothing.

What similar projects do with models of several files, as read on 2026-12-05:

- The [Hugging Face Hub cache](https://huggingface.co/docs/huggingface_hub/guides/manage-cache) keeps a repository as one unit with several files, and diffusers [loads a pipeline from a folder](https://huggingface.co/docs/diffusers/using-diffusers/loading) whose `model_index.json` names its components.
- InvokeAI keeps one path per model record, which is a file for a single checkpoint and a folder for the diffusers format, and describes the record's hash as "The hash of the model file(s)" ([base.py](https://github.com/invoke-ai/InvokeAI/blob/main/invokeai/backend/model_manager/configs/base.py)).
- Ollama keeps one manifest per model, listing several content-addressed files ([manifest.go](https://github.com/ollama/ollama/blob/main/manifest/manifest.go)).
- ComfyUI sorts files into folders by kind; a loader node picks each file separately, and its `diffusers` kind is a folder ([folder_paths.py](https://github.com/comfyanonymous/ComfyUI/blob/master/folder_paths.py)).

What the sources say about many entries in one folder, as read on 2026-12-05:

- NTFS keeps a folder's entries in a B-tree and sets no limit on their number: "There is no limit to the number of files that can be stored in a folder" ([Reviewing File Server Limits](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2003/cc780559(v=ws.10))).
- Creating files slows down where NTFS also generates 8.3 short names: "If you have a large number of files (300,000 or more) in a folder, and the files have long file names with the same initial characters, the time required to create the files increases" ([How NTFS Works](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2003/cc781134(v=ws.10))). Short names stay on for the system volume ([NTFS overview](https://learn.microsoft.com/en-us/windows-server/storage/file-server/ntfs-overview)); on the computer used for development the system volume generated them and another volume did not. The default data folder of [11 Configuration](../11-config.md) is on the system volume, and identifiers of UUID version 7 begin with the time, so those created within hours of each other share their first characters.
- Programs that list a folder suffer before NTFS does: of a folder of 1.8 million files, "You are *way* beyond what Explorer can comfortably handle" ([Raymond Chen](https://learn.microsoft.com/en-us/previous-versions/technet-magazine/hh395477(v=msdn.10))). Git spreads its objects over 256 folders "to keep the number of directory entries in `objects` itself to a manageable number" ([gitrepository-layout](https://git-scm.com/docs/gitrepository-layout)); Hydrus Network added a further level where large libraries passed 10,000 files per folder ([v660a](https://newreleases.io/project/github/hydrusnetwork/hydrus/release/v660a)); Immich's default storage template puts the date in one level of folders ([storage template](https://docs.immich.app/administration/storage-template/)). Zotero keeps one folder per attachment directly under `storage` ([Zotero data](https://www.zotero.org/support/zotero_data)).
- An identifier of UUID version 7 begins with a timestamp in milliseconds, and the format is "intended to be lexicographically sortable while in the textual representation" ([RFC 9562](https://www.rfc-editor.org/rfc/rfc9562.html) section 6.11). No tool read names its folders by a date followed by an identifier.

An audiobook of about 5,000 sentences with a few candidates each makes tens of thousands of assets, and years of use can make hundreds of thousands.

## Options Considered
**Models of several files**

1. **An asset held as a folder** — one record and one folder whose files are named by the model's format. A voice is one asset, `model` stays one path, and ADR-0026 is unchanged. Importing copies the files into the data folder.
2. **One asset per file, with `model` as an object of roles** — each weight file is an asset, and `model` names one asset for each role the format declares. It follows the engine's own interface. A voice becomes a set of assets: defaults, generating again and the choice of module of ADR-0026 would all deal with sets.
3. **Files referred to where they are** — the record points at the files in the engine's own folders, as InvokeAI and ComfyUI do for files they did not install. Nothing is copied, but ADR-0006 decision 3 keeps asset files in the data folder so that moving the folder moves everything, and a file changed or removed outside the tool would break the record.

**Where an asset's file or folder is**

1. **Directly under `assets/`** — the shortest paths and no level to choose. Every asset of every year is in one folder, which reaches the counts at which the sources above report slower creation and listing.
2. **One level per year** — a year of heavy production can pass 100,000 entries.
3. **One level per year and month, named `<year>-<month>`** — one level, and each folder holds what one month makes.
4. **Two levels, year and then month** — the same bound as option 3 with one more level.
5. **A level from the first characters of the identifier**, as Git and Hydrus do with hashes — the first characters of UUID version 7 are the time, so recent assets would gather in one folder unless characters from the random part were taken, which loses the grouping by time.

**How the folder is named**

1. **The identifier alone** — the name equals `asset.id`, and sorting by name sorts by time of creation.
2. **A date and time, then the identifier** — the time is readable at a glance, but repeats what the identifier holds, adds 16 characters, and may name a different day than the identifier's time in UTC.

## Decision
We chose option 1 for models of several files, option 3 for where the file or folder is, and option 1 for its name, as the project owner ruled: one voice stays one asset and one path, which FR-1.2 and ADR-0026 assume, and a folder of a month holds what one month makes.

1. **Assets are kept by month.** An asset held as content is kept in `assets/<year>-<month>/`, with the year and month of its creation in UTC. An asset held as a file is one file there, `<id>.<extension>`, keeping the extension that FFmpeg and browsers rely on. A model of several files is one folder there, `<id>/`, with the files its format names. This extends ADR-0006 decision 5: each output is one immutable record and one file or one folder of files.
2. **The file or folder is named by the identifier alone.** The time of creation is read from the identifier where it is needed.
3. **Nothing in an asset's folder changes.** No file is added, changed or removed after the asset is recorded. Files derived from an asset, such as waveform peaks, are kept outside asset folders, where the subsystem that makes them places them. The rule that a path is never used again applies to the folder.
4. **The hash covers every file.** For an asset held as a file, the recorded SHA-256 is that of its file. For an asset held as a folder, it is the SHA-256 of a listing of its files: one line per file, sorted by path, with the file's SHA-256, two spaces, and its path relative to the folder with `/` between folders, as GNU `sha256sum` prints it. The size is the sum of the files.
5. **The format names the files.** A model format that is a folder lists the files it holds, by name, in 15 section 11. A module loads them by those names, so the folder needs no index file of its own.
6. **Entering the tool.** At import the creator picks the files the format lists, and the tool copies them into a new folder under the format's names. A module that produces a folder returns it as one output, and the backend checks it against the format before it records the asset.
7. **Packages.** A package (ADR-0006 decision 8) holds the files of an asset's folder like any other file. BagIt's manifest already lists each file with its hash.

## Consequences
- Positive: a voice is one asset that the creator names and chooses; the protocol, the choice of module and the record of a generation keep a single path; formats of several files, such as the diffusers layout, fit without further changes; one level of folders keeps each folder to what one month makes.
- Negative / costs: importing a GPT-SoVITS voice copies two files, about 260 MB for the pretrained pair of version 2, and asks the creator to pair them; the hash of a folder is the project's own listing, not a hash any other program prints for a folder; a file kept twice, such as a GPT stage paired with two SoVITS stages, is stored twice; code that reads an asset handles a file and a folder; the path of an asset's file inside the data folder is 52 characters plus its extension, well within the 260 characters Windows allows by default.
- Follow-ups:
  - The data folder, the field `held_as` and the hash are written in [05 Data Model & Storage](../05-data-model.md); the format `gpt-sovits-v2` and its file names in [15 Module Protocol](../15-module-protocol.md) section 11.
  - How a fine-tuning module returns the saved stages of a training run as candidates (FR-3.6) is designed with that module; this record requires only that each candidate is one folder.
  - Whether storing a file twice matters is measured once fine-tuning produces candidates; sharing files between folders would change decision 3.
  - Where derived files such as waveform peaks are kept is set by subsystem 6 of [13 Roadmap & Milestones](../13-roadmap.md).
  - Creating hundreds of thousands of files on a volume that generates short names was not measured. The bound of one month was preferred to a flat layout on the sources above; it is revisited if a month's production approaches 100,000 assets, or if a measurement shows that a flat layout does not slow down.
  - Confidence is high for keeping one asset per model, which the project owner ruled; moderate for one level per month and for the listing of decision 4, which is revisited if a standard hash of a folder suits better.
