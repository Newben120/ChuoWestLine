import { Group, MeshStandardMaterial, Vector3 } from 'three';
import { Consist } from './consist.js';

// Trains that stand in the depot all day (data/depot.json). They never move, so their places are worked out once; which car is
// shown how is settled a few times a second: a few light models, and painted boxes for the rest.

const SIGHT = 4500;

/** A track as a way that leads toward Nakatsugawa. */
function way(line, id) {
  const track = line.tracks.get(id), a = track.at(0), b = track.at(track.length);
  const { main } = line;
  const back = main.nearest(a.x, a.z).s > main.nearest(b.x, b.z).s;
  return {
    place(s) {
      const p = main.at(s);
      let d = track.nearest(p.x, p.z).s;
      for (let k = 0; k < 3; k++) {                                       // straight across the line
        const q = track.at(d);
        d -= ((q.x - p.x) * p.tx + (q.z - p.z) * p.tz) * Math.sign(q.tx * p.tx + q.tz * p.tz);
      }
      return back ? track.length - d : d;
    },
    at(d) {
      const p = track.at(back ? track.length - d : d);
      if (back) { p.tx *= -1; p.ty *= -1; p.tz *= -1; p.roll *= -1; }
      return p;
    },
    curvature: () => 0,                                                   // nothing leans here
  };
}

export class Parked {
  /** @param {{near: number, most: number}} sight metres up to which a car is a light model, and how many at most */
  constructor(line, stocks, data, motion, sight) {
    Object.assign(this, { line, stocks, sight });
    this.group = new Group();
    this.group.name = 'parked';
    this.cars = [];
    for (const { track, from, units } of data.trains) {
      const path = way(line, track);
      const consist = new Consist(units.map((u) => ({ stock: data.units[u][0], cars: [...data.units[u][1]].reverse() })).reverse(), stocks, motion);
      consist.place(path, path.place(from) + consist.total);
      for (const c of consist.cars) this.cars.push({ stock: c.unit.stock, car: c.index, matrix: c.matrix, position: c.position, quaternion: c.quaternion, body: null });
    }
    this.middle = this.cars.reduce((v, c) => v.addScaledVector(c.position, 1 / this.cars.length), new Vector3());
    this.blank = new MeshStandardMaterial({ color: 0x0a0b0c, roughness: 0.25 });   // displays that are switched off
    this.spare = [];
    this.seen = [];
    this.awake = false;
    this.wait = 0;
  }

  #dress(c) {
    const at = this.spare.findIndex((b) => b.stock === c.stock && b.index === c.car);
    c.body = at >= 0 ? this.spare.splice(at, 1)[0] : c.stock.make(c.car);
    c.body.signs.forEach((m) => { m.material = this.blank; });
    c.body.root.position.copy(c.position);
    c.body.root.quaternion.copy(c.quaternion);
    c.body.root.visible = true;
    this.group.add(c.body.root);
  }

  /** After Fleet.update, which clears the boxes. @param {Vector3} eye on the line */
  update(dt, eye) {
    if (this.middle.distanceTo(eye) > SIGHT) {
      if (!this.awake) return;
      this.awake = false;
      for (const c of this.cars) if (c.body) { c.body.dispose(); c.body = null; }
      for (const b of this.spare.splice(0)) b.dispose();
      return;
    }
    this.wait -= dt;
    if (this.wait <= 0 || !this.awake) {
      this.wait = 0.3;
      this.awake = true;
      const { near, most } = this.sight;
      const list = this.cars.map((c) => ({ c, d: c.position.distanceTo(eye) - (c.body ? 4 : 0) })).sort((a, b) => a.d - b.d);
      const full = new Set(list.slice(0, most).filter((q) => q.d < near).map((q) => q.c));
      for (const c of this.cars) if (c.body && !full.has(c)) { c.body.root.visible = false; this.spare.push(c.body); c.body = null; }
      for (const c of full) if (!c.body) this.#dress(c);
      this.seen = list.filter((q) => !full.has(q.c)).map((q) => q.c);
    }
    for (const c of this.seen) c.stock.putFar(c.car, c.matrix);
  }
}
