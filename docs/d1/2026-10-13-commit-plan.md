# Session 3 的 commit 分配計劃

目的：將三工作區實作分為可獨立驗證的資料／互動基礎與完整桌面整合，方便審閱、定位問題及回退。規劃階段僅進行分組與驗證；後續使用者授權提交，執行紀錄見本文末段。

## 規劃基線

2026-10-13 檢查的 HEAD 為 `49fccad`，Git 暫存區為空。既有三個 commits 已完成桌面基線、旁白契約與持久化，見[先前的提交計劃](2026-10-12-commit-plan.md)及 Git 歷史；本次不重排或修改既有 commits。

本計劃建立前，工作樹的九個 tracked modifications 與十個 untracked files，全部屬於 [Session 3](2026-10-12-ai-workspaces-ui.md)。所有來源／文件 bytes 均與該 session 的 `after-hashes.json` 一致。後續執行須重新核對即時差異；不能將此歷史快照視為未來的即時狀態。

## 分組決定

按下列順序建立兩個 commits。第一個不依賴新的 QML 或桌面 wiring，可透過公開命令及測試驗證；第二個依賴第一個，將整個工作區介面、桌面入口、操作驗證與完成聲明一起生效。

不再把 core 的小幅 query 擴充、Qt view model 或草稿邏輯拆成更多 commits，因為它們由同一組 workspace consumer tests 驗證。也不把 QML、desktop integration 與可見視窗驗證工具拆開：`Main.qml` 要求 `workspaces` 初始屬性，而 `desktop.py` 的驗證入口會 import 新的 checker，拆開會留下不完整的執行入口。

| 順序 | 英文 commit 訊息 | 完成後可驗證的行為 |
|---|---|---|
| 1 | `feat: preserve narration workspace drafts and expose task context` | 公開工作摘要、工作區 view model、草稿保存與外部修訂衝突處理；既有桌面入口仍使用原介面 |
| 2 | `feat: integrate Edit Models and Assets studio workspaces` | 三頁導航、素材／模型／任務介面、桌面 wiring、草稿控制項與可見 Windows proof 完整接通 |

### Commit 1：資料與互動基礎

完整納入以下四個檔案，不切分其中的 hunks：

- `d1/nagiflow_d1/narration_store.py`
- `d1/nagiflow_d1/editor.py`
- `d1/nagiflow_d1/workspaces.py`
- `d1/tests/test_workspaces.py`

`narration_store.py` 只增加 schema-3 的唯讀 job summary 與 inspection 資訊。`workspaces.py` 呼叫既有公開 handlers，保存專案歸屬、頁面、選取、捲動、origin 與未提交文字；`editor.py` 保存屬性草稿，並在套用時檢查原始修訂。測試涵蓋保存／重開、外部更新、候選審核／選用、過時及測試身份、缺引擎、場景關聯、來源映射與失敗讀取後的資料保留。

此階段沒有新的 QML 操作入口；它交付可測試的基礎，不能宣稱三個工作區已從桌面接通。

建議 commit body：

```text
Expose additive schema-3 job context and consume the existing narration
commands through a project-scoped Qt view model.

Persist workspace and inspector drafts, retain their base revisions, and
require explicit resolution of external changes. Preserve stale candidate
identity and test-only approval guards.

Cover draft recovery, conflicts, source mappings, candidate selection,
missing engines, and retained state after read failures.
```

### Commit 2：完整工作區介面與驗證

完整納入以下既有 Session 3 檔案：

- `d1/nagiflow_d1/Main.qml`
- `d1/nagiflow_d1/desktop.py`
- `d1/nagiflow_d1/ui/AssetsPanel.qml`
- `d1/nagiflow_d1/ui/ModelsPanel.qml`
- `d1/nagiflow_d1/ui/TaskStrip.qml`
- `d1/nagiflow_d1/ui/Disclosure.qml`
- `d1/nagiflow_d1/ui/DraftField.qml`
- `d1/nagiflow_d1/ui/Inspector.qml`
- `d1/nagiflow_d1/studio_check.py`
- `d1/nagiflow_d1/workspaces_check.py`
- `d1/workspaces_proof.py`
- `d1/README.md`
- `docs/28-ai-workspaces-execution-plan.md`
- `docs/d1/2026-10-12-ai-workspaces-ui.md`
- `docs/development-handoff.md`

另加入本計劃 `docs/d1/2026-10-13-commit-plan.md`。交接文件的本次規劃紀錄同屬此 commit。正常／緊湊布局、頁面切換及 writer／GUI 重開的證據位置保留在原 Session 3 紀錄中。

建議 commit body：

