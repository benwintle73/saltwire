import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
// Loads the baked weapon atlases and builds the PBR materials. Everything goes through stock Physical materials (the lighting hook sits on them).
const tex = async (G, f, srgb) => { const t = await new THREE.TextureLoader().loadAsync(G.assetBase + 'models/' + f); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };

// The GLB is stored gzipped (5.7 -> 1.7 MB); some hosts already unpack it on the way, so look at the first bytes.
async function model(G, name = 'weapons') {
  const file = G.mobile ? `mobile/models/${name}_pack.bin` : `models/${name}_glb.bin`, r = await fetch(G.assetBase + file); if (!r.ok) throw new Error(file + ' ' + r.status); let b = await r.arrayBuffer(); const h = new Uint8Array(b, 0, 2);
  if (h[0] === 0x1f && h[1] === 0x8b) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  return new GLTFLoader().parseAsync(G.mobile ? unpack(b) : b, '');
}
// Phone meshes (tools/blender/weapons_mobile.py): byte planes of zigzag differences, one stream per accessor, back into a plain GLB.
function unpack(b) {
  const u = new Uint8Array(b), hl = new DataView(b).getUint32(0, true), { gltf, bytes, streams } = JSON.parse(new TextDecoder().decode(u.subarray(4, 4 + hl))); let p = 4 + hl;
  let j = new TextEncoder().encode(JSON.stringify(gltf)); const jl = (j.length + 3) & ~3, bl = (bytes + 3) & ~3, out = new ArrayBuffer(28 + jl + bl), d = new DataView(out), o8 = new Uint8Array(out), base = 28 + jl;
  [0x46546C67, 2, out.byteLength, jl, 0x4E4F534A].forEach((v, i) => d.setUint32(i * 4, v, true)); o8.fill(32, 20, 20 + jl); o8.set(j, 20); d.setUint32(20 + jl, bl, true); d.setUint32(24 + jl, 0x004E4942, true);
  for (const [o, n, c, w, st] of streams) {
    if (w < 0) { o8.set(u.subarray(p, p + n * c * 4), base + o); p += n * c * 4; continue; }
    const t = n * c, size = st === -5121 ? 1 : st === -5123 ? 2 : 4;
    for (let k = 0, q = p; k < c; k++) for (let i = 0, x = 0; i < n; i++, q++) { let z = u[q]; if (w > 1) z |= u[q + t] << 8; if (w > 2) z |= u[q + 2 * t] << 16; x += z & 1 ? -(z + 1) / 2 : z / 2; const a = base + o + (i * c + k) * size; st > 0 ? d.setFloat32(a, x * st, true) : size === 1 ? o8[a] = x : size === 2 ? d.setUint16(a, x, true) : d.setUint32(a, x, true); }
    p += t * w;
  }
  return out;
}

// Rain beads: a tiling film of droplets (normal + coverage), laid on as clearcoat so the metal underneath keeps its own roughness.
function beads(size = 512) {
  const h = new Float32Array(size * size); let s = 9; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 150; i++) {
    const big = r() > .88, R = big ? 6 + r() * 4 : 2.6 + r() * 3.2, cx = r() * size, cy = r() * size, sx = .85 + r() * .4, sy = .85 + r() * .4, H = R * .30;
    for (let y = -Math.ceil(R * 1.3); y <= R * 1.3; y++) for (let x = -Math.ceil(R * 1.3); x <= R * 1.3; x++) { const d = Math.hypot(x / sx, y / sy) / R; if (d < 1) { const k = (((cy + y) | 0) + size) % size * size + (((cx + x) | 0) + size) % size; h[k] = Math.max(h[k], Math.sqrt(1 - d * d) * H); } }
  }
  const n = new Uint8Array(size * size * 4), m = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const i = y * size + x, X = (h[y * size + (x + 1) % size] - h[y * size + (x + size - 1) % size]) * .5, Y = (h[(y + 1) % size * size + x] - h[(y + size - 1) % size * size + x]) * .5, l = 1 / Math.hypot(X, Y, 1);
    n.set([(-X * l * .5 + .5) * 255, (-Y * l * .5 + .5) * 255, (l * .5 + .5) * 255, 255], i * 4); const c = h[i] > 0 ? 255 : 0; m.set([c, c, c, 255], i * 4);
  }
  return [n, m].map(d => { const t = new THREE.DataTexture(d, size, size); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(17, 17); t.channel = 1; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t; });
}

// The marksman rifle is only fetched on level 2, and only once: the crate prop (pickup.js) and the view model share its textures.
const maps = (G, n) => Promise.all([tex(G, `weapons_${n}_col.webp`, true), tex(G, `weapons_${n}_orm.webp`), tex(G, `weapons_${n}_nrm.webp`)]);
let extra = null; export const loadMarksman = G => extra ||= Promise.all([model(G, 'weapons_ls'), maps(G, 'ls')]).then(([glb, T]) => { const nodes = {}; glb.scene.traverse(o => { if (o.name) nodes[o.name] = o; }); return { nodes, T }; });

