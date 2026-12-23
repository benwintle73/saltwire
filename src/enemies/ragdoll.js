// Death: a PBD particle body started from the live pose and its velocities, launched by the bullet, colliding with floor and boxes.
import * as THREE from 'three';
import { B, basis } from './rig.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Qn = () => new THREE.Quaternion(), { clamp } = THREE.MathUtils;
const K = ['HL', 'HR', 'SP', 'SL', 'SR', 'NK', 'HD', 'PK', 'EL', 'ER', 'WL', 'WR', 'KL', 'KR', 'AL', 'AR', 'TL', 'TR', 'G0', 'G1', 'G2', 'FL', 'FR'], I = Object.fromEntries(K.map((k, i) => [k, i])), NP = K.length;
const RAD = { HL: .115, HR: .115, SP: .125, SL: .10, SR: .10, NK: .085, HD: .115, PK: .10, EL: .062, ER: .062, WL: .045, WR: .045, KL: .078, KR: .078, AL: .06, AR: .06, TL: .038, TR: .038, G0: .03, G1: .022, G2: .02, FL: .04, FR: .04 }, MASS = { HL: 9, HR: 9, SP: 9, SL: 7, SR: 7, NK: 5, HD: 5, PK: 7, EL: 2, ER: 2, WL: 1.2, WR: 1.2, KL: 5, KR: 5, AL: 2.4, AR: 2.4, TL: 1, TR: 1, G0: 1.4, G1: 1.4, G2: 1.2, FL: .7, FR: .7 };
const t1 = V(), t2 = V(), t3 = V(), t4 = V(), t5 = V(), q1 = Qn();
const frame = (q, f, u) => { t5.copy(u).addScaledVector(f, -u.dot(f)).normalize(); return q.setFromRotationMatrix(basis(f, t5)); };
export class Ragdoll {
  constructor(rig, anim) {
    this.rig = rig; this.an = anim; const b = rig.bind; this.x = Array.from({ length: NP }, V); this.o = Array.from({ length: NP }, V); this.c0 = new Uint8Array(NP); const C = rig.spec.doll || {}; this.S = rig.s; this.r = K.map(k => C.rad?.[k] ?? RAD[k]); this.w = K.map(k => 1 / MASS[k]); this.active = false; this.asleep = false;
    // particle anchors: bone + bind-space point
    const at = (bone, p) => ({ bone, o: V().subVectors(p, b[bone]) }); const g = b[B.gun], bp = {}; const L = { HL: ['hips', b[B.thighL]], HR: ['hips', b[B.thighR]], SP: ['spine', V(0, 1.17, .012)], SL: ['chest', b[B.uarmL]], SR: ['chest', b[B.uarmR]], NK: ['chest', b[B.neck]], HD: ['head', V(0, 1.745, -.02)], PK: ['chest', V(0, 1.33, .19)], EL: ['farmL', b[B.farmL]], ER: ['farmR', b[B.farmR]], WL: ['handL', b[B.handL]], WR: ['handR', b[B.handR]], KL: ['shinL', b[B.shinL]], KR: ['shinR', b[B.shinR]], AL: ['footL', b[B.footL]], AR: ['footR', b[B.footR]], TL: ['footL', V(-.15, .035, -.16)], TR: ['footR', V(.15, .035, -.16)], G0: ['gun', V(g.x, g.y + .01, g.z + .31)], G1: ['gun', V(g.x, g.y + .033, g.z - .49)], G2: ['gun', V(g.x, g.y - .15, g.z - .06)], FL: ['handL', null], FR: ['handR', null] };
    for (const k of ['HD', 'PK', 'TL', 'TR']) if (C[k]) L[k][1] = V(...C[k]);
    for (const s of ['L', 'R']) L['F' + s][1] = V().subVectors(b[B['hand' + s]], b[B['farm' + s]]).normalize().multiplyScalar(.11).add(b[B['hand' + s]]);
    this.at = K.map(k => at(B[L[k][0]], L[k][1])); this.bp = K.map(k => L[k][1].clone()); const d = (a, c) => this.bp[I[a]].distanceTo(this.bp[I[c]]);
    this.con = []; const rod = (a, c, s = 1) => this.con.push({ a: I[a], b: I[c], lo: d(a, c), hi: d(a, c), s }), rng = (a, c, lo, hi, s = 1) => this.con.push({ a: I[a], b: I[c], lo: lo < 0 ? -lo : d(a, c) * lo, hi: hi === 0 ? 99 : d(a, c) * hi, s });
    for (const [a, c] of ['HL HR', 'HL SP', 'HR SP', 'SP SL', 'SP SR', 'SL SR', 'NK SL', 'NK SR', 'NK SP', 'NK HD', 'PK SL', 'PK SR', 'PK NK', 'PK SP', 'SL EL', 'SR ER', 'EL WL', 'ER WR', 'HL KL', 'HR KR', 'KL AL', 'KR AR', 'AL TL', 'AR TR', 'G0 G1', 'G1 G2', 'G0 G2', 'WL FL', 'WR FR'].map(s => s.split(' '))) rod(a, c);
    for (const s of ['L', 'R']) { const o = s === 'L' ? 'R' : 'L'; rng('H' + s, 'S' + s, .80, 1.03, .7); rng('H' + s, 'S' + o, .84, 1.03, .7); rng('HD', 'S' + s, .80, 1.25, .8); rng('S' + s, 'W' + s, -.20, .995); rng('H' + s, 'A' + s, -.36, .998); rng('K' + s, 'T' + s, .90, 1.10, .6); rng('E' + s, 'F' + s, .86, 1.0, .6); rng('K' + s, 'H' + o, .72, 1.45, .7); rng('K' + s, 'SP', -.36, 0, .6); rng('E' + s, 'SP', -.24, 0); rng('W' + s, 'SP', -.20, 0); rng('W' + s, 'H' + s, -.16, 0); rng('W' + s, 'NK', -.17, 0); rng('E' + s, 'PK', -.22, 0); rng('F' + s, 'HD', -.17, 0); }
    rng('HD', 'PK', .84, 1.22, .8); rng('KL', 'KR', -.17, 0); rng('AL', 'AR', -.13, 0); rng('KL', 'AR', -.13, 0); rng('KR', 'AL', -.13, 0); rng('WL', 'WR', -.10, 0); rng('HL', 'PK', .82, 1.2, .5); rng('HR', 'PK', .82, 1.2, .5);
    this.hinge = [V(), V(), V(), V()]; this.Q0 = this.an.Q.map(q => q.clone()); this.P0 = this.an.P.map(p => p.clone());
    const inv = (f, u) => frame(Qn(), f, u).invert(), X = (a, c) => V().subVectors(this.bp[I[c]], this.bp[I[a]]).normalize(); this.fPel = inv(X('HL', 'HR'), V(0, 1, 0)); this.fCh = inv(X('SL', 'SR'), V().subVectors(this.bp[I.NK], this.bp[I.SP]).normalize()); this.fHead = inv(X('NK', 'HD'), V(1, 0, 0)); this.fFoot = [inv(X('AL', 'TL'), V(1, 0, 0)), inv(X('AR', 'TR'), V(1, 0, 0))]; this.fHand = ['L', 'R'].map(s => inv(X('W' + s, 'F' + s), this.an['arm' + s].h0)); this.fGun = inv(X('G0', 'G1'), V().subVectors(this.bp[I.G0], this.bp[I.G2]).normalize());
    this.midH = V().addVectors(this.bp[I.HL], this.bp[I.HR]).multiplyScalar(.5).sub(b[B.hips]).negate(); this.midS = V().addVectors(this.bp[I.SL], this.bp[I.SR]).multiplyScalar(.5).sub(b[B.chest]).negate(); this.head0 = V().subVectors(b[B.head], this.bp[I.HD]); this.gun0 = V().subVectors(g, this.bp[I.G0]);
  }
  start(prevP, dt, vel_, hit) { // prevP: anchor positions one frame ago; hit: {dir, point, part, power}. World units in, man space inside
    const vel = t4.copy(vel_).divideScalar(this.S); hit.point.divideScalar(this.S);
    const { x, o } = this, P = this.an.P, Q = this.an.Q; this.active = true; this.asleep = false; this.t = 0; this.still = 0; this.acc = 0; this.c0.fill(0);
    for (let i = 0; i < NP; i++) { const a = this.at[i]; x[i].copy(a.o).applyQuaternion(Q[a.bone]).add(P[a.bone]); x[i].y = Math.max(x[i].y, this.r[i]); t1.subVectors(x[i], prevP[i]).divideScalar(dt).clampLength(0, 7); this.v0 = this.v0 || Array.from({ length: NP }, V); this.v0[i].copy(vel).multiplyScalar(.55).addScaledVector(t1, .45); }
    // bullet: strong at the entry point, spread through the torso, with a little lift so he leaves his feet on big hits
    const p = hit.power, d = hit.dir; for (let i = 0; i < NP; i++) { const l = x[i].distanceTo(hit.point), near = Math.exp(-((l / .26) ** 2)), core = i <= I.PK ? 1 : i <= I.WR ? .55 : i >= I.G0 ? .35 : .12, m = p * (near * (hit.part === 'head' ? 4.2 : 2.9) + core * (hit.part === 'limb' ? .6 : 1.0)); this.v0[i].addScaledVector(d, m); this.v0[i].y += p * core * .55 + near * .5 * p; }
    if (hit.part === 'limb') for (const k of ['KL', 'KR']) this.v0[I[k]].addScaledVector(d, .8);
    const buckle = hit.part === 'head' ? 1 : .6; const f = t2.set(0, 0, -1).applyQuaternion(Q[B.hips]); for (const k of ['KL', 'KR']) this.v0[I[k]].addScaledVector(f, buckle * (1.2 + Math.random())); // knees give way forward
    for (let i = 0; i < NP; i++) o[i].copy(x[i]).addScaledVector(this.v0[i], -1 / 120);
    ['armL', 'armR', 'legL', 'legR'].forEach((k, i) => this.hinge[i].copy(this.an[k].hinge)); for (let i = 0; i < Q.length; i++) { this.Q0[i].copy(Q[i]); this.P0[i].copy(P[i]); }
  }
  step(dt, ph) {
    if (!this.active) return; this.t += dt; if (this.asleep) return; this.acc = Math.min(this.acc + dt, 1 / 20); const h = 1 / 120; let mv = 0, n = 0; while (this.acc >= h) { this.acc -= h; mv = Math.max(mv, this.sub(h, ph)); n++; }
    if (n) { this.still = mv < .0011 ? this.still + dt : 0; if ((this.still > .45 && this.t > 1) || this.t > 7) this.asleep = true; } this.pose();
  }
  sub(h, ph) {
    const { x, o, w, r, con, c0 } = this; let mv = 0; const air = .9985 - Math.min(.05, Math.max(0, this.t - 1.6) * .03); // settles for good after a while
    for (let i = 0; i < NP; i++) { const p = x[i], q = o[i], fr = c0[i] ? .80 : air, vx = (p.x - q.x) * fr, vy = (p.y - q.y) * air, vz = (p.z - q.z) * fr; q.copy(p); p.x += vx; p.y += vy - 9.8 / this.S * h * h; p.z += vz; }
    const stiff = 7; for (let it = 0; it < stiff; it++) {
      for (let c = 0; c < con.length; c++) { const k = con[c], a = x[k.a], b = x[k.b], dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, d2 = dx * dx + dy * dy + dz * dz; if (d2 >= k.lo * k.lo && d2 <= k.hi * k.hi && k.lo !== k.hi) continue; const d = Math.sqrt(d2) || 1e-4, t = d < k.lo ? k.lo : k.hi, wa = w[k.a], wb = w[k.b], s = (d - t) / d / (wa + wb) * k.s; a.x += dx * s * wa; a.y += dy * s * wa; a.z += dz * s * wa; b.x -= dx * s * wb; b.y -= dy * s * wb; b.z -= dz * s * wb; }
      this.bend(I.HL, I.KL, I.AL, 1); this.bend(I.HR, I.KR, I.AR, 1); this.bend(I.SL, I.EL, I.WL, -1); this.bend(I.SR, I.ER, I.WR, -1);
      if (it & 1 || it === stiff - 1) for (let i = 0; i < NP; i++) this.world(i, x[i], r[i], ph);
    }
    for (let i = 0; i < I.G0; i++) mv = Math.max(mv, Math.abs(x[i].x - o[i].x) + Math.abs(x[i].y - o[i].y) + Math.abs(x[i].z - o[i].z)); return mv;
  }
  // knees only fold back, elbows only fold forward (relative to the pelvis / chest facing)
  bend(a, k, c, s) {
    const x = this.x, A = x[a], M = x[k], C = x[c]; if (s > 0) t1.subVectors(x[I.HR], x[I.HL]), t2.subVectors(x[I.SP], A), t3.crossVectors(t2, t1).normalize(); else t3.subVectors(t1.addVectors(x[I.SL], x[I.SR]).multiplyScalar(.5), x[I.PK]).normalize();
    const mx = M.x - (A.x + C.x) * .5, my = M.y - (A.y + C.y) * .5, mz = M.z - (A.z + C.z) * .5, d = (mx * t3.x + my * t3.y + mz * t3.z) * s, lim = s > 0 ? .012 : -.10; if (d < lim) { const e = (lim - d) * .35 * s; M.x += t3.x * e; M.y += t3.y * e; M.z += t3.z * e; A.x -= t3.x * e * .15; A.z -= t3.z * e * .15; C.x -= t3.x * e * .6; C.y -= t3.y * e * .6; C.z -= t3.z * e * .6; }
  }
  world(i, p, r, ph) {
    const S = this.S; if (S !== 1) { p.multiplyScalar(S); r *= S; }
    this.c0[i] = 0; if (p.y < r) { p.y = r; this.c0[i] = 1; } const a = ph.near(p.x, p.z);
    for (let q = 0; q < a.length; q++) { const b = a[q], ly = p.y - b.y; if (Math.abs(ly) > b.hy + r) continue; const dx = p.x - b.x, dz = p.z - b.z, lx = dx * b.c - dz * b.s, lz = dx * b.s + dz * b.c, ex = b.hx + r - Math.abs(lx), ez = b.hz + r - Math.abs(lz), ey = b.hy + r - Math.abs(ly); if (ex <= 0 || ez <= 0 || ey <= 0) continue; if (ey < ex && ey < ez) { p.y += (ly > 0 ? 1 : -1) * ey; this.c0[i] = 1; } else if (ex < ez) { const s = (lx > 0 ? 1 : -1) * ex; p.x += b.c * s; p.z += -b.s * s; } else { const s = (lz > 0 ? 1 : -1) * ez; p.x += b.s * s; p.z += b.c * s; } }
    const L = ph.bounds; if (p.x < L.x0 + r) p.x = L.x0 + r; else if (p.x > L.x1 - r) p.x = L.x1 - r; if (p.z < L.z0 + r) p.z = L.z0 + r; if (S !== 1) p.divideScalar(S);
  }
  pose() { // particles -> bones
    const { x } = this, { P, Q, links, link } = this.an, up = t1.subVectors(x[I.SP], t2.addVectors(x[I.HL], x[I.HR]).multiplyScalar(.5)).normalize(); t3.subVectors(x[I.HR], x[I.HL]).normalize(); frame(Q[B.hips], t3, up).multiply(this.fPel); P[B.hips].copy(this.midH).applyQuaternion(Q[B.hips]).add(t2);
    t3.subVectors(x[I.SR], x[I.SL]).normalize(); up.subVectors(x[I.NK], x[I.SP]).normalize(); frame(Q[B.chest], t3, up).multiply(this.fCh); t2.addVectors(x[I.SL], x[I.SR]).multiplyScalar(.5); P[B.chest].copy(this.midS).applyQuaternion(Q[B.chest]).add(t2); Q[B.spine].slerpQuaternions(Q[B.hips], Q[B.chest], .5); this.an.child(B.spine); P[B.spine].lerp(t4.copy(link[B.chest].o).applyQuaternion(Q[B.spine]).negate().add(P[B.chest]), .5);
    this.an.child(B.neck); t3.set(1, 0, 0).applyQuaternion(Q[B.chest]); t4.subVectors(x[I.HD], x[I.NK]).normalize(); frame(q1, t4, t3).multiply(this.fHead); Q[B.head].copy(q1); Q[B.neck].slerpQuaternions(Q[B.chest], Q[B.head], .5); P[B.head].copy(this.head0).applyQuaternion(Q[B.head]).add(x[I.HD]).lerp(t4.copy(link[B.head].o).applyQuaternion(Q[B.neck]).add(P[B.neck]), .6);
    for (let s = 0; s < 2; s++) {
      const c = s ? B.clavR : B.clavL, arm = s ? this.an.armR : this.an.armL, leg = s ? this.an.legR : this.an.legL; Q[c].copy(Q[B.chest]); this.an.child(c);
      P[arm.a].copy(x[I.SL + s]); P[arm.b].copy(x[I.EL + s]); P[arm.c].copy(x[I.WL + s]); t2.set(s ? .3 : -.3, -.4, 1).applyQuaternion(Q[B.chest]); arm.orient(P, Q, this.hingeOf(s, x[I.SL + s], x[I.EL + s], x[I.WL + s], t2)); t4.subVectors(x[I.FL + s], x[I.WL + s]).normalize(); frame(Q[arm.c], t4, this.hinge[s]).multiply(this.fHand[s]);
      P[leg.a].copy(x[I.HL + s]); P[leg.b].copy(x[I.KL + s]); P[leg.c].copy(x[I.AL + s]); t2.set(0, 0, -1).applyQuaternion(Q[B.hips]); leg.orient(P, Q, this.hingeOf(2 + s, x[I.HL + s], x[I.KL + s], x[I.AL + s], t2)); t4.subVectors(x[I.TL + s], x[I.AL + s]).normalize(); t3.copy(this.hinge[2 + s]).negate(); frame(Q[leg.c], t4, t3).multiply(this.fFoot[s]);
    }
    t4.subVectors(x[I.G1], x[I.G0]).normalize(); t3.subVectors(x[I.G0], x[I.G2]).normalize(); frame(Q[B.gun], t4, t3).multiply(this.fGun); P[B.gun].copy(this.gun0).applyQuaternion(Q[B.gun]).add(x[I.G0]); Q[B.mag].copy(Q[B.gun]); P[B.mag].copy(this.an.magOff).applyQuaternion(Q[B.gun]).add(P[B.gun]);
    // ease out of the live pose so the hand-over never pops
    const k = 1 - THREE.MathUtils.smoothstep(this.t, 0, .16); if (k > 0) for (let i = 0; i < Q.length; i++) if (i < B.coatFL || i >= B.gun) Q[i].slerp(this.Q0[i], k * k);
    this.an.coat(1 / 60, 0); this.an.plates?.update(1 / 60);
  }
  hingeOf(i, a, m, c, pole) { // stable bend axis: from the actual bend when folded, from the body when straight
    const h = this.hinge[i], d = t3.subVectors(c, a); d.normalize(); t4.subVectors(m, a); t4.addScaledVector(d, -t4.dot(d)); const l = t4.length(), k = clamp((l - .02) / .06, 0, 1); t4.normalize().multiplyScalar(k); t5.copy(pole).addScaledVector(d, -pole.dot(d)).normalize(); t4.addScaledVector(t5, (1 - k) * .7 + .001); t5.crossVectors(t4, d); if (t5.lengthSq() > 1e-5) h.lerp(t5.normalize(), .5).normalize(); return h;
  }
  anchors(out) { const P = this.an.P, Q = this.an.Q; for (let i = 0; i < NP; i++) { const a = this.at[i]; out[i].copy(a.o).applyQuaternion(Q[a.bone]).add(P[a.bone]); } }
}
export const PARTICLES = NP;
