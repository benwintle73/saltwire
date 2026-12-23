// Squad brain. One Director shares knowledge and hands out tokens (who may shoot, who flanks, who pushes);
// each Enemy runs a small state machine on top of steering. All timings are seconds, distances metres.
import * as THREE from 'three';
import { collide } from './nav.js';
import { damp, wrap } from './pose.js';
const { clamp, lerp } = THREE.MathUtils, R = Math.random, rr = (a, b) => a + (b - a) * R(), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), dist = (ax, az, bx, bz) => Math.hypot(ax - bx, az - bz);
const t1 = V(), t2 = V(), aimP = V();
export const TUNE = { hp: 100, dmg: 7, grace: 1.5, rpm: 540, mag: 24, shooters: 2, shootersMany: 3, telegraph: .42, baseHit: .40, firstHit: .10, far: 34, run: 4.7, walk: 1.35, creep: 2.5, react: [.28, .55] };

// The kit only makes cover from furniture. Indoors the good places are door jambs: both ends of every thin full-height wall, on both faces, looking round the end.
function jambs(L) {
  const o = []; if (L.id !== 2) return o; for (const b of L.boxes) {
    if (!b.nocover || b.see || b.y - b.hy > .4 || b.y + b.hy < 1.9 || Math.min(b.hx, b.hz) > .2 || Math.max(b.hx, b.hz) < .55 || b.yaw) continue; const alongZ = b.hz > b.hx, len = alongZ ? b.hz : b.hx, th = alongZ ? b.hx : b.hz;
    for (const f of [-1, 1]) for (const e of [-1, 1]) { const nx = alongZ ? -f : 0, nz = alongZ ? 0 : -f, u = e * (len - .32), w = f * (th + .44), s = alongZ ? nx * e : -nz * e; o.push({ x: b.x + (alongZ ? w : u), z: b.z + (alongZ ? u : w), nx, nz, low: false, peek: s > 0 ? 'right' : 'left', jamb: true }); }
  } return o;
}

