# W13-A｜網站換配色（RC2 候選）

- 負責：A（陳柏臣）｜日期：2026-12-09（台北）｜決定：組長口頭同意（12/08），請組長以文字確認並記 RC2
- 分支：`codex/W13-A-theme`（基於 main 8eb0dba）
- 依據：`release/RC1.md` 第一節「必須改時，跑完全部測試、重新核對線上，另記 RC2」

## 一、改了什麼（只有顏色與頁首）

| 檔案 | 內容 |
|---|---|
| `static/research.css` | 色票換成 11/18 配色 demo 的白底藍色：頁面底色由綠藍漸層改為 `#fafaf8`，面板標題列改白底，主色 `#2563eb`；徽章、來源鈕、回放提示、抽屜等跟著換成同一組色票。各徽章的意義色不變：FIXTURE／警示仍是金色、通過是綠色、錯誤是紅色 |
| `templates/research.html` | 頁首加 F 字 logo，大標題由「研究工作台」改為「多智能體投資分析」；瀏覽器分頁標題仍是「研究工作台｜多智能體投資分析系統」 |

**沒有改**：版面、間距、字型、所有文字與標示（MOCK／FIXTURE／REPLAY 說明、FIXTURE 測試資料說明、版本與來源標示、免責說明）、JavaScript、API、報告與 PDF。AGENTS.md 第六節列的檔案都沒有動。

用程式比對新舊 CSS（去掉顏色值後逐行比較）：除了頁面底色、標題顏色與 logo 三條規則，其餘規則完全相同。

**紅漲綠跌**：目前網站沒有依漲跌上色的數字（同業比較的數值不分正負上色），所以這次沒有可套用的地方，也不另外加。

## 二、對比度（WCAG AA，一般文字需 ≥ 4.5）

| 文字／底色 | 對比 |
|---|---|
| 主文字／頁面底 | 15.05 |
| 次要文字／白底 | 5.45 |
| 藍色連結、按鈕文字 | 5.17 |
| 藍字／淺藍徽章 | 4.59 |
| 綠字／淺綠徽章 | 4.50 |
| 金字／淺金徽章（FIXTURE、警示） | 4.84 |
| 紅字／淺紅（錯誤） | 5.66（`#b91c1c`；demo 的 `#dc2626` 只有 4.23，所以加深） |

## 三、檢查（本機，與 Render 相同的 gunicorn 1 worker）

| 檢查 | 結果 |
|---|---|
| `python3 -m pytest -q` | 577 passed |
| `python scripts/build_freeze.py --verify --strict` | 凍結紀錄一致（cases-v1，cases_digest 98af84030d45） |
| 邊界檢查 `scripts/w11_edge_check.py`（360／390／1440，長名稱、多來源、缺值、網址失效，15 次） | 水平溢出 0、超出畫面 0、undefined／NaN 0、PDF 按鈕被遮 0、非 GET 請求 0、頁面錯誤 0 |
| 純讀點擊 `scripts/w08_click_check.py`（1440、390） | 模型呼叫、模型 client、Gemini adapter、完整財報抓取、對外連線全部 0；PDF 下載為 `%PDF-`；慢伺服器與 503 提示正常（`ui/v12-rc2-theme-click-check.json`） |
| 網頁與 PDF 一致性 | 不需重跑：比對範圍是報告區的文字（`#reportSection`），這次沒有改任何文字或資料 |

修改前後對照（左：RC1，右：新配色）：`design/w13/theme-before-after-entry-1440.jpg`、`-report-1440.jpg`、`-entry-390.jpg`、`-report-390.jpg`。

## 四、合併後要做的

1. Render 上線後未登入核對：`static/research.css` 的 sha256 等於合併後 main 的檔案；公開清單 6 筆、3 份 PDF 的 hash 不變。
2. 重拍 S01–S06（`screenshots/S01-S06-final/`）交給 E 換圖。
3. W13 的 3 分鐘備援錄影用新配色錄。
4. 組長在 `release/` 記 RC2。

## 五、上線核對（2026-12-09 13:53，台北）

配色（PR #70）與 EPS 推估（PR #72）合併後，在 Render 未登入核對：

| 項目 | 結果 |
|---|---|
| `static/research.css`、`static/research.js` | sha256 與 main 28176e6 的檔案相同（73ec8334…、1fbc124e…） |
| 頁首 | 大標題「多智能體投資分析」＋F 字 logo |
| 公開清單 | 6 筆（3 LIVE＋3 FIXTURE），版本庫正常 |
| 3 份 PDF | sha256 仍等於各自的 pdf_hash |
| 研究 API／MOCK 送出 | 401／403（線上仍不能啟動研究） |
| S01–S06 | 13:54–13:57 全部重拍（`screenshots/S01-S06-final/`，PDF 預覽沿用 12/02） |
