import * as THREE from 'three';
import { clamp, rnd } from './util.js'; import { createWorldFx } from './worldfx.js';
// All weapon effects. Everything is a fixed pool written into ring buffers; motion runs in vertex shaders, so nothing allocates while playing.
//  world: tracers, sparks/streaks (additive), smoke/dust/water/mist (soft), bullet holes, casings, ripples, enemy muzzle flashes     view: muzzle star/core/jets, barrel smoke
const HDR = { side: THREE.DoubleSide, depthWrite: false, transparent: true, fog: false }, addv = { ...HDR, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
const OUTF = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n', V = () => new THREE.Vector3();
const quad = () => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); return g; };

// ring-buffered instanced quads. spec: attribute name -> size
class Pool {
  constructor(n, spec, mat, parent, order = 0) {
    this.n = n; this.i = 0; this.lo = n; this.hi = -1; const g = this.g = quad(); g.instanceCount = n; this.a = {}; for (const k in spec) { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * spec[k]), spec[k]); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); this.a[k] = a; }
    if (this.a.aT) for (let i = 0; i < n; i++) { this.a.aT.array[i * spec.aT] = -99; this.a.aT.array[i * spec.aT + 1] = .01; } mat.userData.noWet = true; this.mesh = new THREE.Mesh(g, mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = order; this.mesh.matrixAutoUpdate = false; parent.add(this.mesh); this.used = 0; this.mesh.onAfterRender = () => { if (this.sent) { this.sent = false; this.lo = this.n; this.hi = -1; } };
  }
  next() { const i = this.i; this.i = (i + 1) % this.n; if (i < this.lo) this.lo = i; if (i > this.hi) this.hi = i; return i; }
  set(k, i, a, b, c, d) { const t = this.a[k], s = t.itemSize, A = t.array; A[i * s] = a; if (s > 1) A[i * s + 1] = b; if (s > 2) A[i * s + 2] = c; if (s > 3) A[i * s + 3] = d; }
  flush() { if (this.hi < 0) return; for (const k in this.a) { const t = this.a[k]; t.clearUpdateRanges(); t.addUpdateRange(this.lo * t.itemSize, (this.hi - this.lo + 1) * t.itemSize); t.needsUpdate = true; } this.sent = true; } // the range keeps growing until it has been drawn: several steps may run between two frames
}

function noiseTex(S = 256) { // tiling fbm in rg, smoke puffs read it twice at different scales
  const lat = Array.from({ length: 4096 }, Math.random), d = new Uint8Array(S * S * 4), f = (x, y, p, o) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v), L = (m, n) => lat[(((n % p + p) % p) * 61 + ((m % p + p) % p) * 7 + o * 913) & 4095]; return (L(i, j) * (1 - a) + L(i + 1, j) * a) * (1 - b) + (L(i, j + 1) * (1 - a) + L(i + 1, j + 1) * a) * b; };
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) for (let c = 0; c < 4; c++) { let s = 0, A = .5, p = 4 << (c === 3 ? 2 : 0); for (let o = 0; o < 5; o++) { s += A * f(x / S * p, y / S * p, p, c * 5 + o); A *= .5; p *= 2; } d[(y * S + x) * 4 + c] = clamp((s - .2) / .58) * 255; }
  const t = new THREE.DataTexture(d, S, S); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}

function holeTextures(kind) { // painted height -> normal + colour/alpha. one 256 px tile per surface
  const S = 256, h = new Float32Array(S * S), al = new Float32Array(S * S), col = new Uint8Array(S * S * 4), nr = new Uint8Array(S * S * 4), N = 40, jag = Array.from({ length: N }, () => Math.random()), jg = a => { const x = ((a / 6.28318 + 1) % 1) * N, i = Math.floor(x), f = x - i; return jag[i % N] * (1 - f) + jag[(i + 1) % N] * f; }, L = (a, b) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5; return q - Math.floor(q); }, vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, s = a * a * (3 - 2 * a), t = b * b * (3 - 2 * b); return (L(i, j) * (1 - s) + L(i + 1, j) * s) * (1 - t) + (L(i, j + 1) * (1 - s) + L(i + 1, j + 1) * s) * t; };
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const i = y * S + x, u = (x - S / 2) / (S / 2), v = (y - S / 2) / (S / 2), a = Math.atan2(v, u), n = (Math.random() - .5), r = Math.hypot(u, v); let H = 0, A = 0, c = [0, 0, 0];
    if (kind === 'metal') { const j = jg(a), R = .20 + j * .05, lip = R + .13 + j * .05; H = r < R ? -1.2 : r < lip ? .75 * Math.sin((r - R) / (lip - R) * 3.1416) : 0; const bare = lip + .10 + j * .16; A = r < R ? 1 : r < bare ? 1 - clamp((r - bare + .09) / .09) : 0; const soot = clamp(1 - (r - R) / .62) * .45; A = Math.max(A, soot * (.6 + j * .5)); c = r < R ? [4, 4, 5] : r < bare ? [176, 172, 166] : [16, 14, 13]; }
    else if (kind === 'concrete') { // chipped crater: flat facets from cell noise, broken outline
      const f = vn(u * 3 + 9, v * 3) * .6 + vn(u * 7, v * 7 + 4) * .4, g2 = vn(u * 16 + 3, v * 16), R = .34 + f * .46, k = clamp(r / R), fac = Math.floor(f * 5) / 5; H = r < R ? -(1 - k * k) * 1.1 - fac * .9 * (1 - k * .6) - (r < .11 ? .9 : 0) + g2 * .22 + n * .05 : 0; A = r < R ? 1 - clamp((r - R + .04) / .04) * .5 : clamp(1 - (r - R) / .34) * .34 * f; const g = r < .11 ? 26 : 92 + k * 46 + g2 * 38 + n * 22; c = [g, g * .98, g * .95]; }
    else { const long = Math.hypot(u * 2.5, v), j = jg(a), R = .16 + j * .04; const spl = Math.abs(u) < .20 + .07 * j && Math.abs(v) < .55 + jg(u * 9) * .4; H = r < R ? -1.2 : spl ? -.55 * jg(u * 14 + 3) : 0; A = r < R ? 1 : spl ? clamp(1.15 - long * .95) : 0; const g = 120 + jg(u * 16) * 80; c = r < R ? [10, 7, 5] : [g, g * .74, g * .45]; }
    h[i] = H; al[i] = clamp(A) * clamp((1 - Math.max(Math.abs(u), Math.abs(v))) * 12); col.set([...c.map(q => clamp(q, 0, 255)), al[i] * 255], i * 4);
  }
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const i = y * S + x, g = (a, b) => h[clamp(b, 0, S - 1) * S + clamp(a, 0, S - 1)], X = (g(x + 1, y) - g(x - 1, y)) * 2.6, Y = (g(x, y + 1) - g(x, y - 1)) * 2.6, l = 1 / Math.hypot(X, Y, 1); nr.set([(-X * l * .5 + .5) * 255, (-Y * l * .5 + .5) * 255, (l * .5 + .5) * 255, 255], i * 4); }
  return [col, nr].map((d, k) => { const t = new THREE.DataTexture(d, S, S); if (!k) t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t; });
}

