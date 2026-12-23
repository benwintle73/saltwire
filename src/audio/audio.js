// Saltwire audio engine. Event driven (docs/CONTRACT.md) plus a light poll of player / enemies / mission.
//   voices -> buses (weapons enemies world ambience | music ui) -> [diegetic: health lowpass] -> glue compressor -> limiter -> safety clip -> volume
//   warnings (heavy wind-up) skip the health lowpass and the ducking, and duck everything else
//   sends  -> one convolver per kind of room, blended by where the player stands
// What a level sounds like (rooms, beds, machines, small life, score) lives in yard.js (level 1) and ship.js (level 2).
// Mix levels live in tools/audio/build.py (loudness table); numbers here are only context: distance, state, variation.
import { Bank } from './bank.js'; import { clamp, lerp, smooth, rnd } from './util.js'; import { yard } from './yard.js'; import { ship } from './ship.js';
const BUSES = ['weapons', 'enemies', 'world', 'ambience', 'music', 'ui', 'warn'];
const LIMIT = { gun: 4, tail: 3, handling: 5, casing: 5, impact: 9, ricochet: 3, whiz: 4, efire: 9, efar: 6, bark: 3, estep: 5, step: 4, body: 4, feedback: 4, drip: 4, warn: 2, heavy: 5, misc: 16 }, MAXV = 56; // simultaneous voices per group
const SURF = { metal: 'metal', concrete: 'concrete', wood: 'wood', wet: 'wet' };
const BEAT = .6, CARRY = new Set(['ui', 'warn', 'music']), heavy = p => p.kind === 'heavy' || p.heavy === true || p.enemy?.kind === 'heavy' || p.enemy?.heavy === true;

