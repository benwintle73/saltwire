// Geometry plumbing: static merger (material x zone chunks) and instanced sets.
import * as THREE from 'three';
const v = new THREE.Vector3(), n3 = new THREE.Matrix3();
export const mat4 = (x, y, z, yaw = 0, sx = 1, sy = 1, sz = 1) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), new THREE.Vector3(sx, sy, sz));
// west of the old wall: the rail yard, split so that parts behind walls can be skipped
const railZone = (x, z) => x < -52.4 && z < -26.5 ? 'yardSub' : z > 1.5 ? 'yardRS' : 'yardRN';
export const zoneOf = (x, z) => x < -30.62 && z > -49 && z < 40 ? railZone(x, z) : z < -52 ? 'ship' : z < -28 ? (x < 0 ? 'quayW' : 'quayE') : z < 4 ? (x > 14.5 ? 'ware' : 'plaza') : z < 20 ? 'canyonN' : z < 36.4 ? 'canyonS' : 'gate';

export class Merger {
  constructor() { this.sets = new Map(); }
  // geo: indexed, attributes position f32, normal i8x4n, uv f32, color u8x4n. zone: string, or null to split triangles by position
  // tint: sqrt(linear rgb) multiplied into the vertex colours
  add(geo, mat, m, zone = null, tint = null) {
    const P = geo.attributes.position, idx = geo.index.array, N = P.count, pos = new Float32Array(N * 3), src = geo.attributes.normal, nor = new Int8Array(N * 4); n3.getNormalMatrix(m);
    for (let i = 0; i < N; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m); pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z; v.fromBufferAttribute(src, i).applyMatrix3(n3).normalize(); nor[i * 4] = v.x * 127; nor[i * 4 + 1] = v.y * 127; nor[i * 4 + 2] = v.z * 127; }
    let col = geo.attributes.color.array; if (tint) { col = col.slice(); for (let i = 0; i < col.length; i++) if ((i & 3) < 3) col[i] *= tint[i & 3]; }
    const put = (z, ix) => { const k = z + '|' + mat; let s = this.sets.get(k); if (!s) this.sets.set(k, s = { zone: z, mat, parts: [] }); s.parts.push({ pos, nor, uv: geo.attributes.uv.array, col, ix }); };
    if (zone) return put(zone, idx);
    const bins = {}; for (let i = 0; i < idx.length; i += 3) { const a = idx[i], b = idx[i + 1], c = idx[i + 2]; (bins[zoneOf((pos[a * 3] + pos[b * 3] + pos[c * 3]) / 3, (pos[a * 3 + 2] + pos[b * 3 + 2] + pos[c * 3 + 2]) / 3)] ||= []).push(a, b, c); }
    for (const z in bins) put(z, bins[z]);
  }
  build(resolve, group) {
    for (const { zone, mat, parts } of this.sets.values()) {
      const maps = parts.map(p => { const m = new Int32Array(p.pos.length / 3).fill(-1); let c = 0; for (const i of p.ix) if (m[i] < 0) m[i] = c++; return { m, c }; }); // compact split parts
      const nv = maps.reduce((a, p) => a + p.c, 0), ni = parts.reduce((a, p) => a + p.ix.length, 0), pos = new Float32Array(nv * 3), nor = new Int8Array(nv * 4), uv = new Float32Array(nv * 2), col = new Uint8Array(nv * 4), ix = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni); let o = 0, q = 0;
      parts.forEach((p, k) => { const { m, c } = maps[k]; for (let i = 0; i < m.length; i++) if (m[i] >= 0) { const d = o + m[i]; for (let j = 0; j < 3; j++) { pos[d * 3 + j] = p.pos[i * 3 + j]; nor[d * 4 + j] = p.nor[i * 4 + j]; } uv[d * 2] = p.uv[i * 2]; uv[d * 2 + 1] = p.uv[i * 2 + 1]; for (let j = 0; j < 4; j++) col[d * 4 + j] = p.col[i * 4 + j]; } for (const i of p.ix) ix[q++] = o + m[i]; o += c; });
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setAttribute('color', new THREE.BufferAttribute(col, 4, true)); g.setIndex(new THREE.BufferAttribute(ix, 1)); g.computeBoundingSphere(); g.computeBoundingBox();
      group.add(finish(new THREE.Mesh(g, resolve(mat)), `${zone}_${mat}`, zone, mat));
    }
    this.sets.clear();
  }
}
const NOCAST = new Set(['decal', 'glass', 'sign', 'lamp', 'blink', 'razor', 'onlamp', 'onsign', 'offlamp', 'fence', 'arc']);
export function finish(o, name, zone, mat) { o.name = name; o.castShadow = !NOCAST.has(mat) && !String(zone).startsWith('back'); o.receiveShadow = !['sign', 'lamp', 'blink', 'onlamp', 'onsign', 'offlamp'].includes(mat); if (mat === 'decal') o.renderOrder = 1; if (mat === 'glass' || mat === 'fence') o.renderOrder = 2; o.updateMatrix(); o.matrixAutoUpdate = false; return o; }
export function instanced(geo, material, list, name, zone, mat, tint = false) { // list: [{m: Matrix4, c?: Color}]
  const o = new THREE.InstancedMesh(geo, material, list.length); list.forEach((e, i) => { o.setMatrixAt(i, e.m); if (tint) o.setColorAt(i, e.c); }); o.computeBoundingSphere(); return finish(o, name, zone, mat);
}