const FLASH_FRAG = `
  float h1(float n){ return fract(sin(n * 91.17) * 4375.5); }
  vec3 flash(vec2 p, float k, float seed, float spikes, sampler2D nz){ // k: age 0..1
    float r = length(p), a = atan(p.y, p.x) + seed * 6.28; float n = texture2D(nz, vec2(a * .16 + seed, r * .35 - k * .25 + seed * 3.)).r, n2 = texture2D(nz, p * .55 + seed * 7.).g;
    float s = 0.; for (int i = 0; i < 7; i++) { if (float(i) >= spikes) break; float fi = float(i), c = fi / spikes * 6.283 + (h1(seed + fi) - .5) * .9, L = .45 + .55 * h1(seed * 3.1 + fi * 1.7); float d = abs(atan(sin(a - c), cos(a - c))); s += pow(max(0., 1. - r / L), 1.6) * exp(-d * d * (26. + 160. * r * r)) * (.6 + n * .8); }
    float core = exp(-r * r * 26.) * 1.7 + exp(-r * r * 6.) * .38 * n2 * 1.6, ball = smoothstep(.62, .08, r + (n - .5) * .42) * .55; float e = (s * 1.5 + core + ball) * (1. - k) * smoothstep(1., .72, r);
    return e * mix(vec3(1., .30, .06), vec3(1., .80, .48), clamp(e * .75, 0., 1.)) * 11.;
  }`;

