// Tidewatch rig: loads enemy.glb once and hands out pooled instances.
// Bones are not scene nodes. A pose is world position P[i] + rotation Q[i] (a delta from the bind pose), so
// skin matrix = T(P - root) * R(Q) * T(-bind). That keeps animation, IK and ragdoll in one simple space.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export const NAMES = ['hips', 'spine', 'chest', 'neck', 'head', 'clavL', 'uarmL', 'farmL', 'handL', 'clavR', 'uarmR', 'farmR', 'handR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'coatFL', 'coatFR', 'coatBL', 'coatBR', 'gun', 'mag'];
export const B = Object.fromEntries(NAMES.map((n, i) => [n, i])), N = NAMES.length;

export async function loadRig(G) {
  const gltf = await new GLTFLoader().loadAsync(G.assetBase + 'models/enemy.glb');
  const meshes = []; gltf.scene.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
  const src = meshes[0].skeleton, bind = [], m = new THREE.Matrix4();
  for (const n of NAMES) { const i = src.bones.findIndex(b => b.name === n); if (i < 0) throw new Error('enemy.glb has no bone ' + n); m.copy(src.boneInverses[i]).invert(); bind.push(new THREE.Vector3().setFromMatrixPosition(m)); }
  const remap = src.bones.map(b => NAMES.indexOf(b.name));
  // geometry: re-index joints to NAMES order; split by material (0 = armour/cloth atlas, 1 = amber glow)
  const lod = [{}, {}]; let arm = null; gltf.scene.traverse(o => { if (o.userData?.hand_R) arm = o; });
  for (const s of meshes) {
    const g = s.geometry, j = g.attributes.skinIndex, a = new Uint8Array(j.count * 4); for (let i = 0; i < j.count; i++) for (let k = 0; k < 4; k++) a[i * 4 + k] = Math.max(0, remap[j.getComponent(i, k)]);
    g.setAttribute('skinIndex', new THREE.BufferAttribute(a, 4)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 1, 0), 1.3);
    let q = s, l1 = false; while (q) { if (/lod1/i.test(q.name)) l1 = true; q = q.parent; } lod[l1 ? 1 : 0][/glow/i.test(s.material.name) ? 'glow' : 'body'] = s;
  }
  const mat = lod[0].body.material, aniso = Math.min(8, G.renderer.capabilities.getMaxAnisotropy());
  mat.name = 'tidewatch'; mat.envMapIntensity = 1; mat.side = THREE.FrontSide; mat.vertexColors = false; for (const t of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) if (mat[t]) mat[t].anisotropy = aniso;
  const far = mat.clone(); far.normalScale.multiplyScalar(.35); far.roughness = 1.5; far.envMapIntensity = .6; far.userData = { ...mat.userData }; // beyond 13 m: calm highlights, so he reads as a shape and not as sparkle
  const glow = new THREE.MeshStandardMaterial({ name: 'tidewatch_glow', color: 0x120602, roughness: .35, metalness: 0, emissive: new THREE.Color(1, .25, .02), emissiveIntensity: 3 }); glow.userData.noWet = true;
  const flat = a => { const o = []; for (let i = 0; i < 9; i += 3) o.push(new THREE.Vector3(a[i], a[i + 2], -a[i + 1])); return o; }; // blender -> three axes
  const hand = s => { const [f, u, n] = flat(arm.userData['hand_' + s]); return new THREE.Quaternion().setFromRotationMatrix(basis(f, u, n)); };
  return { bind, lod, mat, far, glow, handL: hand('L').invert(), handR: hand('R').invert() };
}
// rotation whose columns are (f, u, f x u). Handedness is fixed so left and right hands both work.
const _m = new THREE.Matrix4(), _w = new THREE.Vector3();
export function basis(f, u) { return _m.makeBasis(f, u, _w.crossVectors(f, u)); }

class PoseSkeleton extends THREE.Skeleton { // uploads what the animator wrote; ignores bone nodes
  update() { if (this.dirty && this.boneTexture) { this.boneTexture.needsUpdate = true; this.dirty = false; } }
}
export class Body { // one pooled character: two LODs, two draw calls each
  constructor(rig, scene) {
    this.rig = rig; this.P = Array.from({ length: N }, (_, i) => rig.bind[i].clone()); this.Q = Array.from({ length: N }, () => new THREE.Quaternion()); this.root = new THREE.Vector3();
    const bones = NAMES.map(n => { const b = new THREE.Bone(); b.name = n; return b; }); this.skel = new PoseSkeleton(bones, bones.map(() => new THREE.Matrix4())); this.skel.computeBoneTexture(); this.skel.dirty = true;
    this.glowMat = rig.glow.clone(); this.glowMat.userData.noWet = true; this.sphere = new THREE.Sphere(new THREE.Vector3(0, 1, 0), 1.3); this.lods = [];
    for (const L of rig.lod) {
      const mk = (s, m) => { const o = new THREE.SkinnedMesh(s.geometry, m); o.bindMode = 'detached'; o.bind(this.skel, new THREE.Matrix4()); o.boundingSphere = this.sphere; o.matrixAutoUpdate = false; o.castShadow = o.receiveShadow = m !== this.glowMat; o.visible = false; o.name = 'enemy'; scene.add(o); return o; };
      this.lods.push([mk(L.body, L === rig.lod[0] ? rig.mat : rig.far), mk(L.glow, this.glowMat)]);
    }
    this.lod = -1; this.ember = 3;
  }
  show(l) { if (l === this.lod) return; this.lod = l; for (let i = 0; i < 2; i++) for (const m of this.lods[i]) m.visible = i === l; }
  glow(v) { this.ember = v; } // base brightness, scaled for distance by enemies.js
  boost(k) { this.glowMat.emissiveIntensity = this.ember * k; }
  // write skin matrices from P/Q
  commit(root) {
    this.root.copy(root); const a = this.skel.boneMatrices, bind = this.rig.bind;
    for (let i = 0; i < N; i++) {
      const q = this.Q[i], p = this.P[i], b = bind[i], o = i * 16, x = q.x, y = q.y, z = q.z, w = q.w, x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
      const a0 = 1 - yy - zz, a1 = xy + wz, a2 = xz - wy, a4 = xy - wz, a5 = 1 - xx - zz, a6 = yz + wx, a8 = xz + wy, a9 = yz - wx, a10 = 1 - xx - yy;
      a[o] = a0; a[o + 1] = a1; a[o + 2] = a2; a[o + 3] = 0; a[o + 4] = a4; a[o + 5] = a5; a[o + 6] = a6; a[o + 7] = 0; a[o + 8] = a8; a[o + 9] = a9; a[o + 10] = a10; a[o + 11] = 0;
      a[o + 12] = p.x - root.x - (a0 * b.x + a4 * b.y + a8 * b.z); a[o + 13] = p.y - root.y - (a1 * b.x + a5 * b.y + a9 * b.z); a[o + 14] = p.z - root.z - (a2 * b.x + a6 * b.y + a10 * b.z); a[o + 15] = 1;
    }
    this.skel.dirty = true; const h = this.P[0]; this.sphere.center.set(h.x - root.x, h.y - root.y, h.z - root.z);
    for (const L of this.lods) for (const m of L) { m.matrix.makeTranslation(root.x, root.y, root.z); m.matrixWorld.copy(m.matrix); }
  }
}
