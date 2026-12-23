// The Breakwater: slow storm-door heavy with a drum gun. Uses the contractor's rig, animator and senses, but none of his cover play.
// He walks at you, sounds his horn, fires one long burst that swings after you, walks again, and now and then has to change the drum.
// Plates (door, padL, padR, visor) soak damage until they tear off; the hot spots behind them, and the furnace on his back, are where he is soft.
import * as THREE from 'three';
import { Enemy, TUNE } from './ai.js';
import { damp, wrap } from './pose.js';
import { B } from './rig.js';
const { clamp, lerp } = THREE.MathUtils, R = Math.random, rr = (a, b) => a + (b - a) * R(), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), gauss = () => (R() + R() + R() - 1.5) * .82;
const t1 = V(), t2 = V(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), UP = V(0, 1, 0);
export const HEAVY = {
  hp: 2300, plate: { door: 430, padL: 260, padR: 240, visor: 200 }, leak: .12, soft: .45, limb: .30, open: 1.5,
  walk: 1.35, creep: .55, girth: .50, range: 24, near: 4.5, windup: 1.35, burst: [2.3, 3.1], rest: [1.2, 1.9], rpm: 500, dmg: 6, spread: .030, sweep: .30, track: .62, mag: 72, reload: 3.6,
  stagger: 1.5, staggerGap: 3.4, weakStagger: 330, bash: { reach: 2.15, wind: .6, dmg: 26, gap: 2.6 },
};
// armour that can come off: one bone each. Attached plates follow their parent and rattle when hit; torn ones fly, land and stay on the floor.
export class Plates {
  constructor(rig, anim, ph) {
    this.an = anim; this.ph = ph; this.S = rig.s; this.off = 0; this.list = Object.entries(rig.spec.plates).map(([name, a]) => { const bone = rig.names.indexOf(name), par = B[a[0]]; return { name, bone, par, o: V().subVectors(rig.bind[bone], rig.bind[par]), n: name === 'padL' ? V(-1, 0, 0) : name === 'padR' ? V(1, 0, 0) : V(0, 0, -1), on: true, p: V(), v: V(), q: new THREE.Quaternion(), w: V(), sh: V(), sv: V(), rest: 0 }; }); for (const p of this.list) if (p.name === 'door') p.o.add(t1.set(0, .012, -.022)); this.by = Object.fromEntries(this.list.map(p => [p.name, p]));
  }
  reset() { this.off = 0; for (const p of this.list) { p.on = true; p.rest = 0; p.sh.set(0, 0, 0); p.sv.set(0, 0, 0); } this.an.body.sphere.radius = 1.3; }
  rattle(name, k) { const p = this.by[name]; if (p?.on) p.sv.set(rr(-1, 1), rr(-1, 1), rr(-1, 1)).multiplyScalar(1.6 * k); }
  tear(name, dir, k = 1) {
    const p = this.by[name]; if (!p?.on) return false; const { P, Q } = this.an; p.on = false; this.off++; p.p.copy(P[p.bone]); p.q.copy(Q[p.bone]); t1.copy(p.n).applyQuaternion(Q[p.par]); p.v.copy(t1).multiplyScalar(2.6 * k).addScaledVector(dir, -.4); p.v.y = 1.5 * k + R() * .6; p.v.x += rr(-.5, .5); p.v.z += rr(-.5, .5); p.w.set(rr(-5, 5), rr(-3, 3), rr(-5, 5)); p.rest = 0; return true;
  }
  update(dt) {
    const { P, Q } = this.an, S = this.S; let far = 0; for (const p of this.list) {
      if (p.on) { P[p.bone].copy(p.o).applyQuaternion(Q[p.par]).add(P[p.par]); Q[p.bone].copy(Q[p.par]); if (p.sv.lengthSq() + p.sh.lengthSq() > 1e-6) { for (let n = Math.ceil(dt / .009), h = dt / n; n-- > 0;) { p.sv.addScaledVector(p.sh, -900 * h).multiplyScalar(1 - 16 * h); p.sh.addScaledVector(p.sv, h); } q1.set(p.sh.x, p.sh.y, p.sh.z, 1).normalize(); Q[p.bone].multiply(q1); } continue; }
      if (p.rest < .5) {
        p.v.y -= 9.8 / S * dt; const ox = p.p.x, oz = p.p.z; p.p.addScaledVector(p.v, dt); const wx = p.p.x * S, wy = p.p.y * S, wz = p.p.z * S; let fl = .035;
        for (const b of this.ph.near(wx, wz)) { const dx = wx - b.x, dz = wz - b.z, lx = Math.abs(dx * b.c - dz * b.s) - b.hx, lz = Math.abs(dx * b.s + dz * b.c) - b.hz; if (lx > .12 || lz > .12 || wy < b.y - b.hy) continue; if (wy > b.y + b.hy - .12 && lx < 0 && lz < 0) fl = Math.max(fl, (b.y + b.hy) / S + .035); else if (wy < b.y + b.hy) { p.p.x = ox; p.p.z = oz; p.v.x *= -.3; p.v.z *= -.3; } }
        q1.set(p.w.x * dt * .5, p.w.y * dt * .5, p.w.z * dt * .5, 1).normalize(); p.q.premultiply(q1);
        if (p.p.y < fl) { p.p.y = fl; if (p.v.y < -1.2) { p.v.y *= -.28; p.w.multiplyScalar(.6); } else p.v.y = 0; const f = Math.exp(-9 * dt); p.v.x *= f; p.v.z *= f; p.w.multiplyScalar(f); t1.copy(p.n).applyQuaternion(p.q); t2.set(0, t1.y < -.2 ? -1 : 1, 0); q1.setFromUnitVectors(t1, t2); q2.identity().slerp(q1, 1 - Math.exp(-11 * dt)); p.q.premultiply(q2); p.rest = Math.abs(p.v.x) + Math.abs(p.v.z) < .05 && Math.abs(t1.y) > .995 ? p.rest + dt : 0; }
      }
      P[p.bone].copy(p.p); Q[p.bone].copy(p.q); far = Math.max(far, p.p.distanceTo(P[0]));
    } this.an.body.sphere.radius = Math.max(1.3, far + .4);
  }
}
// [from bone, to bone, radius from, radius to, zone]. Man space. door / tank are the two sides of the chest capsules.
export const CAPS = [[B.head, B.head, .150, .150, 'visor'], [B.hips, B.chest, .22, .235, 'body'], [B.chest, B.neck, .25, .20, 'chest'], [B.uarmL, B.uarmL, .185, .185, 'padL'], [B.uarmR, B.uarmR, .185, .185, 'padR'], [B.uarmL, B.farmL, .105, .09, 'arm'], [B.farmL, B.handL, .09, .07, 'arm'], [B.uarmR, B.farmR, .105, .09, 'arm'], [B.farmR, B.handR, .09, .07, 'arm'], [B.thighL, B.shinL, .15, .12, 'leg'], [B.shinL, B.footL, .125, .10, 'leg'], [B.thighR, B.shinR, .15, .12, 'leg'], [B.shinR, B.footR, .125, .10, 'leg']];

