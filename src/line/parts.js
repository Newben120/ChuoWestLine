import { BufferAttribute, Color, FileLoader, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshStandardMaterial, NoColorSpace, RepeatWrapping, SRGBColorSpace, TextureLoader } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/** Parts built by blender/build.py: one node per part in each file of public/parts. */
export class Parts {
  constructor(base) {
    this.base = base;
    this.nodes = new Map();
    this.plain = new Map();
    this.coat = new MeshStandardMaterial({ vertexColors: true, roughness: 0.84 });
  }

  /** @param {string} base folder of the parts @param {string[]} groups */
  static async load(base, groups) {
    const parts = new Parts(base);
    const loader = new GLTFLoader();
    const text = new FileLoader().setResponseType('json');
    [parts.track] = await Promise.all([
      text.loadAsync(`${base}track.json`),
      ...groups.map(async (g) => {
        const { scene } = await loader.loadAsync(`${base}${g}.glb`);
        for (const node of [...scene.children]) parts.nodes.set(node.name, node);
      }),
    ]);
    return parts;
  }

  /** Loads a picture that repeats. */
  picture(name, { srgb = true, anisotropy = 8 } = {}) {
    return Object.assign(new TextureLoader().load(`${this.base}${name}`), {
      colorSpace: srgb ? SRGBColorSpace : NoColorSpace, wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, anisotropy,
    });
  }

  /** The part as one mesh with the colours of its materials written to its corners: one draw call, for parts used in great numbers. */
  merged(name) {
    if (!this.plain.has(name)) {
      const list = [];
      this.nodes.get(name).updateMatrixWorld(true);
      this.nodes.get(name).traverse((o) => {
        if (!o.isMesh) return;
        const g = o.geometry.clone();
        const count = g.attributes.position.count;
        const from = g.attributes.color;
        const c = o.material.color ?? new Color(1, 1, 1);
        const color = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) color.set([c.r * (from?.getX(i) ?? 1), c.g * (from?.getY(i) ?? 1), c.b * (from?.getZ(i) ?? 1)], i * 3);
        for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
        g.setAttribute('color', new BufferAttribute(color, 3));
        list.push(g);
      });
      this.plain.set(name, mergeGeometries(list));
    }
    return this.plain.get(name);
  }

  /** The part with its own materials. */
  clone(name) {
    const node = this.nodes.get(name).clone(true);
    node.traverse((o) => { if (o instanceof Mesh) o.castShadow = o.receiveShadow = true; });
    return node;
  }
}
