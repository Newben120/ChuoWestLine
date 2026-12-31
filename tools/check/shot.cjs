const { chromium } = require('playwright');
// node shot.cjs out.png "query" [w h] [waitMs]
(async () => {
  const jobs = JSON.parse(process.argv[2]);
  const said = new Set(), say = (...a) => { const k = a.join(' '); if (!said.has(k)) { said.add(k); console.log(k); } };
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  await Promise.all(jobs.map(async ({ out, q, w = 960, h = 540, script }) => {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: +(process.env.DPR||1) });
    p.on('console', (m) => { if (m.type() !== 'log' && m.type() !== 'debug') say(out, m.type(), m.text().slice(0, 300)); });
    p.on('pageerror', (e) => say(out, 'ERR', e.stack.slice(0, 500)));
    const t = Date.now();
    await p.goto('http://localhost:' + (process.env.PORT || 4173) + '/?still=1&' + q);
    try { await p.waitForFunction(() => window.app?.drawn > 2 || document.querySelector('#load p')?.textContent.startsWith('読み込めません'), null, { timeout: 75000, polling: 500 }); } catch (e) { console.log(out, 'timeout'); }
    if (script) await p.evaluate(script);
    await p.waitForTimeout(1500);
    await p.screenshot({ path: out, timeout: 60000 });
    const i = await p.evaluate(() => { const r = app.renderer.info; return [r.render.calls, r.render.triangles, r.memory.geometries, r.memory.textures]; });
    console.log(out, Date.now() - t, 'ms', i.join(' '));
    await p.close();
  }));
  await b.close();
})();
