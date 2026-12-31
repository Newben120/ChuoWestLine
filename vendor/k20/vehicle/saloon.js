import {
  Box3, BufferAttribute, BufferGeometry, CanvasTexture, Color, CustomBlending, InstancedBufferAttribute, InstancedMesh, LinearMipmapLinearFilter, Matrix3, Matrix4, NoColorSpace, OneFactor,
  Mesh, OneMinusSrcAlphaFactor, RepeatWrapping, Sphere, SRGBColorSpace, TextureLoader, TorusGeometry, Vector2, Vector3,
} from 'three';
import { Cab } from './cab.js';
import { loadCarModel, VehicleLoadError } from './glb.js';
import { StrapSway } from './straps.js';

// Saloon of one car: its own model, light that was computed beforehand, and tiling surface details.
// Radiance of a surface = albedo x (lamp light x lamp level + daylight x day level); a level of 1 lights the
// average surface with radiance 1. See blender/bake_interior.py for how the two lights are stored.

const LAMP_GLOW = new Color(1, 0.965, 0.87);
const CUTS = [-3.25, 3.25];             // small parts and seats are drawn in three lengths of the car, so that what is out of sight costs nothing
const CAB_DAY = [1.03, 1, 0.95];
const SPILL = 0.05;                     // light of the saloon that finds its way into a dark cab, as a part of what the cab's own lamp gives
const FAR = 13;                         // small parts of a length this far from the eye are left out, metres to its near edge
const STRAP_NEAR = 3.4;                 // straps further along the car than this are drawn with fewer faces, metres
const BLIND = { x: 1.384, slack: 0.012 };   // window blinds: distance from the axis, and what is seen of one that is rolled up
const GLASS = { day: 0.4, night: 3 };        // reflections of the room in its panes: next to nothing against daylight (N6-12), clear against the dark

/** Surface detail per material: tile, colour multipliers at tone 0 and 1, strength of the relief, and roughness gained per tone; wax = roughness and strength of the reflections on a polished floor (N1). */
const LOOK = {
  im_wall: { tile: 'wall', far: 0.4, lo: [0.9, 0.9, 0.89], hi: [1.1, 1.1, 1.11], bump: 0.5, rough: 0.1 },
  im_door: { tile: 'wall', far: 0.4, lo: [0.9, 0.9, 0.89], hi: [1.1, 1.1, 1.11], bump: 0.5, rough: 0.1 },
  im_ceiling: { tile: 'wall', far: 0.4, lo: [0.96, 0.96, 0.95], hi: [1.04, 1.04, 1.05], bump: 0.15, rough: 0.06 },
  im_ceiling_mid: { tile: 'wall', far: 0.4, lo: [0.96, 0.96, 0.95], hi: [1.04, 1.04, 1.05], bump: 0.15, rough: 0.06 },
  im_board: { tile: 'wall', lo: [0.95, 0.95, 0.95], hi: [1.05, 1.05, 1.05], bump: 0.2, rough: 0.06 },
  im_lid: { tile: 'wall', lo: [0.95, 0.95, 0.95], hi: [1.05, 1.05, 1.05], bump: 0.2, rough: 0.06 },
  im_frame: { tile: 'wall', lo: [0.94, 0.94, 0.93], hi: [1.06, 1.06, 1.07], bump: 0.2, rough: 0.06 },
  im_floor_red: { tile: 'floor', far: 0.25, lo: [0.72, 0.72, 0.72], hi: [1.36, 1.36, 1.36], bump: 0.7, rough: -0.22, wax: [0.05, 1.5] },
  im_floor_olive: { tile: 'floor', far: 0.25, lo: [0.72, 0.72, 0.72], hi: [1.36, 1.36, 1.36], bump: 0.7, rough: -0.22, wax: [0.05, 1.5] },
  im_mat_yellow: { tile: 'mat', lo: [0.34, 0.3, 0.42], hi: [1.35, 1.35, 1.3], bump: 1 },
  im_moquette: { tile: 'moquette', lo: [0.55, 0.45, 0.45], hi: [1.6, 1.85, 1.8], bump: 0.7, pile: 0.8, blend: true, seat: [[0.58, 0.46, 0.55], [1.45, 1.78, 1.85]] },
  im_moquette_priority: { tile: 'priority', lo: [0.94, 0.86, 0.8], hi: [1.25, 1.95, 2.1], bump: 0.7, pile: 0.6, blend: true, seat: [[0.70, 0.66, 1.3], [1.22, 1.62, 3.6]] },
  im_seat_driver: { tile: 'priority', lo: [0.8, 0.8, 0.8], hi: [1.3, 1.3, 1.3], bump: 0.7, pile: 0.6, blend: true },
  im_cab_wall: { tile: 'wall', far: 0.4, lo: [0.93, 0.93, 0.92], hi: [1.07, 1.07, 1.08], bump: 0.4, rough: 0.1 },
  im_cab_ceiling: { tile: 'wall', far: 0.4, lo: [0.96, 0.96, 0.95], hi: [1.04, 1.04, 1.05], bump: 0.2, rough: 0.06 },
  im_cab_floor: { tile: 'floor', far: 0.25, lo: [0.8, 0.8, 0.8], hi: [1.25, 1.25, 1.25], bump: 0.7 },
  im_kick: { tile: 'perforated', lo: [0.02, 0.02, 0.02], hi: [1.1, 1.1, 1.1], bump: 0.6, metal: true },
  im_steel: { tile: 'steel', far: 0.4, lo: [0.86, 0.86, 0.86], hi: [1.12, 1.12, 1.12], bump: 1, rough: 0.12 },
  im_steel_dark: { tile: 'steel', far: 0.4, lo: [0.86, 0.86, 0.86], hi: [1.12, 1.12, 1.12], bump: 1, rough: 0.12 },
  im_kick_plain: { tile: 'steel', far: 0.4, lo: [0.86, 0.86, 0.86], hi: [1.12, 1.12, 1.12], bump: 1, rough: 0.12 },
};

