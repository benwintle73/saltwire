// Tidewatch rigs: loads enemy.glb (contractor) or enemy_heavy.glb (Breakwater) once and hands out pooled instances.
// Bones are not scene nodes. A pose is world position P[i] + rotation Q[i] (a delta from the bind pose), so
// skin matrix = T(P - root) * R(Q) * T(-bind). That keeps animation, IK and ragdoll in one simple space.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export const NAMES = ['hips', 'spine', 'chest', 'neck', 'head', 'clavL', 'uarmL', 'farmL', 'handL', 'clavR', 'uarmR', 'farmR', 'handR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'coatFL', 'coatFR', 'coatBL', 'coatBR', 'gun', 'mag'];
export const B = Object.fromEntries(NAMES.map((n, i) => [n, i]));

// s: how much larger than the animator's 1.84 m man he is drawn. Poses, feet and ragdoll all live in that unscaled "man space";
// root positions, muzzle and eye are world space. plates: extra bones for armour that can be shot off, in man space (see heavy.js).
const DEG = Math.PI / 180;
export const SPECS = {
  trooper: { file: 'enemy', s: 1, wide: 1, blade: -.60, muzzle: [0, .033, -.515], plates: {} },
  heavy: {
    file: 'enemy_heavy', s: 1.17, wide: 1.28, blade: -.34, muzzle: [0, .033, -.735], hip: [.055, -.215, -.245], tex: true,
    plates: { door: ['chest', 0, 1.32, -.24], padL: ['clavL', -.36, 1.46, .01], padR: ['clavR', .36, 1.46, .01], visor: ['head', 0, 1.67, -.175] },
    gun: { ready: [.055, -.235, -.235, 24, -20, 4], carry: [.055, -.225, -.24, 20, -12, 0], high: [.055, -.20, -.23, 14, 30, 0], slack: [.09, -.33, -.20, 26, -46, 14] },
    doll: { HD: [0, 1.69, -.05], PK: [0, 1.30, .25], TL: [-.186, .035, -.20], TR: [.186, .035, -.20], rad: { HL: .15, HR: .15, SP: .20, SL: .14, SR: .14, NK: .14, HD: .13, PK: .11, EL: .085, ER: .085, KL: .11, KR: .11 } },
  },
};

