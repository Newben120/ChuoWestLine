import { DoubleSide, Mesh, MeshBasicMaterial, RingGeometry } from 'three';

/** A ring on the ground where the visitor is going. */
export class Mark {
  constructor() {
    this.feet = null;
    this.mesh = new Mesh(new RingGeometry(0.15, 0.2, 40).rotateX(-Math.PI / 2), new MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, side: DoubleSide, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 }));
    this.mesh.name = 'mark';
    this.mesh.renderOrder = 6;
    this.mesh.visible = false;
  }

  /** @param {Vector3 | null} place on the line, or in the frame of a car @param {import('./feet.js').Feet} feet who goes there @param {{position: Vector3, quaternion: Quaternion}} [car] */
  show(place, feet, car = null) {
    if (!place) return;
    Object.assign(this, { feet, car, place: place.clone() });
    this.place.y += car ? 0.012 : 0.03;
    this.#put();
    this.mesh.visible = true;
    this.age = 0;
  }

  #put() {
    const { mesh, car } = this;
    mesh.position.copy(this.place);
    if (car) { mesh.position.applyQuaternion(car.quaternion).add(car.position); mesh.quaternion.copy(car.quaternion); } else mesh.quaternion.identity();
  }

  update(dt) {
    const { mesh } = this, m = mesh.material;
    if (!mesh.visible) return;
    this.age += dt;
    const going = this.feet.path.length > 0;
    if (this.car) this.#put();
    m.opacity = Math.max(0, Math.min(1, m.opacity + (going ? 6 : -4) * dt)) * 0.98;
    mesh.scale.setScalar(1 + 0.5 * Math.exp(-this.age * 7));
    if (m.opacity <= 0.01 && !going) mesh.visible = false;
  }
}
