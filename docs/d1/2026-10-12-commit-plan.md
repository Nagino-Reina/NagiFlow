# 未提交工作的 commit 計劃

目的：把已累積的桌面架構轉換、NF-28 Session 1 契約與 Session 2 持久化工作，整理為可獨立測試、審閱及回退的 commits。這份計劃不授權執行 commit、push、發布或資料遷移。

## 規劃基線

2026-10-12 檢查結果：HEAD 為 `c5f413ad065248b619b3cbfb19f7bdb2aa6cefd2`；Git 暫存區為空。共有 20 個已追蹤檔案修改、169 個已追蹤檔案刪除、146 個未追蹤檔案。這是新增本計劃前的快照，不作為未來即時狀態。

目前整個 `d1/` 尚未提交，所以 Session 2 必須先有完整的 D1 基線。建議依下列順序建立三個 commit。第一個較大，因為既有 Qt／MLT、單一 writer、CLI／MCP、studio 與文件彼此相依；這個邊界能形成已驗證的桌面基線。現有快照足以精確分出兩次 narration session，沒有必要憑記憶重造更早的實作歷史。

未提交的原工作樹保持完整；實際執行時，用快照版本組成各階段的暫存內容，不把原工作樹還原成較早版本。

## 提交順序與內容

| 順序 | 英文 commit 訊息 | 完成後的狀態 |
|---|---|---|
| 1 | `refactor: replace the legacy prototype with the D1 desktop foundation` | Qt／MLT studio、schema 2 writer、媒體契約、CLI／MCP 與桌面規格成為正式基線；舊原型源碼退役 |
| 2 | `feat: define narration v1 contracts and conformance fixtures` | Session 1 的 schemas、公開操作目錄、正反例、兩個語音替身與引擎盤點；旁白 handlers 仍未實作 |
| 3 | `feat: persist narration workflows with durable recovery and transport parity` | Session 2 的 schema 3 writer、固定輸入、收據、工作恢復、候選與選用歷史，以及實際 CLI／MCP 驗證 |

### Commit 1：桌面基線與舊原型退役

檔案範圍：

- `.gitignore`、根 `README.md`、`AGENT.md`、`AGENTS.md`、`CLAUDE.md`。
- `docs/01-*.md` 至 `docs/28-*.md`、文件索引與交接文件，使用 Session 1 開始前的版本。
- 既有 `docs/d1/` 的 preparation、native proof、playback、media contracts、studio 紀錄，以及 `docs/reference-sources/2026-10-07.json`。
- `tools/d1_probe.py` 與 Session 1 開始前的 `d1/`：Qt／MLT、媒體契約、studio、單一 writer、IPC／CLI／MCP、setup／build／proof 工具、依賴鎖定及測試。
- 既有 `backend/`、`web/` 的 169 個已追蹤源碼刪除。僅提交已發生的 tracked deletions；不刪除其忽略中的 workspace 或設定。

不包含 narration 新檔案與兩次 narration session 的新增實作紀錄。保留 `CHANGELOG.md` 與 `LICENSE` 的既有內容；本次不是發版。

建議 commit body：

```text
Replace the retired Vue/FastAPI source with the isolated Qt/MLT desktop proof,
versioned media contracts, a durable single-writer core, and CLI/MCP access.

Record the desktop target design, studio behavior, reproduction steps, and
bounded verification evidence. Preserve the legacy source in Git history
and leave existing workspaces outside the new writer.
```

### Commit 2：Session 1 契約

新增檔案以 Session 1 的 `preservation.json` 中 `new_files` 為準：

- `d1/nagiflow_d1/contracts/narration.py`、`narration_ports.py`、`narration_validation.py`。
- `d1/contracts/narration-v1.md`、`narration-operations.json`、`narration-examples.json` 及 `schemas/narration/`。
- `d1/tests/narration_fixtures.py`、`test_narration_contracts.py`。
- `docs/d1/2026-10-12-narration-contracts.md`。

修改檔案以同一份紀錄的 `changed_preexisting` 為準，共六個：`d1/contracts/README.md`、`generate.py`、NF-05、NF-27、NF-28、交接文件。全部使用 Session 2 修改前的版本。

此 commit 的操作目錄必須仍為 `implemented: false`；core 仍使用 schema 2，拒絕 schema 3。不能混入 Session 2 的 availability flag、writer 或已完成聲明。

建議 commit body：

```text
Define strict narration models, speech execution ports, generated schemas,
operation descriptors, and positive/negative conformance fixtures.

Exercise two independent synthetic engines and record read-only engine
preflight evidence. Reserve schema 3 without installing narration handlers
or claiming real own-voice generation.
```

### Commit 3：Session 2 實作與證據

使用 Session 2 的 `preservation.json` 精確指定 16 個既有檔案修改與六個新增檔案，並加入本計劃。其餘已完成基線不再重複拆分。

