import { Vector3 } from 'three';
import { Ambience } from './ambience.js';
import { Bells } from './bells.js';
import { makeSlide, makeSteps } from './steps.js';

// Doors (recordings of the set K20, 211-5000-Tokai), the signal to start (recording given by the user) and, as stand-ins made from
// numbers, the rushing of the wheels, footsteps (steps.js) and the air round the line (ambience.js).

const FILES = { open: 'k20/sound/door_open.mp3', close: 'k20/sound/door_close.mp3', chime: 'k20/sound/door_chime.mp3', buzzer: 'sound/buzzer.mp3' };

export class Sound {
  constructor(base) {
    this.base = base;
    this.beat = 0.46;
    this.on = true;
    const wake = () => {
      if (!this.on) return;
      this.#ready();
      if (this.context.state === 'suspended') this.context.resume();
    };
    for (const type of ['pointerup', 'keydown']) addEventListener(type, wake);
  }

  #ready() {
    if (this.context) return;
    const c = this.context = new (window.AudioContext ?? window.webkitAudioContext)();
    this.out = new GainNode(c, { gain: 0.9 });
    const limit = new DynamicsCompressorNode(c, { threshold: -10, ratio: 8 });
    this.out.connect(limit).connect(c.destination);
    this.buffers = {};
    for (const [name, file] of Object.entries(FILES)) {
      fetch(this.base + file).then((r) => r.arrayBuffer()).then((b) => c.decodeAudioData(b)).then((b) => { this.buffers[name] = b; }).catch(() => {});
    }
    const noise = new AudioBuffer({ length: c.sampleRate * 4, sampleRate: c.sampleRate });
    const data = noise.getChannelData(0);
    let low = 0;
    for (let i = 0; i < data.length; i++) {
      low += ((Math.random() * 2 - 1) - low) * 0.12;
      data[i] = low * 2.4;
    }
    const source = new AudioBufferSourceNode(c, { buffer: noise, loop: true });
    this.tone = new BiquadFilterNode(c, { type: 'lowpass', frequency: 200 });
    this.rush = new GainNode(c, { gain: 0 });
    source.connect(this.tone).connect(this.rush).connect(this.out);
    source.start();
    this.steps = makeSteps(c);
    this.slides = [makeSlide(c, false), makeSlide(c, true)];
    this.air = new Ambience(c, this.out);
    this.bells = new Bells(c, this.out, this.beat);
  }

  setOn(on) {
    this.on = on;
    if (on) this.#ready();
    if (this.context) this.context[on ? 'resume' : 'suspend']();
  }

  /** @param {'open' | 'close' | 'chime' | 'buzzer'} name @param {number} distance metres from the ear @param {{walls?: number, delay?: number}} options walls: 0 = heard freely, 1 = from behind a wall */
  play(name, distance, { walls = 0, delay = 0, gain = 1, from = 0 } = {}) {
    const c = this.context;
    if (!this.on || !c || !this.buffers[name] || distance > 220) return;
    const source = new AudioBufferSourceNode(c, { buffer: this.buffers[name] });
    const level = new GainNode(c, { gain: gain * (1 - 0.65 * walls) * 3 / (3 + 0.7 * Math.max(distance - 3, 0)) });
    const tone = new BiquadFilterNode(c, { type: 'lowpass', frequency: walls ? 1100 : 18000, Q: 0.4 });
    source.connect(tone).connect(level).connect(this.out);
    source.start(c.currentTime + delay + distance / 343, from);
  }

  /** A step of the visitor. @param {{ground: string, pace: number, foot: number}} step foot: -1 left, 1 right */
  step({ ground, pace, foot }) {
    const c = this.context;
    if (!this.on || !c) return;
    const list = this.steps[ground];
    let i = Math.floor(Math.random() * (list.length - 1));
    if (i >= this.lastStep) i += 1;                                          // never the same one twice
    this.lastStep = i;
    const source = new AudioBufferSourceNode(c, { buffer: list[i], playbackRate: 0.94 + Math.random() * 0.12 });
    const loud = (0.32 + 0.13 * Math.min(pace, 4)) * (0.85 + Math.random() * 0.3);
    source.connect(new GainNode(c, { gain: loud })).connect(new StereoPannerNode(c, { pan: foot * 0.12 })).connect(this.out);
    source.start();
  }

  /** The door to the next car. @param {boolean} open */
  slide(open) {
    const c = this.context;
    if (!this.on || !c) return;
    const source = new AudioBufferSourceNode(c, { buffer: this.slides[Number(open)], playbackRate: 0.95 + Math.random() * 0.1 });
    source.connect(new GainNode(c, { gain: open ? 0.4 : 0.26 })).connect(this.out);
    source.start();
  }

  /** The air round the visitor. @see Ambience.update */
  around(dt, place, air) {
    if (!this.on || !this.air || this.context.state !== 'running') return;
    this.air.settle(place);
    this.air.update(dt, air);
  }

  /** Alarms of the level crossings. @see Bells.update */
  crossings(...how) {
    if (this.on && this.bells && this.context.state === 'running') this.bells.update(...how);
  }

  /** @param {number} speed km/h @param {number} distance @param {boolean} inside */
  run(speed, distance, inside) {
    if (!this.context) return;
    const t = this.context.currentTime;
    const near = inside ? 0.5 : 8 / (8 + distance);
    this.rush.gain.setTargetAtTime(Math.min(1, (speed / 90) ** 1.3) * near, t, 0.15);
    this.tone.frequency.setTargetAtTime((inside ? 180 : 420) + speed * (inside ? 5 : 16), t, 0.15);
  }
}

export const distance = (a, b) => new Vector3().subVectors(a, b).length();
