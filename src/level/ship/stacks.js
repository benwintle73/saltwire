// Containers: one instanced set per zone and livery. Boxes within reach get the full model, the rest the light one.
import * as THREE from 'three';
import { mat4 } from '../build.js';
const HP = Math.PI / 2, NEAR = 7;
export function createStacks({ M, C, groups, rand, skins }) {
  const zones = {}, grid = new Map(), last = new THREE.Vector3(1e9, 0, 0), ones = new THREE.Color();
  const push = (zone, k, m, b) => ((zones[zone] ||= { list: Array.from({ length: skins }, () => []) }).list[k].push({ m, b, c: new THREE.Color().setScalar(Math.sqrt(.82 + rand() * .3)) }));
  const pick = (x, z, l) => { const key = (dx, dl) => `${Math.round((x + dx) / 1.3)}|${Math.round(z)}|${l + dl}`; let k, n = 0; do k = Math.floor(rand() * skins); while (++n < 12 && [grid.get(key(-2.6, 0)), grid.get(key(0, -1)), grid.get(key(-2.6, 1))].includes(k)); grid.set(key(0, 0), k); return k; };
  const inst = (geo, mat, n, name, zone) => { const o = new THREE.InstancedMesh(geo, mat, n); o.name = name; o.castShadow = o.receiveShadow = true; o.matrixAutoUpdate = false; o.frustumCulled = false; o.setColorAt(0, ones); groups[zone].add(o); return o; };
  return {
    add(b, zone) { push(zone, pick(b.x, b.z, b.level), mat4(b.x, b.y - b.hy, b.z, (b.axis === 'x' ? HP : 0) + (rand() < .5 ? Math.PI : 0)), b); },
    addFar(x, y, z, zone) { push(zone, pick(x, z, Math.round(y / 2.6) + 40), mat4(x, y, z, rand() < .5 ? 0 : Math.PI), null); },
    build() { // steel fittings and rubber of the near model are shared by all liveries
      for (const zone in zones) { const Z = zones[zone], n = Z.list.reduce((a, l) => a + l.length, 0), near = Z.list.some(l => l.some(e => e.b)); Z.n = near ? Z.list.map((l, k) => l.length ? inst(C.c40.cont, M.cont[k], l.length, `${zone}_c40_${k}`, zone) : null) : []; Z.f = Z.list.map((l, k) => l.length ? inst(C.c40l.cont, M.cont[k], l.length, `${zone}_c40l_${k}`, zone) : null); if (near) { Z.s = inst(C.c40.steel, M.steel, n, `${zone}_c40_steel`, zone); Z.r = inst(C.c40.rubber, M.rubber, n, `${zone}_c40_rubber`, zone); }
        for (const o of [...Z.n, ...Z.f, Z.s, Z.r]) if (o) { o.count = 0; o.computeBoundingSphere(); } }
      this.sort(1e6, 0, true);
    },
    sort(x, z, all) { // all: light models everywhere, used for shadow bakes before play starts
      for (const zone in zones) { const Z = zones[zone]; if (!all && !groups[zone].visible) continue; let s = 0;
        Z.list.forEach((l, k) => { let a = 0, f = 0; for (const e of l) { const b = e.b, near = b && !all && Math.hypot(Math.max(0, Math.abs(x - b.x) - b.hx), Math.max(0, Math.abs(z - b.z) - b.hz)) < NEAR; if (near) { Z.n[k].setMatrixAt(a, e.m); Z.n[k].setColorAt(a++, e.c); Z.s.setMatrixAt(s, e.m); Z.s.setColorAt(s, e.c); Z.r.setMatrixAt(s, e.m); Z.r.setColorAt(s++, e.c); } else { Z.f[k].setMatrixAt(f, e.m); Z.f[k].setColorAt(f++, e.c); } }
          for (const [o, n] of [[Z.n[k], a], [Z.f[k], f]]) if (o) { o.count = n; o.visible = n > 0; o.instanceMatrix.needsUpdate = o.instanceColor.needsUpdate = true; } });
        for (const o of [Z.s, Z.r]) if (o) { o.count = s; o.visible = s > 0; o.instanceMatrix.needsUpdate = o.instanceColor.needsUpdate = true; } }
    },
    update(p) { if (Math.abs(p.x - last.x) + Math.abs(p.z - last.z) > .8) { last.copy(p); this.sort(p.x, p.z); } },
  };
}
