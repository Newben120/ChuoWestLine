import { BackSide, Color, DirectionalLight, FogExp2, Mesh, PMREMGenerator, Scene, ShaderMaterial, SphereGeometry, Vector3 } from 'three';
import { light, setSun } from '../line/shade.js';

// Clear early-summer sky a little after noon. Colours are linear radiance.

const DAY = {
  zenith: [0.135, 0.27, 0.56], horizon: [0.72, 0.81, 0.9],
  // Light on things: a little whiter than the sky that is seen, as a camera set to daylight shows it.
  light: { zenith: [0.31, 0.38, 0.5], horizon: [0.76, 0.8, 0.84], ground: [0.3, 0.29, 0.25] },
  sun: [1, 0.945, 0.86], power: 4.6, azimuth: 222, elevation: 66,
};

const vertexShader = 'varying vec3 vDir; void main() { vDir = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; gl_Position.z = p.w * 0.999999; }';
const plainVertex = 'varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const fragmentShader = /* glsl */ `
uniform vec3 zenith, horizon, ground, sun, sunColor;
varying vec3 vDir;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float cloud(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 6; i++) { v += a * noise(p); p = p * 2.07 + 17.3; a *= 0.5; } return v; }
void main() {
  vec3 d = normalize(vDir);
  float h = clamp(d.y, 0.0, 1.0);
  vec3 c = mix(horizon, zenith, 1.0 - pow(1.0 - h, 3.2));
  float s = max(dot(d, sun), 0.0);
  c += sunColor * (0.10 * pow(s, 8.0) + 0.5 * pow(s, 180.0));
  #ifdef CLOUDS
  c += sunColor * 30.0 * smoothstep(0.99995, 0.99998, s);
  if (d.y > 0.015) {
    vec2 p = d.xz / (d.y + 0.09) * 1.15 + 3.7;
    float n = cloud(p), cover = smoothstep(0.53, 0.78, n) * smoothstep(0.015, 0.14, d.y);
    float lit = clamp(0.5 + (n - cloud(p + sun.xz * 0.09)) * 5.0, 0.0, 1.0);
    c = mix(c, mix(vec3(0.62, 0.68, 0.76), vec3(1.08, 1.06, 1.02), lit), cover * 0.86);
  }
  #endif
  c = mix(c, GROUND, smoothstep(0.0, -0.08, d.y));
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

const material = (clouds, toSun) => new ShaderMaterial({
  vertexShader: clouds ? vertexShader : plainVertex, fragmentShader,
  uniforms: {
    zenith: { value: new Vector3(...(clouds ? DAY : DAY.light).zenith) }, horizon: { value: new Vector3(...(clouds ? DAY : DAY.light).horizon) }, ground: { value: new Vector3(...DAY.light.ground) },
    sun: { value: toSun }, sunColor: { value: new Vector3(...DAY.sun) },
  },
  defines: clouds ? { CLOUDS: 1, GROUND: 'horizon' } : { GROUND: 'ground' }, side: BackSide, depthWrite: false, fog: false,
});

export class Sky {
  constructor(renderer, scene, shadow = 2048) {
    const a = DAY.azimuth * Math.PI / 180, e = DAY.elevation * Math.PI / 180;
    this.toSun = new Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));       // azimuth from north; +z = south
    setSun(this.toSun);
    const dome = new Mesh(new SphereGeometry(1, 48, 32), material(true, this.toSun));
    dome.frustumCulled = false;
    dome.renderOrder = -1;
    scene.add(dome);
    const studio = new Scene();
    studio.add(new Mesh(new SphereGeometry(10, 48, 32), material(false, this.toSun)));
    const pmrem = new PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(studio, 0, 0.1, 100).texture;
    pmrem.dispose();
    scene.fog = new FogExp2(new Color(...DAY.horizon), 0.000085);
    this.light = new DirectionalLight(new Color(...DAY.sun), DAY.power);
    this.light.castShadow = true;
    const { shadow: s } = this.light;
    s.mapSize.set(shadow, shadow);
    s.bias = -0.0004;
    s.normalBias = 0.03;
    scene.add(this.light, this.light.target);
    this.reach(70);
  }

  /** Takes another size of the picture of the shadows, in pixels. */
  size(n) {
    const { shadow: s } = this.light;
    if (s.mapSize.x === n) return;
    s.mapSize.set(n, n);
    s.map?.dispose();
    s.map = null;
  }

  /** Half width of the ground that gets shadows. */
  reach(r) {
    if (this.r === r) return;
    this.r = r;
    Object.assign(this.light.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 10, far: 700 });
    this.light.shadow.camera.updateProjectionMatrix();
  }

  /** @param {Vector3} at middle of the shadows, in the scene */
  follow(at) {
    const grid = 2 * this.r / this.light.shadow.mapSize.x * 8;                      // moves in whole texels, or edges would crawl
    this.light.target.position.set(Math.round(at.x / grid) * grid, Math.round(at.y / grid) * grid, Math.round(at.z / grid) * grid);
    light.shadeSpot.value.set(this.light.target.position.x, this.light.target.position.z, this.r, 0);
    this.light.position.copy(this.light.target.position).addScaledVector(this.toSun, 350);
  }
}