export async function loadAssets(G, third) {
  const names = ['kv', 'dh', 'hand'], [glb, info, ls, ...T] = await Promise.all([model(G), fetch(G.assetBase + 'models/weapons.json').then(r => r.json()), third ? loadMarksman(G) : null, ...names.map(n => maps(G, n))]); if (ls) { names.push('ls'); T.push(ls.T); }
  const [bn, bm] = beads(), mats = {};
  names.forEach((n, i) => {
    const [col, orm, nrm] = T[i], m = mats[n] = new THREE.MeshPhysicalMaterial({ name: 'weapon_' + n, map: col, aoMap: orm, roughnessMap: orm, metalnessMap: orm, normalMap: nrm, roughness: 1, metalness: 1, color: n === 'hand' ? new THREE.Color(.62, .61, .60) : new THREE.Color(.74, .73, .72).multiplyScalar({ dh: 1.5, ls: 1.25 }[n] || 1), clearcoat: n === 'hand' ? .10 : .12, clearcoatRoughness: .52, clearcoatMap: bm, clearcoatNormalMap: bn });
    m.normalScale.set(1, -1).multiplyScalar(n === 'hand' ? 1.1 : 1); // glTF uv: v runs down
    m.clearcoatNormalScale.setScalar(.9); m.userData.noWet = true;
  });
  const nodes = {}; glb.scene.traverse(o => { if (o.name) nodes[o.name] = o; }); if (ls) for (const k in ls.nodes) if (k !== 'ls_world') nodes[k] = ls.nodes[k];
  mats.led = new THREE.MeshBasicMaterial({ color: new THREE.Color(.25, 2.3, 2.9), toneMapped: true, fog: false }); mats.led.userData.noWet = true;
  return { nodes, info, mats };
}

