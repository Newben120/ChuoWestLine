import { MeshStandardMaterial, NoColorSpace, RepeatWrapping, SRGBColorSpace, Vector4 } from 'three';
import { layers, pixels } from '../textures.js';

// One material for every wall and roof of the town: boards, plaster, tiles and sheets from public/world/surfaces.webp
// (tools/build_surfaces.py), windows and doors from public/parts/fronts_*.webp (blender/build_fronts.py) in the fields the plan gives.

export async function loadLooks(base) {
  const json = (f) => fetch(`${base}${f}`).then((r) => r.json());
  const [fronts, surfaces, colour, mask, sheets] = await Promise.all([json('parts/fronts.json'), json('world/surfaces.json'), pixels(`${base}parts/fronts_colour.webp`), pixels(`${base}parts/fronts_mask.webp`), pixels(`${base}world/surfaces.webp`)]);
  for (let i = 3; i < colour.data.length; i += 4) colour.data[i] = mask.data[i - 3];               // how much of the wall is covered
  const wrap = { wrapS: RepeatWrapping, wrapT: RepeatWrapping };
  return {
    fronts: fronts.fronts, sheets: surfaces.sheets,
    uniforms: {
      frontColour: { value: layers(colour, fronts.size, fronts.across, fronts.fronts.length, SRGBColorSpace) },
      frontMask: { value: layers(mask, fronts.size, fronts.across, fronts.fronts.length, NoColorSpace) },
      frontInfo: { value: fronts.fronts.map((f) => new Vector4(f.span, f.joins, 0, 0)) },
      surfaces: { value: Object.assign(layers(sheets, surfaces.size, surfaces.across, surfaces.sheets.length, NoColorSpace), wrap) },
      sheetSide: { value: surfaces.sheets.map((s) => s.metres) },
    },
  };
}

const HEAD = (looks) => /* glsl */ `
  #define FRONTS ${looks.fronts.length}
  #define SHEETS ${looks.sheets.length}
  varying vec2 vWall;
  varying vec3 vPaint;
  flat varying vec4 vLook;
  flat varying vec4 vGrid;
  uniform sampler2DArray frontColour, frontMask, surfaces;
  uniform sampler2D plan;
  uniform vec4 frontInfo[FRONTS];
  uniform float sheetSide[SHEETS];
  float townRough = 0.92, townShade = 1.0;
  vec2 townSlope = vec2(0.0);`;

const BODY = /* glsl */ `
  {
    int sheet = int(vLook.x + 0.5), mode = int(vLook.y + 0.5);
    vec4 skin = texture(surfaces, vec3(vWall.x, -vWall.y, 0.0) / vec3(sheetSide[sheet], sheetSide[sheet], 1.0) + vec3(0.0, 0.0, float(sheet)));
    vec3 wall = vPaint * (1.0 + 2.0 * (skin.r - 0.502));
    townSlope = (skin.gb - 0.502) * 2.0;
    if (sheet == 10 || sheet == 11 || sheet == 4) townRough = 0.55;
    else if (sheet == 8 || sheet == 2) townRough = 0.62;
    if (vLook.z > 0.5) {
      float bay = vGrid.y / 1000.0, storey = vGrid.z / 1000.0, lift = vGrid.w / 1000.0;
      vec2 at = vec2(vWall.x / bay, (vWall.y - lift) / storey);
      vec2 cell = floor(at);
      if (vWall.y < lift - 0.03) { wall = vec3(0.36, 0.35, 0.32) * (0.9 + 0.3 * skin.r); townSlope *= 0.15; }
      wall *= mix(0.74, 1.0, smoothstep(0.0, 0.9, vWall.y));
      if (cell.x >= 0.0 && cell.x < vLook.z && cell.y >= 0.0 && cell.y < vLook.w) {
        int k = int(vGrid.x + 0.5) + int(cell.y) * int(vLook.z + 0.5) + int(cell.x);
        int f = int(texelFetch(plan, ivec2(k & 127, k >> 7), 0).r * 255.0 + 0.5) - 1;
        vec2 m = vec2((at.x - cell.x - 0.5) * bay, (at.y - cell.y) * storey);
        if (f >= 0) {
          vec4 info = frontInfo[f];
          vec2 side = vec2(info.y > 0.5 ? bay : info.x, info.x);
          vec2 uv = vec2(m.x / side.x + 0.5, 1.0 - m.y / side.y);
          vec2 dx = dFdx(vWall) / side * vec2(1.0, -1.0), dy = dFdy(vWall) / side * vec2(1.0, -1.0);
          if (uv.x > 0.0 && uv.x < 1.0 && uv.y > 0.0) {
            vec4 c = textureGrad(frontColour, vec3(uv, float(f)), dx, dy);
            vec4 q = textureGrad(frontMask, vec3(uv, float(f)), dx, dy);
            wall = mix(wall * q.b, c.rgb, c.a);
            townRough = mix(townRough, 0.07, q.g);
            townSlope *= 1.0 - c.a;
          }
        }
        if (mode == 1 && cell.y >= 1.0) {                               // balconies seen from afar
          float rail = 1.0 - smoothstep(1.05, 1.15, m.y);
          wall = mix(wall * 0.62, vPaint * 0.98, rail);
          townRough = mix(townRough, 0.9, rail);
          wall *= 1.0 - 0.35 * smoothstep(storey - 0.3, storey - 0.12, m.y);
        }
        if (mode == 2) wall *= 0.86;
      }
    } else if (mode == 3) {                                              // railing of bars
      float tall = vGrid.z / 1000.0, thin = fwidth(vWall.x) / 0.115;
      float gap = step(0.2, abs(fract(vWall.x / 0.115) - 0.5) * 2.0) * step(0.07, vWall.y) * step(vWall.y, tall - 0.05);
      if (thin < 0.5 && gap > 0.5 && vWall.x > 0.03) discard;
      if (thin >= 0.5) wall *= 0.62;
    } else if (mode == 4) {
      vec2 g = abs(fract(vWall / vec2(1.0, 1.65)) - 0.5) * vec2(1.0, 1.65);
      vec2 c = abs(fract(vWall / 0.165) - 0.5);
      float w = fwidth(vWall.x);
      wall = mix(vPaint, vec3(0.45), step(0.47, max(g.x, g.y - 0.325)) * clamp(1.0 - w * 8.0, 0.25, 1.0));
      wall += 0.02 * smoothstep(0.46, 0.5, max(c.x, c.y));
      townRough = 0.12;
      townSlope = vec2(0.0);
    } else if (mode == 5) {
      townSlope = vec2(0.0);
      townRough = 0.32;
      wall = vPaint * (0.93 + 0.07 * step(0.015, abs(fract(vWall.x / 0.9) - 0.5)));
    } else if (mode == 6) {                                              // wire mesh: from afar only a veil is left of it
      float w = max(fwidth(vWall.x), fwidth(vWall.y)), tall = vGrid.z / 1000.0;
      vec2 g = abs(fract(vWall / vec2(0.05, 0.15)) - 0.5);
      float line = max(step(0.46, g.x), step(0.487, g.y)), rim = step(tall - 0.04, vWall.y);
      float veil = step(fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715)))), 0.13);
      if (rim < 0.5 && mix(line, veil, smoothstep(0.003, 0.012, w)) < 0.5) discard;
      townSlope = vec2(0.0);
    }
    diffuseColor.rgb = wall;
  }`;

