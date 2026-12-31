import { Box3, Color, MathUtils, Object3D, SpotLight, Vector3 } from 'three';
import { readPantograph } from './pantograph.js';

const DOOR = /^door_([LR])(\d)_([ab])$/;
const LAMP = /^(head|tail)light_(front|rear)_([LR])/;
const DOOR_TRAVEL = 0.62;
const SIDE_LAMP = /^side_lamp_([LR])/;
const SIDE_LAMP_GLOW = new Color(1, 0.035, 0.015);

// Emissive colours of a lit lens. The head lamps are incandescent sealed beams, the tail lamps red behind a clear lens.
const LAMPS = {
  head: { color: new Color(1, 0.82, 0.52), strength: 3.2 },
  tail: { color: new Color(1, 0.035, 0.02), strength: 1.5 },
};

const children = (node, pattern) => node.children.filter((c) => pattern.test(c.name));

/** One car: binds the nodes named in CONTRACT.md and moves them. Missing nodes switch the matching capability off. */
export class Car {
  /**
   * @param {object} def entry of formation.json
   * @param {import('three').Object3D} scene glTF scene that contains the node <carId>
   */
  constructor(def, scene, { dimensions, lampLights = true } = {}) {
    this.def = def;
    this.id = def.id;
    this.root = scene.getObjectByName(def.id) ?? scene;
    this.root.removeFromParent();
    this.materials = new Set();
    this.doors = [];
    this.opening = new Map();            // 'L1' .. 'R3' -> 0..1
    this.sideLamps = { L: [], R: [] };
    this.saloon = null;                  // see setSaloon
    this.axles = [];
    this.lamps = { head: null, tail: null };
    this.displays = { side: [], front: [] };

    this.root.updateMatrixWorld(true);
    this.root.traverse((o) => this.#bind(o));

    this.bogies = [1, 2].map((i) => this.root.getObjectByName(`bogie_${i}`) ?? null);
    const radius = (dimensions?.values?.wheelDiameter?.value ?? 0.86) / 2;
    for (const bogie of this.bogies) {
      // Both bogies hold axle_1 and axle_2; loaders may add a suffix to the second pair.
      for (const node of bogie ? children(bogie, /^axle_/) : []) {
        this.axles.push({ node, radius: node.userData.wheelRadius ?? radius });
      }
    }
    this.couplers = {
      front: this.root.getObjectByName('coupler_front') ?? null,
      rear: this.root.getObjectByName('coupler_rear') ?? null,
    };
    this.pantograph = readPantograph(this.root.getObjectByName('pantograph'));
    if (lampLights && this.lamps.head) this.#addBeam();

    this.capabilities = {
      doors: { L: this.doors.some((d) => d.side === 'L'), R: this.doors.some((d) => d.side === 'R') },
      headlights: Boolean(this.lamps.head),
      taillights: Boolean(this.lamps.tail),
      pantograph: Boolean(this.pantograph),
      wheels: this.axles.length > 0,
      displaySide: this.displays.side.length > 0,
      displayFront: this.displays.front.length > 0,
    };
  }

  #bind(o) {
    if (o.isMesh) {
      for (const m of [o.material].flat()) {
        this.materials.add(m);
        // Alpha-blended lettering and glass must not hide what is drawn after them.
        if (m.transparent) m.depthWrite = false;
      }
      // Wipers and grab bars are thinner than a texel of the shadow map; their shadows break up into dots.
      o.castShadow = !o.material.transparent && !/^front_trim/.test(o.name) && o.parent?.name !== 'front_trim';
      o.receiveShadow = true;
    }
    const door = DOOR.exec(o.name);
    if (door) {
      this.doors.push({ node: o, name: o.name, side: door[1], number: Number(door[2]), closed: o.position.z, direction: door[3] === 'a' ? 1 : -1 });
      this.opening.set(door[1] + door[2], 0);
    }
    const lamp = LAMP.exec(o.name);
    if (lamp && !LAMP.test(o.parent?.name ?? '')) this.#bindLamp(o, lamp[1], lamp[2]);
    const sideLamp = SIDE_LAMP.exec(o.name);
    if (sideLamp) {
      for (const mesh of this.#meshes(o)) {
        mesh.material = mesh.material.clone();
        this.materials.add(mesh.material);
        this.sideLamps[sideLamp[1]].push(mesh.material);
      }
      this.#sideLamp(sideLamp[1]);
    }
    if (/^display_side_[LR]$/.test(o.name)) this.displays.side.push(...this.#meshes(o));
    if (/^display_front_(front|rear)$/.test(o.name)) this.displays.front.push(...this.#meshes(o));
  }

  #meshes(o) {
    const list = [];
    o.traverse((c) => c.isMesh && list.push(c));
    return list;
  }

  #bindLamp(node, kind, end) {
    const group = (this.lamps[kind] ??= { end, on: false, nodes: [], materials: new Map() });
    group.nodes.push(node);
    for (const mesh of this.#meshes(node)) {
      const source = mesh.material;
      if (!group.materials.has(source)) {
        const own = source.clone();
        own.emissive.copy(LAMPS[kind].color);
        own.emissiveIntensity = 0;
        own.userData.opacityOff = own.opacity;
        group.materials.set(source, own);
        this.materials.add(own);
      }
      mesh.material = group.materials.get(source);
      mesh.castShadow = false;
    }
  }