const VERTEX_DECL = /* glsl */ `#include <common>
attribute vec2 lightUv;
uniform mat4 carInverse;
varying vec2 vLightUv, vSeat;
varying vec3 vCar, vTile, vTileN;`;
const VERTEX_MAIN = /* glsl */ `#include <project_vertex>
{
  vec4 q = vec4(transformed, 1.0);
  #ifdef USE_INSTANCING
  q = instanceMatrix * q;
  #endif
  vCar = (carInverse * modelMatrix * q).xyz;
  vTile = transformed;                      // details stick to a door leaf that moves
  vTileN = objectNormal;
  vLightUv = lightUv;
  vSeat = uv;
}`;
const FRAGMENT_DECL = /* glsl */ `#include <common>
varying vec2 vLightUv, vSeat;
varying vec3 vCar, vTile, vTileN;
uniform mat4 carInverse;
float relief = 0.0;                         // light gained or lost on a slope that the baked light does not know
uniform mat3 probeTurn;
uniform vec3 probeAt, roomMin, roomMax, lampLevel, dayLevel;
uniform vec2 lightScale;
uniform float probeOn;
#ifdef LIGHT_PICTURE
uniform sampler2D lampMap, dayMap;
#endif
#ifdef SEAT
uniform sampler2D seatMap;                  // slopes and tone of one cover, four side by side
uniform vec3 seatLo, seatHi;
vec3 seatTexel;
#endif
#ifdef DETAIL
uniform sampler2D detailMap;
uniform vec4 detail;                        // 1 / tile size, relief, roughness per tone, pile
uniform vec3 toneLo, toneHi;
vec3 tileTexel, tileA, tileB;
vec3 tileAt(vec2 p, vec2 dx, vec2 dy) {
  vec3 t = textureGrad(detailMap, p * detail.x, dx * detail.x, dy * detail.x).rgb;
  // the same picture, turned and far larger, breaks up the repetition
  float far = texture2D(detailMap, mat2(0.8, 0.6, -0.6, 0.8) * p * detail.x * 0.093).b;
  return vec3(t.rg * 2.0 - 1.0, t.b + (far - TONE_MEAN) * TONE_FAR);
}
#endif`;

