import { DoubleSide, Mesh, MeshBasicMaterial, RingGeometry } from 'three';

/** A ring on the ground where the visitor is going. */
export class Mark {
  constructor(walker) {
    this.walker = walker;
    this.mesh = new Mesh(new RingGeometry(0.15, 0.2, 40).rotateX(-Math.PI / 2), new MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, side: DoubleSide, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 }));
    this.mesh.name = 'mark';
    this.mesh.renderOrder = 6;
    this.mesh.visible = false;
  }

  /** @param {Vector3 | null} place on the line */
  show(place) {
    if (!place) return;
    this.mesh.position.copy(place).y += 0.03;
    this.mesh.visible = true;
    this.mesh.updateMatrixWorld();
    this.age = 0;
  }

  update(dt) {
    const { mesh } = this, m = mesh.material;
    if (!mesh.visible) return;
    this.age += dt;
    m.opacity = Math.max(0, Math.min(1, m.opacity + (this.walker.path.length ? 6 : -4) * dt)) * 0.98;
    mesh.scale.setScalar(1 + 0.5 * Math.exp(-this.age * 7));
    if (m.opacity <= 0.01 && !this.walker.path.length) mesh.visible = false;
  }
}
