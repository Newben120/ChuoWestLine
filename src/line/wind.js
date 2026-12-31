import { Vector2, Vector4 } from 'three';

// Wind for everything that grows, worked out on the graphics card. Gusts run over the land as a pattern; a passing train pushes the
// air beside it. Shared by the picture and the shadow.

export const wind = {
  windTime: { value: 0 },
  windWay: { value: new Vector2(0.86, 0.51) },                             // a light wind from the west-north-west
  windPower: { value: 1 },
  gustFrom: { value: new Vector4() },                                      // the two ends of the nearest moving train: x, z; w: metres per second
  gustTo: { value: new Vector4() },
  windEye: { value: new Vector2() },
};

/** @param {number} dt seconds @param {{a: Vector3, b: Vector3, speed: number} | null} train @param {Vector3} eye all in the scene */
export function blow(dt, train, eye) {
  wind.windEye.value.set(eye.x, eye.z);
  wind.windTime.value = (wind.windTime.value + dt) % 3600;
  const v = train ? train.speed : 0;
  if (train) {
    wind.gustFrom.value.set(train.a.x, train.a.z, train.a.y, v);
    wind.gustTo.value.set(train.b.x, train.b.z, train.b.y, v);
  } else wind.gustFrom.value.w = wind.gustTo.value.w = 0;
}

/** The same as in the shader below, for the ear. @param {Vector3} p in the scene @returns {number} 0..1 */
export function gust(p) {
  const w = wind.windWay.value, t = wind.windTime.value, a = p.x * w.x + p.z * w.y, b = p.z * w.x - p.x * w.y;
  return 0.5 + 0.22 * Math.sin(a * 0.11 - t * 0.75 + 1.3 * Math.sin(b * 0.05 + t * 0.07)) + 0.17 * Math.sin(a * 0.27 - t * 1.5 + b * 0.13) + 0.11 * Math.sin(a * 0.63 - t * 2.6 - b * 0.31);
}

export const GUST = /* glsl */ `
  uniform float windTime, windPower;
  uniform vec2 windWay, windEye;
  uniform vec4 gustFrom, gustTo;
  float gust(vec2 p) {                                                     // 0..1, runs with the wind
    float a = dot(p, windWay), b = dot(p, vec2(-windWay.y, windWay.x));
    float t = windTime;
    return 0.5 + 0.22 * sin(a * 0.11 - t * 0.75 + 1.3 * sin(b * 0.05 + t * 0.07)) + 0.17 * sin(a * 0.27 - t * 1.5 + b * 0.13) + 0.11 * sin(a * 0.63 - t * 2.6 - b * 0.31);
  }
`;

export const WIND_HEAD = /* glsl */ `
  attribute vec2 sway2;
  ${GUST}
  /** Shift in the frame of the scene. at: foot of the plant; h: height above it in metres; tall: full height; own: a number of the leaf */
  vec3 sway(vec3 at, vec3 p, float h, float tall, float own, float soft) {
    float g = gust(at.xz) * windPower;
    float lean = h / max(tall, 0.2);
    float bend = lean * lean * tall * soft;
    float t = windTime;
    vec2 push = windWay * bend * (0.35 * g + 0.10 * g * sin(t * (2.2 - 0.12 * tall) + at.x * 0.7 + at.z * 0.4));
    vec3 leaf = vec3(sin(t * 4.1 + own * 17.0), 0.7 * sin(t * 5.3 + own * 29.0), cos(t * 3.7 + own * 23.0)) * (0.012 + 0.045 * g) * min(1.0, h * 1.4);
    if (gustFrom.w > 2.0) {                                                // the air beside a train
      vec2 d = gustTo.xy - gustFrom.xy, q = at.xz - gustFrom.xy;
      float k = clamp(dot(q, d) / max(dot(d, d), 1.0), 0.0, 1.0);
      vec2 off = q - d * k;
      float far = length(off), power = gustFrom.w / 30.0 * exp(-max(far - 1.6, 0.0) * 0.55) * step(abs(at.y - gustFrom.z), 5.0);
      push += (off / max(far, 0.3) * 0.7 + normalize(d + 0.001) * 0.5 * sin(t * 9.0 + at.x * 2.0 + at.z)) * power * min(bend * 2.6, 0.75 * h);
      leaf *= 1.0 + 2.5 * power;
    }
    float drop = dot(push, push) / max(2.0 * h, 0.4);
    return vec3(push.x, -min(drop, 0.5 * h), push.y) + leaf;
  }`;

/** For a mesh of many copies (BatchedMesh): the copy sways about its foot. Expects sway2: full height, 1 for leaves or 0 for wood. */
export const WIND_MOVE = /* glsl */ `
  {
    mat4 stand = batchingMatrix;
    vec3 foot = (modelMatrix * vec4(stand[3].xyz, 1.0)).xyz;
    vec3 size = vec3(length(stand[0].xyz), length(stand[1].xyz), length(stand[2].xyz));
    if (distance(foot.xz, windEye) < 170.0) {
      float h = max(transformed.y, 0.0) * size.y, tall = sway2.x * size.y;
      vec3 move = sway(foot, transformed, h, tall, sway2.y > 0.5 ? fract(dot(floor(transformed * 3.0), vec3(0.37, 0.71, 0.53)) + foot.x * 0.13) : 0.0, tall > 2.2 ? 0.055 : 0.8);
      if (sway2.y < 0.5) move *= 0.8;
      transformed += (transpose(mat3(stand)) * move) / (size * size);
    }
  }`;
