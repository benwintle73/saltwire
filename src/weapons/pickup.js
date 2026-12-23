// SHIP LEVEL: `const rifle = await createRifleProp(G)` gives the Longshore 9 as one light mesh (about 11k triangles, 1.22 m long). Origin at the grip, muzzle along -z, up +y; add it to your crate and pose it. It hides itself once the player owns the gun and comes back on a restart.
import * as THREE from 'three'; import { loadMarksman } from './assets.js';
export async function createRifleProp(G) {
  const { nodes, T: [map, orm, normalMap] } = await loadMarksman(G), m = nodes.ls_world;
  m.material = new THREE.MeshStandardMaterial({ name: 'weapon_ls_world', map, aoMap: orm, roughnessMap: orm, metalnessMap: orm, normalMap, roughness: 1, metalness: 1, color: new THREE.Color(1.15, 1.13, 1.12) }); m.material.normalScale.set(1, -1); m.material.userData.noWet = true;
  m.castShadow = m.receiveShadow = true; m.removeFromParent(); m.position.set(0, 0, 0); const g = new THREE.Group(); g.name = 'riflePickup'; g.add(m); G.riflePickup = g; // fx.js puts the glint on it
  G.events.on('weapon:own', e => { if (e.id === 'marksman') g.visible = !e.own; }); return g;
}
