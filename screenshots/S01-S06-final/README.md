# S01–S06 最終截圖（A，W11；12/10 依 RC2.1 重拍）

- 擷取：2026-12-10 22:06–22:13（台北），Render https://fintech-agent-di0z.onrender.com/research，RC2.1（main `d7f05df`：PR #73 版面＋EPS Excel、PR #76 顯示修正、PR #77 中文用語；22:03 上線，`research.css`／`research.js` 雜湊與 main 相同）
- 補拍：`S03-review-revise-pass-replay-case19-1440／-390.jpg`、`S05-insufficient-draft-replay-case15-1440.jpg` 於 22:22–22:23 依 main `6979201`（PR #78：覆核區嚴重度、草稿與發布狀態改中文；22:21 上線）重拍
- 方式：Claude 桌面 App 內建瀏覽器實際開啟，html2canvas 1.4.1 擷取（scale 2），沒有修圖。「1440」「390」「375」是內建瀏覽器模擬的視窗寬度
- 擷取時加了一條只影響 html2canvas 繪製的樣式：收合中的「附註」「模型與紀錄資訊」不畫出內容、標題前畫「▸」。html2canvas 不支援收合元件，不加的話會把收合的內容疊在畫面上；瀏覽器實際看到的就是收合狀態
- 例外：`S06-mobile-pdf-preview-2330-v2-375.jpg` 沿用 12/02 14:25 的截圖。PDF 檔案沒有變（sha256 與 pdf_hash 相同），畫面是瀏覽器內建的 PDF 檢視器，不受網站版面影響
- 畫面上的停止原因、軌跡步驟、工具、角色都是中文（RC2.1）；原始代碼（review_pass、model_call 等）在「模型與紀錄資訊」和軌跡每一步展開後的細節裡，論文與紀錄檔照常用代碼
- 舊版（12/09 配色版、12/02 舊配色版）留在 git 紀錄，需要時可取回

給 E 用的時候，依 AGENTS.md 第五節：REPLAY 圖旁放短標籤「重播畫面」；LIVE 圖不用加標籤；檔名、版本、網址放備註欄或附錄。

