import * as THREE from 'three';
import { NF, TAB, cellGLSL, rainUV } from './shader.js';
// Per-vertex lighting shared by rain and splashes: the cell's lights (cone + distance, one shadow tap), flashes, ambient.
const LIT = (g, { GRID, GI } = g) => /* glsl */`${TAB}
uniform vec4 uFP[${NF}], uFC[${NF}], uBolt; uniform sampler2D uGrid, uRainH; uniform highp sampler3D uGI; uniform highp sampler2DShadow uShadow; uniform float uTime; uniform vec3 uCam, uAir;
float hh(float n){ return fract(sin(n * 12.9898) * 43758.5453); }
float roof(vec2 p){ return textureLod(uRainH, ${rainUV(g)}, 0.).r; }
vec3 litAt(vec3 wp, vec3 v){ vec3 p = wp, c = vec3(0.); ivec2 cell = ${cellGLSL(g)}; vec4 g = texelFetch(uGrid, ivec2(cell.x * ${GRID.k}, cell.y), 0) * 255.;
  for (int j = 0; j < 4; j++) { int i = int(g[j] + .5); if (i >= NL) break; vec4 lp = LP(i), ld = LD(i), lc = LC(i); vec3 tl = lp.xyz - p; float d2 = dot(tl, tl), d = sqrt(d2), R = lp.w; if (d > R) continue; tl /= d; float w = 1. - d2 * d2 / (R * R * R * R), s = smoothstep(ld.w, lc.w, -dot(tl, ld.xyz)); if (s <= 0.) continue; float sh = 1.; int t = int(LS(i).x);
    if (t >= 0) { vec4 q = swTM(t) * vec4(p, 1.), r = TR(t); q.xyz /= q.w; if (q.w > 0. && all(lessThan(abs(q.xy - .5), vec2(.498)))) sh = textureLod(uShadow, vec3(q.xy * r.z + r.xy, q.z - .0002), 0.); }
    float f = .35 + 2.4 * pow(max(-dot(tl, v), 0.), 5.); c += lc.rgb * s * w * w * sh * f / (d2 + 3.); }
  for (int i = 0; i < ${NF}; i++) if (uFC[i].w > 0.) { vec3 tl = uFP[i].xyz - p; c += uFC[i].rgb * .55 / (dot(tl, tl) + .8); }
  return c + texture(uGI, vec3((p.xz - vec2(${GI.o[0]}.,${GI.o[2]}.) + .5) / vec2(${GI.n[0]}.,${GI.n[2]}.), clamp((p.y - .5) / 1.4 + .5, .5, 7.5) / 16.)).rgb * .5 + uAir + uBolt.w * vec3(.5,.6,.8); }`;
