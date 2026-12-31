// Makes build/preview from dist for hosts that serve only common web file types:
// models (.glb) and data (.bin) are written as text (base64 with a length before it, inside JSON), and a few lines in the page turn them back
// piece by piece as they arrive, so that no more than the finished file ever lies in the memory.
// usage: npm run build && node tools/pack_preview.mjs
import { cpSync, readdirSync, readFileSync, rmSync, unlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const out = 'build/preview';
rmSync(out, { recursive: true, force: true });
cpSync('dist', out, { recursive: true });
for (const name of readdirSync(out, { recursive: true })) {
  if (!/\.(glb|bin)$/.test(name)) continue;
  const path = join(out, name), bytes = readFileSync(path);
  writeFileSync(`${path}.b.json`, `"${String(bytes.length).padStart(10, '0')}${bytes.toString('base64')}"`);
  unlinkSync(path);
}
const unpack = `<script>
{
  const plain = window.fetch.bind(window), value = new Uint8Array(128);
  [...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'].forEach((c, i) => { value[c.charCodeAt(0)] = i; });
  window.fetch = async (what, how) => {
    const url = what instanceof Request ? what.url : String(what);
    if (!/\\.(glb|bin)$/.test(url)) return plain(what, how);
    const answer = await plain(url + '.b.json');
    if (!answer.ok) return answer;
    const reader = answer.body.getReader();
    let bytes = null, head = '', to = 0, word = 0, n = 0;
    for (;;) {
      const { done, value: part } = await reader.read();
      if (done) break;
      let i = 0;
      for (; head.length < 11 && i < part.length; i += 1) head += String.fromCharCode(part[i]);
      if (head.length < 11) continue;
      bytes ??= new Uint8Array(Number(head.slice(1)));
      const { length } = part, end = bytes.length;
      for (; i < length && to < end; i += 1) {
        word = word << 6 | value[part[i]];
        if (++n === 4) {
          bytes[to] = word >> 16;
          if (to + 1 < end) bytes[to + 1] = word >> 8;
          if (to + 2 < end) bytes[to + 2] = word;
          to += 3;
          word = n = 0;
        }
      }
    }
    return new Response(bytes, { headers: { 'Content-Length': String(bytes.length) } });
  };
}
</script>
`;
const page = join(out, 'index.html');
writeFileSync(page, readFileSync(page, 'utf8').replace('  <script type="module"', `${unpack}  <script type="module"`));
