// Phone and tablet controls. Left thumb: floating stick. Right thumb: drag to look, buttons to act.
// Everything ends up in Input as the same keys the desktop uses, so the game code does not know the difference.
import * as THREE from 'three';
const svg = p => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
const BTN = {
  fire: ['Fire', '<circle cx="12" cy="12" r="7"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5"/>'], aim: ['Aim', '<rect x="5" y="5" width="14" height="14" rx="3"/><circle cx="12" cy="12" r="1.5"/>'],
  reload: ['Reload', '<path d="M20 12a8 8 0 1 1-2.5-5.8M20 3v4h-4"/>'], swap: ['Switch weapon', '<path d="M4 8h14l-3-3M20 16H6l3 3"/>'], crouch: ['Crouch', '<path d="M6 7l6 6 6-6M6 13l6 6 6-6"/>'], jump: ['Jump', '<path d="M6 17l6-6 6 6M6 11l6-6 6 6"/>'], use: ['Use', '<path d="M9 11V5a1.5 1.5 0 0 1 3 0v6-1a1.5 1.5 0 0 1 3 0v2a1.5 1.5 0 0 1 3 0v3a6 6 0 0 1-6 6h-1c-3 0-4-2-6-6-1-2 1-3 2-2l2 2"/>'], pause: ['Pause', '<path d="M8 5v14M16 5v14"/>'],
};
export const isTouch = () => new URLSearchParams(location.search).has('touch') || (navigator.maxTouchPoints > 0 && matchMedia('(pointer: coarse)').matches);
export class Touch {
  constructor(G) {
    this.G = G; const I = this.I = G.input, root = this.root = document.createElement('div'); root.id = 'touch'; root.innerHTML = '<div class="stick"><i></i></div>' + Object.entries(BTN).map(([k, [n, p]]) => `<button class="tb ${k}" data-k="${k}" aria-label="${n}">${svg(p)}</button>`).join(''); document.body.append(root);
    this.stick = root.firstChild; this.knob = this.stick.firstChild; this.use = root.querySelector('.use'); this.aimB = root.querySelector('.aim'); this.pt = new Map(); this.v = new THREE.Vector3(); this.f = new THREE.Vector3(); this.see = null; this.n = 0;
    I.axis = { x: 0, y: 0 }; I.lock = async () => { I.locked = true; document.documentElement.requestFullscreen?.({ navigationUI: 'hide' }).then(() => screen.orientation?.lock?.('landscape')).catch(() => { }); I.onlock(true); };
    const off = () => { this.reset(); if (!I.locked) return; I.locked = false; I.onlock(false); }; this.off = off;
    root.addEventListener('pointerdown', e => this.down(e)); root.addEventListener('pointermove', e => this.move(e)); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) root.addEventListener(n, e => this.up(e));
    for (const n of ['touchstart', 'touchmove', 'gesturestart']) root.addEventListener(n, e => e.preventDefault(), { passive: false });
    document.addEventListener('visibilitychange', () => document.hidden && off()); matchMedia('(orientation: portrait)').addEventListener('change', e => e.matches && off());
    G.events.on('player:death', () => this.setAim(false)); G.events.on('weapon:switch', () => this.setAim(false)); G.events.on('weapon:reload', e => e.step === 'start' && this.setAim(false)); G.events.on('mission:complete', () => { this.reset(); I.locked = false; });
  }
  reset() { this.pt.clear(); this.I.keys.clear(); this.I.axis.x = this.I.axis.y = 0; this.setAim(false); this.stick.classList.remove('on'); this.root.querySelectorAll('.dn').forEach(b => b.classList.remove('dn')); }
  setAim(v) { this.aim = v; v ? this.I.down('Mouse2') : this.I.up('Mouse2'); this.aimB.classList.toggle('lit', v); }
  down(e) {
    e.preventDefault(); try { this.root.setPointerCapture(e.pointerId); } catch { } const b = e.target.closest('.tb'), k = b?.dataset.k, p = { x: e.clientX, y: e.clientY, k, b }, I = this.I; b?.classList.add('dn');
    if (k === 'pause') return this.off(); if (k === 'aim') this.setAim(!this.aim); if (k === 'reload') I.down('KeyR'); if (k === 'swap') I.down('KeyQ'); if (k === 'crouch') I.down('KeyC'); if (k === 'jump') I.down('Space'); if (k === 'use') I.down('KeyE'); if (k === 'fire') I.down('Mouse0');
    if (!k && e.clientX < innerWidth * .42) { for (const q of this.pt.values()) if (q.stick) return; p.stick = true; p.ox = p.x; p.oy = p.y; this.stick.style.transform = `translate(${p.x}px,${p.y}px)`; this.knob.style.transform = ''; this.stick.classList.add('on'); } else if (!k || k === 'fire' || k === 'aim') p.look = true;
    this.pt.set(e.pointerId, p);
  }
  move(e) {
    const p = this.pt.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; const I = this.I;
    if (p.stick) { let x = p.x - p.ox, y = p.y - p.oy, l = Math.hypot(x, y), R = 52; if (l > R * 1.5) { const o = l - R * 1.5; p.ox += x / l * o; p.oy += y / l * o; this.stick.style.transform = `translate(${p.ox}px,${p.oy}px)`; } const c = Math.min(1, l / R) / (l || 1), nx = x * c, ny = y * c; this.knob.style.transform = `translate(${nx * R}px,${ny * R}px)`; const dead = Math.hypot(nx, ny) < .16; I.axis.x = dead ? 0 : nx; I.axis.y = dead ? 0 : -ny; const run = l > R * 1.25 && -ny > .75; run ? I.down('ShiftLeft') : I.up('ShiftLeft'); this.stick.classList.toggle('run', run); }
    else if (p.look) { const s = 2.5 * (844 / Math.max(700, innerWidth)) * (this.see ? .58 : 1), q = Math.min(1.6, 1 + Math.hypot(dx, dy) / 40); I.look(dx * s * q, dy * s * q * .85); }
  }
  up(e) {
    const p = this.pt.get(e.pointerId); if (!p) return; this.pt.delete(e.pointerId); p.b?.classList.remove('dn'); const I = this.I;
    if (p.stick) { I.axis.x = I.axis.y = 0; I.up('ShiftLeft'); this.stick.classList.remove('on', 'run'); } const K = { fire: 'Mouse0', reload: 'KeyR', swap: 'KeyQ', crouch: 'KeyC', jump: 'Space', use: 'KeyE' }[p.k]; if (K) I.up(K);
  }
  // Gentle aim help: look slows near a visible enemy, and drifts toward its chest while aiming or firing.
  update(dt) {
    const G = this.G, P = G.player, can = !!G.mission.prompt?.startsWith('Hold'); if (can !== this._u) { this._u = can; this.use.classList.toggle('on', can); if (!can) this.I.up('KeyE'); }
    if (!P.alive) { this.see = null; return; }
    if (this.n++ % 6 === 0) { let best = null, ba = .1; for (const e of G.enemies.list) { if (!e.alive) continue; const v = this.v.set(e.pos.x, e.pos.y + 1.2, e.pos.z).sub(P.eyePos), d = v.length(); if (d > 38) continue; const a = P.forward.angleTo(v); if (a < ba + .25 / d && G.physics.clear(P.eyePos, this.f.set(e.pos.x, e.pos.y + 1.45, e.pos.z))) { best = e; ba = a; } } this.see = best; }
    const e = this.see; if (e && e.alive && (P.ads > .4 || this.I.has('Mouse0'))) { const dx = e.pos.x - P.eyePos.x, dz = e.pos.z - P.eyePos.z, d = Math.hypot(dx, dz), ty = Math.atan2(-dx, -dz), tp = Math.atan2(e.pos.y + 1.2 - P.eyePos.y, d); let a = ty - (P.yaw + P.recoil.y); a = Math.atan2(Math.sin(a), Math.cos(a)); const b = tp - (P.pitch + P.recoil.x), k = Math.min(1, dt * 3.4); if (Math.abs(a) < .14) P.yaw += a * k; if (Math.abs(b) < .12) P.pitch += b * k * .8; }
  }
}
