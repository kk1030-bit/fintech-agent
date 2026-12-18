# 來源簽核與提交資料雜湊、備份清單（W14-B）

- 負責：組員 B（黃意棠）｜版本：v2.1（2026-12-18）｜驗收：D 檢查財務與證據，組長合併
- 對應：main `85c8063`（2026-12-12，決策 68 之後）。組長的最終版本（W14-L 的 `release_commit.txt`）定了之後，照第四節在那個 commit 再算一次。
- 用途：繳交與答辯前，把 B 負責的資料與來源「凍結」在一份清單上。之後任何人都可以照第四節重算雜湊，確認繳交的資料沒有被改過。
- 不含保留案例的內容：30 案只以凍結紀錄的 `cases_digest`（98af84030d45）表示，不列保留集檔案。

## 一、簽核內容

B 確認以下 7 點。定稿後第三節列的檔案不再修改；之後發現錯誤，只在稽核文件或決策紀錄補記，不回頭改資料。

1. **來源**：每一種資料的來源、可得時間與授權，都已在交接包（v1.4）、`research/forward-data-audit-final.md` 與 `handoff/v12-source-qa.md` 核對過。
   - 財報：FinMind，和公開資訊觀測站對帳。
   - 公告時間與證據原文：公開資訊觀測站。
   - 總經：FRED。
   - 前瞻報酬的股價與交易日曆：FinMind，決策 58、66。
2. **第一段凍結**：`build_freeze.py --verify --stage1` 結果「第一段凍結紀錄一致（cases-v1，cases_digest 98af84030d45）」。
   - 第一段是案例、資料、工具程式與評分規則，也就是正式結果的依據。
   - 第二段只有 `agents/research_graph.py` 在 12/12 凍結結束後改過（決策 68），不影響正式結果。
3. **前瞻不回填**：3 份前瞻快照與 3 份研究紀錄自凍結當晚之後沒有改過。前瞻報酬以 D 的 `evaluation/v12-forward-final.csv` 為準：
   - B 只讀 `prices-20261211.csv` 與 `trading-calendar-20261211.csv`，獨立重算 27 格，27／27 相同。
   - 論文表 5-7、5-8 的 27 格，和這份檔換成百分比後全部相同。
4. **交接包**：`handoff/data-manifest.json` 列在 git 裡的 90 個檔，在 `85c8063` 重新計算雜湊：
   - 原本是 89／90，不符的是 `scripts/build_freeze.py`（第二節）。
   - 更新這一筆之後是 90／90。
   - 另外 27 項不在 git（原始回應、年報 PDF 等），雜湊照交接包記載。
5. **已發布報告**：3 份 PDF 的雜湊和 A 的驗收紀錄（`design/final-web-pdf-acceptance.md`）、決策 53 一致。
6. **沒有金鑰**：第三節的檔案和 `85c8063` 整個 repo 都搜過，沒有金鑰（第六節）。
7. **論文第三版**：B 負責的部分都和資料一致：
   - 表 5-7、5-8 的 27 格，和 `evaluation/v12-forward-final.csv` 相同。
   - 第三章第二節（250 個數值、25 個公告時間、17:30、可得時間規則）、第五章第五節（242.0、15.91、241.0、15.84、美元 400 億、新台幣 7,065.6 億）、第五章第六節（1,496 token、除息每股 7.0 元）、第四章第七節（快照產生時間）、第六章第二節陸（105 次請求）的數字，都和 B 的檔案一致。
   - 只有兩個外觀上的小地方，見第二節第 4、5 列。

## 二、這次核對發現並已處理的問題

