// Makes build/preview from dist for hosts that serve only common web file types:
// models (.glb) and data (.bin) are written as JSON holding base64, and a few lines in the page turn them back.
// usage: npm run build && node tools/pack_preview.mjs
import { cpSync, readdirSync, readFileSync, rmSync, unlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const out = 'build/preview';
rmSync(out, { recursive: true, force: true });
cpSync('dist', out, { recursive: true });
for (const name of readdirSync(out, { recursive: true })) {
  if (!/\.(glb|bin)$/.test(name)) continue;
  const path = join(out, name);
  writeFileSync(`${path}.json`, JSON.stringify({ base64: readFileSync(path).toString('base64') }));
  unlinkSync(path);
}
const unpack = `<script>
{
  const plain = window.fetch.bind(window);
  window.fetch = async (what, how) => {
    const url = what instanceof Request ? what.url : String(what);
    if (!/\\.(glb|bin)$/.test(url)) return plain(what, how);
    const answer = await plain(url + '.json');
    if (!answer.ok) return answer;
    const text = atob((await answer.json()).base64);
    const bytes = new Uint8Array(text.length);
    for (let i = 0; i < text.length; i += 1) bytes[i] = text.charCodeAt(i);
    return new Response(bytes, { headers: { 'Content-Length': String(bytes.length) } });
  };
}
</script>
`;
const page = join(out, 'index.html');
writeFileSync(page, readFileSync(page, 'utf8').replace('  <script type="module"', `${unpack}  <script type="module"`));