  #addBeam() {
    const { nodes, end } = this.lamps.head;
    const at = new Vector3();
    for (const n of nodes) at.add(this.root.worldToLocal(n.getWorldPosition(new Vector3())));
    at.divideScalar(nodes.length);
    const dir = end === 'front' ? 1 : -1;
    const beam = new SpotLight(0xffdfae, 0, 90, 0.34, 0.9, 1.6);
    beam.name = 'headlight_beam';
    beam.position.set(at.x, at.y, at.z + 0.15 * dir);
    beam.target = new Object3D();
    beam.target.position.set(at.x, -0.6, at.z + 32 * dir);
    this.root.add(beam, beam.target);
    this.beam = beam;
    this.beamPower = 60;
  }

  /** All doors of one side. @param {'L' | 'R'} side @param {number} open 0..1 */
  setDoors(side, open) {
    for (const key of this.opening.keys()) if (key[0] === side) this.setDoor(side, Number(key[1]), open);
  }

  /** One door; its two leaves always move together. @param {'L' | 'R'} side @param {number} number 1..3 from the 中津川 end */
  setDoor(side, number, open) {
    const v = MathUtils.clamp(open, 0, 1);
    this.opening.set(side + number, v);
    for (const d of this.doors) if (d.side === side && d.number === number) d.node.position.z = d.closed + d.direction * v * DOOR_TRAVEL;
    this.saloon?.moveLeaves();
    this.#sideLamp(side);
  }

  /** Middle of a doorway in the frame of the scene. @returns {Vector3} */
  doorway(side, number) {
    const leaves = this.doors.filter((d) => d.side === side && d.number === number);
    const z = leaves.reduce((sum, d) => sum + d.closed, 0) / leaves.length;
    return this.root.localToWorld(new Vector3(side === 'L' ? 1.4 : -1.4, 2.2, z));
  }

  /** The red lamp on the side of the car is lit from the first movement until the last door of that side is shut. */
  #sideLamp(side) {
    const on = [...this.opening].some(([key, v]) => key[0] === side && v > 0);
    for (const m of this.sideLamps[side]) {
      m.emissive.copy(SIDE_LAMP_GLOW);
      m.emissiveIntensity = on ? 1.15 : 0;
    }
  }

  /** Furnish the car with a loaded saloon, or take it out again with null. */
  setSaloon(saloon) {
    this.saloon?.root.removeFromParent();
    this.saloon = saloon;
    this.showSaloon(true);
    if (!saloon) return;
    this.root.add(saloon.root);
    saloon.place();
    saloon.moveLeaves();
  }

  /** From afar the plain interior of the body does, at a fraction of the cost. @param {boolean} near show the furnished saloon */
  showSaloon(near) {
    const furnished = Boolean(this.saloon) && near;
    if (this.saloon) this.saloon.root.visible = furnished;
    // The saloon has its own leaves of the gangway doors; those of the body stand in for them from afar.
    for (const end of ['front', 'rear']) {
      const leaf = this.root.getObjectByName(`gangway_door_${end}`);
      if (leaf) leaf.visible = !(furnished && this.saloon.gangways[end]);
    }
    this.root.getObjectByName('interior_provisional')?.traverse((o) => {
      if (o.isMesh) o.visible = !furnished;
    });
  }

  /** Roller blind between cab and saloon; kept for the time the saloon is loaded. @param {'driver' | 'door'} name @param {number} down 1 = lowered */
  setCabBlind(name, down) {
    this.saloon?.setBlind(name, down);
  }

  /** Roller blind of a window of the saloon; kept for the time the saloon is loaded. @param {number} index see Saloon.shades @param {number} down 0..1 */
  setWindowBlind(index, down) {
    this.saloon?.setShade(index, down);
  }

  /** Sliding door to the next car; only a loaded saloon has one that moves. @param {'front' | 'rear'} end @param {number} open 0..1 */
  setGangwayDoor(end, open) {
    this.saloon?.setGangwayDoor(end, open);
  }

  /**
   * Turn or slide something in the driver's cab: 'partition_door', 'driver_door', 'crew_door_L', 'crew_door_R', 'front_gangway_door', 'master_controller',
   * 'brake_valve', 'reverser', 'gauge_speed', 'gauge_pressure_main', 'gauge_pressure_brake', 'gauge_voltage'.
   * Only a loaded saloon has them. @param {string} name @param {number} value 0..1
   */
  setCabPart(name, value) {
    this.saloon?.cab?.set(name, value);
  }

  /** The panes of the body are tinted for the view from outside. Somebody inside looks through the panes of the saloon, which mirror the room and not the sky. */
  setInside(inside) {
    for (const m of this.materials) {
      if (m.name !== 'mat_glass_window') continue;
      m.visible = !inside;
    }
  }

  /** @param {number} raise 0 = folded, 1 = raised */
  setPantograph(raise) {
    this.pantograph?.(raise);
  }

  /** @param {'head' | 'tail'} kind */
  setLamp(kind, on) {
    const lamp = this.lamps[kind];
    if (!lamp) return;
    lamp.on = Boolean(on);
    for (const m of lamp.materials.values()) {
      m.emissiveIntensity = lamp.on ? LAMPS[kind].strength : 0;
      m.opacity = lamp.on ? 1 : m.userData.opacityOff;
    }
    if (kind === 'head' && this.beam) this.beam.intensity = lamp.on ? this.beamPower : 0;
  }

  /** Saloon lighting seen through the windows: the provisional interior gives off its own colour. */
  setCabinLight(strength) {
    for (const m of this.materials) {
      if (!m.name.startsWith('mat_interior_')) continue;
      m.emissive.copy(m.color);
      m.emissiveIntensity = strength;
    }
  }

  /** Strength of the light cast by the head lamps, matched by the caller to its exposure. */
  setBeamPower(candela) {
    this.beamPower = candela;
    if (this.beam && this.lamps.head.on) this.beam.intensity = candela;
  }

  /** Roll the wheels by a distance in metres; positive runs toward +z. */
  roll(distance) {
    for (const a of this.axles) a.node.rotation.x = (a.node.rotation.x + distance / a.radius) % (Math.PI * 2);
  }

  /** Bogie angle about the vertical axis, for curved track. @param {1 | 2} index */
  setBogieYaw(index, radians) {
    const b = this.bogies[index - 1];
    if (b) b.rotation.y = radians;
  }

  /** @param {'front' | 'rear'} end */
  setCouplerYaw(end, radians) {
    const c = this.couplers[end];
    if (c) c.rotation.y = radians;
  }

  /** Bounds in world space, of the car or of one named node. */
  bounds(name) {
    const node = name ? this.root.getObjectByName(name) : this.root;
    if (!node) return null;
    this.root.updateWorldMatrix(true, true);
    const box = new Box3().setFromObject(node);
    return box.isEmpty() ? null : box;
  }

  dispose() {
    this.saloon?.dispose();
    this.root.removeFromParent();
    this.root.traverse((o) => {
      o.geometry?.dispose();
      if (o.isLight) o.dispose();
    });
    for (const m of this.materials) {
      for (const v of Object.values(m)) if (v?.isTexture) v.dispose();
      m.dispose();
    }
  }
}
