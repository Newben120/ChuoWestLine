import { CanvasTexture, LinearFilter, LinearMipmapLinearFilter, MeshStandardMaterial, SRGBColorSpace } from 'three';
import { LED_BOX, LED_KANJI, LED_LATIN, LED_NAKATSUGAWA, LED_NARROW } from './led.js';
import { drawCells, drawKanji, drawRomaji } from './lettering.js';

// Destination signs drawn on canvas textures. One pair of textures is kept per sign type and shared by every
// sign of that type, so the whole set always shows the same thing. Each sign has a surface texture (the print or
// the unlit dots in ambient light) and a glow texture (the light coming through the film or from the dots).
//
// UV convention (CONTRACT.md): the bottom-left corner seen by the viewer is (0, 0) in Blender, which glTF
// stores as (0, 1). With flipY = false the canvas is therefore upright.

const FILM_PITCH = 1.12; // roll film: distance between frames, in window heights
const CACHED_FRAMES = 4; // drawn film frames kept in memory per sign type
const MAX_STEP = 0.1; // longest animation step in seconds, so a sleeping tab does not make the film jump

function defaultCreateCanvas(width, height) {
  if (typeof document !== 'undefined') return Object.assign(document.createElement('canvas'), { width, height });
  return new OffscreenCanvas(width, height);
}

/** Common part of both sign kinds: textures and a backlit material. */
class Sign {
  constructor(width, height, createCanvas) {
    this.width = width;
    this.height = height;
    this.canvas = createCanvas(width, height);
    this.ctx = this.canvas.getContext('2d');
    this.map = this.#texture(this.canvas);
    this.glowCanvas = createCanvas(width, height);
    this.glow = this.glowCanvas.getContext('2d');
    this.glowMap = this.#texture(this.glowCanvas);
    this.material = new MeshStandardMaterial({
      name: 'mat_display_live',
      map: this.map,
      emissiveMap: this.glowMap,
      emissive: 0xffffff,
      emissiveIntensity: 0.3,
      roughness: 0.6,
      metalness: 0,
    });
  }

  #texture(canvas) {
    const t = new CanvasTexture(canvas);
    t.colorSpace = SRGBColorSpace;
    t.flipY = false;
    t.anisotropy = 8;
    t.minFilter = LinearMipmapLinearFilter;
    t.magFilter = LinearFilter;
    return t;
  }

  changed() {
    this.map.needsUpdate = true;
    this.glowMap.needsUpdate = true;
  }

  dispose() {
    this.map.dispose();
    this.glowMap.dispose();
    this.material.dispose();
  }
}

/** Roll sign: a film of frames that scrolls vertically and may rest between two frames. */
class RollSign extends Sign {
  constructor(type, frames, palettes, drawFrame, { framesPerSecond, createCanvas }) {
    const width = 1536;
    const height = Math.round((width * type.size[1]) / type.size[0]);
    super(width, height, createCanvas);
    this.type = type;
    this.createCanvas = createCanvas;
    this.frames = frames;
    this.palettes = palettes;
    this.drawFrame = drawFrame;
    this.speed = framesPerSecond;
    this.cache = new Map();
    this.position = 0;
    this.target = 0;
  }

  get moving() {
    return this.position !== this.target;
  }