export class Heavy extends Enemy {
  constructor(D, body, anim, doll) { super(D, body, anim, doll); this.kind = 'heavy'; this.girth = HEAVY.girth; this.big = true; this.plates = anim.plates = new Plates(body.rig, anim, D.G.physics); this.ph = {}; }
  init(o) {
    this.plates.reset(); super.init(o); Object.assign(this, { hp: HEAVY.hp, role: 'heavy', ammo: HEAVY.mag, zone: 'body', phase: this.alerted ? 'react' : 'idle', rest: rr(.4, 1), windT: 0, burstT: 0, swing: 0, bashT: -1, bashCd: 1, stagCd: 0, weakAcc: 0, goT: 0, lookT: 0, roam: 0, softT: 0, heat: 2 }); for (const k in HEAVY.plate) this.ph[k] = HEAVY.plate[k]; this.armour = 1; this.lastHit = null;
  }
  stepFx(p, v) { if (v < .4) return; this.G.events.emit('enemy:step', { pos: p, enemy: this, speed: v, heavy: true }); const d = p.distanceTo(this.G.player.pos); if (d < 9 && this.G.player.alive) this.G.player.addTrauma(.16 * (1 - d / 9)); }
  open() { this.st = 'open'; this.goal = null; this.goT = 0; this.cancelPath(); }
  // what the bullet meets. Called by raycast: turns a capsule and a hit point into a zone and the part name combat.js understands ('head' doubles damage and rings the head-hit marker)
  zoneAt(z, p, d) {
    if (z === 'chest' || z === 'body') { const Q = this.body.Q[B.chest], P = this.body.P[B.chest]; t1.copy(p).sub(P).applyQuaternion(q1.copy(Q).invert()); if (z === 'chest' || t1.y > -.20) z = t1.z > .10 && Math.abs(t1.x) < .20 ? 'tank' : t1.z < .02 && Math.abs(t1.x) < .235 ? 'door' : 'body'; }
    if (z === 'visor') { t1.set(0, 0, -1).applyQuaternion(this.body.Q[B.head]); if (t1.dot(d) > -.25) z = 'helm'; }
    this.zone = z; return this.weak(z) ? 'head' : z === 'arm' || z === 'leg' ? 'limb' : 'torso';
  }
  weak(z) { return z === 'tank' || (z in HEAVY.plate && !this.plates.by[z].on); }
  damage(amount, i = {}) {
    if (!this.alive) return false; const z = i.zone || this.zone, E = this.G.events, dir = i.dir || t2.set(0, 0, 1), H = HEAVY; this.hitAt = this.age; this.dmgT = 3; let kind = 'armour', out;
    if (this.weak(z)) { kind = 'weak'; out = amount; this.weakAcc += amount; this.softT = .16; }
    else if (z in H.plate) { this.ph[z] -= amount; out = amount * H.leak; this.plates.rattle(z, 1); }
    else out = amount * (z === 'arm' || z === 'leg' ? H.limb : z === 'helm' ? .35 : H.soft);
    if (this.phase === 'reload') out *= H.open; this.hp -= out; this.lastHit = { zone: z, kind }; this.armour = Math.max(0, this.hp / H.hp);
    this.anim.hit(dir, 'torso', clamp(out / 160, .04, .34), 1);
    if (this.hp <= 0) { this.die(i, dir, amount); return true; }
    if (z in H.plate && this.plates.by[z].on && this.ph[z] <= 0) { this.plates.tear(z, dir); E.emit('heavy:plate', { enemy: this, pos: (i.point || this.pos).clone(), part: z }); this.stagger(1, true); this.weakAcc = 0; }
    else if (this.weakAcc > H.weakStagger && this.stagCd <= 0) { this.weakAcc = 0; this.stagger(.85); }
    if (!this.alerted) this.alertAt(this.pos.x - dir.x * 18, this.pos.z - dir.z * 18, .3); if (!this.D.known) this.D.spotted(this.pos.x - dir.x * 14, this.pos.z - dir.z * 14); if (!this.sees && this.D.seenT > 1) { this.D.kx = this.pos.x - dir.x * 12; this.D.kz = this.pos.z - dir.z * 12; } return false;
  }
  stagger(k, force) { if (this.stag > .3 && !force) return; this.stag = this.stagT = HEAVY.stagger * k; this.stagCd = HEAVY.staggerGap; this.charge = 0; this.bashT = -1; if (this.phase !== 'reload') { this.phase = 'walk'; this.rest = this.stag + rr(.5, .9); } this.G.events.emit('heavy:stagger', { enemy: this, pos: this.pos.clone(), dur: this.stag }); this.D.heavyFire = null; }
  die(i, dir, amount) { if (this.D.heavyFire === this) this.D.heavyFire = null; for (const p of this.plates.list) this.plates.tear(p.name, dir, .8 + R() * .4); super.die({ ...i, force: .5, part: 'torso' }, dir, 20); this.heat = 0; }

