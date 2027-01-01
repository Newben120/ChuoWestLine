import { Group, LinearFilter, LinearMipmapLinearFilter, MeshStandardMaterial, Sphere, SRGBColorSpace, TextureLoader, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'meshoptimizer';
import { finishes } from './finish.js';

// Stations, bridges and other sets built by blender/sets, loaded when the visitor comes near and shown cell by cell in the
// level that fits the distance.

const KEEP = 1.12;                       // a level is given up a little later than it is taken

export class Scenery {
  static async load(base, detail) {
    const list = await fetch(`${base}index.json`).then((r) => r.json());
    return new Scenery(base, list, detail);
  }

  /** @param {{reach: number[], scale: number}} detail reach: metres to the middle of a set within which it is fetched, and beyond which it is given up. Sets seen from farther than 3 km have their own; scale: of the distances at which the levels change. */
  constructor(base, list, detail) {
    Object.assign(this, { base, ...detail });
    this.group = new Group();
    this.group.name = 'sets';
    this.loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    this.sets = Object.entries(list).map(([name, info]) => ({ name, ...info, at: new Vector3(...info.origin), cells: null }));
    this.busy = 0;
  }

  async #fetch(set) {
    set.cells = [];
    this.busy += 1;
    try {
      const [{ scene }, map] = await Promise.all([
        this.loader.loadAsync(`${this.base}${set.name}.glb`),
        set.picture && new TextureLoader().loadAsync(`${this.base}${set.name}.webp`),
      ]);
      const wear = { ...finishes() };
      if (map) {
        Object.assign(map, { flipY: false, colorSpace: SRGBColorSpace, anisotropy: 8, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter });
        wear.picture = new MeshStandardMaterial({ map, vertexColors: true, roughness: 0.5 });
        wear.picture_cut = new MeshStandardMaterial({ map, vertexColors: true, roughness: 0.8, alphaTest: 0.5 });
      }
      set.own = [wear.picture, wear.picture_cut].filter(Boolean);
      const cells = new Map();
      for (const node of [...scene.children]) {
        const [, level, cell] = (node.userData.name ?? node.name).match(/_(\d+)_(m?-?\d+)$/);
        node.traverse((o) => {
          if (!o.isMesh) return;
          const name = o.material.name.slice(1);
          o.material = wear[name];
          o.castShadow = level !== '2' && name !== 'glass' && name !== 'glow';
          o.receiveShadow = name !== 'glow';
          o.geometry.computeBoundingSphere();
        });
        node.updateMatrixWorld(true);
        const c = cells.get(cell) ?? cells.set(cell, { levels: [], ball: new Sphere().makeEmpty(), now: -1 }).get(cell);
        node.traverse((o) => { if (o.isMesh) c.ball.union(o.geometry.boundingSphere.clone().applyMatrix4(o.matrixWorld)); });
        node.visible = false;
        c.levels[level] = node;
      }
      set.node = new Group();
      set.node.name = set.name;
      set.node.position.copy(set.at);
      for (const c of cells.values()) {
        c.ball.center.add(set.at);
        c.levels.forEach((n) => set.node.add(n));
      }
      set.cells = [...cells.values()];
      this.group.add(set.node);
      set.node.updateMatrixWorld(true);
    } catch (error) {
      console.warn(set.name, error);
      set.cells = null;
      set.failed = true;
    }
    this.busy -= 1;
  }

  tune(detail) { Object.assign(this, detail); }

  /** @param {Vector3} eye on the line @returns {boolean} everything near is there */
  update(eye) {
    for (const set of this.sets) {
      const d = set.at.distanceTo(eye);
      if (!set.cells) {
        if (d < (set.levels[2] > 3000 ? set.levels[2] : this.reach[0]) && !set.failed) this.#fetch(set);
        continue;
      }
      if (d > Math.max(this.reach[1], set.levels[2] > 3000 ? set.levels[2] * 1.2 : 0) && set.node) {
        set.node.traverse((o) => o.geometry?.dispose());
        set.own.forEach((m) => { m.map.dispose(); m.dispose(); });
        set.node.removeFromParent();
        set.cells = set.node = null;
        continue;
      }
      for (const c of set.cells) {
        const near = Math.max(0, c.ball.distanceToPoint(eye));
        let level = set.levels.findIndex((l, i) => near < l * (i < 2 ? this.scale : 1) * (c.now === i ? KEEP : 1));
        if (level < 0) level = 3;
        while (level < 3 && !c.levels[level]) level += 1;
        if (level === c.now) continue;
        if (c.levels[c.now]) c.levels[c.now].visible = false;
        if (c.levels[level]) c.levels[level].visible = true;
        c.now = level;
      }
    }
    this.left = this.busy;
    return this.busy === 0;
  }
}
