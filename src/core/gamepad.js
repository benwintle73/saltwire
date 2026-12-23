// PS5, PS4 and Xbox controllers through the browser's Gamepad API, on computers, iPads and phones.
// Buttons become the same keys the desktop uses. Menus can be driven with the pad too.
const NAMES = { ps: { x: 'Cross', o: 'Circle', sq: 'Square', tr: 'Triangle', l: 'L2', r: 'R2', ls: 'L3', st: 'Options' }, xb: { x: 'A', o: 'B', sq: 'X', tr: 'Y', l: 'LT', r: 'RT', ls: 'left stick click', st: 'Menu' } };
const HELP = n => [['Left stick', 'Move'], ['Right stick', 'Look'], [n.r, 'Fire'], [n.l, 'Aim'], [n.sq, 'Reload, hold to use'], [n.tr, 'Switch weapon'], [n.ls, 'Sprint'], [n.o, 'Crouch'], [n.x, 'Jump'], [n.st, 'Pause']];
const DEAD = .13, TURN = 3.3, TILT = 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
// Firefox can list PlayStation pads in their raw order (mapping is empty). Put those into the standard order.
function read(p) {
  const v = i => { const b = p.buttons[i]; return b ? Math.max(b.value, b.pressed ? 1 : 0) : 0; }, a = i => p.axes[i] || 0;
  if (p.mapping === 'standard' || !/054c|sony|dualsense|dualshock/i.test(p.id) || p.axes.length < 6) return { b: Array.from({ length: 16 }, (_, i) => v(i)), lx: a(0), ly: a(1), rx: a(2), ry: a(3) };
  const h = p.axes.length > 9 ? Math.round((a(9) + 1) * 3.5) : 8, up = h === 0 || h === 1 || h === 7, rt = h > 0 && h < 4, dn = h > 2 && h < 6, lf = h > 4 && h < 8;
  return { b: [v(1), v(2), v(0), v(3), v(4), v(5), v(6), v(7), v(8), v(9), v(10), v(11), +up, +dn, +lf, +rt], lx: a(0), ly: a(1), rx: a(2), ry: a(5) };
}
const stick = (x, y) => { const l = Math.hypot(x, y); if (l < DEAD) return [0, 0, 0]; const m = Math.min(1, (l - DEAD) / (.96 - DEAD)); return [x / l * m, y / l * m, m]; };
export class Pad {
  constructor(G) {
    this.G = G; this.on = false; this.prev = []; this.wait = []; this.held = new Set(); this.hot = 0; this.nav = 0; this.sprint = false; this.names = NAMES.ps;
    addEventListener('gamepaddisconnected', () => { if (this.on && !this.pad()) { const was = G.input.locked; this.leave(); if (was) this.pause(); } });
    for (const n of ['pointerdown', 'keydown']) addEventListener(n, e => { if (e.isTrusted) this.leave(); this.wake(); }, true);
    addEventListener('mousemove', e => { if (this.on && !G.input.locked && Math.hypot(e.movementX, e.movementY) > 6) this.leave(); });
    const out = () => { if (this.on && G.input.locked && !document.pointerLockElement) this.pause(); }; addEventListener('blur', () => G.mobile || out()); document.addEventListener('visibilitychange', () => document.hidden && out());
    G.events.on('weapon:fire', () => { const big = /DOCK|LONG/i.test(G.weapons.hud().name); big ? this.rumble(170, 1, .8) : this.rumble(45, .35, .55); });
    G.events.on('player:damage', e => this.rumble(140, clamp((e.amount || 10) / 26, .35, 1), .3)); G.events.on('player:land', () => this.rumble(60, .25, 0)); G.events.on('player:death', () => { this.rumble(500, 1, .6); this.sprint = false; });
    G.events.on('mission:complete', () => { this.free(); if (this.on) { G.input.locked = false; setTimeout(() => this.focus(document.querySelector('#next:not([hidden])') || document.querySelector('#again')), 60); } });
  }
  pad() { let best = null; for (const p of navigator.getGamepads?.() || []) if (p?.connected && p.buttons.length > 9 && (!best || p.timestamp > best.timestamp)) best = p; return best; }
  rumble(duration, strongMagnitude, weakMagnitude) { if (!this.on || !this.G.settings.rumble) return; try { this.pad()?.vibrationActuator?.playEffect?.('dual-rumble', { duration, strongMagnitude, weakMagnitude, startDelay: 0 })?.catch?.(() => { }); } catch { } }
  enter(p) {
    this.on = true; this.names = /xbox|xinput|045e/i.test(p.id) ? NAMES.xb : NAMES.ps; document.body.classList.add('pad');
    if (this.shown !== this.names) { this.shown = this.names; document.querySelectorAll('.padkeys').forEach(e => { e.innerHTML = HELP(this.names).map(([k, t]) => `<div><dt>${k}</dt><dd>${t}</dd></div>`).join(''); }); }
  }
  leave() { if (!this.on) return; this.on = false; this.free(); document.body.classList.remove('pad'); }
  free() { for (const k of this.held) this.G.input.up(k); this.held.clear(); this.sprint = false; this.hot = 0; const a = this.G.input.axis; if (a) a.x = a.y = 0; }
  // Controller play needs no mouse capture, so it never waits for a click.
  play() { const G = this.G, I = G.input; G.audio.resume?.(); if (!I.locked) { I.locked = true; I.onlock(true); } setTimeout(() => { document.body.classList.toggle('mute', I.locked && !!G.audio.ctx && G.audio.ctx.state !== 'running'); }, 700); }
  wake() { const G = this.G; if (!document.body.classList.contains('mute')) return; document.body.classList.remove('mute'); G.audio.resume?.(); }
  pause() { const I = this.G.input; this.free(); if (document.pointerLockElement) return document.exitPointerLock(); if (!I.locked) return; I.keys.clear(); I.locked = false; I.onlock(false); }
  key(k, v) { const I = this.G.input; if (v === this.held.has(k)) return; if (v) { this.held.add(k); I.down(k); } else { this.held.delete(k); I.up(k); } }
  update(dt) {
    const p = this.pad(); if (!p) return; const G = this.G, I = G.input, s = read(p), dn = s.b.map((v, i) => v > (i === 6 || i === 7 ? .3 : .5)), was = this.prev, hit = i => dn[i] && !was[i]; this.prev = dn;
    const [lx, ly, lm] = stick(s.lx, s.ly), [rx, ry, rm] = stick(s.rx, s.ry);
    if (!this.on) { if (!dn.some((v, i) => v && !was[i]) && lm < .5 && rm < .5) return; this.enter(p); }
    if (!I.locked) { this.wait = dn.slice(); return this.menu(dt, hit, dn, lx, ly); }
    if (hit(9)) return this.pause();
    for (let i = 0; i < dn.length; i++) if (this.wait[i]) { if (dn[i]) dn[i] = false; else this.wait[i] = false; } // a button that pressed a menu item does nothing in the game until it is let go
    I.axis ||= { x: 0, y: 0 }; I.axis.x = lx; I.axis.y = -ly;
    if (hit(10)) this.sprint = !this.sprint; if (-ly < .5 || dn[6]) this.sprint = false; this.key('ShiftLeft', this.sprint);
    const use = !!G.mission.prompt?.startsWith('Hold'); this.key('Mouse0', dn[7] || dn[5]); this.key('Mouse2', dn[6] || dn[4]); this.key('KeyE', dn[2] && use); if (!use && hit(2)) this.key('KeyR', true); else if (!dn[2]) this.key('KeyR', false);
    this.key('Space', dn[0]); this.key('KeyC', dn[1]); this.key('KeyQ', dn[3]);
    if (rm) { // fine control near the middle, and an extra push when the stick is held right over
      this.hot = rm > .94 && !dn[6] ? Math.min(1, this.hot + dt * 3) : 0; const c = rm * rm * .75 + rm * .25, k = c / rm * G.settings.stick * (G.assist.see ? .55 : 1) * dt / (.0021 * G.settings.sens); I.look(rx * k * TURN * (1 + this.hot * .55), ry * k * TILT);
    } else this.hot = 0;
  }
  focus(e) { document.querySelectorAll('.pf').forEach(x => x.classList.remove('pf')); if (!e) return; e.classList.add('pf'); e.focus({ preventScroll: true }); e.scrollIntoView({ block: 'nearest' }); this.cur = e; }
  menu(dt, hit, dn, lx, ly) {
    const G = this.G, all = [...document.querySelectorAll('main button,section button,section input,section select')].filter(e => e.offsetParent !== null || e.getClientRects().length); if (!G.ready || !all.length) return;
    if (!all.includes(this.cur) || !this.cur.classList.contains('pf')) { this.focus(all.find(e => e.id === 'start') || all[0]); this.nav = .5; return; } // the press that woke the pad only shows where you are
    const c = this.cur, y = dn[13] || ly > .6 ? 1 : dn[12] || ly < -.6 ? -1 : 0, x = dn[15] || lx > .6 ? 1 : dn[14] || lx < -.6 ? -1 : 0;
    if (!x && !y) this.nav = 0; else if ((this.nav -= dt) <= 0) {
      this.nav = this.rep ? .09 : .32; this.rep = true;
      if (y) { this.focus(all[clamp(all.indexOf(c) + y, 0, all.length - 1)]); this.nav = Math.max(this.nav, .16); }
      else if (c.type === 'range') { x > 0 ? c.stepUp() : c.stepDown(); c.dispatchEvent(new Event('input')); }
      else if (c.tagName === 'SELECT') { c.selectedIndex = clamp(c.selectedIndex + x, 0, c.options.length - 1); c.dispatchEvent(new Event('input')); this.nav = .32; }
    } if (!x && !y) this.rep = false;
    if (hit(0)) { if (c.tagName === 'BUTTON' || c.type === 'checkbox') c.click(); } else if (document.body.classList.contains('paused') && (hit(9) || hit(1))) document.querySelector('#resume').click(); else if (hit(9)) document.querySelector(document.body.classList.contains('ended') ? '#again' : '#start').click();
  }
}