| # | 問題 | 怎麼發現 | 處理 |
|---|---|---|---|
| 1 | 決策 68 替 `scripts/build_freeze.py` 加了 `--stage1`，但交接清單裡它的雜湊沒更新；照 `data-reproduction.md` 命令 A 核對會得到「檔案 90 不符 1」 | 在 `85c8063` 跑命令 A | 交接包 v1.4 更新這一筆（32,181 → 32,892 bytes，sha256 `16bfc58ce4ab…`），命令 A 回到「檔案 90 不符 0」。決策 68 寫「交接包的 90 個檔不含這兩個程式」指的是 `research_graph.py`、`obs_trace.py`，沒有提到 `build_freeze.py`，所以漏了 |
| 2 | 凍結結束後，`data-reproduction.md` 步驟 1 的 `build_freeze.py --verify` 會回報失敗（結束碼 1，列出 `agents/research_graph.py`） | 在 `85c8063` 執行 | 步驟 1 改成 `--verify --stage1`，預期結果改成「第一段凍結紀錄一致」；`v12-data-manifest.md` 第七節回滾同步修改 |
| 3 | 最終事實表 F-33、前瞻資料稽核第五節寫第 3 批 20 日報酬記 NA；稽核第七節寫 FinMind 原始回應「待組長決定」 | 對照決策 65、66 | 已由決策 65、66 取代。兩份在凍結的資料夾，照規則不修改；新說法寫在 `v12-source-qa.md` 第四節 |
| 4 | 論文第三版表 5-8 的負號不一致：1 日、5 日用一般減號（-5.34%），20 日用全形減號（−14.10%）。數字都對 | 對照第三版 | 外觀問題，轉告 C 決定；B 不改論文 |
| 5 | 論文第三版附錄四「第五章第六節」列了最終事實表 F-23～F-35，其中 F-33（第 3 批 20 日記 NA）已被決策 66、67 取代；同一列也列了決策 66、67 與 `v12-forward-final.csv`，所以讀者查得到正確數字 | 對照第三版 | 不影響結論，轉告 C 決定；B 不改論文 |

## 三、提交資料雜湊清單

計算方式和交接包、凍結紀錄相同：
- `data/forward/*.json`、PDF、docx 用原始位元組。
- 其他文字檔先把 CRLF 換成 LF 再算 sha256，所以 Windows 和 Mac 算出來會一樣。

共 72 個檔，分 8 組。論文那兩個檔是 main 上 12/12 的版本，列在這裡是讓 B 的資料和論文版本對得上；**最終繳交的是論文第三版**（不在 git，雜湊見第五節），用詞略有不同，但 B 負責的資料、數字、章節與表號和這兩個檔相同。

### 規範、30 案快照與事實清冊

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `data-contract.md` | CRLF→LF | `361481814adfbe833752499dca310c41249fc083277ae66a06cf7945a1337e19` |
| `data/v12-finance-fact-sheet.md` | CRLF→LF | `5d6fd0d13d7f5e0439be74b3f36b7fc1df3e4274a3008e165df1615b85a168f5` |
| `data/financial-snapshots.json` | CRLF→LF | `c7ef3c9826d92243b61ad94cd86441b88fd6a238a6653d7337530dfabd2978cc` |
| `data/source-manifest.json` | CRLF→LF | `e39784c065cfbb1793af9eaa4c429b1718d1e590d8c5d8be8ce7375e1ca2ab9f` |
| `data/v12-frozen-manifest.json` | CRLF→LF | `e1cf4b66af5d336613b82bd227060bf709edb17967f011d9d3bfbd63fd6c1b20` |
| `data/v12-peer-snapshot.json` | CRLF→LF | `fc33742a47c29d47e8884cd5afc892fe4d6e3d454fc14090a3e7bd24d5303fca` |
| `data/v12-mops-reconciliation.csv` | CRLF→LF | `767f666e8d9b83e4f3ad88d24f177cf3bccd73bb062d45eb5b13218650c441e1` |
| `data/price-history-twse-check.json` | CRLF→LF | `eb5df81628591a560f3d1800e2df32e3a290406f7ad81db00b6d36ff7e94776f` |
| `data/manual/announce_times.csv` | CRLF→LF | `5a601ffc382f59041085e9fdf0633ad998d78c077e832ef35d8a213b95dd1b2f` |
| `data/manual/balance_overrides.csv` | CRLF→LF | `43dbeaf82831c898b2bd2852e88d1b5145f6e5cb6a0fe085c68177b17fc11690` |
| `data/manual/macro.csv` | CRLF→LF | `f89367150a991b6e6961d9195acbf8857d31b0bd518173eb6f37c8a424ecd361` |
| `data/manual/mops_control.csv` | CRLF→LF | `bee5773e26c33ec6f5acc900c694a8a0eb24298259b7ddf45bca1882a28641fe` |
| `source-register.csv` | CRLF→LF | `7b70f6be739677390b92b3e1b8ee50fd6adbc2cb5960f71272ca5ba510e62dc1` |
| `graph-reviewed.csv` | CRLF→LF | `f748c03169aec4c54927956aee44815dbe1121276f6f4707d9f53ee7c30f47a0` |
| `graph-source-register.csv` | CRLF→LF | `d08ce3e0a1b309e118856672802b398985b9cabecd241c2bee3e78eaec961acb` |
| `data/v12-final-facts.md` | CRLF→LF | `b4b964a2d118b0135a546d7caed8cfd6e285169d1b0ec83c76a1545a6d5dc6ab` |

