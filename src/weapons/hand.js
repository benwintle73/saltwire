import * as THREE from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
// One gloved hand. Built left-handed; the right hand is the same rig under a mirrored node. Finger poses are flex angles (degrees)
// relative to the modelled half-curl: [knuckle, spread, middle, tip], solved offline against the gun surfaces (tools/blender/weapons_grasp.py).
const D = Math.PI / 180, F = ['thumb', 'index', 'middle', 'ring', 'pinky'], q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), v = new THREE.Vector3(), Z = new THREE.Vector3(0, 0, 1);
export const POSES = {
  open: { thumb: [-20, -14, -8, -12], index: [-26, 3, -30, -16], middle: [-24, 1, -30, -16], ring: [-22, -1, -29, -16], pinky: [-22, -4, -28, -16] },
  relax: { thumb: [0, 0, 6, 4], index: [2, 0, 4, 2], middle: [6, 0, 6, 4], ring: [9, 0, 8, 4], pinky: [10, 0, 8, 4] },
};
export class Hand {
  constructor(src, mat, led, info, right) {
    this.right = right; this.root = new THREE.Group(); const m = this.mirror = new THREE.Group(); if (right) m.scale.x = -1; this.root.add(m); const rig = clone(src); m.add(rig); this.b = {};
    rig.traverse(o => { if (o.isBone) this.b[o.name] = o; if (o.isMesh) { o.frustumCulled = false; o.material = o.name.includes('led') ? led : mat; } });
    rig.updateMatrixWorld(true); this.j = []; const wq = b => { const r = new THREE.Quaternion(); for (let o = b; o && o !== rig.parent; o = o.parent) r.premultiply(o.quaternion); return r; };
    for (const f of F) { const I = info.fingers[f], ax = new THREE.Vector3(...I.ax), ab = new THREE.Vector3(...I.ab); for (let k = 1; k < 4; k++) { const b = this.b[f + k], w = wq(b).invert(); this.j.push({ b, q0: b.quaternion.clone(), ax: ax.clone().applyQuaternion(w), ab: ab.clone().applyQuaternion(w), f, k }); } }
    const fa = this.b.forearm; this.fa = { b: fa, q0: fa.quaternion.clone(), w: wq(fa), wi: wq(fa).invert() };
    this.pose = {}; for (const f of F) this.pose[f] = new Float64Array(4);
  }
  // blend a -> b by t, opening the fingers by `open` in the middle of the move so the hand never drags through what it grabs
  fingers(a, b, t, open = 0) { const o = POSES.open; for (const f of F) { const p = this.pose[f], A = a[f], B = b[f], O = o[f]; for (let i = 0; i < 4; i++) { const x = A[i] + (B[i] - A[i]) * t; p[i] = x + (O[i] - x) * open; } } }
  apply(trigger = 0) {
    for (const j of this.j) { const p = this.pose[j.f]; let a = j.k === 1 ? p[0] : p[j.k]; if (trigger && j.f === 'index') a += trigger * (j.k === 1 ? 3 : 7); q.setFromAxisAngle(j.ax, a * D); if (j.k === 1) q.premultiply(q2.setFromAxisAngle(j.ab, p[1] * D)); j.b.quaternion.copy(j.q0).multiply(q); }
  }
  // swing the forearm towards an elbow given in the hand's parent space
  elbow(e, max = 1.25) {
    v.copy(e).sub(this.root.position).applyQuaternion(q.copy(this.root.quaternion).invert()); if (this.right) v.x = -v.x; v.normalize(); const a = Math.acos(Math.min(1, Math.max(-1, v.z)));
    q.setFromUnitVectors(Z, v); if (a > max) q.slerp(q2.identity(), 1 - max / a); const f = this.fa; f.b.quaternion.copy(f.q0).multiply(q2.copy(f.wi).multiply(q).multiply(f.w));
  }
}
