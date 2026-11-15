// 實測版冒煙測試（2026-11-15 部門入口版，規格 docs/design/03_部門入口與回覆規格.md v0.3）。
// 以假的 claude.sample 跑完整流程，主情境＝採購處入口＋冰水主機範例；另跑財務處、聯稽入口（示意，只驗流程走得通）。
// 驗證：島嶼入口與備援清單、階段讀 flows 且不含履約後、決定點挑規則（目前和之後都算）、提案方不出燈號改自我檢查、
// 輕量回覆（只有黃紅燈）、會診單多回覆欄、瀏覽器草稿、換階段要重新會診、挑到 0 條不呼叫 AI、手機 375px。印出各項檢查結果。
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file://" + path.resolve(__dirname, "../../out/live/kys-live.html");
  const shot = n => path.resolve(__dirname, "../../out", n);
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 1400 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", m => m.type() === "error" && errors.push(m.text()));
  await page.addInitScript(() => {
    const prompts = []; window.__prompts = prompts; window.__failDepts = false;
    const S = (rule, what, evidence, when = "決標前", owner = "採購現在行動") => ({ rule, what, to: "C 廠", when, owner, fact: what.slice(0, 12), evidence });
    const fn = async () => ({ text: "" });
    fn.json = async (p) => {
      prompts.push(p);
      await new Promise(r => setTimeout(r, 30));
      if (p.includes("案件整理助理")) {
        return { title: "機房冰水主機擴充", item: "550RT × 2", budget: "NT$18,300,000", budget_ntd: 18300000, stage: "6 報價分析", evaluation: "CAPEX 20%／OPEX 80%",
          vendors: [{ name: "甲", role: "總代理", price: "NT$2,070 萬", price_ntd: 20700000, items: [{ k: "預算", v: "超出 13%", level: "caution" }, { k: "付款", v: "驗收後 100%", level: "normal" }] },
                    { name: "B 廠", role: "原廠分公司", price: "NT$1,978 萬", price_ntd: 19780000, items: [{ k: "幣別", v: "日圓", level: "caution" }] },
                    { name: "C 廠", role: "貿易商", price: "NT$1,650 萬", price_ntd: 16502500, items: [{ k: "往來", v: "首次・個人帳戶", level: "risk" }] }],
          tags: [{ tag: "首次交易", evidence: "5 廠商資料 第7列" }, { tag: "預付款", evidence: "6 交易與付款條件 第7列" }, { tag: "外幣計價", evidence: "2 報價明細 第11列" },
                 { tag: "進口", evidence: "" }, { tag: "不存在的標籤", evidence: "第1列" }], flags: ["C 廠收款帳戶為個人帳戶"] };
      }
      if (p.includes("送案前自我檢查助理")) {
        if (window.__failDepts) throw { code: "upstream_error" };
        const ids = [...p.matchAll(/^([A-Z]+-[\w-]+)｜/gm)].map(m => m[1]);
        // 五種輪流：有疑點（有出處）、有疑點但沒出處（程式應降為資料未附）、資料未附、符合、不適用；最後一項故意不回（應算資料未附）
        return { items: ids.slice(0, -1).map((id, i) => [{ id, verdict: "有疑點", reason: "加權係數尚未核定", evidence: "1 案件摘要 第11列" }, { id, verdict: "有疑點", reason: "看起來怪怪的", evidence: "" },
          { id, verdict: "資料未附", reason: "檔案沒寫", evidence: "" }, { id, verdict: "符合", reason: "已有計算", evidence: "4 TCO 第3列" }, { id, verdict: "不適用", reason: "設備案無工數", evidence: "" }][i % 5]) };
      }
      const who = (p.match(/你代表遠東集團「(.+?)」/) || [])[1];
      if (window.__failDepts) throw { code: "upstream_error" };
      if (who === "稽核／聯稽") return { light: "紅", conclusion: "建議先確認 C 廠資格與帳戶", evidence: "5 廠商資料 第7列", rules: ["S-04", "U-33", "U-23"], suggestions: [
        S("S-01", "請 C 廠提供近三年財報與同類實績", "5 廠商資料 第7列：2024 年設立"),
        S("S-04", "請 A 廠、C 廠說明報價單格式相似的原因", "5 廠商資料 第7列：報價單格式與甲廠相似"),
        S("U-33", "請 C 廠改用公司帳戶收款", "5 廠商資料 第7列：個人帳戶"),
        S("U-23", "驗收後抽查付款紀錄", "6 交易與付款條件", "付款前"),
        S(null, "AI 自擬：請 C 廠到廠簡報", "5 廠商資料") ] };
      if (who === "財務處") return { light: "黃", conclusion: "B 廠日圓付款", evidence: "2 報價明細", rules: ["F-04"], suggestions: [
        S("F-04", "B 廠下單時一併預購遠期日圓", "2 報價明細 第11列：JPY", "議價中"), S("F-02", "沒有證據的建議", ""), S(null, "請注意匯率風險", "2 報價明細") ] };
      if (who === "採購處") return { light: "紅", conclusion: "加權係數尚未核定", evidence: "1 案件摘要 第11列", rules: ["P-V-1"], suggestions: [
        S("P-V-1", "決標前先完成加權係數核定", "1 案件摘要 第11列：尚未核定"), S(null, "AI 自擬：議價紀錄附上比價表", "4 TCO")] };
      if (who === "國際事務處") return { light: "黃", conclusion: "丙廠原產地中國大陸", evidence: "3 規格比較 第9列", rules: ["T-05"], suggestions: [
        S("T-05", "確認 C 廠的原產地與稅則號列", "3 規格比較 第9列：中國大陸", "詢價前", "轉請其他部門處理") ] };
      return { light: "綠", conclusion: "無意見", suggestions: [], evidence: "", rules: [] };
    };
    window.claude = { use: async (n) => n === "sample" ? fn : n === "downloads" ? { save: async () => {} } : null };
  });
  const consultDone = () => page.waitForFunction(() => !state.running && opUnits().every(u => state.results[u.key]), null, { timeout: 20000 });
  const deptPrompts = () => page.evaluate(() => window.__prompts.filter(p => p.includes("你代表遠東集團")));
  const resetPrompts = () => page.evaluate(() => { window.__prompts.length = 0; });
  await page.goto(file);
  const R = {};

  // ---- 1. 送件區：島嶼入口、階段讀 flows ----
  R.legend = await page.$$eval("#legend .stamp", els => els.map(e => e.textContent));
  R.islands = await page.$$eval("#isls button.isl", els => els.map(e => e.querySelector("b").textContent));
  R.draftBarInvisibleAtStart = await page.evaluate(() => $("draftBar").offsetParent === null);
  R.islandBadges = await page.$$eval("#isls button.isl img", els => els.filter(e => e.naturalWidth > 0).length);
  R.fallbackOptions = await page.$$eval("#entry option", els => els.map(e => e.textContent));
  R.procStages = await page.$$eval("#stgs button.stg", els => els.map(e => e.textContent.replace(/\s+/g, " ").trim()));
  R.noPostStage = !R.procStages.some(s => s.includes("履約"));
  R.procDefault = await page.$eval("#stgs button[aria-pressed=true]", e => e.dataset.s);
  R.procStageTagHidden = await page.evaluate(() => $("stageTag").offsetParent === null && !$("stageTag").textContent);
  R.esum = (await page.textContent("#esum")).replace(/\s+/g, " ").trim();
  await page.click("#bSample");
  R.sampleStage = await page.$eval("#stage", e => e.value);
  await page.click("#bExtract");
  await page.waitForSelector("#tagdet");
  R.tags = await page.evaluate(() => [...state.tags]);
  R.budgetMode = await page.evaluate(() => budgetMode());
  R.budgetRowDropped = await page.evaluate(() => !state.extracted.vendors[0].items.some(i => i.k === "預算"));
  // 決定點挑規則：決標前，五個單位合計應為 73（含提案方自己）
  R.poolAt = await page.evaluate(() => ({point: curPoint(), total: UNITS.reduce((a, u) => a + pool(u).length, 0), byUnit: Object.fromEntries(UNITS.map(u => [u.name, pool(u).length]))}));
  R.inquiryOnlyIds = await page.evaluate(() => KB.depts.flatMap(d => d.rules.filter(r => eligible(r) && (r.points || []).every(p => p === "詢價前")).map(r => r.id)));
  await (await page.$("#s1")).screenshot({ path: shot("live_entry_20261115.png") });

  // ---- 2. 採購處入口會診：採購處不出燈號，四張卡片 ----
  await page.click("#bConsult");
  await page.waitForSelector("#report .overview", { timeout: 20000 });
  await page.waitForFunction(() => !state.running, null, { timeout: 20000 });
  R.cards = await page.$$eval("#report .overview details.orow:not(.self) > summary .on", els => els.map(e => e.textContent));
  R.cardLights = await page.$$eval("#report .overview details.orow:not(.self) > summary > .stamp", els => els.map(e => e.textContent));
  // 結論總覽：第一行是提案方，每行有燈號＋一句結論＋規則命中數；預設全部收合；第一屏看得到全部單位
  R.overview = await page.evaluate(() => { const rows = [...document.querySelectorAll("#report .overview details.orow")];
    return {rows: rows.map(d => d.querySelector("summary").textContent.replace(/\s+/g, " ").trim()), firstIsSelf: rows[0]?.dataset.k === "self", allCollapsed: rows.every(d => !d.open),
      headFirst: document.querySelector("#report > div > :first-child").classList.contains("ovhd"), eachHasHits: rows.slice(1).every(d => /規則命中 \d+／\d+/.test(d.textContent)),
      inFirstScreen: (() => { document.getElementById("s4").scrollIntoView(); return rows.every(d => d.querySelector("summary").getBoundingClientRect().bottom <= window.innerHeight); })()}; });
  await (await page.$("#s4")).screenshot({ path: shot("live_result_overview_20261115.png") });
  R.noProcCard = !(await page.$("#card-proc"));
  R.selfTitle = await page.$eval("#selfchk b", e => e.textContent);
  R.selfCount = await page.textContent("#selfchk .scount");
  R.selfNoLight = await page.evaluate(() => !document.querySelector("#selfchk .stamp") && !document.querySelector("#selfchk .rbtn"));
  // 點一行展開該單位卡片；「全部展開」打開全部，回覆按鈕可用
  await page.click("#report details.orow[data-k=fin] > summary");
  R.rowOpens = await page.evaluate(() => { const d = document.querySelector("#report details.orow[data-k=fin]"); return d.open && document.getElementById("card-fin").offsetParent !== null; });
  await page.click("#report details.orow[data-k=fin] > summary");
  await page.click("#bOpenAll");
  R.openAll = await page.evaluate(() => [...document.querySelectorAll("#report details.orow")].every(d => d.open) && $("bOpenAll").textContent);
  R.progressOrder = await page.evaluate(() => { const kids = [...document.querySelector("#report > div").children], at = sel => kids.findIndex(k => k.matches(sel));
    return at(".ovhd") === 0 && at(".overview") === 1 && at("#rprog") === 2; });
  // 檔案列「已讀取」打勾不用綠燈色
  R.fileCheckNotGreen = await page.evaluate(() => { const s = document.querySelector(".file [role=img]"), probe = document.createElement("i"); probe.style.color = "var(--g-fg)"; document.body.appendChild(probe);
    const g = getComputedStyle(probe).color; probe.remove(); return !!s && getComputedStyle(s).color !== g; });
  R.progress = await page.textContent("#rprog");
  R.simNote = await page.textContent("#report .simnote");
  const P1 = await deptPrompts();
  R.deptCalls = P1.length;
  R.procAsked = P1.some(p => p.includes("你代表遠東集團「採購處」"));
  R.auditCalls = P1.filter(p => p.includes("你代表遠東集團「稽核／聯稽」")).length;
  R.auditSawOthers = P1.find(p => p.includes("「稽核／聯稽」")).includes("其他部門已回覆");
  R.promptHasPoint = P1.every(p => p.includes("決定點「決標前」") && p.includes("提案方「採購處」"));
  R.inquiryOnlyInPrompts = R.inquiryOnlyIds.filter(id => P1.some(p => p.includes(id + "｜")));
  R.preBudgetInPrompt = P1.every(p => p.includes("不要評論預算超支"));
  R.sugCounts = await page.evaluate(() => Object.fromEntries(opUnits().map(u => [u.name, `${state.results[u.key].light}:${state.results[u.key].suggestions.length}`])));
  R.capsOk = await page.evaluate(() => opUnits().every(u => { const r = state.results[u.key]; return r.suggestions.length <= ({紅: 2, 黃: 1, 綠: 0})[r.light]; }));
  R.allFromRules = await page.evaluate(() => allSugs().every(s => s.source === "規則標準動作" && s.rules.length && s.evidence));
  R.filtered = await page.evaluate(() => opUnits().flatMap(u => state.results[u.key].filtered.map(f => `${u.name}｜${f.rules.join("/") || "-"}｜${f.reason}`)));
  R.greenCards = await page.$$eval("#report .gok summary", els => els.map(e => e.textContent.replace(/\s+/g, " ").trim()));
  R.greenCountMatches = await page.evaluate(() => opUnits().filter(u => state.results[u.key].light === "綠").every(u => document.querySelector(`#card-${u.key} .gok summary`).textContent.includes(`依規則已確認 ${unitGeneral(u).length} 項`)));
  R.greenNoButtons = await page.evaluate(() => opUnits().filter(u => state.results[u.key].light === "綠").every(u => !document.querySelector(`#card-${u.key} .rbtn`)));
  R.redYellowHaveButtons = await page.evaluate(() => opUnits().filter(u => ["黃", "紅"].includes(state.results[u.key].light)).every(u => document.querySelectorAll(`#card-${u.key} .rbtn`).length === 2));
  R.postRuleIds = await page.evaluate(() => KB.depts.flatMap(d => d.rules.filter(r => r.use === "履約後查核").map(r => r.id)));
  R.postInPrompts = R.postRuleIds.filter(id => P1.some(p => p.includes(id + "｜")));
  R.generalCount = await page.textContent("#gchk summary");

  // ---- 3. 輕量回覆 ----
  const aud = await page.evaluate(() => UNITS.find(isLast).key), fin = "fin";
  await page.click(`#card-${aud} .rbtn[data-s=ok]`);
  R.replyAudJill = await page.textContent(`[data-rst="${aud}"]`);
  await page.selectOption(`select[data-rby="${aud}"]`, "jaud");
  R.replyAudEric = await page.textContent(`[data-rst="${aud}"]`);
  await page.fill(`input[data-rn="${aud}"]`, "已請 C 廠補公司帳戶證明");
  await page.press(`input[data-rn="${aud}"]`, "Tab");
  await page.click(`#card-${fin} .rbtn[data-s=talk]`);
  await page.click(`#card-${fin} .rbtn[data-s=talk]`);
  R.replyToggleOff = await page.textContent(`[data-rst="${fin}"]`);
  await page.click(`#card-${fin} .rbtn[data-s=talk]`);
  R.replyFinTalk = await page.textContent(`[data-rst="${fin}"]`);
  R.progressAfter = await page.textContent("#rprog");
  R.replies = await page.evaluate(() => state.replies);
  // 入口、階段、回覆、自我檢查沒有紅黃綠
  R.noLightColors = await page.evaluate(() => {
    const cs = getComputedStyle(document.documentElement), toRgb = v => { const d = document.createElement("i"); d.style.color = v; document.body.appendChild(d); const c = getComputedStyle(d).color; d.remove(); return c; };
    const bad = new Set(["--g-bg", "--g-fg", "--g-dot", "--y-bg", "--y-fg", "--y-dot", "--r-bg", "--r-fg", "--r-dot"].map(k => toRgb(cs.getPropertyValue(k).trim())));
    const els = document.querySelectorAll("#isls button, #stgs button, #esum, .reply, .reply button, .reply .rst, #rprog, #rprog i, #selfchk, #selfchk li, .simnote, .pchip");
    const hits = [];
    els.forEach(e => { const s = getComputedStyle(e); ["color", "backgroundColor", "borderTopColor"].forEach(p => { if (bad.has(s[p])) hits.push(`${e.className || e.tagName}.${p}`); }); });
    return hits;
  });
  // 會診單
  await page.selectOption(`#report .dec select >> nth=0`, "不適用");
  // 自我檢查四類：畫面只列「有疑點」（先 3 項、其餘收合）；「資料未附」只顯示數字、點開才看；符合、不適用不列；會診單列完整清單
  R.selfAI = await page.evaluate(() => { const v = selfVerdicts(), ids = v.map(x => x.r.id), cnt = k => v.filter(x => x.v === k).length;
    const first = [...document.querySelectorAll("#selfchk > .slist > li")], missBox = document.querySelector("#selfchk details.smiss");
    const noEvIds = ids.filter((id, i) => i % 5 === 1 && i < ids.length - 1), last = ids[ids.length - 1];
    return {total: v.length, counts: ["issue", "miss", "ok", "na"].map(k => `${k}:${cnt(k)}`).join(" "),
      firstAreIssue: first.length === Math.min(3, cnt("issue")) && first.every(li => li.dataset.v === "issue"),
      restIssueCollapsed: cnt("issue") <= 3 || (!document.querySelector("#selfchk details.smore").open && document.querySelectorAll("#selfchk details.smore li[data-v=issue]").length === cnt("issue") - 3),
      missCollapsedWithCount: !!missBox && !missBox.open && missBox.querySelector("summary").textContent.includes(`資料未附 ${cnt("miss")} 項`) && missBox.querySelectorAll("li").length === cnt("miss"),
      okNaNotListed: !document.querySelector("#selfchk li[data-v=ok], #selfchk li[data-v=na]"),
      issueNoEvidenceDowngraded: noEvIds.every(id => state.selfJudge.items[id].v === "miss" && state.selfJudge.items[id].reason.includes("改列資料未附")),
      missingIsMiss: state.selfJudge.items[last]?.v === "miss",
      title: document.querySelector("#selfchk b").textContent, overviewRow: document.querySelector("#report details.orow.self > summary").textContent.replace(/\s+/g, " ").trim(),
      promptHasRounding: window.__prompts.some(p => p.includes("送案前自我檢查助理") && p.includes("四捨五入") && p.includes("1,650 萬")),
      selfCalls: window.__prompts.filter(p => p.includes("送案前自我檢查助理")).length}; });
  R.selfFullInDownloads = await page.evaluate(() => { const n = selfList().length, c = reportCsv(), m = reportMd();
    const csvRows = c.slice(c.indexOf("送案前自我檢查（提案方"), c.indexOf("各部門意見（紅→黃→綠）")).split("\r\n").filter(r => r.includes("\"—（不給燈號）\"")).length;
    const mdRows = m.slice(m.indexOf("## 送案前自我檢查"), m.indexOf("## 各部門意見")).split("\n").filter(r => r.startsWith("- [")).length;
    const kinds = ["有疑點：", "資料未附：", "符合：", "不適用："].every(w => c.includes(w) && m.includes(w));
    return {total: n, csvRows, mdRows, kinds, ok: csvRows === n && mdRows === n && kinds}; });
  R.csv = await page.evaluate(() => { const c = reportCsv(), i = w => c.indexOf(w);
    return {has: ["\"提案方\",\"採購處\",\"3 報價與規格分析\",\"決定點：決標前（含之後）\"", "送案前自我檢查（提案方，不給燈號）", "\"採購處（提案方）\",\"—（不給燈號）\"", "依規則已確認", "（自動）", "Eric（Evan 代）", "需討論", "採購處處理狀態", "部門回覆\",\"回覆人\",\"回覆時間\",\"回覆備註", "已請 C 廠補公司帳戶證明"].map(w => [w, c.includes(w)]).filter(([, v]) => !v).map(([w]) => w),
      selfBeforeUnits: i("送案前自我檢查（提案方") > 0 && i("送案前自我檢查（提案方") < i("各部門意見（紅→黃→綠）"),
      noProcUnitRow: !c.slice(i("各部門意見（紅→黃→綠）"), i("一般檢查清單")).includes("\"採購處\","),
      rowWidthOk: (() => { const rows = c.slice(i("各部門意見（紅→黃→綠）")).split("\r\n").slice(2, 7).filter(r => r); return rows.every(r => r.split("\",\"").length === 17); })() }; });
  R.md = await page.evaluate(() => { const m = reportMd(); return ["- 提案方：採購處（Evan）・3 報價與規格分析・決定點：決標前（含之後的決定點）", "- 部門回覆：需回覆", "## 送案前自我檢查｜採購處（提案方，不給燈號）", "- [ ] ", "- 部門回覆：已確認（Eric（Evan 代），", "- 部門回覆：需討論（Jay（Evan 代），", "- 部門回覆：依規則已確認"].filter(w => !m.includes(w)); });
  // 畫面與會診單都不出現「甲廠／乙廠／丙廠」（AI 若仍寫，程式改成 A／B／C）
  R.noJiaYiBing = await page.evaluate(() => { const bad = /[甲乙丙]廠/; return {screen: !bad.test(document.body.innerText), csv: !bad.test(reportCsv()), md: !bad.test(reportMd()), vendorNames: state.extracted.vendors.map(v => v.name)}; });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: shot("live/live_done.png"), fullPage: true });
  await (await page.$("#s4")).screenshot({ path: shot("live_result_expanded_20261115.png") });

  // ---- 4. 瀏覽器草稿：重新整理後可接續 ----
  await page.reload();
  await page.waitForSelector("#draftBar:not([hidden])", { timeout: 5000 }).catch(() => {});
  R.draftOffer = await page.evaluate(() => !$("draftBar").hidden && $("draftBar").textContent.includes("要接續嗎"));
  if (R.draftOffer) await page.click("#bDraftYes");
  R.draftBarInvisibleAfterResume = await page.evaluate(() => $("draftBar").offsetParent === null);
  R.draftResumed = await page.evaluate(() => ({cards: document.querySelectorAll("#report .overview .dept").length, audReply: Object.values(state.replies).map(r => r.s).sort().join(","), status: document.querySelector(`[data-rst="${UNITS.find(isLast).key}"]`)?.textContent || "", stage: $("stage").value, self: !!document.getElementById("selfchk")}));

  // ---- 5. 換階段 → 結果清空、提示重新會診；送簽前、議價後 ----
  await page.click("#stgs button[data-s='4 議價']");
  R.stageChange = await page.evaluate(() => ({results: Object.keys(state.results).length, replies: Object.keys(state.replies).length, msg: $("report").textContent.trim(), draft: localStorage.getItem("kys-live-draft-v1"), mode: budgetMode()}));
  await page.click("#stgs button[data-s='5 議價說明與送簽']");
  R.poolSign = await page.evaluate(() => ({point: curPoint(), total: UNITS.reduce((a, u) => a + pool(u).length, 0), mode: budgetMode()}));
  await page.click("#stgs button[data-s='3 報價與規格分析']");

  // ---- 6. AI 全失敗時一般檢查清單與自我檢查仍顯示；再跑一次成功 → 歷次紀錄 2 筆 ----
  await page.evaluate(() => { window.__failDepts = true; });
  await page.click("#bConsult"); await consultDone();
  R.aiOffAllErrors = await page.evaluate(() => opUnits().every(u => state.results[u.key]?.error));
  R.aiOffGeneral = await page.evaluate(() => document.querySelector("#gchk summary")?.textContent || "（沒有出現）");
  R.aiOffSelf = await page.evaluate(() => ({shown: !!document.getElementById("selfchk"), fallbackAll: document.querySelectorAll("#selfchk .slist li").length === selfList().length, unjudged: document.getElementById("selfchk").textContent.includes("未判斷")}));
  await page.evaluate(() => { window.__failDepts = false; });
  // 換階段時歷次紀錄已清空、失敗那次不計，所以再成功跑兩次
  await page.click("#bConsult");
  await page.waitForFunction(() => !state.running && state.history.length === 1, null, { timeout: 20000 });
  await page.click("#bConsult");
  await page.waitForFunction(() => !state.running && state.history.length === 2, null, { timeout: 20000 });
  R.historyRows = await page.$$eval("table.hist tbody tr", els => els.length);
  R.historyCols = await page.$$eval("table.hist thead th", els => els.length);

  // ---- 7. 財務處入口（示意） ----
  await page.click("#isls button[data-k=fin]");
  R.fin = await page.evaluate(() => ({stages: [...document.querySelectorAll("#stgs button")].map(b => b.dataset.s), def: $("stage").value, tag: $("stageTag").textContent, mode: budgetMode(), esum: $("esum").textContent.replace(/\s+/g, " ").trim(), cleared: !Object.keys(state.results).length}));
  await resetPrompts();
  await page.click("#bConsult"); await consultDone();
  R.finRun = await page.evaluate(() => ({cards: [...document.querySelectorAll("#report .overview details.orow:not(.self) .on")].map(e => e.textContent), noFinCard: !document.getElementById("card-fin"), procLight: state.results.proc?.light,
    self: document.querySelector("#selfchk b")?.textContent, selfSim: document.querySelector("#selfchk .scount")?.textContent, finAsked: window.__prompts.some(p => p.includes("你代表遠東集團「財務處」")), noBudget: !document.querySelector("#report .bline")}));
  await page.evaluate(() => { const d = document.querySelector("#report details.orow[data-k=proc]"); if (d) d.open = true; });
  if (await page.$("#card-proc .rbtn[data-s=ok]")) { await page.click("#card-proc .rbtn[data-s=ok]"); R.finProcReply = await page.textContent('[data-rst="proc"]'); }
  // 財務處第 4 階段（付款前）：挑到 0 條的單位不呼叫 AI，直接綠燈
  await page.click("#stgs button[data-s='4 付款與匯款審核']");
  await resetPrompts();
  await page.click("#bConsult"); await consultDone();
  R.payPoint = await page.evaluate(() => ({point: curPoint(), byUnit: Object.fromEntries(UNITS.map(u => [u.name, pool(u).length])), noRules: opUnits().filter(u => state.results[u.key]?.noRules).map(u => u.name),
    asked: window.__prompts.filter(p => p.includes("你代表遠東集團")).map(p => p.match(/你代表遠東集團「(.+?)」/)[1]),
    noRuleText: [...document.querySelectorAll("#report .overview .dept")].filter(c => c.textContent.includes("這個決定點沒有對應規則")).length}));

  // ---- 8. 聯稽入口：提案方是整個稽核／聯稽 ----
  await page.selectOption("#entry", "jaud");
  R.jaudPressed = await page.$eval("#isls button[aria-pressed=true]", e => e.dataset.k);
  await resetPrompts();
  await page.click("#bConsult"); await consultDone();
  R.jaud = await page.evaluate(() => ({self: document.querySelector("#selfchk b")?.textContent, selfPics: document.querySelectorAll("#selfchk .spics img").length, noAuditCard: !document.querySelector(`#card-${UNITS.find(isLast).key}`),
    cards: document.querySelectorAll("#report .overview .dept").length, auditAsked: window.__prompts.some(p => p.includes("你代表遠東集團「稽核／聯稽」")), esum: $("esum").textContent.includes("最後回覆")}));

  // ---- 9. 手機 375px ----
  await page.setViewportSize({ width: 375, height: 812 });
  await page.selectOption("#entry", "proc");
  await page.evaluate(() => window.scrollTo(0, 0));
  R.mobile = await page.evaluate(() => ({noHScroll: document.documentElement.scrollWidth <= window.innerWidth, islandCols: getComputedStyle($("isls")).gridTemplateColumns.split(" ").length,
    minTap: Math.min(...[...document.querySelectorAll("#isls button, #stgs button, #entry, .rbtn")].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().height)),
    fileNameWidth: Math.round(document.querySelector(".file .nm")?.getBoundingClientRect().width || 0)}));
  await (await page.$("#s1")).screenshot({ path: shot("live_entry_mobile_20261115.png") });
  await page.click("#bConsult"); await consultDone();
  await page.evaluate(() => { const d = document.querySelector("#report details.orow:not(.self)"); if (d) d.open = true; });
  R.mobileResult = await page.evaluate(() => ({noHScroll: document.documentElement.scrollWidth <= window.innerWidth, rows: document.querySelectorAll("#report details.orow").length}));
  await (await page.$("#s4")).screenshot({ path: shot("live_result_mobile_20261115.png") });
  await page.setViewportSize({ width: 1100, height: 1400 });

  const visible = await page.evaluate(() => document.body.innerText);
  R.bannedVisible = ["禁止", "退回", "不得"].filter(w => visible.includes(w));
  await page.click("#bReset"); await page.click("#bSample2");
  R.sample2 = await page.textContent(".file .nm");
  R.errors = errors;
  console.log(JSON.stringify(R, null, 1));
  await browser.close();
})();