  /** Frame i as a pair of canvases {surface, glow}. */
  #frame(i) {
    let frame = this.cache.get(i);
    if (frame) this.cache.delete(i); // put back below as the most recently used
    else {
      const sheet = (palette) => {
        const c = this.createCanvas(this.width, Math.ceil(this.height * FILM_PITCH));
        this.drawFrame(c.getContext('2d'), this.frames[i], this.palettes[palette], this.width, this.height, c.height);
        return c;
      };
      frame = { surface: sheet('reflect'), glow: sheet('glow') };
      if (this.cache.size >= CACHED_FRAMES) this.cache.delete(this.cache.keys().next().value);
    }
    this.cache.set(i, frame);
    return frame;
  }

  draw() {
    const { ctx, glow, width, height } = this;
    const pitch = height * FILM_PITCH;
    const margin = (pitch - height) / 2;
    const first = Math.floor(this.position);
    const offset = (this.position - first) * pitch;
    for (const [target, layer] of [[ctx, 'surface'], [glow, 'glow']]) {
      target.drawImage(this.#frame(first)[layer], 0, -margin - offset);
      if (offset > 0) target.drawImage(this.#frame(Math.min(first + 1, this.frames.length - 1))[layer], 0, pitch - margin - offset);
      this.#shadeEdges(target);
    }
    if (this.type.lamp) this.#shadeLamp(glow);
    this.changed();
  }

  /** The window rim shades the film along the edges. */
  #shadeEdges(ctx) {
    const { width, height } = this;
    const { color, top, bottom, side, reach } = this.type.edge;
    const fade = (x0, y0, x1, y1, alpha) => {
      const g = ctx.createLinearGradient(x0, y0, x1, y1);
      for (const t of [0, 0.25, 0.5, 0.75, 1]) g.addColorStop(t, `rgba(${color},${(alpha * (1 - t) ** 2).toFixed(3)})`);
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, width, height);
    };
    fade(0, 0, 0, height * reach[1], top);
    fade(0, height, 0, height * (1 - reach[1]), bottom);
    fade(0, 0, width * reach[0], 0, side);
    fade(width, 0, width * (1 - reach[0]), 0, side);
  }

  /** The tube behind the film is shorter than the window, so the light falls off toward both ends. */
  #shadeLamp(ctx) {
    const { width, height } = this;
    const { x, y, ends } = this.type.lamp;
    // The dim parts look slightly blue-grey on the photos.
    const grey = (level) => {
      const v = (gain) => Math.round(255 * Math.min(level * (1 + gain * (1 - level)), 1));
      return `rgb(${v(-0.12)},${v(0)},${v(0.1)})`;
    };
    ctx.save();
    ctx.globalCompositeOperation = 'multiply';
    for (const [stops, x1, y1] of [[x, width, 0], [y, 0, height]]) {
      const g = ctx.createLinearGradient(0, 0, x1, y1);
      for (const [at, level] of stops) g.addColorStop(at, grey(level));
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, width, height);
    }
    // Shadows of the tube sockets.
    const [rx, ry] = [ends.size[0] * width, ends.size[1] * height];
    for (const cx of [ends.x, 1 - ends.x]) {
      ctx.setTransform(rx, 0, 0, ry, cx * width, height / 2);
      const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
      for (const [at, share] of [[0, 1], [0.4, 0.8], [0.7, 0.3], [1, 0]]) g.addColorStop(at, grey(1 - (1 - ends.level) * share));
      ctx.fillStyle = g;
      ctx.fillRect(-1, -1, 2, 2);
    }
    ctx.restore();
  }

  goTo(index, animate) {
    this.target = index;
    if (!animate) {
      this.position = index;
      this.draw();
    }
  }

  setPosition(p) {
    this.position = Math.min(Math.max(p, 0), this.frames.length - 1);
    this.target = this.position;
    this.draw();
  }

  step(dt) {
    if (!this.moving) return;
    const d = this.target - this.position;
    const s = this.speed * Math.min(dt, MAX_STEP);
    this.position = Math.abs(d) <= s ? this.target : this.position + Math.sign(d) * s;
    this.draw();
  }
}

/** 3-colour LED dot matrix alternating between Japanese and English. */
class LedSign extends Sign {
  constructor(type, createCanvas) {
    const cell = 12;
    const width = Math.round((type.matrix.columns * cell) / type.area[0]);
    const height = Math.round((width * type.size[1]) / type.size[0]);
    super(width, height, createCanvas);
    this.type = type;
    this.cellX = cell;
    this.cellY = (height * type.area[1]) / type.matrix.rows;
    this.x0 = (width - type.matrix.columns * cell) / 2;
    this.y0 = (height - type.matrix.rows * this.cellY) / 2;
    this.interval = type.intervalSeconds;
    this.elapsed = 0;
    this.page = 0;
    this.pages = [[]];
  }

