// A photo of a place on the line: the world of the viewer at one moment, lit by Blender (Cycles).
//
//   node tools/photo.mjs <out.png> '<query of the page>' [--size=1920x1080] [--samples=96] [--fine=2] [--around=160] [--keep]
//
//   '<query>' is what the visitor copies in the menu (写真を頼む), or what stands behind the ? of the page, for example
//     't=13:24:10&at=大曽根&platform=1-2&s=3150&yaw=0.2'           on a platform
//     't=13:12:30&eye=1040,-2,2.2&to=1110,-1,2.2&fov=40'          eye and target: metres along, to the left, above the rails
//     't=13:18:25&train=636M&view=cab'                            in the cab
// Needs the built page (npx vite build) and a Python with bpy, numpy: BLENDER_PYTHON=/path/to/python
import { createServer } from 'node:http';
import { createReadStream, mkdirSync, rmSync, statSync, writeFileSync, appendFileSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), args = process.argv.slice(2);
const flags = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => [...a.slice(2).split('='), true].slice(0, 2)));
const [out, place = ''] = args.filter((a) => !a.startsWith('--')), query = place.slice(place.indexOf('?') + 1);
if (!out) { console.error(readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).join('\n')); process.exit(1); }
const shape = Number(new URLSearchParams(query).get('shape')) || 16 / 9, even = (n) => 2 * Math.round(n / 2);           // as the visitor's screen
const [width, height] = flags.size ? flags.size.split('x').map(Number) : shape > 1 ? [1920, even(1920 / shape)] : [even(1920 * shape), 1920], folder = join(ROOT, 'build', 'photo', `${process.pid}`);
rmSync(folder, { recursive: true, force: true });
mkdirSync(folder, { recursive: true });

// The page, and a letter box for what it hands over
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm', '.webp': 'image/webp', '.mp3': 'audio/mpeg' };
let at = 0, count = 0;
const shapes = join(folder, 'shapes.bin'), list = [];
const server = createServer((q, a) => {
  const path = decodeURIComponent(new URL(q.url, 'http://x').pathname);
  if (q.method === 'POST' && path.startsWith('/photo/')) {
    const head = JSON.parse(decodeURIComponent(q.headers['x-head'])), parts = [];
    q.on('data', (d) => parts.push(d));
    q.on('end', () => {
      const body = Buffer.concat(parts);
      if (path === '/photo/shape') { list.push({ ...head, at }); at += body.length; count++; appendFileSync(shapes, body); }
      if (path === '/photo/map') writeFileSync(join(folder, `${head.name}-${head.width}x${head.height}.rgba`), body);
      if (path === '/photo/dots') appendFileSync(join(folder, `${head.name}.f32`), body);
      if (path === '/photo/end') writeFileSync(join(folder, 'photo.json'), JSON.stringify({ ...head, shapes: list }));
      a.writeHead(200).end();
    });
    return;
  }
  const file = normalize(join(ROOT, 'dist', path === '/' ? 'index.html' : path));
  let size = 0;
  try { size = statSync(file).size; } catch { a.writeHead(404).end(); return; }
  a.writeHead(200, { 'content-type': TYPE[extname(file)] ?? 'application/octet-stream', 'content-length': size });
  createReadStream(file).pipe(a);
}).listen(0);
const t0 = Date.now(), say = (...a) => console.log(`${((Date.now() - t0) / 1000).toFixed(0)}s`, ...a);

const { chromium } = createRequire(import.meta.url)('playwright');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const page = await browser.newPage({ viewport: { width, height } });
  page.on('pageerror', (e) => console.log('page:', e.message));
  page.on('console', (m) => m.type() === 'error' && console.log('page:', m.text().slice(0, 600)));
  await page.addInitScript({ path: join(ROOT, 'tools/photo/take.js') });
  await page.goto(`http://localhost:${server.address().port}/?still=1&pixels=1&quality=best&${query}`);
  await page.waitForFunction(() => window.app?.gate && !app.gate.on && app.drawn > 1, null, { timeout: 240000, polling: 300 });
  say('the world is there');
  say(await page.evaluate(([fine, around]) => { app.renderer.setAnimationLoop(null); return window.photo.run(fine, around); }, [Number(flags.fine ?? 2), Number(flags.around ?? 160)]));
} finally { await browser.close(); server.close(); }

const python = process.env.BLENDER_PYTHON ?? 'python3';
const code = await new Promise((done) => spawn(python, [join(ROOT, 'blender/photo.py'), folder, resolve(out), `--samples=${flags.samples ?? 96}`, ...(flags.save ? ['--save'] : [])], { stdio: 'inherit' }).on('exit', done));
if (!flags.keep) rmSync(folder, { recursive: true, force: true });
say(code === 0 ? out : `Blender stopped (${code ?? 'killed, perhaps for lack of memory'})`);
process.exit(code ?? 1);
