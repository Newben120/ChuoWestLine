// Shrinks build/sets/*.glb (blender/sets) for the page and writes public/sets with a list of them.
// usage: node tools/pack_sets.mjs [name ...]
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';

const FROM = 'build/sets', TO = 'public/sets';
mkdirSync(TO, { recursive: true });
const made = {};
const names = process.argv.slice(2).length ? process.argv.slice(2) : readdirSync(FROM).filter((n) => n.endsWith('.glb')).map((n) => n.slice(0, -4));
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
for (const name of names) {
  const doc = await io.read(`${FROM}/${name}.glb`);
  for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
    if (!/^=(picture|floor)/.test(p.getMaterial()?.getName())) p.setAttribute('TEXCOORD_0', null);         // only pictures and drawn floors need places
  }
  await doc.transform(weld(), dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.MESH] }), prune({ keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 8, quantizeTexcoord: 14, quantizeColor: 8 }));
  await io.write(`${TO}/${name}.glb`, doc);
  const info = JSON.parse(readFileSync(`${FROM}/${name}.json`));
  if (info.picture) copyFileSync(`${FROM}/${name}.webp`, `${TO}/${name}.webp`);
  made[name] = info;
  console.log(name, `${(statSync(`${TO}/${name}.glb`).size / 1024).toFixed(0)} KB`);
}
const list = { ...(existsSync(`${TO}/index.json`) ? JSON.parse(readFileSync(`${TO}/index.json`)) : {}), ...made };
writeFileSync(`${TO}/index.json`, `${JSON.stringify(Object.fromEntries(Object.entries(list).sort()), null, 1)}\n`);
