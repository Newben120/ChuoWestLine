import { Matrix4, Quaternion, Vector3 } from 'three';

const FROM = new Matrix4(), X = new Vector3(), Y = new Vector3(), Z = new Vector3();
const TURN = new Quaternion();

/** Lays the cars of a formation on a path, each carried by its two bogies. */
export class TrainSet {
  /** @param {import('../../vendor/k20/vehicle/index.js').Formation} formation @param {{length?: number, centres?: number}} size metres */
  constructor(formation, { length = 20, centres = 13.8 } = {}) {
    this.formation = formation;
    this.length = length;
    this.centres = centres;
    this.count = formation.definition.cars.length;
    this.total = this.count * length;
    this.shake = 0;
  }

  /** @param {Path} path @param {number} front place of the end on the Nakatsugawa side, metres along the path */
  place(path, front) {
    this.path = path;
    this.front = front;
    const { cars } = this.formation;
    const half = this.centres / 2;
    for (const car of cars) {
      const mid = front - (car.def.index - 0.5) * this.length;
      const a = path.at(mid + half), b = path.at(mid - half);
      const roll = (a.roll + b.roll) / 2;
      Z.set(a.x - b.x, a.y - b.y, a.z - b.z).normalize();
      X.set(Z.z, 0, -Z.x).normalize();
      Y.crossVectors(Z, X);
      const yaw = Math.atan2(Z.x, Z.z);
      TURN.setFromAxisAngle(Z, -roll);                       // positive roll raises the right side
      car.root.quaternion.setFromRotationMatrix(FROM.makeBasis(X, Y, Z)).premultiply(TURN);
      car.root.position.set((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2);
      for (const [i, p] of [[1, a], [2, b]]) {
        const turn = Math.atan2(p.tx, p.tz) - yaw;
        car.setBogieYaw(i, Math.atan2(Math.sin(turn), Math.cos(turn)));
      }
    }
    for (const car of cars) {
      car.root.updateMatrixWorld(true);
      if (car.saloon?.root.visible) {
        car.saloon.uniforms.carInverse.value.copy(car.root.matrixWorld).invert();
        for (const zone of Object.values(car.saloon.zones)) zone.probeTurn?.value.setFromMatrix4(car.root.matrixWorld);
      }
    }
  }

  /** Middle of the train on the ground of the line. */
  middle(out = {}) {
    return this.path.at(this.front - this.total / 2, out);
  }
}