### 前瞻快照與人工輸入

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `data/forward/financial-snapshots-2026-10-30.json` | 原始位元組 | `3ec3d8a09028d6f8d58bab6e71b613902572a23cee888f25d6b4b731552e5cca` |
| `data/forward/financial-snapshots-2026-11-06.json` | 原始位元組 | `f8bedf9f5c7e2af1b2607071d412342d8cd7c14d40fa53a297c4ed7b386a22fc` |
| `data/forward/financial-snapshots-2026-11-13.json` | 原始位元組 | `64d5032e8bc473d45bad732ee36cd6d6a276041aa2b7088bdcdd4c5cc860c3ac` |
| `data/manual/forward/announce-2026-10-30.csv` | CRLF→LF | `fe944d4b2171bdb5b26ddc2b00bf70819b0fc1854923847afa999ebd6b90743d` |
| `data/manual/forward/announce-2026-11-06.csv` | CRLF→LF | `8a9fe4b0fecf4999243e09d64d9236971a717a31a9f6e9c7f9c48139c39a820a` |
| `data/manual/forward/announce-2026-11-13.csv` | CRLF→LF | `f0aa84e84e4a1520a56835d5e6106534d16a46f028471e52ffc369d1f06d1fad` |
| `data/manual/forward/evidence-2026-10-30.csv` | CRLF→LF | `fe65e491a97b376b1510c5058715b1ca1be4ead9926f8832ac13253c9ac9f742` |
| `data/manual/forward/evidence-2026-11-06.csv` | CRLF→LF | `fe65e491a97b376b1510c5058715b1ca1be4ead9926f8832ac13253c9ac9f742` |
| `data/manual/forward/evidence-2026-11-13.csv` | CRLF→LF | `3f7492b8c9b4f8d9c70ab77fb94360f81934956b4c1aac7d9ad02c4af453f929` |
| `data/manual/forward/macro-2026-10-30.csv` | CRLF→LF | `d00ecb23cf8367b805186a4d2118bcbe46a70c794dd5dd489efd200083d99578` |
| `data/manual/forward/macro-2026-11-06.csv` | CRLF→LF | `e3fe2b3407aeea3902366b84c0cc9642fc6e899b7cad037ca0dd4e6ed39457b6` |
| `data/manual/forward/macro-2026-11-13.csv` | CRLF→LF | `c5bdfc3b699107aeebcfbafcdcc5bbc8fd6b611ecbc1efafb03f48bd47ada330` |
| `data/manual/forward/mops-control-2026-10-30.csv` | CRLF→LF | `7106fd9066da72e6ae3011ce47676e4714429a4a5bdf6e934e87ccab5210c1d2` |
| `data/manual/forward/mops-control-2026-11-06.csv` | CRLF→LF | `86126c987b8c17213e84789fc394207cc1b4112509793dd32a09c7dd43769a67` |
| `data/manual/forward/mops-control-2026-11-13.csv` | CRLF→LF | `1f454434777aeef9721889ff638774ae67cfc6044a523fcacb8a71e3c7fedb2d` |