// The car's own frame gives the plane of a tile: floor (z, x), sides (z, y), ends (x, y).
const DETAIL_COLOR = /* glsl */ `#include <color_fragment>
#ifdef DETAIL
{
  vec3 n = abs(vTileN), dx = dFdx(vTile), dy = dFdy(vTile);
  if (n.z > max(n.x, n.y)) {
    tileTexel = tileAt(vTile.xy, dx.xy, dy.xy); tileA = vec3(1.0, 0.0, 0.0); tileB = vec3(0.0, 1.0, 0.0);
  } else {
    #ifdef DETAIL_BLEND
    float k = smoothstep(0.35, 0.65, n.y / (n.x + n.y));
    #else
    float k = step(n.x, n.y);
    #endif
    vec3 a = k < 1.0 ? tileAt(vTile.zy, dx.zy, dy.zy) : vec3(0.0), b = k > 0.0 ? tileAt(vTile.zx, dx.zx, dy.zx) : vec3(0.0);
    tileTexel = mix(a, b, k); tileA = vec3(0.0, 0.0, 1.0); tileB = normalize(vec3(k, 1.0 - k, 0.0));
  }
  diffuseColor.rgb *= mix(toneLo, toneHi, tileTexel.b);
}
#endif
#ifdef SEAT
seatTexel = texture2D(seatMap, vSeat).rgb;
diffuseColor.rgb *= mix(seatLo, seatHi, seatTexel.b);
#endif`;
const DETAIL_ROUGH = /* glsl */ `#include <roughnessmap_fragment>
#ifdef DETAIL
roughnessFactor = clamp(roughnessFactor + (tileTexel.b - 0.5) * detail.z, 0.05, 1.0);
#endif`;
const DETAIL_NORMAL = /* glsl */ `#include <normal_fragment_maps>
#ifdef DETAIL
{
  mat3 toView = mat3(viewMatrix) * transpose(mat3(carInverse));
  vec3 slope = (tileA * tileTexel.x + tileB * tileTexel.y) * detail.y;
  #ifdef SEAT
  vec3 px = dFdx(vCar), py = dFdy(vCar);
  vec2 sx = dFdx(vSeat), sy = dFdy(vSeat);
  float turn = sign(sx.x * sy.y - sy.x * sx.y);
  vec2 fold = (seatTexel.rg * 2.0 - 1.0) * 0.8;
  slope += turn * (normalize(px * sy.y - py * sx.y + 1e-9) * fold.x + normalize(py * sx.x - px * sy.x + 1e-9) * fold.y);
  #endif
  // most light comes from above and from the middle of the car
  relief = dot(slope, vec3(-0.45 * sign(vCar.x), 0.75, 0.3));
  normal = normalize(normal + toView * slope);
  // pile catches light at a glancing angle
  diffuseColor.rgb *= 1.0 + detail.w * pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 3.0);
}
#endif`;
const LIGHT = /* glsl */ `
#ifdef LIGHT_PICTURE
vec3 lampL = texture2D(lampMap, vLightUv).rgb, dayL = texture2D(dayMap, vLightUv).rgb;
#else
vec3 lampL = vec3(vLightUv.x), dayL = vec3(vLightUv.y);
#endif
vec3 baked = lampL * lampL * lightScale.x * lampLevel + dayL * dayL * lightScale.y * dayLevel;
baked *= clamp(1.0 + relief, 0.3, 1.3);
#ifdef ROUND
// one value for the whole part: more light comes from the lamps and the ceiling than from the floor
baked *= 0.80 + 0.40 * normalize(mat3(carInverse) * transformDirectionByInverseViewMatrix(normal, viewMatrix)).y;
#endif
irradiance += PI * baked;
#ifdef ENVMAP_TYPE_PMREM
{
  // reflection of the room: the ray meets the walls of a box, and the cube picture is looked up from its centre
  vec3 r = reflect(-geometryViewDir, geometryNormal);
  r = normalize(mix(r, geometryNormal, pow4(material.roughness)));
  r = normalize(mat3(carInverse) * transformDirectionByInverseViewMatrix(r, viewMatrix));
  vec3 e = max((roomMax - vCar) / r, (roomMin - vCar) / r);
  vec3 q = vCar + r * max(min(min(e.x, e.y), e.z), 0.02) - probeAt;
  float open = clamp(dot(baked, vec3(0.333)) / max(dot(lampLevel + dayLevel, vec3(0.333)) * 0.45, 1e-4), 0.0, 1.0);
  vec3 seen = textureLod(envMap, probeTurn * q, roughnessToMip(material.roughness)).rgb;
  seen = mix(seen, vec3(dot(seen, vec3(0.2126, 0.7152, 0.0722))), max(metalnessFactor * 0.7, PALE));   // white balance, as for the baked light
  radiance += seen * envMapIntensity * probeOn * mix(0.25, 1.0, open);
}
#endif`;

// The tone curve takes a little off every colour, up to 0.04. Outside that makes up for the gloss of the sky on everything. In the cab,
// where most things are black, it swallows them and leaves only their tint: this gives back what the curve is about to take from the dark end.
const DARK_END = /* glsl */ `#if defined( CAB_DARK ) && defined( TONE_MAPPING )
{
  float dark = max(min(gl_FragColor.r, min(gl_FragColor.g, gl_FragColor.b)) * toneMappingExposure, 0.0);
  float want = mix(dark < 0.08 ? 6.25 * dark * dark : dark - 0.04, dark, CAB_DARK * (1.0 - smoothstep(0.05, 0.3, dark)));
  gl_FragColor.rgb += ((want < 0.04 ? sqrt(want / 6.25) : want + 0.04) - dark) / toneMappingExposure;
}
#endif
#include <tonemapping_fragment>`;

const PRINTED = /^im_(print|decal|map|cab_print|cab_lit|cab_dial)$/;   // the first texture coordinates are those of a picture
const PICTURED = /^(saloon_lit|saloon_seat|cab_lit|partition_door|driver_door|((gangway_|front_gangway_|crew_)?door_.*|front_gangway_door)_in)$/;   // surfaces whose light is a picture
/** Parts of the door between saloon and cab that face the saloon, although they turn with the door. */
const SALOON_SIDE = (mesh) => mesh.material.name === 'im_blind' || [mesh, mesh.parent].some((o) => /^partition_door_(front_fine|print)$/.test(o.name) || (o.name === 'partition_door' && mesh.material.name === 'im_wall'));
const SHADE = new Matrix4();
const SIZE = new Vector3();
const load = (url, options = {}) => new TextureLoader().loadAsync(url).then((t) => Object.assign(t, options));
let shared = null;                      // pictures used by all cars, fetched with the first saloon
let cabPictures = null;                 // and by the two cabs

