import { Vector3 } from 'three';

// The alarms of the level crossings: two tones a little apart that fade, over and over. Worked out from numbers, no recording.

const REACH = 520, TO = new Vector3(), SIDE = new Vector3();

export class Bells {
  /** @param {AudioContext} c @param {AudioNode} to @param {number} beat seconds from one stroke to the next */
  constructor(c, to, beat) {
    Object.assign(this, { c, to });
    const rate = c.sampleRate, n = Math.round(beat * 4 * rate), stroke = n / 4;
    this.buffer = c.createBuffer(1, n, rate);
    const out = this.buffer.getChannelData(0), TAU = Math.PI * 2;
    for (let i = 0; i < n; i++) {
      const t = (i % stroke) / rate, left = (stroke - (i % stroke)) / rate;
      const loud = Math.min(1, t / 0.004, left / 0.01) * (0.8 * Math.exp(-t * 7) + 0.2 * Math.exp(-t * 2));
      out[i] = loud * 0.34 * (Math.sin(TAU * 700 * t) + Math.sin(TAU * 750 * t) + 0.22 * Math.sin(TAU * 1400 * t) + 0.22 * Math.sin(TAU * 1500 * t) + 0.12 * Math.sin(TAU * 2210 * t));
    }
    this.playing = new Map();
  }

  /** @param {object[]} list crossings of src/train/crossings.js @param {Vector3} eye @param {Camera} camera @param {number} open 1 = out of doors, 0 = in a closed room */
  update(dt, list, eye, camera, open) {
    const { c, playing } = this, now = c.currentTime;
    SIDE.setFromMatrixColumn(camera.matrixWorld, 0);
    for (const q of list) {
      const d = Math.hypot(q.x - eye.x, q.z - eye.z, q.y + 3 - eye.y);
      let b = playing.get(q);
      if (!q.rings || d > REACH) {
        if (b) { b.level.gain.setTargetAtTime(0, now, 0.03); b.source.stop(now + 0.25); playing.delete(q); }
        continue;
      }
      if (!b) {
        b = { source: new AudioBufferSourceNode(c, { buffer: this.buffer, loop: true }), level: new GainNode(c, { gain: 0 }), tone: new BiquadFilterNode(c, { type: 'lowpass', frequency: 4000, Q: 0.3 }), pan: new StereoPannerNode(c), d };
        b.source.connect(b.tone).connect(b.level).connect(b.pan).connect(this.to);
        b.source.start();
        b.pitch = 0.985 + 0.03 * ((Number(q.id) * 0.377) % 1);                // no two are tuned quite alike
        playing.set(q, b);
      }
      const speed = dt > 0 ? (d - b.d) / dt : 0;
      b.d = d;
      if (Math.abs(speed) < 60) b.source.playbackRate.setTargetAtTime(b.pitch * (1 - speed / 343), now, 0.1);
      b.level.gain.setTargetAtTime(0.5 * (9 / (9 + d)) ** 1.15 * (0.12 + 0.88 * open) * Math.min(1, (REACH - d) / 80), now, 0.08);
      b.tone.frequency.setTargetAtTime((900 + 4200 * 60 / (60 + d)) * (0.35 + 0.65 * open), now, 0.1);
      b.pan.pan.setTargetAtTime(Math.max(-0.8, Math.min(0.8, TO.set(q.x - eye.x, 0, q.z - eye.z).normalize().dot(SIDE) * 0.85)), now, 0.08);
    }
  }
}
