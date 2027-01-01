// On foot in a 211系: in by an open door, through all cars to both cabs (1); seats, taps, out again (2).
// node tools/check_ride.cjs http://localhost:4174/ [1 | 2]     see check_phone.cjs for the server
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await (await b.newContext({ viewport: { width: 100, height: 160 }, isMobile: true, hasTouch: true })).newPage(); p.on('pageerror', (e) => console.log('ERR', e.stack.slice(0, 500)));
  await p.goto((process.argv[2] ?? 'http://localhost:4174/') + '?t=13:25:38&at=千種&pixels=1'); await p.waitForFunction(() => window.app?.drawn > 2, null, { timeout: 40000, polling: 200 });
  const part = process.argv[3] ?? '1';
  console.log(await p.evaluate(async (part) => {
    const out = [], say = (...a) => out.push(a.map((v) => (typeof v === 'number' ? v.toFixed(2) : v)).join(' ')), { walker, rider, renderer, cameras } = app, Feet = Object.getPrototypeOf(walker.constructor);
    renderer.setAnimationLoop(null); const draw = renderer.render.bind(renderer); renderer.render = () => {};
    let t = app.last, top = 0; const frame = (n = 1, dt = 1 / 60) => { for (let i = 0; i < n; i++) { const e = cameras.eye.clone(); t += dt * 1000; app.frame(t); const v = cameras.eye.distanceTo(e) / dt; top = Math.max(top, v); } };
    const where = () => (cameras.id === 'window' ? `car ${rider.car.index} x ${rider.at.x.toFixed(2)} z ${rider.at.z.toFixed(2)} ${cameras.room}${rider.sitting ? ' sitting' : ''}` : `${walker.place.station} ${walker.place.p.id} s ${walker.s.toFixed(1)} off ${walker.off.toFixed(2)}`) + ` [${app.offers().map((o) => o.label)}] top ${top.toFixed(1)}`;
    for (let i = 0; i < 400 && !app.fleet.services.some((q) => q.phase === 'boarding' && q.stops[q.at].name === '千種' && q.consist.units[0].kind === 'k20'); i++) frame(1, 0.1); frame(50, 0.1);
    const s = app.fleet.services.find((q) => q.phase === 'boarding' && q.stops[q.at].name === '千種' && q.consist.units[0].kind === 'k20'); if (!s) return 'no train ' + app.fleet.services.map((q) => q.run.no + q.phase + (q.stops[q.at]?.name ?? ''));
    say(s.run.no, s.stops[s.at].name, s.stops[s.at].side, s.stops[s.at].track, s.consist.cars.length, 'doors', JSON.stringify([...s.consist.cars[0].doors.opening]));
    for (let i = 0; i < 80 && ![...s.consist.cars[1].doors.opening].some(([k, v]) => k.startsWith(s.stops[s.at].side) && v === 1); i++) frame(1, 0.1);      // each car has its own delay
    s.update = () => {};
    const car = s.consist.cars[1]; walker.beside(car.position, '千種'); frame(5); top = 0; say('start', where());
    app.offers()[0]?.act(); say('asked', walker.path.length, where());
    for (let i = 0; i < 8; i++) { frame(40); say(i, where()); if (cameras.id === 'window') break; } frame(150); say('in', where());
    // through the whole unit to both ends
    if (part === '1') for (const dir of [1, -1]) { top = 0; rider.look.yaw = dir > 0 ? 0 : Math.PI; Feet.stick = [0, 1]; let stuck = 0, last = rider.at.z, c = rider.car, sec = 0; while (stuck < 90 && sec < 120) { frame(1); sec += 1 / 60; if (rider.car !== c) { say('  over to', rider.car.index, rider.at.x, rider.at.z); c = rider.car; } stuck = Math.abs(rider.at.z - last) < 0.002 ? stuck + 1 : 0; last = rider.at.z; } Feet.stick = [0, 0]; frame(30); say('end', dir, where(), 'sec', sec, 'leaves', JSON.stringify([...rider.leaves].map(([k, l]) => [k, +l.open.toFixed(2)]))); }
    // seats, taps, leaving
    if (part === '1') return out.join('\n');
    const V = cameras.eye.constructor, ray = (x, y, z) => { const c = rider.car; return new V(x, y, z).applyQuaternion(c.quaternion).add(c.position).sub(cameras.eye).normalize(); };
    const go = (x, y, z, n = 400) => { top = 0; const to = rider.goTo(ray(x, y, z)); frame(n); say('tap', x, y, z, to ? 'goes' : 'no way', where(), 'yaw', rider.look.yaw); };
    go(0, 1.18, -3); go(-1.0, 1.58, -2.6); go(0.3, 1.18, 3, 500); go(1.25, 1.8, 4.2); app.offers()[0].act(); frame(60); say('up', where()); go(0, 2, 9.56, 500); go(0, 2, 9.56, 700); go(0.1, 1.18, 0, 800);
    top = 0; app.offers().at(-1).act(); frame(20); say('leaving', where()); frame(300); say('left', where(), walker.eye.y); top = 0; const e = s.consist.cars[1], door = new V(1.45, 2, 0).applyQuaternion(e.quaternion).add(e.position).sub(cameras.eye).normalize(); const pl = app.aimAtDoor(door); say('door tapped', pl ? 'goes' : 'no', walker.path.length); frame(600); say('then', where());
    return out.join('\n');
  }, part));
  await b.close();
})();