  setContent(service, destination) {
    this.pages = [this.#japanese(service, destination)];
    if (destination) this.pages.push(this.#english(service, destination));
    this.page = 0;
    this.elapsed = 0;
    this.draw();
  }

  static #put(cells, rows, col, row, color) {
    rows.forEach((line, y) => [...line].forEach((c, x) => c === '#' && cells.push([col + x, row + y, color])));
  }

  /** Kanji page. Destinations are orange, the framed service name, the arrow and 回送 are red. */
  #japanese(service, destination) {
    const cells = [];
    const { alone, withService, box, columns } = this.type.japanese;
    if (service.led) LedSign.#put(cells, LED_BOX[service.led], ...box, 'red');
    const chars = [...(destination ?? service).ja];
    const at = columns[destination?.id] ?? (service.led ? withService : alone)[chars.length];
    chars.forEach((c, i) => {
      const rows = (columns[destination?.id] && LED_NARROW[c]) || LED_KANJI[c];
      LedSign.#put(cells, rows, at[i], 0, destination && c !== '▶' ? 'orange' : 'red');
    });
    return cells;
  }

  #english(service, { latin }) {
    const cells = [];
    const { row, centre, withServiceCentre, box, start, columns } = this.type.english;
    if (service.led) LedSign.#put(cells, LED_BOX.rapid, ...box, 'red');
    const middle = service.led ? withServiceCentre : centre;
    if (service.led && latin === 'Nakatsugawa') {
      LedSign.#put(cells, LED_NAKATSUGAWA, Math.round(middle - LED_NAKATSUGAWA[0].length / 2), row + 2, 'orange');
      return cells;
    }
    const at = columns[latin] ?? [...latin].map((_, i) => i * 8);
    const from = (!service.led && start[latin]) || Math.round(middle - (at.at(-1) + 7) / 2);
    [...latin].forEach((c, i) => LedSign.#put(cells, LED_LATIN[c], from + at[i], row, 'orange'));
    return cells;
  }

  draw() {
    const { ctx, glow, width, height, cellX, cellY, x0, y0 } = this;
    const { palette, matrix } = this.type;
    const r = Math.min(cellX, cellY) * 0.4;
    const px = (c) => x0 + (c + 0.5) * cellX;
    const py = (l) => y0 + (l + 0.5) * cellY;
    ctx.fillStyle = palette.panel;
    ctx.fillRect(0, 0, width, height);
    glow.shadowBlur = 0;
    glow.fillStyle = '#000';
    glow.fillRect(0, 0, width, height);
    ctx.fillStyle = palette.unlit;
    ctx.beginPath();
    for (let y = 0; y < matrix.rows; y++) {
      for (let x = 0; x < matrix.columns; x++) {
        ctx.moveTo(px(x) + r, py(y));
        ctx.arc(px(x), py(y), r, 0, Math.PI * 2);
      }
    }
    ctx.fill();
    for (const color of ['red', 'green', 'orange']) {
      const cells = this.pages[this.page].filter((c) => c[2] === color);
      if (!cells.length) continue;
      glow.fillStyle = palette[color];
      glow.shadowColor = palette[color]; // light spilling onto the panel around each dot
      glow.shadowBlur = cellX;
      glow.beginPath();
      for (const [x, y] of cells) {
        glow.moveTo(px(x) + r * 1.2, py(y));
        glow.arc(px(x), py(y), r * 1.2, 0, Math.PI * 2);
      }
      glow.fill();
    }
    this.changed();
  }

  get nextIn() {
    return this.pages.length > 1 ? Math.max(this.interval - this.elapsed, 0) : Infinity;
  }

  step(dt) {
    if (this.pages.length < 2) return false;
    this.elapsed += dt;
    if (this.elapsed < this.interval - 1e-3) return false;
    this.elapsed = 0;
    this.page = (this.page + 1) % this.pages.length;
    this.draw();
    return true;
  }
}

/**
 * All signs of one train set. Only combinations that exist on the film can be shown.
 * @param {object} data contents of data/displays.json
 * @param {{createCanvas?: (w: number, h: number) => HTMLCanvasElement | OffscreenCanvas}} [options]
 */
