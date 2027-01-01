import { MeshStandardMaterial } from 'three';
import { mottle, stones } from './textures.js';

// Platforms, tactile blocks and the walls below, drawn by rule from the place on them: nothing is repeated, nothing blurs
// when one stands right on it, and no picture has to be loaded. blender/sets/_station.py says what a surface is:
// colour.r = kind / 10, colour.g = plan / 10, colour.b = tone (0.5 = as it is), alpha = under a roof (0.75) or not (0.25);
// uv = metres: (from the edge of the platform or from its top, along the line).

const DRAW = /* glsl */ `
  float hash1(vec2 p) { return fract(sin(dot(mod(p, 1024.0), vec2(12.9898, 78.233))) * 43758.5453); }
  /** Part of the pixel that lies between a and b. */
  float span(float x, float w, float a, float b) { return clamp((min(x + w * 0.5, b) - max(x - w * 0.5, a)) / w, 0.0, 1.0); }
  float every(float x, float w, float pitch, float wide) { return min(1.0, span(mod(x + pitch * 0.5, pitch), min(w, pitch), pitch * 0.5 - wide * 0.5, pitch * 0.5 + wide * 0.5)); }
  float spot(vec2 p) { return texture2D(spots, p).r - 0.5; }

  /** Colour of the surface; slope: how it rises in both directions; gloss: change of the roughness. */
  vec3 drawn(vec2 p, vec2 g0, vec2 w, float kind, float plan, float roof, out vec2 slope, out float gloss) {
    slope = vec2(0.0);
    gloss = 0.0;
    float px = max(w.x, w.y);
    float near = 1.0 - smoothstep(0.004, 0.016, px);                    // single bumps can be told apart
    vec2 q0 = kind < 1.5 ? g0 : p;                                       // the top is mottled by its place on the ground, without seams
    float big = spot(q0 / 6.1), mid = spot(q0 / 1.7 + 0.31), fine = spot(q0 / 0.43 + 0.17);
    vec3 grey = vec3(0.375, 0.355, 0.325) * (plan > 3.5 ? 1.12 : 1.0);
    vec3 amber = plan < 0.5 ? vec3(0.66, 0.375, 0.052) : vec3(0.63, 0.40, 0.095);
    float d = p.x;

    if (kind < 1.5) {                                                   // the top of a platform
      float slab = plan < 0.5 ? 0.82 : plan < 1.5 ? 0.50 : plan < 2.5 ? 0.52 : plan < 3.5 ? 0.80 : 0.83;
      float block = plan < 0.5 ? 0.82 : plan < 1.5 ? 0.95 : plan < 2.5 ? 0.92 : plan < 3.5 ? 0.80 : 0.83;
      float rough = plan < 0.5 ? 0.22 : plan < 1.5 ? 0.16 : plan < 2.5 ? 0.20 : plan < 3.5 ? 0.27 : 0.50;
      // asphalt, mended here and there
      vec3 c = vec3(0.150, 0.147, 0.143) * (1.0 + 0.55 * big + 0.40 * mid + 0.30 * fine);
      vec2 cell = vec2(p.y / 6.7, 0.0);
      float id = hash1(floor(cell) + plan * 7.0), at = fract(cell.x);
      float a0 = 0.1 + 0.4 * hash1(floor(cell) + 3.1), a1 = a0 + 0.15 + 0.3 * hash1(floor(cell) + 5.7);
      float in_ = d > 3.0 ? 1.0 : 0.0;
      float patch_ = step(0.55, id) * span(at * 6.7, w.y, a0 * 6.7, a1 * 6.7) * in_;
      c *= mix(1.0, 0.62 + 0.75 * hash1(floor(cell) + 9.3), patch_);
      c *= 1.0 - 0.35 * step(0.55, id) * in_ * max(span(at * 6.7, w.y, a0 * 6.7 - 0.012, a0 * 6.7 + 0.012), span(at * 6.7, w.y, a1 * 6.7 - 0.012, a1 * 6.7 + 0.012));
      float crease = abs(spot(g0 / 9.3 + 0.7) + 0.35 * spot(g0 / 1.1));
      c *= 1.0 - 0.45 * (1.0 - smoothstep(0.001, 0.007, crease)) * smoothstep(0.02, 0.09, spot(g0 / 23.0 + 0.2)) * (1.0 - roof * 0.6) * (1.0 - smoothstep(0.02, 0.06, px));
      vec4 chip = texture2D(grains, p / 0.36);
      vec2 tilt = texture2D(grainTilt, p / 0.36).xy * 2.0 - 1.0;
      c *= mix(1.0, 0.45 + 1.35 * chip.r, near);
      slope -= tilt * 0.55 * near;
      // old chewing gum and drops
      vec2 g = p / 0.55, gi = floor(g), go = fract(g) - 0.5 - 0.5 * (vec2(hash1(gi), hash1(gi + 4.2)) - 0.5);
      float gum = step(0.80, hash1(gi + 8.8)) * (1.0 - smoothstep(0.020, 0.032, length(go) * 0.55 - 0.012 * hash1(gi + 2.0)));
      c = mix(c, c * 0.45, gum * roof * (1.0 - smoothstep(0.01, 0.03, px)));
      c *= mix(1.0 + 0.32 * (1.0 - roof), 0.86, roof);
      gloss = 0.03 * roof;

      // concrete slab along the edge
      float s0 = span(d, w.x, -1.0, slab);
      vec3 q = grey * (1.0 + 0.40 * big + 0.42 * mid + 0.34 * fine);
      float n = floor(p.y / 0.6);
      q *= 0.93 + 0.14 * hash1(vec2(n, 5.0));
      q *= 1.0 - 0.22 * smoothstep(0.10, 0.45, hash1(vec2(n, 1.0)) - 0.55) * smoothstep(0.0, 0.3, mid + 0.2);
      vec2 sl = -tilt * 0.10 * near;
      if (d < rough) {
        if (plan > 3.5) {                                             // grooves along the track
          float t = fract(d / 0.026);
          float hole = smoothstep(0.62, 0.72, t) * (1.0 - smoothstep(0.90, 1.0, t));
          q *= mix(0.90, 1.0 - 0.45 * hole, near);
          sl.x += near * 0.5 * ((t > 0.60 && t < 0.72) ? -1.0 : (t > 0.88) ? 1.0 : 0.0);
        } else {                                                        // chequered: short bars that lean left and right in turn
          vec2 z = p / 0.030, zi = floor(z), zo = fract(z) - 0.5;
          float lean = mod(zi.x + zi.y, 2.0) < 0.5 ? 1.0 : -1.0;
          vec2 r = vec2(zo.x + lean * zo.y, zo.y - lean * zo.x) * 0.7071;
          float e = max(abs(r.x) * 0.42, abs(r.y)) ;
          float bar = 1.0 - smoothstep(0.10, 0.17, e);
          float rim = smoothstep(0.08, 0.14, e) * (1.0 - smoothstep(0.14, 0.22, e));
          q *= mix(0.94, 0.88 + 0.20 * bar - 0.12 * rim, near);
          vec2 out_ = vec2(-lean * r.y, r.y) * 0.7071;                  // straight out of the long sides
          sl += near * rim * sign(r.y) * 0.85 * vec2(lean, 1.0) * -0.7071 * step(abs(r.x) * 0.42, abs(r.y));
        }
        q *= 0.90 + 0.10 * smoothstep(0.0, 0.05, d);
        q *= 1.0 - 0.10 * span(d, w.x, rough - 0.008, rough + 0.004);
      }
      float gap = every(p.y, w.y, 0.6, 0.007);
      q *= 1.0 - 0.62 * gap;
      q = mix(q, vec3(0.16, 0.15, 0.13), 0.35 * smoothstep(0.10, 0.34, spot(p / vec2(0.5, 3.3) + 0.6)) * (1.0 - roof * 0.5));
      c = mix(c, q, s0);
      slope = mix(slope, sl, s0);

      if (kind < 0.5) {                                                 // tactile blocks with the inner line
        float t0 = span(d, w.x, block, block + 0.40);
        if (t0 > 0.0) {
          vec2 e = vec2(d - block, p.y);
          float m = floor(e.y / 0.3);
          vec3 y = amber * (0.90 + 0.18 * hash1(vec2(m, plan))) * (1.0 + 0.28 * mid + 0.30 * fine);
          y = mix(y, vec3(0.30, 0.24, 0.13), 0.35 * smoothstep(0.02, 0.22, spot(e / vec2(0.7, 2.9) + 0.4)));
          vec2 ys = -tilt * 0.05 * near;
          if (e.x < 0.30) {
            vec2 r = (fract(e / 0.06) - 0.5) * 0.06;
            float l = length(r);
            float side = smoothstep(0.0095, 0.0115, l) * (1.0 - smoothstep(0.0150, 0.0170, l));
            y *= mix(0.95, 1.05 - 0.16 * smoothstep(0.010, 0.018, l) - 0.18 * side, near);
            ys -= near * side * 1.1 * r / max(l, 1e-4);
          } else {
            float r = e.x - 0.350, l = abs(fract(e.y / 0.3) - 0.5) * 0.3 - 0.132;
            float o = max(abs(r) - 0.0165, l), side = smoothstep(-0.006, -0.003, o) * (1.0 - smoothstep(0.0, 0.003, o));
            y *= mix(1.0, 1.05 - 0.20 * smoothstep(-0.004, 0.004, o) - 0.12 * side, near);
            ys.x -= near * side * 1.1 * sign(r) * step(l, abs(r) - 0.0165);
          }
          y *= 1.0 - 0.45 * every(e.y, w.y, 0.3, 0.005);
          y *= 1.0 - 0.30 * (span(e.x, w.x, -0.004, 0.005) + span(e.x, w.x, 0.300, 0.305) + span(e.x, w.x, 0.395, 0.404));
          c = mix(c, y, t0);
          slope = mix(slope, ys, t0);
        }
        float bed = span(d, w.x, block + 0.40, block + 0.44);
        c = mix(c, grey * (0.92 + 0.5 * fine), bed * (plan < 0.5 ? 0.9 : 0.35));
        if (plan > 0.5 && plan < 2.5) {                             // white dashes in front of the blocks
          float dash = span(d, w.x, block - 0.10, block - 0.03) * step(0.38, fract(p.y / 1.0)) * smoothstep(-0.30, -0.12, fine + mid);
          c = mix(c, vec3(0.56, 0.55, 0.52), dash * 0.8);
        }
      } else if (plan > 0.5 && plan < 2.5) {                            // ends left as they were: kerb stones, old brown surface full of cracks
        c = mix(c * vec3(1.30, 1.10, 0.95), c, s0);
        float k = hash1(vec2(floor(p.y / 0.3), 3.0 + floor(d / 0.36)));
        c = mix(c, mix(vec3(0.120, 0.112, 0.096), vec3(0.205, 0.195, 0.172), k) * (1.0 + 0.7 * mid + 0.9 * fine), s0);
        c *= 1.0 - 0.6 * s0 * max(every(p.y, w.y, 0.3, 0.012), every(d, w.x, 0.36, 0.012));
        float line = abs(spot(g0 / 11.0 + 0.23) + 0.30 * spot(g0 / 1.3 + 0.5));
        c *= 1.0 - 0.6 * (1.0 - s0) * (1.0 - smoothstep(0.002, 0.011, line)) * (1.0 - smoothstep(0.03, 0.08, px));
        c = mix(c, vec3(0.085, 0.100, 0.040), 0.55 * smoothstep(0.03, 0.25, spot(g0 / 3.1) + 0.6 * fine));
      } else {                                                          // ends without trains: a white band
        float band = span(d, w.x, 0.84, 1.14) * smoothstep(-0.36, -0.20, fine + 0.6 * mid);
        c = mix(c, vec3(0.58, 0.57, 0.53) * (1.0 + 0.4 * mid), band * 0.88);
        c = mix(c, vec3(0.50, 0.49, 0.46), 0.7 * span(d, w.x, 1.26, 1.32) * smoothstep(-0.25, 0.0, fine + mid));
        float moss = smoothstep(0.05, 0.30, spot(g0 / 3.1) + 0.6 * fine);
        c = mix(c, vec3(0.085, 0.100, 0.040), 0.45 * moss * step(0.2, d));
      }
      return c;
    }

    if (kind < 2.5) {                                                   // masonry below a platform; p.x = metres down from its top
      float high = plan > 2.5 && plan < 3.5 ? 0.40 : 0.32, long_ = plan > 2.5 && plan < 3.5 ? 0.90 : 0.40;
      float head = plan < 0.5 ? 0.42 : plan < 2.5 ? 0.50 : 0.18;
      float row = floor((p.x - head) / high);
      float x = p.y / long_ + 0.5 * mod(row, 2.0) + 0.24 * (hash1(vec2(row, 2.0)) - 0.5);
      float col = floor(x);
      vec2 e = vec2(mod(p.x - head, high), fract(x) * long_);
      vec2 o = min(e, vec2(high, long_) - e);
      float k = hash1(vec2(row + 40.0, col));
      vec3 c = mix(vec3(0.115, 0.095, 0.074), vec3(0.205, 0.185, 0.155), k) * (1.0 + 0.8 * mid + 0.7 * fine);
      float joint = 1.0 - smoothstep(0.004, 0.018 + px, min(o.x, o.y));
      c = mix(c, vec3(0.185, 0.175, 0.155) * (0.7 + fine), joint * 0.75);
      float bulge = 1.0 - smoothstep(0.01, 0.05, min(o.x, o.y));
      slope += near * vec2(0.0) + (1.0 - smoothstep(0.02, 0.05, px)) * bulge * 0.8 * (o.x < o.y ? vec2(e.x < high * 0.5 ? 1.0 : -1.0, 0.0) : vec2(0.0, e.y < long_ * 0.5 ? 1.0 : -1.0));
      slope += (vec2(spot(p / 0.21), spot(p / 0.21 + 0.4))) * 0.5 * (1.0 - smoothstep(0.02, 0.05, px));
      vec3 cap = grey * 0.72 * (1.0 + 0.6 * mid + 0.4 * fine) * (1.0 - 0.45 * every(p.y, w.y, 2.4, 0.012));
      c = mix(cap, c, span(p.x, w.x, head, 9.0));
      float drip = smoothstep(0.02, 0.26, texture2D(spots, vec2(p.y / 1.3, p.x / 11.0)).r - 0.5);
      c = mix(c, c * 0.42, drip * 0.85);
      float lime = smoothstep(0.12, 0.30, texture2D(spots, vec2(p.y / 0.9 + 0.5, p.x / 9.0 + 0.2)).r - 0.5) * smoothstep(0.1, 0.5, p.x);
      c = mix(c, vec3(0.42, 0.41, 0.38), lime * 0.55);
      c = mix(c, vec3(0.150, 0.085, 0.052), 0.55 * smoothstep(1.1, 1.75, p.x + 0.4 * mid));      // rust and dust of the brakes near the ballast
      return c;
    }

    if (kind < 3.5 && plan > 8.5) {                                     // brown broken stone where sidings have been
      vec4 a = texture2D(grains, p / 0.92), b = texture2D(grains, p.yx / 1.31 + 0.37);
      vec2 ta = texture2D(grainTilt, p / 0.92).xy * 2.0 - 1.0;
      float far = smoothstep(0.02, 0.12, px);
      vec3 c = mix(vec3(0.235, 0.130, 0.088), vec3(0.200, 0.165, 0.140), smoothstep(-0.12, 0.2, mid + fine)) * (1.0 + 0.5 * big);
      c *= mix(0.40 + 1.5 * a.r * (0.55 + 0.9 * b.r), 0.98, far);
      slope -= ta * 1.3 * (1.0 - far);
      return c;
    }

    if (kind < 3.5) {                                                   // plain concrete
      vec3 c = grey * 0.86 * (1.0 + 0.55 * big + 0.5 * mid + 0.35 * fine);
      c *= 1.0 - 0.5 * every(p.y, w.y, plan > 3.5 ? 3.6 : 0.6, 0.008) * step(p.x, plan > 3.5 ? 9.0 : 0.17);
      float drip = smoothstep(0.0, 0.26, texture2D(spots, vec2(p.y / 1.1, p.x / 12.0)).r - 0.5) * smoothstep(0.0, 0.25, p.x + 0.08);
      c = mix(c, c * 0.45, drip * 0.75);
      slope -= (texture2D(grainTilt, p / 0.36).xy * 2.0 - 1.0) * 0.14 * near;
      return c;
    }

    if (kind < 5.5) {                                                   // rows of tactile blocks of their own
      vec2 e = fract(p / 0.3) * 0.3, m = floor(p / 0.3);
      vec3 y = amber * (0.90 + 0.18 * hash1(m)) * (1.0 + 0.28 * mid + 0.30 * fine);
      if (kind < 4.5) {
        vec2 r = (fract(e / 0.06) - 0.5) * 0.06;
        float l = length(r), side = smoothstep(0.0095, 0.0115, l) * (1.0 - smoothstep(0.0150, 0.0170, l));
        y *= mix(0.95, 1.05 - 0.16 * smoothstep(0.010, 0.018, l) - 0.18 * side, near);
        slope -= near * side * 1.1 * r / max(l, 1e-4);
      } else {
        float r = (fract(e.x / 0.075) - 0.5) * 0.075, l = abs(e.y - 0.15) - 0.135;
        float o = max(abs(r) - 0.0165, l), side = smoothstep(-0.006, -0.003, o) * (1.0 - smoothstep(0.0, 0.003, o));
        y *= mix(0.95, 1.05 - 0.20 * smoothstep(-0.004, 0.004, o) - 0.12 * side, near);
        slope.x -= near * side * 1.1 * sign(r);
      }
      y *= 1.0 - 0.45 * max(every(p.x, w.x, 0.3, 0.005), every(p.y, w.y, 0.3, 0.005));
      return y;
    }

    if (kind > 7.5) {                                                   // corrugated slates; p.x runs along the track, across the waves
      float low = kind > 8.5 ? 1.0 : 0.0, row = floor(p.y / 1.65), col = floor(p.x / 0.78 + 0.5 * mod(row, 2.0));
      float a = p.x * 6.28319 / 0.13, seen = 1.0 - smoothstep(0.03, 0.075, w.x);
      float id = hash1(vec2(row + 11.0, col));
      vec3 c = mix(vec3(0.175, 0.165, 0.145), vec3(0.200, 0.178, 0.148), low) * (0.86 + 0.26 * id) * (1.0 + 0.7 * mid + 0.5 * fine);
      float damp = smoothstep(0.02, 0.28, texture2D(spots, vec2(p.x / 1.9, p.y / 8.0)).r - 0.5);
      c = mix(c, c * mix(vec3(0.62), vec3(0.54, 0.49, 0.43), low), damp * 0.8);
      c *= 1.0 - seen * mix(0.28, 0.40, low) * (0.5 - 0.5 * cos(a + 3.14159 * low));     // less light down in the waves
      c *= 1.0 - 0.55 * (1.0 - smoothstep(0.004, 0.02 + w.y, mod(p.y, 1.65)));           // where one sheet lies on the next
      c *= 1.0 - 0.35 * every(p.x + 0.39 * mod(row, 2.0), w.x, 0.78, 0.007);
      slope.x += seen * 0.62 * sin(a);
      return c;
    }

    if (kind > 6.5 && plan > 7.5) {                                      // red brown brick tiles
      vec2 e = p / vec2(0.066, 0.225);
      e.y += 0.5 * mod(floor(e.x), 2.0);
      vec2 m = floor(e);
      vec3 c = mix(vec3(0.150, 0.042, 0.026), vec3(0.235, 0.075, 0.045), hash1(m)) * (1.0 + 0.3 * mid + 0.4 * fine);
      float line = max(every(p.x, w.x, 0.066, 0.007), every(p.y + 0.1125 * mod(floor(e.x), 2.0), w.y, 0.225, 0.007));
      gloss = 0.35 * (1.0 - line);
      return mix(c, vec3(0.30, 0.27, 0.24), line * 0.75);
    }

    // tiles of stairs and passages
    float t = kind < 6.5 ? 0.30 : 0.15;
    vec2 m = floor(p / t);
    vec3 c = (kind < 6.5 ? vec3(0.17, 0.168, 0.162) : vec3(0.40, 0.39, 0.36)) * (0.93 + 0.14 * hash1(m)) * (1.0 + 0.25 * mid + 0.3 * fine);
    c *= 1.0 - 0.4 * max(every(p.x, w.x, t, 0.004), every(p.y, w.y, t, 0.004));
    gloss = 0.25;
    return c;
  }`;

