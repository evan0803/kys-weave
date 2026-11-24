// 劇本一動畫冒煙測試：斷網開離線版，逐步截圖；再從頭自動播到會診單；另測減少動態與手機寬度
const { chromium } = require("playwright");
const path = require("path");
const out = path.resolve(__dirname, "../../out/story");
const url = "file://" + path.join(out, "劇本一動畫_離線版.html");
(async () => {
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader"] });
  const errs = [];
  const open = async o => { const c = await b.newContext(o); await c.setOffline(true); const p = await c.newPage(); p.on("pageerror", e => errs.push(e.message)); p.on("console", m => m.type() === "error" && errs.push(m.text())); await p.goto(url); await p.waitForSelector("#saBar:not([hidden])"); return p; };
  const p = await open({ viewport: { width: 1440, height: 810 } });
  const lens = await p.evaluate(() => __story.len());
  console.log("各步秒數", lens.join(" "), "合計", lens.reduce((a, c) => a + c, 0).toFixed(0));
  for (let i = 0; i < 8; i++) for (const [n, dt] of [["a", -0.1], ["b", 2.0]]) {
    await p.evaluate(([i, dt]) => { __story.goto(i, 0); __story.goto(i, __story.state().tEnd + dt); }, [i, dt]);
    await p.waitForTimeout(700); await p.screenshot({ path: path.join(out, `s${i + 1}${n}.png`) });
  }
  // 版面：六座島＋廣場的框都要落在畫布內（不被側欄、播放列蓋住）
  for (const vp of [[1440, 810], [1280, 720], [1920, 1080], [1024, 768], [390, 844]]) {
    await p.setViewportSize({ width: vp[0], height: vp[1] }); await p.waitForTimeout(500);
    const boxes = []; for (let i = 0; i < 8; i++) {
      await p.evaluate(i => { __story.goto(i, 0); __story.goto(i, __story.state().tEnd - .1); }, i); await p.waitForTimeout(1200);
      boxes.push(await p.evaluate(() => { const h = host.getBoundingClientRect(); let out = 0; const r = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0), u = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
        const L = [...DEPTS.map(d => [islands[d.id].position, 3.9, 4.4, 5.1]), [plaza.position, 4.6, 4.6, 6]];
        L.forEach(([c, w, up, dn]) => [[-w, 0], [w, 0], [0, up], [0, -dn]].forEach(([x, y]) => { const v = c.clone().addScaledVector(r, x).addScaledVector(u, y).project(camera); if (Math.abs(v.x) > 1 || Math.abs(v.y) > 1) { out++; (window.__o = window.__o || []).push([x, y, v.x.toFixed(2), v.y.toFixed(2)].join()); } }));
        const pn = document.querySelector("#saPanel").getBoundingClientRect(), bb = document.querySelector("#saBar").getBoundingClientRect();
        const hit = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
        return out + (hit(pn, h) ? "側欄重疊" : "") + (hit(bb, h) ? "播放列重疊" : ""); }));
    }
    console.log("版面", vp.join("x"), "各步出界點數", boxes.join(" "));
  }
  console.log("出界明細", await p.evaluate(() => (window.__o || []).slice(0, 12).join(" ")));
  await p.setViewportSize({ width: 1440, height: 810 }); await p.waitForTimeout(500);
  // 最後一步播完
  await p.evaluate(() => { __story.goto(7, 0); __story.goto(7, __story.state().D); }); await p.waitForTimeout(600);
  await p.screenshot({ path: path.join(out, "s8c.png") });
  console.log("結尾", JSON.stringify(await p.evaluate(() => __story.state())));
  // 倒退後燈號應清掉
  await p.evaluate(() => __story.goto(0, 1)); await p.waitForTimeout(300);
  console.log("倒退後亮燈數", await p.evaluate(() => DEPTS.filter(d => d.lit).length), "會診單關閉", await p.evaluate(() => rep.hidden));
  // 真的自動播完（2 倍速）
  await p.click("#saSegs button[data-i='0']"); await p.click("#saSpeed"); await p.click("#saSpeed");
  const t0 = Date.now(); let st; do { await p.waitForTimeout(3000); st = await p.evaluate(() => __story.state()); } while (!(st.si === 7 && st.lt >= st.D) && Date.now() - t0 < 400000);
  console.log("自動播放", JSON.stringify(st), ((Date.now() - t0) / 1000).toFixed(0) + " 秒", "亮燈", await p.evaluate(() => DEPTS.filter(d => d.lit).length), "列數", await p.$$eval(".saRep>div", r => r.filter(e => e.offsetHeight && +getComputedStyle(e).opacity > .9).length));
  await p.click("#sRep"); console.log("完整會診單", await p.$$eval("#report tbody tr", r => r.length)); await p.keyboard.press("Escape"); await p.click("#saEnd"); await p.waitForTimeout(300);
  console.log("結束後", await p.evaluate(() => [storyOn, document.querySelector(".toolbar").offsetParent !== null || getComputedStyle(document.querySelector(".toolbar")).display, DEPTS.filter(d => d.lit).length].join(" ")));
  await p.click("#bAuto"); await p.click("#aRun"); await p.waitForSelector("#mRes .verdict", { timeout: 60000 }); console.log("一鍵會診仍正常");
  // 每步停下
  await p.click("#bStory"); await p.click("#saMode"); await p.evaluate(() => { __story.goto(2, 0); __story.goto(2, __story.state().D - .2); __story.play(); }); await p.waitForTimeout(1500);
  console.log("每步停下", JSON.stringify(await p.evaluate(() => __story.state())));
  const r = await open({ viewport: { width: 1440, height: 810 }, reducedMotion: "reduce" }); await r.waitForTimeout(800); console.log("減少動態", JSON.stringify(await r.evaluate(() => __story.state())));
  const m = await open({ viewport: { width: 390, height: 844 } }); await m.evaluate(() => { __story.goto(5, 0); __story.goto(5, __story.state().tEnd + 1); }); await m.waitForTimeout(800); await m.screenshot({ path: path.join(out, "mobile.png") });
  const d = await open({ viewport: { width: 1024, height: 768 }, colorScheme: "dark" }); await d.evaluate(() => { __story.goto(4, 0); __story.goto(4, __story.state().tEnd + 1); }); await d.waitForTimeout(800); await d.screenshot({ path: path.join(out, "dark.png") });
  console.log("錯誤", JSON.stringify(errs)); await b.close();
})();
