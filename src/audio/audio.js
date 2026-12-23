// Saltwire audio engine. Event driven (docs/CONTRACT.md) plus a light poll of player / enemies / mission.
//   voices -> buses (weapons enemies world ambience | music ui) -> [diegetic: health lowpass] -> glue compressor -> limiter -> safety clip -> volume
//   sends  -> five convolvers (yard canyon tunnel warehouse hut) blended by where the player stands
// Mix levels live in tools/audio/build.py (loudness table); numbers here are only context: distance, state, variation.
import { Bank } from './bank.js';
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t, smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, rnd = (a = 1, b) => b === undefined ? Math.random() * a : a + Math.random() * (b - a);
const BUSES = ['weapons', 'enemies', 'world', 'ambience', 'music', 'ui'], ROOMS = ['yard', 'canyon', 'tunnel', 'warehouse', 'hut'];
const LIMIT = { gun: 4, tail: 3, handling: 5, casing: 5, impact: 9, ricochet: 3, whiz: 4, efire: 9, efar: 6, bark: 3, estep: 5, step: 4, body: 4, feedback: 4, drip: 4, misc: 16 }, MAXV = 56; // simultaneous voices per group
const SURF = { metal: 'metal', concrete: 'concrete', wood: 'wood', wet: 'wet' };
// inside boxes: [room, x0, x1, z0, z1, feather]
const INSIDE = [['tunnel', -7.4, 4.8, 19.03, 21.37, 1.2], ['warehouse', 16, 30, -26, -2, 1.6], ['hut', -4.6, -.8, -11.2, -7.5, .7]];
const BAR = 2.4, BEAT = .6;

