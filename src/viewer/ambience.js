// What is heard round the line on a bright early summer afternoon: the hum of the town, cars that pass, leaves in the wind, sparrows,
// bulbuls, turtle doves, crows, and far cicadas where there are many trees. All of it is worked out from numbers, no recording is
// used. How much of each depends on the houses and trees of the model round the visitor, so quiet places are quiet.

const ROUND = 3;                         // seconds between two looks round
const TAU = Math.PI * 2;
const any = (a, b) => a + Math.random() * (b - a);
const pick = (list) => list[Math.floor(Math.random() * list.length)];
const soft = (u, rise, fall) => Math.max(0, Math.min(1, u / rise, (1 - u) / fall));

/** A voice from a line of pitches. @param {(t: number) => [number, number, number?]} f pitch, loudness, breath at a time @param {number[]} tones loudness of the overtones */
function sing(c, seconds, f, tones = [1]) {
  const rate = c.sampleRate, n = Math.round(seconds * rate), buffer = c.createBuffer(1, n, rate), out = buffer.getChannelData(0);
  let angle = 0, low = 0;
  for (let i = 0; i < n; i++) {
    const [pitch, loud, breath = 0] = f(i / rate);
    angle += TAU * pitch / rate;
    low += ((Math.random() * 2 - 1) - low) * 0.35;
    let v = 0;
    for (let k = 0; k < tones.length; k++) if (pitch * (k + 1) < rate * 0.45) v += tones[k] * Math.sin(angle * (k + 1));
    out[i] = loud * (v * (1 - breath) + v * low * 3 * breath);
  }
  return buffer;
}

const chirp = (from, to, back, long) => (t) => {                             // one short "chun"
  const u = t / long;
  return u > 1 ? [to, 0] : [u < 0.4 ? from + (to - from) * u / 0.4 : to + (back - to) * (u - 0.4) / 0.6, soft(u, 0.12, 0.5)];
};

const BIRDS = {
  sparrow: { near: [8, 45], loud: 0.17, rest: [2.5, 9], make: (c) => { const n = 1 + Math.floor(any(0, 4)), gap = any(0.16, 0.3), notes = Array.from({ length: n }, () => chirp(any(3300, 4300), any(4600, 5900), any(2900, 3800), any(0.06, 0.1))); return sing(c, n * gap + 0.05, (t) => { const i = Math.min(n - 1, Math.floor(t / gap)); return notes[i](t - i * gap); }, [1, 0.16]); } },
  bulbul: { near: [20, 90], loud: 0.16, rest: [12, 40], make: (c) => { const k = any(0.92, 1.08), n = pick([1, 2, 2, 3]), gap = any(0.42, 0.55); return sing(c, n * gap, (t) => { const u = (t % gap) / 0.34; return u > 1 ? [2500, 0] : [k * (u < 0.22 ? 2500 + 6200 * u : 3860 - 1700 * (u - 0.22)) + 90 * Math.sin(TAU * 34 * t), soft(u, 0.1, 0.35), 0.3]; }, [1, 0.42, 0.16]); } },
  dove: { near: [40, 140], loud: 0.17, rest: [22, 60], make: (c) => { const k = any(0.95, 1.05), one = [[0, 0.24, 455], [0.3, 0.26, 470], [0.68, 0.16, 520], [0.9, 0.3, 430]], n = pick([3, 4, 5]); return sing(c, n * 1.42, (t) => { const v = t % 1.42, q = one.find(([a, l]) => v >= a && v < a + l); if (!q) return [430, 0]; const u = (v - q[0]) / q[1]; return [k * (q[2] + 24 * Math.sin(Math.PI * u) + (v < 0.6 ? 14 * Math.sin(TAU * 26 * t) : 0)), soft(u, 0.25, 0.35) * (v < 0.6 ? 0.7 : 1), 0.08]; }, [1, 0.12, 0.05]); } },
  crow: { near: [90, 260], loud: 0.3, rest: [35, 110], make: (c) => { const k = any(0.92, 1.1), n = pick([1, 2, 3]), gap = any(0.62, 0.8); return sing(c, n * gap, (t) => { const u = (t % gap) / 0.44; return u > 1 ? [560, 0] : [k * (560 + 150 * Math.sin(Math.PI * Math.min(1, u * 1.2)) - 70 * u), soft(u, 0.12, 0.4), 0.45]; }, [0.7, 1, 0.8, 0.45, 0.3, 0.2]); } },
};

