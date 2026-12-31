// Lists the poles of the overhead line, for whoever builds a station or a bridge: node tools/poles.mjs 8240 8460
// s and off are measured along the down track (off: + = left), up from its rail level.
import { readFileSync } from 'node:fs';
import { MeshStandardMaterial } from 'three';
import { Line } from '../src/line/line.js';
import { Catenary } from '../src/line/catenary.js';
import { left } from '../src/line/track.js';

const read = (name) => JSON.parse(readFileSync(new URL(`../data/${name}.json`, import.meta.url)));
const [a, b] = process.argv.slice(2).map(Number);
const line = new Line(read('route'), read('section'), read('operation'), read('structures'));
const { supports } = new Catenary(line, { coat: new MeshStandardMaterial() }, read('catenary'));
for (const u of supports) {
  if (u.s < a || u.s > b) continue;
  const poles = u.list.filter(([name]) => name.startsWith('pole')).map(([name, m]) => `${name.slice(5)} off ${(m.elements[12] * u.f.lx + m.elements[14] * u.f.lz).toFixed(2)}`);
  console.log(`s ${u.s} ${u.groups.map((g) => g.kind).join(' + ')}: ${poles.join(', ') || 'no pole'}; tracks ${u.groups.flatMap((g) => g.tracks).map((q) => `${q.t.id} ${q.off.toFixed(2)}`).join(', ')}`);
}