export async function loadRig(G, kind = 'trooper') {
  const spec = SPECS[kind], names = [...NAMES, ...Object.keys(spec.plates)], gltf = await new GLTFLoader().loadAsync(G.assetBase + `models/${spec.file}.glb`);
  const meshes = []; gltf.scene.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
  const src = meshes[0].skeleton, bind = [], m = new THREE.Matrix4();
  for (const n of names) { const i = src.bones.findIndex(b => b.name === n); if (i < 0) throw new Error(spec.file + '.glb has no bone ' + n); m.copy(src.boneInverses[i]).invert(); bind.push(new THREE.Vector3().setFromMatrixPosition(m)); }
  const remap = src.bones.map(b => names.indexOf(b.name));
  // geometry: re-index joints to NAMES order; split by material (0 = armour/cloth atlas, 1 = amber glow)
  const lod = [{}, {}]; let arm = null; gltf.scene.traverse(o => { if (o.userData?.hand_R) arm = o; });
  for (const s of meshes) {
    const g = s.geometry, j = g.attributes.skinIndex, a = new Uint8Array(j.count * 4); for (let i = 0; i < j.count; i++) for (let k = 0; k < 4; k++) a[i * 4 + k] = Math.max(0, remap[j.getComponent(i, k)]);
    g.setAttribute('skinIndex', new THREE.BufferAttribute(a, 4)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 1, 0), 1.3);
    let q = s, l1 = false; while (q) { if (/lod1/i.test(q.name)) l1 = true; q = q.parent; } lod[l1 ? 1 : 0][/glow/i.test(s.material.name) ? 'glow' : /heat/i.test(s.material.name) ? 'heat' : 'body'] = s;
  }
  if (spec.tex) await textures(G, lod[0].body.material, 'models/' + spec.file);
  const mat = lod[0].body.material, aniso = Math.min(8, G.renderer.capabilities.getMaxAnisotropy());
  mat.name = kind === 'heavy' ? 'breakwater' : 'tidewatch'; mat.envMapIntensity = 1; mat.side = THREE.FrontSide; mat.vertexColors = false; for (const t of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) if (mat[t]) mat[t].anisotropy = aniso;
  const far = mat.clone(); far.normalScale.multiplyScalar(.35); far.roughness = 1.5; far.envMapIntensity = .6; far.userData = { ...mat.userData }; // beyond 13 m: calm highlights, so he reads as a shape and not as sparkle
  const glow = new THREE.MeshStandardMaterial({ name: 'tidewatch_glow', color: 0x120602, roughness: .35, metalness: 0, emissive: new THREE.Color(1, .25, .02), emissiveIntensity: 3 }); glow.userData.noWet = true;
  { // the far model's eye slits are drawn taller, or they vanish beyond 20 m
    const g = lod[1].glow.geometry, P = g.attributes.position, J = g.attributes.skinIndex, h = B.head, k = kind === 'heavy' ? 1.5 : 2.6; let m = 0, n = 0; for (let i = 0; i < P.count; i++) if (J.getX(i) === h) { m += P.getY(i); n++; } m /= n || 1; for (let i = 0; i < P.count; i++) if (J.getX(i) === h) { P.setY(i, m + (P.getY(i) - m) * k); P.setZ(i, P.getZ(i) - .012); } P.needsUpdate = true;
  }
  // squad leaders: the same man in ochre foul-weather paint, without the pack, with a lamp on his shoulder. No download, no new shader.
  const mat2 = mat.clone(), far2 = far.clone(); for (const m of [mat2, far2]) { m.color.setRGB(2.5, 1.45, .62); m.userData = { ...mat.userData }; } const looks = [{ lod, mat, far }]; if (kind === 'trooper') looks.push({ lod: lod.map(lampLook), mat: mat2, far: far2 });
  const heat = glow.clone(); heat.name = 'tidewatch_heat'; heat.color.setRGB(.10, .012, .004); heat.emissive.setRGB(1, .055, .006); heat.userData.noWet = true;
  const flat = a => { const o = []; for (let i = 0; i < 9; i += 3) o.push(new THREE.Vector3(a[i], a[i + 2], -a[i + 1])); return o; }; // blender -> three axes
  const hand = s => { const [f, u, n] = flat(arm.userData['hand_' + s]); return new THREE.Quaternion().setFromRotationMatrix(basis(f, u, n)); };
  return { kind, spec, s: spec.s, names, bind, looks, lod, mat, far, glow, heat, handL: hand('L').invert(), handR: hand('R').invert() };
}
async function textures(G, m, base) { // external webp so that phones get the half-size copies
  const L = new THREE.TextureLoader(), get = async (k, srgb) => { const t = await L.loadAsync(`${G.assetBase}${base}_${k}.webp`); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };
  const [c, o, n] = await Promise.all([get('col', true), get('orm'), get('nrm')]); m.color.setRGB(1, 1, 1); m.map = c; m.roughnessMap = m.metalnessMap = m.aoMap = o; m.normalMap = n; m.roughness = m.metalness = 1; m.normalScale.set(1, 1);
}
// Second look from the same buffers: loose parts of the mesh are found by position, the pack and hose are left out of the index, and a lamp is added.
function lampLook(L) {
  const g = L.body.geometry, p = g.attributes.position, n = p.count, idx = g.index.array, par = new Int32Array(n), key = new Map(); const root = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; };
  for (let i = 0; i < n; i++) { const k = Math.round(p.getX(i) * 5e3) + ',' + Math.round(p.getY(i) * 5e3) + ',' + Math.round(p.getZ(i) * 5e3), o = key.get(k); par[i] = o ?? i; if (o === undefined) key.set(k, i); }
  for (let i = 0; i < idx.length; i += 3) { const a = root(idx[i]), b = root(idx[i + 1]); if (a !== b) par[b] = a; const c = root(idx[i + 2]), d = root(a); if (c !== d) par[c] = d; }
  const box = new Map(); for (let i = 0; i < n; i++) { const r = root(i), x = p.getX(i), y = p.getY(i), z = p.getZ(i); let b = box.get(r); if (!b) box.set(r, b = [9, 9, 9, -9, -9, -9]); b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.min(b[2], z); b[3] = Math.max(b[3], x); b[4] = Math.max(b[4], y); b[5] = Math.max(b[5], z); }
  const gone = b => (b[2] > .11 && b[1] > 1.12) || (b[1] > 1.45 && b[5] > .15 && b[2] < -.1 && b[3] - b[0] < .2); // pack and all that hangs on it; the breathing hose
  const keep = []; for (let i = 0; i < idx.length; i += 3) if (!gone(box.get(root(idx[i])))) keep.push(idx[i], idx[i + 1], idx[i + 2]);
  // plain steel from the pack's side of the atlas for the lamp housing
  let uv = [.5, .5]; const u = g.attributes.uv; for (let i = 0; i < n; i++) { const b = box.get(root(i)); if (b[2] > .15 && b[4] - b[1] > .3 && b[3] - b[0] > .2) { uv = [u.getX(i), u.getY(i)]; break; } }
  const parts = [], C = (r0, r1, h, seg, x, y, z) => { const c = new THREE.CylinderGeometry(r0, r1, h, seg); c.rotateX(Math.PI / 2); c.translate(x, y, z); return c.toNonIndexed(); }, X = (a, b, c, x, y, z) => { const q = new THREE.BoxGeometry(a, b, c); q.translate(x, y, z); return q.toNonIndexed(); };
  parts.push(C(.030, .038, .075, 12, -.245, 1.607, -.045), C(.040, .040, .012, 12, -.245, 1.607, -.079), X(.024, .050, .034, -.245, 1.560, -.02), X(.010, .024, .090, -.245, 1.648, -.045), X(.060, .014, .070, -.245, 1.540, -.012));
  const add = (src, list) => { // same buffers, longer: works for the packed (normalised, padded) attributes too
    const m = src.attributes.position.count, k = list.reduce((s, q) => s + q.attributes.position.count, 0), out = new THREE.BufferGeometry(), fix = { skinIndex: [B.clavL, 0, 0, 0], skinWeight: [1, 0, 0, 0], uv }, tan = (q, i) => { const n = q.attributes.normal, x = n.getX(i), y = n.getY(i), z = n.getZ(i); return Math.abs(y) < .9 ? [z / Math.hypot(x, z), 0, -x / Math.hypot(x, z), 1] : [1, 0, 0, 1]; };
    for (const name in src.attributes) {
      const a = src.attributes[name], il = a.isInterleavedBufferAttribute, st = il ? a.data.stride : a.itemSize, A = il ? a.data.array : a.array, T = new A.constructor((m + k) * st), mx = a.normalized ? { Int8Array: 127, Uint8Array: 255, Int16Array: 32767, Uint16Array: 65535 }[A.constructor.name] : 1; T.set(A.subarray(0, m * st)); let o = m;
      for (const q of list) for (let i = 0; i < q.attributes.position.count; i++, o++) for (let e = 0; e < a.itemSize; e++) T[o * st + e] = Math.round((name === 'tangent' ? tan(q, i)[e] : fix[name] ? fix[name][e] : q.attributes[name].array[i * 3 + e]) * mx * (mx > 1 ? 1 : 1e5)) / (mx > 1 ? 1 : 1e5);
      out.setAttribute(name, il ? new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(T, st), a.itemSize, 0, a.normalized) : new THREE.BufferAttribute(T, a.itemSize, a.normalized));
    } out.boundingSphere = src.boundingSphere; return [out, m, k];
  };
  const [body, m, k] = add(g, parts); for (let i = 0; i < k; i++) keep.push(m + i); body.setIndex(keep);
  // lens: replaces the pack's little lights
  const gl = L.glow.geometry, gp = gl.attributes.position, gi = gl.index.array, gk = []; for (let i = 0; i < gi.length; i += 3) if (gp.getZ(gi[i]) < .11) gk.push(gi[i], gi[i + 1], gi[i + 2]); const [glow, m2, k2] = add(gl, [C(.031, .031, .004, 12, -.245, 1.607, -.087)]); for (let i = 0; i < k2; i++) gk.push(m2 + i); glow.setIndex(gk); return { body: { geometry: body }, glow: { geometry: glow } };
}
// rotation whose columns are (f, u, f x u). Handedness is fixed so left and right hands both work.
const _m = new THREE.Matrix4(), _w = new THREE.Vector3();
export function basis(f, u) { return _m.makeBasis(f, u, _w.crossVectors(f, u)); }

