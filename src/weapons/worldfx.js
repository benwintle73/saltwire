import * as THREE from 'three';
import { rnd, clamp } from './util.js';
// Effects for what happens in the world: power, steam, doors, lifts, heavy armour, sea spray. They only write into the pools of fx.js.
// An emitter is a slot {fn, t, dur, acc, p, k}; slots are reused, so nothing is created while playing.
export function createWorldFx(G, { spark, puff, ring, arc, amb }) {
  const E = G.events, V = () => new THREE.Vector3(), few = G.mobile ? .5 : 1, v = V(), a = V(), b = V(), c = V(), L = G.layout || {}, ship = L.id === 2, cam = G.camera;
  const slots = Array.from({ length: 24 }, () => ({ fn: null, t: 0, dur: 0, acc: 0, p: V(), d: V(), k: 0, tag: '' })); let si = 0;
  const run = (fn, p, dur, { d, k = 0, delay = 0, tag = '' } = {}) => { let s = slots.find(o => !o.fn); if (!s) s = slots[si = (si + 1) % slots.length]; s.fn = fn; s.t = -delay; s.dur = dur; s.acc = 0; s.k = k; s.tag = tag; Array.isArray(p) ? s.p.set(p[0], p[1], p[2]) : s.p.copy(p); d ? s.d.set(...d) : s.d.set(0, 1, 0); return s; };
  const stop = tag => { for (const s of slots) if (s.tag === tag) s.fn = null; };
  const far = (p, m) => cam.position.distanceToSquared(p) > m * m, times = (s, dt, rate) => { s.acc += dt * rate; const n = Math.floor(s.acc); s.acc -= n; return Math.min(n, 12); };
  const flash = (p, color, intensity, dur) => G.lighting.flash?.({ pos: p, color, intensity, dur });
  const drop = (p, x, y, z, life = .5, w = .006, A = amb(p)) => spark(p, v.set(x, y, z), life, w * 1.5, .034, 1.0 * A + .1, 1.25 * A + .14, 1.4 * A + .18, 10.5, .8, 0); // a bead of water that catches the light

  // ---- electricity
  const pops = (p, n, sp, hot = 1) => { for (let i = 0; i < n; i++) spark(p, v.set(rnd(sp), rnd(.2, 1) * sp, rnd(sp)), rnd(.25, .8), .0034, rnd(.014, .03), 10 * hot, 7 * hot, 3.6 * hot, 10, 1.3, 0); };
  const fizz = (s, dt, u) => { // the crane has no power: three weak tries, each smaller than the last, then smoke
    const beat = [0, .32, .85][s.k]; if (s.k < 3 && s.t >= beat) { const w = 1 - s.k * .3; a.copy(s.p); a.x += rnd(.18); pops(a, 10 * w * few + 3, 1.7 * w, .8); arc(a, b.copy(a).add(v.set(rnd(.2), rnd(.05, .2), rnd(.2))), .012, .06); flash(a, '#a8c8ff', 5 * w, .07); s.k++; }
    for (let n = times(s, dt, 9 * few * (1 - u)); n--;) { const A = amb(s.p); puff(a.copy(s.p).add(v.set(rnd(.12), 0, rnd(.12))), v.set(rnd(.06), rnd(.25, .5), rnd(.06)), rnd(1, 1.9), .03, rnd(.18, .3), .20 * A, .21 * A, .23 * A, .30, 0, -.05, 1.4); }
  };
  E.on('mission:dead', ({ p }) => p && run(fizz, [p[0], 1.18, p[2] - .9], 2.6));
  const surge = (s, dt, u) => { // transformers waking up: long arcs over the bushings, a shower of sparks, then a settling crackle
    if (far(s.p, 70)) return; const live = u < .35 ? 1 : (1 - u) * .8; for (let n = times(s, dt, 22 * live); n--;) { const y = s.p.y; a.set(s.p.x + rnd(s.d.x), y, s.p.z + rnd(s.d.z)); b.set(s.p.x + rnd(s.d.x), y + rnd(.1, .8), s.p.z + rnd(s.d.z)); arc(a, b, .05, rnd(.06, .12)); if (Math.random() < .55) pops(b, 11 * few + 2, 3.6); if (Math.random() < .5) flash(b, '#bcd6ff', 26 * live + 6, .07); }
  };
  E.on('mission:power', ({ on, p }) => { if (!on) return; const T = (L.boxes || []).filter(o => o.kind === 'transformer' || o.kind === 'switchgear'); T.length ? T.slice(0, 4).forEach((o, i) => run(surge, [o.x, o.y + o.hy + (o.kind === 'transformer' ? .6 : .1), o.z], 2.8, { d: [o.hx * .8, 0, o.hz * .8], delay: i * .22 })) : p && run(surge, [p[0], 2.2, p[2]], 2.6, { d: [1, 0, 1] }); if (p) run(fizz, [p[0], 1.3, p[2] - .7], 1.2, { delay: .05 }); });

  // ---- steam: a tight hard jet that breaks into rolling cloud
  const steam = (s, dt, u) => { if (far(s.p, 40)) return; const w = u < .5 ? 1 : 2 - 2 * u, A = amb(s.p) * .75 + .1; for (let n = times(s, dt, 58 * few * w * (s.k || 1)); n--;) { const j = rnd(3.2, 6.5) * (.4 + .6 * w); v.set(s.d.x * j + rnd(.7), s.d.y * j + rnd(.7), s.d.z * j + rnd(.7)); puff(a.copy(s.p), v, rnd(.7, 2.1), .05, rnd(.6, 1.5), .60 * A, .62 * A, .65 * A, .24, 0, -.7, 2.6, .8); } };
  E.on('valve:shut', ({ p }) => { if (!p) return; const out = p[0] < 0 ? 1 : -1; run(steam, [p[0] + out * .1, 1.75, p[2] - .3], 2.4, { d: [out * .75, .55, -.35] }); run(steam, [p[0] + out * .1, .7, p[2] + .5], 1.7, { d: [out * .6, .1, .8], delay: .35, k: .7 }); pops(a.set(p[0] - out * .4, 1.3, p[2]), 6, 1.6, .7); });
  E.on('mission:engines', ({ on, quiet }) => { if (on || quiet) return; const M = (L.boxes || []).find(o => o.kind === 'mainEngine'); if (!M) return; for (let i = 0; i < 8; i++) { const sd = i & 1 ? 1 : -1; run(steam, [M.x + sd * (M.hx + .1), rnd(1.4, 4.6), M.z + (i / 7 - .5) * M.hz * 1.7], rnd(1.1, 2.2), { d: [sd * .9, rnd(.1, .5), rnd(-.2, .2)], delay: .3 + i * .55, k: .75 }); } });

  // ---- the water door: it weeps, then jets, all round the frame, on the side you stand
  const doorAt = id => L.doors?.[id], edge = (D, q, side, out) => { const W = D.hx, H = D.hy * 2, per = W * 2 + H * 2; let x = q * per; if (x < H) out.set(-W, x, 0); else if ((x -= H) < W * 2) out.set(x - W, H, 0); else if ((x -= W * 2) < H) out.set(W, H - x, 0); else out.set(W - (x - H), .04, 0); out.x += D.x; out.z = D.z + side * (D.hz + .28); return out; };
  const leak = (s, dt, u) => {
    const D = doorAt('water'); if (!D || far(s.p, 32)) return; const side = 1, A = amb(s.p), jets = 1 + Math.floor(u * 6); // seven fixed cracks open one after another
    for (let n = times(s, dt, (60 + 190 * u) * few); n--;) { const j = Math.floor(Math.random() * jets), q = (j * .377 + .13) % 1; edge(D, q, side, a); const cx = a.x - D.x, inw = -Math.sign(cx) * .5, h = 1.4 + 3.4 * u; drop(a, inw * rnd(.2, 1) + rnd(.35), rnd(-.2, .9), side * h * rnd(.75, 1.1), rnd(.5, .85), .006, A); if (Math.random() < .55) puff(a, v.set(inw * rnd(.3, .8) + rnd(.12), rnd(.1, .5), side * h * rnd(.8, 1)), rnd(.45, .8), .025, rnd(.12, .30), .72 * A, .84 * A, .90 * A, .55, 0, 8, .5); }
    if (Math.random() < dt * 24 * few) { edge(D, .33 + Math.random() * .3, side, a); drop(a, rnd(.05), -.1, .05, .7, .007, A); } if (Math.random() < dt * (6 + 14 * u)) ring(a.set(D.x + rnd(1.4), 0, D.z + side * rnd(.5, 2.2)), rnd(.14, .34), .6, .9);
  };
  E.on('door:start', ({ id, pos }) => { if (id === 'water') { stop('door'); run(leak, pos, 17, { tag: 'door' }); } });
  E.on('door:open', ({ id, pos }) => { if (id !== 'water') return; stop('door'); const A = amb(a.set(...pos)); for (let i = 0; i < 46 * few; i++) { a.set(pos[0] + rnd(1.1), rnd(.05, .7), pos[2] + .4); puff(a, v.set(rnd(.8), rnd(.2, 1.1), rnd(1, 3.6)), rnd(.7, 1.5), .08, rnd(.4, .9),   .74 * A, .84 * A, .9 * A, .5, 0, 1.6, 1.8); } for (let i = 0; i < 60 * few; i++) { a.set(pos[0] + rnd(1.1), rnd(.05, 1.4), pos[2] + .4); drop(a, rnd(1), rnd(.4, 2.4), rnd(1, 4.5), rnd(.5, .9), .007, A); } for (let i = 0; i < 5; i++) ring(a.set(pos[0] + rnd(1.2), 0, pos[2] + rnd(.6, 2.6)), rnd(.3, .6), .9, 1); });
  E.on('mission:stage', () => stop('door'));

  // ---- lifts: grit shaken from the roof of the cab, a breath of dust out of the floor gap when it lands
  const grit = (n, sp) => { const P = G.player.pos, A = amb(cam.position); for (let i = 0; i < n * few; i++) { a.set(P.x + rnd(1.3), 2.86, P.z + rnd(1.5)); puff(a, v.set(rnd(.15), -rnd(.1, .4), rnd(.15)), rnd(1.2, 2.2), rnd(.05, .12), rnd(.35, .7), .50 * A, .47 * A, .42 * A, .13 * sp, 0, .5, 1.6); if (i & 1) puff(a, v.set(rnd(.2), 0, rnd(.2)), rnd(.7, .9), rnd(.004, .009), .008, .40 * A, .37 * A, .33 * A, .9, 1, 8, .6, 12, 0); } };
  E.on('lift:start', () => { grit(12, 1); }); E.on('lift:move', () => { stop('grit'); grit(16, 1.2); run((s, dt) => { for (let n = times(s, dt, 5); n--;) grit(1.9, .8); }, G.player.pos, 3.6, { delay: .3, tag: 'grit' }); });
  E.on('lift:stop', () => { grit(14, 1.3); const P = G.player.pos, A = amb(cam.position); for (let i = 0; i < 14 * few; i++) { const an = i / 14 * 6.283; a.set(P.x + Math.cos(an) * 1.2, .05, P.z + Math.sin(an) * 1.3); puff(a, v.set(-Math.cos(an) * .4, rnd(.2, .5), -Math.sin(an) * .4), rnd(.8, 1.4), .08, rnd(.35, .6), .50 * A, .47 * A, .43 * A, .24, 0, -.05, 2.4); } });

  // ---- heavy contractor: plates shatter off, the core spits before a charge, a stagger vents
  const at = e => { const p = e.pos || e.point || e.enemy?.pos; if (!p) return null; Array.isArray(p) ? c.set(p[0], p[1], p[2]) : c.copy(p); if (!e.point && c.y < .6) c.y += 1.35; return c; };
  E.on('heavy:plate', e => { const p = at(e); if (!p || far(p, 60)) return; const A = amb(p); pops(p, 26 * few + 6, 4.6, 1.05); flash(p, '#ffc080', 12, .08); for (let i = 0; i < 16 * few + 4; i++) puff(p, v.set(rnd(3.2), rnd(1, 4.4), rnd(3.2)), rnd(.7, 1.25), rnd(.018, .055), .02, .26 * A, .29 * A, .31 * A, 1, 1, 9.8, .5, 15, 0); for (let i = 0; i < 6 * few + 1; i++) puff(p, v.set(rnd(1.1), rnd(.2, 1.3), rnd(1.1)), rnd(.5, 1), .08, rnd(.35, .6), .30 * A, .31 * A, .32 * A, .42, 0, -.1, 3); });
  const charge = (s, dt, u) => { if (s.ref) { const p = s.ref.pos; s.p.set(p.x, (p.y || 0) + 1.35, p.z); } for (let n = times(s, dt, (20 + 50 * u) * few); n--;) { const an = Math.random() * 6.283, h = rnd(.5); a.set(s.p.x + Math.cos(an) * .7, s.p.y + h, s.p.z + Math.sin(an) * .7); spark(a, v.set(-Math.cos(an) * 3, -h * 2, -Math.sin(an) * 3), .2, .009, .06, 14, 4.2, .6, 0, 1, -9); } };
  E.on('heavy:windup', e => { const p = at(e); if (p && !far(p, 60)) { const s = run(charge, p, clamp(e.dur || .7, .2, 1.6)); s.ref = e.enemy?.pos ? e.enemy : null; } });
  E.on('heavy:stagger', e => { const p = at(e); if (!p || far(p, 60)) return; pops(p, 14 * few + 4, 3, .9); arc(a.copy(p).add(v.set(rnd(.3), .3, rnd(.3))), b.copy(p).add(v.set(rnd(.4), -.3, rnd(.4))), .02, .09, 9, 3.4, .8); const s = run(steam, p, .8, { d: [rnd(.4), .9, rnd(.4)], k: .8 }); s.ref = null; });

  // ---- a slow four-point star on the rifle until it is taken
  let glT = 1; function glint(dt) { if (!ship || G.weapons?.has?.('marksman') || G.zone?.id !== 'hold') return; if ((glT -= dt) > 0) return; const o = G.riflePickup, q = L.objectives?.armoury?.p; if (o) { o.updateWorldMatrix(true, true); a.set(rnd(.02), .06, -rnd(.05, .55)).applyMatrix4(o.matrixWorld); } else if (q) a.set(q[0], 1.1, q[2]); else return; glT = rnd(1.5, 2.6); if (far(a, 26)) return; const S = rnd(.05, .085), r = c.setFromMatrixColumn(cam.matrixWorld, 0), u = b.setFromMatrixColumn(cam.matrixWorld, 1); star(a, r, u, S); }
  const g0 = V(), g1 = V(), star = (p, r, u, S) => { for (const [d, k] of [[r, 1], [u, 1.7]]) for (const sg of [-1, 1]) { g0.copy(p); g1.copy(d).multiplyScalar(sg * S * k / .3); spark(g0, g1, .5, .0035, .30, 2.6, 4.2, 5, 0, 6, -9); } };

  // ---- seas breaking on the bulwark, out on the weather deck. Now and then, never on top of the player
  let seaT = 3; function sea(dt) { if (!ship || cam.position.z < -3.5 || G.zone && G.zone.id !== 'deck') return; if ((seaT -= dt) > 0) return; seaT = rnd(3.5, 8.5); const sd = Math.random() < .5 + clamp(cam.position.x / 14, -1, 1) * .45 ? 1 : -1, z = clamp(cam.position.z - rnd(2, 20) * (G.player.forward.z < 0 ? 1 : -1), -2, 60); run(wave, [sd * 14.5, .9, z], rnd(.35, .6), { d: [-sd, 0, 0], k: rnd(.7, 1.25) }); }
  const wave = (s, dt, u) => { const A = amb(s.p) * .8 + .12, w = Math.sin(Math.min(1, u + .15) * Math.PI); for (let n = times(s, dt, 130 * few); n--;) { const z = rnd(2.4); a.set(s.p.x, s.p.y + rnd(.2), s.p.z + z); const up = rnd(2.6, 5) * s.k * w * (1 - Math.abs(z) / 3.4), inb = s.d.x * rnd(.8, 2.8) * s.k; puff(a, v.set(inb * 1.3, up * 1.35, rnd(.5)), rnd(.9, 1.6), .12, rnd(.6, 1.15), .84 * A, .92 * A, .97 * A, .55, 0, 5.2, .9, .6); for (let i = 0; i < 2; i++) drop(a, inb * rnd(.7, 1.5), up * rnd(.8, 1.3), rnd(.9), rnd(.7, 1.15), .008, A); } if (u > .5 && Math.random() < dt * 16) ring(a.set(s.p.x + s.d.x * rnd(.8, 3), 0, s.p.z + rnd(2)), rnd(.15, .4), .6, .8); };

  return { run, stop, sea: () => { seaT = 0; }, update(dt) { for (const s of slots) { if (!s.fn) continue; s.t += dt; if (s.t < 0) continue; if (s.t >= s.dur) { s.fn = null; s.ref = null; continue; } s.fn(s, dt, s.t / s.dur); } if (dt) { glint(dt); sea(dt); } } };
}
