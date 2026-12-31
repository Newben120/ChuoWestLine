import { MeshStandardMaterial } from 'three';
import { floorMaterial } from './floor.js';
import { mottle } from './textures.js';

// The few materials all built things share. The colour stands in the corners; its fourth number says how much the surface
// is mottled. Made once, so that a station costs no new shader and a handful of draw calls.

let spots;

/** Uneven colour and dirt from the place on the line: no picture of its own is needed. */
function weathered(m, key) {
  m.onBeforeCompile = (shader) => {
    shader.uniforms.spots = { value: spots };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vSpot;\nvarying vec3 vFace;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vec4 spotAt = vec4(position, 1.0);
        vec3 faceTo = normal;
        #ifdef USE_INSTANCING
          spotAt = instanceMatrix * spotAt;
          faceTo = mat3(instanceMatrix) * faceTo;
        #endif
        vSpot = spotAt.xyz;
        vFace = abs(faceTo);`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vSpot;\nvarying vec3 vFace;\nuniform sampler2D spots;')
      .replace('#include <color_fragment>', /* glsl */ `
        diffuseColor.rgb *= vColor.rgb;
        vec3 face = vFace / (vFace.x + vFace.y + vFace.z);
        vec2 flat_ = vSpot.xz, side = vec2(vFace.x > vFace.z ? vSpot.z : vSpot.x, vSpot.y);
        float up = smoothstep(0.35, 0.65, face.y);
        float big = mix(texture2D(spots, side / 5.3).r, texture2D(spots, flat_ / 5.3).r, up);
        float fine = mix(texture2D(spots, side / 0.83).r, texture2D(spots, flat_ / 0.83).r, up);
        float run = mix(texture2D(spots, vec2(side.x / 1.7, side.y / 14.0)).r, 0.5, up);             // streaks of rain
        diffuseColor.rgb *= 1.0 + vColor.a * (1.05 * (big - 0.5) + 0.55 * (fine - 0.5) + 0.75 * (run - 0.5));`);
    shader.fragmentShader = shader.fragmentShader.replace('#include <aomap_fragment>', /* glsl */ `
        float rises = inverseTransformDirection(normal, viewMatrix).y;                              // light thrown back by the ground onto roofs and beams from below, and onto what stands
        reflectedLight.indirectDiffuse *= 1.0 + max(-rises, 0.0) * vec3(1.55, 1.40, 1.18) + (1.0 - abs(rises)) * vec3(0.52, 0.42, 0.26);`);
  };
  m.customProgramCacheKey = () => key;
  return m;
}

let made;
export function finishes() {
  if (made) return made;
  spots = mottle(256, 21, [5, 13, 41, 90], 0.2);
  const coat = (o) => weathered(new MeshStandardMaterial({ vertexColors: true, ...o }), 'weathered');
  const glow = new MeshStandardMaterial({ vertexColors: true, roughness: 0.6 });
  glow.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = vColor.rgb * 1.6;');
  };
  glow.customProgramCacheKey = () => 'glow';
  made = {
    matte: coat({ roughness: 0.9 }), satin: coat({ roughness: 0.55 }), metal: coat({ roughness: 0.42, metalness: 0.75 }),
    glass: new MeshStandardMaterial({ color: 0x22302f, roughness: 0.06, metalness: 0, transparent: true, opacity: 0.42, envMapIntensity: 1.6, depthWrite: false }), glow, floor: floorMaterial(),
  };
  for (const m of Object.values(made)) if (m.vertexColors) m.defines = { ...m.defines, USE_COLOR_ALPHA: '' };
  return made;
}