/** Cut the strip of details into textures that repeat. */
function cutTiles(image, { size, tiles }) {
  return Object.fromEntries(Object.entries(tiles).map(([name, t]) => {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = size;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(image, 0, t.row * size, size, size, 0, 0, size, size);
    const { data } = ctx.getImageData(0, 0, size, size);
    let mean = 0;
    for (let i = 2; i < data.length; i += 4) mean += data[i];
    const texture = Object.assign(new CanvasTexture(canvas), { colorSpace: NoColorSpace, wrapS: RepeatWrapping, wrapT: RepeatWrapping, minFilter: LinearMipmapLinearFilter, anisotropy: 8 });
    return [name, { ...t, texture, mean: mean / (data.length / 4) / 255 }];
  }));
}

function sharedPictures(base) {
  shared ??= Promise.all([
    load(`${base}atlas.webp`, { flipY: false, colorSpace: SRGBColorSpace, anisotropy: 8 }),
    load(`${base}map.webp`, { flipY: false, colorSpace: SRGBColorSpace, anisotropy: 8 }),
    load(`${base}seat.webp`, { flipY: false, colorSpace: NoColorSpace, wrapS: RepeatWrapping, anisotropy: 8 }),
    load(`${base}detail.webp`),
    fetch(`${base}detail.json`).then((r) => r.json()),
  ]).then(([atlas, map, seat, strip, meta]) => ({ atlas, map, seat, tiles: cutTiles(strip.image, meta) })).catch((e) => {
    shared = null;
    throw e;
  });
  return shared;
}

function sharedCab(base) {
  cabPictures ??= load(`${base}cab.webp`, { flipY: false, colorSpace: SRGBColorSpace, anisotropy: 8 }).catch((e) => {
    cabPictures = null;
    throw e;
  });
  return cabPictures;
}

/** A ring of the same size as the given one, with a quarter of its faces. */
function coarseRing(geometry) {
  geometry.computeBoundingBox();
  const { min, max } = geometry.boundingBox;
  const tube = (max.z - min.z) / 2;
  return new TorusGeometry((max.x - min.x) / 2 - tube, tube, 6, 14).translate(0, (min.y + max.y) / 2, 0);
}

/** A room that reflections are worked out for: a box in the frame of the car. */
const room = (z, y = [1.18, 3.465]) => ({ min: new Vector3(-1.4, y[0], Math.min(...z)), max: new Vector3(1.4, y[1], Math.max(...z)) });
const zone = (r) => ({
  probeTurn: { value: new Matrix3() }, probeAt: { value: new Vector3() }, probeOn: { value: 0 }, roomMin: { value: r.min }, roomMax: { value: r.max },
});

export class Saloon {
  /** @param {object} pictures @param {{saloon: [number, number], cab?: [number, number]}} rooms ends of the saloon and of the cab, z in the frame of the car */
  constructor(car, scene, pictures, rooms) {
    const { lamp, day } = pictures;
    this.car = car;
    this.root = scene.getObjectByName(`${car.id}_interior`) ?? scene;
    this.root.removeFromParent();
    this.pictures = pictures;
    /** Rooms for reflections, in the frame of the car. */
    this.room = room(rooms.saloon);
    this.cabRoom = rooms.cab ? room(rooms.cab) : null;
    this.zones = { saloon: zone(this.room), ...(this.cabRoom && { cab: { ...zone(this.cabRoom), lampLevel: { value: new Color() }, dayLevel: { value: new Color() } } }) };
    this.materials = new Map();
    this.uniforms = {
      carInverse: { value: new Matrix4() },
      lampLevel: { value: new Color(0.5, 0.5, 0.5) },
      dayLevel: { value: new Color(0.3, 0.3, 0.3) },
      lightScale: { value: new Vector2(...(this.root.userData.light ?? [9, 9])) },
      lampMap: { value: lamp },
      dayMap: { value: day },
    };
    this.lampsOn = true;
    this.cabLampOn = false;
    this.level = { lamp: 0.5, day: [0.3, 0.3, 0.3] };
    this.cutoutLamps = [];
    this.lengths = [];
    /** How far the blinds to the cab are lowered. */
    this.blinds = { driver: 1, door: 1 };
    this.#bind();
    this.#straps();
    this.#shades();
    this.#attachLeaves();
    this.#gangwayDoors();
    const cab = this.root.getObjectByName('cab');
    /** The driver's cab, or null. */
    this.cab = cab && this.cabRoom ? new Cab(cab, car) : null;
    const cloth = this.cab && this.root.getObjectByName('cab_blind_driver');
    /** Where the blind behind the driver hangs, in the frame of the car. */
    this.cabWindow = cloth ? new Box3().setFromObject(cloth) : null;
    this.place();
    this.#light();
  }

  // ---- Binding ----