| 檔案 | 畫面 | 網址 | 版本 | 標籤 | 這張圖要看什麼 |
|---|---|---|---|---|---|
| `S01-research-entry-1440.jpg`／`-390.jpg` | S01 研究工作台首頁 | `/research` | — | LIVE 網站 | 左邊是研究入口與 REPLAY 回放、右邊是狀態與報告；「送出研究」停用，旁邊寫明「公開頁只供查看，不會啟動研究」；動作軌跡與覆核預設收合 |
| `S01b-header-1440.jpg` | 頁首 | `/research` | — | LIVE 網站 | 導覽列只有 logo、名稱與系統狀態 |
| `S02-status-budget-replay-case04-1440.jpg`／`-390.jpg` | S02 狀態與預算 | `/research?replay=calib-v2-rules-check-1115-dual:CASE-04` | Agent v2（題目送 task） | REPLAY | 停止原因「覆核通過」、模式「雙 Agent」；模型請求 6/8、工具 4/10、補查 0/2、時間 10s/180s；標明 REPLAY、不發布 |
| `S02b-trace-replay-case04-1440.jpg` | S02 動作軌跡 | 同上 | 同上 | REPLAY | 13 步：每一步是哪個角色（研究員／覆核員）、做什麼（模型請求、呼叫工具、提交草稿、覆核結果）、用了哪個工具、結果「成功」；每一步可展開看細節 |
| `S03-review-revise-pass-replay-case19-1440.jpg`／`-390.jpg` | S03 覆核與修正 | `/research?replay=calib-v2-task-rehearsal-1114-dual:CASE-19` | Agent v2（題目送 task） | REPLAY | 第 1 輪「模型判通過・規則判退回修正」（c2 嚴重）→ 第 2 輪通過；c2 標「第 1 輪退件」；草稿與「未知」事項保留。第 2 輪問題欄的 get_macro_snapshot、unknowns 是紀錄檔原文；12/11 起網站把這類代碼顯示成中文（「總經資料」工具、未知事項），截圖不重拍 |
| `S03-status-replay-case19-1440.jpg` | S03 狀態 | 同上 | 同上 | REPLAY | 補查 1/2 輪、模型請求 8/8、停止原因「覆核通過」；紀錄日期是 11/14 覆核規則修正前（第 1 輪退件來自程式規則，模型當輪判通過，見 `design/replay-demo-paths-1115.md`） |
| `S04-report-2330-v2-1440.jpg` | S04 已發布報告（主張分頁） | `/research?report=rv-db6b0e1b-…` | 2330 報告第 2 版（Agent v1 產出） | LIVE | 版本、資料截止、財報期、PDF、EPS 推估在最上方；估值與資料品質；「主張／財務數據／限制與版本」三個分頁 |
| `S04b-report-data-peers-2454-1440.jpg`（新增） | S04 財務數據分頁 | `/research?report=rv-7a55db06-…` | 2454 報告第 1 版（Agent v2 產出） | LIVE | 季度表、DCF 與敏感度，以及 2454 季度同業比較（2379、3034 為同業，2330 為產業參照，不算進同業平均） |
| `S04-drawer-2330-v2-375.jpg` | S04 來源抽屜（手機） | 同 S04 | 同 S04 | LIVE | 來源 hash 吻合、cutoff 前可得、保存的原文段落與兩個 hash |
| `S05-insufficient-status-replay-case15-1440.jpg`／`-390.jpg` | S05 資料不足 | `/research?replay=calib-v2-rules-check-1115-dual:CASE-15` | Agent v2（題目送 task） | REPLAY | 停止原因「研究員判定資料不足」，照實顯示「資料不足」，不產生買賣評級 |
| `S05-insufficient-draft-replay-case15-1440.jpg` | S05 草稿 | 同上 | 同上 | REPLAY | 草稿標「資料不足」、列出未知事項；研究員判定資料不足所以沒有模型覆核；「核准發布」按鈕不能按 |
| `S06-mobile-report-pdf-buttons-2330-v2-375.jpg` | S06 手機報告 | 同 S04 | 同 S04 | LIVE | 手機寬度沒有溢出；「預覽 PDF／下載 PDF」「下載 EPS 推估（Excel）」按鈕高 40 px、沒被遮住 |
| `S06-mobile-pdf-preview-2330-v2-375.jpg` | S06 手機 PDF | `/api/ui/reports/rv-db6b0e1b-….pdf` | 同 S04 | LIVE | 手機尺寸按「預覽 PDF」直接開啟 3 頁 PDF（12/02 截圖，見上方例外） |
| `S07-eps-excel-button-2317-v2-1440.jpg`（新增） | EPS 推估按鈕 | `/research?report=rv-2ed6652e-…` | 2317 報告第 2 版（Agent v1 產出） | LIVE | 報告詳情的「下載 EPS 推估（Excel）」：只含這個版本；實驗後新增，不在報告與 PDF 內、未納入正式評估 |

## 可播放的軌跡

| 用途 | 位置 | 內容 |
|---|---|---|
| 網站上直接播放 | 上表 S02／S03／S05 的三個 `?replay=` 網址 | 回放頁不呼叫模型，只讀紀錄檔；Render 版本庫故障不影響回放（回放讀的是 repo 內的紀錄檔） |
| 錄影（Agent v2 回放三條路徑） | `demo/sample-replays-v2-task.mp4` | 11/15 錄製；正常通過、覆核後修正通過、資料不足 |
| 錄影（Render LIVE 報告 → 來源 → PDF） | `demo/sample-w09-render-live.mp4` | 11/14 錄製；Agent v1 報告第 2 版 |

不同 Agent 版本的畫面不要排在同一張比較表裡（AGENTS.md 第二節第 2 點）。
