import { CanvasTexture, LinearFilter, LinearMipmapLinearFilter, SRGBColorSpace } from 'three';
import { DisplaySet } from '../../vendor/k20/vehicle/index.js';
import { forgetImage } from '../line/lean.js';

const WIDE = 768;                        // the light models are not looked at from as near as the full one

const half = (canvas) => {
  const c = Object.assign(document.createElement('canvas'), { width: WIDE, height: Math.round(canvas.height * WIDE / canvas.width) });
  const x = c.getContext('2d');
  x.imageSmoothingQuality = 'high';
  x.drawImage(canvas, 0, 0, c.width, c.height);
  return Object.assign(new CanvasTexture(c), { colorSpace: SRGBColorSpace, flipY: false, anisotropy: 8, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, onUpdate: forgetImage });
};

/** Signs of the light models of one service: films as pictures that do not move, lamps as they are, because they change their page. */
export class Plates {
  constructor(displays, type, to, light) {
    Object.assign(this, { displays, type, to, light });
    this.made = new Map();
  }

  #set() {
    const set = new DisplaySet(this.displays);
    set.setServiceType(this.type, { animate: false });
    if (this.to) set.setDestination(this.to, { animate: false });
    set.setBacklight(this.light);
    return set;
  }

  attach(mesh, id) {
    if (!this.made.has(id)) {
      if (this.displays.types[id].kind === 'led') {
        this.live ??= this.#set();
        this.made.set(id, this.live.sign(id).material);
      } else {
        const set = this.#set(), sign = set.sign(id), m = sign.material.clone();
        m.map = half(sign.canvas);
        m.emissiveMap = half(sign.glowCanvas);
        this.made.set(id, m);
        set.dispose();
      }
    }
    mesh.material = this.made.get(id);
  }

  update(dt) {
    this.live?.update(dt);
  }

  dispose() {
    this.live?.dispose();
    for (const m of this.made.values()) { m.map?.dispose(); m.emissiveMap?.dispose(); m.dispose(); }
  }
}