### 前瞻研究紀錄、清單與稽核

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `research/forward-batch-1-reports.json` | CRLF→LF | `df932724604870779186204d9a2609aab4af2bb36665aa6f81e08d204a0fc002` |
| `research/forward-batch-1-sources.json` | CRLF→LF | `47a5e6edea2762d31e32d32ab4eae58510294469500d3ae19ba682d1a5bddb45` |
| `research/forward-batch-1.json` | CRLF→LF | `8983b195a986005d866cdafc2bce968aa605e9d6fc8a199c3879774c90fa8a8f` |
| `research/forward-batch-2-reports.json` | CRLF→LF | `42ba0eb15547e6f389304bf955655758b0fed76c6a82a0e93df7069c16a12732` |
| `research/forward-batch-2-sources.json` | CRLF→LF | `9c275906c88f496f419447e46a79c6c76111a0e1132b1d5776e9461be395aa8e` |
| `research/forward-batch-2.json` | CRLF→LF | `08e1c5d0e5e5a5bc1ca5dd5cf4383cf4f990132110061303295f5b090cbdbecd` |
| `research/forward-batch-3-obs-trace.json` | CRLF→LF | `286093b907996e375785dbabb777e0fedeb7f1e256934f07fc3dfd0023ebf60c` |
| `research/forward-batch-3-reports.json` | CRLF→LF | `6e2ccc96de82b4449fbb0fca8588e962ce85f80b1f59de28a68928bcfe590d85` |
| `research/forward-batch-3-sources.json` | CRLF→LF | `0edd874b51fdf4cff24327b7a99f00ec172c4f4486405d4a6f34c0691d2d9679` |
| `research/forward-batch-3.json` | CRLF→LF | `82af71313c96600bd547d3d288cf5296bb2348d3667c55d13ce8ce2894546766` |
| `research/forward-manifest-9.json` | CRLF→LF | `43bc3b1bd42ffb932eb6f06fe958db693615bdeaebeb01c1feca00c588c49b70` |
| `evaluation/v12-forward-manifest.csv` | CRLF→LF | `b56ec758ee92cd45bd83f698576cd10e13acc2bd7af2e88f41b97f1991b227b4` |
| `research/forward-batch-3-audit.md` | CRLF→LF | `e07d8084f0daba8ee385b3f6bb7731f41c0d44820748a097dca05e985c35bb97` |
| `research/forward-data-audit-final.md` | CRLF→LF | `8e78be78a3c14ae8c0211604891fc4fcb713c3aadafd58b4ca669db4672097f1` |

