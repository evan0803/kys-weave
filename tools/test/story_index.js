// 展示版 index.html 的劇本一動畫測試：開頁不自動播、按鈕開始、播完、結束後其他功能照舊
const { chromium } = require("playwright");
const path = require("path");
const root = path.resolve(__dirname, "../..");
const target = process.argv[2] || "file://" + path.join(root, "index.html");   // 可帶公開網址
(async () => {
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader"] });
  const p = await b.newPage({ viewport: { width: 1440, height: 810 } });
  const errs = [], bad = [];
  p.on("pageerror", e => errs.push(e.message)); p.on("console", m => m.type() === "error" && errs.push(m.text())); p.on("requestfailed", r => bad.push(r.url().slice(0, 80)));
  await p.goto(target); await p.waitForTimeout(3000);
  console.log("開頁", await p.evaluate(() => [storyOn, saPanel.hidden, document.querySelectorAll("#saBar").length, bStory.textContent].join("｜")));
  await p.screenshot({ path: path.join(root, "out/story/index_home.png") });
  await p.click("#bStory"); await p.waitForTimeout(2500);
  console.log("開始", JSON.stringify(await p.evaluate(() => __story.state())));
  await p.evaluate(() => { __story.goto(7, 0); __story.goto(7, __story.state().D); }); await p.waitForTimeout(1200);
  console.log("播完 亮燈", await p.evaluate(() => DEPTS.filter(d => d.lit).length));
  await p.keyboard.press("ArrowLeft"); await p.waitForTimeout(400); console.log("左鍵", (await p.evaluate(() => __story.state())).si);
  await p.click("#saMinB"); await p.waitForTimeout(900); console.log("只看島嶼", await p.evaluate(() => host.clientWidth + "/" + innerWidth)); await p.click("#saMinB");
  await p.click("#saEnd"); await p.waitForTimeout(2000);
  console.log("結束 畫布寬", await p.evaluate(() => [host.clientWidth, innerWidth, storyOn, DEPTS.filter(d => d.lit).length, threads.fin.mat.visible].join("｜")));
  await p.screenshot({ path: path.join(root, "out/story/index_after.png") });
  await p.click("#bMode"); await p.waitForTimeout(400); await p.click("#bMode");
  await p.click("#bList"); await p.waitForTimeout(300); console.log("清單", await p.$$eval("#list article", a => a.length)); await p.click("#bList");
  await p.evaluate(() => openDept("intl")); await p.waitForTimeout(600); console.log("費率試算", (await p.textContent("#rateOut")).slice(0, 24)); await p.evaluate(() => document.querySelector("#detail .close").click());
  await p.click("#bPresent"); await p.click("#bStory"); await p.waitForTimeout(600); await p.click("#saEnd"); await p.click("#bPresent");
  await p.click("#bStory"); await p.waitForTimeout(600); await p.evaluate(() => openDept("fin")); await p.waitForTimeout(500); console.log("播放中點島", await p.evaluate(() => [storyOn, saBar.hidden, detail.hidden].join("｜"))); await p.evaluate(() => document.querySelector("#detail .close").click());
  for (const k of ["A", "B", "C"]) { await p.click("#bAuto"); await p.click(`.cases button[data-k="${k}"]`); await p.click("#aRun"); await p.waitForSelector("#mRes .verdict", { timeout: 60000 }); console.log("一鍵會診", k, await p.$$eval("#mRes .tally .lt", e => e.map(x => x.textContent).join(" "))); await p.click("#aEnd"); }
  console.log("錯誤", JSON.stringify(errs), "載入失敗", JSON.stringify(bad)); await b.close();
})();
