import * as THREE from 'three';
import { HAZE } from './shader.js';
// Tileable noise: R low fbm, G mid fbm, B ridged, A white
export function makeNoise(size = 256) {
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647; const lat = n => Float32Array.from({ length: n * n }, rnd), L = {};
  const vn = (n, x, y, k) => { const a = L[n + '_' + k] ||= lat(n), i = Math.floor(x), j = Math.floor(y); let u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); const q = (p, r) => a[((p % n) + n) % n + (((r % n) + n) % n) * n]; return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - v) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * v; };
  const d = new Uint8Array(size * size * 4), o = [new Float32Array(size * size), new Float32Array(size * size), new Float32Array(size * size)];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) { const u = x / size, v = y / size, i = x + y * size; for (const [c, b, oc] of [[0, 4, 5], [1, 16, 4]]) { let a = .5, t = 0, w = 0; for (let k = 0, n = b; k < oc; k++, n *= 2) { t += a * vn(n, u * n, v * n, c); w += a; a *= .52; } o[c][i] = t / w; } let a = .5, t = 0, w = 0; for (let k = 0, n = 6; k < 5; k++, n *= 2) { t += a * (1 - Math.abs(vn(n, u * n, v * n, 2) * 2 - 1)); w += a; a *= .5; } o[2][i] = t / w; }
  for (const [c, a] of o.entries()) { let lo = 9, hi = -9; for (const v of a) { lo = Math.min(lo, v); hi = Math.max(hi, v); } for (let i = 0; i < a.length; i++) d[i * 4 + c] = (a[i] - lo) / (hi - lo) * 255; } for (let i = 0; i < size * size; i++) d[i * 4 + 3] = rnd() * 255;
  const t = new THREE.DataTexture(d, size, size); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