### 前瞻報酬（股價、交易日曆、D 的報酬）

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `evaluation/forward/prices-20261204.csv` | CRLF→LF | `0cdc2540620c050b8ff7383568f1958efc9546f2752ea40debdaa389195f77f0` |
| `evaluation/forward/trading-calendar-20261204.csv` | CRLF→LF | `abb8291a67520b0c7ab8804393d50e96d823cbcd2056442372ad47fc8b8c62cf` |
| `evaluation/forward/fetch-20261204.json` | CRLF→LF | `12600597196012bd2256a6fcb98e03a6f0efd653de8f16c5d58f6d2d4e1d2756` |
| `evaluation/forward/prices-20261211.csv` | CRLF→LF | `dcccdd1e18ee76d8c09aad96eba7d6b88af79c5d0fc2f89f12b39b3e81b1851f` |
| `evaluation/forward/trading-calendar-20261211.csv` | CRLF→LF | `9efeca3bb522bc7df3c8a654bd3b0065979b9d70d780145f135c2fe90d32a59d` |
| `evaluation/forward/fetch-20261211.json` | CRLF→LF | `00fb62bd5bdf436911959c6bb6162d86adc32f1a955ce15a182cd632bc3d8fe5` |
| `evaluation/forward/signals-9.json` | CRLF→LF | `871a27232fd1ef8a358ad872a778a4f015f6db3de7e828fa7c21eeef057a6a27` |
| `evaluation/forward/actions.json` | CRLF→LF | `d94fdf6e04f81f33cdc73baf87fe39dd5d3fa28b074be61bc7eea12d406a99db` |
| `evaluation/v12-forward-returns-20261204.csv` | CRLF→LF | `fa381883c481cdf668f9ee6a0bb50572d0a09ed5299bebbaea988414d85cb7d8` |
| `evaluation/v12-forward-final.csv` | CRLF→LF | `764efec6e8247a8563ff6dc95dfd845e3a5cfe0bccfbd02cc2467512585ad871` |
| `evaluation/v12-forward-final-summary.json` | CRLF→LF | `790a6b38b478fb3d228c8c4733490e5c6cde14417f11e21185865ab5862f5b2a` |

### 展示用三個開發集案例

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `agent/calib-v2-rules-check-1115-dual.json` | CRLF→LF | `87ad8e9a721170a37b013ec2822f42a26460940b1d40d86e68207f8f655e4a76` |
| `agent/calib-v2-task-rehearsal-1114-dual.json` | CRLF→LF | `79dbf04e0447ef7c0dadff844ebb3f935190c85d6e3d804a69a92962303a5e92` |
| `evaluation/dev-cases.json` | CRLF→LF | `491a32847e4dfb98333b6904a333c05832d2827bae98372a006588705dc87427` |
| `fixtures/dev/case_fixtures.json` | CRLF→LF | `0576565a27030be0591f88710454806738ddee0d8553fb01d0eda75b35878280` |

### 已發布報告 PDF

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `deliverables/final-pdfs/2317-v2-rv-2ed6652e-6153-423a-87d0-c0669a2d1307.pdf` | 原始位元組 | `78194ccbac0ec9da4ee33b5b2b9fd953e3e6b8f572abd4c2329576e783cba812` |
| `deliverables/final-pdfs/2330-v2-rv-db6b0e1b-9262-45a4-a40e-36eb8fff453f.pdf` | 原始位元組 | `6376cd32d772923a95c4093581cfeecaaeca0a8faf7770f1a372501f0de3b7e8` |
| `deliverables/final-pdfs/2454-v1-rv-7a55db06-bce5-4df4-b36d-3a86ae3474ee.pdf` | 原始位元組 | `2e3e67281cdc6f5f7fc91b2e5ee1aeb60715b80ef0993d775549eb9c0991d97e` |

### 交接、稽核與 B 的評分

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `handoff/data-manifest.json` | CRLF→LF | `acb3e35416bc5a2df52b2157a074195af01d14d2602a4b0908961be70bb83d61` |
| `handoff/data-reproduction.md` | CRLF→LF | `23d0ef32867b36933c3174cc48bd82336eb42dbcb96ac7f21e18f7a459fb998a` |
| `handoff/v12-data-manifest.md` | CRLF→LF | `5e2c96a08e19f62d673f4fd8ca88c4f38c1a939453dba1e1a8469a2aca8d31e8` |
| `evaluation/source-audit-final.md` | CRLF→LF | `f5038fd0405281d6f60d2f7b2361205d044e44df89c3bf665de2947504bf3c06` |
| `evaluation/metric-audit.md` | CRLF→LF | `6d0c78d5a08197182a2ba6b3e0056fe6ecaddbcb97eb984dd0e5872a78fa4d5a` |
| `evaluation/formal/scoring-v2/scores-B.txt` | CRLF→LF | `1be2c32a4e368914923d91cb7d682339cfcc65d32f0c1cb61e013289fe5c059b` |
| `evaluation/formal/scoring-v2/scores-B-fp.txt` | CRLF→LF | `1322f99ad6c21880c7befc03fa6a32a6c8e230eb56a4d41cdd19bd384cb35a07` |