export class Director {
  constructor(G, nav) {
    this.G = G; this.nav = nav; this.list = []; this.covers = [...G.layout.covers, ...jambs(G.layout)].filter(c => nav.ok(c.x, c.z) || nav.clear[nav.cell(c.x, c.z)] > .3).map((c, i) => { // peek spot: step out past the edge (tall) or stand up (low)
      const rx = -c.nz, rz = c.nx, s = c.peek === 'right' ? 1 : c.peek === 'left' ? -1 : 0; return { i, x: c.x, z: c.z, nx: c.nx, nz: c.nz, low: c.low, side: s, px: c.x + rx * s * .72 - (s ? c.nx * .12 : 0), pz: c.z + rz * s * .72 - (s ? c.nz * .12 : 0), owner: null, hot: 0, score: 0 };
    }).filter(c => nav.near(c.x, c.z) >= 0 && c.x > G.layout.bounds.x0 + .4 && c.x < G.layout.bounds.x1 - .4 && (!c.side || nav.ok(c.px, c.pz)));
    this.top = []; this.reset(); this.player = { x: 0, z: 0, eye: 1.6, speed: 0, seen: false, reload: false };
    this.mercy = 1; let at = -1; G.events.on('player:death', () => this.mercy = Math.max(.55, this.mercy * .86)); G.events.on('mission:stage', e => { if (e.stage !== at) this.mercy = 1; at = e.stage; }); // each death in a stage makes them a little less accurate there
    G.events.on('weapon:fire', () => this.noise(48)); G.events.on('player:step', e => { if (!e.crouch) this.noise(e.sprint ? 10 : 5); });
    G.events.on('impact', e => { if (e.source === 'player') for (const q of this.list) if (q.alive) { const d = Math.hypot(e.point.x - q.pos.x, e.point.z - q.pos.z); if (d < 1.7 && e.point.y < 2.6) q.suppress = Math.min(3, q.suppress + (1.7 - d) * .42); } });
  }
  reset() { this.heavyFire = null; this.space ??= 10; this.room ??= 1; this.known = false; this.kx = this.kz = 0; this.seenT = 99; this.contactT = 0; this.shoot = new Set(); this.flankT = 2.5; this.pushT = 3; this.tick = 0; this.barkT = 0; this.coverJob = 0; this.hiddenT = 0; for (const c of this.covers) { c.owner = null; c.hot = 0; } }
  spotted(x, z) { if (!this.known) { this.contactT = 0; this.flankT = Math.min(this.flankT, 3.5); } this.known = true; this.kx = x; this.kz = z; this.seenT = 0; }
  noise(r) { const p = this.G.player.pos; for (const e of this.list) if (e.alive) { const d = dist(e.pos.x, e.pos.z, p.x, p.z); if (d < r) { if (!e.alerted) { if (r > 20 || d < 3.5) e.alertAt(p.x + rr(-1, 1) * d * .12, p.z + rr(-1, 1) * d * .12, r > 20 ? rr(.25, .9) : rr(.3, .7)); else if (!e.hear) { e.hear = 1.4; e.hearYaw = Math.atan2(-(p.x - e.pos.x), -(p.z - e.pos.z)); } } else if (r > 20) { this.kx = lerp(this.kx, p.x, .5); this.kz = lerp(this.kz, p.z, .5); this.seenT = Math.min(this.seenT, 1.5); this.known = true; } } } }
  bark(e, type, gap = 2.2) { if (this.barkT > 0 && type !== 'mandown') return; this.barkT = gap; this.G.events.emit('enemy:bark', { enemy: e, type }); }
  // may this enemy open fire now?
  token(e) { if (this.shoot.has(e)) return true; const max = this.heavyFire?.alive ? 1 : this.alertN >= 5 ? TUNE.shootersMany : TUNE.shooters; if (this.shoot.size >= max || !this.G.player.alive || e.tokT > 0) return false; this.shoot.add(e); return true; }
  release(e, cd = rr(.7, 1.6)) { if (this.shoot.delete(e)) e.tokT = cd; }
  update(dt) {
    const p = this.G.player, P = this.player; P.x = p.pos.x; P.z = p.pos.z; P.eye = p.pos.y + (p.eye || 1.6); P.speed = p.speed || 0; this.seenT += dt; this.barkT -= dt; this.contactT += this.known ? dt : 0; this.flankT -= dt; this.pushT -= dt; this.tick -= dt; if (this.tick > 0) return; this.tick = .4;
    { const a = this.rayA = (this.rayA || 0) + 2.4, dx = Math.sin(a), dz = Math.cos(a), f = d => this.nav.los(P.x, 1.3, P.z, P.x + dx * d, 1.3, P.z + dz * d); this.space += ((f(16) ? 16 : f(8) ? 8 : 3) - this.space) * .14; this.room = clamp(this.space / 10, .55, 1); } // how open the place is: in cabins and corridors they fight closer
    const L = this.list; let n = 0, fl = 0, pu = 0, sx = 0, sz = 0; for (const e of L) if (e.alive && e.alerted) { n++; sx += e.pos.x; sz += e.pos.z; if (e.role === 'flank') fl++; if (e.role === 'push') pu++; } this.alertN = n; for (const e of this.shoot) if (!e.alive) this.shoot.delete(e); if (!n) return; sx /= n; sz /= n;
    this.hiddenT = this.seenT > 1 ? this.hiddenT + .4 : 0; try { P.reload = !!this.G.weapons.hud().reloading; } catch { P.reload = false; } if (!p.alive || !this.known) return;
    // FLANK: one man (two when there are five) loops out of sight to the side or rear while the rest keep the player busy
    if (n >= 2 && fl < (n >= 5 ? 2 : 1) && this.flankT <= 0 && this.seenT < 8) {
      let best = null, bs = -1e9; for (const e of L) if (e.alive && e.alerted && !e.role && !e.down && e.reactT <= 0 && !this.shoot.has(e) && e.st !== 'peek') { const d = dist(e.pos.x, e.pos.z, this.kx, this.kz), s = -Math.abs(d - 15) - e.dmgT * .5 + R() * 4 + (e.hp > 55 ? 4 : 0); if (s > bs) { bs = s; best = e; } }
      if (best && best.startFlank(sx, sz)) { this.flankT = rr(6, 9.5); this.bark(best, 'flank', 1.6); } else this.flankT = 1.2;
    }
    // PUSH: player is hurt, reloading or hiding -> the nearest healthy man bounds forward
    const weak = p.health < 45 || P.reload || this.hiddenT > 4.5; if (weak && this.pushT <= 0 && pu < 1 + (n >= 4)) { let best = null, bs = 1e9; for (const e of L) if (e.alive && e.alerted && !e.role && !e.down && e.reactT <= 0 && e.hp > 45 && e.suppress < 1.2) { const d = dist(e.pos.x, e.pos.z, this.kx, this.kz); if (d > 6 && d < bs) { bs = d; best = e; } } if (best && best.startPush()) this.pushT = rr(3, 5.5); else this.pushT = 1; }
  }
  // Score covers for e. mode: 'hold' | 'flank' | 'push' | 'retreat'. Cheap filter first, then sight tests on the best few.
  pick(e, mode, o = {}) {
    const nav = this.nav, P = this.player, kx = this.kx, kz = this.kz, T = this.top; T.length = 0; const ed = dist(e.pos.x, e.pos.z, kx, kz);
    for (const c of this.covers) {
      if (c.owner && c.owner !== e) continue; const d = dist(c.x, c.z, e.pos.x, e.pos.z); if (d > (mode === 'flank' ? 38 : 24)) continue; const pd = dist(c.x, c.z, kx, kz); if (pd < (mode === 'push' ? 4.5 : 6) || pd > 34) continue;
      const tx = (kx - c.x) / pd, tz = (kz - c.z) / pd, face = c.nx * tx + c.nz * tz; if (face < (c.side ? .28 : .45)) continue; let s = face * 3 - d * .22 - Math.abs(pd - (mode === 'push' ? clamp(ed * .6, 5, 11) : mode === 'retreat' ? 19 : 13.5) * this.room) * .24 - c.hot * 2.5 + R() * 1.3 + (c === e.cover ? (o.leave ? -9 : 1.5) : 0);
      if (mode === 'push') { if (pd > ed - 2) continue; } else if (mode === 'retreat') { if (pd < ed - 1) continue; s -= d * .25; }
      if (mode === 'flank') { const ax = o.sx - kx, az = o.sz - kz, al = Math.hypot(ax, az) || 1, cs = (-tx * ax - tz * az) / al; if (cs > .42) continue; s += (.42 - cs) * 5 + d * .16; }
      for (const q of this.list) if (q !== e && q.alive) { const qd = Math.min(dist(q.pos.x, q.pos.z, c.x, c.z), q.cover && q.cover !== c ? dist(q.cover.x, q.cover.z, c.x, c.z) : 99); if (qd < 3.2) s -= (3.2 - qd) * 2.2; }
      c.score = s; T.push(c);
    }
    T.sort((a, b) => b.score - a.score); let best = null, bs = -1e9; const ey = P.eye, n = Math.min(T.length, 12);
    for (let i = 0; i < n; i++) { const c = T[i]; if (nav.los(kx, ey, kz, c.x, c.low ? .72 : 1.35, c.z) || (!c.low && nav.los(kx, ey, kz, c.x, .6, c.z))) continue; let s = c.score; if (nav.los(c.side ? c.px : c.x, 1.5, c.side ? c.pz : c.z, kx, 1.2, kz)) s += 4; else s -= mode === 'flank' ? 1 : 3; if (s > bs) { bs = s; best = c; } }
    return best;
  }
}

