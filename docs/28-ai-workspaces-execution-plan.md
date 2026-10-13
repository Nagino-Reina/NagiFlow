# 28 · AI 工作區與自身聲音旁白執行計劃

建立日期：2026-10-12。用途：讓後續 session 按可驗收的階段，實作編輯、模型、素材三個工作區，以及自身聲音旁白的製作往返流程。

本檔是執行計劃，依使用者的計劃檔偏好使用繁體中文。產品規格、程式、註解與實作證據文件沿用專案英文慣例。2026-10-12 已完成 Session 1 的有界驗收，見[實作紀錄](d1/2026-10-12-narration-contracts.md)；Session 2 也已完成持久化／命令邊界的驗收，見[實作紀錄](d1/2026-10-12-narration-persistence.md)。Session 3 已完成有界工作區介面驗收，見[實作紀錄](d1/2026-10-12-ai-workspaces-ui.md)。Session 4–5 尚未執行，不代表真實 AI 生成、模型訓練或完整 D1 已完成。

## 1. 目標與本輪範圍

完成一個短教學段落：編寫講稿 → 選取自身聲音設定 → 真實生成旁白 → 比較候選並選用 → 加入時間軸 → 重生成其中一句 → 檢視並套用同步調整 → 預覽與匯出。

受影響者包括直接操作介面的創作者、使用 CLI/MCP 的外部 AI，以及實作語音引擎介接的開發者。三者使用同一套公開操作與版本規則。

本輪交付包含：

- 保留已接受的編輯布局與 Reina 主題，新增「模型」「素材」工作區及共用任務列。
- 講稿語句、場景關聯、固定聲音設定、候選、選用與品質審核的最小持久化能力。
- 模型畫面的模型／資料集，以及資料準備、訓練、評估、版本選用入口；尚無引擎實作的操作呈現不可用原因。
- 一條真實、可在本機執行的自身聲音生成路徑，以及逐句候選比較與替換。
- 句級字幕同步、不同時長替換的影響預覽、局部修改與可恢復的選用歷史。
- 對本輪新增的製作操作提供 UI、CLI、MCP 一致入口。

真實訓練器介接仍是 [NF-19](19-feature-model-customization.md) 的產品要求，安排在本輪生成流程之後的獨立階段。圖片、影片、Live2D、Blender、逐字對齊、通用節點編輯器及完整專案切換不納入本輪實作；它們在產品規格中的要求保持不變。共用專案識別與任務原始歸屬仍需保留。

## 2. 為何拆分 session

2026-10-12 檢查的程式基線如下，後續 session 必須重新核對實際程式，不能把這份快照當成即時狀態：

| 證據位置 | 已有能力 | 本輪缺口 |
|---|---|---|
| [core.py](../d1/nagiflow_d1/core.py) | 單一 SQLite writer、修訂檢查、冪等收據、媒體匯入／組裝／工作；workspace schema 2 | 沒有講稿、聲音設定、生成候選或公開語音生成操作 |
| [media.py](../d1/nagiflow_d1/contracts/media.py)、[ports.py](../d1/nagiflow_d1/contracts/ports.py) | 有限媒體執行與預覽契約 | manifest family 與 operation 目前限定 media，不能直接把 TTS 當作 RenderRequest |
| [Main.qml](../d1/nagiflow_d1/Main.qml)、[editor.py](../d1/nagiflow_d1/editor.py) | 剪輯／模組頁、有限操作、實際預覽與匯出 | 缺模型與素材工作區、講稿／候選操作和相關 view models |
| [composition.py](../d1/nagiflow_d1/contracts/composition.py) | 固定 30 fps、圖像／影片／音軌、字幕 | layer/caption 沒有穩定片段 ID；語句與時間軸對應需要契約設計 |
| [D1 README](../d1/README.md)、[交接文件](development-handoff.md) | 記錄有界展示與既有驗證 | AI、訓練、公開取消／重試及完整 D1 資格仍未完成 |
| [NF-25](25-legacy-prototype-extraction.md) | Git `c5f413a` 保存 VoxCPM 等舊程式與行為線索 | 舊 server API、實際模型可用性與自身聲音品質未在新架構驗證 |

