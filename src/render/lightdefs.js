// Turns layout.lights anchors into physical light definitions. No three.js here: the offline GI baker imports this file too.
export const NL = 25;      // light slots in the shaders (constant, never changes at runtime)
export const NTILE = 16;   // 4x4 shadow atlas tiles: 0..12 static, 13..15 dynamic
export const NSTATIC = 13;
const lin = c => c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
export const hexLin = h => [1, 3, 5].map(i => lin(parseInt(h.slice(i, i + 2), 16) / 255));
const D = Math.PI / 180;
// per type: intensity, half cone (deg), inner cone, range, casts static shadow, radius of the visible source
const T = {
  flood: { I: 420, o: 58, i: 30, r: 46, sh: 1, rad: .34 }, work: { I: 95, o: 50, i: 18, r: 30, sh: 1, rad: .26 },
  strip: { I: 26, o: 74, i: 40, r: 16, sh: 1, rad: .1 }, wall: { I: 34, o: 80, i: 30, r: 17, sh: 0, rad: .14 },
  sign: { I: 16, o: 85, i: 10, r: 13, sh: 0, rad: .5 }, beacon: { I: 150, o: 24, i: 6, r: 28, sh: 0, rad: .13 }, fire: { I: 30, o: 89, i: 80, r: 14, sh: 0, rad: .2 },
};
// hand tuning per anchor
const O = {
  canyonW: { I: 640, vol: .5 }, canyonE: { I: 640 }, craneA: { I: 1650, r: 50, o: 50, i: 16, vol: .55 }, craneB: { I: 1150, r: 50, o: 48, i: 16, vol: .5 }, shipFlood: { I: 2300, r: 60, o: 46, i: 12, vol: .45 }, quayW: { I: 1150, o: 42, i: 12, vol: .3 }, hullW: { I: 230, r: 24, o: 89, i: 50 }, hullE: { I: 150, r: 24, o: 89, i: 50 },
  farW: { I: 230, r: 30, o: 89, i: 62 }, farE: { I: 230, r: 30, o: 89, i: 62 }, gateE: { I: 150, r: 26 }, gateFlood: { I: 640 },
  booth: { sh: 0 }, canyonWork: { I: 1000, vol: .035, o: 40, i: 16, r: 34 }, whDoor: { sh: 1, I: 60 }, whA: { I: 190, r: 24 }, whB: { I: 190, r: 24 }, hut: { I: 20, color: '#e6fff4' }, tunnelWork: { I: 380, o: 46 }, laneE: { sh: 0, I: 90, r: 20 }, signPlaza: { I: 34, r: 18 },
};
export function buildLights(layout) {
  let tile = 0; const out = [];
  for (const l of layout.lights) {
    if (out.length >= NL) break; const d = { ...(T[l.type] || T.wall), ...(O[l.id] || {}) }, c = hexLin(d.color || l.color), p = d.p || l.p, t = l.t || [p[0] + 1, p[1], p[2]];
    // a little white in every lamp so painted surfaces keep their own hue under sodium light
    const m = Math.max(...c), w = l.type === 'sign' ? 0 : .10, col = c.map(v => (v / m) * (1 - w) + w);
    let v = [t[0] - p[0], t[1] - p[1], t[2] - p[2]]; const n = Math.hypot(...v) || 1; v = v.map(x => x / n);
    out.push({ id: l.id, type: l.type, key: !!l.key, flicker: !!l.flicker, p: [...p], dir: v, color: col, I: d.I, cosO: Math.cos(d.o * D), cosI: Math.cos(d.i * D), half: d.o * D, range: d.r, rad: d.rad, vol: d.vol ?? 1, w: l.w, h: l.h, tile: d.sh && tile < NSTATIC ? tile++ : -1 });
  }
  return out;
}
// irradiance factor at a point (before N.L), same formula as the shader
export function atten(l, x, y, z) {
  const dx = x - l.p[0], dy = y - l.p[1], dz = z - l.p[2], d2 = dx * dx + dy * dy + dz * dz, d = Math.sqrt(d2) || 1e-4; if (d > l.range) return 0;
  const c = (dx * l.dir[0] + dy * l.dir[1] + dz * l.dir[2]) / d; let s = (c - l.cosO) / (l.cosI - l.cosO); if (s <= 0) return 0; s = Math.min(1, s); s = s * s * (3 - 2 * s);
  const w = 1 - (d2 / (l.range * l.range)) ** 2; return l.I * s * w * w / (d2 + .3);
}
export const GI = { o: [-31, .5, -53], s: [1, 1.4, 1], n: [63, 8, 110] };           // probe grid origin, spacing, count
export const GRID = { o: [-34, -56], cell: 2, w: 34, h: 58, k: 2 };                // world-space light lists: 2 texels x 4 lights per cell
// hashes the inputs only (no trig results), so node and every browser agree
export function lightHash(layout) { let h = 2166136261; const s = JSON.stringify([layout.boxes.map(b => [b.kind, b.x, b.y, b.z, b.hx, b.hy, b.hz, b.yaw, !!b.see]), layout.lights, T, O, GI, GRID, 4]); for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; }
