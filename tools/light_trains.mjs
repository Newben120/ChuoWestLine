// Light models of the trains (public/trains): node tools/light_trains.mjs [k20] [a4]
// 383系 comes from exports/phase25 of the repository 383-Tokai, checked out next to this one; nothing is changed there.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createServer } from 'vite';

const { chromium } = createRequire(import.meta.url)('playwright');
const names = process.argv.slice(2).length ? process.argv.slice(2) : ['k20', 'a4'];
const from = new URL('../../383-Tokai/exports/phase25/', import.meta.url).pathname;
const to = new URL('../public/trains/', import.meta.url).pathname;
mkdirSync(to, { recursive: true });
const server = await createServer({ server: { port: 5199 }, logLevel: 'error' });
await server.listen();
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
await Promise.all(names.map(async (name) => {
  const page = await browser.newPage();
  page.on('pageerror', (e) => console.log(name, String(e.stack)));
  page.on('console', (m) => m.type() === 'error' && console.log(name, m.text()));
  await page.route('**/383/*', (r) => r.fulfill({ body: readFileSync(from + new URL(r.request().url()).pathname.split('/').pop()), contentType: 'model/gltf-binary' }));
  await page.goto('http://localhost:5199/tools/light/index.html');
  await page.waitForFunction('window.ready');
  const r = await page.evaluate((n) => window.bake(n), name);
  r.tell.forEach((t) => console.log(name, JSON.stringify(t)));
  writeFileSync(`${to}${name}.json`, r.json);
  writeFileSync(`${to}${name}.bin`, Buffer.from(r.bin, 'base64'));
  writeFileSync(`${to}${name}.webp`, Buffer.from(r.atlas, 'base64'));
  writeFileSync(`${to}${name}_far.webp`, Buffer.from(r.far, 'base64'));
}));
await browser.close();
await server.close();
