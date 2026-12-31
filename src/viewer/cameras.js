import { MathUtils, Quaternion, Vector3 } from 'three';
import { left } from '../line/track.js';

const UP = new Vector3(0, 1, 0);
const SIDEWAYS = new Vector3(1, 0, 0);
const TURN = new Quaternion();

/** Points of view. `eye` is a place on the line; `room` tells the exposure. */
export class Cameras {
  constructor(app, element) {
    this.app = app;
    this.eye = new Vector3();
    this.shade = new Vector3();
    this.reach = 70;
    this.room = 'out';
    this.car = null;
    this.changed = () => {};
    this.orbit = { yaw: 2.62, pitch: 0.1, far: 34 };
    this.look = { yaw: 0, pitch: 0, zoom: 1 };
    this.views = {
      walk: { label: 'ホーム', update: () => this.#walk() },
      out: { label: '外', update: () => this.#orbit() },
      cab: { label: '前面展望', room: 'cab', update: () => this.#seat(app.lead, [-0.86, 2.68, 8.93], 0.03, -0.06, 56) },
      desk: { label: '運転台', room: 'cab', update: () => this.#seat(app.lead, [0.56, 2.9, 8.36], 0.13, -0.24, 62) },
      window: { label: '車窓', room: 'saloon', update: () => this.#seat(app.seat, [0.72, 2.62, -0.05], Math.PI / 2, -0.05, 62) },
      side: { label: '線路際', update: () => this.#side() },
      top: { label: '上空', update: () => this.#top() },
    };
    this.fixed = null;                                                     // { eye, to, fov } on the line: a camera anywhere, for pictures
    this.#input(element);
  }

  use(id) {
    this.id = this.views[id] ? id : 'out';
    this.room = this.views[this.id].room ?? 'out';
    Object.assign(this.look, { yaw: 0, pitch: 0, zoom: 1 });
    this.spot = null;
    this.heading = this.lift = undefined;
    this.app.walker.active = this.id === 'walk';
    this.changed(this.id);
  }

  /** The car the visitor sits in, once it is there. */
  enter(car) {
    if (car === this.car) return;
    this.car?.setInside(false);
    this.car = car;
    car?.setInside(true);
  }

  update(dt) {
    const { camera } = this.app;
    this.dt = dt;
    camera.near = this.room === 'out' ? (this.id === 'walk' ? 0.15 : 0.3) : 0.08;
    if (this.fixed) this.#stand(this.fixed); else this.views[this.id].update();
    camera.updateProjectionMatrix();
    return this;
  }

  #stand({ eye, to, fov = 50 }) {
    const { camera } = this.app;
    this.eye.copy(eye);
    camera.fov = fov;
    camera.up.copy(UP);
    camera.position.set(0, 0, 0);
    camera.lookAt(to.x - eye.x, to.y - eye.y, to.z - eye.z);
    this.shade.copy(to).sub(eye).normalize().multiplyScalar(45).add(eye);
    this.reach = 80;
  }

  #walk() {
    const { camera, walker } = this.app;
    walker.update(this.dt);
    this.eye.copy(walker.eye);
    const { yaw, pitch, zoom } = walker.look;
    camera.fov = 58 / zoom;
    camera.up.copy(UP);
    camera.position.set(0, 0, 0);
    camera.lookAt(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
    this.shade.set(this.eye.x + Math.sin(yaw) * 32, this.eye.y, this.eye.z + Math.cos(yaw) * 32);
    this.reach = 70;
  }

  #orbit() {
    const { camera, service } = this.app;
    const { consist } = service;
    const lead = consist.path.at(service.dir > 0 ? consist.front - 18 : consist.front - consist.total + 18);
    const heading = Math.atan2(lead.tx, lead.tz) + (service.dir > 0 ? 0 : Math.PI);
    this.heading = this.heading === undefined ? heading : this.heading + Math.atan2(Math.sin(heading - this.heading), Math.cos(heading - this.heading)) * Math.min(1, this.dt * 1.5 + (this.dt ? 0 : 1));
    const { yaw, pitch, far } = this.orbit;
    const a = this.heading + yaw - Math.PI;
    this.eye.set(lead.x + Math.sin(a) * Math.cos(pitch) * -far, lead.y + 1.7 + Math.sin(pitch) * far, lead.z + Math.cos(a) * Math.cos(pitch) * -far);
    const target = lead.y + 1.7;
    let lift = this.eye.y;
    for (const t of [0.3, 0.45, 0.6, 0.8, 1]) {                          // over the edge of a cutting, not through the ground
      const h = this.app.ground.height(lead.x + (this.eye.x - lead.x) * t, lead.z + (this.eye.z - lead.z) * t);
      if (h !== null) lift = Math.max(lift, target + (h + 0.9 - target) / t);
    }
    this.lift = this.lift === undefined || !this.dt ? lift : this.lift + (lift - this.lift) * Math.min(1, this.dt * 3);
    this.eye.y = Math.max(this.eye.y, this.lift);
    camera.fov = 45;
    camera.up.copy(UP);
    camera.position.set(0, 0, 0);
    camera.lookAt(lead.x - this.eye.x, lead.y + 1.7 - this.eye.y, lead.z - this.eye.z);
    this.shade.set(lead.x, lead.y, lead.z);
    this.reach = Math.min(110, 50 + far * 0.5);
  }

  /** A place in a car, given for a cab at the Nakatsugawa end. @param {{pose: object, back: boolean}} seat @param {number[]} at frame of the car @param {number} yaw 0 = toward the front, + = left */
  #seat({ pose, back }, at, yaw, pitch, fov) {
    const { camera } = this.app;
    this.eye.set(back ? -at[0] : at[0], at[1], back ? -at[2] : at[2]).applyQuaternion(pose.quaternion).add(pose.position);
    camera.fov = fov / this.look.zoom;
    camera.quaternion.copy(pose.quaternion)
      .multiply(TURN.setFromAxisAngle(UP, (back ? 0 : Math.PI) + yaw + this.look.yaw))
      .multiply(TURN.setFromAxisAngle(SIDEWAYS, pitch + this.look.pitch));
    const ahead = new Vector3(0, 0, -1).applyQuaternion(camera.quaternion).setY(0).normalize();
    this.shade.copy(this.eye).addScaledVector(ahead, 45);
    this.reach = 75;
  }

  #side() {
    const { camera, service } = this.app;
    const set = service.consist;
    const nose = service.dir > 0 ? set.front : set.front - set.total;
    const gone = this.spot && (nose - this.spot.d) * service.dir;
    if (!this.spot || gone > 190 || gone < -420) {
      const d = MathUtils.clamp(nose + 170 * service.dir, 5, set.path.length - 5);
      const p = set.path.at(d);
      const [lx, lz] = left(p);
      const side = [1, -1].map((k) => [k, Math.min(...[...this.app.line.tracks.values()].map((t) => t.nearest(p.x + lx * k * 6.4, p.z + lz * k * 6.4).distance))]).sort((a, b) => b[1] - a[1])[0][0];
      const { line } = this.app;
      const s = line.main.nearest(p.x, p.z).s;
      const hall = line.section.stations.some((q) => q.platforms.some((f) => s > f.body[0] - 3 && s < f.body[1] + 3));
      const off = hall ? 3.4 : 6.6;                                       // in a station the visitor stands on the platform
      this.spot = { d, eye: new Vector3(p.x + lx * side * off, p.y + (hall ? 2.75 : 1.5), p.z + lz * side * off) };
    }
    this.eye.copy(this.spot.eye);
    const near = set.path.at(MathUtils.clamp(this.spot.d, Math.min(nose, nose - set.total * service.dir), Math.max(nose, nose - set.total * service.dir)));
    camera.fov = 48 / this.look.zoom;
    camera.up.copy(UP);
    camera.position.set(0, 0, 0);
    const target = new Vector3(near.x, near.y + 1.9, near.z).sub(this.eye);
    if (target.length() < 14) target.set(...(() => { const p = set.path.at(this.spot.d - 14 * service.dir); return [p.x - this.eye.x, p.y + 1.9 - this.eye.y, p.z - this.eye.z]; })());
    camera.lookAt(target);
    camera.rotateY(this.look.yaw);
    camera.rotateX(this.look.pitch);
    this.shade.copy(this.eye).add(target.clampLength(0, 40));
    this.reach = 80;
  }

  #top() {
    const { camera, service } = this.app;
    const p = service.consist.middle();
    this.eye.set(p.x, p.y + 420 / this.look.zoom, p.z + 0.01);
    camera.fov = 45;
    camera.up.set(0, 0, -1);
    camera.position.set(0, 0, 0);
    camera.lookAt(0, -1, 0);
    this.shade.set(p.x, p.y, p.z);
    this.reach = 260;
  }

  #input(element) {
    const fingers = new Map();
    let spread = 0;
    const zoom = (f) => {
      if (this.id === 'walk') this.app.walker.look.zoom = MathUtils.clamp(this.app.walker.look.zoom * f, 0.8, 8);
      else if (this.id === 'out') this.orbit.far = MathUtils.clamp(this.orbit.far / f, 7, 900);
      else this.look.zoom = MathUtils.clamp(this.look.zoom * f, this.id === 'top' ? 0.15 : 0.6, this.id === 'top' ? 6 : 6);
    };
    element.addEventListener('pointerdown', (e) => {
      element.setPointerCapture(e.pointerId);
      fingers.set(e.pointerId, [e.clientX, e.clientY]);
      spread = 0;
    });
    element.addEventListener('pointermove', (e) => {
      const was = fingers.get(e.pointerId);
      if (!was) return;
      const dx = e.clientX - was[0], dy = e.clientY - was[1];
      fingers.set(e.pointerId, [e.clientX, e.clientY]);
      if (fingers.size === 2) {
        const [a, b] = [...fingers.values()];
        const now = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (spread) zoom(now / spread);
        spread = now;
        return;
      }
      if (this.id === 'walk') {
        const { look } = this.app.walker;
        look.yaw += dx * 0.0032 / look.zoom;
        look.pitch = MathUtils.clamp(look.pitch + dy * 0.0028 / look.zoom, -1.2, 1.2);
      } else if (this.id === 'out') {
        this.orbit.yaw -= dx * 0.005;
        this.orbit.pitch = MathUtils.clamp(this.orbit.pitch + dy * 0.004, 0.0, 1.5);
      } else {
        this.look.yaw += dx * 0.0032 / this.look.zoom;
        this.look.pitch = MathUtils.clamp(this.look.pitch + dy * 0.0028 / this.look.zoom, -0.9, 0.9);
      }
    });
    for (const type of ['pointerup', 'pointercancel']) element.addEventListener(type, (e) => { fingers.delete(e.pointerId); spread = 0; });
    element.addEventListener('wheel', (e) => {
      e.preventDefault();
      zoom(Math.exp(-e.deltaY * 0.0012));
    }, { passive: false });
  }
}
