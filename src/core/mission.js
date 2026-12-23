// Mission scripts. Stages run in order; dying restarts the current stage. Mission holds what every level shares.
const T = Math.PI / 180;
export class Mission {
  constructor(G, layout) { this.G = G; this.L = layout; this.stage = -1; this.time = 0; this.deaths = 0; this.done = false; this.hold = 0; this.useT = 0; G.events.on('player:death', () => { this.deaths++; this.respawnT = 3.2; }); }
  start(i = 0) { this.holdAt = 0; this.power = undefined; this.time = i ? this.time : 0; this.jump = i > 0; this.enter(i); this.jump = false; }
  spawn(name) { const S = this.L.squads[name], mode = Object.keys(S)[0]; for (const [x, z, yaw, path, kind] of S[mode]) this.queue.push({ pos: [x, 0, z], yaw: yaw * T, squad: name, mode, path, kind }); this.flush(); }
  // Never more than 7 alive, and never pop in where the player can see: queued spawns wait their turn.
  flush() {
    const G = this.G; for (let i = 0; i < this.queue.length && this.count() < 7; i++) {
      const o = this.queue[i], v = new G.THREE.Vector3(o.pos[0], 1.3, o.pos[2]); if (this.st > .5 && v.distanceTo(G.player.eyePos) < 45 && G.physics.clear(G.player.eyePos, v) && (o.wait = (o.wait || 0) + 1) < 240) continue;
      this.queue.splice(i--, 1); G.enemies.spawn(o);
    }
  }
  left(...s) { return this.count(...s) + this.queue.length; }
  count(...s) { return this.G.enemies.list.filter(e => e.alive && (!s.length || s.includes(e.squad))).length; }
  say(who, text, dur = 4.2) { this.G.events.emit('mission:radio', { who, text, dur }); }
  obj(text, p, r) { this.target = p ? { p, r } : null; this.G.events.emit('mission:objective', { text, p, r }); }
  later(t, f) { this.timers.push({ t, f }); }
  enter(i) {
    this.stage = i; this.timers = []; this.queue = []; this.st = 0; this.flags = {}; this.hold = 0; this.holding = false; this.useT = 0; this.prompt = null; const G = this.G; G.enemies.clear(); G.events.emit('mission:stage', { stage: i, stages: this.CP.length });
    if (i === 0 || this.respawning || G.TEST && this.jump) { G.player.spawn(this.CP[i][0], this.CP[i][1] * T); G.player.crouchToggle = false; if (this.respawning) { G.weapons.refill?.(); G.player.safeT = G.time.t + 2.5; } } this.respawning = false; this.begin(i, G);
  }
  // hold E for t seconds inside r metres of p; returns true once
  use(dt, p, r, text, t = 1.2) { if (!this.near(p, r)) return false; this.prompt = text; this.needT = t; if (this.G.input.use) this.useT += dt; else this.useT = 0; if (this.useT < t) return false; this.useT = 0; return true; }
  carry(next) { // keep living enemies when moving forward instead of clearing them
    const G = this.G, live = G.enemies.list.filter(e => e.alive), cl = G.enemies.clear; G.enemies.clear = () => { }; this.enter(next); G.enemies.clear = cl; for (const e of live) e.alert?.(G.player.pos); for (const w of G.weapons.slots || []) w.reserve = w.def.reserveMax; G.events.emit('mission:checkpoint', {});
  }
  near(p, r) { const q = this.G.player.pos; return Math.hypot(q.x - p[0], q.z - p[2]) < r; }
  update(dt) {
    if (this.done || this.stage < 0) return; const G = this.G; this.time += dt; this.st += dt; const q = G.player.pos, Z = this.L.zones.find(z => q.x >= z.x0 && q.x <= z.x1 && q.z >= z.z0 && q.z < z.z1); if (Z && G.zone !== Z) { G.zone = Z; G.events.emit('zone', { id: Z.id, zone: Z }); }
    if (this.respawnT > 0) { this.respawnT -= dt; if (this.respawnT <= 0) { this.respawning = true; G.events.emit('mission:respawn', {}); this.enter(this.stage); } return; }
    for (let i = this.timers.length - 1; i >= 0; i--) if ((this.timers[i].t -= dt) <= 0) { const f = this.timers[i].f; this.timers.splice(i, 1); f(); }
    if (this.queue.length) this.flush(); this.prompt = null; this.tick(dt, G.player.pos.z, this.stage, G.player.pos.x);
  }
  finish() { this.done = true; const c = this.G.combat.stats; this.G.events.emit('mission:complete', { time: this.time, deaths: this.deaths, ...c }); }
}

