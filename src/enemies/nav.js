// 0.5 m nav grid baked from the layout boxes, resumable A* with string pulling, a rolling "what can the player see" field,
// and an allocation-free line of sight test.
const S = .5, SQ = Math.SQRT2;
export class Nav {
  constructor(G) {
    this.G = G; const b = G.layout.bounds; this.x0 = b.x0; this.z0 = Math.ceil(b.z0 / S) * S; this.w = Math.ceil((b.x1 - b.x0) / S); this.h = Math.ceil((b.z1 - this.z0) / S); const n = this.n = this.w * this.h;
    this.walk = new Uint8Array(n); this.clear = new Float32Array(n); this.seen = new Uint8Array(n); this.occ = new Uint8Array(n);
    const R = .40; for (let k = 0; k < this.h; k++) for (let i = 0; i < this.w; i++) { const x = this.cx(i), z = this.cz(k); let c = 9; for (const q of G.physics.boxes) { if (q.y - q.hy > 1.95 || q.y + q.hy < .3) continue; const d = this.dist(q, x, z); if (d < c) c = d; } c = Math.min(c, x - b.x0, b.x1 - x, z - b.z0, b.z1 - z); this.clear[k * this.w + i] = c; this.walk[k * this.w + i] = c >= R ? 1 : 0; }
    // keep only what is connected to the player's start (or to a seed on another deck). big: the same map for the Breakwater, who needs .62 m either side
    const seeds = [[G.layout.start.p[0], G.layout.start.p[2]], ...(G.layout.navSeeds || [])];
    const flood = W => { const st = seeds.map(p => this.near(p[0], p[1], W)).filter(c => c >= 0), ok = new Uint8Array(n); for (const s of st) ok[s] = 1; while (st.length) { const c = st.pop(); for (const d of [1, -1, this.w, -this.w]) { const m = c + d; if (m >= 0 && m < n && W[m] && !ok[m] && Math.abs(m % this.w - c % this.w) < 2) { ok[m] = 1; st.push(m); } } } return ok; };
    this.walkB = G.layout.id === 2 ? flood(this.walk.map((v, i) => this.clear[i] >= .62 ? 1 : 0)) : null; this.walk = flood(this.walk); this.region = new Int16Array(n); this.stack = new Int32Array(n);
    // doors: baked open, shut again while physics says they are solid. A region number per cell tells at once whether two places are joined.
    this.doors = Object.values(G.layout.doors || {}).map(d => { const cells = []; for (let k = 0; k < this.h; k++) for (let i = 0; i < this.w; i++) { const c = k * this.w + i; if (this.walk[c] && Math.abs(this.cx(i) - d.x) < d.hx + .3 && Math.abs(this.cz(k) - d.z) < d.hz + .45) cells.push([c, this.walkB?.[c] || 0]); } return { d, cells, shut: false }; }); this.label();
    this.g = new Float32Array(n); this.f = new Float32Array(n); this.from = new Int32Array(n); this.stamp = new Uint32Array(n); this.done = new Uint32Array(n); this.id = 0; this.heap = new Int32Array(n * 2); this.hn = 0; this.queue = []; this.job = null; this.raw = new Int32Array(4096); this.vis = { i: 0, x: 0, z: 0, y: 1.6 };
  }
  cx(i) { return this.x0 + (i + .5) * S; } cz(k) { return this.z0 + (k + .5) * S; }
  dist(q, x, z) { const dx = x - q.x, dz = z - q.z, lx = Math.abs(dx * q.c - dz * q.s) - q.hx, lz = Math.abs(dx * q.s + dz * q.c) - q.hz; return lx > 0 || lz > 0 ? Math.hypot(Math.max(0, lx), Math.max(0, lz)) : Math.max(lx, lz); }
  cell(x, z) { const i = Math.floor((x - this.x0) / S), k = Math.floor((z - this.z0) / S); return i < 0 || k < 0 || i >= this.w || k >= this.h ? -1 : k * this.w + i; }
  ok(x, z, big) { const c = this.cell(x, z); return c >= 0 && (big && this.walkB ? this.walkB : this.walk)[c] === 1; }
  clearAt(x, z) { const c = this.cell(x, z); return c < 0 ? 0 : this.clear[c]; }
  label() { const { region: g, walk, w, n, stack: q } = this; g.fill(0); let id = 0; for (let s = 0; s < n; s++) { if (!walk[s] || g[s]) continue; g[s] = ++id; let h = 0; q[h++] = s; while (h) { const c = q[--h], x = c % w; if (x > 0 && walk[c - 1] && !g[c - 1]) { g[c - 1] = id; q[h++] = c - 1; } if (x < w - 1 && walk[c + 1] && !g[c + 1]) { g[c + 1] = id; q[h++] = c + 1; } if (c >= w && walk[c - w] && !g[c - w]) { g[c - w] = id; q[h++] = c - w; } if (c + w < n && walk[c + w] && !g[c + w]) { g[c + w] = id; q[h++] = c + w; } } } }
  gates() { let ch = false; for (const D of this.doors) if (!!D.d.solid !== D.shut) { D.shut = !!D.d.solid; ch = true; for (const [c, b] of D.cells) { this.walk[c] = D.shut ? 0 : 1; if (this.walkB) this.walkB[c] = D.shut ? 0 : b; } } if (ch) this.label(); }
  regionAt(x, z) { const c = this.near(x, z); return c < 0 ? 0 : this.region[c]; }
  near(x, z, W = this.walk) { const i0 = Math.floor((x - this.x0) / S), k0 = Math.floor((z - this.z0) / S); for (let r = 0; r < 8; r++) { let b = -1, bd = 1e9; for (let k = k0 - r; k <= k0 + r; k++) for (let i = i0 - r; i <= i0 + r; i++) { if (Math.max(Math.abs(i - i0), Math.abs(k - k0)) !== r || i < 0 || k < 0 || i >= this.w || k >= this.h || !W[k * this.w + i]) continue; const d = Math.hypot(this.cx(i) - x, this.cz(k) - z); if (d < bd) { bd = d; b = k * this.w + i; } } if (b >= 0) return b; } return -1; }
  // straight walkable line (used for string pulling and steering)
  line(ax, az, bx, bz, big) { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / .22); for (let i = 1; i < n; i++) { const t = i / n; if (!this.ok(ax + (bx - ax) * t, az + (bz - az) * t, big)) return false; } return true; }
  // req: {x0,z0,x1,z1, danger: cost for cells the player sees, cb(points Float32Array-like [x,z,...] | null)}
  request(r) { if (r.live) return r; r.live = true; r.dead = false; this.queue.push(r); return r; }
  update(budget) {
    if (this.doors.length) this.gates();
    while (budget > 0) {
      if (!this.job) { let r; while ((r = this.queue.shift()) && r.dead) r.live = false; if (!r) return; this.begin(r); }
      budget = this.run(budget);
    }
  }
  begin(r) { this.job = r; this.id++; this.hn = 0; const W = this.W = r.big && this.walkB ? this.walkB : this.walk; this.a = this.near(r.x0, r.z0, W); this.b = this.near(r.x1, r.z1, W); if (this.a < 0 || this.b < 0 || this.region[this.a] !== this.region[this.b]) { this.finish(false); return; } this.bi = this.b % this.w; this.bk = (this.b / this.w) | 0; this.g[this.a] = 0; this.f[this.a] = this.heur(this.a); this.stamp[this.a] = this.id; this.from[this.a] = -1; this.push(this.a); }
  heur(c) { const dx = Math.abs(c % this.w - this.bi), dz = Math.abs(((c / this.w) | 0) - this.bk); return (Math.max(dx, dz) + (SQ - 1) * Math.min(dx, dz)) * 1.001; }
  push(c) { const h = this.heap, f = this.f; let i = this.hn++; if (this.hn >= h.length) { this.hn--; return; } while (i > 0) { const p = (i - 1) >> 1; if (f[h[p]] <= f[c]) break; h[i] = h[p]; i = p; } h[i] = c; }
  pop() { const h = this.heap, f = this.f, r = h[0], c = h[--this.hn]; let i = 0; for (; ;) { let k = i * 2 + 1; if (k >= this.hn) break; if (k + 1 < this.hn && f[h[k + 1]] < f[h[k]]) k++; if (f[h[k]] >= f[c]) break; h[i] = h[k]; i = k; } h[i] = c; return r; }
  run(budget) {
    if (!this.job) return budget; const { w, W: walk, g, f, from, stamp, done, id, clear, seen, occ } = this, dg = this.job.danger || 0, end = this.b;
    while (this.hn > 0) {
      if (budget-- <= 0) return 0; const c = this.pop(); if (done[c] === id) continue; done[c] = id; if (c === end) { this.finish(true); return budget; }
      const ci = c % w; for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dz) continue; const ni = ci + dx, m = c + dx + dz * w; if (ni < 0 || ni >= w || m < 0 || m >= this.n || !walk[m] || done[m] === id) continue; if (dx && dz && (!walk[c + dx] || !walk[c + dz * w])) continue;
        const cost = (dx && dz ? SQ : 1) * (1 + (clear[m] < .75 ? .55 : 0) + (seen[m] ? dg : 0) + occ[m] * 1.5), ng = g[c] + cost; if (stamp[m] !== id || ng < g[m]) { stamp[m] = id; g[m] = ng; f[m] = ng + this.heur(m); from[m] = c; this.push(m); }
      }
    }
    this.finish(false); return budget;
  }
  finish(ok) {
    const r = this.job; this.job = null; r.live = false; if (r.dead) return; if (!ok) { r.cb(null, 0); return; }
    let n = 0, danger = 0; for (let c = this.b; c >= 0 && n < 4096; c = this.from[c]) { this.raw[n++] = c; danger += this.seen[c]; } const out = r.out || (r.out = []); out.length = 0; let ax = r.x0, az = r.z0, i = n - 1; const at = j => this.raw[j];
    while (i > 0) { let j = i - 1, best = j; const lim = r.danger ? 14 : 60; for (let k = 1; k <= lim && i - k >= 0; k += k < 6 ? 1 : 3) { const c = at(i - k); if (this.line(ax, az, this.cx(c % this.w), this.cz((c / this.w) | 0), r.big)) best = i - k; else if (k > 8) break; } i = best; const c = at(i); ax = this.cx(c % this.w); az = this.cz((c / this.w) | 0); out.push(ax, az); }
    if (this.ok(r.x1, r.z1, r.big)) { if (out.length >= 2) { out[out.length - 2] = r.x1; out[out.length - 1] = r.z1; } else out.push(r.x1, r.z1); } r.danger01 = danger / Math.max(1, n); r.cb(out, n * S);
  }
  // refresh part of the visibility field around the player each frame
  see(px, py, pz, count) { const V = this.vis, R = 60, D = R * 2 + 1; if (V.i === 0) { V.x = px; V.y = py; V.z = pz; V.ci = Math.floor((px - this.x0) / S); V.ck = Math.floor((pz - this.z0) / S); } for (let q = 0; q < count; q++) { const i = V.ci - R + V.i % D, k = V.ck - R + ((V.i / D) | 0); if (++V.i >= D * D) V.i = 0; if (i < 0 || k < 0 || i >= this.w || k >= this.h) continue; const c = k * this.w + i; if (this.walk[c]) this.seen[c] = this.los(V.x, V.y, V.z, this.cx(i), 1.35, this.cz(k)) ? 1 : 0; if (V.i === 0) break; } }
  // true when nothing solid (that blocks sight) is between the points
  los(ax, ay, az, bx, by, bz) {
    const ph = this.G.physics, grid = ph.grid; if (!grid) return true; const dx = bx - ax, dy = by - ay, dz = bz - az, id = ++ph.stamp; let i = Math.floor(ax / 4), k = Math.floor(az / 4); const si = dx > 0 ? 1 : -1, sk = dz > 0 ? 1 : -1, ix = 1 / (dx || 1e-9), iz = 1 / (dz || 1e-9), iy = 1 / (dy || 1e-9), sx = 4 * Math.abs(ix), sz = 4 * Math.abs(iz); let tx = ((i + (si > 0)) * 4 - ax) * ix, tz = ((k + (sk > 0)) * 4 - az) * iz, tc = 0;
    while (tc <= 1) {
      const a = grid.get((i + 512) * 1024 + k + 512); if (a) for (let q = 0; q < a.length; q++) {
        const b = a[q]; if (b.mark === id || b.see) continue; b.mark = id; const px = ax - b.x, pz = az - b.z, lx = px * b.c - pz * b.s, lz = px * b.s + pz * b.c, ex = dx * b.c - dz * b.s, ez = dx * b.s + dz * b.c, jx = 1 / (ex || 1e-9), jz = 1 / (ez || 1e-9), cx = -lx * jx, hx = b.hx * Math.abs(jx), cz = -lz * jz, hz = b.hz * Math.abs(jz), cy = (b.y - ay) * iy, hy = b.hy * Math.abs(iy);
        const n = Math.max(cx - hx, cy - hy, cz - hz), f = Math.min(cx + hx, cy + hy, cz + hz); if (n <= f && f > 0 && n < 1) return false;
      }
      if (tx < tz) { tc = tx; i += si; tx += sx; } else { tc = tz; k += sk; tz += sz; }
    } return true;
  }
}
// push a vertical cylinder out of the boxes. Returns true if it touched something.
export function collide(ph, p, r) {
  let hit = false; for (let it = 0; it < 3; it++) {
    let mv = false; for (let gx = -1; gx <= 1; gx += 2) for (let gz = -1; gz <= 1; gz += 2) { const a = ph.near(p.x + gx * r, p.z + gz * r); for (let i = 0; i < a.length; i++) { const b = a[i]; if (b.y - b.hy > 1.9 || b.y + b.hy < .1) continue; const dx = p.x - b.x, dz = p.z - b.z, lx = dx * b.c - dz * b.s, lz = dx * b.s + dz * b.c, qx = Math.max(-b.hx, Math.min(b.hx, lx)), qz = Math.max(-b.hz, Math.min(b.hz, lz)); let ex = lx - qx, ez = lz - qz; const d2 = ex * ex + ez * ez; if (d2 >= r * r) continue; let nx, nz, pen; if (d2 > 1e-9) { const l = Math.sqrt(d2); nx = ex / l; nz = ez / l; pen = r - l; } else if (b.hx - Math.abs(lx) < b.hz - Math.abs(lz)) { nx = Math.sign(lx) || 1; nz = 0; pen = b.hx - Math.abs(lx) + r; } else { nx = 0; nz = Math.sign(lz) || 1; pen = b.hz - Math.abs(lz) + r; } p.x += (nx * b.c + nz * b.s) * pen; p.z += (-nx * b.s + nz * b.c) * pen; mv = hit = true; } }
    if (!mv) break;
  } const B = ph.bounds; p.x = Math.min(B.x1 - r, Math.max(B.x0 + r, p.x)); p.z = Math.min(B.z1 - r, Math.max(B.z0 + r, p.z)); return hit;
}
