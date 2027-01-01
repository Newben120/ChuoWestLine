import { BufferAttribute, BufferGeometry, Color, MeshBasicMaterial, Vector2 } from 'three';

// Wires of all kinds: overhead line, power and telephone lines along the streets.

const INK = {
  contact: new Color(0.085, 0.062, 0.045), messenger: new Color(0.07, 0.072, 0.07), dropper: new Color(0.075, 0.075, 0.075),
  feeder: new Color(0.012, 0.012, 0.014), line: new Color(0.04, 0.042, 0.045), earth: new Color(0.09, 0.09, 0.09),
  mains: new Color(0.018, 0.018, 0.02), phone: new Color(0.012, 0.012, 0.013),
};

/** @param wires [kind, from, to] in the frame of the line @param thick half thickness of every kind, metres
 *  @param own [half thickness, colour] of each wire, in place of those of its kind */
export function ribbons(wires, origin, thick, own) {
  const n = wires.length;
  const position = new Float32Array(n * 12), along = new Float32Array(n * 12), corner = new Float32Array(n * 8), color = new Float32Array(n * 12);
  const index = new Uint32Array(n * 6);
  wires.forEach(([kind, a, b], i) => {
    const d = b.clone().sub(a).normalize();
    const c = own ? new Color(...own[i][1]) : INK[kind];
    for (let k = 0; k < 4; k++) {
      const p = k < 2 ? a : b;
      position.set([p.x - origin.x, p.y - origin.y, p.z - origin.z], (i * 4 + k) * 3);
      along.set([d.x, d.y, d.z], (i * 4 + k) * 3);
      corner.set([k % 2 ? 1 : -1, own ? own[i][0] : thick[kind]], (i * 4 + k) * 2);
      color.set([c.r, c.g, c.b], (i * 4 + k) * 3);
    }
    index.set([0, 1, 2, 1, 3, 2].map((k) => i * 4 + k), i * 6);
  });
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(position, 3));
  g.setAttribute('along', new BufferAttribute(along, 3));
  g.setAttribute('corner', new BufferAttribute(corner, 2));
  g.setAttribute('color', new BufferAttribute(color, 3));
  g.setIndex(new BufferAttribute(index, 1));
  return g;
}

/** Ribbons that face the eye. A wire thinner than a pixel is drawn one pixel wide and paler instead of breaking into dots.
 *  Works with instances too. @param {{value: number}} [near] instances closer than this are not drawn */
export function wireMaterial(near = null) {
  const m = new MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: 2 });
  m.userData.size = { value: new Vector2(1280, 720) };
  m.onBeforeCompile = (shader) => {
    shader.uniforms.size = m.userData.size;
    if (near) shader.uniforms.near_ = near;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec3 along;\nattribute vec2 corner;\nuniform vec2 size;\nuniform float near_;\nvarying float vThin;\nvarying float vAcross;')
      .replace('#include <project_vertex>', `
        #ifdef USE_INSTANCING
          mat4 place = modelViewMatrix * instanceMatrix;
        #else
          mat4 place = modelViewMatrix;
        #endif
        vec4 mvPosition = place * vec4(transformed, 1.0);
        vec3 run = normalize((place * vec4(along, 0.0)).xyz);
        float depth = max(length(mvPosition.xyz), 0.05);
        float pixel = 2.0 * depth / (projectionMatrix[1][1] * size.y);
        float r = max(corner.y, 0.75 * pixel) + 0.5 * pixel;                                         // half a pixel on each side to fade out
        vec3 aside = cross(run, normalize(mvPosition.xyz));
        aside /= max(length(aside), 0.02);
        mvPosition.xyz += aside * corner.x * r;
        vAcross = corner.x * r / pixel;
        vThin = corner.y / pixel;                                                                     // half its true width in pixels
        gl_Position = projectionMatrix * mvPosition;
        #ifdef USE_INSTANCING
          if (length(place[3].xyz) < near_) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
        #endif`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vThin;\nvarying float vAcross;')
      .replace('#include <color_fragment>', `#include <color_fragment>
        float half_ = max(vThin, 0.75);
        diffuseColor.a *= clamp(half_ + 0.5 - abs(vAcross), 0.0, 1.0) * min(1.0, vThin / 0.75);`);
  };
  m.customProgramCacheKey = () => 'wire';
  return m;
}
