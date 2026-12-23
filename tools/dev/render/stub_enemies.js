import * as THREE from 'three';
// STUB — enemies agent replaces this file.
export async function createEnemies(G) {
  const list = [], S = new THREE.Sphere(), R = new THREE.Ray(), v = new THREE.Vector3();
  return { list, spawn(o) { const mesh = new THREE.Mesh(new THREE.CapsuleGeometry(.3, 1.2), new THREE.MeshStandardMaterial({ color: 0x445544 })); mesh.castShadow = true; mesh.position.set(o.pos[0], .9, o.pos[2]); G.scene.add(mesh); const e = { ...o, mesh, hp: 100, alive: true, pos: new THREE.Vector3(...o.pos), alert() { }, damage(d) { this.hp -= d; if (this.hp <= 0 && this.alive) { this.alive = false; G.scene.remove(mesh); G.events.emit('enemy:death', { enemy: this, pos: this.pos }); return true; } return false; } }; list.push(e); return e; },
    clear() { for (const e of list) G.scene.remove(e.mesh); list.length = 0; }, raycast(o, d, max) { let best = null; R.set(o, d); for (const e of list) if (e.alive) for (const [y, r, part] of [[1.62, .16, 'head'], [1.1, .3, 'torso'], [.5, .28, 'limb']]) { S.center.set(e.pos.x, y, e.pos.z); S.radius = r; if (R.intersectSphere(S, v)) { const dist = v.distanceTo(o); if (dist < max && (!best || dist < best.dist)) best = { enemy: e, part, dist, point: v.clone(), normal: v.clone().sub(S.center).normalize() }; } } return best; }, update() { } };
}