這項工作同時改動資料、執行、Qt 操作與媒體同步。以各階段的驗收結果交接，能將契約錯誤、引擎不相容與介面問題分開定位。下列 session 是工作邊界，不是保證一次對話能完成的工期；未通過驗收時留在同一階段，不跳到後續階段。

## 3. 固定實作原則

1. 在現有 `d1/` 有界工作台上增量實作，沿用 Qt Quick/PySide6、MLT 與集中主題。不建立第二套前端，不復原整個 Vue/FastAPI 應用。
2. 先發布本輪契約、正反例與行為測試，再實作 provider。只擴充這條語音流程所需的介面，不先建立通用 SDK。
3. 平台 core 不 import Qt 或語音模型套件。引擎透過隔離程序或既有本機服務執行，只由 core 寫入資料庫與登錄有效產物。
4. 固定語句、聲音、參考素材、模型／環境／參數與來源片段修訂。生成結果成為候選，不自動替換已選用內容。
5. 共用素材系統與版本參照。測試使用已明確標示的非私密 fixture；自己的聲音驗收使用明確選取的本人樣本，素材庫成員不自動加入訓練。
6. 新持久化格式使用新的 workspace schema／feature floor，確保舊 writer 拒絕不相容 workspace。本輪建立新測試與審閱 workspace，保留 schema 2 與既有審閱專案；不做 live-data migration。
7. 先支援已測的句級字幕與現有 30 fps 組裝。音訊以實際 sample count/rate 保存，轉換到影格時明確定義捨入與誤差，不能用估計朗讀時長冒充音檔實長。
8. 缺引擎時保留編輯與草稿並顯示原因。測試替身只驗證契約替換，不算真實生成；未支援的暫停、續跑、取消及訓練不能顯示成功。
9. [NF-24](24-d1-execution-plan.md)／[NF-22](22-validation-and-migration.md) 的 D1、乾淨機器與發布門檻仍有效；這是有界功能延伸，不自動通過那些門檻。

## 4. Session 1：契約與實作前檢查

**目的：** 確定資料與執行邊界，讓後續核心、介面與引擎實作有共同依據。

先讀 `AGENTS.md`、`AGENT.md`、根 README、交接文件、本計劃，以及 NF-07/13/18/19/20/22/24/27。保存本次會修改檔案的起始快照，檢查未提交差異。

工作範圍：

- 定義 Script/Segment 修訂、Scene 關聯、VoiceProfileRevision、GenerationIntent、Take/Candidate、Selection/Review、時間軸片段對應與 ReplacementImpact 的最小 schemas。
- 為片段／字幕設計穩定身份或明確版本化 occurrence 對應，不能以會變動的 list index 作為跨工作區身份。
- 定義生成引擎的 probe、submit、inspect/collect、reconcile 與支援時才提供的 cancel；與既有 MediaBackend 分開，但共用適當的生命週期服務。
- 明確區分 project 修訂、語句／聲音修訂與獨立工作完成；晚到的生成結果不能覆蓋更新後的語句或選用。
- 明確設計公開操作：講稿讀寫、聲音設定登錄／檢查、生成提交、候選查詢／審核／選用、替換影響預覽與套用。命名對齊 NF-05/27，所有製作操作可由 CLI/MCP 發現。
- 只讀盤點已知引擎設定與既有本機服務，記录可用性而不讀出密鑰或私人錄音。優先選已安裝、API 可驗證且支援參考聲音的本機路徑；同等條件先延續 NF-25 的 VoxCPM 行為線索。沒有合格路徑時明確列出缺少的模型／服務／輸入，繼續完成 provider-independent 契約，不臆測安裝狀態。
- 為新契約建立兩個可替換的獨立小型測試實作及正反例；新 schemas 與生成器放在既有 contracts 流程中。