export class Enemy {
  constructor(D, body, anim, doll) {
    this.D = D; this.G = D.G; this.nav = D.nav; this.body = body; this.anim = anim; this.doll = doll; this.pos = V(); this.vel = V(); this.want = V(); this.inp = { pos: this.pos, vel: this.vel, yaw: 0, aimYaw: 0, aimPitch: 0, aim: 0, crouch: 0, lean: 0, look: { yaw: 0, pitch: 0 }, high: 0, slack: 0, reload: -1, stumble: 0 }; this.path = []; this.gen = 0; this.goal = null; this.danger = 0; this.req = { out: [], cb: (p, len) => this.onPath(p, len), danger: 0 }; this.free = true; this.alive = false; this.stats = {}; this.kind = 'trooper'; this.girth = .33; this.big = false; this.eye = anim.eye; this.muzzle = anim.muzzle; anim.onStep = (p, v) => this.stepFx(p, v);
  }
  init(o) {
    Object.assign(this, { free: false, alive: true, dead: false, hp: TUNE.hp, squad: o.squad, mode: o.mode || 'guard', route: o.path || null, ri: 0, st: o.mode || 'guard', role: null, alerted: false, sees: false, seeAcc: 0, seeT: R() * .15, reactT: 0, aimT: 0, burst: 0, shotT: 0, burstN: 0, first: true, ammo: TUNE.mag, reloadT: -1, cover: null, hideT: 0, peekT: 0, thinkT: R() * .4, suppress: 0, dmgT: 0, down: 0, stag: 0, tokT: 0, glow: 2.4, pathOk: false, wait: rr(.5, 2.5), stuck: 0, prog: 0, px: 0, pz: 0, noPeek: 0, coverT: 0, bursts: 0, exposed: 0, hear: 0, hearYaw: 0, stepOut: 0, speedT: 0, yawT: 0, age: 0, strafe: R() < .5 ? 1 : -1, strafeT: 0, lookOff: 0, scan: R() * 9, bodyT: 0, charge: 0, searchT: 0, moveT: 0, stagV: 0, goal: null });
    let x = o.pos.x ?? o.pos[0], z = o.pos.z ?? o.pos[2]; const n = this.nav.near(x, z); if (n >= 0 && !this.nav.ok(x, z)) { x = this.nav.cx(n % this.nav.w); z = this.nav.cz((n / this.nav.w) | 0); } this.pos.set(x, 0, z); this.vel.set(0, 0, 0); this.yaw = this.yawT = o.yaw || 0; this.home = { x, z, yaw: this.yaw }; this.sawAt = -1; this.cancelPath();
    Object.assign(this.inp, { yaw: this.yaw, aimYaw: this.yaw, aimPitch: 0, aim: 0, crouch: 0, lean: 0, high: 0, slack: 0, reload: -1, stumble: 0 }); this.inp.look.yaw = this.yaw; this.anim.reset(this.pos, this.yaw); this.doll.active = false; this.stats = { cover: 0, move: 0, open: 0, shots: 0, hits: 0, stuck: 0, flank: 0, flankOk: 0, t: 0, idle: 0 };
    if (o.mode === 'alert') this.alertAt(this.D.player.x, this.D.player.z, rr(.1, .7), true);
  }
  stepFx(p, v) { if (v > .5) this.G.events.emit('enemy:step', { pos: p, enemy: this, speed: v }); }
  alert(pos) { if (this.alive) this.alertAt(pos.x, pos.z, rr(.2, .6)); }
  alertAt(x, z, delay = .4, quiet = false) { if (this.alerted) return; this.alerted = true; this.st = 'react'; this.reactT = delay; this.goal = null; this.D.known || this.D.spotted(x, z); if (!quiet) this.D.bark(this, 'spot', 1.2); this.cancelPath(); for (const e of this.D.list) if (e !== this && e.alive && !e.alerted && dist(e.pos.x, e.pos.z, this.pos.x, this.pos.z) < 26) e.alertAt(x, z, Math.min(.95, delay + rr(.15, .5)), true); }

  // ------------------------------------------------ damage
  damage(amount, i = {}) {
    if (!this.alive) return false; this.hp -= amount; const dir = i.dir || t1.set(0, 0, 1), k = clamp(amount / 38, .45, 1.7) * (i.force > 1 ? Math.min(1.4, i.force) : 1); this.dmgT = 3; const c = Math.cos(this.yaw), s = Math.sin(this.yaw), side = i.point ? Math.sign((i.point.x - this.pos.x) * c - (i.point.z - this.pos.z) * s) || 1 : 1; this.hitAcc = (this.hitAcc || 0) * Math.exp(-(this.age - (this.hitAt || 0)) * 5) + amount; this.hitAt = this.age;
    if (this.hp <= 0) { this.die(i, dir, amount); return true; }
    this.anim.hit(dir, i.part || 'torso', k, side); this.charge = 0; this.burst = 0; this.suppress = Math.min(3, this.suppress + .9); this.D.release(this, rr(.5, 1.1)); this.aimT = 0;
    const heavy = this.hitAcc > 58; this.stag = Math.max(this.stag, heavy ? .95 : .30); this.vel.x += dir.x * (heavy ? 2.7 : .75) * k; this.vel.z += dir.z * (heavy ? 2.7 : .75) * k; if (heavy && !this.down) { this.down = 1.05; this.reloadT = -1; }
    if (!this.alerted) { this.alertAt(this.pos.x - dir.x * 18, this.pos.z - dir.z * 18, .25); } if (this.D.known === false) this.D.spotted(this.pos.x - dir.x * 14, this.pos.z - dir.z * 14); this.D.bark(this, 'hurt', 1.4);
    if (this.st === 'peek' || this.st === 'out') this.duck(rr(1.1, 2)); else if (this.st === 'open') this.thinkT = 0; else if (this.st === 'move' && this.role === 'push' && this.hp < 55) { this.role = null; this.retreat(); } return false;
  }
  die(i, dir, amount) {
    this.alive = false; this.D.release(this); this.leaveCover(); this.role = null; this.bodyT = 0; this.sink = 0; this.goal = null; this.cancelPath(); this.req.dead = this.req.live; const pt = (i.point || t2.copy(this.pos).setY(1.2)); this.doll.start(this.prev, this.pdt || 1 / 60, this.vel, { dir: dir.clone(), point: pt.clone(), part: i.part || 'torso', power: clamp(.75 + amount / 70, .9, 2.1) * Math.min(1.5, Math.max(1, i.force || 1)) });
    this.G.events.emit('enemy:death', { enemy: this, pos: this.pos }); for (const e of this.D.list) if (e.alive && e !== this && dist(e.pos.x, e.pos.z, this.pos.x, this.pos.z) < 14) { this.D.bark(e, 'mandown', 2); e.suppress = Math.min(3, e.suppress + .5); break; }
  }

