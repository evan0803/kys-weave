// 島主站位截圖：全景＋走動範圍兩端（減少動態效果開啟，島主停在 x0）。輸出到 out/owners_3d_*.png
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1500, height: 900 }, deviceScaleFactor: 2, reducedMotion: "reduce" });
  const p = await ctx.newPage();
  const base = path.resolve(__dirname, "../../node_modules/three") + "/";
  await p.route(/jsdelivr/, r => { const u = r.request().url(); const f = u.includes("OrbitControls") ? "examples/js/controls/OrbitControls.js" : "build/three.min.js"; r.fulfill({ body: fs.readFileSync(base + f), contentType: "application/javascript" }); });
  await p.route(/fonts\.g/, r => r.fulfill({ body: "", contentType: "text/css" }));
  const errs = []; p.on("pageerror", e => errs.push(e.message)); p.on("console", m => m.type() === "error" && errs.push(m.text()));
  await p.goto("file://" + path.resolve(__dirname, "../../index.html"));
  await p.waitForTimeout(3000);
  const out = path.resolve(__dirname, "../../out");
  await p.screenshot({ path: path.join(out, "owners_3d_overview.png") });
  const names = await p.$$eval("#labels .lbl", els => els.map(e => e.textContent.trim()));
  for (const [tag, dx] of [["left", -1.3], ["right", 1.3]]) {
    await p.evaluate(dx => DEPTS.forEach(d => { d.owner.position.x = d.owner.userData.x0 + dx; }), dx);
    await p.waitForTimeout(400);
    await p.screenshot({ path: path.join(out, `owners_3d_${tag}.png`) });
  }
  await p.evaluate(() => DEPTS.forEach(d => { d.owner.position.x = d.owner.userData.x0; }));
  const owners = await p.evaluate(() => DEPTS.map(d => `${d.id}:${d.owner ? "有" : "無"}`));
  console.log(JSON.stringify({ labels: names, owners, errs }));
  await b.close();
})();
