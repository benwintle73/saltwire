// Offline GI: one-and-a-half bounce irradiance probes + sky visibility + per-cell visible light lists. Run: node tools/dev/render/bake_gi.mjs 1   (or 2; no argument = both)
// Re-run whenever boxes, lights, doors or lightdefs.js change (the game falls back to a flat ambient if the hash differs). Needs nothing but the layout, so scenery can change freely.
// Probe = rgb bounce, sky seen, direction, and one spare number: outdoors how much of the bright side of the sky it sees, in the engine room and on the bridge the bounce of the lamps that change (engine lamps, sun).
import fs from 'fs'; import { fileURLToPath } from 'url'; import { execFileSync } from 'child_process'; import { buildLights, atten, gridsOf, groupsOf, lightHash, giFile, KEY } from '../../../src/render/lightdefs.js';
const id_ = +process.argv[2]; if (!id_) { for (const n of ['1', '2']) execFileSync(process.execPath, [fileURLToPath(import.meta.url), n], { stdio: 'inherit' }); process.exit(); }
const { layout } = await import(id_ === 2 ? '../../../src/level/ship/layout.js' : '../../../src/level/layout.js'), { GI, GRID } = gridsOf(layout), groups = groupsOf(layout);
const B = layout.boxes.filter(b => !b.see).map(b => ({ x: b.x, y: b.y, z: b.z, hx: b.hx, hy: b.hy, hz: b.hz, c: Math.cos(b.yaw), s: Math.sin(b.yaw), kind: b.kind, r: Math.hypot(b.hx, b.hz) }));
if (id_ === 1) B.push({ x: 4, y: 0, z: -63, hx: 45, hy: 5, hz: 10, c: 1, s: 0, kind: 'ship', r: 46 });
for (const d of Object.values(layout.doors || {})) if (/lift/i.test(d.kind)) B.push({ x: d.x, y: d.y, z: d.z, hx: d.hx, hy: d.hy, hz: d.hz, c: 1, s: 0, kind: d.kind, r: Math.hypot(d.hx, d.hz) }); // lift doors shut, so both cabs of a pair match
const ALB = { container40: [.24, .13, .09], container20: [.10, .17, .2], openWall: [.3, .2, .13], openRoof: [.3, .2, .13], warehouse: [.2, .22, .23], wall: [.24, .24, .23], hutWall: [.24, .26, .26], hutRoof: [.2, .2, .2], ship: [.1, .1, .12], shed: [.2, .2, .2], boxcar: [.2, .12, .08], superFront: [.5, .52, .54], liftWall: [.36, .38, .4], liftDoor: [.36, .38, .4], liftRoof: [.36, .38, .4], holdWall: [.2, .22, .23], holdRoof: [.2, .22, .23], bulkhead: [.24, .22, .18], engineWall: [.26, .24, .2], engineRoof: [.2, .18, .16], mainEngine: [.2, .22, .2], crewWall: [.55, .52, .46], crewRoof: [.6, .58, .54], bridgeWall: [.3, .32, .34], bridgeRoof: [.26, .28, .3] }, DEF = [.2, .18, .15], GR = { hold: [.14, .14, .14], engine: [.15, .14, .12], crew: [.3, .28, .25], bridge: [.14, .15, .17] }, ground = z => GR[layout.zones.find(q => z >= q.z0 && z < q.z1)?.id] || [.1, .1, .1];
// 2 m xz acceleration grid
const b0 = layout.bounds, C = 2, OX = -Math.floor((b0.x0 - 50) / C), OZ = -Math.floor((b0.z0 - 60) / C), GX = Math.ceil((b0.x1 + 50) / C) + OX, GZ = Math.ceil((b0.z1 + 50) / C) + OZ, cells = Array.from({ length: GX * GZ }, () => []); const cx = v => Math.floor(v / C) + OX, cz = v => Math.floor(v / C) + OZ;
B.forEach((b, i) => { for (let a = cx(b.x - b.r); a <= cx(b.x + b.r); a++) for (let k = cz(b.z - b.r); k <= cz(b.z + b.r); k++) if (a >= 0 && k >= 0 && a < GX && k < GZ) cells[a + k * GX].push(i); });
const stamp = new Int32Array(B.length); let tick = 0; const H = { t: 0, n: [0, 0, 0], b: null };
function ray(ox, oy, oz, dx, dy, dz, max, any) {
  tick++; let best = max, bb = null, nx = 0, ny = 0, nz = 0; if (dy < 0 && !any) { const t = -oy / dy; if (t < best && t > 1e-4) { best = t; bb = 'g'; ny = 1; } }
  let i = cx(ox), k = cz(oz); const sx = dx > 0 ? 1 : -1, sz = dz > 0 ? 1 : -1, ix = 1 / (Math.abs(dx) < 1e-9 ? 1e-9 : dx), iz = 1 / (Math.abs(dz) < 1e-9 ? 1e-9 : dz), iy = 1 / (Math.abs(dy) < 1e-9 ? 1e-9 : dy);
  let tx = ((i - OX + (dx > 0)) * C - ox) * ix, tz = ((k - OZ + (dz > 0)) * C - oz) * iz, tc = 0; const ex = Math.abs(ix) * C, ez = Math.abs(iz) * C;
  while (tc <= best) {
    if (i >= 0 && k >= 0 && i < GX && k < GZ) for (const q of cells[i + k * GX]) {
      if (stamp[q] === tick) continue; stamp[q] = tick; const b = B[q], px = ox - b.x, pz = oz - b.z, lx = px * b.c - pz * b.s, lz = px * b.s + pz * b.c, ax = dx * b.c - dz * b.s, az = dx * b.s + dz * b.c, jx = 1 / (ax || 1e-9), jz = 1 / (az || 1e-9);
      const mx = -lx * jx, wx = b.hx * Math.abs(jx), mz = -lz * jz, wz = b.hz * Math.abs(jz), my = (b.y - oy) * iy, wy = b.hy * Math.abs(iy), n = Math.max(mx - wx, my - wy, mz - wz), f = Math.min(mx + wx, my + wy, mz + wz);
      if (n > f || n < 1e-4 || n >= best) continue; if (any) return true; best = n; bb = b; if (n === my - wy) { nx = nz = 0; ny = -Math.sign(dy); } else if (n === mx - wx) { const s = -Math.sign(ax); nx = s * b.c; nz = -s * b.s; ny = 0; } else { const s = -Math.sign(az); nx = s * b.s; nz = s * b.c; ny = 0; }
    }
    if ((i < 0 && sx < 0) || (i >= GX && sx > 0) || (k < 0 && sz < 0) || (k >= GZ && sz > 0)) break;
    if (tx < tz) { tc = tx; i += sx; tx += ex; } else { tc = tz; k += sz; tz += ez; }
  }
  if (any) return false; if (!bb) return null; H.t = best; H.b = bb; H.n[0] = nx; H.n[1] = ny; H.n[2] = nz; return H;
}
const seen = (x, y, z, l, off = .35) => { let dx = l.p[0] - x, dy = l.p[1] - y, dz = l.p[2] - z; const d = Math.hypot(dx, dy, dz); return !ray(x, y, z, dx / d, dy / d, dz / d, d - off, true); };
const inside = (x, y, z, m = .03) => B.some(b => { const px = x - b.x, pz = z - b.z; return Math.abs(px * b.c - pz * b.s) < b.hx + m && Math.abs(px * b.s + pz * b.c) < b.hz + m && Math.abs(y - b.y) < b.hy + m; });
const L = buildLights(layout), LB = L.filter(l => l.type !== 'beacon' && !l.emerg), sw = l => l.eng || l.type === 'sun', [NX, NY, NZ] = GI.n, N = NX * NY * NZ, t0 = Date.now();
const gz = z => { const q = layout.zones.find(q => z >= q.z0 && z < q.z1); return q ? groups.findIndex(g => g.zones.includes(q.id)) : -1; }, sunny = z => { const q = layout.zones.find(q => z >= q.z0 && z < q.z1); return !q || !q.indoor; };
const direct = (x, y, z, n, out) => { const g = gz(z); for (const l of LB) { if (g >= 0 && l.group !== g) continue; const a = atten(l, x, y, z); if (a < .02) continue; let dx = l.p[0] - x, dy = l.p[1] - y, dz = l.p[2] - z; const d = Math.hypot(dx, dy, dz), nl = (dx * n[0] + dy * n[1] + dz * n[2]) / d; if (nl <= 0) continue; if (!seen(x + n[0] * .02, y + n[1] * .02, z + n[2] * .02, l)) continue; const e = a * nl * (l.flicker ? .75 : l.power ? .5 : 1); if (sw(l)) { out[3] += e; continue; } for (let c = 0; c < 3; c++) out[c] += e * l.color[c]; } };
const key = KEY[id_], keys = []; for (let i = 0; i < 24; i++) { const u = (i + .5) / 24, v = (i * .618034) % 1, a = key.az + (u * 2 - 1) * key.wide, e = .02 + v * (key.el + key.high); keys.push([Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)]); }
const RAYS = 144, dirs = []; for (let i = 0; i < RAYS; i++) { const y = 1 - 2 * (i + .5) / RAYS, r = Math.sqrt(1 - y * y), a = i * 2.399963; dirs.push([Math.cos(a) * r, y, Math.sin(a) * r]); }
let A = new Float32Array(N * 4), V = new Float32Array(N * 3), S = new Float32Array(N), pS = null, prev = null; const valid = new Uint8Array(N), id = (i, j, k) => i + NX * (k + NZ * j);
const sample = (x, y, z, n, out) => { const i = Math.round((x + n[0] * .6 - GI.o[0]) / GI.s[0]), j = Math.round((y + n[1] * .6 - GI.o[1]) / GI.s[1]), k = Math.round((z + n[2] * .6 - GI.o[2]) / GI.s[2]), q = id(Math.min(NX - 1, Math.max(0, i)), Math.min(NY - 1, Math.max(0, j)), Math.min(NZ - 1, Math.max(0, k))); if (valid[q]) { for (let c = 0; c < 3; c++) out[c] += prev[q * 4 + c]; if (!sunny(z)) out[3] += pS[q]; } };
for (let pass = 0; pass < 2; pass++) {
  const a = new Float32Array(N * 4), v = new Float32Array(N * 3), s4 = new Float32Array(N);
  for (let j = 0; j < NY; j++) for (let k = 0; k < NZ; k++) for (let i = 0; i < NX; i++) {
    const x = GI.o[0] + i * GI.s[0], y = GI.o[1] + j * GI.s[1], z = GI.o[2] + k * GI.s[2], q = id(i, j, k); if (inside(x, y, z)) continue; valid[q] = 1; let sky = 0; const E = [0, 0, 0], D = [0, 0, 0]; let es = 0;
    for (const d of dirs) {
      const h = ray(x, y, z, d[0], d[1], d[2], 60, false); if (!h) { if (d[1] > 0) sky++; continue; }
      const px = x + d[0] * h.t, py = y + d[1] * h.t, pz = z + d[2] * h.t, n = [...H.n], e = [0, 0, 0, 0], al = h.b === 'g' ? ground(pz) : ALB[h.b.kind] || DEF; direct(px, py, pz, n, e); if (pass) sample(px, py, pz, n, e);
      es += e[3] * al[0] / Math.PI; let lum = 0; for (let c = 0; c < 3; c++) { const r = e[c] * al[c] / Math.PI; E[c] += r; lum += r / 3; } for (let c = 0; c < 3; c++) D[c] += lum * d[c];
    }
    if (sunny(z)) { if (pass) for (const d of keys) s4[q] += ray(x, y, z, d[0], d[1], d[2], 90, true) ? 0 : 1 / keys.length; } else s4[q] = Math.PI * es / RAYS; let lm = 0; for (let c = 0; c < 3; c++) { a[q * 4 + c] = Math.PI * E[c] / RAYS; lm += a[q * 4 + c] / 3; } a[q * 4 + 3] = sky / (RAYS / 2); for (let c = 0; c < 3; c++) v[q * 3 + c] = lm > 1e-5 ? 2 * Math.PI * D[c] / RAYS / lm : 0;
  }
  A = prev = a; V = v; S = pS = s4; console.log('pass', pass, ((Date.now() - t0) / 1000).toFixed(1) + 's');
}
// fill probes buried in boxes from valid neighbours so filtering never pulls in black
for (let it = 0; it < 4; it++) { const nv = valid.slice(); for (let j = 0; j < NY; j++) for (let k = 0; k < NZ; k++) for (let i = 0; i < NX; i++) { const q = id(i, j, k); if (valid[q]) continue; let w = 0; const s = new Float32Array(8); for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) for (let a = -1; a <= 1; a++) { const I = i + a, J = j + b, K = k + c; if (I < 0 || J < 0 || K < 0 || I >= NX || J >= NY || K >= NZ) continue; const r = id(I, J, K); if (!valid[r]) continue; const g = 1 / (a * a + b * b + c * c); w += g; for (let m = 0; m < 4; m++) s[m] += A[r * 4 + m] * g; for (let m = 0; m < 3; m++) s[4 + m] += V[r * 3 + m] * g; s[7] += S[r] * g; } if (w) { nv[q] = 1; for (let m = 0; m < 4; m++) A[q * 4 + m] = s[m] / w; for (let m = 0; m < 3; m++) V[q * 3 + m] = s[4 + m] / w; S[q] = s[7] / w; } } valid.set(nv); }
// lift cabs: one flat value per height inside, the same for both cabs of a pair, so the ride cannot be seen
for (const l of Object.values(layout.lifts || {})) { const at = [l.z, l.z + l.dz]; for (let j = 0; j < NY; j++) { const s = new Float32Array(4); let w = 0; const each = (R, f) => at.forEach(z0 => { for (let k = 0; k < NZ; k++) for (let i = 0; i < NX; i++) { const dx = Math.abs(GI.o[0] + i * GI.s[0] - l.x), dz = Math.abs(GI.o[2] + k * GI.s[2] - z0); if (dx < R && dz < R + .3) f(id(i, j, k)); } }); each(1.3, q => { for (let m = 0; m < 4; m++) s[m] += A[q * 4 + m]; w++; }); if (GI.o[1] + j * GI.s[1] < 3.2) each(2.1, q => { for (let m = 0; m < 3; m++) { A[q * 4 + m] = s[m] / w; V[q * 3 + m] = 0; } A[q * 4 + 3] = 0; S[q] = 0; }); } }
// light lists: which lights can reach a 2 m cell at all (sampled visibility at several heights)
const { w: GW, h: GH, cell, k: KT } = GRID, list = new Uint8Array(GW * GH * KT * 4).fill(255); let mx = 0, tot = 0;
for (let k = 0; k < GH; k++) for (let i = 0; i < GW; i++) {
  const c = [], cg = gz(GRID.o[1] + (k + .5) * cell); L.forEach((l, li) => { if (cg >= 0 && l.group !== cg) return; let e = 0; for (const y of [.15, 1.2, 2.4, 4.4, 7, 9.5]) for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) { const x = GRID.o[0] + (i + a / 2) * cell, z = GRID.o[1] + (k + b / 2) * cell; let v = l.type === 'beacon' ? (Math.hypot(x - l.p[0], y - l.p[1], z - l.p[2]) < l.range ? l.I / (30 + (x - l.p[0]) ** 2 + (z - l.p[2]) ** 2) * .5 : 0) : atten(l, x, y, z); if (v < .035) continue; if (inside(x, y, z, 0) || seen(x, y, z, l, .5)) e = Math.max(e, v * (y > 5 ? .4 : 1)); } if (e > 0) c.push([e, li]); });
  c.sort((a, b) => b[0] - a[0]); mx = Math.max(mx, c.length); tot += Math.min(c.length, 8); c.slice(0, KT * 4).forEach(([, li], n) => list[(k * GW * KT + i * KT + (n >> 2)) * 4 + (n & 3)] = li);
}
console.log('lights per cell: max', mx, 'mean', (tot / GW / GH).toFixed(2));
const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer), half = v => { f32[0] = v; const x = u32[0], s = x >> 16 & 0x8000, e = (x >> 23 & 255) - 112, m = x & 0x7fffff; return e <= 0 ? s : e > 30 ? s | 0x7bff : s | e << 10 | m >> 13; };
const tex = new Uint16Array(N * 8); for (let q = 0; q < N; q++) { for (let m = 0; m < 4; m++) tex[q * 4 + m] = half(A[q * 4 + m]); for (let m = 0; m < 3; m++) tex[(N + q) * 4 + m] = half(Math.max(-1.6, Math.min(1.6, V[q * 3 + m]))); tex[(N + q) * 4 + 3] = half(S[q]); }
const head = new Uint32Array([lightHash(layout), tex.byteLength, list.byteLength, 0]); fs.writeFileSync(new URL('../../../assets/' + giFile(layout), import.meta.url), Buffer.concat([Buffer.from(head.buffer), Buffer.from(tex.buffer), Buffer.from(list.buffer)])); console.log('done', ((Date.now() - t0) / 1000).toFixed(1) + 's');