  // ------------------------------------------------ orders
  // Paths arrive frames later. Every order bumps `gen`; an answer to an older order is dropped, or asked again if there is a newer goal.
  go(x, z, speed, danger = 0) { if (!this.alive) return; this.goal = this.goal || V(); this.goal.set(x, 0, z); this.speedT = speed; this.danger = danger; this.cancelPath(); if (this.req.live) this.req.dead = false; else this.ask(); }
  cancelPath() { this.gen++; this.pathOk = false; this.path.length = 0; this.pathI = 0; }
  ask() { const r = this.req, g = this.goal; r.gen = this.gen; r.dead = false; r.x0 = this.pos.x; r.z0 = this.pos.z; r.x1 = g.x; r.z1 = g.z; r.danger = this.danger; r.big = this.big; this.nav.request(r); }
  onPath(p, len) {
    if (!this.alive || this.free || !this.goal) return; if (this.req.gen !== this.gen) { this.ask(); return; }
    if (!p) { if (this.st === 'move') { this.leaveCover(); this.role = null; this.open(); } else { this.goal = null; if (this.route) { this.ri = (this.ri + 1) % this.route.length; this.wait = 1; } } return; }
    for (let i = 0; i < p.length; i++) this.path.push(p[i]); this.pathOk = true; this.pathLen = len; this.prog = 0; this.px = this.pos.x; this.pz = this.pos.z; if (this.st === 'move') this.moveT = 0;
  }
  claim(c) { this.leaveCover(); if (!this.alive) return; this.cover = c; c.owner = this; } leaveCover() { if (this.cover) { if (this.cover.owner === this) this.cover.owner = null; this.cover.hot = 1; this.cover = null; } }
  toCover(c, speed, danger) { this.claim(c); this.st = 'move'; this.stepOut = 0; this.go(c.x, c.z, speed, danger); this.D.release(this); }
  seekCover(mode = 'hold', o) { const c = this.D.pick(this, mode, o); if (!c) return false; if (c === this.cover && this.st === 'cover') return true; this.toCover(c, TUNE.run, mode === 'retreat' ? 3 : 1.2); if (mode === 'hold') this.D.bark(this, 'cover', 3); return true; }
  startFlank(sx, sz) { const c = this.D.pick(this, 'flank', { sx, sz }); if (!c) return false; this.role = 'flank'; this.roleT = 0; this.stats.flank++; this.flankFrom = { x: sx, z: sz }; this.toCover(c, TUNE.run, 5.5); return true; }
  startPush() { const c = this.D.pick(this, 'push'); if (!c) return false; this.role = 'push'; this.roleT = 0; this.toCover(c, TUNE.creep + .9, .6); return true; }
  retreat() { if (!this.seekCover('retreat')) this.seekCover('hold', { leave: true }) || this.open(); }
  open() { this.st = 'open'; this.thinkT = rr(.5, 1); this.strafeT = 0; this.goal = null; this.cancelPath(); }
  duck(t) { this.st = 'cover'; this.hideT = t; this.stepOut = 0; this.charge = 0; this.burst = 0; this.aimT = 0; this.D.release(this); }

  // ------------------------------------------------ senses
  sense(dt) {
    const D = this.D, p = this.G.player, P = D.player; this.seeT -= dt; if (this.seeT > 0) return; const step = .13; this.seeT = step + R() * .03; this.sees = false; if (!p.alive) return; const e = this.eye, dx = P.x - e.x, dz = P.z - e.z, d = Math.hypot(dx, dz), a = Math.abs(wrap(Math.atan2(-dx, -dz) - this.anim.lookYaw - this.anim.yaw)), far = this.alerted ? 70 : 34, cone = this.alerted ? 1.75 : d < 4 ? 1.5 : .95;
    if (d < far && a < cone && (this.nav.los(e.x, e.y, e.z, P.x, P.eye - .08, P.z) || this.nav.los(e.x, e.y, e.z, P.x, P.eye - .62, P.z))) { if (this.alerted) { this.sees = true; if (this.sawAt < 0) this.sawAt = this.age; D.spotted(P.x, P.z); } else { this.seeAcc += step / lerp(.30, 1.5, clamp((d - 5) / 27, 0, 1)) * (p.crouch > .5 ? .55 : 1) * (a > .6 ? .5 : 1); if (this.seeAcc > .35) { this.hear = Math.max(this.hear, .5); this.hearYaw = Math.atan2(-dx, -dz); } if (this.seeAcc >= 1) { D.spotted(P.x, P.z); this.alertAt(P.x, P.z, rr(...TUNE.react)); } } } else this.seeAcc = Math.max(0, this.seeAcc - step * .4);
  }
  // can the rifle actually reach the player from where it is?
  clearShot() { const P = this.D.player, m = this.muzzle; return this.nav.los(m.x, m.y, m.z, P.x, P.eye - .30, P.z) || this.nav.los(m.x, m.y, m.z, P.x, P.eye - .05, P.z); }

