import { PerspectiveCamera } from 'three';

const PATIENCE = 25000;                  // milliseconds without any progress after which the view is opened all the same
const SIDES = [[0, 0], [Math.PI / 2, 0], [Math.PI, 0], [-Math.PI / 2, 0], [0, Math.PI / 2], [0, -Math.PI / 2]];

/** Covers the view until everything round the visitor stands, is on the graphics chip, and can be looked at without a stutter. */
export class Gate {
  constructor(app, box) {
    Object.assign(this, { app, box, bar: box.querySelector('progress'), line: box.querySelector('p'), on: true, step: 'files' });
    this.look = new PerspectiveCamera(90, 1, 0.3, 40000);
    this.look.rotation.order = 'YXZ';
  }

  say(text, share) {
    this.share = Math.max(this.share ?? 0, share);
    this.bar.value = this.share;
    const line = `${text} ${Math.floor(this.share * 100)}%`;
    if (this.line.textContent !== line) this.line.textContent = line;
  }

  /** While the files come in. @returns {() => void} call it when they are all there */
  files(store, total, share) {
    const show = () => this.say('読み込み中', share * Math.min(1, store.got / Math.max(total, store.asked)));
    const timer = this.timer = setInterval(show, 120);
    show();
    return () => { clearInterval(timer); this.from = share; this.build(); };
  }

  /** Nothing more comes: the last words on the cover. */
  fail() {
    clearInterval(this.timer);
    this.line.textContent = '読み込めませんでした。ページを開き直してください。';
  }

  /** Everything round the visitor has to be built (again). */
  close() {
    this.from = this.share = 0;
    this.build();
  }

  build() {
    this.on = true;
    this.step = 'build';
    this.most = this.quiet = this.turns = this.side = 0;
    this.warmed = false;
    this.least = Infinity;
    this.since = performance.now();
    this.box.classList.remove('done');
  }

  /** @param {number} left things still to build @param {boolean} ready @returns {boolean} the view is still covered */
  tick(left, ready) {
    const now = performance.now();
    if (this.step === 'build') {
      this.most = Math.max(this.most, left);
      if (left < this.least) { this.least = left; this.since = now; }
      this.say(this.from ? '街を組み立て中' : '準備中', this.from + (0.94 - this.from) * (this.most ? 1 - left / this.most : 0));
      this.quiet = ready && left === 0 ? this.quiet + 1 : 0;
      this.turns += 1;
      if (this.turns === 6) this.#warm().then(() => { this.warmed = true; });
      if (this.warmed && this.turns % 5 === 0) this.#turn();                   // what the chip has got leaves the memory of the page (see lean.js)
      if (this.quiet > 1 || now - this.since > PATIENCE) {
        this.step = 'wait';
        this.#warm().then(() => { this.side = 0; this.step = 'turn'; });
      }
      return true;
    }
    if (this.step === 'turn') {
      this.#turn();
      this.say(this.from ? '仕上げ中' : '準備中', 0.95 + 0.05 * this.side / SIDES.length);
      if (this.side === SIDES.length) this.step = 'open';
      return true;
    }
    if (this.step !== 'open') return true;
    this.on = false;
    requestAnimationFrame(() => { if (!this.on) this.box.classList.add('done'); });             // the first picture lies under it by then
    this.opened?.();
    return false;
  }

  /** One of six pictures all round, small and under the cover. */
  #turn() {
    const { renderer, scene, camera } = this.app, k = renderer.getPixelRatio(), { width, height } = renderer.domElement, side = Math.min(512, width, height) / k;
    const [yaw, pitch] = SIDES[this.side % SIDES.length];
    this.look.position.copy(camera.position);
    this.look.rotation.set(pitch, yaw, 0);
    renderer.setViewport(0, 0, side, side);
    renderer.render(scene, this.look);
    renderer.setViewport(0, 0, width / k, height / k);
    this.side += 1;
  }

  /** Lets the chip prepare all its programs at the same time. */
  async #warm() {
    const { renderer, scene, camera } = this.app;
    await Promise.race([renderer.compileAsync(scene, camera).catch(() => null), new Promise((done) => { setTimeout(done, 15000); })]);
  }
}