export function createFx(G, view) {
  const { events: E, scene, viewScene, camera, physics } = G, nz = noiseTex(), U = { uT: { value: 0 }, uN: { value: nz } }, now = () => U.uT.value, T1 = V(), T2 = V(), N = V(), Ref = V(), col = new THREE.Color(), out = {};
  const mat = (o, v, f) => new THREE.ShaderMaterial({ ...o, uniforms: { ...U, ...(o.uniforms || {}) }, vertexShader: 'uniform float uT;' + v, fragmentShader: 'uniform sampler2D uN; uniform float uT;' + f });
  const amb = p => clamp((G.lighting.ambientAt?.(p) ?? .5) * 1.1 + .10, .08, 1);

  // ---- streaks: sparks with drag, gravity and one floor bounce, stretched along their velocity
  const sparks = new Pool(800, { aP: 4, aV: 4, aT: 4, aC: 4 }, mat(addv, `
    attribute vec4 aP, aV, aT, aC; varying vec2 vU; varying vec3 vC; // aP pos+floor, aV vel+gravity, aT birth life width stretch, aC rgb+drag
    vec3 at(float t){ float d = aC.w, k = (1. - exp(-d * t)) / d; vec3 p = aP.xyz + aV.xyz * k; p.y -= aV.w * .5 * t * t; if (p.y < aP.w) { float q = max((aP.w - p.y), 0.); p.y = aP.w + q * .42 * exp(-q * 1.4); } return p; }
    void main(){ float t = uT - aT.x, k = t / aT.y; vU = position.xy; if (k < 0. || k > 1.) { gl_Position = vec4(2., 2., 2., 1.); return; }
      vec3 p = at(t), q = at(max(0., t - aT.w)); vec4 a = viewMatrix * vec4(p, 1.), b = viewMatrix * vec4(q, 1.); vec2 dd = a.xy / -a.z - b.xy / -b.z; vec2 s = normalize(vec2(-dd.y, dd.x) + 1e-6); vec4 m = mix(b, a, position.y * .5 + .5); float w = max(aT.z, -m.z * .00085); m.xy += s * position.x * w; m.xy += normalize(vec2(s.y, -s.x)) * position.y * w;
      float f = (1. - k) * (1. - k); vC = aC.rgb * (f + .15 * (1. - k)) * (.65 + .35 * sin(uT * 90. + aT.x * 700.)) * min(1., aT.z / w + .25); gl_Position = projectionMatrix * m; }`,
    `varying vec2 vU; varying vec3 vC; void main(){ float d = 1. - abs(vU.x); gl_FragColor = vec4(vC * d * d * smoothstep(-1., -.2, vU.y) * smoothstep(1., .7, vU.y), 1.); ${OUTF} }`), scene, 6);
  function spark(p, v, life, w, stretch, r, g, b, grav = 9.8, drag = 1.6, floor = 0) { const i = sparks.next(); sparks.set('aP', i, p.x, p.y, p.z, floor + .012); sparks.set('aV', i, v.x, v.y, v.z, grav); sparks.set('aT', i, now(), life, w, stretch); sparks.set('aC', i, r, g, b, drag); }

  // ---- soft puffs: dust, smoke, spray, mist, and small hard chips (kind 1)
  const puffs = new Pool(560, { aP: 4, aV: 4, aT: 4, aC: 4, aK: 4 }, mat({ ...HDR, blending: THREE.NormalBlending }, `
    attribute vec4 aP, aV, aT, aC, aK; varying vec2 vU; varying vec4 vC, vK; varying float vA; // aT birth life size0 size1, aK kind seed spin drag
    void main(){ float t = uT - aT.x, k = t / aT.y; vU = position.xy; vK = aK; if (k < 0. || k > 1.) { gl_Position = vec4(2., 2., 2., 1.); return; }
      float d = aK.w, e = (1. - exp(-d * t)) / d; vec3 p = aP.xyz + aV.xyz * e; p.y -= aV.w * .5 * t * t; float land = 0.; if (p.y < aP.w && aV.w > 1.) { p.y = aP.w; land = 1.; } vec4 m = viewMatrix * vec4(p, 1.); float s = mix(aT.z, aT.w, 1. - (1. - k) * (1. - k)), an = aK.y * 6.28 + aK.z * t * (1. - land); mat2 r = mat2(cos(an), sin(an), -sin(an), cos(an)); vec2 q = position.xy; if (aK.x > .5) q.y *= .55; m.xy += r * q * s; vA = k; vC = aC; gl_Position = projectionMatrix * m; }`,
    `varying vec2 vU; varying vec4 vC, vK; varying float vA; void main(){ float r = length(vU), a; vec3 c = vC.rgb;
      if (vK.x > .5) { a = step(abs(vU.x) + abs(vU.y) * .7 + .3 * abs(vU.x * vU.y), .8) * smoothstep(1., .8, vA); c *= .6 + .8 * step(0., vU.x * .6 + vU.y); }
      else { vec2 q = vU * .26 + vK.y * 7.3; float n = texture2D(uN, q + vA * .05).r * .62 + texture2D(uN, q * 2.7 - vA * .09).g * .38; a = smoothstep(1., .1, r) * smoothstep(.30 + vA * .28, .72 + vA * .12, n + (1. - r) * .38); a *= (1. - vA) * smoothstep(0., .04, vA + .015); c *= .7 + .6 * smoothstep(-.8, .9, vU.y + n - .5); }
      if (a < .004) discard; gl_FragColor = vec4(c, a * vC.a); ${OUTF} }`), scene, 5);
  function puff(p, v, life, s0, s1, r, g, b, a, kind = 0, grav = 0, drag = 3, spin = 1, floor = 0) { const i = puffs.next(); puffs.set('aP', i, p.x, p.y, p.z, floor + .01); puffs.set('aV', i, v.x, v.y, v.z, grav); puffs.set('aT', i, now(), life, s0, s1); puffs.set('aC', i, r, g, b, a); puffs.set('aK', i, kind, Math.random(), rnd(spin), drag); }

  // ---- tracers: a bright slug with a cooling tail that flies the real path
  const tracers = new Pool(64, { aA: 4, aB: 4, aC: 4 }, mat(addv, `
    attribute vec4 aA, aB, aC; varying vec2 vU; varying vec3 vC; // aA from+birth, aB to+speed, aC rgb+length
    void main(){ vU = position.xy; vec3 d = aB.xyz - aA.xyz; float L = length(d), h = (uT - aA.w) * aB.w + aC.w * .35, t0 = max(h - aC.w, 0.), t1 = min(h, L); if (aA.w <= 0. || t0 >= L || h < 0.) { gl_Position = vec4(2., 2., 2., 1.); return; } d /= L;
      vec4 a = viewMatrix * vec4(aA.xyz + d * t1, 1.), b = viewMatrix * vec4(aA.xyz + d * t0, 1.); if (b.z > -.06) b = mix(a, b, clamp((a.z + .06) / (a.z - b.z), 0., 1.)); if (a.z > -.06) { gl_Position = vec4(2., 2., 2., 1.); return; }
      vec2 s = a.xy / -a.z - b.xy / -b.z; s = normalize(vec2(-s.y, s.x) + 1e-6); vec4 m = mix(b, a, position.y * .5 + .5); m.xy += s * position.x * max(.011, -m.z * .0013); vC = aC.rgb; gl_Position = projectionMatrix * m; }`,
    `varying vec2 vU; varying vec3 vC; void main(){ float x = 1. - abs(vU.x), y = vU.y * .5 + .5; float core = pow(x, 5.), g = x * x * .22; gl_FragColor = vec4((vC * (core + g) + vec3(1.) * core * .5 * y) * y * y * smoothstep(1., .93, y), 1.); ${OUTF} }`), scene, 7);
  function tracer(a, b, enemy) { if (a.distanceToSquared(b) < 9) return; const i = tracers.next(), s = enemy ? 150 : 260; tracers.set('aA', i, a.x, a.y, a.z, now()); tracers.set('aB', i, b.x, b.y, b.z, s); enemy ? tracers.set('aC', i, 15, 3.1, .55, 5.5) : tracers.set('aC', i, 9, 6.6, 3.4, 7.5); }

  // ---- world flashes (enemy guns) share the flash shader with the viewmodel star
  const flashes = new Pool(10, { aP: 4, aT: 4 }, mat(addv, `attribute vec4 aP, aT; varying vec2 vU; varying vec3 vK; void main(){ vU = position.xy; float k = (uT - aT.x) / aT.y; vK = vec3(k, aT.z, aT.w); if (k < 0. || k > 1.) { gl_Position = vec4(2., 2., 2., 1.); return; } vec4 m = viewMatrix * vec4(aP.xyz, 1.); m.xyz += normalize(-m.xyz) * .15; m.xy += position.xy * aP.w; gl_Position = projectionMatrix * m; }`,
    `varying vec2 vU; varying vec3 vK; ${FLASH_FRAG} void main(){ gl_FragColor = vec4(flash(vU, vK.x, vK.y, vK.z, uN) * vec3(1.15, .62, .5), 1.); ${OUTF} }`), scene, 7);

  // ---- water rings, lie flat on the floor
  const rings = new Pool(28, { aP: 4, aT: 4 }, mat(addv, `attribute vec4 aP, aT; varying vec2 vU; varying float vK, vI; void main(){ vU = position.xy; vK = (uT - aT.x) / aT.y; vI = aT.z; if (vK < 0. || vK > 1.) { gl_Position = vec4(2., 2., 2., 1.); return; } gl_Position = projectionMatrix * viewMatrix * vec4(aP.xyz + vec3(position.x, 0., -position.y) * aP.w, 1.); }`,
    `varying vec2 vU; varying float vK, vI; void main(){ float r = length(vU), w = sqrt(vK); float a = sin((r - w) * 42.) * smoothstep(.22, .0, abs(r - w * .86)) * (1. - vK) * smoothstep(1., .9, r); gl_FragColor = vec4(vec3(.12, .17, .19) * max(a, 0.) * vI, 1.); ${OUTF} }`), scene, 4);

  // ---- bullet holes: lit, normal-mapped decals per surface
  const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(), Zax = new THREE.Vector3(0, 0, 1), Sc = V(), Pt = V(), holes = {};
  for (const [k, n, rough, metal] of [['metal', 72, .42, .75], ['concrete', 48, .92, 0], ['wood', 32, .85, 0]]) {
    const [map, normalMap] = holeTextures(k), m = new THREE.MeshStandardMaterial({ map, normalMap, roughness: rough, metalness: metal, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }); m.normalScale.setScalar(1.3); m.userData.noWet = true; m.name = 'hole_' + k;
    const o = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), m, n); o.frustumCulled = false; o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); M4.makeScale(0, 0, 0); for (let i = 0; i < n; i++) o.setMatrixAt(i, M4); o.renderOrder = 1; scene.add(o); holes[k] = { o, i: 0, n };
  }
  function hole(kind, p, n, s) { const h = holes[kind]; Q.setFromUnitVectors(Zax, n).multiply(Q2.setFromAxisAngle(Zax, kind === 'wood' ? rnd(.12) : Math.random() * 6.28)); if (kind === 'wood' && Math.abs(n.y) < .5) { /* grain stays vertical */ T1.set(0, 1, 0); T2.crossVectors(T1, n).normalize(); M4.makeBasis(T2, T1, n); Q.setFromRotationMatrix(M4); } M4.compose(Pt.copy(p).addScaledVector(n, .003 + h.i * .00002), Q, Sc.set(s, s, 1)); h.o.setMatrixAt(h.i, M4); h.o.instanceMatrix.clearUpdateRanges(); h.o.instanceMatrix.addUpdateRange(h.i * 16, 16); h.o.instanceMatrix.needsUpdate = true; h.i = (h.i + 1) % h.n; }

  // ---- casings: small rigid bodies, bounce off the floor and boxes, then lie there until recycled
  const lathe = (p, n) => new THREE.LatheGeometry(p.map(a => new THREE.Vector2(a[0], a[1])), n), brassG = lathe([[0, -.020], [.0048, -.020], [.0048, -.0185], [.0040, -.0178], [.0046, -.0165], [.0046, .008], [.0036, .012], [.0036, .020], [.0030, .020], [.0030, .004]], 10), hullG = lathe([[0, -.030], [.0106, -.030], [.0106, -.028], [.0098, -.0275], [.0098, -.014], [.0095, -.0138], [.0095, .030], [.0080, .031], [.0078, .010]], 12);
  { const n = hullG.attributes.position.count, c = new Float32Array(n * 3); for (let i = 0; i < n; i++) c.set(hullG.attributes.position.getY(i) < -.0139 ? [.62, .42, .16] : [.03, .17, .19], i * 3); hullG.setAttribute('color', new THREE.BufferAttribute(c, 3)); }
  const shells = [[brassG, 28, new THREE.MeshStandardMaterial({ name: 'casing', color: new THREE.Color(.86, .58, .22), metalness: .7, roughness: .36 }), .020], [hullG, 10, new THREE.MeshStandardMaterial({ name: 'hull', vertexColors: true, metalness: .35, roughness: .38 }), .030]].map(([g, n, m, half]) => { m.userData.noWet = true; const o = new THREE.InstancedMesh(g, m, n); o.frustumCulled = false; o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); M4.makeScale(0, 0, 0); for (let i = 0; i < n; i++) o.setMatrixAt(i, M4); scene.add(o); return { o, i: 0, n, half, b: Array.from({ length: n }, () => ({ on: false, p: V(), v: V(), q: new THREE.Quaternion(), w: V(), rung: 0, floor: 0, s: 1, t: 0 })) }; });
  function shell(p, type) {
    const S = shells[type === 1 ? 1 : 0], b = S.b[S.i]; S.i = (S.i + 1) % S.n; const e = camera.matrixWorld.elements, big = type; b.id = ['carbine', 'shotgun', 'marksman'][type]; b.on = true; b.p.copy(p); b.rung = 0; b.t = 0; b.s = type === 2 ? 1.95 : 1.15; const r = rnd(1.5, 2.3) * (big ? .8 : 1), u = rnd(1.1, 1.9), f = rnd(-.2, .55); // right, up, slightly back
    b.v.set(e[0] * r + e[4] * u + e[8] * f, e[1] * r + e[5] * u + e[9] * f, e[2] * r + e[6] * u + e[10] * f).add(G.player.vel); b.q.setFromRotationMatrix(camera.matrixWorld).multiply(Q.setFromAxisAngle(T1.set(1, 0, 0), -1.57)); b.w.set(rnd(9), rnd(26), rnd(14)); b.floor = physics.groundHeight(p.x, p.z, p.y + .1, .02);
  }
  function stepShells(dt) {
    for (const S of shells) {
      let dirty = false; for (let i = 0; i < S.n; i++) {
        const b = S.b[i]; if (!b.on) continue; dirty = true; b.t += dt; b.v.y -= 9.8 * dt; const ox = b.p.x, oz = b.p.z; b.p.addScaledVector(b.v, dt); const near = physics.near(b.p.x, b.p.z);
        for (let j = 0; j < near.length; j++) { const x = near[j]; if (b.p.y < x.y + x.hy - .02 && b.p.y > x.y - x.hy && physics.overlap(x, b.p.x, b.p.z, .01)) { b.p.x = ox; b.p.z = oz; b.v.x *= -.4; b.v.z *= -.4; b.w.multiplyScalar(-.6); break; } } // wall
        b.floor = physics.groundHeight(b.p.x, b.p.z, b.p.y + .08, .01); const rad = S === shells[1] ? .0098 : .0040 * b.s, w = b.w.length(); if (w > .01) b.q.premultiply(Q.setFromAxisAngle(T1.copy(b.w).divideScalar(w), w * dt));
        if (b.p.y < b.floor + rad) { b.p.y = b.floor + rad; const vy = -b.v.y; if (b.rung === 0 || (b.rung === 1 && vy > .8)) { const s = physics.surfaceAt(b.p.x, b.p.z, b.p.y); if (b.rung === 0) E.emit('weapon:shell', { pos: b.p.clone(), surface: s, id: b.id }); if (s === 'wet') ring(b.p, .10, .35, .22); b.rung++; }
          b.v.y = vy > .35 ? vy * rnd(.28, .46) : 0; b.v.x *= .62; b.v.z *= .62; b.w.multiplyScalar(.55); T1.set(0, 1, 0).applyQuaternion(b.q); T2.set(T1.x, 0, T1.z).normalize(); if (T2.lengthSq() < .1) T2.set(1, 0, 0); Q.setFromUnitVectors(T1, T2); Q2.identity().slerp(Q, vy > .35 ? .45 : 1); b.q.premultiply(Q2); // topple flat
          if (b.v.lengthSq() < .02 || b.t > 4) b.on = false; }
        S.o.setMatrixAt(i, M4.compose(b.p, b.q, Sc.setScalar(b.s)));
      } if (dirty) S.o.instanceMatrix.needsUpdate = true;
    }
  }
  function ring(p, size, life, i) { const k = rings.next(); rings.set('aP', k, p.x, p.y + .006, p.z, size); rings.set('aT', k, now(), life, i * amb(p), 0); }

  // ---- impacts
  const tmp = V(), basis = n => { T1.set(Math.abs(n.y) > .9 ? 1 : 0, Math.abs(n.y) > .9 ? 0 : 1, 0); T2.crossVectors(n, T1).normalize(); T1.crossVectors(T2, n); }, cone = (n, spread, sp) => { const a = Math.random() * 6.283, r = Math.sqrt(Math.random()) * spread; return tmp.copy(n).addScaledVector(T1, Math.cos(a) * r).addScaledVector(T2, Math.sin(a) * r).normalize().multiplyScalar(sp); };
  function impact({ point: p, normal: n, surface, dir, source, power = 1 }) {
    if (p.distanceToSquared(camera.position) > 3600) return; const near = source === 'player', A = amb(p), few = near ? 1 : .6; basis(n); Ref.copy(dir).addScaledVector(n, -2 * dir.dot(n)).lerp(n, .45).normalize(); const fl = physics.groundHeight(p.x, p.z, p.y + .05, .02), q = Pt.copy(p).addScaledVector(n, .02); const at = V0.copy(q);
    if (surface === 'metal') {
      for (let i = 0, c = 20 * few * Math.min(power, 1.2); i < c; i++) { const h = Math.random(); spark(at, cone(Ref, .75, rnd(2.5, 9.5)), rnd(.18, .62), .0032, rnd(.012, .030), 9 + h * 5, 4.2 + h * 3.6, .9 + h * 1.6, 11, 1.4, fl); } spark(at, cone(n, .1, .2), .06, .05, .01, 14, 8.5, 4, 0, 1, -9);
      puff(at, cone(n, .4, .7), rnd(.35, .6), .03, rnd(.14, .22), .36 * A, .38 * A, .40 * A, .34); hole('metal', p, n, rnd(.075, .095)); if (near && i5()) G.lighting.flash?.({ pos: at, color: '#ffb060', intensity: 2.2, dur: .05 });
    } else if (surface === 'concrete') {
      for (let i = 0; i < 4 * few; i++) puff(at, cone(n, .45, rnd(.6, 2.6)), rnd(.55, 1.25), .04, rnd(.20, .42), .52 * A, .50 * A, .46 * A, .62, 0, .35, 3.6, .8); for (let i = 0; i < 9 * few; i++) puff(at, cone(n, .8, rnd(1.6, 5)), rnd(.5, .95), rnd(.006, .017), .012, .46 * A, .44 * A, .41 * A, 1, 1, 9.8, .8, 14, fl);
      for (let i = 0; i < 3; i++) spark(at, cone(Ref, .8, rnd(2, 6)), rnd(.08, .22), .0026, .014, 7, 3.6, 1.1, 9, 2, fl); hole('concrete', p, n, rnd(.12, .175));
    } else if (surface === 'wood') {
      for (let i = 0; i < 12 * few; i++) puff(at, cone(n, .7, rnd(1.4, 4.6)), rnd(.5, 1), rnd(.007, .022), .014, .50 * A, .33 * A, .17 * A, 1, 1, 9.8, 1.1, 16, fl); for (let i = 0; i < 2; i++) puff(at, cone(n, .4, rnd(.5, 1.5)), rnd(.5, .9), .03, rnd(.16, .28), .40 * A, .31 * A, .21 * A, .5, 0, .2, 3.4); hole('wood', p, n, rnd(.10, .14));
    } else { // standing water / wet asphalt: a thrown crown, a mist cap and rings
      N.set(0, 1, 0); basis(N); for (let i = 0; i < 12 * few; i++) { cone(N, .5, rnd(1.6, 4.4)); spark(at, tmp, rnd(.28, .52), .0055, .022, .55 * A + .08, .72 * A + .10, .85 * A + .12, 11, 1.1, -9); } for (let i = 0; i < 3 * few; i++) puff(at, cone(N, .28, rnd(1.2, 3)), rnd(.28, .5), .035, rnd(.14, .24), .62 * A, .74 * A, .82 * A, .5, 0, 5, 3); ring(p, .34, .7, 1.1); ring(p, .20, .45, .8);
    }
  }
  const few = G.mobile ? .55 : 1; let sc = 0; const i5 = () => (sc = (sc + 1) % 3) === 0, V0 = V(), V1 = V();
  function bodyHit({ point: p, normal: n, dir, part, killed }) {
    if (!p) return; const A = amb(p); N.copy(n || dir); if (!n) N.negate(); basis(N); Ref.copy(dir).negate().lerp(N, .5).normalize(); V0.copy(p).addScaledVector(N, .03); const c = part === 'head' ? 14 : 8;
    for (let i = 0; i < c; i++) spark(V0, cone(Ref, .9, rnd(1.6, 6.5)), rnd(.12, .4), .003, .018, part === 'head' ? 13 : 9, part === 'head' ? 5 : 5.2, part === 'head' ? 1.2 : 2.6, 11, 2, 0); for (let i = 0; i < 6; i++) puff(V0, cone(Ref, .9, rnd(1.2, 3.8)), rnd(.45, .8), rnd(.008, .02), .013, .15 * A, .17 * A, .18 * A, 1, 1, 9.8, .9, 15, 0);
    for (let i = 0; i < (killed ? 4 : 2); i++) puff(V0, cone(Ref, .6, rnd(.4, 1.5)), rnd(.3, .62), .035, rnd(.16, .30), .10 * A + .008, .030 * A, .028 * A, .55, 0, .8, 3.4); basis(V1.copy(dir)); if (killed || part === 'head') for (let i = 0; i < 3; i++) puff(V0, cone(V1, .35, rnd(1, 2.6)), rnd(.35, .65), .04, rnd(.2, .34), .085 * A + .007, .026 * A, .024 * A, .5, 0, 1, 3.2);
  }

  // ---- view: star + core + side jets + lingering glow. One mesh per layer, reseeded per shot
  const vf = new THREE.Group(); vf.visible = true; viewScene.add(vf); const fu = { uK: { value: 1 }, uSeed: { value: 0 }, uSpk: { value: 5 } };
  const vmat = f => mat({ ...addv, side: THREE.DoubleSide, uniforms: fu, depthTest: true }, 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', `varying vec2 vU; uniform float uK, uSeed, uSpk; ${FLASH_FRAG} void main(){ ${f} ${OUTF} }`), plane = new THREE.PlaneGeometry(2, 2);
  const star = new THREE.Mesh(plane, vmat('gl_FragColor = vec4(flash(vU, uK, uSeed, uSpk, uN), 1.);')), JET = 'float x = vU.y * .5 + .5, n = texture2D(uN, vec2(vU.x * .3 + uSeed, x * .5 - uK * .4 + uSeed * 5.)).r; float w = mix(.18, .75, x); float e = smoothstep(w, 0., abs(vU.x) + (n - .5) * .5 * x) * pow(1. - x, 1.5) * smoothstep(0., .06, x) * smoothstep(1., .6, x + (n - .5) * .5) * smoothstep(1., .6, abs(vU.x)) * (1. - uK) * 1.5; gl_FragColor = vec4(e * mix(vec3(1., .28, .05), vec3(1., .82, .5), clamp(e, 0., 1.)) * 9., 1.);', jets = [0, 1, 2, 3].map(() => new THREE.Mesh(plane, vmat(JET)));
  for (const o of [star, ...jets]) { o.frustumCulled = false; o.renderOrder = 8; o.material.userData.noWet = true; o.visible = false; vf.add(o); } let fk = 2, fd = .05, heat = 0, wisp = 0, last = 9, shotgun = false, heavy = false; const jl = [.1, .1, .1, .1], mp = V(), prev = new THREE.Matrix4(), inv = new THREE.Matrix4();
  // barrel smoke: a ribbon of points simulated in world space (so it trails when you turn), drawn in the view scene
  const RN = 40, rb = Array.from({ length: RN }, () => ({ p: V(), v: V(), a: 0, t: 9 })), rg = new THREE.BufferGeometry(), rp = new Float32Array(RN * 6), ra = new Float32Array(RN * 6); let rh = 0, rAcc = 0; rg.setAttribute('position', new THREE.BufferAttribute(rp, 3).setUsage(THREE.DynamicDrawUsage)); rg.setAttribute('aS', new THREE.BufferAttribute(ra, 3).setUsage(THREE.DynamicDrawUsage)); rg.setIndex(Array.from({ length: RN - 1 }, (_, i) => [i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2]).flat());
  const ribbon = new THREE.Mesh(rg, mat({ ...HDR, side: THREE.DoubleSide }, 'attribute vec3 aS; varying vec3 vS; void main(){ vS = aS; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', `varying vec3 vS; uniform vec3 uC; void main(){ float x = vS.x, n = texture2D(uN, vec2(x * .22 + vS.z * .5, vS.z * .9 - uT * .05)).r, n2 = texture2D(uN, vec2(x * .5, vS.z * 2.3)).g; float e = smoothstep(1., .15, abs(x) + (n - .5) * .7); float a = e * vS.y * (.35 + 1.1 * n * n2 * 1.6); gl_FragColor = vec4(uC * (.8 + n * .5), clamp(a, 0., .8)); ${OUTF} }`)); ribbon.material.uniforms.uC = { value: new THREE.Color(.2, .24, .27) }; ribbon.material.userData.noWet = true; ribbon.frustumCulled = false; ribbon.renderOrder = 6; viewScene.add(ribbon);
  // gas puffs around the muzzle, view space, a handful of soft quads
  const vp = new Pool(26, { aP: 4, aV: 4, aT: 4, aC: 4, aK: 4 }, puffs.mesh.material, viewScene, 7);
  function vpuff(p, v, life, s0, s1, c, a) { const i = vp.next(); vp.set('aP', i, p.x, p.y, p.z, -99); vp.set('aV', i, v.x, v.y, v.z, -.25); vp.set('aT', i, now(), life, s0, s1); vp.set('aC', i, c * .92, c, c * 1.06, a); vp.set('aK', i, 0, Math.random(), rnd(1.2), 4.5); }

  function muzzle(d, world) {
    shotgun = d.id === 'shotgun'; heavy = d.id === 'marksman'; fk = 0; fd = shotgun ? .085 : heavy ? .095 : .078; last = 0; heat = Math.min(1, heat + (shotgun ? .7 : heavy ? .75 : .11)); fu.uSeed.value = Math.random(); fu.uSpk.value = shotgun || heavy ? 7 : 4 + Math.floor(Math.random() * 3); const s = shotgun ? rnd(.17, .22) : heavy ? rnd(.15, .19) : rnd(.08, .15); star.scale.setScalar(s); star.rotation.z = Math.random() * 6.28;
    jets.forEach((j, i) => { jl[i] = heavy ? (i < 2 ? .22 : .17) * rnd(.8, 1.25) : (shotgun ? .16 : .09) * rnd(.45, 1.4); }); G.lighting.flash?.({ pos: world, color: d.flash.color, intensity: d.flash.intensity * rnd(.85, 1.15), dur: d.flash.dur, view: true });
    mp.setFromMatrixPosition(view.gun.muzzle.matrixWorld); const L = amb(camera.position) * .5 + .12; for (let i = 0; i < (shotgun ? 6 : 1); i++) vpuff(mp, V1.set(rnd(.35), rnd(.05, .4), rnd(-1.6, -.4)).multiplyScalar(shotgun ? 1.3 : .8), rnd(.35, .8), .02, rnd(.07, .13) * (shotgun ? 1.7 : 1), L, shotgun ? .5 : .26);
    if (heavy) { // three baffles throw the gas out to both sides and back, and the pressure lifts wet dust in front
      for (const sd of [-1, 1]) for (let i = 0; i < 3; i++) vpuff(mp, V1.set(sd * rnd(1.2, 2.6), rnd(.1, .5), rnd(-.2, .9)), rnd(.35, .7), .025, rnd(.10, .17), L, .42);
      for (let i = 0; i < 4 * few; i++) { basis(G.player.forward); puff(world, cone(G.player.forward, .5, rnd(1, 5)), rnd(.5, 1.1), .05, rnd(.25, .5), .34 * L, .36 * L, .38 * L, .22, 0, -.1, 3); } }
    basis(G.player.forward); if (heavy) for (let i = 0; i < 12; i++) { V1.setFromMatrixColumn(camera.matrixWorld, 0).multiplyScalar(i & 1 ? 1 : -1).addScaledVector(G.player.forward, .25); basis(V1); spark(world, cone(V1, .45, rnd(4, 12)), rnd(.08, .22), .0028, .012, 11, 6, 1.6, 8, 3, -9); } else if (shotgun) for (let i = 0; i < 9; i++) spark(world, cone(G.player.forward, .35, rnd(6, 17)), rnd(.08, .26), .0026, .012, 10, 5, 1.2, 8, 3, -9); else if (Math.random() < .4) spark(world, cone(G.player.forward, .3, rnd(7, 15)), .14, .0022, .010, 9, 5, 1.6, 6, 3, -9);
  }
  function stepView(dt) {
    fk += dt / fd; const on = fk < 1, m = view.gun.muzzle; star.visible = on; jets.forEach((j, i) => j.visible = on && i < (shotgun ? 4 : 4)); fu.uK.value = clamp(fk); last += dt; heat = Math.max(0, heat - dt * (last > .25 ? .34 : .05));
    if (on) { mp.setFromMatrixPosition(m.matrixWorld); star.position.copy(mp); star.position.z -= .012; const q = view.root.quaternion; jets.forEach((j, i) => { const a = heavy ? [.12, Math.PI - .12, -.2, Math.PI + .2][i] : shotgun ? .785 + i * 1.571 : [0, Math.PI, .5, -.5 + Math.PI][i]; T1.set(Math.cos(a), Math.sin(a) * .8, heavy ? (i < 2 ? .28 : -.15) : -.35 - (shotgun ? .7 : 0)).normalize().applyQuaternion(q); T2.copy(mp).negate().normalize(); N.crossVectors(T1, T2).normalize(); T2.crossVectors(N, T1); M4.makeBasis(N, T1, T2); j.quaternion.setFromRotationMatrix(M4); const l = jl[i] * (.75 + fk * .5); j.scale.set(l * .42, l, 1); j.position.copy(mp).addScaledVector(T1, l * .95); j.position.z += shotgun ? 0 : heavy ? .02 + (i > 1) * .03 : .035; }); }
    // ribbon: starts once the burst stops, strength follows barrel heat
    camera.updateMatrixWorld(); mp.setFromMatrixPosition(m.matrixWorld).applyMatrix4(camera.matrixWorld); wisp = last > .07 && last < 2.6 ? clamp(heat * 1.5) * clamp((2.6 - last) / 1.4) : 0; rAcc += dt; const t = now(); let live = false; if (mp.distanceToSquared(rb[rh].p) > 1) for (const b of rb) { b.a = 0; b.p.copy(mp); } // teleport
    while (rAcc > .034) { rAcc -= .034; rh = (rh + 1) % RN; const b = rb[rh]; b.p.copy(mp); b.v.set(rnd(.02), .15 + rnd(.02), 0).addScaledVector(G.player.forward, .05); b.a = wisp; b.t = 0; }
    inv.copy(camera.matrixWorld).invert(); for (let k = 0; k < RN; k++) { const b = rb[(rh - k + RN) % RN]; b.t += dt; if (b.a > .01) live = true; const s = b.t * 1.4, y = b.p.y * 9; b.v.x += (Math.sin(y + t * 2.1) + .6 * Math.sin(y * 2.3 - t * 3.1)) * .26 * dt * s; b.v.z += (Math.cos(y * .9 - t * 1.7) + .6 * Math.sin(y * 1.9 + t * 2.6)) * .26 * dt * s; b.v.multiplyScalar(1 - .5 * dt); b.p.addScaledVector(b.v, dt); T1.copy(b.p).applyMatrix4(inv); const w = .0035 + b.t * .021, al = b.a * clamp(1 - b.t / 1.3) * clamp(b.t * 14 + .25) * .75; const nx = rb[(rh - Math.min(k + 1, RN - 1) + RN) % RN]; T2.copy(nx.p).applyMatrix4(inv).sub(T1); let sx = T2.y, sy = -T2.x; const l = Math.hypot(sx, sy); if (l > 1e-5) { sx /= l; sy /= l; } else { sx = 1; sy = 0; } const o = k * 6; rp[o] = T1.x - sx * w; rp[o + 1] = T1.y - sy * w; rp[o + 2] = T1.z; rp[o + 3] = T1.x + sx * w; rp[o + 4] = T1.y + sy * w; rp[o + 5] = T1.z; const z = t * .3 - k * .034 * .9; ra[o] = -1; ra[o + 3] = 1; ra[o + 1] = ra[o + 4] = al; ra[o + 2] = ra[o + 5] = z; }
    ribbon.visible = live; if (live) { rg.attributes.position.needsUpdate = rg.attributes.aS.needsUpdate = true; const L = amb(camera.position); ribbon.material.uniforms.uC.value.setRGB(.10 + L * .26, .125 + L * .29, .145 + L * .31); }
  }

  E.on('impact', impact); E.on('enemy:hit', bodyHit); E.on('tracer', o => tracer(o.from, o.to, o.source !== 'player'));
  E.on('enemy:fire', ({ enemy, pos, dir }) => { const p = V0.copy(pos); if (p.distanceToSquared(camera.position) > 6400) return; const i = flashes.next(); flashes.set('aP', i, p.x, p.y, p.z, rnd(.26, .42)); flashes.set('aT', i, now(), .06, Math.random(), 4 + Math.floor(Math.random() * 3)); G.lighting.flash?.({ pos: p, color: '#ff8a42', intensity: 15, dur: .06 }); if (dir) { basis(dir); const A = amb(p); puff(p, cone(dir, .3, 1), .5, .04, .22, .3 * A, .31 * A, .33 * A, .3); for (let k = 0; k < 2; k++) spark(p, cone(dir, .4, rnd(4, 10)), .13, .0028, .01, 11, 3.4, .7, 6, 3, -9); } });
  // ---- electric arcs: a jagged path of glowing segments that jumps to a new shape a few times and is gone
  const arcs = new Pool(72, { aA: 4, aB: 4, aC: 4 }, mat(addv, `attribute vec4 aA, aB, aC; varying vec2 vU; varying vec3 vC; // aA from+birth, aB to+life, aC rgb+width
    void main(){ vU = position.xy; float k = (uT - aA.w) / aB.w; if (aA.w <= 0. || k < 0. || k > 1.) { gl_Position = vec4(2., 2., 2., 1.); return; } vec4 a = viewMatrix * vec4(aA.xyz, 1.), b = viewMatrix * vec4(aB.xyz, 1.); if (a.z > -.06 || b.z > -.06) { gl_Position = vec4(2., 2., 2., 1.); return; } vec2 d = a.xy / -a.z - b.xy / -b.z, s = normalize(vec2(-d.y, d.x) + 1e-6); vec4 m = mix(b, a, position.y * .5 + .5); m.xy += s * position.x * max(aC.w, -m.z * .0045); vC = aC.rgb * (1. - k * k) * (.6 + .4 * sin(uT * 170.)); gl_Position = projectionMatrix * m; }`,
    `varying vec2 vU; varying vec3 vC; void main(){ float x = 1. - abs(vU.x), c = pow(x, 9.); gl_FragColor = vec4(vC * (c + x * x * .10) + vec3(c * c) * 6., 1.); ${OUTF} }`), scene, 7), A0 = V(), A1 = V();
  function arc(a, b, w = .03, life = .07, R = 2.2, Gc = 5.2, B = 9) { const L = a.distanceTo(b), n = 6; A0.copy(a); for (let i = 1; i <= n; i++) { A1.lerpVectors(a, b, i / n); if (i < n) { A1.x += rnd(L * .11); A1.y += rnd(L * .11); A1.z += rnd(L * .11); } const k = arcs.next(); arcs.set('aA', k, A0.x, A0.y, A0.z, now()); arcs.set('aB', k, A1.x, A1.y, A1.z, life); arcs.set('aC', k, R, Gc, B, w); A0.copy(A1); } }

  const pools = [sparks, puffs, tracers, flashes, rings, vp, arcs];
  U.uT.value = 1; const world = createWorldFx(G, { spark, puff, ring, arc, amb });
  return { world, arc, spark, puff, muzzle, shell, impact, bodyHit, tracer, update(dt) { U.uT.value += dt; stepShells(dt); stepView(dt); world.update(dt); for (const p of pools) p.flush(); } };
}