```text
Connect Edit, Models, and Assets in the existing Qt/MLT studio and Reina
theme, including narration controls, persistent page context, inspector
draft controls, and a shared strip for actual project jobs.

Keep missing generation and training capabilities explicit. Add visible
Windows interaction and restart proof tools plus reproduction and handoff
records for the bounded Session 3 acceptance.

Real own-voice generation, narration insertion/replacement, and a new
qualified desktop package remain pending.
```

## 本次驗證與證據

隔離重建及記錄位於 repository-relative `.logs/commit-planning/2026-10-13-session3-plan/`。`manifest.json` 保存起始 HEAD、原始檔案 hashes 與每組檔案；`before/` 保存規劃前的十九個變更檔案；`stage-1/` 保存第一個 commit 的完整重建 tree。

重建方式：未變更檔案使用與 Session 3 hashes 一致的工作樹 bytes；本輪修改的 tracked files 先使用 Session 3 `before/` 基線，再套用 Commit 1 的四個完整檔案。原工作樹、HEAD 及暫存區不因重建而改變。

| 階段／檢查 | 2026-10-13 實際結果 | 證據 |
|---|---|---|
| Commit 1 隔離 tree 的完整 D1 pytest | Exit 0；102 passed、1 skipped | `tests-stage1-os.txt` |
| 最終來源的完整 D1 pytest | Exit 0；103 passed | `tests-final-os.txt` |
| Commit 1 Ruff check／format | 通過；format 沿用未修改 `desktop.py` 的既有排除 | `lint-stage1.txt`、`format-stage1.txt` |
| 最終來源 Ruff check／format | 通過，包含 `desktop.py` | `lint-final.txt`、`format-final.txt` |
| 最終 Main.qml 與六個受影響 UI 元件的 qmllint | 通過，無 warnings | `qml-final.txt` |
| 來源與既有 Session 3 證據版本比對 | 全部 hashes 一致 | `manifest.json` |

Commit 1 的唯一 skipped case 是 optional matching schema-2 binary proof，因隔離 tree 沒有複製既有 packaged executable；該 case 已在最終來源的 103 項檢查中實際通過。測試皆使用新建 workspace，未使用既有審閱專案。

最初 sandbox pytest 遇到 Windows strict-path 的 `WinError 5` 與連帶 named-pipe 失敗；失敗 logs 保留為 `tests-stage1.txt`／`tests-final.txt`。取得本機 OS 存取後，使用新的 basetemps 重跑成功；沒有修改程式來繞過這些錯誤。本次沒有重跑可見 GUI 或 native export，其證據沿用經 hashes 核對的 Session 3 版本，見[原始紀錄](2026-10-12-ai-workspaces-ui.md)。

## 後續執行方式

1. 核對 HEAD、暫存區及上述檔案的最新差異，保存任何新增工作；不要 reset、stash 或覆寫原工作樹。
2. 明確指定 Commit 1 的四個 paths 進行 stage，核對 staged diff 及 hashes，遵守正常 hooks 後以第一個訊息提交。
3. 依 Commit 2 的完整清單 stage，再核對 staged diff，包含本計劃及最新交接紀錄；以第二個訊息提交。
4. 檢查兩個 commits 的實際內容與剩餘工作樹。若來源改變，重跑受影響檢查；若只有本次計劃／交接文字新增，核對本機文件連結與 whitespace 即可。

不使用 `git add .` 或 `git add -A` 代替清單核對。`.logs/`、模型、錄音、workspace、套件與生成媒體維持忽略，不納入 commits。兩個 commits 的回退只還原程式與文件；保留的 schema-3 workspace 仍須使用匹配 writer，不做資料遷移或降版。

## 提交執行紀錄（2026-10-13）

使用者在分組完成後明確要求 commit，依上述順序執行。第一個 commit 為 `e3ff9f4`；第二個桌面整合 commit 同時納入本紀錄與交接文件，其實際身份以 Git 歷史為準，避免自我參照 hash。

執行前核對 HEAD、空暫存區、二十個分配檔案與規劃時的最終 hashes；各組以明確 paths stage，核對 staged diff、檔案清單及 Git blobs，再使用本文的英文訊息提交。原始碼維持已測版本，僅本計劃與交接文件增加執行紀錄，因此不重跑相同測試；新增文件連結與 whitespace 另行核對。

執行證據位於 repository-relative `.logs/commit-execution/2026-10-13-session3-01/`，包含提交前快照／hashes、各組 staged patches、訊息與 commit 驗證記錄。沒有修改既有 commits、略過 hooks、push、tag、發布、重新打包或資料遷移。