  // ------------------------------------------------ think
  update(dt) {
    this.age += dt; this.stats.t += dt; const D = this.D, I = this.inp, P = D.player; this.tokT -= dt; this.dmgT = Math.max(0, this.dmgT - dt); this.suppress = Math.max(0, this.suppress - dt * .55); this.coverT += dt; this.moveT += dt; if (this.role) this.roleT += dt; if (this.cover) this.cover.hot = Math.max(0, this.cover.hot - dt * .1);
    this.sense(dt); let aim = 0, crouch = 0, lean = 0, high = 0, sp = 0; this.want.set(0, 0, 0); I.look.pitch = 0; let faceT = this.yawT, turn = 7;
    const kd = dist(this.pos.x, this.pos.z, D.kx, D.kz), ky = Math.atan2(-(D.kx - this.pos.x), -(D.kz - this.pos.z)), fresh = D.seenT < 3; if (this.reloadT >= 0) this.reload(dt);
    switch (this.st) {
      case 'guard': case 'patrol': {
        this.scan += dt; const turnTo = this.hear > 0 ? this.hearYaw : null; this.hear = Math.max(0, this.hear - dt); I.look.yaw = turnTo ?? this.yaw + Math.sin(this.scan * .42) * .65 + Math.sin(this.scan * 1.1) * .15;
        if (this.st === 'patrol' && this.route && !turnTo) { if (this.wait > 0) { this.wait -= dt; I.look.yaw = this.yaw + Math.sin(this.scan * .9) * .9; } else { if (!this.goal || (!this.pathOk && !this.req.live)) { const q = this.route[this.ri]; this.go(q[0], q[1], TUNE.walk); } if (this.follow(dt, .3)) { this.ri = (this.ri + 1) % this.route.length; this.wait = rr(1.2, 3.2); this.goal = null; this.cancelPath(); } sp = TUNE.walk; if (this.want.lengthSq() > .01) faceT = Math.atan2(-this.want.x, -this.want.z); turn = 3.2; } }
        else if (turnTo !== null) { faceT = turnTo; turn = 3.5; aim = .35; } else { this.wait -= dt; if (this.wait < 0) { this.wait = rr(3, 6.5); this.lookOff = rr(-.9, .9); } faceT = this.home.yaw + this.lookOff; turn = 1.6; } break;
      }
      case 'react': this.reactT -= dt; faceT = ky; turn = 9; aim = this.reactT < .25 ? 1 : .2; I.look.yaw = ky; if (this.reactT <= 0) this.firstMove(kd); break;
      case 'move': {
        const c = this.cover; this.stats.move += dt; const seesOk = this.sees && kd < 24, gunning = this.role === 'push' || (seesOk && kd < 13 && this.role !== 'flank'); sp = this.role === 'push' ? TUNE.creep + .7 : gunning ? 3.2 : TUNE.run; crouch = this.role === 'push' ? .30 : .12; if (this.role === 'flank' && !this.sees) { sp = kd < 11 ? 3.4 : TUNE.run; crouch = kd < 11 ? .3 : .12; }
        const done = this.pathOk && this.follow(dt, .22); if (this.want.lengthSq() > .01) faceT = Math.atan2(-this.want.x, -this.want.z); if (gunning && fresh) { faceT = ky; aim = 1; this.shootLogic(dt, .55, kd); } turn = 10; I.look.yaw = fresh ? ky : faceT; if (!this.pathOk) { sp = 0; faceT = fresh ? ky : faceT; if (fresh) aim = 1; crouch = .4; if (this.moveT > 1.5 && !this.req.live) { this.role = null; this.open(); } }
        if (this.role === 'flank') { // side/rear angle reached with a line of fire: take the shot instead of finishing the walk
          const ax = this.flankFrom.x - P.x, az = this.flankFrom.z - P.z, bx = this.pos.x - P.x, bz = this.pos.z - P.z, cs = (ax * bx + az * bz) / ((Math.hypot(ax, az) * Math.hypot(bx, bz)) || 1); if (this.sees && cs < .5 && kd < 17) { this.stats.flankOk++; this.role = 'ambush'; this.roleT = 0; this.open(); break; } if (this.sees && this.hp < 60 && this.dmgT > 2.5) { this.role = null; this.retreat(); break; } if (this.roleT > 16) this.role = null;
        }
        if (this.pathOk && this.stuckCheck(dt)) break; if (done) { if (c) { if (this.role === 'flank') this.stats.flankOk++; this.role = null; this.st = 'cover'; this.hideT = this.role === 'push' ? .1 : rr(.25, .8); this.coverT = 0; this.bursts = 0; this.noPeek = 0; this.exposed = 0; } else { this.role = null; this.st = 'search'; this.searchT = rr(1.6, 3); } }
        else if (c && kd < 5 && this.sees && this.role !== 'push') this.open(); break;
      }
      case 'cover': { // tucked in behind it
        const c = this.cover; if (!c) { this.open(); break; } this.stats.cover += dt; c.hot = Math.max(0, c.hot - dt); this.settle(c.x, c.z, 1.9); sp = 1; crouch = c.low ? 1 : this.suppress > .8 ? .55 : .16; high = 1; faceT = fresh ? ky : Math.atan2(-c.nx, -c.nz); turn = 7; I.look.yaw = ky; this.hideT -= dt;
        if (this.ammo <= TUNE.mag * .3 && this.reloadT < 0) { this.startReload(); } if (this.reloadT >= 0) { this.hideT = Math.max(this.hideT, .25); high = .2; }
        // cover blown: the player has a line to where I am hiding
        if (this.sees && !this.coverHolds(c)) this.exposed += dt; else this.exposed = Math.max(0, this.exposed - dt * 2); if (this.exposed > .32) { this.exposed = 0; this.flanked(kd); break; }
        if (this.suppress > 2.2 && this.coverT > 3 && R() < dt * .5) { this.suppress = 1; if (this.seekCover('hold', { leave: true })) break; }
        if (this.hideT <= 0) this.decide(kd, c); break;
      }
      case 'out': case 'peek': {
        const c = this.cover; if (!c) { this.open(); break; } this.stats.cover += dt; this.peekT += dt; crouch = c.low ? .10 : .22; lean = c.side * .8; aim = 1; faceT = ky; turn = 11; I.look.yaw = ky; sp = 1; if (c.side) this.settle(c.px, c.pz, 2.3); else this.settle(c.x, c.z, 1.6); const ready = !c.side || dist(this.pos.x, this.pos.z, c.px, c.pz) < .22;
        if (this.st === 'out') { if (ready && this.peekT > .28) { this.st = 'peek'; this.peekT = 0; } else if (this.peekT > 1.6) this.duck(.5); break; }
        if (this.suppress > 1.7) { this.duck(rr(1.2, 2.2)); break; } const r = this.shootLogic(dt, 1, kd); if (r === 'done') { this.bursts++; if (R() < .42 && this.ammo > 5 && this.suppress < .5 && this.peekT < 3.2) { this.aimT = -rr(.15, .4); } else this.duck(rr(.7, 1.9)); this.noPeek = 0; } else if (r === 'blind' && this.peekT > 1.1) { this.noPeek++; this.duck(rr(.3, .8)); } else if (this.peekT > 4.5) this.duck(rr(.5, 1.2)); break;
      }
      case 'open': { // caught without cover, flank ambush, or in the player's face: keep moving, keep firing
        this.stats.open += dt; aim = fresh ? 1 : .5; faceT = ky; turn = 11; I.look.yaw = ky; crouch = .22; this.thinkT -= dt; this.strafeT -= dt; if (this.strafeT <= 0) { this.strafeT = rr(.7, 1.5); this.strafe = -this.strafe; } if (this.ammo <= 0 && this.reloadT < 0) this.startReload();
        const s = this.strafe, ux = -Math.cos(ky) * s, uz = Math.sin(ky) * s, fw = kd < 5.5 ? -.9 : kd > 13 ? .55 : 0, fx = -Math.sin(ky) * fw, fz = -Math.cos(ky) * fw; const wx = ux * .8 + fx, wz = uz * .8 + fz; if (this.nav.ok(this.pos.x + wx * .8, this.pos.z + wz * .8)) this.want.set(wx, 0, wz).normalize(); else { this.strafe = -s; this.strafeT = rr(.6, 1.1); } sp = this.charge > .1 || this.burst > 0 ? 1.2 : 2.3;
        this.shootLogic(dt, this.role === 'ambush' ? .9 : .7, kd); if (this.role === 'ambush' && this.roleT > 5) this.role = null; if (this.thinkT <= 0) { this.thinkT = rr(.8, 1.4); if (!this.sees && D.seenT > 2.5) { this.role = null; if (!this.seekCover('hold')) this.search(); } else if (this.role !== 'ambush' || this.dmgT > 2) { this.role = null; this.seekCover(this.hp < 50 ? 'retreat' : 'hold', { leave: true }); } } break;
      }
      case 'search': { this.stats.open += dt; this.searchT -= dt; aim = .85; crouch = .15; this.scan += dt; faceT = this.yawT; I.look.yaw = this.yaw + Math.sin(this.scan * 1.4) * .9; sp = 2.2; if (this.sees) { this.open(); this.thinkT = .2; break; } if (this.goal && (this.pathOk || this.req.live)) { if (this.pathOk && this.follow(dt, .4)) { this.goal = null; this.cancelPath(); this.searchT = rr(1.2, 2.6); } if (this.pathOk) this.stuckCheck(dt); if (this.want.lengthSq() > .01) faceT = Math.atan2(-this.want.x, -this.want.z); } else if (this.searchT <= 0) this.search(); else faceT = this.yaw + Math.sin(this.scan * .8) * .4; break; }
    }
    // ---- stagger overrides intent but not physics, so the feet stumble with the body
    if (this.stag > 0) { this.stag -= dt; aim = Math.min(aim, this.down > 0 ? 0 : .55); this.want.multiplyScalar(this.down > 0 ? 0 : .35); lean = 0; } if (this.down > 0) { this.down -= dt; crouch = Math.max(crouch, .52); high = 0; if (this.down <= 0 && this.st !== 'move') this.hp < 60 ? this.retreat() : this.seekCover('hold') || this.open(); }
    I.slack = this.down > 0 ? 1 : 0; I.stumble = this.down > 0 ? Math.sin(Math.min(1, this.down / .9) * Math.PI) : 0; if (this.reloadT >= 0) aim = 0;
    // ---- steering
    const sl = this.stag > 0 ? 3.4 : 9, cl = this.nav.clearAt(this.pos.x, this.pos.z), room = cl < .8 ? .85 : 1.25; // single file through doors
    let wx = this.want.x * sp, wz = this.want.z * sp; for (const e of D.list) if (e !== this && e.alive) { const dx = this.pos.x - e.pos.x, dz = this.pos.z - e.pos.z, d = Math.hypot(dx, dz); const G1 = e.big ? 1.7 : room; if (d < G1 && d > 1e-3) { const f = (G1 - d) * 2.6; wx += dx / d * f + (sp > .5 ? -dz / d * f * .6 : 0); wz += dz / d * f + (sp > .5 ? dx / d * f * .6 : 0); const G2 = e.big ? .95 : .66; if (d < G2) { const q = (G2 - d) * (e.big ? 1 : .5); this.pos.x += dx / d * q; this.pos.z += dz / d * q; } } } { const dx = this.pos.x - P.x, dz = this.pos.z - P.z, d = Math.hypot(dx, dz); if (d < 1 && d > 1e-3) { wx += dx / d * (1 - d) * 5; wz += dz / d * (1 - d) * 5; } }
    const dead = Math.hypot(wx, wz) < .12; this.vel.x = damp(this.vel.x, dead ? 0 : wx, sl, dt); this.vel.z = damp(this.vel.z, dead ? 0 : wz, sl, dt); if (dead && this.vel.lengthSq() < .004) this.vel.set(0, 0, 0); this.advance(dt, .33);
    // ---- facing + aim
    this.yawT = faceT; const dy = wrap(faceT - this.yaw), mx = turn * dt; this.yaw += clamp(dy * (1 - Math.exp(-turn * 1.6 * dt)), -mx, mx); if (aim > .3 && this.barrelBlocked(dt, .92)) { aim = 0; high = 1; } I.yaw = this.yaw; I.aim = aim; I.crouch = crouch; I.lean = lean; I.high = high * (aim < .5 ? 1 : 0); const m = this.muzzle, ty = fresh ? (this.sees ? P.eye - .28 : 1.3) : 1.35, tx = this.sees ? P.x : D.kx, tz = this.sees ? P.z : D.kz, ad = Math.max(1.2, dist(tx, tz, this.pos.x, this.pos.z)); let ay = aim > .4 && this.alerted && this.st !== 'search' ? Math.atan2(-(tx - this.anim.gunW.x), -(tz - this.anim.gunW.z)) : this.yaw; ay = this.yaw + clamp(wrap(ay - this.yaw), -.75, .75); this.aimYaw = this.aimYaw === undefined || aim < .3 ? ay : this.aimYaw + wrap(ay - this.aimYaw) * (1 - Math.exp(-13 * dt)); I.aimYaw = this.aimYaw; I.aimPitch = aim > .4 && this.alerted && this.st !== 'search' ? Math.atan2(ty - 1.42 * (1 - .28 * this.anim.crouch), ad) : -.05; I.look.pitch = this.alerted ? I.aimPitch * .8 : -.04;
    // ---- glow: steady ember, hard flare before a burst
    const g = this.burst > 0 ? 8 : this.charge > 0 ? lerp(4, 15, this.charge) : this.alerted ? 3.6 : 2.4; this.glow = damp(this.glow, this.stag > .1 ? 1 + R() * 5 : g, 18, dt); this.body.glow(this.glow);
  }
  firstMove(kd) { if (kd < 7 && this.sees) { this.open(); return; } if (!this.seekCover('hold')) this.open(); }
  coverHolds(c) { const P = this.D.player; return !this.nav.los(P.x, P.eye, P.z, this.pos.x, c.low ? .74 : 1.15, this.pos.z); }
  flanked(kd) { this.D.bark(this, 'hurt', 2); this.leaveCover(); if (kd < 9 || R() < .35) { this.open(); this.thinkT = rr(.6, 1.1); this.tokT = 0; } else if (!this.seekCover('hold', { leave: true })) this.open(); }
  decide(kd, c) {
    const D = this.D; if (this.noPeek >= 2 || (this.coverT > 9 && this.bursts >= 3 && R() < .5) || (kd > 27 && D.known)) { this.noPeek = 0; this.coverT = 0; this.bursts = 0; if (D.seenT > 7 && R() < .5) { this.leaveCover(); this.search(); return; } if (this.seekCover(kd > 20 || D.seenT > 4 ? 'push' : 'hold', { leave: true })) return; if (D.seenT > 4) { this.leaveCover(); this.search(); return; } }
    if (!D.token(this)) { this.hideT = rr(.25, .7); if (R() < .18 && c.low) { this.hideT = .5; } return; } this.st = 'out'; this.peekT = 0; this.aimT = 0; this.charge = 0; this.first = this.first || D.seenT > 5;
  }
  search() { const D = this.D; this.st = 'search'; if (D.seenT > 9) D.bark(this, 'lost', 6); for (let k = 0; k < 8; k++) { const a = R() * 6.28, r = rr(1, 3 + Math.min(9, D.seenT * .6)), x = D.kx + Math.cos(a) * r, z = D.kz + Math.sin(a) * r; if (this.nav.ok(x, z)) { this.go(x, z, 2.2, .3); return; } } this.searchT = .5; }
  settle(x, z, sp) { const dx = x - this.pos.x, dz = z - this.pos.z, d = Math.hypot(dx, dz); if (d < .05) return; const v = Math.min(sp, d * 7); this.want.set(dx / d * v, 0, dz / d * v); } // want is in m/s here (callers set sp = 1)
  follow(dt, eps) { // steer along the string-pulled path. true when arrived
    const p = this.path; let i = this.pathI || 0; const n = p.length; if (i >= n) return true; const last = i + 2 >= n, x = p[i], z = p[i + 1], dx = x - this.pos.x, dz = z - this.pos.z, d = Math.hypot(dx, dz); if (d < (last ? eps : .45) || (!last && d < 1.6 && this.nav.line(this.pos.x, this.pos.z, p[i + 2], p[i + 3], this.big))) { this.pathI = i + 2; if (last) return true; return this.follow(dt, eps); } this.want.set(dx / d, 0, dz / d); if (last && d < 1) this.want.multiplyScalar(clamp(d * 1.3, .35, 1)); return false;
  }
  // move, then get pushed out of anything solid
  advance(dt, girth) { const ox = this.pos.x, oz = this.pos.z; this.pos.x += this.vel.x * dt; this.pos.z += this.vel.z * dt; if (collide(this.G.physics, this.pos, girth)) { this.vel.x = (this.pos.x - ox) / dt; this.vel.z = (this.pos.z - oz) / dt; this.vel.clampLength(0, 6); } }
  // Is there a wall where the barrel would be? Then he carries it high. Without this, rifles poke through thin cabin walls and fire on the far side.
  barrelBlocked(dt, len) { if ((this.brlT = (this.brlT || 0) - dt) > 0) return this.blocked; this.brlT = .09; const a = this.aimYaw ?? this.yaw, y = this.big ? 1.22 : 1.42 * (1 - .28 * this.anim.crouch), p = this.inp.aimPitch, c = Math.cos(p) * len; this.blocked = !this.nav.los(this.pos.x, y, this.pos.z, this.pos.x - Math.sin(a) * c, y + Math.sin(p) * len, this.pos.z - Math.cos(a) * c); if (this.blocked) this.brlT = .3; return this.blocked; }
  // last check before a round leaves: nothing between his chest and the muzzle
  bore() { const m = this.muzzle; return this.nav.los(this.pos.x, m.y, this.pos.z, m.x, m.y, m.z); }
  stuckCheck(dt) { this.prog += dt; if (this.prog < .8) return false; const m = dist(this.pos.x, this.pos.z, this.px, this.pz); this.prog = 0; this.px = this.pos.x; this.pz = this.pos.z; if (m > .3 || this.stag > 0) { this.stuck = 0; return false; } this.stats.stuck++; if (++this.stuck < 3 && this.goal) { const g = this.goal; this.go(g.x, g.z, this.speedT, this.danger); return true; } this.stuck = 0; this.leaveCover(); this.role = null; this.open(); return true; }
  startReload() { this.reloadT = 0; this.D.bark(this, 'reload', 1.5); this.charge = 0; this.burst = 0; this.D.release(this); }
  reload(dt) { this.reloadT += dt / 2.3; this.inp.reload = this.reloadT; if (this.reloadT >= 1) { this.reloadT = -1; this.inp.reload = -1; this.ammo = TUNE.mag; } }

