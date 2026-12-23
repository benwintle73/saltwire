import * as THREE from 'three';
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export class Player {
  constructor(G) {
    this.G = G; this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.yaw = 0; this.pitch = 0;
    this.radius = 0.34; this.height = 1.78; this.eye = 1.64; this.health = 100; this.alive = true; this.grounded = true;
    this.ads = 0; this.adsFov = 1; this.moveScale = 1; this.sprinting = false; this.crouch = 0; this.stride = 0; this.speed = 0; this.shake = 0; this.trauma = 0;
    this.recoil = new THREE.Vector2(); this.recoilVel = new THREE.Vector2(); this.kick = new THREE.Vector3(); this.kickVel = new THREE.Vector3(); this.roll = 0; this.land = 0; this.landVel = 0; this.lastHurt = -99; this.lookRate = new THREE.Vector2();
    this.eyePos = new THREE.Vector3(); this.forward = new THREE.Vector3(0, 0, -1); this.fov = 78; this.noise = 0;
  }
  spawn(p, yaw) { this.pos.set(p[0], 0, p[2] ?? p[1]); this.vel.set(0, 0, 0); this.yaw = yaw; this.pitch = 0; this.health = 100; this.alive = true; this.recoil.set(0, 0); this.deadT = 0; this.update(0); }
  // Aim climb (radians). Accumulates into a spring that partly recovers when you stop firing.
  addRecoil(pitch, yaw) { this.recoil.x += pitch; this.recoil.y += yaw; this.lastShot = this.G.time.t; }
  // Purely visual camera punch: rx pitch, ry yaw, rz roll (radians/s impulses).
  punch(rx, ry, rz) { this.kickVel.x += rx; this.kickVel.y += ry; this.kickVel.z += rz; }
  addTrauma(a) { this.trauma = Math.min(1, this.trauma + a); }
  damage(amount, from) {
    if (!this.alive || this.god || this.G.time.t < (this.safeT || 0)) return; this.health -= amount; this.lastHurt = this.G.time.t; this.addTrauma(0.12 + amount * 0.008); this.punch(amount * 0.03, (Math.random() - .5) * amount * 0.05, (Math.random() - .5) * amount * 0.12);
    this.G.events.emit('player:damage', { amount, from, health: Math.max(0, this.health) });
    if (this.health <= 0) { this.health = 0; this.alive = false; this.deadT = 0; this.G.events.emit('player:death', {}); }
  }
  update(dt) {
    const { input: I, physics, camera, time, events } = this.G;
    const ctl = this.alive && !this.frozen;
    if (ctl) {
      const s = 0.0021 * this.G.settings.sens * (1 - this.ads * (1 - 0.62 * this.adsFov)), inv = this.G.settings.invertY ? -1 : 1;
      this.yaw -= I.dx * s; this.pitch = THREE.MathUtils.clamp(this.pitch - I.dy * s * inv, -1.5, 1.5);
      // pulling the mouse down eats recoil first, so the gun settles where you put it
      if (I.dy > 0 && this.recoil.x > 0) { const e = Math.min(this.recoil.x, I.dy * s); this.recoil.x -= e; this.pitch += e * inv; }
      if (dt) { this.lookRate.x = damp(this.lookRate.x, I.dx * s / dt, 18, dt); this.lookRate.y = damp(this.lookRate.y, I.dy * s / dt, 18, dt); }
    }
    let fx = 0, fz = 0; if (ctl) { fz = (I.has('KeyW', 'ArrowUp') ? 1 : 0) - (I.has('KeyS', 'ArrowDown') ? 1 : 0); fx = (I.has('KeyD', 'ArrowRight') ? 1 : 0) - (I.has('KeyA', 'ArrowLeft') ? 1 : 0); }
    if (ctl && I.axis && (I.axis.x || I.axis.y)) { fx = I.axis.x; fz = I.axis.y; } const l = Math.max(1, Math.hypot(fx, fz)); fx /= l; fz /= l; const moving = fx || fz;
    if (ctl && I.hit('KeyC')) this.crouchToggle = !this.crouchToggle;
    const wantC = ctl && (this.crouchToggle || I.has('ControlLeft'));
    let c = damp(this.crouch, wantC ? 1 : 0, 13, dt); const nh = 1.78 - c * 0.62; if (c < this.crouch && physics.blockedAt(this.pos.x, this.pos.z, this.pos.y + 0.4, this.radius * .9, nh - 0.4)) c = this.crouch; this.crouch = c; this.height = 1.78 - c * 0.62;
    this.sprinting = !!(ctl && I.has('ShiftLeft') && fz > 0.5 && this.ads < 0.3 && !this.noSprint); if (this.sprinting) this.crouchToggle = false;
    const sp = (this.sprinting ? 6.3 : 4.1) * (1 - this.crouch * 0.48) * (1 - this.ads * 0.42) * this.moveScale;
    const sn = Math.sin(this.yaw), cs = Math.cos(this.yaw), tx = (fx * cs - fz * sn) * sp, tz = (-fx * sn - fz * cs) * sp;
    const k = this.grounded ? (moving ? 12 : 15) : 2.2; this.vel.x = damp(this.vel.x, tx, k, dt); this.vel.z = damp(this.vel.z, tz, k, dt);
    if (ctl && this.grounded && I.hit('Space')) { if (this.crouchToggle) this.crouchToggle = false; else { this.vel.y = 4.7; this.grounded = false; events.emit('player:jump', {}); } }
    if (dt) {
      if (!this.grounded || this.vel.y > 0) this.vel.y -= 14 * dt; else this.vel.y = -0.5;
      const vy = this.vel.y, was = this.grounded; const r = physics.moveCylinder(this.pos, this.vel, dt, this.radius, this.height);
      this.grounded = r.grounded; if (!was && r.grounded && vy < -2) { this.landVel -= Math.min(2.4, -vy * 0.28); events.emit('player:land', { speed: -vy, surface: physics.surfaceAt(this.pos.x, this.pos.z, this.pos.y) }); }
    }
    this.speed = Math.hypot(this.vel.x, this.vel.z); const sf = Math.min(1, this.speed / 4.1);
    if (this.grounded && this.speed > 0.4) {
      const o = this.stride; this.stride += dt * this.speed / (this.sprinting ? 2.35 : 1.62) * Math.PI; // one step per PI
      if (Math.floor(o / Math.PI) !== Math.floor(this.stride / Math.PI)) events.emit('player:step', { surface: physics.surfaceAt(this.pos.x, this.pos.z, this.pos.y), sprint: this.sprinting, crouch: this.crouch > .5, foot: Math.floor(this.stride / Math.PI) & 1 });
    }
    // springs
    const n = Math.max(1, Math.ceil(dt / 0.008)), h = dt / n;
    for (let i = 0; i < n; i++) {
      for (const a of ['x', 'y', 'z']) { this.kickVel[a] += (-this.kick[a] * 260 - this.kickVel[a] * 21) * h; this.kick[a] += this.kickVel[a] * h; }
      this.landVel += (-this.land * 190 - this.landVel * 17) * h; this.land += this.landVel * h;
    }
    if (time.t - (this.lastShot ?? -9) > 0.11) { const f = Math.exp(-7.5 * dt), dx = this.recoil.x * (1 - f), dy = this.recoil.y * (1 - f); this.recoil.x -= dx; this.recoil.y -= dy; this.pitch += dx * 0.12; this.yaw += dy * 0.12; }
    this.trauma = Math.max(0, this.trauma - dt * 1.5); const T = this.trauma * this.trauma, q = time.t * 31;
    if (this.alive && time.t - this.lastHurt > 4.5 && this.health < 100) this.health = Math.min(100, this.health + 34 * dt);
    if (!this.alive) this.deadT = (this.deadT || 0) + dt;
    const dead = this.alive ? 0 : Math.min(1, this.deadT * 1.7), de = 1 - (1 - dead) ** 3;
    this.eye = 1.64 - this.crouch * 0.6 - de * 1.28; const bob = (1 - this.ads * 0.82) * sf * (this.sprinting ? 1.7 : 1) * (this.grounded ? 1 : 0);
    this.bob = damp(this.bob || 0, bob, 9, dt); const st = this.stride;
    this.roll = damp(this.roll, -fx * 0.014 * (1 - this.ads), 8, dt);
    this.eyePos.set(this.pos.x, this.pos.y + this.eye + this.land * 0.35 + -Math.abs(Math.cos(st)) * 0.028 * this.bob + 0.014 * this.bob, this.pos.z);
    this.eyePos.x += cs * Math.sin(st) * 0.014 * this.bob; this.eyePos.z += -sn * Math.sin(st) * 0.014 * this.bob;
    camera.position.copy(this.eyePos); camera.rotation.order = 'YXZ';
    camera.rotation.set(THREE.MathUtils.clamp(this.pitch + this.recoil.x, -1.54, 1.54) + this.kick.x + this.land * 0.05 + T * 0.05 * Math.sin(q * 1.3), this.yaw + this.recoil.y + this.kick.y + T * 0.045 * Math.sin(q * 1.7 + 2), this.roll + this.kick.z + T * 0.05 * Math.sin(q * 1.1 + 4) + Math.sin(st) * 0.0028 * this.bob + de * 0.75);
    const base = this.G.settings.fov, zoom = 1 - this.ads * (1 - 0.78 * this.adsFov); // adsFov<1 = more zoom
    const f = base * zoom + (this.sprinting ? 3.5 : 0) * (1 - this.ads); this.fov = this.ads > 0.01 ? f : damp(this.fov, f, 9, dt || 1); if (Math.abs(camera.fov - this.fov) > 0.01) { camera.fov = this.fov; camera.updateProjectionMatrix(); }
    camera.updateMatrixWorld(); this.forward.set(0, 0, -1).applyQuaternion(camera.quaternion);
  }
}
