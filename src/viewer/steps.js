// Footsteps of light shoes, worked out from numbers: the heel comes down, the sole follows with the grit of the ground under it.
// No recording was at hand; the shape follows what is known of steps: a low knock of 60-110 Hz, a click of a few milliseconds and
// a rustle between 1 and 6 kHz that is long on asphalt and short on smooth stone.

const KINDS = {
  asphalt: { knock: 0.5, tone: 78, click: 0.16, grit: 0.34, long: 0.075, low: 900, high: 5200, grain: 0.55 },
  stone: { knock: 0.46, tone: 96, click: 0.34, grit: 0.16, long: 0.04, low: 1400, high: 6500, grain: 0.35 },
  floor: { knock: 0.62, tone: 104, click: 0.15, grit: 0.07, long: 0.035, low: 700, high: 3600, grain: 0.3 },       // vinyl on a steel floor: hollow, with little grit
  plate: { knock: 0.5, tone: 152, click: 0.36, grit: 0.08, long: 0.04, low: 1200, high: 6000, grain: 0.3 },        // steel plates of the sills and between the cars
  blocks: { knock: 0.42, tone: 88, click: 0.26, grit: 0.3, long: 0.085, low: 1100, high: 5600, grain: 0.8 },
};
const VARIANTS = 7, LENGTH = 0.3;

const pass = (low, high, rate) => {                                         // what lies between two frequencies
  const a = 1 - Math.exp(-2 * Math.PI * high / rate), b = 1 - Math.exp(-2 * Math.PI * low / rate);
  let x = 0, y = 0, z = 0;
  return (v) => { x += (v - x) * a; z += (x - z) * a; y += (z - y) * b; return z - y; };
};

/** @param {BaseAudioContext} c @returns {Record<string, AudioBuffer[]>} */
export function makeSteps(c) {
  const rate = c.sampleRate, n = Math.round(rate * LENGTH), any = (a, b) => a + Math.random() * (b - a);
  return Object.fromEntries(Object.entries(KINDS).map(([name, k]) => [name, Array.from({ length: VARIANTS }, () => {
    const buffer = c.createBuffer(1, n, rate), out = buffer.getChannelData(0);
    const tone = k.tone * any(0.92, 1.1), roll = any(0.055, 0.085), rub = pass(k.low, k.high, rate), tick = pass(1700, 7000, rate), sole = any(0.75, 1.2);
    let grain = 0, until = 0, angle = 0;
    for (let i = 0; i < n; i++) {
      const t = i / rate, u = t - roll;
      angle += 2 * Math.PI * tone * (1 + 0.9 * Math.exp(-t / 0.012)) / rate;
      if (i >= until) { grain = Math.random() < k.grain ? any(0.15, 1) ** 2 : 0.12; until = i + rate * any(0.0008, 0.005); }
      const noise = Math.random() * 2 - 1;
      const heel = k.knock * Math.sin(angle) * Math.exp(-t / 0.028) * Math.min(1, t / 0.0015) + k.click * tick(noise) * 2.4 * Math.exp(-t / 0.004);
      const swell = Math.exp(-t / 0.022) * 0.55 + (u > 0 ? sole * Math.min(1, u / 0.012) * Math.exp(-u / k.long) : 0);
      const toe = u > 0 ? k.knock * 0.3 * Math.sin(angle * 1.35) * Math.exp(-u / 0.02) * Math.min(1, u / 0.004) : 0;
      out[i] = heel + toe + k.grit * rub(noise) * 2.2 * swell * (0.35 + 0.65 * grain);
    }
    for (let i = 0, m = Math.round(rate * 0.02); i < m; i++) out[n - 1 - i] *= i / m;
    return buffer;
  })]));
}

/** A sliding door between two cars: rollers on a rail, then the stop. @param {boolean} open @returns {AudioBuffer} */
export function makeSlide(c, open) {
  const rate = c.sampleRate, time = 0.8, n = Math.round(rate * (time + 0.35)), buffer = c.createBuffer(1, n, rate), out = buffer.getChannelData(0), rub = pass(140, 900, rate), hiss = pass(900, 3800, rate);
  let angle = 0;
  for (let i = 0; i < n; i++) {
    const t = i / rate, u = t - time, v = u < 0 ? Math.sin(Math.PI * t / time) ** 0.7 : 0, noise = Math.random() * 2 - 1;
    angle += 2 * Math.PI * (u > 0 ? 92 + 60 * Math.exp(-u / 0.01) : 0) / rate;
    const rattle = 0.7 + 0.3 * Math.sin(2 * Math.PI * 23 * t + Math.sin(t * 31));
    out[i] = v * rattle * (rub(noise) * 0.9 + hiss(noise) * 0.22) + (u > 0 ? (open ? 0.32 : 0.5) * Math.sin(angle) * Math.exp(-u / 0.045) + 0.5 * rub(noise) * Math.exp(-u / 0.02) : 0);
  }
  return buffer;
}