// LEVEL 1, "Low Water": gate, stacks, dead crane, rail yard and substation, back to the crane, hold, quay.
export class YardMission extends Mission {
  CP = [[[-3, 0, 51], 0], [[-3, 0, 37], 0], [[-9.5, 0, 4], 0], [[-26.5, 0, 5.5], 90], [[-59, 0, -35], 225], [[-2.7, 0, -8.7], 180], [[-3, 0, -26], 0]];
  begin(i, G) {
    const O = this.L.objectives; G.level.setCrane?.(i > 5 ? 1 : 0); if (this.power !== (i > 3)) { this.power = i > 3; G.level.setPower?.(this.power); G.lighting.setPower?.(this.power, true); }
    if (i === 0) { this.obj('Enter the yard through the main gate', [-2.5, 0, 36], 6); this.spawn('gate'); this.later(1.2, () => this.say('OKONJO', 'Wren, you\'re in. Tidewatch has the terminal locked down. The Marrow Line crate leaves with the tide.')); this.later(6.5, () => this.say('OKONJO', 'Get through the gate and into the stacks. Quietly, if they let you.')); }
    if (i === 1) { this.obj('Push through the container stacks', [-3, 0, 3.4], 9); this.spawn(this.count('gate') ? 'canyon' : 'gate'); if (!this.count('canyon')) this.later(14, () => this.spawn('canyon')); }
    if (i === 2) { this.obj('Reach the crane control hut', O.hut.p, 1.7); this.spawn('plaza'); this.say('OKONJO', 'Control hut\'s under the gantry. Bring the crane online and it\'ll do the heavy lifting.'); }
    if (i === 3) { this.obj('Restore power at the rail yard substation', O.power.p, O.power.r); this.spawn('rail1'); this.say('OKONJO', 'No power. They\'ve cut the feed. The substation is across the rail yard, through the gap in the west wall.', 5.5); }
    if (i === 4) { this.obj('Get back and start the crane', O.hut.p, 1.7); this.spawn('back1'); this.say('OKONJO', 'Lights are up. So is every head in the yard. Back to the hut, move.'); }
    if (i === 5) { this.holding = true; this.obj('Hold the hut while the crane lowers the crate', O.hut.p, 0); G.events.emit('mission:crane', { on: true }); this.say('OKONJO', 'Crane\'s moving. Everyone in that yard just heard it. Dig in.'); const t0 = this.holdAt || 0; this.st = t0; // after a death, restart at the wave you reached, not at zero
      const at = (t, f) => { if (t >= t0) this.later(t - t0 + (t === t0 ? 2 : 0), () => { this.holdAt = t; f(); }); };
      at(3, () => this.spawn('wave1')); at(24, () => this.spawn('wave2')); at(47, () => { this.spawn('wave3'); this.say('TIDEWATCH', 'All units, control hut! Shut that crane down!', 3); }); }
    if (i === 6) { this.obj('Get to the gangway', O.extract.p, 2.2); this.spawn('quay'); this.say('OKONJO', 'Crate\'s down and tagged. Gangway\'s ahead. Finish it, Wren.'); }
  }
  tick(dt, z, s, x) {
    const G = this.G, O = this.L.objectives, F = this.flags;
    if (s === 0 && z < 38.5) this.carry(1);
    else if (s === 1) { if (z < 24 && !this.count('canyon') && !F.c) { F.c = 1; if (this.timers.length) { this.timers.length = 0; this.spawn('canyon'); } } if (z < 4 && x > -30) this.carry(2); }
    else if (s === 2) { const n = this.st < 90 ? this.left() : 0; if (n > 1) { if (this.near(O.hut.p, 1.7)) this.prompt = 'Clear the plaza first'; } else if (this.use(dt, O.hut.p, 1.7, 'Hold E to start the crane')) { G.events.emit('mission:dead', { p: O.hut.p }); this.carry(3); } }
    else if (s === 3) { if (x < -41 && !F.r) { F.r = 1; this.spawn('rail2'); this.say('TIDEWATCH', 'Contact, rail yard! She\'s going for the power!', 3); } if (x < -48 && z < -12 && !F.s) { F.s = 1; this.spawn('sub'); } if (this.use(dt, O.power.p, O.power.r, 'Hold E to restore the power', 1.6)) { this.power = true; G.level.setPower?.(true); G.lighting.setPower?.(true); G.events.emit('mission:power', { on: true, p: O.power.p }); this.carry(4); } }
    else if (s === 4) { if (x > -36 && !F.b) { F.b = 1; this.spawn('back2'); } const n = this.st < 90 ? this.left() : 0; if (n > 1) { if (this.near(O.hut.p, 1.7)) this.prompt = 'Clear the plaza first'; } else if (this.use(dt, O.hut.p, 1.7, 'Hold E to start the crane', 1.4)) this.carry(5); }
    else if (s === 5) { this.hold = Math.min(1, this.st / 70); G.level.setCrane?.(Math.min(1, this.st / 66)); if ((this.st > 70 && this.left() <= 1) || this.st > 105) this.carry(6); }
    else if (s === 6) { if (this.left() > 1 && this.st < 100) { if (this.near(O.extract.p, 2.2)) this.prompt = 'Clear the quay first'; } else if (this.use(dt, O.extract.p, 2.2, 'Hold E to board', 1)) this.finish(); }
  }
}