let made;
export function floorMaterial() {
  if (made) return made;
  const spots = mottle(256, 33, [4, 11, 29, 71], 0.18);
  const { map, normalMap } = stones(256, 1500);
  made = new MeshStandardMaterial({ vertexColors: true, roughness: 0.93 });
  made.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { spots: { value: spots }, grains: { value: map }, grainTilt: { value: normalMap } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying highp vec2 vPlace;\nvarying highp vec2 vGround;\nvarying vec4 vCode;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPlace = uv;\nvGround = position.xz;\nvCode = color;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying highp vec2 vPlace;\nvarying highp vec2 vGround;\nvarying vec4 vCode;\nuniform sampler2D spots, grains, grainTilt;\n${DRAW}`)
      .replace('#include <color_fragment>', /* glsl */ `
        vec2 rise;
        float gloss;
        vec2 wide_ = max(fwidth(vPlace), vec2(1e-5));
        float roofed = clamp(vCode.a * 2.0 - 0.5, 0.0, 1.0);
        float kind_ = floor(vCode.r * 10.0 + 0.5);
        diffuseColor.rgb = drawn(vPlace, vGround, wide_, kind_, floor(vCode.g * 10.0 + 0.5), roofed, rise, gloss) * (vCode.b * 2.0);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness - gloss;')
      .replace('#include <normal_fragment_maps>', /* glsl */ `
        vec3 gx = dFdx(-vViewPosition), gy = dFdy(-vViewPosition);
        vec2 ux = dFdx(vPlace), uy = dFdy(vPlace);
        float det = ux.x * uy.y - ux.y * uy.x;
        if (abs(det) > 1e-14) {
          vec3 across_ = (gx * uy.y - gy * ux.y) / det, along_ = (gy * ux.x - gx * uy.x) / det;
          normal = normalize(normal - rise.x * across_ - rise.y * along_);
        }`)
      .replace('#include <aomap_fragment>', /* glsl */ `
        float air = kind_ < 1.5 ? mix(1.0, mix(1.35, 1.02, smoothstep(0.0, 1.5, vPlace.x)), roofed) : kind_ < 3.5 ? 1.0 - 0.45 * smoothstep(0.1, 1.6, vPlace.x) : kind_ > 8.5 ? 1.5 : 0.85;
        reflectedLight.indirectDiffuse *= mix(vec3(1.0), vec3(1.26, 1.04, 0.80), max(roofed, step(1.5, kind_) * 0.6));   // under a roof the blue of the sky is not seen
        reflectedLight.indirectDiffuse *= air;
        reflectedLight.indirectSpecular *= air;`);
  };
  made.customProgramCacheKey = () => 'platform';
  return made;
}