export function createRain(G, U, grids) {
  const lit = LIT(grids), air = { value: new THREE.Vector3(.016, .03, .036) }, pick = { uAir: air }; for (const k of ['uTab', 'uFP', 'uFC', 'uBolt', 'uGrid', 'uRainH', 'uGI', 'uShadow', 'uTime']) pick[k] = U[k]; const cam = { value: new THREE.Vector3() }, quad = new THREE.PlaneGeometry(1, 1);
  const inst = (n, vs, fs, u) => { const g = new THREE.InstancedBufferGeometry(); g.index = quad.index; g.setAttribute('position', quad.attributes.position); g.setAttribute('seed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: n * 4 }, (_, i) => { const x = Math.sin((i + 1) * 78.233) * 43758.5453; return x - Math.floor(x); }), 4)); g.instanceCount = n;
    const m = new THREE.ShaderMaterial({ uniforms: { ...pick, uCam: cam, ...u }, vertexShader: vs, fragmentShader: fs, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation }); const o = new THREE.Mesh(g, m); o.frustumCulled = false; G.scene.add(o); return o; };
  const amt = { value: 1 };
  // streaks: three nested boxes around the camera give parallax; each drop wraps, dies at the roof height map, and is lit where it is
  const streaks = inst(7000, `attribute vec4 seed; varying vec2 vUv; varying vec3 vC; uniform float uAmt; ${lit}
    void main(){ vUv = uv_; }`.replace('vUv = uv_;', /* glsl */`
      float layer = seed.w < .28 ? 9. : seed.w < .62 ? 20. : 38.; vec3 box = vec3(layer, 13., layer); float sp = 10.5 + seed.z * 3.5; vec3 vel = vec3(1.5 + .5 * sin(uTime * .31), -sp, .7);
      vec3 p = vec3(seed.x, seed.y, fract(seed.z * 17.31)) * box + vel * uTime; vec3 o = uCam - box * vec3(.5, .38, .5); p = o + mod(p - o, box);
      vec3 toC = uCam - p; float dist = length(toC); vec3 v = toC / dist, ax = normalize(vel), sd = normalize(cross(ax, v)); float len = (.26 + .24 * seed.y) * (1. + dist * .02), wd = .0032 + dist * .00075;
      float h = roof(p.xz - vel.xz / sp * 0.); float ok = step(h + .02, p.y - len * .5) * smoothstep(.5, 1.3, dist);
      vec3 q = p + ax * position.y * len + sd * position.x * wd * 2.; vUv = position.xy; vC = ok > 0. ? litAt(p, -v) * (.065 + .04 * seed.x) * uAmt * ok * (1. - smoothstep(.36, .5, dist / layer)) * exp(-dist * .022) : vec3(0.);
      gl_Position = ok > 0. ? projectionMatrix * viewMatrix * vec4(q, 1.) : vec4(2., 2., 2., 1.);`), /* glsl */`varying vec2 vUv; varying vec3 vC; void main(){ float a = (1. - smoothstep(.1, .5, abs(vUv.x))) * smoothstep(.5, .1, abs(vUv.y)); gl_FragColor = vec4(min(vC * a, vec3(6.)), a * .1); }`, { uAmt: amt });
  // splashes: crown sprites on whatever the rain hits (ground or object tops up to 6 m)
  const splash = inst(1100, `attribute vec4 seed; varying vec2 vUv; varying vec3 vC; varying float vT; uniform float uAmt; ${lit}
    void main(){
      float per = .28 + seed.w * .22, k = uTime / per + seed.z * 9., cyc = floor(k); vT = fract(k); vec2 r = vec2(hh(seed.x * 91.7 + mod(cyc, 911.) * 1.31), hh(seed.y * 57.3 + mod(cyc, 911.) * 2.17)); float R = seed.w < .5 ? 7. : 17.; vec2 o = uCam.xz - R; vec2 p = o + mod(r * 2. * R + seed.xy * 40. - o, 2. * R); float y = roof(p);
      vec3 P = vec3(p.x, y, p.y), toC = uCam - P; float dist = length(toC); float ok = step(y, min(uCam.y + .3, 6.)) * step(-.5, y) * step(.7, dist); vec3 v = toC / max(dist, .01), sd = normalize(cross(vec3(0.,1.,0.), v)); float s = (.022 + .026 * seed.x) * (.5 + vT);
      vec3 q = P + sd * position.x * s * 2. + vec3(0., (position.y + .5) * s * 1.5 + .004, 0.); vUv = position.xy + vec2(0., .5); vC = ok > 0. ? litAt(P + vec3(0.,.12,0.), -v) * .20 * (1. - vT) * uAmt * (1. - smoothstep(.7, 1., dist / R)) : vec3(0.); gl_Position = ok > 0. ? projectionMatrix * viewMatrix * vec4(q, 1.) : vec4(2.,2.,2.,1.); }`,
    /* glsl */`varying vec2 vUv; varying vec3 vC; varying float vT; void main(){ vec2 p = vec2(vUv.x * 2., vUv.y); float e = p.x * p.x * .55 + .06; float arc = smoothstep(.16, .02, abs(p.y - e - vT * .35 * (1. - p.x * p.x))) * step(abs(p.x), .92); float dr = smoothstep(.09, .03, length(p - vec2(sin(vC.g * 90.) * .5, .35 + vT * .6))); float base = smoothstep(.5, 0., length(p * vec2(1., 3.))) * (1. - vT); float a = arc * .8 + dr + base * .7; gl_FragColor = vec4(min(vC * a, vec3(6.)), a * .1); }`, { uAmt: amt });
  return { meshes: [streaks, splash], amt, air, setCount(a, b) { streaks.geometry.instanceCount = a; splash.geometry.instanceCount = b; }, update() { cam.value.copy(G.camera.position); const on = amt.value > .01; streaks.visible = splash.visible = on; } };
}
// Top-down height of everything static, blurred a little: decides where rain falls and what is wet.
export function bakeRainHeight(G, U, set, isStatic, { RAIN: A }) {
  const R = G.renderer, W = A.w * 8, H = A.h * 8, depth = new THREE.DepthTexture(W, H, THREE.UnsignedIntType); depth.minFilter = depth.magFilter = THREE.NearestFilter;
  const rt = new THREE.WebGLRenderTarget(W, H, { depthTexture: depth, format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), out = new THREE.WebGLRenderTarget(W, H, { format: THREE.RedFormat, type: THREE.HalfFloatType, depthBuffer: false });
  const c = new THREE.OrthographicCamera(-A.w / 2, A.w / 2, A.h / 2, -A.h / 2, 0, 34); c.position.set(A.x0 + A.w / 2, 30, A.z0 + A.h / 2); c.up.set(0, 0, 1); c.lookAt(A.x0 + A.w / 2, 0, A.z0 + A.h / 2); c.updateMatrixWorld(); // looking down with +z up mirrors x; handled in the resolve
  set.withCasters(isStatic, true, () => { R.setRenderTarget(rt); R.clear(); R.render(G.scene, c); });
  const right = new THREE.Vector3(1, 0, 0).transformDirection(c.matrixWorld).x;
  fullscreen(R, out, `uniform sampler2D tD; varying vec2 vUv; void main(){ vec2 uv = vUv; ${right < 0 ? 'uv.x = 1. - uv.x;' : ''} float s = 0.; for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) s += 30. - texture2D(tD, uv + vec2(float(i), float(j)) / vec2(${W}., ${H}.)).r * 34.; gl_FragColor = vec4(s / 9. < -1. ? -9. : max(s / 9., 0.), 0., 0., 1.); }`, { tD: { value: depth } });
  U.uRainH.value = out.texture; rt.dispose();
}
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); tri.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 2, 0, 0, 2]), 2));
const fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), fsMesh = new THREE.Mesh(tri); fsMesh.frustumCulled = false; const fsScene = new THREE.Scene(); fsScene.add(fsMesh);
export const fsMat = (frag, uniforms, o = {}) => new THREE.ShaderMaterial({ vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, fog: false, toneMapped: false, ...o });
export function drawFS(R, rt, mat) { fsMesh.material = mat; R.setRenderTarget(rt); R.render(fsScene, fsCam); }
export function fullscreen(R, rt, frag, uniforms) { const m = fsMat(frag, uniforms); drawFS(R, rt, m); m.dispose(); }
