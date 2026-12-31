import { AlwaysStencilFunc, BufferAttribute, BufferGeometry, Group, Mesh, MeshBasicMaterial, NotEqualStencilFunc, ReplaceStencilOp } from 'three';

// Openings in the ground: stairs that go down from a platform. The ground is drawn last and leaves out every pixel on which
// the opening itself can be seen, so the ground needs no hole of its own.

const SEEN = 220;

/** The material of anything that must not fill an opening. */
export function leavesOpenings(m) {
  return Object.assign(m, { stencilWrite: true, stencilRef: 1, stencilFunc: NotEqualStencilFunc });
}

export class Pits {
  /** @param {{origin: number[], holes?: number[][][]}[]} sets of Scenery @param {Group} ground */
  constructor(sets, ground) {
    this.group = new Group();
    this.group.name = 'pits';
    this.group.renderOrder = 1;
    ground.renderOrder = 2;
    const mask = new MeshBasicMaterial({ colorWrite: false, depthWrite: false, stencilWrite: true, stencilRef: 1, stencilFunc: AlwaysStencilFunc, stencilZPass: ReplaceStencilOp });
    for (const set of sets) {
      if (!set.holes?.length) continue;
      const g = new BufferGeometry();
      g.setAttribute('position', new BufferAttribute(new Float32Array(set.holes.flat(2)), 3));
      g.setIndex(set.holes.flatMap((_, i) => [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2].map((k) => 4 * i + k)));       // seen from above whichever way it was laid out
      const m = new Mesh(g, mask);
      m.position.set(...set.origin);
      this.group.add(m);
    }
  }

  /** @param {import('three').Vector3} eye on the line */
  update(eye) {
    for (const m of this.group.children) m.visible = m.position.distanceTo(eye) < SEEN + 150;
  }
}