// Ammo readout: seven-segment-ish digits drawn as sheared bars, a tick per round, a hairline frame. Redrawn only when the count changes.
export class Readout {
  constructor(w, h, mode) { // mode: carbine | shotgun | marksman
    this.c = document.createElement('canvas'); this.c.width = w; this.c.height = h; this.g = this.c.getContext('2d'); this.mode = mode; const t = this.t = new THREE.CanvasTexture(this.c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8;
    this.mat = new THREE.MeshBasicMaterial({ map: t, color: new THREE.Color(1.9, 1.9, 1.9), fog: false }); this.mat.userData.noWet = true; this.key = '';
  }
  digit(x, y, w, h, n) {
    const g = this.g, t = h * .15, k = t * .42, S = [0b1110111, 0b0100100, 0b1011101, 0b1101101, 0b0101110, 0b1101011, 0b1111011, 0b0100101, 0b1111111, 0b1101111][n]; // bits: 0 top 1 topL 2 topR 3 mid 4 botL 5 botR 6 bot
    const seg = (i, a) => { g.globalAlpha = S >> i & 1 ? 1 : .07; g.beginPath(); a.forEach((p, j) => g[j ? 'lineTo' : 'moveTo'](x + p[0], y + p[1])); g.fill(); }, m = h / 2;
    seg(0, [[k, 0], [w, 0], [w - t, t], [k + t * .6, t]]); seg(6, [[0, h], [w - k, h], [w - k - t * .6, h - t], [t, h - t]]); seg(3, [[t * .5, m], [t, m - t / 2], [w - t, m - t / 2], [w - t * .5, m], [w - t, m + t / 2], [t, m + t / 2]]);
    seg(1, [[0, k], [t, t + k], [t, m - t * .6], [0, m - t * .2]]); seg(4, [[0, m + t * .2], [t, m + t * .6], [t, h - t - k], [0, h - k]]); seg(2, [[w, k], [w, m - t * .2], [w - t, m - t * .6], [w - t, t + k]]); seg(5, [[w, m + t * .2], [w, h - k], [w - t, h - t - k], [w - t, m + t * .6]]); g.globalAlpha = 1;
  }
  draw(mag, size, reserve, state) {
    const key = `${mag}|${reserve}|${state}`; if (key === this.key) return; this.key = key; const { g, c } = this, W = c.width, H = c.height, low = mag <= size * .25, col = low ? '#ff9a3c' : '#5ff2ff';
    g.globalAlpha = 1; const bg = g.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, '#02161b'); bg.addColorStop(1, '#010a0d'); g.fillStyle = bg; g.fillRect(0, 0, W, H); g.fillStyle = 'rgba(120,240,255,.035)'; for (let y = 0; y < H; y += 4) g.fillRect(0, y, W, 1.6);
    g.fillStyle = g.strokeStyle = col; g.lineWidth = 2.5; g.globalAlpha = .55; g.beginPath(); g.moveTo(10, 26); g.lineTo(10, 10); g.lineTo(26, 10); g.moveTo(W - 26, H - 10); g.lineTo(W - 10, H - 10); g.lineTo(W - 10, H - 26); g.stroke(); g.globalAlpha = 1;
    if (this.mode === 'marksman') { // one large digit beside a tide gauge: the level drops a mark with every round
      const dh = H * .52, dw = dh * .58, x0 = W * .11, y0 = H * .21; g.save(); g.shadowColor = col; g.shadowBlur = 14; this.digit(x0, y0, dw, dh, mag); g.restore(); const gx = W * .42, gw = W * .15, gy = H * .20, gh = H * .55, st = gh / size;
      for (let i = 0; i < size; i++) { const y = gy + gh - (i + 1) * st; g.globalAlpha = i < mag ? 1 : .12; g.fillRect(gx, y + 2, gw * (i % 3 === 2 ? 1 : .72), st - 5); } g.globalAlpha = .55; g.fillRect(gx - 9, gy, 2.5, gh); g.globalAlpha = .9;
      g.font = '700 25px ui-monospace,Menlo,Consolas,monospace'; g.textBaseline = 'top'; g.fillText(state === 'reload' ? 'LOADING' : low ? 'LOW TIDE' : 'LONG 9', W * .63, H * .21); g.globalAlpha = .6; g.fillText('RES ' + String(reserve).padStart(2, '0'), W * .63, H * .37); g.globalAlpha = .35; g.fillRect(W * .63, H * .54, W * .28, 2); g.globalAlpha = .6; g.fillText('x2.5', W * .63, H * .59); g.globalAlpha = 1;
    } else if (this.mode === 'carbine') {
      const dh = H * .60, dw = dh * .56, x0 = W * .09, y0 = H * .20; g.save(); g.shadowColor = col; g.shadowBlur = 14; g.transform(1, 0, -.10, 1, y0 * .1 + dh * .10, 0); this.digit(x0, y0, dw, dh, Math.floor(mag / 10) % 10); this.digit(x0 + dw * 1.22, y0, dw, dh, mag % 10); g.restore();
      const rx = W * .60; g.font = '700 21px ui-monospace,Menlo,Consolas,monospace'; g.textBaseline = 'top'; g.globalAlpha = .85; g.fillText(state === 'reload' ? 'CYCLING' : low ? 'LOW FEED' : 'KV-40', rx, H * .19); g.globalAlpha = .6; g.fillText('RES ' + String(reserve).padStart(3, '0'), rx, H * .35); g.globalAlpha = 1;
      for (let i = 0; i < size; i++) { g.globalAlpha = i < mag ? 1 : .12; g.fillRect(rx + (i % 10) * W * .0325, H * .54 + Math.floor(i / 10) * H * .105, W * .021, H * .075); }
      g.globalAlpha = .4; g.fillRect(W * .09, H * .88, W * .82, 2); g.globalAlpha = 1;
    } else {
      const dh = H * .62, dw = dh * .56; g.save(); g.shadowColor = col; g.shadowBlur = 14; this.digit(W * .12, H * .19, dw, dh, mag); g.restore();
      for (let i = 0; i < size; i++) { g.globalAlpha = i < mag ? 1 : .13; const x = W * .54 + (i % 2) * W * .19, y = H * .19 + Math.floor(i / 2) * H * .22; g.fillRect(x, y, W * .155, H * .15); } g.globalAlpha = 1;
    }
    this.t.needsUpdate = true;
  }
}

