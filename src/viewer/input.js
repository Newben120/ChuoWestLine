// Fingers, mouse and wheel on the picture. On a platform the left thumb walks (the stick appears where it touches), the rest of the
// screen turns the view, both at the same time; a tap on the ground walks there.

const RADIUS = 52;                       // pixels from the middle of the stick to its rim
const FOLLOW = 1.6;                      // the stick comes along when the thumb leaves it by this many radii
const GLIDE = 0.13;                      // seconds the view goes on turning after a swipe
const TURN = { touch: [0.0056, 0.0042], mouse: [0.0032, 0.0028] };        // radians for each pixel

export class Input {
  /** @param {HTMLElement} element @param {{walks: () => boolean, walk: (right: number, ahead: number) => void, turn: (x: number, y: number) => void, zoom: (f: number) => void, tap: (x: number, y: number) => void}} act */
  constructor(element, act) {
    Object.assign(this, { element, act, stick: document.getElementById('stick') });
    this.fingers = new Map();
    this.spread = 0;
    this.speed = [0, 0];
    const on = (type, f, options) => element.addEventListener(type, f, options);
    on('touchstart', (e) => e.preventDefault(), { passive: false });         // no going back by a swipe from the edge, no magnifier
    on('contextmenu', (e) => e.preventDefault());
    on('pointerdown', (e) => this.#down(e));
    on('pointermove', (e) => this.#move(e));
    on('pointerup', (e) => this.#up(e));
    on('pointercancel', (e) => this.#up(e, true));
    on('wheel', (e) => { e.preventDefault(); act.zoom(Math.exp(-e.deltaY * 0.0012)); }, { passive: false });
    addEventListener('blur', () => this.#drop());
    document.addEventListener('visibilitychange', () => { if (document.hidden) this.#drop(); });
  }

  #drop() {
    this.fingers.clear();
    this.#stand();
  }

  #look() { return [...this.fingers.values()].filter((f) => !f.walk); }

  #down(e) {
    if (e.button > 0) return;
    this.element.setPointerCapture(e.pointerId);
    const { innerWidth: w, innerHeight: h } = window, { clientX: x, clientY: y } = e;
    const walk = e.pointerType !== 'mouse' && this.act.walks() && x < w * 0.46 && y > h * (h > w ? 0.42 : 0.3) && ![...this.fingers.values()].some((f) => f.walk);
    this.fingers.set(e.pointerId, { walk, x, y, from: [x, y], at: [x, y], since: e.timeStamp, last: e.timeStamp, far: 0, turn: TURN[e.pointerType === 'mouse' ? 'mouse' : 'touch'] });
    this.spread = 0;
    if (!walk) this.speed = [0, 0];
  }

  #move(e) {
    const f = this.fingers.get(e.pointerId);
    if (!f) return;
    const dx = e.clientX - f.x, dy = e.clientY - f.y, dt = Math.max(1, e.timeStamp - f.last) / 1000;
    Object.assign(f, { x: e.clientX, y: e.clientY, last: e.timeStamp });
    f.far = Math.max(f.far, Math.hypot(f.x - f.from[0], f.y - f.from[1]));
    if (f.walk) { this.#push(f); return; }
    const look = this.#look();
    if (look.length === 2) {
      const now = Math.hypot(look[0].x - look[1].x, look[0].y - look[1].y);
      if (this.spread) this.act.zoom(now / this.spread);
      this.spread = now;
      return;
    }
    const x = dx * f.turn[0], y = dy * f.turn[1];
    if (f.turn === TURN.touch) this.speed = [x, y].map((v, i) => this.speed[i] * 0.6 + v / dt * 0.4);
    this.act.turn(x, y);
  }

  #push(f) {
    let x = f.x - f.at[0], y = f.y - f.at[1];
    const l = Math.hypot(x, y), most = RADIUS * FOLLOW;
    if (l > most) {
      f.at = [f.x - x / l * most, f.y - y / l * most];
      x *= most / l;
      y *= most / l;
    }
    x /= RADIUS;
    y /= RADIUS;
    if (f.far < 7) { x = y = 0; }                                          // may still become a tap
    const { style, classList, firstElementChild: knob } = this.stick, k = Math.max(1, Math.hypot(x, y));
    classList.add('held');
    style.left = `${f.at[0]}px`;
    style.top = `${f.at[1]}px`;
    knob.style.translate = `${x / k * RADIUS * 0.8}px ${y / k * RADIUS * 0.8}px`;
    classList.toggle('fast', k > 1.2);
    this.act.walk(x, -y);
  }

  #stand() {
    this.act.walk(0, 0);
    this.stick.classList.remove('held', 'fast');
    this.stick.removeAttribute('style');
    this.stick.firstElementChild.removeAttribute('style');
  }

  #up(e, broken) {
    const f = this.fingers.get(e.pointerId);
    if (!f) return;
    this.fingers.delete(e.pointerId);
    this.spread = 0;
    if (f.walk) this.#stand();
    if (e.timeStamp - f.last > 60) this.speed = [0, 0];                      // the finger had come to rest
    if (!broken && f.far < 8 && e.timeStamp - f.since < 320) this.act.tap(e.clientX, e.clientY);
  }

  /** Lets the view turn on for a moment after a swipe. */
  update(dt) {
    if (this.#look().length || !dt) return;
    const [x, y] = this.speed;
    if (Math.hypot(x, y) < 0.02) return;
    this.act.turn(x * dt, y * dt);
    this.speed = [x, y].map((v) => v * Math.exp(-dt / GLIDE));
  }
}