新增實作為 `narration_store.py`、`speech.py`、`speech_jobs.py`；新增測試為 `test_narration_writer.py`、`test_narration_transport.py`；新增證據為 `docs/d1/2026-10-12-narration-persistence.md`。

一併提交 core、CLI／transport／MCP 的入口修改、公開音訊驗證 helper、catalogue／生成 schema／對應測試，以及 README、NF-05／27／28、契約與交接文件更新。handlers、availability flag、generated schemas、測試及實作聲明必須在同一個 commit 生效。

建議 commit body：

```text
Add an explicit schema-3 single writer for immutable scripts, scenes,
voice inputs, candidates, reviews, and selection history.

Persist receipts and frozen intent/attempt inputs before dispatch, stage
read-only references, validate complete audio, and reconcile unknown work
without resubmission or automatic selection replacement.

Verify real CLI/MCP parity, restart recovery, duplicate publication, and
matching schema-2 binary compatibility on new fixture workspaces.
```

此 commit 不包含 UI、模型下載／訓練、真實本人聲音或時間軸插入／替換。它們仍是後續階段，不能藉 commit 訊息升級為已完成。

## 精確版本來源與重建方法

規劃證據保存在 repository-relative 路徑 `.logs/commit-planning/2026-10-12-plan/`，其中 `tree-manifest.json` 列出每一階段的檔案、來源版本及 SHA-256。

1. **Session 1 完成版本：** 使用 `.logs/ai-workspaces/2026-10-12-session-2-183920/before/` 的完整快照；162 個來源／文件檔案均已核對其修改前 hashes。
2. **桌面基線版本：** 從上述版本移除 Session 1 的 47 個新增檔案；六個 Session 1 修改檔案改用 `.logs/ai-workspaces/2026-10-12-session-1-174902/before/`。重建的 115 個檔案均符合 Session 1 開始前的 hashes。Session 1 快照只複製六個修改檔案，其他檔案透過完整 hash 清單及 Session 2 快照核對。
3. **Session 2 完成版本：** 使用目前工作樹；規劃時已確認所有 168 個實作／文件檔案符合 Session 2 最終 hashes。再加入本計劃。

Git 中的舊源碼刪除另外以 `git diff --name-status` 的 tracked deletions 核對。快照、hash 清單及 raw logs 作為本機規劃證據，不加入 commits。

## 驗證與執行規則

2026-10-12 已在獨立重建 source trees 執行檢查，未修改原工作樹或 Git 暫存區：

| 階段 | 實際檢查結果 | 證據 |
|---|---|---|
| Commit 1 版本 | pytest 36 passed；Ruff check／format 通過；media schemas 再生成後 bytes 一致 | `tests-stage-1.txt`、`lint-stage-1.txt`、`format-stage-1.txt`、`generate-stage-1.txt` |
| Commit 2 版本 | pytest 67 passed；Ruff check／format 通過；schemas／catalogue 再生成後 bytes 一致 | 對應 `*-stage-2.txt` |
| Commit 3 版本 | 檔案與 Session 2 最終版本一致；沿用該輪實際 94 passed、lint／format／schema 與 matching binary 證據，本輪未重跑相同 suite | Session 2 `checks.json` 與 `full-staged.txt` |

規劃目錄的 `checks.json` 保存本輪指令、exit codes 與版本核對結果。Ruff format 沿用既有 `desktop.py` 排除；Windows named-pipe 測試使用核准的本機 OS 存取，所有測試使用新的 workspace 並停止測試程序。

實際提交時依序辦理：

1. 重新檢查 HEAD、Git 狀態、工作樹 hashes 與暫存內容是否仍符合計劃；若有新增工作，保留並先核對其範圍。
2. 按 manifest 建立該階段的暫存版本，逐項檢查 staged diff、刪除清單及未追蹤檔案。不能直接用 `git add .` 或 `git add -A` 取代此步。
3. 核對暫存版本與已驗證 source tree 一致；若內容改變，重跑受影響檢查。遵守 repository 的正常 hooks，不繞過失敗。
4. 以對應英文訊息提交，再檢查 HEAD、commit 內容與剩餘差異。原工作樹持續保留較後階段的完整版本，直到第三個 commit 才與提交內容一致。
5. 最後核對目前來源與文件全部納入正確 commit；沒有 `.logs/`、私密設定、模型權重、workspace、package、generated media 或 cache 被納入。不修改忽略規則來強行提交它們。

不設定歷史作者日期、不宣稱先前存在這些 commits，也不自動建立 tag 或 push。程式回退與資料回退分開：撤回 schema 3 實作後，較舊 writer 仍只能使用其匹配的 schema 2 workspace。

## 本次規劃的結束狀態

本次新增本計劃與忽略目錄中的隔離重建／驗證證據。原實作、既有未提交工作、Git index 與 HEAD 均保持原狀；未執行 stage、commit、push 或發布。只有後續明確要求提交時才執行上述步驟。