### 論文（main 上的文字版與 Word 檔，供對照）

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `docs/v12-thesis-draft.md` | CRLF→LF | `69a16c7b33e11b57771ce91cd6d632a2cba233010bd15704390bb6474106638e` |
| `report/thesis-content-v1.docx` | 原始位元組 | `b1de5672f5b49749e63623d328a77bbab5a9e41f36a80ebfd4072bae4e13534b` |

### W14 新增的文件（本 PR）

| 檔案 | 計算方式 | sha256 |
|---|---|---|
| `handoff/v12-source-qa.md` | CRLF→LF | `eac2b09f338da90f87b7d87b4f1e96e517693c4764635a80b157fe689ad99d6f` |

本檔（`handoff/source-signoff.md`）不能列自己的雜湊，合併後以 git commit 為準。

## 四、怎麼重算

**整份清單一次核對**：在 fintech-agent 資料夾貼上這一行，它會讀本檔第三節的每一列重算：

```
.venv\Scripts\python -c "import re,hashlib;t=open('handoff/source-signoff.md',encoding='utf-8').read();r=re.findall(r'\| \x60([^\x60]+)\x60 \| [^|]+ \| \x60([0-9a-f]{64})\x60 \|',t);raw=lambda f:(f.startswith('data/forward/') and f.endswith('.json')) or f.lower().endswith(('.pdf','.docx','.png'));h=lambda f:hashlib.sha256(open(f,'rb').read() if raw(f) else open(f,'rb').read().replace(b'\r\n',b'\n')).hexdigest();bad=[f for f,x in r if h(f)!=x];print(len(r),'rows, bad:',bad)"
```

應該印出 `73 rows, bad: []`（第三節 72 個加上本 PR 的 1 個）。

**其他整包檢查**：

```
.venv\Scripts\python scripts\build_freeze.py --verify --stage1
.venv\Scripts\python scripts\check_sources.py
.venv\Scripts\python scripts\check_cases.py
.venv\Scripts\python scripts\verify_fact_sheet.py
.venv\Scripts\python scripts\formal_metrics.py --check
```

預期結果依序是：
- 第一段凍結紀錄一致
- 錯誤：0
- 開發 10、保留 20、關係 2，錯誤 0
- 全部數字與 fact sheet 一致
- 一致

交接包 90 個檔用 `handoff/data-reproduction.md` 第三節的命令 A，預期「檔案 90 不符 0」。

**在組長的最終版本上**：組長定了 `release_commit.txt` 之後，切到那個 commit 再跑上面的清單核對。如果有檔案不符：
- 是組長端的正常更新（例如論文）：記在組長的簽收紀錄。
- 是資料檔：先停下來，回報 B 和組長。

## 五、不在 git 裡的資料

