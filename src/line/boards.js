import { BufferAttribute, BufferGeometry, CanvasTexture, ClampToEdgeWrapping, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, ShaderMaterial, SRGBColorSpace, Vector3 } from 'three';
import { clock } from '../train/timetable.js';

// What moves on the boards of the stations: the next trains in lamps, the running text, the hands of the clocks.
// Where they hang is written by blender/sets/_station.py (`live` in public/sets/index.json). All of them share one small
// picture in which one point is one lamp; the round lamps themselves are drawn by the page.

const WIDE = 192, HIGH = 36;             // lamps of a board: two rows of 16
const STRIP = 1024;                      // length of the running text
const SEEN = 170;
const FACE = 192;                        // size of the clock face on the picture
const GREEN = '#46f05a', RED = '#ff4a26', ORANGE = '#ff9a1e';
const FONT = '"Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic", "Noto Sans CJK JP", "Noto Sans JP", sans-serif';

const VERTEX = /* glsl */ `
  attribute vec3 place;                  // across, up, row of the picture
  varying vec3 vPlace;
  #include <common>
  #include <logdepthbuf_pars_vertex>
  void main() {
    vPlace = place;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    #include <logdepthbuf_vertex>
  }`;

const LAMPS = /* glsl */ `
  uniform sampler2D picture;
  uniform float run, tall;
  varying vec3 vPlace;
  #include <common>
  #include <logdepthbuf_pars_fragment>
  void main() {
    #include <logdepthbuf_fragment>
    vec2 dot_ = vec2(vPlace.x * ${WIDE}.0, (1.0 - vPlace.y) * ${HIGH}.0);
    float w = max(fwidth(dot_.x), fwidth(dot_.y));
    float second = step(18.0, dot_.y);
    float y = dot_.y - 1.0 - 18.0 * second;
    vec2 cell = floor(vec2(dot_.x, y)) + 0.5;
    float x = cell.x, free = dot_.x;
    if (second > 0.5 && vPlace.z >= 100.0) { x = mod(cell.x + floor(run * 46.0), ${STRIP}.0); free = x; }
    float row = mod(vPlace.z, 100.0);
    vec3 c = vec3(0.0);
    if (y > 0.0 && y < 16.0) {
      vec2 at = vec2(x / ${STRIP}.0, (row * 32.0 + second * 16.0 + cell.y) / tall);
      vec2 soft = vec2(free / ${STRIP}.0, (row * 32.0 + second * 16.0 + clamp(y, 0.6, 15.4)) / tall);
      vec3 lit = texture2D(picture, at, -8.0).rgb;
      float r = length(fract(vec2(dot_.x, y)) - 0.5);
      float disc = 1.0 - smoothstep(0.36 - w * 0.5, 0.42 + w * 0.5, r);
      float near = 1.0 - smoothstep(0.35, 0.9, w);
      c = mix(texture2D(picture, soft).rgb * 0.62, lit * disc * 1.15 + vec3(0.012, 0.011, 0.010) * disc, near);
    }
    gl_FragColor = vec4(c * 1.35 + vec3(0.0035), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

const HANDS = /* glsl */ `
  uniform sampler2D picture;
  uniform float time, tall;
  varying vec3 vPlace;
  #include <common>
  #include <logdepthbuf_pars_fragment>
  float hand(vec2 p, float turn, float from, float to, float wide, float w) {
    vec2 d = vec2(sin(turn), cos(turn));
    float a = dot(p, d), b = abs(p.x * d.y - p.y * d.x);
    return (1.0 - smoothstep(wide - w, wide + w, b)) * smoothstep(from - w, from + w, a) * (1.0 - smoothstep(to - w, to + w, a));
  }
  void main() {
    #include <logdepthbuf_fragment>
    vec2 p = vPlace.xy * 2.0 - 1.0;
    float w = fwidth(p.x) * 0.7;
    vec3 c = texture2D(picture, vec2(vPlace.x * ${FACE}.0 / ${STRIP}.0, (tall - ${FACE}.0 * vPlace.y) / tall)).rgb;
    float minutes = floor(time / 60.0);
    float on = max(hand(p, mod(time / 43200.0, 1.0) * 6.2831853, -0.10, 0.46, 0.055, w), hand(p, mod(minutes / 60.0, 1.0) * 6.2831853, -0.14, 0.70, 0.034, w));
    c = mix(c, vec3(1.0, 0.44, 0.06), on);
    gl_FragColor = vec4(c * 1.2 + vec3(0.004), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

export class Boards {
  /** @param {{name: string, station?: string, live?: object[], numbers?: Record<string, string>, runs?: boolean}[]} sets of Scenery */
  constructor(sets) {
    this.group = new Group();
    this.group.name = 'boards';
    this.rows = [];                                                       // one for each track with a board
    this.places = [];
    this.at = new Vector3();
    for (const set of sets) if (set.live?.some((l) => l.at)) this.#place(set);
    const high = this.rows.length * 32 + FACE;
    this.canvas = Object.assign(document.createElement('canvas'), { width: STRIP, height: 2 ** Math.ceil(Math.log2(Math.max(high, 64))) });
    this.pen = this.canvas.getContext('2d', { willReadFrequently: true });
    this.pen.fillRect(0, 0, STRIP, this.canvas.height);
    this.#face();
    this.picture = Object.assign(new CanvasTexture(this.canvas), { flipY: false, colorSpace: SRGBColorSpace, wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true });
    const tall = { value: this.canvas.height }, picture = { value: this.picture };
    this.lamps = new ShaderMaterial({ vertexShader: VERTEX, fragmentShader: LAMPS, uniforms: { picture, tall, run: { value: 0 } } });
    this.hands = new ShaderMaterial({ vertexShader: VERTEX, fragmentShader: HANDS, uniforms: { picture, tall, time: { value: 0 } } });
    for (const p of this.places) for (const m of p.node.children) m.material = m.name === 'clock' ? this.hands : this.lamps;
  }

  #place(set) {
    const node = new Group();
    node.position.set(...set.origin);
    const rows = {};
    for (const [number, track] of Object.entries(set.numbers)) {
      rows[number] = this.rows.length;
      this.rows.push({ station: set.station, number, track, runs: set.runs !== false, shown: '' });
    }
    for (const kind of ['trains', 'clock']) {
      const list = set.live.filter((l) => l.kind === kind);
      if (!list.length) continue;
      const position = [], place = [], index = [];
      list.forEach((l, i) => {
        const row = kind === 'trains' ? rows[l.number] + (set.runs !== false ? 100 : 0) : 0;
        l.at.forEach((p, k) => { position.push(...p); place.push(k === 1 || k === 2 ? 1 : 0, k > 1 ? 1 : 0, row); });
        index.push(4 * i, 4 * i + 1, 4 * i + 2, 4 * i, 4 * i + 2, 4 * i + 3);
      });
      const g = new BufferGeometry();
      g.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
      g.setAttribute('place', new BufferAttribute(new Float32Array(place), 3));
      g.setIndex(index);
      g.computeBoundingSphere();
      const m = new Mesh(g);
      m.name = kind;
      node.add(m);
    }
    node.updateMatrixWorld();
    this.group.add(node);
    this.places.push({ node, station: set.station, at: new Vector3(...set.origin), reach: Math.max(...node.children.map((m) => m.geometry.boundingSphere.radius + m.geometry.boundingSphere.center.length())) });
  }

  #face() {
    const { pen, canvas: { height } } = this;
    pen.save();
    pen.translate(FACE / 2, height - FACE / 2);
    pen.fillStyle = '#ffa030';
    pen.textAlign = 'center';
    pen.textBaseline = 'middle';
    pen.font = `bold ${FACE * 0.125}px ${FONT}`;
    for (let i = 1; i <= 12; i++) {
      const a = i * Math.PI / 6;
      pen.fillText(String(i), Math.sin(a) * FACE * 0.41, -Math.cos(a) * FACE * 0.41 + 1);
    }
    pen.restore();
  }

  /** Text in lamps: no soft edges. */
  #write(x, y, text, colour) {
    const { pen } = this;
    pen.font = `bold 15px ${FONT}`;
    pen.textAlign = 'left';
    pen.textBaseline = 'alphabetic';
    const wide = Math.min(Math.ceil(pen.measureText(text).width) + 2, STRIP - x);
    pen.fillStyle = '#fff';
    pen.fillText(text, x, y + 13);
    const im = pen.getImageData(x, y, wide, 16);
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16));
    for (let i = 0; i < im.data.length; i += 4) im.data.set(im.data[i] > 105 ? [r, g, b, 255] : [0, 0, 0, 255], i);
    pen.putImageData(im, x, y);
    return x + wide;
  }

  /** @param {object[]} plans of the day @param {number} now seconds @param {Vector3} eye */
  update(plans, now, eye) {
    let changed = false;
    this.lamps.uniforms.run.value = now % 86400;
    this.hands.uniforms.time.value = now;
    for (const p of this.places) {
      p.node.visible = p.at.distanceTo(eye) < SEEN + p.reach;
      if (!p.node.visible) continue;
      this.rows.forEach((row, i) => {
        if (row.station !== p.station || (row.checked ?? -9) > now - 1 && row.checked <= now) return;
        row.checked = now;
        changed = this.#fill(row, i, plans, now) || changed;
      });
    }
    if (changed) this.picture.needsUpdate = true;
  }

  #fill(row, i, plans, now) {
    const next = [];
    for (const plan of plans) {
      const stop = plan.stops.find((s) => s.name === row.station && s.track === row.track);
      const time = stop && (stop.dep ?? stop.arr);
      if (stop && time >= now - 6) next.push({ time, plan, stop, soon: (stop.arr ?? time) - now });
    }
    next.sort((a, b) => a.time - b.time);
    const calls = next.filter((n) => !n.stop.pass), first = next[0];
    const near = first && first.soon < 75 ? (first.stop.pass ? 'pass' : first.soon > -2 ? 'come' : 'here') : '';
    const key = `${near}${calls.slice(0, 2).map((n) => n.plan.run.no)}`;
    if (key === row.shown) return false;
    row.shown = key;
    const y = i * 32;
    this.pen.fillStyle = '#000';
    this.pen.fillRect(0, y, STRIP, 32);
    const line = ({ time, plan, stop }, top) => {
      const { run } = plan;
      const last = plan.stops.at(-1) === stop && plan.until;
      this.#write(8, top, run.type === '普通' || run.type === '快速' ? run.type : '特急', run.type === '普通' ? GREEN : run.type === '快速' ? ORANGE : RED);
      this.#write(50, top, clock(time).padStart(5, '\u2007'), GREEN);
      this.#write(100, top, last ? '当駅止' : run.to, GREEN);
      this.#write(156, top, `${run.cars}両`, GREEN);
    };
    if (calls[0]) line(calls[0], y);
    if (!row.runs) {
      if (near === 'pass') this.#write(8, y + 16, '電車が通過します', RED);
      else if (near === 'come') this.#write(8, y + 16, '電車がまいります', RED);
      else if (calls[1]) line(calls[1], y + 16);
      return true;
    }
    const kind = (n) => `${n.plan.run.type} ${n.plan.run.to}ゆき`;
    const words = near === 'pass' ? [['電車が通過します。黄色い点字ブロックの内側まで お下がりください。', RED]]
      : near === 'come' ? [[`まもなく ${row.number}番線に ${kind(calls[0])}が まいります。`, ORANGE], ['黄色い点字ブロックの内側まで お下がりください。', RED]]
        : [[calls[1] ? `その次は ${clock(calls[1].time)}発 ${kind(calls[1])} ${calls[1].plan.run.cars}両です。` : '本日の営業は まもなく終了します。', ORANGE], ['かけこみ乗車は 危険ですので おやめください。', GREEN]];
    let x = 192;
    for (const [text, colour] of words) x = this.#write(x, y + 16, text, colour) + 40;
    return true;
  }
}
