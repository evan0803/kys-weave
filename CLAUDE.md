# 遠東經緯島（kys-weave）｜給 Claude Code 的工作指引

版本 2026-11-29（硬性規則加第 8 條：收工時提交並推送 docs/ 與 CLAUDE.md；備份：`.claude/backups/CLAUDE.md.bak-20261129`）。
本檔只列每次都要遵守的規則。與 HANDOFF 衝突時，以 HANDOFF 第 3 節日期較新的決策為準（該節不依日期排序，要整節比對日期），並告知使用者。

## 開工步驟（專案進度存在檔案裡，不在對話裡）
使用者說「接續經緯島專案」或開新對話時，照下列順序讀，**讀完先回報現況再動手**：
1. Notion「經緯島 同步看板」（https://app.notion.com/p/419f7c219f8c81619ca2eadc39378605）：用 Notion 工具讀整頁，找第二～四段中行尾沒有「✅ 已併入」的行（Evan 在公司用 Chat 記的進度）。回報現況時一併列出。
   - 主控對話：把這些行整理進 `docs/PROJECT.md`（決議另寫進 HANDOFF 第 3 節），再在該行尾加「✅ 已併入 MM-DD」；已併入的行超過 10 行就移到「封存」段。
   - 整理時若看到真實廠商名稱、真實金額、個資或部門規則原文：**不抄進 `docs/`**（公開儲存庫，見硬性規則 2），在 PROJECT.md 只寫概述（例：「財務對 C 廠付款條件有意見」），並提醒 Evan 該行含真實資料、請他決定要不要從看板移除。
   - 工作線對話：只讀、不改看板；跟本線有關的新行在回報時提出，請主控併入。
   - 讀不到 Notion（工具不在或報錯）：明說讀不到，照常讀下面的檔案，不要假裝讀過。
2. `docs/PROJECT.md`：整份（進度看板：三條線狀態、進行中項目、待 Evan 決定）
3. `docs/HANDOFF.md` 第 3 節：決策表。用 Grep 找「## 3.」與「## 4.」的行號，讀兩者之間。**該節不是依日期排序**，要整節看完；同一天可能有好幾列，都要看
4. 三份工作日誌：`docs/streams/web.md`、`docs/streams/knowledge.md`、`docs/streams/design.md`，各讀**最新日期的全部段落**（同一天常有好幾個「### 2026-MM-DD（…）」段落，從該日期第一段讀到檔尾）
5. 向使用者回報（10 行內）：進行中的項目、卡住的地方、等他決定的事
- **你是哪一種對話**：使用者說你是主控，或叫你「統籌三條線」，你才是主控；否則一律視為工作線。
- **主控對話**負責改 `docs/PROJECT.md`、`docs/HANDOFF.md`；工作線只寫自己的工作日誌，要改看板或 HANDOFF 就請主控抄寫。
- 三條工作線與工作日誌的對應：A 線（網頁與程式）→ `docs/streams/web.md`；B 線（知識庫）→ `docs/streams/knowledge.md`；C 線（設計美工排版）→ `docs/streams/design.md`。
- **工作線對話太長時**：開一個新的工作線對話，交代「你是 A 線（網頁與程式），讀 `docs/PROJECT.md` 第 2～4 節與 `docs/streams/web.md`，接著做」（B、C 線照上面的對應換檔名）即可，不用重講背景。
- 每次決策或進度變動，當下就寫進上述檔案；對話被壓縮或關掉都不影響接續。

## 專案一句話
FENC 高潛人才班第五組「KYS 採購交易風險管控」的跨部門會診平台原型。六個部門（採購、財務、會計、國際事務、稽核、聯稽）各是一座浮空島，案件送進中央「經緯廣場」後，六部門同步各自依規則提出意見，供採購處參考。

## 三個版本（提到畫面時先確認是哪一版）
| 版本 | 位置 | 原始碼 | 怎麼更新 |
|---|---|---|---|
| 展示版 | https://evan0803.github.io/kys-weave/ （公開） | `index.html` | 推送到 `main` |
| 實測版 | https://claude.ai/artifact/W4St2o7bT4np1AUH1FnG2r （私人） | `tools/live/live.template.html` | `python tools/live/build_live.py` → 用 Artifact 工具發布 `out/live/kys-live.html`（帶上述網址，不要另開新成品） |
| 設計稿 | https://claude.ai/artifact/1KUts5rA63kzVDomaGbnTA （私人） | 成品本身 | 先讀成品再改 |

