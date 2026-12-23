import * as THREE from 'three';
// Per-frame culling and detail for the instanced container yard. The level ships one InstancedMesh per skin; three.js can only cull those as a whole.
// Near containers keep the full model, far ones use the level's own light model, the ones behind or beside the view are skipped.
const NEAR = 17, NEAR_STEEL = 26, R = 6.6;
export function createYardLod(group) {
  const by = {}; group.traverse(o => { if (o.isMesh) by[o.name] = o; });
  const sets = [], light = [], fr = new THREE.Frustum(), m4 = new THREE.Matrix4(), s = new THREE.Sphere(new THREE.Vector3(), R), P = fr.planes;
  for (const name in by) {
    const m = /^yard_c(20|40)_(\w+)$/.exec(name), o = by[name]; if (!m || !o.isInstancedMesh) continue;
    const n = o.count, src = o.instanceMatrix.array.slice(), col = o.instanceColor?.array.slice(), cen = new Float32Array(n * 3), c = new THREE.Vector3(), L = m[1] === '40' && by['backdrop_c40l_' + m[2]]; o.geometry.computeBoundingSphere();
    for (let i = 0; i < n; i++) { c.copy(o.geometry.boundingSphere.center).applyMatrix4(m4.fromArray(src, i * 16)); c.toArray(cen, i * 3); }
    let far = null; if (L) { far = new THREE.InstancedMesh(L.geometry, o.material, n); if (col) far.instanceColor = new THREE.InstancedBufferAttribute(col.slice(), 3); far.name = name + '_far'; far.castShadow = false; far.receiveShadow = true; far.frustumCulled = false; far.count = 0; o.parent.add(far); light.push(far); far.instanceMatrix.setUsage(THREE.DynamicDrawUsage); }
    sets.push({ o, far, n, src, col, cen, near: far ? NEAR : NEAR_STEEL, drop: !far && m[2] === 'steel' || m[2] === 'rubber' });
  }
  const put = (mesh, k, S, i) => { const a = mesh.instanceMatrix.array, b = S.src; for (let j = 0; j < 16; j++) a[k * 16 + j] = b[i * 16 + j]; if (S.col) { const d = mesh.instanceColor.array; d[k * 3] = S.col[i * 3]; d[k * 3 + 1] = S.col[i * 3 + 1]; d[k * 3 + 2] = S.col[i * 3 + 2]; } };
  const flag = mesh => { mesh.instanceMatrix.needsUpdate = true; if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true; };
  return {
    // everything at full detail: shadow bakes, environment capture
    full() { for (const S of sets) { for (let i = 0; i < S.n; i++) put(S.o, i, S, i); S.o.count = S.n; S.o.frustumCulled = true; flag(S.o); if (S.far) S.far.count = 0; } },
    // side planes only (0, 1), so the same list also serves the mirror, which looks from below with the same left and right edges
    update(cam) {
      fr.setFromProjectionMatrix(m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const e = cam.matrixWorld.elements;
      for (const S of sets) { let a = 0, b = 0; S.o.frustumCulled = false;
        for (let i = 0; i < S.n; i++) { s.center.set(S.cen[i * 3], S.cen[i * 3 + 1], S.cen[i * 3 + 2]); const dx = s.center.x - e[12], dz = s.center.z - e[14], d = Math.hypot(dx, dz);
          if (d > R && (P[0].distanceToPoint(s.center) < -R || P[1].distanceToPoint(s.center) < -R)) continue;
          if (d < S.near || !(S.far || S.drop)) put(S.o, a++, S, i); else if (S.far) put(S.far, b++, S, i); }
        S.o.count = a; flag(S.o); if (S.far) { S.far.count = b; flag(S.far); } }
    },
  };
}
