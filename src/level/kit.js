// Shared by every map: box and container helpers, and the cover finder.
export function makeKit() {
  const boxes = [], box = (kind, x, z, hx, hz, h, o = {}) => { const y0 = o.y0 || 0; const b = { kind, x, z, y: y0 + h / 2, hx, hz, hy: h / 2, yaw: 0, surface: 'metal', ...o }; boxes.push(b); return b; };
  // 40ft container = 12.19 x 2.44 x 2.59. axis 'z' or 'x'. level = stack height index.
  let cid = 0; const C40 = [1.22, 6.095, 2.59];
  const cont = (x, z, axis = 'z', level = 0, o = {}) => box(o.kind || 'container40', x, z, axis === 'z' ? C40[0] : C40[1], axis === 'z' ? C40[1] : C40[0], C40[2], { y0: level * 2.6, axis, level, id: 'c' + cid++, ...o });
  const cont20 = (x, z, axis = 'z', level = 0, o = {}) => box('container20', x, z, axis === 'z' ? 1.22 : 3.03, axis === 'z' ? 3.03 : 1.22, 2.59, { y0: level * 2.6, axis, level, id: 'c' + cid++, ...o });
  return { boxes, box, cont, cont20 };
}
// Auto-derived around every low or tall solid that can hide a man. nocover opts a box out (room walls have their own doors and corners).
export function coversOf(boxes) {
  const covers = [];
  for (const b of boxes) {
    if (b.nocover || b.y - b.hy > .3 || b.see || b.kind === 'wall' || b.y + b.hy < .9 || Math.max(b.hx, b.hz) < .5) continue; const low = b.y + b.hy < 1.5, cs = Math.cos(b.yaw), sn = Math.sin(b.yaw), G = .55;
    const put = (lx, lz, nx, nz, peek) => covers.push({ x: b.x + lx * cs + lz * sn, z: b.z - lx * sn + lz * cs, nx: nx * cs + nz * sn, nz: -nx * sn + nz * cs, low, peek }); // n = direction from cover spot toward the object (the protected side)
    if (low) { for (const s of [1, -1]) { if (b.hx > .5) put(0, s * (b.hz + G), 0, -s, 'over'); if (b.hz > .5) put(s * (b.hx + G), 0, -s, 0, 'over'); } }
    else { for (const s of [1, -1]) for (const e of [1, -1]) { put(e * (b.hx - .3), s * (b.hz + G), 0, -s, e * s > 0 ? 'right' : 'left'); put(s * (b.hx + G), e * (b.hz - .3), -s, 0, e * s > 0 ? 'left' : 'right'); } }
  }
  return covers;
}