主要檔案範圍：`d1/nagiflow_d1/contracts/`、`d1/contracts/`、`d1/tests/`、NF-05/27 的對應增補與當次實作紀錄。此階段不改使用者 workspace、不安裝模型、不啟動付費生成。

完成條件：schemas 能再生成且一致；測試涵蓋錯誤角色／輸出、缺參考、來源修訂衝突、過時結果與兩個測試實作替換；明確記錄持久化版本規則與引擎檢查結果。下一階段依已完成契約實作，不留下待選產品方向。

2026-10-12 驗收紀錄：[narration v1 契約](../d1/contracts/narration-v1.md)、可再生成 schemas、正反例、獨立測試實作與只讀引擎盤點已完成。公開操作仍標示為未實作；schema 3 持久化與 CLI/MCP 實際 transport 屬於 Session 2。尚未建立可驗收的真實自身聲音路徑，前置條件與實際檢查結果見[當次紀錄](d1/2026-10-12-narration-contracts.md)。本次未進入 Session 2。

## 5. Session 2：持久化核心與命令

**目的：** 讓講稿、聲音、候選與選用資料在重開後仍可用，建立 UI 與引擎共同使用的操作。

工作範圍：

- 實作新 schema 的最小資料與單一 writer handlers，包含場景／語句、固定聲音設定、候選來源與選用歷史。
- 語句建立／修改、聲音設定登錄與候選檢視透過公開 operations；製作變更使用既有修訂／冪等規則。
- 建立語音工作的不可變輸入快照、派發／收集／驗證與重啟 reconciliation，產物驗證成功後才登錄候選。
- core 驗證聲音檔可解碼、sample rate/count、hash、project/input 歸屬與完整輸出；錯誤或部分輸出不能發布成成功候選。
- 保留缺引擎狀態；不要僅為展示候選而加入 production Echo/Silent adapter。
- 更新 CLI/MCP 描述與工具，讓相同語句、候選與工作可在無 GUI 時操作。

主要檔案範圍：`core.py`、`assets.py`、`storage.py`、`jobs.py`、`modules.py`、`bootstrap.py`、`mcp_adapter.py`，及新領域模組／tests。拆出領域模組以避免所有功能堆入 `core.py`。

完成條件：新 workspace 可保存／重開資料；來源修訂變更、重複請求、重複產物通知、lost response 與重啟不會多建候選或覆蓋選用；舊 workspace 不受修改且 matching binary 仍可讀；CLI/MCP 用真實 transport 證明操作一致。測試產物保留測試身份，不列為自身聲音實證。

2026-10-12 驗收紀錄：新的 schema 3 workspace、單一 writer 的講稿／場景／聲音／生成／候選／審核／選用操作、固定輸入與唯讀 staged reference、持久化收據、派發／驗證／發布與重啟 reconciliation 已實作。實際 CLI／MCP stdio 驗證相同命令與收據；來源／聲音改版、重複通知、lost response、發布中斷、晚到結果與重開均有證據。保留的 schema 2 執行檔只在新 fixture 上建立／重開及拒絕 schema 3，沒有觸及原審閱 workspace。詳見[當次紀錄](d1/2026-10-12-narration-persistence.md)。測試替身維持測試身份；時間軸插入／替換、介面與真實自身聲音未實作，未進入 Session 3。

## 6. Session 3：三個工作區互動原型

**目的：** 讓創作者能在同一專案切換工作區、準備講稿與檢視資料，不必先有完整模型訓練器。

工作範圍：

- 將既有頂部導航擴成「編輯」「模型」「素材」。保留模組 probe/enable/disable，安排在模型工作區內的引擎／模組入口，與模型權重清楚區分。
- 素材畫面提供場景／語句表、來源／朗讀／字幕文字、聲音設定、參考素材、候選與波形詳情。
- 模型畫面提供模型／資料集清單、資料準備與固定資料版本入口，並呈現訓練、評估及版本選用流程；只有已接入的操作可執行。
- View models 呼叫 Session 2 公開命令。切換保留每頁選取、捲動與尚未送出的文字，外部更新不能無聲覆寫本機輸入。
- 共用底部任務列顯示階段、耗時、可用進度、錯誤與產物入口；資源資料未知時直接顯示未知，不製造利用率或 ETA。
- 缺引擎／空資料／過時候選／修訂衝突都有明確狀態。可以匯入已標示的測試媒體檢查 UI，不把它顯示成剛生成的自身聲音。