## 燈號定義（2026-11-09 定案，三個版本一致；HANDOFF 中 10/29 的舊定義已作廢）
各部門**只提意見**，是否採納、何時送出由**採購處決定**。
- 綠＝無意見
- 黃＝建議討論，或有資訊需要補充
- 紅＝強烈建議（事項較嚴重）
畫面文字與給 AI 的指示都不寫「禁止」「退回」「不得」「暫不送」，改用「建議」「請確認」「可考慮」。（給 AI 的指示中，為了告訴它「不要寫這些詞」而引用，不算違反。）

## 使用者與溝通
- 使用者是 Evan，採購處代表，**不是專案主導人**。對小組的提案一律以「供小組討論」包裝。
- 非工程背景：git、儲存庫、prompt 等詞第一次出現時用白話解釋。
- 回覆用臺灣繁體中文，先給結論再給理由；避免翻譯腔與中國用語（品質、影片、軟體、資訊、網路……）。
- 數字一讀就懂、日期寫完整年份；第三方資訊註明來源。
- 畫面偏好圖示化、生活化；較大的畫面改動先做設計稿，確認後再改實測版。
- Evan 在公司只能用 claude.ai 網頁與 Chat 專案，兩邊靠 Notion「經緯島 同步看板」交換進度（網址見開工步驟第 1 點）。燈號、網址、決策、三線進度有變動時，主控對話在收工前更新看板的「一、目前狀況」並改「更新」日期；不用再產出摘要檔讓他貼。

## 硬性規則
1. **預設不提交、不推送。** 使用者說「提交並推送」才做 git commit／push。實測版發布到 claude.ai 不受此限。唯一例外見第 8 條。
2. **這是公開儲存庫**（GitHub Pages 需要）。只能放虛構個案與示範條目。真實廠商、金額、查核報告、部門原始交件檔一律放 `data/`；含部門規則原文的產出放 `out/`。兩者都已 gitignore，絕不 commit。
3. 不得在網頁或程式中放任何 API 金鑰。實測版的 AI 走 claude.ai 成品內建功能（用開頁者自己的帳號）；正式的 AI 會診要在公司核准平台另外執行。
4. 實測版與測試檔**只放虛構資料**。
5. 各部門交的規則**原文不改**，只能補欄位（觸發標籤、檢核時點）。我方代擬或補充的條目，「來源」欄必須標明。
6. 展示版是單一檔案 `index.html`（Three.js 0.147.0 由 jsDelivr 載入、圖片以 base64 內嵌），改完要能直接用瀏覽器開啟。其中有一行（目前是第 320 行）是約 35 萬字的圖片資料：**不要整檔讀取**，用 Grep 定位後以 offset／limit 讀區段；多處修改用 Python 腳本做精確取代。
7. 決策有變動時，寫進 `docs/HANDOFF.md` 第 3 節（加日期）。
8. **收工時只把 `docs/` 與 `CLAUDE.md` 提交並推送**，不必等使用者說「提交並推送」；其他檔案（程式、`index.html`、`tools/` 等）仍照第 1 條。只有主控對話做這件事，工作線不做。推送前：
   - 用 `git add docs/ CLAUDE.md` 只加這兩處，`git status` 確認暫存區沒有其他檔案。
   - 檢查這兩處沒有真實廠商、金額、個資、規則原文、組員中文本名，也沒有使用者本機路徑（例如 `D:\`、`C:\Users\`）。有就先改掉或停下來問使用者。

## 常用指令（Windows 用 `python`，不是 `python3`）
- 展示版測試：`npm install` → `npm test`（截圖在 `out/`，主控台錯誤會印出）。Playwright 未列在 package.json，缺少時先 `npm install --no-save playwright`，再 `npx playwright install chromium`
- 知識層確認稿：部門原始檔放進 `data/`（檔名見 HANDOFF 第 6 節）→ `npm run knowledge`，Excel 輸出到 `out/`
- 實測版：`python tools/knowledge/export_rules.py` → `python tools/live/build_live.py` → `node tools/test/live_smoke.js`（假的 AI 回覆跑完整流程）→ 發布
- 簡報離線版：`python tools/build_offline.py` → `node tools/test/offline_smoke.js`，輸出 `out/offline/遠東經緯島_離線版.html`
- 測試案例 Excel 在 `out/test-cases/`（冰水主機、國內備品）；不存在時 `build_live.py` 會失敗，需先請使用者提供或重做

## 發布展示版
推到 `main` 後 1～2 分鐘，公開網址自動更新。commit 訊息用繁體中文，說明改了什麼。
