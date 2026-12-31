import { BufferAttribute, Matrix4, Mesh, MeshStandardMaterial } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// The full model of K20 comes in hundreds of small meshes, each of which is a draw call of its own. Those that never move against
// each other are joined here, without a change to what is seen: plain materials become numbers at the corners.

const MOVES = /^(door_|bogie_|axle_|coupler_|crew_door|front_gangway_door|gangway_door|interior_provisional|display_|lamp_|side_lamp)/;
const PLAIN = ['map', 'normalMap', 'bumpMap', 'roughnessMap', 'metalnessMap', 'emissiveMap', 'aoMap', 'alphaMap', 'lightMap'];

const plains = new Map();

function plain(side) {
  if (!plains.has(side)) {
    const m = new MeshStandardMaterial({ name: 'welded', vertexColors: true, side });
    m.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 finish;\nvarying vec2 vFinish;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvFinish = finish;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vFinish;')
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vFinish.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vFinish.y;');
    };
    m.customProgramCacheKey = () => 'welded';
    plains.set(side, m);
  }
  return plains.get(side);
}

const isPlain = (m) => m.type === 'MeshStandardMaterial' && !m.transparent && !m.alphaTest && !m.wireframe && !m.flatShading && !m.polygonOffset && !m.emissive.getHex() && !m.name.startsWith('mat_interior_') && PLAIN.every((k) => !m[k]) && !Object.hasOwn(m, 'onBeforeCompile');

/** @param {import('three').Object3D} root of a car @param {Iterable<import('three').Material>} [keep] materials whose meshes stay as they are */
export function weld(root, keep = []) {
  const kept = new Set(keep), sets = new Map(), inverse = new Map();
  root.updateMatrixWorld(true);
  const walk = (o, mover) => {
    const own = MOVES.test(o.name) && !(o.isMesh && o.name.startsWith(`${o.parent?.name}_`)) ? o : mover;      // the loader numbers the pieces of a node after it
    if (o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && !Array.isArray(o.material) && !kept.has(o.material) && !o.morphTargetInfluences && o.visible) {
      const flat = isPlain(o.material);
      const names = Object.keys(o.geometry.attributes).filter((k) => !flat || k === 'position' || k === 'normal').sort().join();
      const key = [own.uuid, flat ? `plain${o.material.side}` : o.material.uuid, names, o.castShadow, o.renderOrder].join('|');
      if (!sets.has(key)) sets.set(key, { own, flat, list: [] });
      sets.get(key).list.push(o);
    }
    for (const c of o.children) walk(c, own);
  };
  walk(root, root);
  let before = 0, after = 0;
  for (const { own, flat, list } of sets.values()) {
    before += list.length;
    after += 1;
    if (list.length < 2) continue;
    if (!inverse.has(own)) inverse.set(own, own.matrixWorld.clone().invert());
    const parts = list.map((o) => {
      const g = o.geometry.clone(), n = g.attributes.position.count, tint = o.geometry.attributes.color;
      for (const [k, a] of Object.entries(g.attributes)) {                   // packed numbers cannot be moved as they are
        const values = new Float32Array(n * a.itemSize);
        for (let i = 0; i < n; i++) for (let j = 0; j < a.itemSize; j++) values[i * a.itemSize + j] = a.getComponent(i, j);
        g.setAttribute(k, new BufferAttribute(values, a.itemSize));
      }
      g.applyMatrix4(new Matrix4().multiplyMatrices(inverse.get(own), o.matrixWorld));
      if (flat) {
        for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
        const { color: c, roughness, metalness, vertexColors } = o.material;
        const color = new Float32Array(n * 3), finish = new Float32Array(n * 2);
        for (let i = 0; i < n; i++) {
          color.set(vertexColors && tint ? [c.r * tint.getX(i), c.g * tint.getY(i), c.b * tint.getZ(i)] : [c.r, c.g, c.b], i * 3);
          finish.set([roughness, metalness], i * 2);
        }
        g.setAttribute('color', new BufferAttribute(color, 3));
        g.setAttribute('finish', new BufferAttribute(finish, 2));
      }
      if (!g.index) g.setIndex(Array.from({ length: n }, (_, i) => i));
      return g;
    });
    const geometry = mergeGeometries(parts);
    parts.forEach((g) => g.dispose());
    if (!geometry) { after += list.length - 1; continue; }
    const [first] = list;
    const mesh = new Mesh(geometry, flat ? plain(first.material.side) : first.material);
    Object.assign(mesh, { name: 'welded', castShadow: first.castShadow, receiveShadow: first.receiveShadow, renderOrder: first.renderOrder });
    for (const o of list) {
      if (o.children.length || o === own) o.layers.mask = 0; else o.removeFromParent();      // a node with something below it stays, unseen
    }
    own.add(mesh);
    mesh.updateMatrixWorld(true);
  }
  return [before, after];
}