  #bind() {
    const meshes = [];
    this.root.traverse((o) => o.isMesh && meshes.push(o));
    for (const mesh of meshes) {
      const g = mesh.geometry;
      const light = g.attributes.uv1 ?? (PRINTED.test(mesh.material.name) ? null : g.attributes.uv);
      if (light) g.setAttribute('lightUv', light);
      if (g.attributes.uv1) g.deleteAttribute('uv1');
      let picture = false;
      let own = false;                   // light of its own, corner by corner
      let room = 'saloon';               // whose lamps light it
      for (let p = mesh; p && p !== this.root; p = p.parent) {
        if (p.name === 'cab' && !SALOON_SIDE(mesh)) room = 'cab';
        if (picture || own) continue;
        if (PICTURED.test(p.name)) picture = true;
        if (/_(fine|print|glass)$|^cab_blind_/.test(p.name)) own = true;
      }
      const lampNode = /^cutout_lamp_([LR])_(\d)/.exec(mesh.name);
      if (mesh.material.name === 'im_cab_blind') room = 'cab';
      const pilot = [mesh.name, mesh.parent.name].includes('lamp_doors_closed') ? 'pilot' : undefined;
      mesh.material = this.#material(mesh.material, picture, lampNode?.[0] ?? pilot, this.cabRoom ? room : 'saloon');
      if (lampNode) this.cutoutLamps.push({ side: lampNode[1], door: Number(lampNode[2]), material: mesh.material });
      mesh.castShadow = !mesh.material.transparent && mesh.material.name !== 'im_tube';
      mesh.receiveShadow = true;
      mesh.matrixAutoUpdate = false;
      mesh.updateMatrix();
      if (mesh.parent !== this.root && /^saloon_(fine|seat)$/.test(mesh.parent.name)) this.#cut(mesh, mesh.parent.name === 'saloon_fine');
      else if (/^saloon_(fine|seat)$/.test(mesh.name)) this.#cut(mesh, mesh.name === 'saloon_fine');
      if (this.cabRoom && [mesh.name, mesh.parent?.name].includes('cab_fine')) this.lengths.push({ mesh, z: [this.cabRoom.min.z, this.cabRoom.max.z] });
    }
  }

  /** Replace a mesh by one for each length of the car. They share their vertices. */
  #cut(mesh, small) {
    const { index, attributes } = mesh.geometry;
    const z = attributes.position;
    const lists = [[], [], []];
    for (let i = 0; i < index.count; i += 3) {
      const t = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
      const at = (z.getZ(t[0]) + z.getZ(t[1]) + z.getZ(t[2])) / 3;
      lists[at < CUTS[0] ? 0 : at < CUTS[1] ? 1 : 2].push(...t);
    }
    const p = new Vector3();
    for (const [k, list] of lists.entries()) {
      if (!list.length) continue;
      const g = new BufferGeometry();
      for (const [name, a] of Object.entries(attributes)) g.setAttribute(name, a);
      g.setIndex(new BufferAttribute(new (z.count > 65535 ? Uint32Array : Uint16Array)(list), 1));
      const lo = new Vector3(Infinity, Infinity, Infinity);
      const hi = new Vector3(-Infinity, -Infinity, -Infinity);
      for (const i of list) {
        p.fromBufferAttribute(z, i);
        lo.min(p);
        hi.max(p);
      }
      g.boundingSphere = new Sphere(lo.clone().add(hi).multiplyScalar(0.5), lo.distanceTo(hi) / 2);
      const part = new Mesh(g, mesh.material);
      Object.assign(part, { name: `${mesh.name}_${k}`, castShadow: mesh.castShadow, receiveShadow: true, matrixAutoUpdate: false });
      part.matrix.copy(mesh.matrix);
      mesh.parent.add(part);
      if (small) this.lengths.push({ mesh: part, z: [CUTS[k - 1] ?? this.room.min.z, CUTS[k] ?? this.room.max.z] });
    }
    mesh.removeFromParent();
  }

  /** Leave out the small parts of lengths that are far away. @param {number} z the eye, in the frame of the car @param {number} [reach] factor on the distance @param {boolean} [close] near enough for the rivets of a strap */
  thin(z, reach = 1, close = true) {
    for (const l of this.lengths) l.mesh.visible = Math.max(l.z[0] - z, z - l.z[1]) < FAR * reach;
    this.#sortStraps(close ? z : Infinity);
  }

  #material(source, picture, own, zoneName) {
    const key = `${source.name}|${picture}|${own ?? ''}|${zoneName}`;
    if (this.materials.has(key)) return this.materials.get(key);
    const m = source.clone();
    m.userData.zone = zoneName;
    this.materials.set(key, m);
    const look = LOOK[m.name];
    const tile = look && this.pictures.tiles[look.tile];
    const uniforms = { ...this.uniforms, ...this.zones[zoneName] };
    m.defines = { ...m.defines };
    if (picture) m.defines.LIGHT_PICTURE = 1;
    if (/^im_(ring|belt)/.test(m.name)) m.defines.ROUND = 1;
    m.defines.PALE = zoneName === 'cab' ? '0.85' : '0.0';       // the dark desk must not take on the blue of the sky
    if (zoneName === 'cab') m.defines.CAB_DARK = '0.85';
    if (tile) {
      m.defines.DETAIL = 1;
      m.defines.TONE_MEAN = tile.mean.toFixed(4);
      m.defines.TONE_FAR = (look.far ?? 0).toFixed(3);         // not for ribs and holes, which would turn into stripes
      if (look.blend) m.defines.DETAIL_BLEND = 1;
      Object.assign(uniforms, {
        detailMap: { value: tile.texture },
        detail: { value: [1 / tile.metres, tile.relief * look.bump, look.rough ?? 0, look.pile ?? 0] },
        toneLo: { value: new Vector3(...look.lo) },
        toneHi: { value: new Vector3(...look.hi) },
      });
    }
    if (look?.seat) {
      m.defines.SEAT = 1;
      Object.assign(uniforms, { seatMap: { value: this.pictures.seat }, seatLo: { value: new Vector3(...look.seat[0]) }, seatHi: { value: new Vector3(...look.seat[1]) } });
    }
    if (PRINTED.test(m.name)) m.map = this.pictures[{ im_map: 'map', im_cab_print: 'cab', im_cab_lit: 'cab', im_cab_dial: 'cab' }[m.name] ?? 'atlas'];
    if (m.name === 'im_tube' || m.name === 'im_cab_tube') m.emissive.copy(LAMP_GLOW);
    if (look?.wax) [m.roughness, m.envMapIntensity] = look.wax;
    if (m.name === 'im_ring') m.color.multiplyScalar(1.3);      // milky plastic, lit through as well
    if (m.name === 'im_decal') m.transparent = true;
    const glass = m.name === 'im_glass';
    if (m.transparent) m.depthWrite = false;
    if (glass) Object.assign(m, { opacity: 0.05, envMapIntensity: GLASS.day, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor });
    m.dithering = true;
    m.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', VERTEX_DECL).replace('#include <project_vertex>', VERTEX_MAIN);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', FRAGMENT_DECL)
        .replace('#include <color_fragment>', DETAIL_COLOR)
        .replace('#include <roughnessmap_fragment>', DETAIL_ROUGH)
        .replace('#include <normal_fragment_maps>', DETAIL_NORMAL)
        .replace('#include <lights_fragment_maps>', LIGHT)
        .replace('#include <tonemapping_fragment>', DARK_END);
    };
    m.customProgramCacheKey = () => 'saloon';
    m.needsUpdate = true;
    return m;
  }

  #straps() {
    const node = this.root.getObjectByName('straps');
    if (!node) return;
    const { places, light } = node.userData;
    const kinds = ['strap_grey', 'strap_orange'].map((n) => node.getObjectByName(n));
    const straps = [];
    for (let i = 0; i < places.length; i += 5) {
      const [x, y, z, across, kind] = places.slice(i, i + 5);
      const k = (i / 5) * 2;
      straps.push({ at: new Vector3(x, y, z), across: Boolean(across), kind, light: [light[k], light[k + 1]] });
    }
    this.sway = new StrapSway(straps);
    this.strapMeshes = [];
    kinds.forEach((source, kind) => {
      if (!source) return;
      const own = straps.map((s, i) => i).filter((i) => straps[i].kind === kind);
      const parts = [];
      source.traverse((o) => o.isMesh && parts.push(o));
      for (const { geometry, material } of parts) {
        const add = (g, far) => {
          const mesh = new InstancedMesh(g, material, own.length);
          mesh.name = `straps_${kind}${far ? '_far' : ''}`;
          g.setAttribute('lightUv', new InstancedBufferAttribute(new Float32Array(own.length * 2), 2));
          mesh.castShadow = false;
          mesh.receiveShadow = true;
          mesh.boundingSphere = new Sphere(new Vector3(0, 3, 0), 10);          // wherever its straps are in the car
          this.strapMeshes.push({ mesh, own, far, index: [] });
          node.add(mesh);
        };
        add(geometry, false);
        // Far from the eye a strap is a belt and a coarser ring, without plates and rivets.
        if (/^im_ring/.test(material.name)) add(coarseRing(geometry), true);
        else if (/^im_belt(_orange)?$/.test(material.name)) add(geometry.clone(), true);
      }
      source.removeFromParent();
    });
    this.#sortStraps(0);
  }

  /** Straps close to the eye are drawn in full. @param {number} z the eye, in the frame of the car */
  #sortStraps(z) {
    if (!this.sway) return;
    const { straps } = this.sway;
    const near = straps.map((s) => Math.abs(s.at.z - z) < STRAP_NEAR);
    const key = near.map(Number).join('');
    if (key === this.strapKey) return;
    this.strapKey = key;
    for (const m of this.strapMeshes) {
      m.index = m.own.filter((i) => near[i] !== m.far);
      m.mesh.count = m.index.length;
      m.mesh.visible = m.index.length > 0;
      const { lightUv } = m.mesh.geometry.attributes;
      m.index.forEach((i, k) => lightUv.setXY(k, ...straps[i].light));
      lightUv.needsUpdate = true;
    }
    this.#poseStraps();
  }

  #poseStraps() {
    for (const { mesh, index } of this.strapMeshes ?? []) {
      index.forEach((i, k) => mesh.setMatrixAt(k, this.sway.matrix(i)));
      mesh.instanceMatrix.needsUpdate = true;
    }
  }

  /** Roller blinds of the windows: one cloth and one bar, drawn once for every window. */
  #shades() {
    this.shades = [];
    const node = this.root.getObjectByName('shades');
    if (!node) return;
    const { places, light = [] } = node.userData;
    for (let i = 0; i < places.length; i += 5) {
      const [side, z, width, low, high] = places.slice(i, i + 5);
      this.shades.push({ side, z, width, low, high, down: 0 });
    }
    const lights = new Float32Array(this.shades.flatMap((_, i) => [light[i * 2] ?? 0.4, light[i * 2 + 1] ?? 0.5]));
    this.shadeMeshes = [];
    for (const kind of ['shade_cloth', 'shade_bar']) {
      const source = node.getObjectByName(kind);
      if (!source) continue;
      const parts = [];
      source.traverse((o) => o.isMesh && parts.push(o));
      for (const part of parts) {
        const mesh = new InstancedMesh(part.geometry, part.material, this.shades.length);
        mesh.name = kind;
        mesh.geometry.setAttribute('lightUv', new InstancedBufferAttribute(lights, 2));
        mesh.castShadow = mesh.receiveShadow = true;
        mesh.frustumCulled = false;
        this.shadeMeshes.push({ mesh, cloth: kind === 'shade_cloth' });
        node.add(mesh);
      }
      source.removeFromParent();
    }
    this.shades.forEach((_, i) => this.setShade(i, 0));
  }

  /** Blind of a window. @param {number} index place in `shades` @param {number} down 0 = rolled up, 1 = lowered; it stops anywhere */
  setShade(index, down) {
    const s = this.shades[index];
    if (!s) return;
    s.down = Math.min(Math.max(down, 0), 1);
    const drop = BLIND.slack + (s.high - s.low - BLIND.slack) * s.down;
    for (const { mesh, cloth } of this.shadeMeshes) {
      // The cloth is made to face +z: turn it towards the aisle.
      SHADE.makeRotationY((-s.side * Math.PI) / 2).scale(SIZE.set(s.width, cloth ? drop : 1, 1)).setPosition(s.side * BLIND.x, cloth ? s.high : s.high - drop, s.z);
      mesh.setMatrixAt(index, SHADE);
      mesh.instanceMatrix.needsUpdate = true;
    }
  }

  /** Leaves of the sliding doors to the next cars. */
  #gangwayDoors() {
    this.gangways = {};
    for (const end of ['front', 'rear']) {
      const leaf = this.root.getObjectByName(`gangway_door_${end}_in`);
      if (!leaf) continue;
      leaf.traverse((o) => { o.matrixAutoUpdate = true; });
      this.gangways[end] = { leaf, slide: leaf.userData.slide, closed: leaf.position.x, open: 0 };
    }
  }

  /** @param {'front' | 'rear'} end @param {number} open 0..1 */
  setGangwayDoor(end, open) {
    const g = this.gangways[end];
    if (!g) return;
    g.open = Math.min(Math.max(open, 0), 1);
    g.leaf.position.x = g.closed + g.slide * g.open;
  }

  /** The inner faces of the doors ride on the leaves of the body. */
  #attachLeaves() {
    this.leaves = [];
    for (const { node, name } of this.car.doors) {
      const inner = this.root.getObjectByName(`${name}_in`);
      if (!inner) continue;
      inner.traverse((o) => { o.matrixAutoUpdate = true; });
      this.leaves.push({ inner, outer: node });
    }
  }

  /** Follow the door leaves of the body. */
  moveLeaves() {
    for (const { inner, outer } of this.leaves) inner.position.z = outer.position.z;
  }

  /** Roller blinds between cab and saloon. @param {string} name 'driver' or 'door' @param {number} down 1 = lowered, 0 = rolled up */
  setBlind(name, down) {
    const cloth = this.root.getObjectByName(`cab_blind_${name}`);
    const rail = this.root.getObjectByName(`cab_blind_${name}_rail`);
    if (!cloth || !rail) return;
    const drop = (rail.userData.drop ??= cloth.position.y - rail.position.y);
    const v = 0.015 + 0.985 * Math.min(Math.max(down, 0), 1);
    this.blinds[name] = down;
    cloth.scale.y = v;
    rail.position.y = cloth.position.y - drop * v;
    for (const o of [cloth, rail]) {
      o.updateMatrix();
      o.updateMatrixWorld(true);
    }
  }

  // ---- Light ----

  /** @param {{lamp: number, day: [number, number, number]}} level radiance of an average white surface under each light */
  setLevel(level) {
    this.level = level;
    this.#light();
  }

  setCabBoost(boost) {
    this.cabBoost = boost;
    if (this.level) this.#light();
  }

  setLamps(on) {
    this.lampsOn = Boolean(on);
    this.#light();
  }

  /** Lamp in the ceiling of the cab. */
  setCabLamp(on) {
    this.cabLampOn = Boolean(on);
    this.#light();
  }

  #light() {
    this.uniforms.lampLevel.value.setScalar(this.lampsOn ? this.level.lamp : 0);
    const boost = this.cabBoost ?? 1;
    this.zones.cab?.lampLevel.value.setScalar(boost * this.level.lamp * (this.cabLampOn ? 1 : this.lampsOn ? SPILL : 0));
    this.uniforms.dayLevel.value.setRGB(...this.level.day);
    // Only daylight gets into the cab; a camera in there balances it to nearly white.
    const mean = (boost * this.level.day.reduce((a, b) => a + b)) / 3;
    this.zones.cab?.dayLevel.value.setRGB(...CAB_DAY.map((v) => v * mean));
    this.dressForProbe(false);
  }

  /**
   * Lamps and windows are far brighter than a screen can show. Reflections need their real strength, so they get it
   * while the picture of the room is taken.
   */
  dressForProbe(on) {
    for (const m of this.materials.values()) {
      if (m.name === 'im_tube') m.emissiveIntensity = !this.lampsOn ? 0 : on ? this.level.lamp * 45 : Math.max(this.level.lamp * 9, 2.4);
      if (m.name === 'im_cab_tube') m.emissiveIntensity = !this.cabLampOn ? 0 : on ? this.level.lamp * 45 : Math.max(this.level.lamp * 9, 2.4);
      if (m.name === 'im_cab_dial') Cab.light(m, 0.1 + 0.45 * this.level.day[1]);
      if (m.name === 'im_cab_lit') Cab.light(m, 0.35 + 3.6 * this.level.day[1]);
      if (m.name === 'im_shade') m.emissive.setRGB(...this.level.day.map((v) => v * 0.16));   // daylight that comes through the mesh
      if (m.name === 'im_glass') {
        m.emissive.setRGB(...(on ? this.level.day.map((v) => v * 9) : [0, 0, 0]));
        m.envMapIntensity = GLASS.night + (GLASS.day - GLASS.night) * Math.min(1, this.level.day[1] / 0.14);
      }
    }
  }

  /** @param {'L' | 'R'} side @param {boolean} on lamps over the doors that stay shut */
  setCutout(side, on) {
    for (const l of this.cutoutLamps) if (l.side === side) {
      l.material.emissive.setRGB(1, 0.09, 0.03);
      l.material.emissiveIntensity = on ? 1.6 : 0;
    }
  }

  /**
   * Reflections of the room.
   * @param {import('three').Texture | null} texture filtered cube picture taken at `at` (frame of the car)
   * @param {'saloon' | 'cab'} zoneName the room it belongs to
   */
  setProbe(texture, at, zoneName = 'saloon') {
    const u = this.zones[zoneName];
    u.probeOn.value = texture ? 1 : 0;
    if (at) u.probeAt.value.copy(at);
    u.probeTurn.value.setFromMatrix4(this.root.matrixWorld);
    if (!texture) return;
    for (const m of this.materials.values()) {
      if (m.userData.zone !== zoneName) continue;
      if (!m.envMap) m.needsUpdate = true;
      m.envMap = texture;
    }
  }

  /** Call when the car has moved. */
  place() {
    this.root.updateWorldMatrix(true, true);
    this.uniforms.carInverse.value.copy(this.root.matrixWorld).invert();
  }

  /** @param {number} dt seconds @param {{lateral: number, longitudinal: number, vertical: number}} motion m/s² @returns {boolean} still moving */
  update(dt, motion) {
    if (!this.sway) return false;
    const active = this.sway.update(dt, motion);
    if (active) this.#poseStraps();
    return active;
  }

  dispose() {
    this.root.removeFromParent();
    this.root.traverse((o) => { o.geometry?.dispose(); if (o.isInstancedMesh) o.dispose(); });
    for (const m of this.materials.values()) m.dispose();
    this.pictures.lamp.dispose();
    this.pictures.day.dispose();
  }
}

/**
 * Load the saloon of a car.
 * @param {import('./car.js').Car} car
 * @param {{base: string, rooms: {saloon: [number, number], cab?: [number, number]}, signal?: AbortSignal, onProgress?: Function}} options base: folder of the car models, ending with a slash;
 *   rooms: ends of the saloon and of the cab, z in the frame of the car
 */
export async function loadSaloon(car, { base, rooms, signal, onProgress }) {
  const pictures = `${base}interior/`;
  try {
    const [gltf, common, cab, lamp, day] = await Promise.all([
      loadCarModel(`${base}${car.id}_interior.glb`, { carId: car.id, signal, onProgress }),
      sharedPictures(pictures),
      rooms.cab ? sharedCab(pictures) : null,
      ...['lamp', 'day'].map((k) => load(`${pictures}${car.id}_${k}.webp`, { flipY: false, colorSpace: NoColorSpace, anisotropy: 4 })),
    ]);
    return new Saloon(car, gltf.scene, { ...common, cab, lamp, day }, rooms);
  } catch (cause) {
    throw cause instanceof VehicleLoadError ? cause : new VehicleLoadError('network', { carId: car.id, cause });
  }
}