| 資料 | 放在哪 | 雜湊記在哪 | 為什麼不在 git |
|---|---|---|---|
| 30 案的 FinMind 原始回應（27 個） | 組長電腦與 B 電腦的 `data/raw/`（`.gitignore` 排除）；12/03 B 電腦有 22 個、另 5 個在組長端，核對 5／5 相符 | `handoff/data-manifest.json` 的 `raw_files` | FinMind 原始回應不轉散布 |
| 前瞻報酬的 FinMind 原始回應（8 個：12/04、12/11 各 4 個） | 組長電腦 | `evaluation/forward/fetch-20261204.json`、`fetch-20261211.json` | 同上（決策 65、66） |
| 5 份 114 年度年報 PDF（2454、2379、3034、2317、2330） | B 電腦的本機下載資料夾 | `data/v12-capacity-and-graph-audit.md` 第二節 | 授權只允許引用原句，不轉存全文 |
| 論文第三版 Word 檔（最終繳交版） | 組上傳閱的檔案；B 12/18 收到 | `6328a3f6608c5aa3633c326f90f93608fa4791f64f110520ea03b493ba2e70d2` | 由組長端排版，不是 B 的檔 |
| 報告版本庫與 job 資料庫備份 | 組長電腦 `tmp/backups/` ＋ iCloud Drive 副本 | `handoff/backup-restore-log.md` | 內含報告全文與執行紀錄，不進 git |

## 六、備份清單與金鑰檢查

| 備份什麼 | 怎麼備份 | 誰 | 最近一次 |
|---|---|---|---|
| repo（程式、快照、紀錄、文件） | GitHub `kk1030-bit/fintech-agent` 的 main，每人本機一份 clone | 全組 | 本清單對應 `85c8063` |
| 已發布報告、PDF、job 資料庫 | `scripts/backup_reports.py export`，另存 iCloud Drive | 組長 | 12/02 15:16（5 份報告、5 份 PDF、14 個 job 資料庫），還原核對 19 項通過；之後沒有新發布 |
| 年報 PDF | B 電腦本機，雜湊見第五節 | B | 12/03 重新核對 5／5 |
| 原始回應 | `data/raw/`、組長電腦 | 組長、B | 12/03（30 案）、12/11（前瞻） |

**沒有金鑰的檢查**（2026-12-18，main `85c8063`）：

- **檢查方式**：搜尋常見的金鑰格式，包括：
  - JWT、Google API key、`sk-` 開頭的字串
  - `FINMIND_TOKEN`、`SUPABASE_*KEY`、`GEMINI_API_KEY`、`REPORT_DB_URL`、`ADMIN_TOKEN` 後面接長字串
  - 帶密碼的資料庫連線字串
- **結果**：
  - 第三節 72 個檔加上本 PR 的文件：0 筆。
  - 整個 repo：0 筆（`<密碼>` 這類佔位字不算）。
  - `.env` 沒有進 git；`fetch-20261204.json`、`fetch-20261211.json` 裡沒有 token。
- **已知、組長決定不處理的兩件事**：
  - git **歷史**裡有一個 FinMind 免費 token（決策 61）。
  - 12/06～12/10 那 4 份公開股價的原始回應也還在歷史裡（決策 65）。

  用 GitHub 或 clone 備份會帶著歷史。只給評審看檔案時，用最終版本的檔案就不含這兩樣。

## 七、簽核

| 角色 | 姓名 | 日期 | 內容 |
|---|---|---|---|
| B（產出） | 黃意棠 | 2026-12-18 | 第一～六節；`v12-source-qa.md` v2.0；交接包 v1.4 |
| D（檢查財務與證據） |  |  |  |
| 組長（合併） |  |  |  |

## 變更紀錄

| 日期 | 版本 | 內容 |
|---|---|---|
| 2026-12-08 | v1.0 | 初版（只在 B 本機，未送出） |
| 2026-12-18 | v2.0 | 重寫：對應 main `85c8063`；雜湊清單擴充為 72 個檔，加入 12/11 股價與交易日曆、D 的前瞻最終檔、展示用三個開發集案例、已發布 PDF、論文定稿；記錄並處理決策 68 造成的交接包 89／90；不在 git 的資料改依決策 65、66；備份與金鑰檢查更新 |
| 2026-12-18 | v2.1 | 對照論文第三版：第一節加第 7 點（第三版與 B 的資料一致）；第二節加第 4、5 列（第三版兩個外觀小地方）；第五節加第三版 Word 檔的雜湊；`v12-source-qa.md` 升 v2.1，雜湊同步更新 |