// Breaking storm drawn on the far plane after all opaque geometry: torn clouds lit from below by the bright side of the sky, a hazy skyline (city 1),
// the sun coming up (sun > 0), lightning inside the deck. Colours come from SKIES in looks.js.
export function createSky(G, U) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const own = { uDark: { value: new THREE.Vector3() }, uLit: { value: new THREE.Vector3() }, uSky: { value: new THREE.Vector4() }, uSunD: { value: new THREE.Vector3(0, 0, -1) } }; // uSky: city, sun
  const m = new THREE.ShaderMaterial({ depthWrite: false, uniforms: { uNoise: U.uNoise, uTime: U.uTime, uBolt: U.uBolt, uHz: U.uHz, uHzK: U.uHzK, uRoll: U.uRoll, ...own }, vertexShader: `varying vec3 vD; void main(){ vec3 v = vec3((position.x + projectionMatrix[2][0]) / projectionMatrix[0][0], (position.y + projectionMatrix[2][1]) / projectionMatrix[1][1], -1.); vD = transpose(mat3(viewMatrix)) * v; gl_Position = vec4(position.xy, 1., 1.); }`,
    fragmentShader: /* glsl */`uniform sampler2D uNoise; uniform float uTime, uRoll; uniform vec3 uDark, uLit, uSunD; uniform vec4 uSky; varying vec3 vD; ${HAZE}
    float h1(float n){ return fract(sin(n * 127.1) * 43758.5453); }
    // skyline layer: returns coverage, writes lit windows
    float city(float az, float el, float n, float top, float seed, inout vec3 lit, vec3 warm){
      float x = az * n, c = floor(x), f = x - c, r = h1(c + seed); float grp = texture2D(uNoise, vec2(az * .23 + seed * .37, .31)).r; float hh = top * (.15 + 1.25 * r * r) * smoothstep(.25, .75, grp) + top * .12; float wd = .30 + .2 * h1(c * 3.1 + seed); float in_ = step(abs(f - .5), wd);
      if (r > .86) { hh += top * .5 * step(abs(f - .5), .03); } float cov = in_ * step(el, hh);
      vec2 w = vec2(f * 9., el * 900. / (1. + n * .01)); float on = step(.90, h1(dot(floor(w), vec2(1., 57.)) + c * 13.)) * step(.3, fract(w.x)) * step(.35, fract(w.y)); lit += cov * on * warm; return cov; }
    void main(){ vec3 d = normalize(vD); float cr = cos(uRoll), sr = sin(uRoll); d.xy = mat2(cr, sr, -sr, cr) * d.xy; vec3 c = swHaze(d); float up = max(d.y, 0.); float toG = .5 + .5 * dot(normalize(d.xz + 1e-4), uHzK.xy);
      if (uSky.y > 0.) { float sd = max(dot(d, uSunD), 0.); c += uHz[2] * uSky.y * (.35 * pow(sd, 24.) + 1.6 * pow(sd, 220.)) + uSky.y * vec3(34., 21., 8.) * smoothstep(.99972, .99985, sd); }
      if (d.y > -.02) {
        vec2 p = d.xz / (up + .13); vec2 w = vec2(uTime * .006, uTime * .0025); float a = texture2D(uNoise, p * .045 + w).r, b = texture2D(uNoise, p * .13 + w * 2.1 + a * .14).b, e = texture2D(uNoise, p * .40 + w * 3.).g, a2 = texture2D(uNoise, p * .045 + w + uHzK.xy * .045).r;
        float dens = smoothstep(.30, .62, a * .58 + b * .26 + e * .18), relief = clamp(.46 + (a - a2) * 4.2 + (e - .5) * .6 + (b - .5) * .35, 0., 1.); // relief: side of the cloud that faces the light
        float g = pow(toG, uHzK.z * .8), low = exp(-up * 3.6); vec3 under = uHz[2] * g * low * .75 + uHz[3] * g * exp(-up * 1.6);
        vec3 cl = mix(uDark, uLit, relief * (.55 + .45 * (1. - dens))) + under * relief * (.35 + .65 * (1. - dens * .5)); float bl = pow(max(dot(d, normalize(uBolt.xyz)), 0.), 5.); cl += uBolt.w * (vec3(.5,.62,.85) * (.16 + 2.6 * bl) * (.25 + dens * relief * 1.6));
        float cover = dens * smoothstep(.015, .26, up) * (1. - .55 * g * low); c = mix(c, cl, cover * .92); }
      if (uSky.x > 0. && abs(d.y) < .16) { float az = atan(d.x, -d.z); vec3 lit = vec3(0.), hz = swHaze(d);
        float c2 = city(az, d.y, 58., .072, 3., lit, vec3(.30,.34,.30)); c = mix(c, hz * .74, c2 * .62); c += lit * .5; lit = vec3(0.);
        float c1 = city(az, d.y, 27., .050, 9., lit, vec3(1.0,.62,.28)); c = mix(c, hz * .46, c1 * .78); c += lit * .7; }
      gl_FragColor = vec4(c, 1.); }` });
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = 1000; o.name = 'sky'; G.scene.add(o);
  // lightning: a double flash every 14-34 s, thunder arrives with the distance
  let next = 16, t = 9, k = 0, seed = 1; const B = U.uBolt.value, rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const strike = (i = .5 + rnd() * .5) => { const a = rnd() * 6.283; B.x = Math.sin(a) * .8; B.y = .42 + rnd() * .3; B.z = Math.cos(a) * .8; k = i; t = 0; G.events.emit('thunder', { delay: .6 + (1 - i) * 5 + rnd(), intensity: i }); };
  return { mesh: o, own, strike, update(dt) { if ((next -= dt) < 0) { next = 14 + rnd() * 20; strike(); } t += dt; B.w = t < .75 ? k * (Math.exp(-t * 22) + (t > .11 ? .8 * Math.exp(-(t - .11) * 9) : 0) + (t > .32 ? .35 * Math.exp(-(t - .32) * 12) : 0)) : 0; } };
}