export class DisplaySet {
  constructor(data, { createCanvas = defaultCreateCanvas } = {}) {
    this.data = data;
    this.createCanvas = createCanvas;
    this.service = this.#find('services', data.default.service);
    this.destination = this.#find('destinations', data.default.destination);
    this.frontMode = data.default.frontMode;
    this.signs = new Map();
    this.halted = false;
    this.backlight = { roll: 0.3, led: 1.6 };
  }

  #find(list, id) {
    const item = this.data[list].find((d) => d.id === id);
    if (!item) throw new RangeError(`displays.json has no ${list} entry "${id}"`);
    return item;
  }

  /** Destinations that the side film offers with a service, in the order of displays.json. Empty for 回送. */
  destinationsFor(serviceId) {
    const ids = new Set(this.data.roll.side.filter((f) => f.service === serviceId).map((f) => f.destination));
    return this.data.destinations.filter((d) => ids.has(d.id));
  }

  /** Side film frame on show (or about to be): {no, service, destination, photo}. */
  get sideFrame() {
    return this.data.roll.side.find((f) => f.service === this.service.id && f.destination === (this.destination?.id ?? null));
  }

  /** Front film frame on show. Destinations without a front frame leave the service name in place. */
  get frontFrame() {
    const { front } = this.data.roll;
    const own = this.frontMode === 'destination' && front.find((f) => f.destination && f.destination === this.destination?.id);
    return own || front.find((f) => f.service === this.service.id);
  }

  /** Put the live sign of the given type on a mesh. */
  attach(mesh, typeId) {
    mesh.material = this.sign(typeId).material;
  }

  sign(typeId) {
    if (!this.signs.has(typeId)) {
      const type = this.data.types[typeId];
      if (!type) throw new RangeError(`displays.json has no type "${typeId}"`);
      let sign;
      if (type.kind === 'led') sign = new LedSign(type, this.createCanvas);
      else {
        const { roll, colors } = this.data;
        const front = typeId === 'front';
        const draw = (...a) => (front ? this.#drawFront(type, ...a) : this.#drawSide(type, ...a));
        sign = new RollSign(type, front ? roll.front : roll.side, colors, draw, { framesPerSecond: roll.framesPerSecond, createCanvas: this.createCanvas });
      }
      this.signs.set(typeId, sign);
      this.#show(typeId, sign, false);
      this.#light(sign);
    }
    return this.signs.get(typeId);
  }

  /** Service name: every kanji has its own measured ink box, given as fractions of the window. */
  #drawService({ layout }, ctx, service, w, h, top, color) {
    const slant = (layout.slant?.[service.id] ?? 0) * w;
    [...service.ja].forEach((c, i) => {
      const [x0, y0, x1, y1] = layout.service[service.id][i];
      drawKanji(ctx, c, [x0 * w, top + y0 * h, x1 * w, top + y1 * h], color, slant);
    });
  }

  /** Destination in kanji and romaji. set: 'alone' or 'withService'. */
  #drawDestination({ layout }, ctx, { id, latin }, text, set, w, h, top, color) {
    const { destination, romaji, boxes } = layout;
    if (boxes?.[id]) {
      [...text].forEach((c, i) => {
        const [x0, y0, x1, y1] = boxes[id][i];
        drawKanji(ctx, c, [x0 * w, top + y0 * h, x1 * w, top + y1 * h], color);
      });
    } else {
      const { x, cell } = destination[set][text.length];
      drawCells(ctx, text, x.map((v) => v * w), top + destination.y * h, [cell[0] * w, cell[1] * h], color);
    }
    const x = romaji.at?.[id] ?? romaji[set];
    drawRomaji(ctx, latin, x * w, top + romaji.baseline * h, { capHeight: romaji.capHeight * h, stretch: romaji.stretch }, color);
  }

  #drawSide(type, ctx, frame, palette, w, h, film) {
    const service = this.#find('services', frame.service);
    const top = (film - h) / 2;
    ctx.fillStyle = palette.paper;
    ctx.fillRect(0, 0, w, film);
    if (service.ground) {
      ctx.fillStyle = palette[service.ground];
      ctx.fillRect(0, 0, w * type.layout.split, film);
    }
    if (service.ground || !frame.destination) this.#drawService(type, ctx, service, w, h, top, service.ground ? palette.white : palette.ink);
    if (!frame.destination) return;
    const destination = this.#find('destinations', frame.destination);
    this.#drawDestination(type, ctx, destination, destination.ja, service.ground ? 'withService' : 'alone', w, h, top, palette.ink);
  }

  #drawFront(type, ctx, frame, palette, w, h, film) {
    const service = frame.service && this.#find('services', frame.service);
    const top = (film - h) / 2;
    ctx.fillStyle = service?.ground ? palette[`front-${service.ground}`] : palette['front-paper'];
    ctx.fillRect(0, 0, w, film);
    if (service) {
      this.#drawService(type, ctx, service, w, h, top, palette[service.ground ? 'front-white' : 'front-ink']);
      return;
    }
    const destination = this.#find('destinations', frame.destination);
    this.#drawDestination(type, ctx, destination, destination.front ?? destination.ja, 'alone', w, h, top, palette['front-ink']);
  }

  #show(typeId, sign, animate) {
    if (sign instanceof LedSign) sign.setContent(this.service, this.destination);
    else sign.goTo(sign.frames.indexOf(typeId === 'front' ? this.frontFrame : this.sideFrame), animate);
  }

  #showAll(animate) {
    this.halted = false;
    for (const [id, sign] of this.signs) this.#show(id, sign, animate);
  }

  /** Show a service. The destination stays if the film has it with this service, else the first one it has is taken. */
  setServiceType(id, { animate = true } = {}) {
    this.service = this.#find('services', id);
    const offered = this.destinationsFor(id);
    if (!offered.includes(this.destination)) this.destination = offered[0] ?? null;
    this.#showAll(animate);
  }

  /** Show a destination. Throws a RangeError if the film does not have it with the present service. */
  setDestination(id, { animate = true } = {}) {
    const destination = this.#find('destinations', id);
    if (!this.destinationsFor(this.service.id).includes(destination)) throw new RangeError(`the film has no frame ${this.service.id}/${id}`);
    this.destination = destination;
    this.#showAll(animate);
  }

  /** 'service' shows the service type on the front sign, 'destination' the destination. */
  setFrontMode(mode, { animate = true } = {}) {
    if (mode !== 'service' && mode !== 'destination') throw new RangeError(`unknown front mode "${mode}"`);
    this.frontMode = mode;
    this.#showAll(animate);
  }

  /** Stop the roll films where they are, possibly between two frames. */
  halt() {
    this.halted = true;
  }

  resume() {
    this.halted = false;
  }

  /** Place one roll film by hand. Fractions rest between two frames. */
  setRollPosition(typeId, position) {
    const sign = this.sign(typeId);
    if (sign instanceof RollSign) sign.setPosition(position);
  }

  /** True while a film still has distance to travel, also when it is halted. */
  get pending() {
    return [...this.signs.values()].some((s) => s instanceof RollSign && s.moving);
  }

  /** Emissive strength of the sign lighting; the caller matches it to its own exposure. */
  setBacklight({ roll = this.backlight.roll, led = this.backlight.led }) {
    this.backlight = { roll, led };
    for (const sign of this.signs.values()) this.#light(sign);
  }

  #light(sign) {
    sign.material.emissiveIntensity = sign instanceof LedSign ? this.backlight.led : this.backlight.roll;
  }

  /** @returns {{active: boolean, changed: boolean, nextIn: number}} */
  update(dt) {
    let changed = false;
    let nextIn = Infinity;
    for (const sign of this.signs.values()) {
      if (sign instanceof LedSign) {
        changed = sign.step(dt) || changed;
        nextIn = Math.min(nextIn, sign.nextIn);
      } else if (sign.moving && !this.halted) {
        sign.step(dt);
        changed = true;
      }
    }
    return { active: this.pending && !this.halted, changed, nextIn };
  }

  dispose() {
    for (const sign of this.signs.values()) sign.dispose();
    this.signs.clear();
  }
}
