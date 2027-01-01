import {
  AddEquation, BufferAttribute, CustomBlending, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, Vector2,
} from 'three';

// Round lamps that shine to one side: signals (signage.js) and level crossings (crossings.js). One draw call.

export class Lamps {
  /** @param {{p: Vector3, r: number, left: Vector3, colour: number[]}[]} list left: the lamp shines toward up × left */
  constructor(list) {
    const n = list.length, g = new InstancedBufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)).setIndex([0, 1, 2, 0, 2, 3]);
    const at = new Float32Array(n * 4), left = new Float32Array(n * 3), colour = new Float32Array(n * 3);
    list.forEach((l, i) => {
      at.set([...l.p.toArray(), l.r], i * 4);
      left.set(l.left.toArray(), i * 3);
      colour.set(l.colour, i * 3);
    });
    this.lit = new InstancedBufferAttribute(new Float32Array(n), 1);
    g.setAttribute('at', new InstancedBufferAttribute(at, 4)).setAttribute('left', new InstancedBufferAttribute(left, 3)).setAttribute('colour', new InstancedBufferAttribute(colour, 3)).setAttribute('lit', this.lit);
    g.instanceCount = n;
    this.light = new ShaderMaterial({
      uniforms: { size: { value: new Vector2(1, 1) } },
      side: DoubleSide, transparent: true, depthWrite: false, toneMapped: false, blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor,
      vertexShader: /* glsl */ `
        attribute vec4 at; attribute vec3 left, colour; attribute float lit;
        uniform vec2 size;
        varying vec2 vAt; varying vec3 vColour; varying float vPixels, vPower;
        void main() {
          vec4 mid = modelViewMatrix * vec4(at.xyz, 1.0);
          vec3 l = normalize(mat3(modelViewMatrix) * left), u = normalize(mat3(modelViewMatrix) * vec3(0.0, 1.0, 0.0)), face = normalize(cross(u, l));
          float away = length(mid.xyz), front = -dot(face, mid.xyz / away);                              // 1 = shines straight at us
          float px = at.w * projectionMatrix[1][1] * size.y * 0.5 / max(-mid.z, 0.1);
          float grow = max(1.0, 1.25 / px);                                                              // a far lamp keeps a pixel or two: they are bright
          vPixels = px * grow;
          vPower = lit * smoothstep(0.05, 0.5, front) * mix(1.0, 0.82, smoothstep(900.0, 2200.0, away)) * step(away, 2600.0);
          vAt = position.xy * 2.6;
          vColour = colour;
          vec3 p = mid.xyz + (l * vAt.x + u * vAt.y) * at.w * grow + face * 0.012 - mid.xyz * min(0.0015, 0.05 / away);
          gl_Position = vPower > 0.01 ? projectionMatrix * vec4(p, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        varying vec2 vAt; varying vec3 vColour; varying float vPixels, vPower;
        void main() {
          float r = length(vAt), edge = 0.9 / vPixels;
          float disc = 1.0 - smoothstep(1.0 - edge, 1.0 + edge * 0.6, r);
          vec2 g = fract(vAt * 6.5) - 0.5;                                                               // the lamps are made of many small ones
          float dots = mix(1.0, 0.55 + 0.75 * (1.0 - smoothstep(0.18, 0.42, length(g))), smoothstep(26.0, 60.0, vPixels));
          vec3 core = mix(vColour, vec3(1.0), 0.10 * (1.0 - 0.8 * r)) * dots * (1.05 - 0.25 * r * r);
          float halo = pow(max(0.0, 1.0 - r / 2.6), 3.0) * 0.55 * (1.0 - disc);
          gl_FragColor = vec4((core * disc + vColour * halo) * vPower, disc * vPower);
          #include <colorspace_fragment>
        }`,
    });
    this.mesh = Object.assign(new Mesh(g, this.light), { frustumCulled: false, renderOrder: 5 });
  }

  set(i, on) {
    if (this.lit.getX(i) === Number(on)) return;
    this.lit.setX(i, Number(on));
    this.lit.needsUpdate = true;
  }

  update(renderer) { renderer.getDrawingBufferSize(this.light.uniforms.size.value); }
}
