// LEVEL 2, "Dead Reckoning": deck, cargo hold, engine room, crew deck, bridge. Lifts and heavy doors are run here too.
import { Mission } from './mission.js';
const ss = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
export class ShipMission extends Mission {
  CP = [[[11, 0, 58.6], 50], [[0, 0, -22.2], 0], [[0, 0, -77.6], 0], [[0, 0, -109.6], 0], [[0, 0, -134], 0], [[4.2, 0, -163], 0], [[0, 0, -177], 0]];
  constructor(G, L) { super(G, L); this.D = L.doors; for (const k in this.D) this.D[k].open = 0; this.ride = null; }
  // a door is solid until it is mostly open. The level reads door.open (0 shut .. 1 open) to move the mesh.
  setDoor(id, v) { const d = this.D[id], P = this.G.physics, solid = v < .8; d.open = v; if (solid !== !!d.solid) { d.solid = solid; solid ? P.add(d) : P.remove(d); P.build(); } }
  begin(i, G) {
    const O = this.L.objectives; this.ride = this.arrive = null; this.setDoor('deck', 1); this.setDoor('hold', 1); this.setDoor('water', i > 1 ? 1 : 0); this.setDoor('engine', i > 2 ? 1 : 0); this.setDoor('crew', 1); this.valves = [i > 2, i > 2]; G.level.setValve?.(0, i > 2); G.level.setValve?.(1, i > 2);
    if (this.engines !== (i < 3)) { this.engines = i < 3; G.level.setEngines?.(this.engines); G.lighting.setEngines?.(this.engines, true); G.events.emit('mission:engines', { on: this.engines, quiet: true }); } this.dawn = i > 5 ? .15 : 0; G.lighting.setDawn?.(this.dawn);
    if (i > 1 && this.respawning) G.weapons.give?.('marksman');
    if (i === 0) { this.obj('Cross the deck to the cargo lift', O.liftDown.p, 1.3); this.spawn('deck1'); this.later(1.2, () => this.say('OKONJO', 'You\'re aboard the Meridian, Wren. She has cast off with half of Tidewatch below decks.')); this.later(6.5, () => this.say('OKONJO', 'Work forward to the cargo lift. Mind the weather.')); }
    if (i === 1) { this.obj('Fight through the hold to the engine room door', O.door.p, 1.5); this.spawn('hold1'); this.later(2, () => this.say('OKONJO', 'Somebody left an arms crate open by the lift. Help yourself.')); }
    if (i === 2) { this.valve(); this.spawn('eng1'); this.say('OKONJO', 'That\'s her heart. Two fuel valves, one each side. Shut both and she stops.'); }
    if (i === 3) { this.obj('Take the crew lift up', O.liftUp.p, 1.3); this.spawn('eng3'); this.say('OKONJO', 'Engines are dying. Crew lift\'s at the far end. Get up to the bridge before they restart her.'); }
    if (i === 4) { this.obj('Clear a way through the crew deck', O.bridge.p, 2); this.spawn('crew1'); this.say('OKONJO', 'Tight corners up here. Take it slow.'); }
    if (i === 5) { this.obj('Take the bridge', O.helm.p, 1.5); this.spawn('bridge1'); this.say('TIDEWATCH', 'She is on the bridge deck! Breakwater, hold that helm!', 3.4); }
    if (i === 6) { this.holding = true; this.obj('Hold the bridge while she comes about', O.helm.p, 0); G.events.emit('mission:helm', { p: O.helm.p }); this.say('OKONJO', 'She\'s answering the helm. Hold them off until she\'s round, and we\'ll have the harbour launch alongside.'); const t0 = this.holdAt || 0; this.st = t0;
      const at = (t, f) => { if (t >= t0) this.later(t - t0 + (t === t0 ? 2 : 0), () => { this.holdAt = t; f(); }); }; at(3, () => this.spawn('bw1')); at(24, () => { this.spawn('bw2'); this.say('TIDEWATCH', 'Everyone left, up the stairs! Now!', 3); }); }
  }
  valve() { const n = this.valves.filter(Boolean).length, k = this.valves[0] ? 1 : this.valves[1] ? 0 : -1, V = this.L.objectives.valves; this.obj(`Shut the fuel valves: ${n} of 2`, V[k < 0 ? 0 : k].p, 1.5); }
  // lift: step in, door shuts, the cab jumps to its twin while you cannot see out, hums for a while, door opens
  lift(dt, L, next) {
    const G = this.G, P = G.player.pos; if (!this.ride) { if (Math.abs(P.x - L.x) < 1.15 && Math.abs(P.z - L.z) < 1.35) { this.ride = { t: 0, L }; G.events.emit('lift:start', { down: L.dz > -14.5 || L.from === 'deck', pos: [L.x, 1.5, L.z] }); } return; }
    const R = this.ride, a = R.t; R.t += dt; if (a < 1.1) this.setDoor(L.from, 1 - ss(R.t / 1)); // if someone steps back out in time, start again
    if (!R.moved && R.t < 1.1 && Math.abs(P.z - L.z) > 1.7) { this.ride = null; this.setDoor(L.from, 1); return; }
    if (!R.moved && R.t >= 1.15) { R.moved = 1; G.enemies.clear(); this.queue.length = 0; this.setDoor(L.to, 0); P.z += L.dz; G.player.update(0); G.events.emit('lift:move', { dz: L.dz }); }
    if (R.moved && R.t < 6) G.player.addTrauma(dt * (R.t < 1.8 || R.t > 5.4 ? 1.9 : 1.55)); if (R.t > 6 && a <= 6) G.events.emit('lift:stop', {}); if (R.t > 6.3) this.setDoor(L.to, ss((R.t - 6.3) / 1)); if (R.t > 6.3 && !R.next) { R.next = 1; const r = this.ride; this.carry(next); this.setDoor(L.to, 0); this.arrive = { id: L.to, t: r.t }; }
  }
  tick(dt, z, s) {
    const G = this.G, O = this.L.objectives, F = this.flags, L = this.L.lifts;
    if (this.arrive) { const A = this.arrive; A.t += dt; this.setDoor(A.id, ss((A.t - 6.3) / 1)); if (A.t > 7.4) this.arrive = null; }
    if (s === 0) { if (z < 35 && !F.a) { F.a = 1; this.spawn('deck2'); } if (z < 17 && !F.b) { F.b = 1; this.spawn('deck3'); } if (this.left() > 1 && this.st < 150 && !this.ride) { if (this.near(O.liftDown.p, 2.4)) this.prompt = 'Clear the deck first'; } else this.lift(dt, L.down, 1); }
    else if (s === 1) {
      if (!F.gun && !G.weapons.has?.('marksman') && this.use(dt, O.armoury.p, O.armoury.r, 'Hold E to take the rifle', .6)) { F.gun = 1; G.weapons.give?.('marksman'); G.events.emit('mission:pickup', { id: 'marksman', p: O.armoury.p }); }
      if (z < -42 && !F.a) { F.a = 1; this.spawn('hold2'); }
      if (!F.w && this.use(dt, O.door.p, O.door.r, 'Hold E to unseal the door', 1.4)) { F.w = .001; G.events.emit('door:start', { id: 'water', pos: [0, 1.4, -76] }); this.spawn('holdWave'); this.obj('Hold on while the door unseals', O.door.p, 0); this.say('TIDEWATCH', 'She is at the engine room door! Stop her!', 3); }
      if (F.w) { F.w += dt; this.holding = F.w < 16; this.hold = Math.min(1, F.w / 16); if (F.w > 16) { this.setDoor('water', ss((F.w - 16) / 3)); if (!F.o) { F.o = 1; this.obj('Enter the engine room', [0, 0, -78], 1.5); G.events.emit('door:open', { id: 'water', pos: [0, 1.4, -76] }); } } if (z < -77) this.carry(2); }
    } else if (s === 2) { O.valves.forEach((v, k) => { if (!this.valves[k] && this.use(dt, v.p, v.r, 'Hold E to shut the valve', 1.6)) { this.valves[k] = true; G.level.setValve?.(k, true); G.events.emit('valve:shut', { n: k, p: v.p }); if (this.valves[0] && this.valves[1]) { this.engines = false; G.level.setEngines?.(false); G.lighting.setEngines?.(false); G.events.emit('mission:engines', { on: false }); this.carry(3); this.setDoor('water', 1); this.doorT = 0; } else { this.valve(); this.spawn('eng2'); this.say('TIDEWATCH', 'Breakwater to the engine room. Break her.', 3); } } }); }
    else if (s === 3) { if (this.D.engine.open < 1 && !this.ride) this.setDoor('engine', Math.min(1, this.D.engine.open + dt)); this.left() > 1 && this.st < 60 && !this.ride ? this.near(O.liftUp.p, 2.6) && (this.prompt = 'Clear the engine room first') : this.lift(dt, L.up, 4); }
    else if (s === 4) { if (z < -146 && !F.a) { F.a = 1; this.spawn('crew2'); } if (z < -166.6) this.carry(5); }
    else if (s === 5) { const n = this.st < 150 ? this.left() : 0; if (n > 0) { if (this.near(O.helm.p, 1.6)) this.prompt = 'Clear the bridge first'; } else if (this.use(dt, O.helm.p, 1.6, 'Hold E to take the helm', 1.4)) this.carry(6); }
    else if (s === 6) { this.hold = Math.min(1, this.st / 50); this.dawn = .15 + .85 * ss(this.st / 50); G.lighting.setDawn?.(this.dawn); if ((this.st > 50 && this.left() <= 1) || this.st > 95) this.finish(); }
  }
}