class PoseSkeleton extends THREE.Skeleton { // uploads what the animator wrote; ignores bone nodes
  update() { if (this.dirty && this.boneTexture) { this.boneTexture.needsUpdate = true; this.dirty = false; } }
}
export class Body { // one pooled character: two LODs, two draw calls each (three for the Breakwater: his weak spots burn on their own)
  constructor(rig, scene, look = 0) {
    const K = rig.looks[look], n = this.n = rig.names.length; this.rig = rig; this.s = rig.s; this.P = Array.from({ length: n }, (_, i) => rig.bind[i].clone()); this.Q = Array.from({ length: n }, () => new THREE.Quaternion()); this.root = new THREE.Vector3();
    const bones = rig.names.map(q => { const b = new THREE.Bone(); b.name = q; return b; }); this.skel = new PoseSkeleton(bones, bones.map(() => new THREE.Matrix4())); this.skel.computeBoneTexture(); this.skel.dirty = true;
    this.glowMat = rig.glow.clone(); this.glowMat.userData.noWet = true; this.heatMat = K.lod[0].heat ? rig.heat.clone() : null; if (this.heatMat) this.heatMat.userData.noWet = true; this.sphere = new THREE.Sphere(new THREE.Vector3(0, 1, 0), 1.3); this.lods = [];
    for (const L of K.lod) {
      const mk = (s, m) => { const o = new THREE.SkinnedMesh(s.geometry, m), lit = m !== this.glowMat && m !== this.heatMat; o.bindMode = 'detached'; o.bind(this.skel, new THREE.Matrix4()); o.boundingSphere = this.sphere; o.matrixAutoUpdate = false; o.castShadow = o.receiveShadow = lit; o.visible = false; o.name = 'enemy'; scene.add(o); return o; };
      const set = [mk(L.body, L === K.lod[0] ? K.mat : K.far), mk(L.glow, this.glowMat)]; if (this.heatMat) set.push(mk(L.heat, this.heatMat)); this.lods.push(set);
    }
    this.lod = -1; this.ember = 3; this.heat = 0;
  }
  show(l) { if (l === this.lod) return; this.lod = l; for (let i = 0; i < 2; i++) for (const m of this.lods[i]) m.visible = i === l; }
  glow(v) { this.ember = v; } // base brightness, scaled for distance by enemies.js
  boost(k) { this.glowMat.emissiveIntensity = this.ember * k; if (this.heatMat) this.heatMat.emissiveIntensity = this.heat * k; }
  // write skin matrices from P/Q (man space), then place and scale the whole man at the root
  commit(root, sink = 0) {
    this.root.copy(root); const a = this.skel.boneMatrices, bind = this.rig.bind, S = this.s, rx = root.x / S, ry = root.y / S, rz = root.z / S;
    for (let i = 0; i < this.n; i++) {
      const q = this.Q[i], p = this.P[i], b = bind[i], o = i * 16, x = q.x, y = q.y, z = q.z, w = q.w, x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
      const a0 = 1 - yy - zz, a1 = xy + wz, a2 = xz - wy, a4 = xy - wz, a5 = 1 - xx - zz, a6 = yz + wx, a8 = xz + wy, a9 = yz - wx, a10 = 1 - xx - yy;
      a[o] = a0; a[o + 1] = a1; a[o + 2] = a2; a[o + 3] = 0; a[o + 4] = a4; a[o + 5] = a5; a[o + 6] = a6; a[o + 7] = 0; a[o + 8] = a8; a[o + 9] = a9; a[o + 10] = a10; a[o + 11] = 0;
      a[o + 12] = p.x - rx - (a0 * b.x + a4 * b.y + a8 * b.z); a[o + 13] = p.y - ry - (a1 * b.x + a5 * b.y + a9 * b.z); a[o + 14] = p.z - rz - (a2 * b.x + a6 * b.y + a10 * b.z); a[o + 15] = 1;
    }
    this.skel.dirty = true; const h = this.P[0]; this.sphere.center.set(h.x - rx, h.y - ry, h.z - rz);
    for (const L of this.lods) for (const m of L) { m.matrix.makeScale(S, S, S).setPosition(root.x, root.y - sink, root.z); m.matrixWorld.copy(m.matrix); }
  }
}
