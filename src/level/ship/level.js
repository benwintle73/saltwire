// STAND-IN: plain blocks. The ship art agent replaces this file.
import * as THREE from 'three';
export async function createLevel(G) {
  const group = new THREE.Group(); group.name = 'level'; const L = G.layout, mats = {}, M = k => mats[k] ||= new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL([...k].reduce((a, c) => a + c.charCodeAt(0) * 7, 0) % 360 / 360, .35, .42), roughness: .7, metalness: .1, transparent: /Glass/.test(k), opacity: /Glass/.test(k) ? .2 : 1 }), add = b => { const m = new THREE.Mesh(new THREE.BoxGeometry(b.hx * 2, b.hy * 2, b.hz * 2), M(b.kind)); m.position.set(b.x, b.y, b.z); m.rotation.y = b.yaw || 0; m.castShadow = m.receiveShadow = true; group.add(m); return m; };
  L.boxes.forEach(add); const D = Object.values(L.doors).map(d => [d, add(d)]); const ground = new THREE.Mesh(new THREE.PlaneGeometry(28, 249).rotateX(-Math.PI / 2).translate(0, 0, -62), new THREE.MeshStandardMaterial({ color: 0x3a4246, roughness: .6 })); ground.name = 'ground'; group.add(ground); G.scene.add(group); group.updateMatrixWorld(true);
  return { group, ground, materials: {}, update() { for (const [d, m] of D) m.position.y = d.y + (d.open || 0) * 2.3; } };
}