/** @param plan texture with the fronts of one square of the town */
export function townMaterial(looks, plan) {
  const m = new MeshStandardMaterial({ roughness: 0.9 });
  m.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, looks.uniforms, { plan: { value: plan } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec4 paint, look, grid;
        varying vec2 vWall;
        varying vec3 vPaint;
        flat varying vec4 vLook;
        flat varying vec4 vGrid;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vWall = uv;
        vPaint = pow(paint.rgb, vec3(2.2));
        vLook = look;
        vGrid = grid;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>${HEAD(looks)}`)
      .replace('#include <map_fragment>', BODY)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = townRough;')
      .replace('#include <normal_fragment_maps>', /* glsl */ `{
        vec3 up = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
        vec3 along = cross(up, normal);
        float l = length(along);
        along = l > 0.05 ? along / l : normalize((viewMatrix * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
        normal = normalize(normal + along * townSlope.x + cross(normal, along) * townSlope.y);
      }`);
  };
  m.customProgramCacheKey = () => 'town';
  return m;
}

/** Windows and doors near the eye: colours at the corners; `finish` says roughness, metal, and whether the part takes the colour of its house. */
export function frontMaterial() {
  const m = new MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 1 });
  m.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 finish;\nvarying vec3 vFinish;')
      .replace('#include <color_vertex>', /* glsl */ `
        vFinish = finish;
        vColor = vec4(color, 1.0);
        #ifdef USE_BATCHING_COLOR
          vColor.rgb *= mix(vec3(1.0), getBatchingColor(getIndirectIndex(gl_DrawID)).rgb, finish.z);
        #endif`);
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vFinish;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vFinish.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vFinish.y;');
  };
  m.customProgramCacheKey = () => 'fronts';
  return m;
}

/** Leaves and weeds: cards with holes, lit from the round shape of the crown; bark has no picture (uv below 0). */
export function leafMaterial(map, side) {
  const m = new MeshStandardMaterial({ map, vertexColors: true, roughness: 0.75, alphaTest: 0.45, side });
  m.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <map_fragment>', /* glsl */ `
        if (vMapUv.x >= 0.0) {
          vec4 leaf = texture2D(map, vMapUv);
          vec2 t = vMapUv * 1024.0;
          float level = max(0.0, 0.5 * log2(max(dot(dFdx(t), dFdx(t)), dot(dFdy(t), dFdy(t)))));
          leaf.a *= 1.0 + 0.28 * min(level, 4.0);                         // small copies of the picture would lose their leaves
          diffuseColor *= leaf;
          diffuseColor.rgb *= 1.35;
        }`)
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;\nfloat faceDirection = 1.0;');
  };
  m.customProgramCacheKey = () => 'leaves';
  return m;
}
