import * as THREE from 'three';
import { Hand, POSES } from './hand.js'; import { Readout, reticleMaterial } from './assets.js'; import { PUMP, KIT, SHELLS, SHOW } from './defs.js'; import { Spring, track, smooth, clamp, lerp, damp, quatXYZ, rnd } from './util.js';
// The first-person view model: owns gun meshes, hands and every bit of procedural motion. weapons.js decides what happens, this decides how it looks.
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
const ELBOW_L = new THREE.Vector3(-.235, -.40, -.03), ELBOW_R = new THREE.Vector3(.30, -.46, .10), POUCH = { p: new THREE.Vector3(-.17, -.47, -.16), q: quatXYZ(Q(), -.9, .2, -.5) };
export class View {
  constructor(G, { nodes, info, mats }, defs) {
    this.G = G; this.root = new THREE.Group(); this.root.name = 'viewmodel'; this.root.matrixAutoUpdate = true; G.viewScene.add(this.root); this.info = info; const g3 = a => new THREE.Vector3(...a);
    this.guns = defs.map(d => {
      const g = { def: d, kit: KIT[d.id], group: new THREE.Group(), part: {}, a: {} }; for (const k in info.anchors[d.key]) g.a[k] = g3(info.anchors[d.key][k]);
      for (const n in nodes) if (n.startsWith(d.key + '_') && nodes[n].isMesh) { const m = nodes[n], p = n.slice(3); g.part[p] = m; m.material = mats[d.key]; m.frustumCulled = false; m.matrixAutoUpdate = !['body', 'screen', 'lens'].includes(p); m.updateMatrix(); g.group.add(m); }
      g.readout = d.id === 'shotgun' ? new Readout(256, 160, d.id) : new Readout(420, d.id === 'marksman' ? 206 : 200, d.id); g.part.screen.material = g.readout.mat; g.lens = g.part.lens.material = reticleMaterial(d.id); g.part.lens.renderOrder = 5;
      if (d.id === 'marksman') { const k = g.mask = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape([[33.4, 18.2], [24.6, 27], [-24.6, 27], [-33.4, 18.2], [-33.4, -18.2], [-24.6, -27], [24.6, -27], [33.4, -18.2]].map(([x, y]) => new THREE.Vector2(x / 1000, y / 1000)))), new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide, fog: false })); k.material.userData.noWet = true; k.position.copy(g.a.sight).z -= .0008; k.renderOrder = -5; k.frustumCulled = false; k.visible = false; g.group.add(k); } // clears everything behind the eyepiece while aiming
      if (g.part.mag) { const m = g.drop = g.part.mag.clone(); m.visible = false; m.matrixAutoUpdate = true; G.viewScene.add(m); }
      g.muzzle = new THREE.Object3D(); g.muzzle.position.copy(g.a.muzzle); g.group.add(g.muzzle); g.eject = new THREE.Object3D(); g.eject.position.copy(g.a.eject); g.group.add(g.eject); g.group.visible = false; this.root.add(g.group); return g;
    });
    this.dropMag = this.guns[0].drop; this.dv = V(); this.dw = V();
    this.L = new Hand(nodes.hand_rig, mats.hand, mats.led, info.hand, false); this.R = new Hand(nodes.hand_rig, mats.hand, mats.led, info.hand, true); this.root.add(this.L.root, this.R.root);
    // grasps -> named hand anchors
    const gr = n => { const s = info.grasps[n]; return { p: new THREE.Vector3(...s.p), q: new THREE.Quaternion(...s.q), f: s.f }; }; this.shellG = gr('dh_shell'); const pq = quatXYZ(Q(), .22, -.28, Math.PI - .15);
    for (const g of this.guns) { const k = g.def.key; g.grip = gr(k + '_grip'); g.fore = gr(k + '_fore'); if (!g.kit) continue; g.magG = gr(k + '_mag'); g.rackG = gr(k + '_rack'); const p = g.kit.palm; g.palm = { p: V().set(...p), q: pq }; g.palmLow = { p: V().set(p[0] - .025, p[1] - .067, p[2] + .022), q: pq }; }
    // springs: sway (rot xyz, pos xyz), recoil (pos, rot), impulse bumps from reload events, landing
    this.sway = new Spring(6, 95, 13); this.rp = new Spring(3, 330, 24); this.rr = new Spring(3, 260, 20); this.bump = new Spring(6, 240, 17); this.move = new Spring(3, 80, 14); this.heave = new Spring(3, 70, 11); this.recT = 9; this.slide = 0; this.showT = 9; this.showW = 0;
    this.sprint = 0; this.wall = 0; this.crouch = 0; this.air = 0; this.bobA = 0; this.equip = 1; this.equipDir = 0; this.bolt = 0; this.pump = 0; this.lock = 0; this.trig = 0; this.dead = 0; this.breath = Math.random() * 9; this.idx = 0; this.adsE = 0; this.wallT = 0; this.wallD = 9; this.out = {};
    this.g = new Float64Array(6); this.m = new Float64Array(6); this.s = new Float64Array(6); this.A = [V(), V(), V(), V()]; this.B = [Q(), Q(), Q(), Q()]; this.tmpF = null; this.m4 = new THREE.Matrix4(); this.m5 = new THREE.Matrix4(); this.one = new THREE.Vector3(1, 1, 1); this.qi = Q(); this.vi = V();
    this.select(0);
  }
  get gun() { return this.guns[this.idx]; }
  select(i) { this.idx = i; this.guns.forEach((g, k) => g.group.visible = k === i); this.dropMag.visible = false; this.dropMag = this.gun.drop || this.dropMag; this.pump = 0; this.bolt = 0; this.recT = 9; this.showT = 9; }
  fire(k, ads) { // k: kick table from defs
    const s = lerp(1, k.ads, ads), S = Math.random() < .5 ? -1 : 1; this.rp.kick(rnd(k.pos[0]) * s, k.pos[1] * s * rnd(.8, 1.2), k.pos[2] * s * rnd(.9, 1.1)); this.rr.kick(k.rot[0] * s * rnd(.85, 1.15), rnd(k.rot[1]) * s, S * k.rot[2] * s * rnd(.5, 1)); this.trig = 1; if (k.heave) { this.heave.kick(k.heave[0] * s, k.heave[1] * s, k.heave[2] * s); this.recT = 0; }
  }
  show() { this.showT = 0; this.showW = 1; }
  hit(x, y, z, rx = 0, ry = 0, rz = 0) { this.bump.kick(x, y, z, rx, ry, rz); }
  dropMagazine() { const m = this.dropMag, g = this.gun; g.group.updateWorldMatrix(true, false); m.position.setFromMatrixPosition(g.group.matrixWorld); m.quaternion.setFromRotationMatrix(g.group.matrixWorld); m.visible = true; this.dv.set(-.10, -.55, .06); this.dw.set(1.4, .3, -2.2); this.dropT = 0; }
  // anchor -> position/quaternion/fingers in gun space
  anchor(n, p, q) {
    const g = this.gun;
    if (n === 'fore') { const a = g.fore; p.copy(a.p); q.copy(a.q); if (!g.kit) p.z += this.pump * PUMP.travel; return a.f; }
    if (n === 'mag' || n === 'shell') { const o = n === 'mag' ? g.part.mag : g.part.shell, a = n === 'mag' ? g.magG : this.shellG; p.copy(a.p).applyQuaternion(o.quaternion).add(o.position); q.copy(o.quaternion).multiply(a.q); return a.f; }
    if (n === 'rack') { const a = g.rackG; p.copy(a.p); q.copy(a.q); p.z += this.bolt * g.kit.travel.hand; return a.f; }
    if (n === 'slap' || n === 'slapLow') { const a = n === 'slap' ? g.palm : g.palmLow; p.copy(a.p); q.copy(a.q); return POSES.open; }
    p.copy(POUCH.p).sub(this.root.position).applyQuaternion(this.qi.copy(this.root.quaternion).invert()); q.copy(this.qi).multiply(POUCH.q); return POSES.relax;
  }
  handTrack(keys, t) {
    let i = 0; while (i < keys.length - 1 && keys[i + 1][0] <= t) i++; const a = keys[i], b = keys[i + 1] || a, [p0, p1] = this.A, [q0, q1] = this.B, f0 = this.anchor(a[1], p0, q0), f1 = this.anchor(b[1], p1, q1), L = this.L; let u = b === a ? 0 : clamp((t - a[0]) / (b[0] - a[0])); u = b[3] === 'i' ? u * u : b[3] === 'o' ? 1 - (1 - u) ** 2 : smooth(u);
    const arc = Math.sin(u * Math.PI), d = p0.distanceTo(p1); L.root.position.lerpVectors(p0, p1, u); L.root.position.x -= arc * d * .16; L.root.position.y -= arc * d * .10; L.root.quaternion.slerpQuaternions(q0, q1, u); L.fingers(f0, f1, smooth(clamp(u * 1.25 - .125)), arc * (b[2] || 0));
  }
  update(dt, S) { // S: {ads 0..1 eased, reload:{kind,t,...}|null, firing}
    const G = this.G, P = G.player, t = G.time.t, g = this.gun, d = g.def, root = this.root, ads = S.ads, hipK = 1 - ads; this.adsE = ads; this.breath += dt * (1 + this.sprint * .8);
    const on = P.grounded ? 1 : 0, sf = clamp(P.speed / 4.1, 0, 1.5) * on; this.sprint = damp(this.sprint, P.sprinting && !S.reload && !S.busy ? 1 : 0, P.sprinting ? 9 : 15, dt); this.crouch = damp(this.crouch, P.crouch, 12, dt); this.air = damp(this.air, on ? 0 : 1, 9, dt); this.bobA = damp(this.bobA, sf, 9, dt); this.dead = damp(this.dead, P.alive ? 0 : 1, 5, dt);
    if (--this.wallT <= 0) { this.wallT = 3; const h = G.physics.raycast(G.camera.position, P.forward, 1.1, this.out); this.wallD = h ? h.dist : 9; } this.wall = damp(this.wall, clamp((.82 - this.wallD) / .42) * (1 - ads * .75), 10, dt); // muzzle would be in the wall: tuck the gun
    // springs
    const lx = clamp(P.lookRate.x, -7, 7), ly = clamp(P.lookRate.y, -7, 7), sk = lerp(1, .16, ads), sw = this.sway.to; sw[0] = ly * .020 * sk; sw[1] = lx * .024 * sk; sw[2] = lx * .026 * sk; sw[3] = -lx * .0042 * sk; sw[4] = ly * .0040 * sk; sw[5] = 0; this.sway.update(dt);
    const cs = Math.cos(P.yaw), sn = Math.sin(P.yaw), vx = P.vel.x * cs - P.vel.z * sn, vz = P.vel.x * sn + P.vel.z * cs; this.move.to[0] = -vx * .0016 * (hipK * .85 + .15); this.move.to[1] = clamp(-P.vel.y * .0045, -.03, .03) * (hipK * .8 + .2); this.move.to[2] = -vz * .0013 * hipK; this.move.update(dt);
    this.rp.update(dt); this.rr.update(dt); this.bump.update(dt); this.heave.update(dt);
    // stride bob: figure of eight at walking pace, long rolling swing when sprinting
    const st = P.stride, a = this.bobA * lerp(1, .10, ads), sp = this.sprint, c1 = Math.sin(st), c2 = Math.abs(Math.cos(st)), bx = c1 * lerp(.0052, .020, sp) * a, by = (-c2 + .64) * lerp(.0068, .016, sp) * a, br = c1 * lerp(.010, .055, sp) * a, bp = (c2 - .64) * lerp(.008, .035, sp) * a;
    const b1 = Math.sin(this.breath * 1.35), b2 = Math.sin(this.breath * .83 + 1.3), bs = lerp(1, .10, ads) * (1 - clamp(this.bobA) * .6);
    const p = root.position, h = d.hip, se = g.a.sight, px = lerp(h.p[0], -se.x, ads), py = lerp(h.p[1], -se.y, ads), pz = lerp(h.p[2], -d.eye - se.z, ads), arc = Math.sin(ads * Math.PI); // ADS: sight point exactly on the view axis, `eye` metres ahead
    let ox = 0, oy = 0, oz = 0, rx = h.r[0] * hipK, ry = h.r[1] * hipK, rz = h.r[2] * hipK - arc * .045; oy -= arc * .006; const add = (w, x, y, z, a, b, c) => { ox += x * w; oy += y * w; oz += z * w; rx += a * w; ry += b * w; rz += c * w; };
    add(smooth(sp), -.050, -.028, .040, -.20, .74, .20); add(this.crouch * hipK, -.012, .010, .008, 0, 0, .075); add(smooth(this.wall), -.012, -.050, .115, .42, .18, -.12); add(this.air * hipK, 0, .008, .004, -.035, 0, .02);
    const e = 1 - this.equip; add(e * e * (3 - 2 * e), .02, -.30, .06, -.95, .28, .35); add(smooth(this.dead), -.05, -.34, .04, -.7, .3, .9);
    // reload tracks
    const R = S.reload; if (this.showT < SHOW.dur) { this.showT += dt; if (R || S.trigger || ads > .01 || S.busy || P.sprinting) this.showW = damp(this.showW, 0, 14, dt); track(SHOW.gun, this.showT, this.g, 6); add(this.showW, ...this.g); } this.m.fill(0); let hand = null;
    if (R) {
      const rt = R.t;
      if (R.kind === 'shells') { const w = R.stop >= 0 ? 1 - smooth(R.stop / SHELLS.outro) : smooth(rt / SHELLS.intro); track(SHELLS.gun, SHELLS.intro, this.g, 6); track(SHELLS.sway, R.stop >= 0 ? .5 : R.st, this.s, 6); add(w, ...this.g); add(w, ...this.s); }
      else { track(R.def.gun, rt, this.g, 6); add(1, ...this.g); track(R.def.mag, rt, this.m, 6); hand = R.def.hand; }
    }
    const hv = this.heave.x; oy += hv[0]; oz += hv[1]; rx += hv[2]; const sway = this.sway.x, mv = this.move.x, rp = this.rp.x, rr = this.rr.x, bu = this.bump.x;
    p.set(px + ox + bx + sway[3] + mv[0] + rp[0] + bu[0] + b2 * .0011 * bs, py + oy + by + sway[4] + mv[1] + rp[1] + bu[1] + b1 * .0021 * bs + P.land * .10 * (hipK * .8 + .2), pz + oz + sway[5] + mv[2] + rp[2] + bu[2]);
    quatXYZ(root.quaternion, rx + bp + sway[0] + rr[0] + bu[3] + b1 * .0035 * bs + P.land * -.14 * hipK, ry + br * .7 + sway[1] + rr[1] + bu[4] + b2 * .0030 * bs, rz + br + sway[2] + rr[2] + bu[5] - vx * .008 * hipK * on);
    if (ads > 0) { // keep the sight on the axis while the gun rotates: the eye pivots around the optic, not the grip
      this.vi.copy(se).applyQuaternion(root.quaternion).sub(se); p.addScaledVector(this.vi, -ads);
    }
    // moving parts
    this.trig = damp(this.trig, S.trigger ? 1 : 0, 30, dt); const pt = g.part; pt.trigger.position.z = this.trig * .0035;
    const kit = g.kit, sl = kit?.slide; if (sl) { // long recoil: barrel and bolt go back as one, the barrel runs home first, then the bolt slams shut on a fresh round
      const u = this.recT += dt; this.slide = u < sl.back ? 1 - (1 - u / sl.back) ** 2 : u < sl.hold ? 1 : 1 - smooth((u - sl.hold) / (sl.home - sl.hold)); this.bolt = u < sl.back ? u / sl.back : u < sl.home ? 1 : clamp(1 - (u - sl.home) / (sl.shut - sl.home)); pt.barrel.position.z = this.slide * sl.len; if (this.lock) this.bolt = Math.max(this.bolt, .92);
    } else if (this.boltT > 0) { this.boltT -= dt; const u = 1 - clamp(this.boltT / d.bolt); this.bolt = u < .38 ? u / .38 : 1 - smooth((u - .38) / .62); } else if (!this.boltHold) this.bolt = 0; if (this.lock) this.bolt = Math.max(this.bolt, .92);
    if (R && R.kind === 'empty') { const [r0, r1, r2, r3] = kit.rack, rt = R.t; if (rt >= r1) this.lock = 0; if (rt > r0 && rt < r3) this.bolt = rt < r1 ? lerp(.92, 1, (rt - r0) / (r1 - r0)) : rt < r2 ? 1 : 1 - (rt - r2) / (r3 - r2); }
    if (kit) {
      pt.bolt.position.z = this.bolt * kit.travel.bolt; pt.handle.position.z = (sl && !this.lock && !R ? 0 : this.bolt) * kit.travel.handle; const m = this.m; pt.mag.position.set(m[0], m[1], m[2]); quatXYZ(pt.mag.quaternion, m[3], m[4], m[5]); pt.mag.visible = !(R && R.kind === 'empty' && R.t > kit.away[0] && R.t < kit.away[1]);
      if (this.dropMag.visible) { this.dropT += dt; this.dv.y -= 7.5 * dt; const o = this.dropMag; o.position.addScaledVector(this.dv, dt); o.rotateX(this.dw.x * dt); o.rotateZ(this.dw.z * dt); if (this.dropT > .7) o.visible = false; }
    } else {
      pt.pump.position.z = this.pump * PUMP.travel; pt.bolt.position.z = clamp(this.pump * 1.05) * .070; pt.lifter.rotation.x = 0; const sh = pt.shell; sh.visible = false;
      if (R && R.kind === 'shells') this.shellHand(R, sh, dt); else if (S.pumpT > PUMP.back - .06 && S.pumpT < PUMP.back) sh.visible = false;
    }
    if (hand) this.handTrack(hand, R.t); else if (!(R && R.kind === 'shells')) { const f = this.anchor('fore', this.L.root.position, this.L.root.quaternion); this.L.fingers(f, f, 0); }
    // firing hand stays home; elbows hang from fixed shoulders so the forearms swing naturally as the gun moves
    const gr = g.grip; this.R.root.position.copy(gr.p); this.R.root.quaternion.copy(gr.q); this.R.fingers(gr.f, gr.f, 0); this.R.apply(this.trig); this.L.apply(); this.qi.copy(root.quaternion).invert();
    this.vi.copy(ELBOW_L); this.vi.x += ox * .4; this.vi.y += oy * .3 - e * .1; this.L.elbow(this.vi.sub(p).applyQuaternion(this.qi)); this.vi.copy(ELBOW_R); this.vi.y -= e * .1; this.R.elbow(this.vi.sub(p).applyQuaternion(this.qi));
    const vf = lerp(54, d.viewFov, ads), vc = G.viewCamera; if (Math.abs(vc.fov - vf) > .001) { vc.fov = vf; vc.updateProjectionMatrix(); }
    root.updateMatrixWorld(true); g.lens.uniforms.uAxis.value.setFromMatrix4(this.m4.extractRotation(root.matrixWorld).transpose()); g.lens.uniforms.uGlow.value = lerp(.7, 1, ads); if (g.mask) { g.mask.visible = ads > .3; g.lens.uniforms.uAds.value = ads; g.lens.uniforms.uMag.value = S.mag; } g.readout.draw(S.mag, d.magSize, S.reserve, R ? 'reload' : '');
  }
  shellHand(R, sh, dt) { // hand carries a shell from the belt, noses it into the port and thumbs it home
    const L = this.L, [p0, p1, p2] = this.A, [q0, q1, q2] = this.B, f = this.anchor('fore', p0, q0), fp = this.anchor('pouch', p1, q1), a = this.gun.a.load, sg = this.shellG, e = SHELLS.each, P = SHELLS.push;
    const at = (u, p, q) => { const w = u < 1 ? smooth(u) : 1, k = clamp(u - 1); quatXYZ(sh.quaternion, lerp(-.42, -.08, clamp(u - .7, 0, .3) / .3) + k * .04, 0, 0); sh.position.set(a.x, a.y - .030 + k * .024, a.z + .048 - k * .030); this.vi.set(0, 0, 0); p.copy(sg.p).applyQuaternion(sh.quaternion).add(sh.position); q.copy(sh.quaternion).multiply(sg.q); return w; };
    if (R.stop >= 0) { const u = smooth(R.stop / SHELLS.outro); p1.copy(R.lp || (R.lp = L.root.position.clone())); q1.copy(R.lq || (R.lq = L.root.quaternion.clone())); L.root.position.lerpVectors(p1, p0, u); L.root.quaternion.slerpQuaternions(q1, q0, u); L.fingers(sg.f, f, u, Math.sin(u * Math.PI) * .8); return; }
    if (R.t < SHELLS.intro) { const u = smooth(R.t / SHELLS.intro); L.root.position.lerpVectors(p0, p1, u); L.root.quaternion.slerpQuaternions(q0, q1, u); L.fingers(f, sg.f, u, Math.sin(u * Math.PI) * .7); return; }
    const s = R.st; if (s < P) { const u = s / P, pre = clamp(u / .72), k = clamp((u - .72) / .28), w = at(pre * (k > 0 ? 1 : .999) + k * k, p2, q2); L.root.position.lerpVectors(p1, p2, w); L.root.quaternion.slerpQuaternions(q1, q2, w); L.fingers(sg.f, sg.f, 0); sh.visible = true; // shell rides in the fingers
      this.qi.copy(sg.q).invert(); sh.quaternion.copy(L.root.quaternion).multiply(this.qi); sh.position.copy(sg.p).applyQuaternion(sh.quaternion).negate().add(L.root.position); }
    else { const u = smooth((s - P) / (e - P)); at(2, p2, q2); L.root.position.lerpVectors(p2, p1, u); L.root.quaternion.slerpQuaternions(q2, q1, u); L.fingers(sg.f, POSES.relax, Math.sin(u * Math.PI)); sh.visible = false; }
  }
  // gun-space anchor -> world point that lands on the same pixel through the world camera (the two cameras have different lenses)
  toWorld(obj, out) {
    const C = this.G.camera, vc = this.G.viewCamera; out.setFromMatrixPosition(obj.matrixWorld); const k = Math.tan(C.fov * Math.PI / 360) / Math.tan(vc.fov * Math.PI / 360); out.x *= k; out.y *= k; return out.applyMatrix4(C.matrixWorld);
  }
}