  // telegraph -> burst. scale lowers accuracy when moving. returns 'done' | 'blind' | 'busy'
  shootLogic(dt, scale, kd) {
    const D = this.D, I = this.inp; if (this.reloadT >= 0 || this.stag > .05 || !this.G.player.alive) { this.charge = 0; return 'busy'; } if (this.ammo <= 0) { this.startReload(); return 'done'; }
    if (this.burst > 0) { this.shotT -= dt; while (this.shotT <= 0 && this.burst > 0) { this.shotT += 60 / TUNE.rpm; this.burst--; this.fire(scale, kd); } if (this.burst <= 0) { this.charge = 0; this.first = false; this.aimT = -rr(.45, 1.1); D.release(this, rr(.35, 1.0)); return 'done'; } return 'busy'; }
    this.aimT += dt; const on = this.anim.aimW > .86 && Math.abs(wrap(Math.atan2(-this.anim.muzzleDir.x, -this.anim.muzzleDir.z) - Math.atan2(-(D.player.x - this.muzzle.x), -(D.player.z - this.muzzle.z)))) < .11; if (!this.sees || this.aimT < 0 || !on) { this.charge = Math.max(0, this.charge - dt * 3); return this.sees ? 'busy' : 'blind'; } if ((this.chkT = (this.chkT || 0) - dt) <= 0) { this.chkT = .12; this.shotOk = this.clearShot(); } if (!this.shotOk) { this.charge = 0; return 'blind'; } if (!D.token(this)) { this.charge = 0; return 'busy'; }
    this.charge += dt / (TUNE.telegraph * (this.first ? 1.25 : 1)); if (this.charge >= 1) { this.charge = 1; this.burst = this.burstN = 3 + Math.floor(R() * 3); this.shotT = 0; this.hitP = (this.first ? TUNE.firstHit : TUNE.baseHit) * this.D.mercy; } return 'busy';
  }
  fire(scale, kd) {
    if (!this.bore()) { this.burst = 0; return; } const P = this.D.player, pl = this.G.player, m = this.muzzle; const far = 1 - clamp((kd - 7) / TUNE.far, 0, .72), spd = 1 / (1 + (P.speed / 4.6) ** 1.6 * .9), grace = this.age - this.sawAt < TUNE.grace, p = grace ? 0 : this.hitP * scale * far * spd * (1 + .12 * (this.burstN - this.burst)); this.ammo--; this.stats.shots++; const hit = R() < p, lx = P.z - m.z, lz = -(P.x - m.x), l = Math.hypot(lx, lz) || 1; // misses are thrown wide on purpose so they crack past the head instead of through it
    if (hit) aimP.set(P.x + lx / l * rr(-.14, .14), P.eye - rr(.12, .62), P.z + lz / l * rr(-.14, .14)); else { const o = (R() < .5 ? -1 : 1) * rr(grace ? .7 : .44, this.first || grace ? 1.5 : 1.0); aimP.set(P.x + lx / l * o, P.eye + rr(-.75, .35), P.z + lz / l * o); }
    const dir = V().subVectors(aimP, m).normalize(), org = m.clone(); this.anim.shot(); this.G.events.emit('enemy:fire', { enemy: this, pos: org, dir }); const h = pl.health; this.G.combat.fire({ origin: org, dir, source: this, damage: TUNE.dmg, muzzle: org, range: 90 }); if (pl.health < h) this.stats.hits++;
  }
}
