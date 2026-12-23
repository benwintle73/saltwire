import * as THREE from 'three';
// Static world made of yaw-rotated boxes. {x,y,z = centre, hx,hy,hz, yaw, surface, see?:true = blocks movement but not bullets/sight}
export class Physics {
  constructor() { this.boxes = []; this.floorY = 0; this.bounds = { x0: -30, x1: 30, z0: -50, z1: 54 }; this.stamp = 0; }
  add(b) {
    b.yaw ||= 0; b.c = Math.cos(b.yaw); b.s = Math.sin(b.yaw); b.surface ||= 'metal';
    b.r = Math.hypot(b.hx, b.hz); b.mark = 0; this.boxes.push(b); this.grid = null; return b;
  }
  remove(b) { const i = this.boxes.indexOf(b); if (i >= 0) this.boxes.splice(i, 1); this.grid = null; }
  build() {
    const S = this.cell = 4, g = this.grid = new Map();
    for (const b of this.boxes)
      for (let i = Math.floor((b.x - b.r) / S); i <= Math.floor((b.x + b.r) / S); i++)
        for (let k = Math.floor((b.z - b.r) / S); k <= Math.floor((b.z + b.r) / S); k++) {
          const key = (i + 512) * 1024 + k + 512; let a = g.get(key); if (!a) g.set(key, a = []); a.push(b);
        }
  }
  near(x, z) { if (!this.grid) this.build(); return this.grid.get((Math.floor(x / 4) + 512) * 1024 + Math.floor(z / 4) + 512) || NONE; }
  // Move a vertical cylinder. pos = feet. Mutates pos & vel; returns {grounded, hitWall}.
  moveCylinder(pos, vel, dt, radius, height, stepUp = 0.38) {
    let hitWall = false, grounded = false;
    const d = Math.hypot(vel.x, vel.z) * dt, n = Math.max(1, Math.ceil(d / (radius * 0.5)));
    for (let s = 0; s < n; s++) {
      pos.x += vel.x * dt / n; pos.z += vel.z * dt / n;
      for (let it = 0; it < 3; it++) {
        let moved = false;
        for (let gx = -1; gx <= 1; gx += 2) for (let gz = -1; gz <= 1; gz += 2)
          for (const b of this.near(pos.x + gx * radius, pos.z + gz * radius)) {
            const top = b.y + b.hy, bot = b.y - b.hy;
            if (pos.y + 0.02 >= top || pos.y + height <= bot) continue;
            const dx = pos.x - b.x, dz = pos.z - b.z;
            const lx = dx * b.c - dz * b.s, lz = dx * b.s + dz * b.c;
            const qx = Math.max(-b.hx, Math.min(b.hx, lx)), qz = Math.max(-b.hz, Math.min(b.hz, lz));
            let ex = lx - qx, ez = lz - qz; const d2 = ex * ex + ez * ez;
            if (d2 >= radius * radius) continue;
            if (top - pos.y <= stepUp && vel.y <= 0.01 && !this.blockedAt(pos.x, pos.z, top + 0.01, radius * 0.9, height, b)) { pos.y = top; moved = true; continue; }
            let nx, nz, pen;
            if (d2 > 1e-9) { const l = Math.sqrt(d2); nx = ex / l; nz = ez / l; pen = radius - l; }
            else { const px = b.hx - Math.abs(lx), pz = b.hz - Math.abs(lz); if (px < pz) { nx = Math.sign(lx) || 1; nz = 0; pen = px + radius; } else { nx = 0; nz = Math.sign(lz) || 1; pen = pz + radius; } }
            const wx = nx * b.c + nz * b.s, wz = -nx * b.s + nz * b.c;
            pos.x += wx * pen; pos.z += wz * pen; const vn = vel.x * wx + vel.z * wz;
            if (vn < 0) { vel.x -= wx * vn; vel.z -= wz * vn; } moved = hitWall = true;
          }
        if (!moved) break;
      }
    }
    const B = this.bounds; pos.x = Math.min(B.x1 - radius, Math.max(B.x0 + radius, pos.x)); pos.z = Math.min(B.z1 - radius, Math.max(B.z0 + radius, pos.z));
    const oy = pos.y; pos.y += vel.y * dt;
    const g = this.groundHeight(pos.x, pos.z, oy + 0.05, radius * 0.75);
    if (pos.y <= g + (vel.y <= 0 && oy - g < 0.3 && oy - g > -0.01 && this._wasG ? 0.3 : 0)) { if (vel.y <= 0) { pos.y = g; vel.y = 0; grounded = true; } }
    this._wasG = grounded;
    if (vel.y > 0) for (const b of this.near(pos.x, pos.z)) { const bot = b.y - b.hy; if (bot > oy + height - 0.05 && pos.y + height > bot && this.overlap(b, pos.x, pos.z, radius * 0.8)) { pos.y = bot - height; vel.y = 0; } }
    return { grounded, hitWall };
  }
  overlap(b, x, z, r) {
    const dx = x - b.x, dz = z - b.z, lx = Math.abs(dx * b.c - dz * b.s) - b.hx, lz = Math.abs(dx * b.s + dz * b.c) - b.hz;
    const ax = Math.max(0, lx), az = Math.max(0, lz); return ax * ax + az * az < r * r;
  }
  blockedAt(x, z, y, r, h, skip) { for (const b of this.near(x, z)) if (b !== skip && b.y + b.hy > y + 0.02 && b.y - b.hy < y + h && this.overlap(b, x, z, r)) return true; return false; }
  groundHeight(x, z, maxY = 1e9, r = 0.2) { let g = this.floorY; for (const b of this.near(x, z)) { const t = b.y + b.hy; if (t > g && t <= maxY && this.overlap(b, x, z, r)) g = t; } return g; }
  surfaceAt(x, z, y) { let g = this.floorY, s = 'wet'; for (const b of this.near(x, z)) { const t = b.y + b.hy; if (t > g && t <= y + 0.1 && this.overlap(b, x, z, 0.1)) { g = t; s = b.surface; } } return s; }
  // Nearest hit against the world. dir must be normalised. Returns null or {point,normal,dist,surface,box}.
  raycast(o, d, max = 200, out = {}) {
    if (!this.grid) this.build();
    const id = ++this.stamp; let best = max, bb = null, nx = 0, ny = 0, nz = 0;
    if (d.y < -1e-6) { const t = (this.floorY - o.y) / d.y; if (t > 0 && t < best) { best = t; bb = FLOOR; ny = 1; } }
    // walk grid cells (2D DDA)
    const S = 4; let i = Math.floor(o.x / S), k = Math.floor(o.z / S);
    const si = d.x > 0 ? 1 : -1, sk = d.z > 0 ? 1 : -1, ix = 1 / (d.x || 1e-12), iz = 1 / (d.z || 1e-12), iy = 1 / (d.y || 1e-12);
    let tx = ((i + (si > 0)) * S - o.x) * ix, tz = ((k + (sk > 0)) * S - o.z) * iz, tc = 0;
    while (tc <= best) {
      const a = this.grid.get((i + 512) * 1024 + k + 512);
      if (a) for (const b of a) {
        if (b.mark === id || b.see) continue; b.mark = id;
        const px = o.x - b.x, pz = o.z - b.z, lx = px * b.c - pz * b.s, lz = px * b.s + pz * b.c;
        const dx = d.x * b.c - d.z * b.s, dz = d.x * b.s + d.z * b.c;
        const jx = 1 / (dx || 1e-12), jz = 1 / (dz || 1e-12), ax = -lx * jx, hx = b.hx * Math.abs(jx), az = -lz * jz, hz = b.hz * Math.abs(jz), ay = (b.y - o.y) * iy, hy = b.hy * Math.abs(iy);
        const n = Math.max(ax - hx, ay - hy, az - hz), f = Math.min(ax + hx, ay + hy, az + hz);
        if (n > f || n < 1e-4 || n >= best) continue;
        best = n; bb = b;
        if (n === ay - hy) { nx = nz = 0; ny = -Math.sign(d.y); }
        else if (n === ax - hx) { const s = -Math.sign(dx); nx = s * b.c; nz = -s * b.s; ny = 0; }
        else { const s = -Math.sign(dz); nx = s * b.s; nz = s * b.c; ny = 0; }
      }
      if (tx < tz) { tc = tx; i += si; tx += S * Math.abs(ix); } else { tc = tz; k += sk; tz += S * Math.abs(iz); }
      if (i < -60 || i > 60 || k < -60 || k > 60) break;
    }
    if (!bb) return null;
    out.dist = best; out.box = bb; out.surface = bb.surface;
    out.point = new THREE.Vector3(o.x + d.x * best, o.y + d.y * best, o.z + d.z * best); out.normal = new THREE.Vector3(nx, ny, nz); return out;
  }
  // true when nothing solid lies between two points
  clear(a, b) { _d.subVectors(b, a); const l = _d.length(); if (l < 1e-3) return true; _d.divideScalar(l); const h = this.raycast(a, _d, l - 0.02, _o); return !h; }
}
const NONE = [], FLOOR = { surface: 'wet', floor: true }, _d = new THREE.Vector3(), _o = {};