主要檔案範圍：`Main.qml`、`ui/` 新面板、`editor.py` 或獨立 view models、`studio_check.py` 與 UI 檢查紀錄。依已有 Theme tokens 與介面契約增量設計。

完成條件：實際 Windows 視窗可操作三頁、保存與恢復內容；從編輯片段進入素材頁保留 origin；模型／訓練未接入的狀態如實呈現；缺引擎時仍能使用已有編輯與匯出。提供正常與緊湊布局截圖，不以 offscreen 檢查取代可見視窗的必要驗證。

2026-10-12 驗收紀錄：三頁已沿用既有 Qt／MLT studio 與 Reina Theme；素材操作呼叫 Session 2 公開 handlers，模型／資料集的未接入操作清楚顯示原因。共用任務列呈現實際狀態與測試身份，未知進度／ETA／資源保持未知。已在可見 Windows 視窗驗證三頁、緊湊操作、外部草稿衝突、實際 MLT 預覽／匯出，以及 writer／GUI 重開後的資料、未提交文字、origin、選取與實際捲動恢復。完整 D1 回歸 103 項通過，Ruff 與受影響 QML 檢查通過。正常／緊湊截圖、限制與失敗紀錄見[實作紀錄](d1/2026-10-12-ai-workspaces-ui.md)。聲音登錄目前為進階契約 JSON 入口，沒有真實語音引擎、資料準備或訓練；停在 Session 3，未開始 Session 4／5。

## 7. Session 4：真實自身聲音生成與候選比較

**目的：** 驗證選定本機引擎的真實輸入／輸出與候選生命週期。

工作範圍：

- 按 Session 1 檢查結果，記錄並固定引擎／adapter／模型／環境組合。使用該實際版本的官方 API／文件，再從歷史來源提取有用行為；不直接依舊 adapter 假設當前 API 可用。
- 透過隔離 worker 或本機服務介接 reference-conditioned TTS。權重套件不載入 GUI/core；provider 不取得 SQLite handle。
- 由已知且明確選取的本人錄音與必要逐字稿建立聲音設定，先生成短試作，再生成一組代表性句子。
- 同一句產生至少兩個真實候選，提供 A/B、波形、前後文試聽、明確選用與品質標記；保留實際參數及來源。
- 驗證切換畫面、提交後改稿、服務失聯、無效產物與重啟。取消只依 provider 的已驗證能力呈現；重試必須先 reconciliation，不能重複執行結果未知的付費／長工作。
- 引擎輸出若不符合當前播放需求，保留原音檔並建立記錄來源的播放衍生檔，不冒充原檔 sample rate。

主要檔案範圍：新增語音 adapter/worker、引擎 bootstrap 與 probe、工作收集驗證、聲音/candidate view models、當次來源與 package 證據。

完成條件：聲音不是靜音／測試替身；可透過 UI 與 CLI/MCP 分別提交／檢視；選用與審核分離，改稿後過時產物保留但不替換。本人聲音素材尚未提供或引擎尚未可用時，留下確切缺口；其他 fixture 通過也不能宣告自身聲音驗收完成。

## 8. Session 5：插入、局部替換、同步與交付

**目的：** 完成使用者可看見、可修改、可匯出的短教學段落。

工作範圍：

- 將選用旁白插入時間軸，依實際音檔／停頓建立句級字幕及場景對應。
- 重生成其中一句；同時測試同時長與不同時長候選。先呈現字幕、畫面／scene、後續位置與支援的動作依賴影響，再明確套用保留槽位／裁切或延長／ripple 選項。
- 對未接入的口型／動畫依賴顯示待更新，不宣稱已自動生成或修復。人工 override 與衝突需要保留。
- 替換可復原為舊選用／組裝，其他旁白與獨立畫面保持不變；只改字幕顯示或畫面不觸發 TTS。
- 驗證預覽與匯出對同一固定組裝的音畫／字幕一致，並保留前一輸出。
- 建立新 package 與獨立審閱 workspace；不替換現有審閱專案或捷徑。記錄 same-host 與乾淨機器驗證的區別。