  update(dt) {
    const D = this.D, I = this.inp, P = D.player, H = HEAVY, pl = this.G.player; this.age += dt; this.stats.t += dt; this.dmgT = Math.max(0, this.dmgT - dt); this.stagCd -= dt; this.bashCd -= dt; this.softT -= dt; this.weakAcc = Math.max(0, this.weakAcc - 25 * dt); this.moveT += dt; this.sense(dt);
    const kd = Math.hypot(this.pos.x - D.kx, this.pos.z - D.kz), ky = Math.atan2(-(D.kx - this.pos.x), -(D.kz - this.pos.z)), fresh = D.seenT < 4; let aim = 0, sp = 0, faceT = this.yawT, turn = 1.9, crouch = .10; this.want.set(0, 0, 0); I.look.yaw = this.alerted ? ky : this.yaw; I.reload = -1; I.slack = 0; I.stumble = 0;
    if (!this.alerted) { // on watch: a slow lighthouse sweep
      this.scan += dt; const t = this.hear > 0 ? this.hearYaw : null; this.hear = Math.max(0, this.hear - dt); faceT = t ?? this.home.yaw + Math.sin(this.scan * .3) * .5; turn = 1.1; I.look.yaw = faceT + Math.sin(this.scan * .55) * .5;
    } else if (this.stag > 0) { this.stag -= dt; const k = Math.sin(clamp(this.stag / this.stagT, 0, 1) * Math.PI); I.slack = k; I.stumble = k * .75; crouch = .35 * k + .1; faceT = this.yaw; this.want.set(Math.sin(this.yaw), 0, Math.cos(this.yaw)); sp = k > .6 && this.stag > this.stagT * .5 ? .7 : 0; if (this.stag <= 0) this.st = 'open'; }
    else {
      if (this.st === 'react') { this.reactT -= dt; if (this.reactT <= 0) { this.st = 'open'; this.phase = 'walk'; } } faceT = ky; aim = fresh ? 1 : .55;
      switch (this.phase) {
        case 'reload': { this.reloadT += dt / H.reload; aim = 0; I.reload = this.reloadT; crouch = .30; if (this.reloadT >= 1) { this.reloadT = -1; this.ammo = H.mag; this.phase = 'walk'; this.rest = rr(.3, .7); } break; }
        case 'wind': { this.windT += dt; this.charge = Math.min(1, this.windT / H.windup); crouch = .24; turn = 1.5; if (this.windT >= H.windup) { this.phase = 'burst'; this.burstT = rr(...H.burst); this.shotT = 0; this.swing = H.sweep * (R() < .5 ? -1 : 1); this.fireYaw = this.anim.aimW > .5 ? Math.atan2(-this.anim.muzzleDir.x, -this.anim.muzzleDir.z) : this.yaw; } break; }
        case 'burst': {
          this.burstT -= dt; crouch = .20; this.swing *= Math.exp(-2.6 * dt); const m = this.muzzle, tx = this.sees ? P.x : D.kx, tz = this.sees ? P.z : D.kz, want = Math.atan2(-(tx - m.x), -(tz - m.z)) + this.swing; this.fireYaw += clamp(wrap(want - this.fireYaw) * 6 * dt, -H.track * dt, H.track * dt); faceT = this.fireYaw; turn = 2.4; if (kd > 7) { this.want.set(-Math.sin(ky), 0, -Math.cos(ky)); sp = H.creep; }
          this.shotT -= dt; while (this.shotT <= 0 && this.ammo > 0) { this.shotT += 60 / H.rpm; this.round(kd); } if (this.burstT <= 0 || this.ammo <= 0 || !pl.alive || (D.seenT > 1.6 && this.burstT < 1.4)) this.endBurst(); break;
        }
        case 'bash': { this.bashT += dt; crouch = .22; turn = 2.6; if (this.bashT > .28 && this.bashT < H.bash.wind) { this.want.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)); sp = 1.6; } if (!this.hitDone && this.bashT >= H.bash.wind) { this.hitDone = true; this.anim.recoil.v.z -= 3.4; const f = Math.abs(wrap(ky - this.yaw)); if (pl.alive && kd < H.bash.reach && f < .8 && Math.abs(pl.pos.y - this.pos.y) < 1.4) { const v = pl.vel; v.x += -Math.sin(ky) * 7; v.z += -Math.cos(ky) * 7; pl.damage(H.bash.dmg, this.pos.clone()); this.G.events.emit('heavy:bash', { enemy: this, pos: pl.pos.clone() }); } } if (this.bashT > H.bash.wind + .45) { this.bashT = -1; this.phase = 'walk'; this.bashCd = H.bash.gap; this.rest = Math.max(this.rest, .4); } break; }
        default: this.hunt(dt, kd, ky, fresh); if (this.want.lengthSq() > .01) { sp = this.sees && kd < 9 ? H.walk * .7 : H.walk; if (!this.sees && !fresh) { faceT = Math.atan2(-this.want.x, -this.want.z); I.look.yaw = faceT + Math.sin(this.age * 1.1) * .5; } else if (!this.sees) faceT = Math.atan2(-this.want.x, -this.want.z); }
      }
    }
    if (this.lintel()) crouch = Math.max(crouch, .62); // his horn is taller than the crew deck's doors
    // ---- steering
    let wx = this.want.x * sp, wz = this.want.z * sp; for (const e of D.list) if (e !== this && e.alive && e.big) { const dx = this.pos.x - e.pos.x, dz = this.pos.z - e.pos.z, d = Math.hypot(dx, dz); if (d < 1.9 && d > .01) { const f = (1.9 - d) * 1.6; wx += (dx - dz * .5) / d * f; wz += (dz + dx * .5) / d * f; } } { const dx = this.pos.x - P.x, dz = this.pos.z - P.z, d = Math.hypot(dx, dz); if (d < 1.15 && d > .01 && this.phase !== 'bash') { wx += dx / d * (1.15 - d) * 4; wz += dz / d * (1.15 - d) * 4; } }
    const dead = Math.hypot(wx, wz) < .08; this.vel.x = damp(this.vel.x, dead ? 0 : wx, 4.5, dt); this.vel.z = damp(this.vel.z, dead ? 0 : wz, 4.5, dt); if (dead && this.vel.lengthSq() < .003) this.vel.set(0, 0, 0); this.advance(dt, H.girth);
    // ---- facing and aim. While he fires, the barrel goes where it is swung, not where you are
    this.yawT = faceT; const dy = wrap(faceT - this.yaw); this.yaw += clamp(dy * (1 - Math.exp(-4 * dt)), -turn * dt, turn * dt); const m = this.muzzle, tx = this.sees ? P.x : D.kx, tz = this.sees ? P.z : D.kz, ty = this.sees ? P.eye - .42 : 1.15, blk = this.barrelBlocked(dt, 1.30); if (blk && this.phase === 'wind') this.charge = Math.min(this.charge, .9);
    let ay = this.phase === 'burst' ? this.fireYaw : this.alerted && aim > .4 ? Math.atan2(-(tx - this.anim.gunW.x), -(tz - this.anim.gunW.z)) : this.yaw; ay = this.yaw + clamp(wrap(ay - this.yaw), -.8, .8); this.aimYaw = this.aimYaw === undefined || aim < .3 ? ay : this.aimYaw + wrap(ay - this.aimYaw) * (1 - Math.exp(-(this.phase === 'burst' ? 26 : 7) * dt));
    const pit = Math.atan2(ty - m.y, Math.max(1.4, Math.hypot(tx - m.x, tz - m.z))); this.aimP = damp(this.aimP || 0, aim > .4 && this.alerted ? clamp(pit, -.6, .7) : -.05, 7, dt); Object.assign(I, { yaw: this.yaw, aimYaw: this.aimYaw, aimPitch: this.aimP, aim: blk ? 0 : aim, crouch, lean: 0, high: blk && this.alerted ? 1 : 0 }); if (this.bashT >= 0) { I.aim = 1; const k = this.bashT / H.bash.wind; if (k < 1) this.anim.recoil.v.z += 9 * dt * (k < .75 ? 1 : 0); } I.look.pitch = this.alerted ? this.aimP * .7 : -.04;
    // ---- light: the louvres and lamp blink faster and faster through the wind-up; the furnace runs hot when he is soft
    const w = this.phase === 'wind' ? (Math.sin(this.windT * (14 + 22 * this.charge)) > -.1 ? lerp(8, 20, this.charge) : 1.2) : this.phase === 'burst' ? 11 : this.alerted ? 4.2 : 2.6, h = this.softT > 0 ? 16 : this.stag > 0 ? 3 + R() * 8 : this.phase === 'reload' ? 7 + 3 * Math.sin(this.age * 9) : this.phase === 'burst' ? 6.5 : 3.6 + Math.sin(this.age * 3.1) * .9;
    this.glow = damp(this.glow, this.stag > .1 ? .6 + R() * 3 : w, 26, dt); this.heat = damp(this.heat, h, 24, dt); this.body.glow(this.glow); this.body.heat = this.heat;
  }
  hunt(dt, kd, ky, fresh) {
    const D = this.D, H = HEAVY, pl = this.G.player; this.rest -= dt; this.goT -= dt; this.phase = 'walk'; if (!pl.alive) return;
    if (this.ammo < 22 && this.rest < .3) { this.phase = 'reload'; this.reloadT = 0; this.D.bark(this, 'reload', .1); this.goal = null; this.cancelPath(); return; }
    if (this.sees && kd < H.bash.reach && this.bashCd <= 0 && Math.abs(pl.pos.y - this.pos.y) < 1.4 && Math.abs(wrap(ky - this.yaw)) < .7) { this.phase = 'bash'; this.bashT = 0; this.hitDone = false; return; }
    if (this.sees && kd < H.range && this.rest <= 0 && (!D.heavyFire || D.heavyFire === this) && Math.abs(wrap(ky - this.yaw)) < .6 && !this.blocked && this.clearShot()) { this.phase = 'wind'; this.windT = 0; this.goal = null; this.cancelPath(); D.heavyFire = this; this.G.events.emit('heavy:windup', { enemy: this, pos: this.muzzle.clone(), dur: H.windup }); return; }
    // walk: straight at the last known place, then room to room
    const stop = this.sees && kd < H.near; if (stop) { this.goal = null; this.cancelPath(); return; }
    if (this.goT <= 0 && (!this.goal || fresh)) { this.goT = fresh ? 1 : 2.5; let x = D.kx, z = D.kz; if (!fresh && kd < 6 || this.roam > 0) { for (let k = 0; k < 10; k++) { const a = R() * 6.28, r = rr(3, 6 + Math.min(12, D.seenT)); x = D.kx + Math.cos(a) * r; z = D.kz + Math.sin(a) * r; if (this.nav.ok(x, z, true)) break; } this.roam = 3; } if (!this.goal || Math.hypot(this.goal.x - x, this.goal.z - z) > 1.2) this.go(x, z, H.walk); } if (fresh) this.roam = 0; else this.roam -= dt;
    if (this.goal && this.pathOk) { if (this.follow(dt, .5)) { this.goal = null; this.cancelPath(); this.want.set(0, 0, 0); this.goT = this.sees ? .4 : rr(.8, 1.8); } else this.stuckCheck(dt); }
  }
  endBurst() { this.phase = 'walk'; this.charge = 0; this.rest = rr(...HEAVY.rest); this.goT = 0; if (this.D.heavyFire === this) this.D.heavyFire = null; }
  round(kd) {
    const m = this.muzzle, G = this.G; if (this.blocked || !this.bore()) return; const H = HEAVY, a = this.fireYaw + gauss() * H.spread / this.D.mercy, p = this.aimP + gauss() * H.spread * .8, c = Math.cos(p), dir = V(-Math.sin(a) * c, Math.sin(p), -Math.cos(a) * c), org = m.clone(), grace = this.age - this.sawAt < TUNE.grace; if (grace) dir.y -= .12;
    this.ammo--; this.stats.shots++; this.anim.shot(); this.anim.recoil.v.x -= .3; G.events.emit('enemy:fire', { enemy: this, pos: org, dir, heavy: true }); const h = G.player.health; G.combat.fire({ origin: org, dir, source: this, damage: H.dmg * this.D.mercy, muzzle: org, range: 90 }); if (G.player.health < h) this.stats.hits++;
  }
  // a door head just in front of or over him?
  lintel() { if ((this.linT = (this.linT || 0) - 1) > 0) return this.lin; this.linT = 6; this.lin = false; const fx = this.pos.x + this.vel.x * .45, fz = this.pos.z + this.vel.z * .45; for (const q of [this.pos, t1.set(fx, 0, fz)]) for (const b of this.G.physics.near(q.x, q.z)) { const bot = b.y - b.hy; if (bot > 1.9 && bot < 2.36 && this.nav.dist(b, q.x, q.z) < .55) return this.lin = true; } return false; }
}