/** Noise that goes round without a seam, two ears. @param {(v: number, ear: number) => number} shape */
function round(c, seconds, shape) {
  const rate = c.sampleRate, n = Math.round(seconds * rate), over = Math.round(0.25 * rate), buffer = c.createBuffer(2, n, rate);
  for (let ear = 0; ear < 2; ear++) {
    const out = buffer.getChannelData(ear), long = new Float32Array(n + over);
    for (let i = 0; i < long.length; i++) long[i] = shape(Math.random() * 2 - 1, ear, i / rate);
    for (let i = 0; i < n; i++) out[i] = i < over ? long[i] * Math.sqrt(i / over) + long[n + i] * Math.sqrt(1 - i / over) : long[i];
  }
  return buffer;
}

export class Ambience {
  /** @param {AudioContext} c @param {AudioNode} to */
  constructor(c, to) {
    this.c = c;
    this.out = new GainNode(c, { gain: 1 });
    this.wall = new BiquadFilterNode(c, { type: 'lowpass', frequency: 16000, Q: 0.3 });
    this.out.connect(this.wall).connect(to);
    this.place = { town: 0, green: 0 };
    this.level = { town: 0, green: 0 };
    this.wait = 0;
    this.next = Object.fromEntries(Object.entries(BIRDS).map(([k, b]) => [k, any(0.5, b.rest[1] * 0.6)]));
    this.nextCar = 2;
    this.ways = Object.fromEntries(Object.keys(BIRDS).map((k) => [k, any(0, TAU)]));
    const memory = [[0, 0, 0], [0, 0, 0]];
    this.brown = round(c, 7, (v, ear) => { const m = memory[ear]; m[0] = m[0] * 0.997 + v * 0.055; m[1] = m[1] * 0.965 + v * 0.05; return (m[0] + m[1]) * 0.6; });
    this.white = round(c, 5, (v) => v * 0.5);
    const loop = (buffer, filters, from) => {
      const s = new AudioBufferSourceNode(c, { buffer, loop: true }), g = new GainNode(c, { gain: 0 });
      let at = s;
      for (const f of filters) at = at.connect(new BiquadFilterNode(c, f));
      at.connect(g).connect(this.out);
      s.start(0, from);
      return g;
    };
    this.hum = loop(this.brown, [{ type: 'lowpass', frequency: 420, Q: 0.3 }], 0);
    this.leaves = loop(this.white, [{ type: 'highpass', frequency: 1500, Q: 0.3 }, { type: 'lowpass', frequency: 5200, Q: 0.3 }], 1.7);
    this.air = loop(this.brown, [{ type: 'bandpass', frequency: 260, Q: 0.4 }], 3.1);
    this.cicada = loop(round(c, 6, ((z) => (v, ear, t) => { const m = z[ear]; m[0] += 0.62 * (v - m[0]); m[1] += 0.5 * (m[0] - m[1]); return (m[0] - m[1]) * (0.7 + 0.3 * Math.sin(TAU * 43 * t + ear)) * (0.82 + 0.18 * Math.sin(TAU * t / 3 + ear * 1.4)); })([[0, 0], [0, 0]])), [{ type: 'bandpass', frequency: 4600, Q: 1.6 }], 0);
    this.motor = loop(this.brown, [{ type: 'bandpass', frequency: 310, Q: 0.7 }], 2.2);                 // fans and compressors of a train at rest
    this.whine = new OscillatorNode(c, { type: 'triangle', frequency: 119 });
    this.whineLevel = new GainNode(c, { gain: 0 });
    this.whine.connect(this.whineLevel).connect(this.out);
    this.whine.start();
  }

  /** @param {{town: number, green: number}} place 0..1 each */
  settle(place) { this.place = place; }