完成條件：一個短教學段落可以播放／匯出；局部替換更新或標記正確依賴；重開後選用與關聯一致。技術檢查通過與使用者聲音／成片品質認可分別記錄，未取得後者不能宣稱藝術品質驗收完成。

## 9. 驗證與證據

先跑變動行為的測試，再跑既有 D1 suite、Ruff 與受影響 QML 檢查。Python 使用 `.logs/d1-env` 的 3.12，不以系統 Python 取代。依新增依賴更新鎖定與 build，模型環境與 core/GUI 分開。

既有命令從 repository root 執行：

```powershell
.\.logs\d1-env\Scripts\python.exe -m pytest d1/tests -q
.\.logs\d1-env\Scripts\ruff.exe check d1
.\.logs\d1-env\Scripts\ruff.exe format --check --exclude desktop.py d1
```

QML、source/package 及 native proof 沿用 [studio 紀錄](d1/2026-10-07-studio-design.md) 與 [D1 README](../d1/README.md) 的實際工具；每次使用新的輸出目錄。格式檢查的既有排除不得被用來隱藏本輪新改動。

| 驗證面向 | 必要案例 | 對應 NF-22 |
|---|---|---|
| 導航與素材關聯 | 三頁恢復上下文、clip/scene origin、非強制場景、已有媒體編輯 | E01/E02/E08/E09 |
| 契約與命令 | provider 替換、缺引擎、同一 operations 的 UI/CLI/MCP 實際 transport | P14/E06/E19/AU02/AU06 |
| 工作與候選 | 固定輸入、過時結果、重複提交／通知、失聯與重啟、有效音檔發布 | E03/E07/E10/E17 |
| 模型與自身聲音 | 條件參考與訓練不同、固定聲音版本、真實候選與輸出 | P05/E04；本輪只提供其中生成證據 |
| 局部修改與匯出 | 不同時長、字幕／後續位置、保留無關素材、visual-only、不相容 writer | V05/V06/V07/V08/V09/E18 |

每階段的實作紀錄放在 `docs/d1/`，以英文寫明 purpose、範圍、實際指令／exit code、fixtures、版本、結果與限制。大型產物、私密素材及完整 logs 留在 `.logs/ai-workspaces/<當次唯一目錄>/`，紀錄中只保留可定位資訊。未實作／未執行項目不勾成通過。

## 10. 每個 session 的接手與結束規則

開始時讀最新 [交接文件](development-handoff.md) 與實際 diff，確認前一階段證據、工作目錄與測試結果；從第一個未完成階段繼續。保留目前大量未提交變更，不 reset、clean、stash、廣泛格式化或覆寫其他工作。

結束時更新交接文件，至少留下：

- 本次階段、已完成行為、未完成範圍與原因。
- 修改的檔案、資料／契約版本及可用命令。
- 實際驗證指令與結果、產物目錄、仍待人工品質確認的項目。
- 下一個最小工作與其入口，缺模型／服務／本人素材等具體前置條件。
- 此次工作建立的程序與 workspace 是否已停止／保留，避免下次誤用審閱資料。

預設不 commit、push、公開發布或變更外部帳號。若需要安裝／下載或新的資料存取，依當時已有授權與工具權限處理；只有實際缺少必要授權或輸入時才提問，不重新詢問已授權的例行操作。

下一個 session 可以直接使用以下任務描述：

> Session 3 已完成有界驗收。後續若另行授權，從 Session 4 的引擎／API／模型環境資格檢查開始，先確認最新交接、實際 Git 差異與本人樣本／逐字稿的明確選取。沒有必要前置條件時保留缺口，不能用 synthetic fixture 宣稱自身聲音完成；不要直接跳到 Session 5。