class AudioEngine {
  constructor(G) {
    this.G = G; this.scape = G.layout.id === 2 ? ship : yard; this.bank = new Bank(G.assetBase + 'audio/', G.mobile ? 24000 : 0, G.layout.id === 2 ? 2 : 1); this.ctx = null; this.on = false; this.voices = []; this.last = new Map(); this.count = {}; this.heard = {}; /* asked for / actually started: read by tools/dev/audio */ this.loops = new Map(); this.occ = new WeakMap();
    this.rooms = this.scape.rooms; this.room = {}; this.want = {}; for (const r of this.rooms) this.room[r] = this.want[r] = r === this.scape.start ? 1 : 0; this.near = 9; this.timers = {}; this.powered = false; this.engineOn = true; this.duckWarn = 0; this.warnEnd = 0; this.inside = 0; this.heat = 0; this.calm = 9; this.layer = {}; this.duckGun = 0; this.duckRadio = 0; this.radioEnd = 0; this.t5 = 0; this.t10 = 0; this.rays = 0; this.impacts = 0; this.shots = 0; this.lastShot = -9; this.lastHit = -9; this.hitRank = 0; this.beatT = 0; this.pend = {}; this.done = false; this.dead = false; this.barkT = {};
    this.v = new G.THREE.Vector3(); this.bedKeys = new Set(this.scape.loops.filter(l => l[1] === 'ambience').map(l => l[0])); this.up = new G.THREE.Vector3(); this.fw = new G.THREE.Vector3(); this.tmp = new G.THREE.Vector3();
    const L = G.layout; this.metal = L.boxes.filter(b => this.scape.metal.test(b.kind)); this.lamps = (L.lights || []).filter(l => /flood|wall|strip/.test(l.type)).map(l => ({ x: l.p[0], y: l.p[1], z: l.p[2], power: !!l.power, zone: l.zone }));
    this.gens = L.boxes.filter(b => b.kind === 'generator' || b.kind === 'genset').map(g => ({ x: g.x, y: 1.2, z: g.z, ship: g.kind === 'genset' })); this.bind(); this.dom(); if (!G.TEST) this.bank.load().then(() => this.startLoops());
  }
  // ---------------------------------------------------------------- lifecycle
  resume() {
    try {
      if (!this.ctx) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return; let c; try { c = new C({ sampleRate: 48000, latencyHint: 'interactive' }); } catch { c = new C(); } this.attach(c); }
      this.on = true; this.bank.load().then(() => this.startLoops()); clearTimeout(this.offT); this.ctx.resume?.().catch(() => { }); const t = this.ctx.currentTime, v = this.vol.gain; v.cancelScheduledValues(t); v.setTargetAtTime(this.volume(), t, .06);
      if (this.done) { this.done = false; this.dead = false; this.heat = 0; }
    } catch (e) { console.warn('audio off:', e.message); this.ctx = null; this.on = false; }
  }
  pause() { if (!this.ctx) return; const t = this.ctx.currentTime; this.vol.gain.cancelScheduledValues(t); this.vol.gain.setTargetAtTime(0, t, .025); clearTimeout(this.offT); this.offT = setTimeout(() => { this.on = false; this.ctx.suspend?.().catch(() => { }); }, 130); }
  volume() { return clamp(this.G.settings.volume ?? .8, 0, 1) ** 1.6; }
  attach(ctx) { // builds the graph on any BaseAudioContext (tests pass an OfflineAudioContext)
    const x = this.ctx = ctx, gain = (v = 1) => { const g = x.createGain(); g.gain.value = v; return g; }; this.voices.length = 0; this.loops.clear(); this.layer = {}; this.bus = {}; this.duck = {};
    this.vol = gain(this.volume()); this.vol.connect(x.destination);
    const clip = x.createWaveShaper(), n = 4097, c = new Float32Array(n); for (let i = 0; i < n; i++) { const v = (i / (n - 1) * 2 - 1), a = Math.abs(v); c[i] = Math.sign(v) * (a < .8 ? a : .8 + .17 * Math.tanh((a - .8) / .17)); } clip.curve = c; clip.connect(this.vol);
    const dyn = (th, knee, ratio, a, r, out, mk) => { const d = x.createDynamicsCompressor(); d.threshold.value = th; d.knee.value = knee; d.ratio.value = ratio; d.attack.value = a; d.release.value = r; const g = gain(mk); d.connect(g).connect(out); return d; };
    this.lim = dyn(-2.5, 1, 20, .001, .07, clip, .865); this.glue = dyn(-13, 10, 2.4, .022, .16, this.lim, .723); // trims cancel the node's built-in make-up gain (tools/dev/audio/makeup.mjs). Slow glue attack lets the first 20 ms of a shot through
    const pre = this.pre = gain(.88); pre.connect(this.glue); this.muffle = x.createBiquadFilter(); this.muffle.type = 'lowpass'; this.muffle.frequency.value = 20000; this.muffle.Q.value = .4; this.muffle.connect(pre);
    for (const b of BUSES) { const g = this.bus[b] = gain(), d = this.duck[b] = gain(); g.connect(d); d.connect(CARRY.has(b) ? pre : this.muffle); }
    this.send = gain(); this.wet = gain(.8); this.wet.connect(this.muffle); this.roomIn = {}; for (const r of this.rooms) { this.roomIn[r] = gain(this.room[r]); this.send.connect(this.roomIn[r]); } this.conv = {}; this.panner(0, 0, 0, true); /* makes the browser load its HRTF set now, not on the first shot */ if (this.bank.snd.size) this.startLoops();
  }
  // room impulses must match the context's rate, and phones decode at 24 kHz
  atRate(b) {
    const x = this.ctx, k = b.sampleRate / x.sampleRate; if (k === 1) return b; const n = Math.max(1, Math.round(b.length / k)), o = x.createBuffer(b.numberOfChannels, n, x.sampleRate);
    for (let c = 0; c < b.numberOfChannels; c++) { const s = b.getChannelData(c), d = o.getChannelData(c); for (let i = 0; i < n; i++) { const p = i * k, j = p | 0, f = p - j; d[i] = ((s[j] || 0) * (1 - f) + (s[j + 1] || 0) * f) * k; } } return o;
  }
  startLoops() { // called when both the context and the bank exist; safe to call twice
    if (!this.ctx || this.loops.size) return; const x = this.ctx, t0 = this.t0 = x.currentTime + .12;
    for (const r of this.rooms) { const ir = this.bank.get('ir_' + r)?.[0]; if (!ir) continue; const c = x.createConvolver(), g = x.createGain(); c.normalize = false; c.buffer = this.atRate(ir.b); g.gain.value = ir.g; this.roomIn[r].connect(c).connect(g).connect(this.wet); this.conv[r] = c; }
    for (const [name, bus] of [...this.scape.loops, ['carrier', 'ui']]) this.loop(name, name, bus, t0);
    for (const [key, name, bus] of [...this.scape.spatial, ['hum0', 'hum', 'world'], ['hum1', 'hum', 'world'], ['gen', 'generator', 'world']]) this.loop(key, name, bus, key === 'hum1' ? t0 + 1.7 : t0, true); this.beds(1, true);
  }
  loop(key, name, bus, t, spatial) {
    const s = this.bank.get(name)?.[0]; if (!s) return; const x = this.ctx, src = x.createBufferSource(), g = x.createGain(), lp = x.createBiquadFilter(); src.buffer = s.b; src.loop = true; g.gain.value = 0; lp.type = 'lowpass'; lp.frequency.value = 20000; lp.Q.value = .3; src.connect(lp).connect(g); let p = null;
    if (spatial) { p = this.panner(0, 0, 0, false); g.connect(p).connect(this.bus[bus]); const w = x.createGain(); w.gain.value = .2; p.connect(w).connect(this.send); } else g.connect(this.bus[bus]); src.start(t); this.loops.set(key, { g, lp, p, k: s.g, v: 0, src, f: 20000 });
  }
  setLoop(key, v, tau = .25, at) { const l = this.loops.get(key); if (!l || Math.abs(l.v - v) < .003 && (v || !l.v)) return; l.v = v; l.g.gain.setTargetAtTime(v * l.k, at ?? this.ctx.currentTime, tau); }
  tone(key, f, tau = .15) { const l = this.loops.get(key); if (!l || Math.abs(l.f - f) < f * .02) return; l.f = f; l.lp.frequency.setTargetAtTime(Math.min(20000, f), this.ctx.currentTime, tau); }
  // seconds until the next beat (or multiple of q seconds) at least `min` away: stings land on the score's grid
  toBeat(min = 0, q = BEAT) { if (!this.ctx || this.t0 === undefined) return min; const t = this.ctx.currentTime + min; return this.t0 + Math.ceil((t - this.t0) / q) * q - this.ctx.currentTime; }
  // restart loops so that their bar one was `into` seconds ago (null: back on the common grid). Used when the score must follow a clock, or a machine starts again
  regrid(keys, into) {
    if (!this.ctx) return; const x = this.ctx, wait = this.toBeat(.05), t = x.currentTime + wait; if (into !== null) { const off = into + wait; this.t0 = t - Math.round(off / BEAT) * BEAT; }
    for (const k of keys) { const l = this.loops.get(k); if (!l) continue; const s = x.createBufferSource(), d = l.src.buffer.duration, old = l.src; s.buffer = old.buffer; s.loop = true; s.connect(l.lp); s.start(t, ((t - this.t0) % d + d) % d); old.stop(t); l.src = s; old.onended = () => old.disconnect(); }
  }
  // ---------------------------------------------------------------- voices
  panner(px, py, pz, hrtf) { const p = this.ctx.createPanner(); p.panningModel = hrtf ? 'HRTF' : 'equalpower'; p.distanceModel = 'linear'; p.rolloffFactor = 0; this.place(p, px, py, pz); return p; }
  place(p, a, b, c) { if (p.positionX) { p.positionX.value = a; p.positionY.value = b; p.positionZ.value = c; } else p.setPosition(a, b, c); }
  pick(name, a) { const n = a.length; if (n < 2) return 0; const l = this.last.get(name) || [-1, -1]; let i; do i = Math.random() * n | 0; while (i === l[0] || n > 3 && i === l[1]); l[1] = l[0]; l[0] = i; this.last.set(name, l); return i; } // random, never the last one (or two)
  // occlusion 0 open .. 1 blocked: a direct ray, then one over the top. Cached per source and rate limited.
  occlusion(pos, key) {
    const e = this.G.camera.position, t = this.G.time.t; let c = key && this.occ.get(key); if (c && t - c.t < .2) return c.v; if (this.rays > 7) return c ? c.v : .4; this.rays++;
    const a = this.tmp.set(pos.x, pos.y, pos.z), d = a.distanceTo(e); if (d < 1.2) return 0; a.x += (e.x - a.x) / d * .12; a.y += (e.y - a.y) / d * .12; a.z += (e.z - a.z) / d * .12; // start just off the surface that was hit
    let v = 0; if (!this.G.physics.clear(e, a)) { this.v.set((e.x + a.x) / 2, 3.4, (e.z + a.z) / 2); v = this.G.physics.clear(e, this.v) && this.G.physics.clear(this.v, a) ? .5 : 1; } if (key) { if (!c) this.occ.set(key, c = {}); c.v = v; c.t = t; } return v;
  }
  /** o: {pos, bus, group, gain, rate, vary (pitch +-), ref, max, hrtf, send, key, delay, pan, lp, occ:false} */
  play(name, o = {}) {
    const n = this.count; n[name] = (n[name] || 0) + 1; if (!this.on || !this.ctx) return null; const set = this.bank.get(name); if (!set) return null;
    const x = this.ctx, G = this.G, group = o.group || 'misc'; let g = (o.gain ?? 1) * 10 ** (rnd(-.7, .7) / 20), fc = o.lp || 20000, d = 0, send = o.send ?? .12;
    if (o.pos) {
      const c = G.camera.position; d = Math.hypot(o.pos.x - c.x, o.pos.y - c.y, o.pos.z - c.z); if (d > (o.max || 70)) return null; const ref = o.ref || 3; g *= ref / Math.max(ref, d) * (1 - smooth((o.max || 70) * .7, o.max || 70, d));
      const k = o.occ === false ? 0 : this.occlusion(o.pos, o.key); fc = Math.min(fc, 20000 * Math.exp(-d / 42)) * lerp(1, .11, k); g *= lerp(1, .5, k); send *= 1 + Math.min(3, d / 10) + k; if (g < .0012) return null;
    }
    let same = 0, old = null; for (const v of this.voices) if (v.group === group && !v.dying) { same++; if (!old) old = v; } if (same >= (LIMIT[group] || 6)) this.kill(old, .02);
    if (this.voices.length >= MAXV) { if (group === 'casing' || group === 'drip' || group === 'estep' || group === 'step') return null; const q = this.voices.find(v => !v.dying && v.group !== 'gun' && v.group !== 'feedback'); if (q) this.kill(q, .02); }
    const s = set[this.pick(name, set)], src = x.createBufferSource(), a = x.createGain(), nodes = [src, a], at = x.currentTime + (o.delay || 0); src.buffer = s.b; src.playbackRate.value = (o.rate || 1) * (1 + rnd(-1, 1) * (o.vary ?? .025)); a.gain.value = g * s.g; let tail = src;
    if (fc < 16000) { const f = x.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = Math.max(220, fc); f.Q.value = .3; tail.connect(f); tail = f; nodes.push(f); } tail.connect(a); tail = a;
    if (o.pos) { const p = this.panner(o.pos.x, o.pos.y, o.pos.z, o.hrtf && d < 45); tail.connect(p); tail = p; nodes.push(p); } else if (o.pan && x.createStereoPanner) { const p = x.createStereoPanner(); p.pan.value = o.pan; tail.connect(p); tail = p; nodes.push(p); }
    tail.connect(this.bus[o.bus || 'world']); if (send > .001) { const w = x.createGain(); w.gain.value = send; tail.connect(w).connect(this.send); nodes.push(w); }
    const v = { src, g: a, group, key: o.key, end: at + s.b.duration / src.playbackRate.value, dying: false }; src.onended = () => { for (const q of nodes) q.disconnect(); const i = this.voices.indexOf(v); if (i >= 0) this.voices.splice(i, 1); }; src.start(at); this.voices.push(v); this.heard[name] = (this.heard[name] || 0) + 1; return v;
  }
  kill(v, tau = .02) { if (!v || v.dying) return; v.dying = true; const t = this.ctx.currentTime; v.g.gain.cancelScheduledValues(t); v.g.gain.setTargetAtTime(0, t, tau); try { v.src.stop(t + tau * 6); } catch { } }
  // ---------------------------------------------------------------- events
  bind() {
    const G = this.G, E = G.events, on = (n, f) => E.on(n, p => { try { f(p || {}); } catch (e) { if (!this.warned) { this.warned = true; console.warn('audio event', n, e.stack); } } }), now = () => this.ctx?.currentTime || 0, sg = id => /shotgun|dock|12/i.test(String(id));
    on('weapon:fire', p => {
      const m = p.id === 'marksman', s = sg(p.id), t = now(), gap = t - this.lastShot, burst = gap < .22; this.lastShot = t; this.shots = burst ? this.shots + 1 : 0; this.duckGun = 1; this.stir(this.live ? m ? .07 : .03 : 0, .62);
      this.play(this.or(m ? 'marksman' : s ? 'shotgun' : 'carbine', 'shotgun'), { bus: 'weapons', group: 'gun', gain: burst ? .93 : 1.05, vary: .02, send: .05 });
      // One tail at a time: each round chokes the previous tail, so full auto keeps a steady roar and only the last round rings out.
      if (this.shotTail) this.kill(this.shotTail, m ? .07 : .035); const k = this.scape.tail(this); this.shotTail = this.play(this.or(`tail_${m ? 'm' : s ? 's' : 'c'}_${k}`, `tail_s_${k}`), { bus: 'weapons', group: 'tail', gain: burst ? .8 : 1, send: 0 });
      const low = m ? 2 : 6; if (!s && p.mag > 0 && p.mag <= low) this.play('dry', { bus: 'weapons', group: 'handling', gain: 1.1 + (low - p.mag) * .16, rate: (m ? .8 : 1.05) + (low - p.mag) * .05, vary: 0, send: 0 }); // follower rattle: the magazine is nearly empty
    });
    on('weapon:dry', p => this.play('dry', { bus: 'weapons', group: 'handling', gain: 1.5, rate: p.id === 'marksman' ? .82 : 1 }));
    on('weapon:reload', p => { const m = p.id === 'marksman', s = sg(p.id), own = m && this.bank.get('mk_' + p.step), o = { bus: 'weapons', group: 'handling', send: .06, rate: own ? 1 : m ? .84 : s ? .94 : 1 }; if (p.step === 'start' || p.step === 'end') this.play('rustle', { ...o, gain: m ? 2 : 1.6 }); else if (/^(magout|magin|bolt|shell|pump)$/.test(p.step)) this.play(own ? 'mk_' + p.step : p.step, o); });
    on('weapon:switch', p => this.play('switch', { bus: 'weapons', group: 'handling', rate: p.id === 'marksman' ? .8 : sg(p.id) ? .92 : 1.03, gain: p.id === 'marksman' ? 1.3 : 1 }));
    on('weapon:ads', p => this.play(p.on ? 'adson' : 'adsoff', { bus: 'weapons', group: 'handling', send: .02 }));
    on('weapon:shell', p => this.play(sg(p.id) ? 'hull' : p.surface === 'metal' ? 'case_metal' : 'case_wet', { pos: p.pos, group: 'casing', ref: 1.6, max: 14, vary: .06, occ: false, send: .06, rate: p.id === 'marksman' || p.id !== 'shotgun' && G.weapons?.hud?.().id === 'marksman' ? .7 : 1 }));
    on('impact', p => {
      if (this.impacts++ > 3) return; const s = SURF[p.surface] || 'metal', own = p.source === 'player'; this.play('imp_' + s, { pos: p.point, group: 'impact', ref: 3.5, max: 60, vary: .07, gain: own ? .85 : 1.05, send: .16 }); // a shotgun blast lands 8 pellets in a frame: four are plenty
      const g = p.dir && p.normal ? Math.abs(p.dir.x * p.normal.x + p.dir.y * p.normal.y + p.dir.z * p.normal.z) : 1; if (s !== 'wood' && Math.random() < (g < .45 ? .4 : .09)) this.play('ricochet', { pos: p.point, group: 'ricochet', ref: 4, max: 55, vary: .14, hrtf: true, send: .2, delay: .004 });
    });
    on('bullet:whiz', p => this.play('whiz', { pos: p.point, group: 'whiz', ref: 1.2, max: 8, gain: clamp(1.25 - p.dist * .35, .4, 1.1), vary: .09, hrtf: true, occ: false, send: .05 }));
    on('enemy:hit', p => {
      const shrug = heavy(p) && p.enemy?.lastHit?.kind === 'armour' && !p.killed; /* plate soaked it: dull tick, loud armour */ const t = now(), rank = p.killed ? 3 : p.part === 'head' ? 2 : 1, o = { bus: 'ui', group: 'feedback', send: 0, vary: .012 }; if (t - this.lastHit > .045 || rank > this.hitRank) { this.lastHit = t; this.hitRank = rank; if (rank === 3) { this.play('kill', o); if (p.part === 'head') this.play('head', o); else this.play('hit', o); } else this.play(rank === 2 ? 'head' : 'hit', shrug ? { ...o, gain: .45, rate: .8 } : o); }
      if (this.impacts++ < 4) { this.play('imp_body', { pos: p.point, group: 'impact', ref: 4, max: 50, vary: .06, occ: false }); if (shrug || p.part !== 'limb' && Math.random() < .55) this.play('armour', { gain: shrug ? 1.8 : 1, rate: shrug ? .8 : 1, pos: p.point, group: 'impact', ref: 4, max: 50, vary: .07, occ: false }); } this.stir(.05, .9);
    });
    on('enemy:death', p => { for (const v of this.voices) if (v.key === p.enemy && (v.group === 'bark' || v.group === 'warn')) this.kill(v, .012); if (heavy(p)) { this.warnEnd = 0; this.play(this.or('hv_death', 'bodyfall'), { pos: p.pos || p.enemy.pos, bus: 'enemies', group: 'heavy', ref: 7, max: 70, vary: .03, occ: false, send: .2 }); return; } this.play('bodyfall', { pos: p.pos || p.enemy.pos, group: 'body', ref: 3.5, max: 40, delay: .16, send: .14 }); });
    on('enemy:fire', p => {
      const q = p.pos || p.enemy?.pos; if (!q) return; const c = G.camera.position, d = Math.hypot(q.x - c.x, q.z - c.z), f = smooth(12, 38, d) * Math.PI / 2, o = { pos: q, bus: 'enemies', key: p.enemy, vary: .035, max: 130 }, H = heavy(p), nr = H ? this.or('hv_near', 'enemy_near') : 'enemy_near', fr = H ? this.or('hv_far', 'enemy_far') : 'enemy_far', k = H && nr === 'enemy_near' ? .72 : 1; o.rate = k;
      if (Math.cos(f) > .05) this.play(nr, { ...o, group: 'efire', ref: H ? 7 : 5.5, gain: Math.cos(f), hrtf: true, send: .13 }); if (Math.sin(f) > .05) this.play(fr, { ...o, group: 'efar', ref: H ? 18 : 14, gain: Math.sin(f), send: .06 }); this.stir(d < 45 ? H ? .1 : .05 : .03, H ? 1.05 : .9);
    });
    on('enemy:bark', p => { const t = now(), e = p.enemy, y = p.type; if (!B.has(y)) return; if (y !== 'hurt' && t - (this.barkT.any || -9) < .55 || t - (this.barkT[y] || -9) < (y === 'hurt' ? .35 : 1.3)) return; this.barkT.any = this.barkT[y] = t; const q = this.tmp2 ||= { x: 0, y: 0, z: 0 }; q.x = e.pos.x; q.y = e.pos.y + 1.6; q.z = e.pos.z; let r = 1; if (e) r = heavy(p) ? .72 : (this.voiceOf ||= new WeakMap()).get(e) || (this.voiceOf.set(e, r = rnd(.9, 1.1)), r); this.play('bark_' + y, { pos: q, key: e, bus: 'enemies', group: 'bark', ref: 5, max: 65, rate: r, vary: .015, hrtf: true, send: .2 }); if (y !== 'lost') this.stir(.1, .5); });
    on('enemy:step', p => p.pos && (heavy(p) ? this.play(this.or('hv_step', 'estep'), { pos: p.pos, bus: 'enemies', group: 'heavy', ref: 5, max: 46, vary: .05, key: p.enemy, send: .22 }) : this.play('estep', { pos: p.pos, bus: 'enemies', group: 'estep', ref: 2.5, max: 24, vary: .06, key: p.enemy })));
    // the heavy. Its wind-up is a warning first and a sound second: own bus, no occlusion, and everything else steps back while it lasts
    on('heavy:windup', p => { const q = this.spot(p, 1.7), d = p.dur || p.t || 0; if (!q) return; this.stir(.25, 1.1); this.warnEnd = now() + (d || 1.35); this.warnV = this.play(this.or('hv_windup', 'alarm'), { pos: q, bus: 'warn', group: 'warn', key: p.enemy, ref: 16, max: 90, rate: d ? clamp(1.35 / d, .6, 1.7) : 1, vary: 0, hrtf: true, occ: false, send: .1 }); });
    on('heavy:bash', p => { const o = { pos: this.spot(p, 1), bus: 'enemies', group: 'heavy', ref: 6, max: 40, occ: false, send: .2 }; if (o.pos) { this.play(this.or('hv_step', 'land'), { ...o, gain: 1.9 }); this.play('imp_metal', o); } });
    on('heavy:plate', p => { const q = p.point || this.spot(p, 1.4); if (q) this.play(this.or('hv_plate', 'armour'), { pos: q, bus: 'enemies', group: 'heavy', ref: 9, max: 70, vary: .05, occ: false, send: .2 }); });
    on('heavy:stagger', p => { const q = this.spot(p, 1); this.warnEnd = 0; for (const v of this.voices) if (v.group === 'warn' && (!p.enemy || v.key === p.enemy)) this.kill(v, .02); if (q) this.play(this.or('hv_stagger', 'bodyfall'), { pos: q, bus: 'enemies', group: 'heavy', ref: 8, max: 70, vary: .04, occ: false, send: .2 }); });
    on('player:damage', p => { this.play('hurt', { bus: 'ui', group: 'body', gain: clamp(.6 + (p.amount || 10) / 40, .6, 1.2), send: 0 }); this.duckGun = Math.max(this.duckGun, .7); this.stir(.25); });
    on('player:death', () => { this.dead = true; this.play('st_death', { bus: 'music', vary: 0, send: 0 }); this.play('bodyfall', { bus: 'world', group: 'body', delay: .35 }); });
    on('player:step', p => this.play('step_' + (SURF[p.surface] || 'wet'), { bus: 'world', group: 'step', gain: p.crouch ? .38 : p.sprint ? 1.5 : 1, rate: p.sprint ? .97 : 1, vary: .05, pan: p.foot ? .1 : -.1, send: .10 }));
    on('player:land', p => this.play('land', { bus: 'world', group: 'step', gain: clamp((p.speed || 4) / 5, .4, 1.4), rate: p.surface === 'metal' ? .92 : 1 })); on('player:jump', () => this.play('jump', { bus: 'world', group: 'step' }));
    on('mission:radio', p => this.radio(p)); on('mission:stage', p => { this.pend.stage = p.stage; this.dead = false; if (p.stage === 0) { this.done = false; this.heat = 0; } }); on('mission:objective', () => { this.pend.obj = true; }); on('mission:checkpoint', () => { this.pend.check = true; });
    on('mission:respawn', () => { this.dead = false; this.heat = 0; this.quiet = true; }); on('mission:crane', p => { this.craneOn = !!p.on; if (p.on) this.play('ui_use', { bus: 'world', gain: 1.1 }); });
    on('mission:complete', () => { this.done = true; this.heat = 0; this.craneOn = false; this.finale(); }); this.scape.bind(this, on);
    on('thunder', p => { const k = p.intensity ?? .5, dl = p.delay || 0, near = dl < 2.3 && k > .45; this.play(near ? 'thunder_near' : 'thunder_far', { bus: 'ambience', delay: dl, gain: clamp(.45 + k * .65, .3, 1.15), vary: .1, send: 0, lp: this.scape.thunderLP(this) }); });
    on('settings', p => { if (p.key === 'volume' && this.ctx && this.on) this.vol.gain.setTargetAtTime(this.volume(), now(), .03); });
  }
  dom() { document.addEventListener('pointerover', e => { if (this.on && e.target.closest?.('button') && !e.target.closest('button').contains(e.relatedTarget)) this.play('ui_hover', { bus: 'ui', send: 0 }); }); document.addEventListener('click', e => { if (this.on && e.target.closest?.('button')) this.play('ui_click', { bus: 'ui', send: 0 }); }); }
  radio(p) {
    const dur = p.dur || 4; if (!this.on || !this.ctx) { this.play('sq_in'); this.play('sq_out'); return; } const x = this.ctx, t = x.currentTime; if (this.sqOut) this.kill(this.sqOut); this.play('sq_in', { bus: 'ui', send: 0, vary: .01, rate: p.who === 'TIDEWATCH' ? .84 : 1 }); this.sqOut = this.play('sq_out', { bus: 'ui', send: 0, vary: .01, delay: dur }); this.radioEnd = t + dur; if (p.who === 'TIDEWATCH') this.play('st_wave', { bus: 'music', vary: 0, send: 0 });
    const c = this.loops.get('carrier'); if (c) { const g = c.g.gain; g.cancelScheduledValues(t); g.setTargetAtTime(c.k, t + .05, .03); g.setTargetAtTime(0, t + dur, .02); }
  }
  finale() { // update() stops after this event, so everything that should still change is scheduled here
    if (!this.ctx) return; const t = this.ctx.currentTime; for (const [k, l] of this.loops) if (l.v && !this.bedKeys.has(k)) this.setLoop(k, 0, k.startsWith('m') ? .35 : .6); this.layer = {}; this.muffle.frequency.setTargetAtTime(20000, t, .3); for (const b of BUSES) this.duck[b].gain.setTargetAtTime(b === 'ambience' ? .8 : 1, t, .4); this.scape.finale(this);
  }
  stir(a, cap = 1.15) { if (this.heat < cap) this.heat = Math.min(cap, this.heat + a); this.calm = 0; } // own fire alone never reaches the top layer
  // ---------------------------------------------------------------- per frame
  update(dt) {
    const G = this.G, M = G.mission; this.impacts = this.rays = 0; if (!this.on || !this.ctx || !dt) { this.pend = {}; return; } const x = this.ctx, t = x.currentTime, P = G.player, c = G.camera;
    const L = x.listener, f = this.fw.set(0, 0, -1).applyQuaternion(c.quaternion), u = this.up.set(0, 1, 0).applyQuaternion(c.quaternion), p = c.position; if (L.positionX) { L.positionX.value = p.x; L.positionY.value = p.y; L.positionZ.value = p.z; L.forwardX.value = f.x; L.forwardY.value = f.y; L.forwardZ.value = f.z; L.upX.value = u.x; L.upY.value = u.y; L.upZ.value = u.z; } else { L.setPosition(p.x, p.y, p.z); L.setOrientation(f.x, f.y, f.z, u.x, u.y, u.z); }
    if (this.pend.stage !== undefined || this.pend.obj || this.pend.check) { const s = this.pend.stage; if (s !== undefined) this.scape.stage?.(this, s); if (G.mission?.holding && (s !== undefined || this.pend.obj)) this.play('st_wave', { bus: 'music', vary: 0, send: 0 }); else if (s > 0 && !this.quiet) this.play('st_stage', { bus: 'music', vary: 0, send: 0 }); this.play(this.pend.check ? 'ui_checkpoint' : 'ui_objective', { bus: 'ui', send: 0, vary: 0, delay: .25 }); this.pend = {}; this.quiet = false; }
    // heartbeat under 38 % health, faster as it drops
    if (P.alive && P.health < 38) { if ((this.beatT -= dt) <= 0) { this.beatT = lerp(.58, .92, P.health / 38); this.play('heart', { bus: 'ui', group: 'body', send: 0, gain: lerp(1.25, .5, P.health / 38), vary: .01 }); } } else this.beatT = 0;
    this.duckGun = Math.max(0, this.duckGun - dt * (t - this.lastShot < .16 ? 0 : 1.7)); this.duckRadio = lerp(this.duckRadio, t < this.radioEnd ? 1 : 0, 1 - Math.exp(-dt * 7));
    if ((this.t10 -= dt) > 0) return; const st = .066 - Math.min(0, this.t10); this.t10 = .066;
    const dw = this.duckWarn = t < this.warnEnd ? 1 : Math.max(0, this.duckWarn - st * 3); const dg = this.duckGun, dr = this.duckRadio, D = this.duck, set = (g, v, k) => g.gain.setTargetAtTime(v, t, k), a = dg > .9 ? .02 : .12; set(D.ambience, (1 - .55 * dg) * (1 - .22 * dr) * (1 - .5 * dw), a); set(D.music, (1 - .32 * dg) * (1 - .38 * dr) * (1 - .5 * dw), a); set(D.enemies, (1 - .14 * dr) * (1 - .35 * dw), .1); set(D.weapons, (1 - .1 * dr) * (1 - .3 * dw), .06); set(D.world, (1 - .18 * dg) * (1 - .45 * dw), a);
    const h = P.alive ? P.health : 0; this.muffle.frequency.setTargetAtTime(this.dead ? 520 : h < 40 ? 1100 + (h / 40) ** 1.6 * 15000 : 20000, t, .12); this.beds(st); this.score(st, M); this.scape.life(this, st);
  }
  beds(dt, snap) { // weather and place
    const G = this.G, P = G.player, L = this.scape, x = P.pos.x, z = P.pos.z, t = this.ctx.currentTime, R = this.room, w = this.want, k = snap ? 1 : 1 - Math.exp(-dt * 5); for (const r of this.rooms) w[r] = 0; L.weights(this, x, z, w);
    for (const r of this.rooms) { R[r] += (w[r] - R[r]) * k; const v = R[r] < .004 ? 0 : Math.sqrt(R[r]); this.roomIn[r].gain.setTargetAtTime(v * (L.wet[r] || 1), t, .06); }
    let m = 99; for (const b of this.metal) { if (Math.abs(b.z - z) > 24) continue; const dx = x - b.x, dz = z - b.z, d = Math.hypot(Math.max(0, Math.abs(dx * b.c - dz * b.s) - b.hx), Math.max(0, Math.abs(dx * b.s + dz * b.c) - b.hz)); if (d < m) m = d; } this.near = m; L.beds(this, x, P.pos.y, z, t, dt);
    if ((this.t5 -= dt) > 0 && !snap) return; this.t5 = .3; const e = G.camera.position; // slower: nearest lamps, machines
    let a = null, b = null, da = 1e9, db = 1e9; for (const l of this.lamps) { if (l.power && !this.powered || l.zone === 'engine' && this.engineOn === false) continue; const d = (l.x - e.x) ** 2 + (l.y - e.y) ** 2 + (l.z - e.z) ** 2; if (d < da) { b = a; db = da; a = l; da = d; } else if (d < db) { b = l; db = d; } } this.emit('hum0', a, 1.6, 16); this.emit('hum1', b, 1.6, 16);
    let g = null, dg = 1e9; for (const q of this.gens) { if (q.ship && this.engineOn === false) continue; const d = (q.x - e.x) ** 2 + (q.z - e.z) ** 2; if (d < dg) { dg = d; g = q; } } this.emit('gen', g, 2.5, 38); L.machines(this);
  }
  emit(key, pos, ref, max, k = 1, open) { const l = this.loops.get(key); if (!l) return; if (!pos) return this.setLoop(key, 0, .5); const e = this.G.camera.position, d = Math.hypot(pos.x - e.x, pos.y - e.y, pos.z - e.z); if (d > max) return this.setLoop(key, 0, .4); const o = open ? 0 : this.occlusion(pos, pos), t = this.ctx.currentTime; this.place(l.p, pos.x, pos.y, pos.z); this.setLoop(key, k * ref / Math.max(ref, d) * (1 - smooth(max * .6, max, d)) * lerp(1, .5, o), .18); l.lp.frequency.setTargetAtTime(18000 * Math.exp(-d / 40) * lerp(1, .12, o) + 250, t, .15); }
  score(dt, M) { // threat -> music layers, entries land on the next beat
    this.calm += dt; let n = 0; const L = this.G.enemies.list || []; for (const e of L) if (e.alive) n++; this.live = n; if (this.calm > 2.5) this.heat = Math.max(0, this.heat - dt * (n ? .05 : .16)); let h = this.dead || this.done ? 0 : this.heat; if (M && !this.dead && !this.done) h = Math.max(h, this.scape.threat(this, M)); this.threat = h;
    const t = this.ctx.currentTime, b = this.t0 + Math.ceil((t - this.t0) / BEAT) * BEAT, lv = (k, v, q) => { const o = this.layer[k] || 0; if (Math.abs(o - v) < .04 && (v || !o)) return; this.layer[k] = v; this.setLoop(k, v, v > o ? q ? .5 : .22 : 1.6, Math.max(t, q ? this.t0 + Math.round((t - this.t0) / q) * q : b)); };
    this.scape.score(this, h, lv, M);
  }
  // ---- small helpers the level soundscapes use
  every(key, dt, lo, hi) { const T = this.timers; if (T[key] === undefined) T[key] = rnd(.3, 1) * hi * .6; if ((T[key] -= dt) > 0) return false; T[key] = rnd(lo, hi); return true; }
  around(r0, r1, y) { const e = this.G.player.pos, a = rnd(6.283), r = rnd(r0, r1); return { x: e.x + Math.cos(a) * r, y, z: e.z + Math.sin(a) * r }; }
  at(p, dy = 0) { return p ? Array.isArray(p) ? { x: p[0], y: (p[1] || 0) + (dy || (p[1] ? 0 : 1.2)), z: p[2] } : p : { x: this.G.player.pos.x, y: 1.2, z: this.G.player.pos.z }; }
  spot(p, up) { const q = p.pos || p.enemy?.pos; return q ? { x: q.x, y: q.y < .6 ? q.y + up : q.y, z: q.z } : null; }
  or(name, other) { return this.bank.get(name) ? name : this.bank.get(other) ? other : name; }
  drip(send = .3, r = 4.5) { const m = Math.random() < .55; this.play(m ? 'drip_metal' : 'drip_wet', { bus: 'ambience', group: 'drip', pos: this.around(1.2, r, m ? 2 : 0), ref: 2, max: r * 2, vary: .16, occ: false, send }); }
}
const B = new Set(['spot', 'flank', 'cover', 'reload', 'hurt', 'mandown', 'lost']);
export async function createAudio(G) { try { return new AudioEngine(G); } catch (e) { console.warn('audio disabled:', e.message); return { update() { }, resume() { }, pause() { } }; } }