class AudioEngine {
  constructor(G) {
    this.G = G; this.bank = new Bank(G.assetBase + 'audio/', G.mobile ? 24000 : 0); this.ctx = null; this.on = false; this.voices = []; this.last = new Map(); this.count = {}; this.heard = {}; /* asked for / actually started: read by tools/dev/audio */ this.loops = new Map(); this.occ = new WeakMap();
    this.room = { yard: 1, canyon: 0, tunnel: 0, warehouse: 0, hut: 0 }; this.inside = 0; this.heat = 0; this.calm = 9; this.layer = {}; this.duckGun = 0; this.duckRadio = 0; this.radioEnd = 0; this.t5 = 0; this.t10 = 0; this.rays = 0; this.impacts = 0; this.shots = 0; this.lastShot = -9; this.lastHit = -9; this.hitRank = 0; this.beatT = 0; this.pend = {}; this.fogT = rnd(12, 30); this.groanT = rnd(6, 18); this.dripT = 1; this.done = false; this.dead = false; this.barkT = {};
    this.v = new G.THREE.Vector3(); this.up = new G.THREE.Vector3(); this.fw = new G.THREE.Vector3(); this.tmp = new G.THREE.Vector3();
    const L = G.layout; this.metal = L.boxes.filter(b => /container|openWall|warehouse|hutWall/.test(b.kind)); this.lamps = L.lights.filter(l => /flood|wall|strip/.test(l.type)).map(l => ({ x: l.p[0], y: l.p[1], z: l.p[2] }));
    const g = L.boxes.find(b => b.kind === 'generator'); this.gen = g ? { x: g.x, y: 1, z: g.z } : null; this.bind(); this.dom(); if (!G.TEST) this.bank.load().then(() => this.startLoops());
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
    for (const b of BUSES) { const g = this.bus[b] = gain(), d = this.duck[b] = gain(); g.connect(d); d.connect(b === 'music' || b === 'ui' ? pre : this.muffle); }
    this.send = gain(); this.wet = gain(.8); this.wet.connect(this.muffle); this.roomIn = {}; for (const r of ROOMS) { this.roomIn[r] = gain(this.room[r]); this.send.connect(this.roomIn[r]); } this.conv = {}; this.panner(0, 0, 0, true); /* makes the browser load its HRTF set now, not on the first shot */ if (this.bank.snd.size) this.startLoops();
  }
  // room impulses must match the context's rate, and phones decode at 24 kHz
  atRate(b) {
    const x = this.ctx, k = b.sampleRate / x.sampleRate; if (k === 1) return b; const n = Math.max(1, Math.round(b.length / k)), o = x.createBuffer(b.numberOfChannels, n, x.sampleRate);
    for (let c = 0; c < b.numberOfChannels; c++) { const s = b.getChannelData(c), d = o.getChannelData(c); for (let i = 0; i < n; i++) { const p = i * k, j = p | 0, f = p - j; d[i] = ((s[j] || 0) * (1 - f) + (s[j + 1] || 0) * f) * k; } } return o;
  }
  startLoops() { // called when both the context and the bank exist; safe to call twice
    if (!this.ctx || this.loops.size) return; const x = this.ctx, t0 = this.t0 = x.currentTime + .12;
    for (const r of ROOMS) { const ir = this.bank.get('ir_' + r)?.[0]; if (!ir) continue; const c = x.createConvolver(), g = x.createGain(); c.normalize = false; c.buffer = this.atRate(ir.b); g.gain.value = ir.g; this.roomIn[r].connect(c).connect(g).connect(this.wet); this.conv[r] = c; }
    for (const [name, bus] of [['rain_yard', 'ambience'], ['rain_metal', 'ambience'], ['rain_roof', 'ambience'], ['wind', 'ambience'], ['harbour', 'ambience'], ['m_drone', 'music'], ['m_pulse', 'music'], ['m_perc', 'music'], ['m_bass', 'music'], ['m_high', 'music'], ['carrier', 'ui']]) this.loop(name, name, bus, t0);
    this.rainLP = this.loops.get('rain_yard')?.lp; this.loop('water', 'water', 'ambience', t0, true); this.loop('hum0', 'hum', 'world', t0, true); this.loop('hum1', 'hum', 'world', t0 + 1.7, true); this.loop('gen', 'generator', 'world', t0, true); this.loop('crane', 'crane', 'world', t0, true); this.loop('alarm', 'alarm', 'world', t0, true); this.beds(1, true);
  }
  loop(key, name, bus, t, spatial) {
    const s = this.bank.get(name)?.[0]; if (!s) return; const x = this.ctx, src = x.createBufferSource(), g = x.createGain(), lp = x.createBiquadFilter(); src.buffer = s.b; src.loop = true; g.gain.value = 0; lp.type = 'lowpass'; lp.frequency.value = 20000; lp.Q.value = .3; src.connect(lp).connect(g); let p = null;
    if (spatial) { p = this.panner(0, 0, 0, false); g.connect(p).connect(this.bus[bus]); const w = x.createGain(); w.gain.value = .2; p.connect(w).connect(this.send); } else g.connect(this.bus[bus]); src.start(t); this.loops.set(key, { g, lp, p, k: s.g, v: 0, src });
  }
  setLoop(key, v, tau = .25, at) { const l = this.loops.get(key); if (!l || Math.abs(l.v - v) < .003 && (v || !l.v)) return; l.v = v; l.g.gain.setTargetAtTime(v * l.k, at ?? this.ctx.currentTime, tau); }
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
    const G = this.G, E = G.events, on = (n, f) => E.on(n, p => { try { f(p || {}); } catch (e) { if (!this.warned) { this.warned = true; console.warn('audio event', n, e.stack); } } }), now = () => this.ctx?.currentTime || 0, sg = id => /shot|dock|12/i.test(String(id));
    on('weapon:fire', p => {
      const s = sg(p.id), t = now(), gap = t - this.lastShot, burst = gap < .22; this.lastShot = t; this.shots = burst ? this.shots + 1 : 0; this.duckGun = 1; this.stir(this.live ? .03 : 0, .62);
      this.play(s ? 'shotgun' : 'carbine', { bus: 'weapons', group: 'gun', gain: burst ? .93 : 1.05, vary: .02, send: .05 });
      // One tail at a time: each round chokes the previous tail, so full auto keeps a steady roar and only the last round rings out.
      if (this.shotTail) this.kill(this.shotTail, .035); const R = this.room, k = R.tunnel + R.hut > .5 ? 'tun' : R.warehouse > .5 ? 'int' : 'yard'; this.shotTail = this.play(`tail_${s ? 's' : 'c'}_${k}`, { bus: 'weapons', group: 'tail', gain: burst ? .8 : 1, send: 0 });
      if (!s && p.mag > 0 && p.mag <= 6) this.play('dry', { bus: 'weapons', group: 'handling', gain: 1.1 + (6 - p.mag) * .16, rate: 1.05 + (6 - p.mag) * .05, vary: 0, send: 0 }); // follower rattle: the magazine is nearly empty
    });
    on('weapon:dry', () => this.play('dry', { bus: 'weapons', group: 'handling', gain: 1.5 }));
    on('weapon:reload', p => { const s = sg(p.id), o = { bus: 'weapons', group: 'handling', send: .06, rate: s ? .94 : 1 }; if (p.step === 'start' || p.step === 'end') this.play('rustle', { ...o, gain: 1.6 }); else if (/^(magout|magin|bolt|shell|pump)$/.test(p.step)) this.play(p.step, o); });
    on('weapon:switch', p => this.play('switch', { bus: 'weapons', group: 'handling', rate: sg(p.id) ? .92 : 1.03 }));
    on('weapon:ads', p => this.play(p.on ? 'adson' : 'adsoff', { bus: 'weapons', group: 'handling', send: .02 }));
    on('weapon:shell', p => this.play(sg(p.id) ? 'hull' : p.surface === 'metal' ? 'case_metal' : 'case_wet', { pos: p.pos, group: 'casing', ref: 1.6, max: 14, vary: .06, occ: false, send: .06 }));
    on('impact', p => {
      if (this.impacts++ > 3) return; const s = SURF[p.surface] || 'metal', own = p.source === 'player'; this.play('imp_' + s, { pos: p.point, group: 'impact', ref: 3.5, max: 60, vary: .07, gain: own ? .85 : 1.05, send: .16 }); // a shotgun blast lands 8 pellets in a frame: four are plenty
      const g = p.dir && p.normal ? Math.abs(p.dir.x * p.normal.x + p.dir.y * p.normal.y + p.dir.z * p.normal.z) : 1; if (s !== 'wood' && Math.random() < (g < .45 ? .4 : .09)) this.play('ricochet', { pos: p.point, group: 'ricochet', ref: 4, max: 55, vary: .14, hrtf: true, send: .2, delay: .004 });
    });
    on('bullet:whiz', p => this.play('whiz', { pos: p.point, group: 'whiz', ref: 1.2, max: 8, gain: clamp(1.25 - p.dist * .35, .4, 1.1), vary: .09, hrtf: true, occ: false, send: .05 }));
    on('enemy:hit', p => {
      const t = now(), rank = p.killed ? 3 : p.part === 'head' ? 2 : 1, o = { bus: 'ui', group: 'feedback', send: 0, vary: .012 }; if (t - this.lastHit > .045 || rank > this.hitRank) { this.lastHit = t; this.hitRank = rank; if (rank === 3) { this.play('kill', o); if (p.part === 'head') this.play('head', o); else this.play('hit', o); } else this.play(rank === 2 ? 'head' : 'hit', o); }
      if (this.impacts++ < 4) { this.play('imp_body', { pos: p.point, group: 'impact', ref: 4, max: 50, vary: .06, occ: false }); if (p.part !== 'limb' && Math.random() < .55) this.play('armour', { pos: p.point, group: 'impact', ref: 4, max: 50, vary: .07, occ: false }); } this.stir(.05, .9);
    });
    on('enemy:death', p => { for (const v of this.voices) if (v.key === p.enemy && v.group === 'bark') this.kill(v, .012); this.play('bodyfall', { pos: p.pos || p.enemy.pos, group: 'body', ref: 3.5, max: 40, delay: .16, send: .14 }); });
    on('enemy:fire', p => {
      const q = p.pos || p.enemy?.pos; if (!q) return; const c = G.camera.position, d = Math.hypot(q.x - c.x, q.z - c.z), f = smooth(12, 38, d) * Math.PI / 2, o = { pos: q, bus: 'enemies', key: p.enemy, vary: .035, max: 130 };
      if (Math.cos(f) > .05) this.play('enemy_near', { ...o, group: 'efire', ref: 5.5, gain: Math.cos(f), hrtf: true, send: .13 }); if (Math.sin(f) > .05) this.play('enemy_far', { ...o, group: 'efar', ref: 14, gain: Math.sin(f), send: .06 }); this.stir(d < 45 ? .05 : .03, .9);
    });
    on('enemy:bark', p => { const t = now(), e = p.enemy, y = p.type; if (!B.has(y)) return; if (y !== 'hurt' && t - (this.barkT.any || -9) < .55 || t - (this.barkT[y] || -9) < (y === 'hurt' ? .35 : 1.3)) return; this.barkT.any = this.barkT[y] = t; const q = this.tmp2 ||= { x: 0, y: 0, z: 0 }; q.x = e.pos.x; q.y = e.pos.y + 1.6; q.z = e.pos.z; let r = 1; if (e) r = (this.voiceOf ||= new WeakMap()).get(e) || (this.voiceOf.set(e, r = rnd(.9, 1.1)), r); this.play('bark_' + y, { pos: q, key: e, bus: 'enemies', group: 'bark', ref: 5, max: 65, rate: r, vary: .015, hrtf: true, send: .2 }); if (y !== 'lost') this.stir(.1, .5); });
    on('enemy:step', p => p.pos && this.play('estep', { pos: p.pos, bus: 'enemies', group: 'estep', ref: 2.5, max: 24, vary: .06, key: p.enemy }));
    on('player:damage', p => { this.play('hurt', { bus: 'ui', group: 'body', gain: clamp(.6 + (p.amount || 10) / 40, .6, 1.2), send: 0 }); this.duckGun = Math.max(this.duckGun, .7); this.stir(.25); });
    on('player:death', () => { this.dead = true; this.play('st_death', { bus: 'music', vary: 0, send: 0 }); this.play('bodyfall', { bus: 'world', group: 'body', delay: .35 }); });
    on('player:step', p => this.play('step_' + (SURF[p.surface] || 'wet'), { bus: 'world', group: 'step', gain: p.crouch ? .38 : p.sprint ? 1.5 : 1, rate: p.sprint ? .97 : 1, vary: .05, pan: p.foot ? .1 : -.1, send: .10 }));
    on('player:land', p => this.play('land', { bus: 'world', group: 'step', gain: clamp((p.speed || 4) / 5, .4, 1.4), rate: p.surface === 'metal' ? .92 : 1 })); on('player:jump', () => this.play('jump', { bus: 'world', group: 'step' }));
    on('mission:radio', p => this.radio(p)); on('mission:stage', p => { this.pend.stage = p.stage; this.dead = false; if (p.stage === 0) { this.done = false; this.heat = 0; } }); on('mission:objective', () => { this.pend.obj = true; }); on('mission:checkpoint', () => { this.pend.check = true; });
    on('mission:respawn', () => { this.dead = false; this.heat = 0; this.quiet = true; }); on('mission:crane', p => { this.craneOn = !!p.on; if (p.on) this.play('ui_use', { bus: 'world', gain: 1.1 }); });
    on('mission:complete', () => { this.done = true; this.heat = 0; this.craneOn = false; this.play('st_complete', { bus: 'music', vary: 0, send: 0 }); this.finale(); });
    on('thunder', p => { const k = p.intensity ?? .5, dl = p.delay || 0, near = dl < 2.3 && k > .45; this.play(near ? 'thunder_near' : 'thunder_far', { bus: 'ambience', delay: dl, gain: clamp(.45 + k * .65, .3, 1.15), vary: .1, send: 0, lp: this.inside > .5 ? 900 : 0 }); });
    on('settings', p => { if (p.key === 'volume' && this.ctx && this.on) this.vol.gain.setTargetAtTime(this.volume(), now(), .03); });
  }
  dom() { document.addEventListener('pointerover', e => { if (this.on && e.target.closest?.('button') && !e.target.closest('button').contains(e.relatedTarget)) this.play('ui_hover', { bus: 'ui', send: 0 }); }); document.addEventListener('click', e => { if (this.on && e.target.closest?.('button')) this.play('ui_click', { bus: 'ui', send: 0 }); }); }
  radio(p) {
    const dur = p.dur || 4; if (!this.on || !this.ctx) { this.play('sq_in'); this.play('sq_out'); return; } const x = this.ctx, t = x.currentTime; if (this.sqOut) this.kill(this.sqOut); this.play('sq_in', { bus: 'ui', send: 0, vary: .01, rate: p.who === 'TIDEWATCH' ? .84 : 1 }); this.sqOut = this.play('sq_out', { bus: 'ui', send: 0, vary: .01, delay: dur }); this.radioEnd = t + dur; if (p.who === 'TIDEWATCH') this.play('st_wave', { bus: 'music', vary: 0, send: 0 });
    const c = this.loops.get('carrier'); if (c) { const g = c.g.gain; g.cancelScheduledValues(t); g.setTargetAtTime(c.k, t + .05, .03); g.setTargetAtTime(0, t + dur, .02); }
  }
  finale() { if (!this.ctx) return; for (const k of ['m_pulse', 'm_perc', 'm_bass', 'm_high', 'crane', 'alarm']) this.setLoop(k, 0, .35); this.setLoop('m_drone', .5, 2); this.layer = {}; this.muffle.frequency.setTargetAtTime(20000, this.ctx.currentTime, .3); for (const b of BUSES) this.duck[b].gain.setTargetAtTime(b === 'ambience' ? .8 : 1, this.ctx.currentTime, .4); } // update() stops after this event
  stir(a, cap = 1.15) { if (this.heat < cap) this.heat = Math.min(cap, this.heat + a); this.calm = 0; } // own fire alone never reaches the top layer
  // ---------------------------------------------------------------- per frame
  update(dt) {
    const G = this.G, M = G.mission; this.impacts = this.rays = 0; if (!this.on || !this.ctx || !dt) { this.pend = {}; return; } const x = this.ctx, t = x.currentTime, P = G.player, c = G.camera;
    const L = x.listener, f = this.fw.set(0, 0, -1).applyQuaternion(c.quaternion), u = this.up.set(0, 1, 0).applyQuaternion(c.quaternion), p = c.position; if (L.positionX) { L.positionX.value = p.x; L.positionY.value = p.y; L.positionZ.value = p.z; L.forwardX.value = f.x; L.forwardY.value = f.y; L.forwardZ.value = f.z; L.upX.value = u.x; L.upY.value = u.y; L.upZ.value = u.z; } else { L.setPosition(p.x, p.y, p.z); L.setOrientation(f.x, f.y, f.z, u.x, u.y, u.z); }
    if (this.pend.stage !== undefined || this.pend.obj || this.pend.check) { const s = this.pend.stage; if (G.mission?.holding) this.play('st_wave', { bus: 'music', vary: 0, send: 0 }); else if (s > 0 && !this.quiet) this.play('st_stage', { bus: 'music', vary: 0, send: 0 }); this.play(this.pend.check ? 'ui_checkpoint' : 'ui_objective', { bus: 'ui', send: 0, vary: 0, delay: .25 }); this.pend = {}; this.quiet = false; }
    // heartbeat under 38 % health, faster as it drops
    if (P.alive && P.health < 38) { if ((this.beatT -= dt) <= 0) { this.beatT = lerp(.58, .92, P.health / 38); this.play('heart', { bus: 'ui', group: 'body', send: 0, gain: lerp(1.25, .5, P.health / 38), vary: .01 }); } } else this.beatT = 0;
    this.duckGun = Math.max(0, this.duckGun - dt * (t - this.lastShot < .16 ? 0 : 1.7)); this.duckRadio = lerp(this.duckRadio, t < this.radioEnd ? 1 : 0, 1 - Math.exp(-dt * 7));
    if ((this.t10 -= dt) > 0) return; const st = .066 - Math.min(0, this.t10); this.t10 = .066;
    const dg = this.duckGun, dr = this.duckRadio, D = this.duck, set = (g, v, k) => g.gain.setTargetAtTime(v, t, k), a = dg > .9 ? .02 : .12; set(D.ambience, (1 - .55 * dg) * (1 - .22 * dr), a); set(D.music, (1 - .32 * dg) * (1 - .38 * dr), a); set(D.enemies, 1 - .14 * dr, .1); set(D.weapons, 1 - .1 * dr, .1); set(D.world, 1 - .18 * dg, a);
    const h = P.alive ? P.health : 0; this.muffle.frequency.setTargetAtTime(this.dead ? 520 : h < 40 ? 1100 + (h / 40) ** 1.6 * 15000 : 20000, t, .12); this.beds(st); this.score(st, M); this.life(st, P);
  }
  zone(x, z) { // target reverb weights at a position
    const w = { yard: 0, canyon: 0, tunnel: 0, warehouse: 0, hut: 0 }; let left = 1; for (const [r, x0, x1, z0, z1, f] of INSIDE) { const d = Math.min(x - x0, x1 - x, z - z0, z1 - z); const k = r === 'tunnel' ? smooth(-.5, f, Math.min(x - x0, x1 - x)) * (z > z0 && z < z1 ? 1 : 0) : smooth(-.2, f, d); w[r] = k * left; left -= w[r]; }
    const c = smooth(3, 7, z) * (1 - smooth(34, 37, z)); w.canyon = left * c * .85; w.yard = left * (1 - c * .85); return w;
  }
  beds(dt, snap) { // weather and place
    const G = this.G, P = G.player, x = P.pos.x, z = P.pos.z, y = P.pos.y, t = this.ctx.currentTime, w = this.zone(x, z), k = snap ? 1 : 1 - Math.exp(-dt * 5); for (const r of ROOMS) { this.room[r] += (w[r] - this.room[r]) * k; const v = this.room[r] < .004 ? 0 : Math.sqrt(this.room[r]); this.roomIn[r].gain.setTargetAtTime(v * (r === 'yard' ? .8 : 1), t, .06); }
    const R = this.room, ins = this.inside = R.tunnel + R.warehouse + R.hut; let m = 99; for (const b of this.metal) { const dx = x - b.x, dz = z - b.z, d = Math.hypot(Math.max(0, Math.abs(dx * b.c - dz * b.s) - b.hx), Math.max(0, Math.abs(dx * b.s + dz * b.c) - b.hz)); if (d < m) m = d; } this.near = m;
    this.setLoop('rain_yard', 1 - .66 * ins); this.rainLP?.frequency.setTargetAtTime(lerp(20000, 1700, Math.sqrt(ins)), t, .15); this.setLoop('rain_metal', (.18 + .95 * Math.exp(-m / 2.6)) * (1 - .45 * ins)); this.setLoop('rain_roof', R.tunnel * 1.05 + R.hut * .9 + R.warehouse * .75); this.setLoop('wind', (1 - .6 * ins) * (1 + smooth(-20, -45, z) * .8), .6); this.setLoop('harbour', (1 - .4 * ins) * lerp(.7, 1.3, smooth(40, -45, z)), .6);
    const W = this.loops.get('water'); if (W) { const d = Math.max(0, z + 50); this.setLoop('water', 1.1 / (1 + (d / 9) ** 1.7) * (1 - .5 * ins), .3); this.place(W.p, clamp(x, -28, 28), -1.4, -51.5); W.lp.frequency.setTargetAtTime(18000 * Math.exp(-d / 30) + 500, t, .3); }
    if ((this.t5 -= dt) > 0 && !snap) return; this.t5 = .3; const e = G.camera.position; // slower: nearest lamps, machines
    let a = null, b = null, da = 1e9, db = 1e9; for (const l of this.lamps) { const d = (l.x - e.x) ** 2 + (l.y - e.y) ** 2 + (l.z - e.z) ** 2; if (d < da) { b = a; db = da; a = l; da = d; } else if (d < db) { b = l; db = d; } } this.emit('hum0', a, 1.6, 16); this.emit('hum1', b, 1.6, 16); this.emit('gen', this.gen, 2.5, 38);
    const M = G.mission, run = this.craneOn && M?.holding && M.st < 66 && !this.done, C = G.layout.crane?.load || { from: [0, 0, 0], to: [0, 0, 0] }, q = this.cp ||= { x: 0, y: 0, z: 0 }, f = clamp((M?.st || 0) / 66, 0, 1); if (this.craneOn && M && !M.holding) this.craneOn = false; q.x = lerp(C.from[0], C.to[0], f); q.y = lerp(13, 9, f); q.z = lerp(C.from[2], C.to[2], f); this.emit('crane', run ? q : null, 9, 90); const al = this.ap ||= { x: 9.6, y: 5, z: -4 }; this.emit('alarm', run ? al : null, 7, 90, this.duckRadio > .5 ? .5 : 1);
  }
  emit(key, pos, ref, max, k = 1) { const l = this.loops.get(key); if (!l) return; if (!pos) return this.setLoop(key, 0, .5); const e = this.G.camera.position, d = Math.hypot(pos.x - e.x, pos.y - e.y, pos.z - e.z); if (d > max) return this.setLoop(key, 0, .4); const o = this.occlusion(pos, pos), t = this.ctx.currentTime; this.place(l.p, pos.x, pos.y, pos.z); this.setLoop(key, k * ref / Math.max(ref, d) * (1 - smooth(max * .6, max, d)) * lerp(1, .5, o), .18); l.lp.frequency.setTargetAtTime(18000 * Math.exp(-d / 40) * lerp(1, .12, o) + 250, t, .15); }
  score(dt, M) { // threat -> music layers, entries land on the next beat
    this.calm += dt; let n = 0; const L = this.G.enemies.list || []; for (const e of L) if (e.alive) n++; this.live = n; if (this.calm > 2.5) this.heat = Math.max(0, this.heat - dt * (n ? .05 : .16)); let h = this.dead || this.done ? 0 : this.heat; if (M?.stage === 3 && M.st > 2 && !this.dead) h = Math.max(h, M.st > 46 ? .8 : .5); this.threat = h;
    const t = this.ctx.currentTime, b = this.t0 + Math.ceil((t - this.t0) / BEAT) * BEAT, lv = (k, v) => { const o = this.layer[k] || 0; if (Math.abs(o - v) < .04 && (v || !o)) return; this.layer[k] = v; this.setLoop(k, v, v > o ? .22 : 1.6, Math.max(t, b)); };
    lv('m_drone', this.dead ? .35 : 1 - .35 * smooth(.4, .9, h)); lv('m_pulse', smooth(.10, .28, h)); lv('m_perc', smooth(.34, .55, h)); lv('m_bass', smooth(.42, .62, h)); lv('m_high', smooth(.72, .95, h));
  }
  life(dt, P) { // sparse one-shots that keep the harbour alive
    const e = P.pos, at = (r0, r1, y) => { const a = rnd(6.283), r = rnd(r0, r1); return { x: e.x + Math.cos(a) * r, y, z: e.z + Math.sin(a) * r }; };
    if ((this.fogT -= dt) <= 0) { this.fogT = rnd(38, 85); if (this.threat < .5) this.play('foghorn', { bus: 'ambience', vary: .015, send: 0, lp: this.inside > .5 ? 400 : 0 }); } if ((this.groanT -= dt) <= 0) { this.groanT = rnd(13, 36); this.play('groan', { bus: 'ambience', pos: at(12, 26, 6), ref: 14, max: 60, vary: .14, send: .25, occ: false }); }
    if ((this.dripT -= dt) <= 0) { this.dripT = rnd(.25, 1.5) * (this.inside > .4 ? .8 : 1); if (this.near < 3 || this.inside > .4) { const m = Math.random() < .55; this.play(m ? 'drip_metal' : 'drip_wet', { bus: 'ambience', group: 'drip', pos: at(1.2, 4.5, m ? 2 : 0), ref: 2, max: 9, vary: .16, occ: false, send: .3 }); } }
  }
}
const B = new Set(['spot', 'flank', 'cover', 'reload', 'hurt', 'mandown', 'lost']);
export async function createAudio(G) { try { return new AudioEngine(G); } catch (e) { console.warn('audio disabled:', e.message); return { update() { }, resume() { }, pause() { } }; } }
