# ADR-0027: Assets Held as Folders

- Status: Accepted
- Date: 2026-12-05
- Deciders: project owner

## Context
[ADR-0006](0006-project-and-asset-storage.md) decision 5 makes each output "one immutable record and one file", and [05 Data Model & Storage](../05-data-model.md) gives each asset one path. The speech synthesis parameter `model` of [15 Module Protocol](../15-module-protocol.md) section 11.1 is the path of one voice model.

A voice model of GPT-SoVITS, the first speech synthesis module ([ADR-0010](0010-speech-synthesis-engines.md) decision 1), is two files: the weights of its GPT stage (`.ckpt`) and of its SoVITS stage (`.pth`). The engine's own interface lets the creator pick the two separately, and its programming interface changes them with two requests, `/set_gpt_weights` and `/set_sovits_weights` ([api_v2.py](https://github.com/RVC-Boss/GPT-SoVITS/blob/main/api_v2.py)). Its training saves the two stages under a shared experiment name, but each with its own epoch number, so the pairing of two files is the creator's choice. Other models are also several files: image models stored in the diffusers layout are a folder of components.

FR-1.2 in [03 Requirements](../03-requirements.md) requires that a generated asset records the model that produced it and can be generated again with the same settings, and [ADR-0026](0026-choosing-the-module-for-a-step.md) chooses the module by the format a model asset records. Both assume that one voice is one asset.

The project owner ruled on 2026-12-05 that a model of several files is one asset, held as a folder.

What similar projects do, as read on 2026-12-05:

- The [Hugging Face Hub cache](https://huggingface.co/docs/huggingface_hub/guides/manage-cache) keeps a repository as one unit with several files, and diffusers [loads a pipeline from a folder](https://huggingface.co/docs/diffusers/using-diffusers/loading) whose `model_index.json` names its components.
- InvokeAI keeps one path per model record, which is a file for a single checkpoint and a folder for the diffusers format, and describes the record's hash as "The hash of the model file(s)" ([base.py](https://github.com/invoke-ai/InvokeAI/blob/main/invokeai/backend/model_manager/configs/base.py)).
- Ollama keeps one manifest per model, listing several content-addressed files ([manifest.go](https://github.com/ollama/ollama/blob/main/manifest/manifest.go)).
- ComfyUI sorts files into folders by kind; a loader node picks each file separately, and its `diffusers` kind is a folder ([folder_paths.py](https://github.com/comfyanonymous/ComfyUI/blob/master/folder_paths.py)).

## Options Considered
1. **An asset held as a folder** — one record and one folder whose files are named by the model's format. A voice is one asset, `model` stays one path, and ADR-0026 is unchanged. The data folder has to allow a folder per asset, and importing copies the files into it.
2. **One asset per file, with `model` as an object of roles** — each weight file is an asset, and `model` names one asset for each role the format declares. It follows the engine's own interface. A voice becomes a set of assets: defaults, generating again and the choice of module of ADR-0026 would all deal with sets.
3. **Files referred to where they are** — the record points at the files in the engine's own folders, as InvokeAI and ComfyUI do for files they did not install. Nothing is copied, but ADR-0006 decision 3 keeps asset files in the data folder so that moving the folder moves everything, and a file changed or removed outside the tool would break the record.

## Decision
We chose option 1, as the project owner ruled, because it keeps one voice as one asset and one path, which FR-1.2 and ADR-0026 assume.

1. **An asset is held as a file, as a folder, or as records.** An asset held as a folder is one record and one folder in the data folder, at `assets/<year>/<month>/<id>/`. This extends ADR-0006 decision 5: each output is one immutable record and one file or folder.
2. **Nothing in the folder changes.** No file is added, changed or removed after the asset is recorded, as for a single file. The rule that a path is never used again applies to the folder.
3. **The hash covers every file.** The recorded SHA-256 of a folder is the SHA-256 of a listing of its files: one line per file, sorted by path, with the file's SHA-256, two spaces, and its path relative to the folder with `/` between folders, as GNU `sha256sum` prints it. The size is the sum of the files.
4. **The format names the files.** A model format that is a folder lists the files it holds, by name, in 15 section 11. A module loads them by those names, so the folder needs no index file of its own.
5. **Entering the tool.** At import the creator picks the files the format lists, and the tool copies them into a new folder under the format's names. A module that produces a folder returns it as one output, and the backend checks it against the format before it records the asset.
6. **Packages.** A package (ADR-0006 decision 8) holds the files of a folder asset like any other file. BagIt's manifest already lists each file with its hash.

## Consequences
- Positive: a voice is one asset that the creator names and chooses; the protocol, the choice of module and the record of a generation keep a single path; formats of several files, such as the diffusers layout, fit without further changes.
- Negative / costs: importing a GPT-SoVITS voice copies two files, about 260 MB for the pretrained pair of version 2, and asks the creator to pair them; the hash of a folder is the project's own listing, not a hash any other program prints for a folder; a file kept twice, such as a GPT stage paired with two SoVITS stages, is stored twice.
- Follow-ups:
  - The data folder, the field `held_as` and the hash are written in [05 Data Model & Storage](../05-data-model.md); the format `gpt-sovits-v2` and its file names in [15 Module Protocol](../15-module-protocol.md) section 11.
  - How a fine-tuning module returns the saved stages of a training run as candidates (FR-3.6) is designed with that module; this record requires only that each candidate is one folder.
  - Whether storing a file twice matters is measured once fine-tuning produces candidates; sharing files between folders would change decision 2.
  - Confidence is high for keeping one asset per model, which the project owner ruled, and moderate for the listing of decision 3, which is revisited if a standard hash of a folder suits better.