  #bird(name, yaw) {
    const c = this.c, b = BIRDS[name], far = any(...b.near), buffer = b.make(c);
    if (Math.random() < 0.4) this.ways[name] = any(0, TAU);
    const source = new AudioBufferSourceNode(c, { buffer, playbackRate: any(0.97, 1.03) }), way = this.ways[name] + any(-0.2, 0.2);
    source.connect(new GainNode(c, { gain: b.loud * 12 / (12 + far) * any(0.6, 1) * 2.2 })).connect(new BiquadFilterNode(c, { type: 'lowpass', frequency: Math.max(1500, 15000 - far * 60), Q: 0.3 }))
      .connect(new StereoPannerNode(c, { pan: -Math.sin(way - yaw) * 0.85 })).connect(this.out);
    source.start();
  }

  /** A car on a road that is not seen: a swell of a few seconds that goes from one ear to the other. */
  #car() {
    const c = this.c, now = c.currentTime, long = any(5, 10), top = any(0.035, 0.1) * (0.35 + this.level.town), side = pick([-1, 1]);
    const source = new AudioBufferSourceNode(c, { buffer: this.brown, loop: true, playbackRate: any(1.5, 2.6) }), g = new GainNode(c, { gain: 0 }), pan = new StereoPannerNode(c, { pan: -0.7 * side });
    source.connect(new BiquadFilterNode(c, { type: 'bandpass', frequency: any(420, 760), Q: 0.5 })).connect(g).connect(pan).connect(this.out);
    g.gain.setTargetAtTime(top, now, long * 0.2);
    g.gain.setTargetAtTime(0, now + long * 0.45, long * 0.16);
    pan.pan.linearRampToValueAtTime(0.7 * side, now + long);
    source.start(now, any(0, 5), long * 1.4);
  }

  /** @param {number} dt @param {{gust: number, yaw: number, open: number, idle: number}} air gust 0..1; open: 1 = out of doors, 0 = in a closed room; idle: 0..1 how near a train at rest is */
  update(dt, { gust, yaw, open, idle }) {
    const now = this.c.currentTime, { level, place } = this, set = (p, v, t) => p.setTargetAtTime(v, now, t);
    this.wait -= dt;
    if (this.wait <= 0) {
      this.wait = 0.12;
      for (const k of ['town', 'green']) level[k] += (place[k] - level[k]) * 0.08;
      const { town, green } = level, blow = gust * gust;
      set(this.hum.gain, 0.04 + 0.12 * town, 0.6);
      set(this.air.gain, 0.02 + 0.1 * blow, 0.4);
      set(this.leaves.gain, (0.006 + 0.075 * green) * (0.15 + 0.85 * blow), 0.35);
      set(this.cicada.gain, 0.09 * Math.max(0, green - 0.25), 1.5);
      set(this.motor.gain, 0.5 * idle, 0.3);
      set(this.whineLevel.gain, 0.012 * idle, 0.3);
      set(this.out.gain, 0.12 + 0.88 * open, 0.2);
      set(this.wall.frequency, 500 + 15500 * open * open, 0.2);
    }
    if (open < 0.05) return;
    for (const k of Object.keys(BIRDS)) {
      this.next[k] -= dt * (0.35 + level.green * (k === 'sparrow' ? 0.8 : 1.3));
      if (this.next[k] > 0) continue;
      this.next[k] = any(...BIRDS[k].rest);
      this.#bird(k, yaw);
    }
    this.nextCar -= dt * (0.25 + level.town * 1.2);
    if (this.nextCar < 0) { this.nextCar = any(3, 9); this.#car(); }
  }
}

/** Every so often: what stands round the visitor. */
export class Surroundings {
  constructor(town, yards) {
    Object.assign(this, { town, yards, wait: 0, found: { town: 0.4, green: 0.3 } });
  }

  look(dt, eye) {
    this.wait -= dt;
    if (this.wait > 0) return this.found;
    this.wait = ROUND;
    if (this.at && Math.hypot(this.at[0] - eye.x, this.at[1] - eye.z) < 60) return this.found;
    this.at = [eye.x, eye.z];
    const side = this.town.town.chunk, cx = Math.floor(eye.x / side), cz = Math.floor(eye.z / side);
    let built = 0, crowns = 0;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      for (const b of this.town.houses(cx + i, cz + j)) {
        const d = Math.hypot((cx + i) * side + b.x - eye.x, (cz + j) * side + b.z - eye.z);
        if (d < 400) built += b.radius ** 2 * (b.eaves + 2) * (1 - d / 400);
      }
      for (const [x, z, r] of this.yards.trees(cx + i, cz + j)) {
        const d = Math.hypot(x - eye.x, z - eye.z);
        if (d < 130) crowns += r * r / (1 + (d / 30) ** 2);
      }
    }
    this.found = { town: Math.min(1, built / 1.3e6) ** 0.6, green: Math.min(1, crowns / 220) };
    return this.found;
  }
}
