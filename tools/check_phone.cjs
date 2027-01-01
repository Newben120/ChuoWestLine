// The page as on a phone: how much memory it takes while the visitor walks along a train, how fast one walks, whether taps arrive.
// npx vite build --minify false --outDir build/dist-raw && (cd build/dist-raw && python3 -m http.server 4174)
// AT='t=13:10:00&at=神領' STAND=13880,13900,13920 looks at another place.  node tools/check_phone.cjs http://localhost:4174/ [memory | walk | walk 1 | walk 2 (every other platform)]     needs Playwright with Chromium
const { chromium } = require('playwright'), fs = require('fs');
const [url = 'http://localhost:4174/', what = 'memory', part = ''] = process.argv.slice(2), q = process.env.AT ?? 't=13:25:35&at=千種', full = '';
const hook = () => {
  const M = window.__mem = { buf: new Map(), tex: new Map(), rb: new Map(), peak: 0, ups: 0 };
  const P = WebGL2RenderingContext.prototype, wrap = (n, f) => { const o = P[n]; P[n] = function (...a) { f(this, a); return o.apply(this, a); }; };
  const bind = { b: {}, t: {}, u: 0, r: null };
  wrap('bindBuffer', (g, a) => { bind.b[a[0]] = a[1]; });
  wrap('activeTexture', (g, a) => { bind.u = a[0]; });
  wrap('bindTexture', (g, a) => { bind.t[bind.u + '/' + a[0]] = a[1]; });
  wrap('bindRenderbuffer', (g, a) => { bind.r = a[1]; });
  const vao = P.bindVertexArray; P.bindVertexArray = function (v) { delete bind.b[34963]; return vao.call(this, v); };
  const oBuf = P.bufferData; P.bufferData = function (t, d, ...r) { const b = this.getParameter({ 34962: 34964, 34963: 34965, 35345: 35368, 36662: 36662, 35051: 35053 }[t] ?? 34964); if (b) M.buf.set(b, typeof d === 'number' ? d : d ? (r[2] ? r[2] * d.BYTES_PER_ELEMENT : d.byteLength) : 0); return oBuf.call(this, t, d, ...r); };
  wrap('deleteBuffer', (g, a) => M.buf.delete(a[0])); wrap('deleteTexture', (g, a) => M.tex.delete(a[0])); wrap('deleteRenderbuffer', (g, a) => M.rb.delete(a[0]));
  const px = { 0x8058: 4, 0x8C43: 4, 0x881A: 8, 0x8815: 6, 0x8814: 16, 0x8229: 1, 0x822B: 2, 0x81A6: 4, 0x88F0: 4, 0x8CAC: 4, 0x8CAD: 8, 0x81A5: 2, 0x822D: 2, 0x822F: 4, 0x8C3A: 4, 0x8051: 3, 0x8C41: 3, 0x822E: 4, 0x8230: 8, 0x8D7C: 4, 0x93B0: 1, 0x93B2: .64, 0x93B4: .4445, 0x93B7: .25, 0x93D0: 1, 0x93D2: .64, 0x93D4: .4445, 0x93D7: .25 };
  const cur = (t) => bind.t[bind.u + '/' + (t >= 0x8515 && t <= 0x851A ? 0x8513 : t)];
  const add = (t, k, n) => { const x = cur(t); if (!x) return; const m = M.tex.get(x) ?? { n: {}, s: '' }; m.n[k] = n; m.s = n > (m.top ?? 0) ? k : m.s; m.top = Math.max(m.top ?? 0, n); M.tex.set(x, m); };
  const cube = (t) => (t === 0x8513 ? 6 : 1);
  wrap('texStorage2D', (g, [t, l, f, w, h]) => { let n = 0; for (let i = 0; i < l; i++) n += Math.max(1, w >> i) * Math.max(1, h >> i) * (px[f] ?? 4); add(t, `st${w}x${h}x${l} f${f.toString(16)}`, n * cube(t)); });
  wrap('texStorage3D', (g, [t, l, f, w, h, d]) => { let n = 0; for (let i = 0; i < l; i++) n += Math.max(1, w >> i) * Math.max(1, h >> i) * d * (px[f] ?? 4); add(t, `st3 ${w}x${h}x${d}x${l} f${f.toString(16)}`, n); });
  wrap('texImage2D', (g, a) => { let [t, l, f, w, h] = a; if (a.length <= 6) { w = a[5]?.width ?? 0; h = a[5]?.height ?? 0; } add(t, `im${t}.${l} ${w}x${h} f${f.toString(16)}`, w * h * (px[f] ?? 4)); });
  wrap('texImage3D', (g, [t, l, f, w, h, d]) => add(t, `im3.${l} ${w}x${h}x${d} f${f.toString(16)}`, w * h * d * (px[f] ?? 4)));
  wrap('renderbufferStorage', (g, [t, f, w, h]) => bind.r && M.rb.set(bind.r, [w * h * (px[f] ?? 4), `${w}x${h} f${f.toString(16)}`]));
  wrap('renderbufferStorageMultisample', (g, [t, s, f, w, h]) => bind.r && M.rb.set(bind.r, [s * w * h * (px[f] ?? 4), `${w}x${h}x${s} f${f.toString(16)}`]));
  window.__report = (full) => {
    const sum = (m, f) => [...m.values()].reduce((a, v) => a + f(v), 0) / 2 ** 20;
    const tb = (v) => Object.values(v.n).reduce((a, n) => a + n, 0);
    const r = { t: +(performance.now() / 1000).toFixed(0), buf: +sum(M.buf, (v) => v).toFixed(0), nbuf: M.buf.size, tex: +sum(M.tex, tb).toFixed(0), ntex: M.tex.size, rb: +sum(M.rb, (v) => v[0]).toFixed(0), heap: +(performance.memory.usedJSHeapSize / 2 ** 20).toFixed(0) };
    if (full) { r.big = [...M.tex.values()].map((v) => [tb(v) / 2 ** 20, v.s]).sort((a, b) => b[0] - a[0]).slice(0, 25).map(([a, b]) => `${a.toFixed(1)} ${b}`); r.rbs = [...M.rb.values()].map((v) => `${(v[0] / 2 ** 20).toFixed(1)} ${v[1]}`); r.bigbuf = [...M.buf.values()].sort((a, b) => b - a).slice(0, 14).map((v) => +(v / 2 ** 20).toFixed(1)); }
    return r;
  };
};
const walk = (half) => {
    const out = [];
    app.renderer.setAnimationLoop(null);
    const w = app.walker, Feet = Object.getPrototypeOf(w.constructor), dt = 1 / 60;
    const V = w.eye.constructor;
    // straight speeds
    w.stand('千種', '1-2'); w.look.yaw = w.look.yaw - 0.35; const s0 = w.s;
    for (const m of [0.3, 0.7, 1, 1.6]) { Feet.stick = [0, m]; let n = 0; const a = w.eye.clone(); let max = 0; for (let i = 0; i < 120; i++) { w.update(dt); max = Math.max(max, w.pace); } out.push(`push ${m}: ${(w.eye.distanceTo(a) / 2).toFixed(2)} m/s max ${max.toFixed(2)}`); }
    Feet.stick = [0, 0]; for (let i = 0; i < 30; i++) w.update(dt);
    // every station: from one end to the other by straight ahead walking, how long is one stuck
    for (const q of w.places.filter((_, i) => !half || i % 2 === half - 1)) {
      w.stand(q.station, q.p.id, q.p.use[0] + 2);
      let stuck = 0, t = 0, list = new Set();
      const end = q.p.use[1] - 2;
      while (w.s < end && t < 60 * 150) { const c = app.line.main.at(w.s); w.look.yaw = Math.atan2(c.tx, c.tz); Feet.stick = [0, 1]; const was = w.s; w.update(dt); t++; if (w.s - was < 0.004) { stuck++; list.add(Math.round(w.s)); } if (stuck > 600) break; }
      Feet.stick = [0, 0];
      out.push(`${q.station} ${q.p.id}: ${(t / 60).toFixed(0)} s for ${(w.s - q.p.use[0]).toFixed(0)} of ${(q.p.use[1] - q.p.use[0]).toFixed(0)} m, slow ${(stuck / 60).toFixed(1)} s at ${[...list].slice(0, 12)}`);
      // tap from the far end back to the start in goes of 60 m, over everything
      let got = 0, tries = 0, ms = 0;
      w.stand(q.station, q.p.id, end - 1);
      for (let k = 0; k < 12 && w.s > q.p.use[0] + 4; k++) {
        const c = app.line.main.at(Math.max(q.p.use[0] + 1.5, w.s - 25 - (k * 37 % 25))), here = w.eye, to = new V(c.x, 0, c.z);
        const l = c.tz === undefined ? 0 : 0;
        const e = app.structures.edge(q.p, Math.max(q.p.use[0] + 1.5, w.s - 25 - (k * 37 % 25))), f = 0.2 + 0.6 * ((k * 0.37) % 1);
        to.set(e[0][0] + (e[1][0] - e[0][0]) * f, w.eye.y - 1.6, e[0][2] + (e[1][2] - e[0][2]) * f);
        const T = performance.now(); const r = w.goTo(to.clone().sub(here).normalize()); ms = Math.max(ms, performance.now() - T); tries++;
        if (!r) continue;
        let n = 0; while (w.path.length && n < 3600) { w.update(dt); n++; }
        if (Math.hypot(w.eye.x - r.x, w.eye.z - r.z) < 0.6) got++; else if (tries - got < 4) out.push(`   missed at ${w.s.toFixed(1)} by ${Math.hypot(w.eye.x - r.x, w.eye.z - r.z).toFixed(1)}`);
      }
      out.push(`   taps ${got}/${tries}, slowest plan ${ms.toFixed(0)} ms, ended at ${(w.s - q.p.use[0]).toFixed(0)}`);
    }
    return out.join('\n');
};
const kb = (pid, k) => { try { return +(fs.readFileSync(`/proc/${pid}/status`, 'utf8').match(new RegExp(k + ':\\s+(\\d+)'))?.[1] ?? 0); } catch { return 0; } };
const renderers = () => fs.readdirSync('/proc').filter((d) => /^\d+$/.test(d)).filter((d) => { try { return fs.readFileSync(`/proc/${d}/cmdline`, 'utf8').includes('--type=renderer'); } catch { return false; } });
(async () => {
  const before = new Set(renderers());
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'] });
  const c = await b.newContext({ viewport: { width: 130, height: 200 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  const p = await c.newPage(); await p.addInitScript(hook);
  p.on('pageerror', (e) => console.log('ERR', e.stack.slice(0, 300)));
  const cdp = await c.newCDPSession(p), t0 = Date.now();
  let top = 0; const proc = () => { const r = renderers().filter((d) => !before.has(d)).map((d) => kb(d, 'RssAnon') + kb(d, 'RssShmem')); return Math.round(Math.max(...r, 0) / 1024); };
  const timer = setInterval(() => { top = Math.max(top, proc()); }, 100);
  const say = async (when, gc) => { if (gc) await cdp.send('HeapProfiler.collectGarbage'); const r = await p.evaluate((f) => __report(f), !!full && when === 'end'); console.log(when.padEnd(10), `${((Date.now() - t0) / 1000).toFixed(0)}s process ${proc()} MB (top ${top}) | heap+arrays ${r.heap} gpu buffers ${r.buf} textures ${r.tex}`, r.big ? r.big.join('; ') : ''); top = 0; };
  await p.goto(url + '?' + q);
  await p.waitForFunction(() => window.app?.drawn > 2, null, { timeout: 60000, polling: 200 });
  if (what === 'walk') { console.log(await p.evaluate(walk, Number(part))); clearInterval(timer); await b.close(); return; }
  await say('first');
  await p.waitForTimeout(8000); await say('settled', true);
  for (const s of (process.env.STAND ?? '868,888,908').split(',').map(Number)) { await p.evaluate((s) => { app.walker.stand(...(s > 1500 ? ['神領', 'down'] : ['千種', '1-2']), s); app.walker.f = 0.2; }, s); await p.waitForTimeout(6500); await say('at ' + s, true); }
  await p.waitForTimeout(3000); await say('end', true);
  clearInterval(timer); await b.close();
})();