// Eyepiece of the Longshore. While aiming, a depth mask (view.js) removes the tube and barrel behind the glass, so the lens shows the magnified world and nothing else.
// uAds opens the picture from the middle like an eye coming up to the glass. Nine ticks along the bottom are the rounds left.
const SCOPE = `uniform mat3 uAxis; uniform float uGlow, uScale, uAds, uMag; varying vec3 vP; varying vec2 vUv;
      float ln(float d, float w){ float a = fwidth(d) + 1e-6; return 1. - smoothstep(w, w + a * 1.4, d); }
      void main(){
        vec3 d = uAxis * normalize(vP); vec2 a = vec2(d.x, d.y) / max(-d.z, .05) / uScale, b = abs(a), q = vUv * 2. - 1.;
        float k = ln(b.y, .00042) * step(.022, b.x) * step(b.x, .150); k = max(k, ln(b.x, .00042) * step(a.y, -.026) * step(-.112, a.y));
        float tx = abs(fract(b.x / .02 + .5) - .5) * .02, ty = abs(fract(b.y / .017 + .5) - .5) * .017, big = .0032 + .0026 * step(.099, b.x);
        k = max(k, ln(tx, .0004) * step(b.y, big) * step(.03, b.x) * step(b.x, .150)); k = max(k, ln(ty, .0004) * step(b.x, .0085 - b.y * .035) * step(a.y, -.026) * step(-.112, a.y)); k *= .8;
        float bx = (a.x + .045) / .01; float id = floor(bx), bar = step(0., bx) * step(bx, 9.) * step(.22, fract(bx)) * step(abs(a.y + .136), .0042); k = max(k, bar * (id < uMag ? 1. : .14));
        float c = ln(abs(a.y + b.x * 1.05), .0010) * step(b.x, .0125); c = max(c, ln(length(a), .0009));
        vec3 col = vec3(.55, 3.3, 3.8) * k * (1. - c) + vec3(6., 2.0, .30) * c; if (uMag < 2.5) col = mix(col, vec3(5.2, 1.7, .25) * max(k, c), bar);
        vec2 m = abs(q) * vec2(33.4, 27.); float e = max(max(m.x - 33.4, m.y - 27.), (m.x + m.y - 51.6) * .707); if (e > .3) discard; float rim = smoothstep(-2.4, -.1, e), open = smoothstep(.30, .92, uAds);
        float shut = uAds < .02 ? 0. : clamp(smoothstep(open * 1.9 - .5, open * 1.9, length(q)), 0., 1.) * smoothstep(.02, .3, uAds);
        float sheen = smoothstep(.55, 0., abs(q.x * .7 + q.y - .75)) * (1. - uAds) * .6; vec3 coat = vec3(.010, .030, .042) * sheen + vec3(.0010, .0036, .0050) * rim;
        float dark = max(shut, rim * .75) ; gl_FragColor = vec4(col * uGlow * uAds * (1. - shut) + coat, max(max(min(1., k + c) * .8 * uAds, dark), .30 * (1. - uAds)));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`;

// Collimated reticle: drawn where the gun's bore direction meets the eye ray, so it behaves like a real red dot (no parallax) and sits dead centre when the gun is square.
export function reticleMaterial(kind) {
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
    uniforms: { uAxis: { value: new THREE.Matrix3() }, uGlow: { value: 1 }, uScale: { value: 1 }, ...(kind === 'marksman' ? { uAds: { value: 0 }, uMag: { value: 9 } } : {}) },
    vertexShader: 'varying vec3 vP; varying vec2 vUv; void main(){ vUv = uv; vec4 p = modelViewMatrix * vec4(position,1.); vP = p.xyz; gl_Position = projectionMatrix * p; }',
    fragmentShader: kind === 'marksman' ? SCOPE : `uniform mat3 uAxis; uniform float uGlow, uScale; varying vec3 vP; varying vec2 vUv;
      float ln(float d, float w){ float a = fwidth(d) + 1e-6; return 1. - smoothstep(w, w + a * 1.4, d); }
      void main(){
        vec3 d = uAxis * normalize(vP); vec2 a = vec2(d.x, d.y) / max(-d.z, .05) / uScale; float r = length(a), ang = atan(a.y, a.x);
        ${kind === 'carbine' ? `float k = ln(r, .0016); vec2 b = abs(a); // dot, broken ring and stadia
        k = max(k, ln(abs(r - .030), .00045) * smoothstep(.0, .06, abs(abs(sin(ang * 2.)) - .35) ) * step(.35, abs(sin(ang * 2.))));
        k = max(k, ln(abs(a.y), .0004) * step(.036, b.x) * step(b.x, .052)); k = max(k, ln(b.x, .0004) * step(a.y, -.036) * step(-.050, a.y));
        vec3 c = vec3(.55, 4.2, 5.0);`
        : `float k = ln(r, .0024); k = max(k, ln(abs(r - .052), .0008)); k = max(k, ln(abs(abs(a.x) - .052) - .008, .0001) * ln(abs(a.y), .0012)); k = max(k, ln(abs(abs(a.y) - .052) - .006, .0001) * ln(abs(a.x), .0012)); vec3 c = vec3(5.6, 2.1, .34);`}
        float halo = exp(-r * 130.) * .02; vec2 q = vUv * 2. - 1.; float edge = ${kind === 'carbine' ? 'max(abs(q.x), abs(q.y))' : 'length(q)'}, rim = smoothstep(.80, 1., edge);
        float sheen = smoothstep(.55, .0, abs(q.x * .7 + q.y - .75)) * .5; vec3 coat = vec3(.0004, .0010, .0013) * sheen + vec3(.0010, .0030, .0042) * rim; // clear in the middle
        gl_FragColor = vec4(c * (k + halo) * uGlow + coat, min(1., k) * .85 + rim * .12);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }); m.userData.noWet = true; return m;
}
