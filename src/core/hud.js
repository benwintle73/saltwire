import * as THREE from 'three';
const $ = s => document.querySelector(s), el = (c, p, h = '') => { const e = document.createElement('div'); e.className = c; e.innerHTML = h; p.append(e); return e; };
export class Hud {
  constructor(G) {
    this.G = G; const r = this.root = $('#hud'); this.v = new THREE.Vector3(); this.spread = 0;
    this.cross = el('cross', r, '<i></i><i></i><i></i><i></i><b></b>'); this.hit = el('hit', r, '<i></i><i></i><i></i><i></i>');
    this.dmg = el('dmgdirs', r); this.hurt = el('hurt', r);
    this.ammo = el('ammo', r, '<div class="wn"></div><div class="row"><span class="mag"></span><span class="res"></span></div><div class="pips"></div>');
    this.objv = el('obj', r, '<div class="ot"></div><div class="bar"><i></i></div>'); this.mark = el('mark', r, '<i></i><span></span>');
    this.radio = el('radio', r, '<b></b><span></span>'); this.tape = el('tape', r, '<canvas width="1040" height="88"></canvas>'); this.tc = this.tape.firstChild.getContext('2d'); this.vit = el('vit', r, '<div class="seg">' + '<i></i>'.repeat(10) + '</div>'); this.prompt = el('prompt', r, '<span></span><div class="bar"><i></i></div>'); this.feed = el('feed', r); this.fps = el('fps', r); this.fade = el('fade', r);
    const E = G.events;
    E.on('enemy:hit', p => { this.hit.className = 'hit on' + (p.killed ? ' kill' : p.part === 'head' ? ' head' : ''); this.hitT = p.killed ? .34 : .16; this.hit.style.animation = 'none'; void this.hit.offsetWidth; this.hit.style.animation = ''; if (p.killed) { const d = el('kill', this.feed, p.part === 'head' ? 'Headshot' : 'Contractor down'); while (this.feed.children.length > 3) this.feed.firstChild.remove(); setTimeout(() => d.remove(), 1900); } });
    E.on('player:damage', p => { if (!p.from) return; const d = el('dir', this.dmg); d.f = p.from; d.t = 1.3; (this.dirs ||= []).push(d); });
    E.on('mission:objective', p => { this.objv.firstChild.textContent = p.text; this.objv.classList.remove('new'); void this.objv.offsetWidth; this.objv.classList.add('new'); });
    E.on('mission:radio', p => { this.radio.firstChild.textContent = p.who; this.radio.lastChild.textContent = p.text; this.radio.classList.add('on'); this.radioT = p.dur; });
    E.on('player:death', () => { this.fadeTo = 1; this.fadeK = .8; }); E.on('mission:respawn', () => { this.fadeTo = 0; this.fadeK = 1.6; this.dirs?.forEach(d => d.remove()); this.dirs = []; });
    E.on('enemy:fire', p => { if (p.enemy) p.enemy.pingT = G.time.t; });
    this.fadeV = 1; this.fadeTo = 0; this.fadeK = .7;
  }
  update(dt) {
    const G = this.G, P = G.player, W = G.weapons.hud?.() || {}, M = G.mission; const S = (e, k, v) => { if (e['_' + k] !== v) { e['_' + k] = v; e.style[k] = v; } }, X = (e, v) => { if (e._t !== v) { e._t = v; e.textContent = v; } };
    // crosshair: gap is the real cone in pixels
    const px = Math.tan(W.spread || 0.01) / Math.tan(THREE.MathUtils.degToRad(G.camera.fov / 2)) * innerHeight / 2; this.spread += (px - this.spread) * Math.min(1, dt * 22);
    this.cross.style.setProperty('--g', this.spread.toFixed(1) + 'px'); S(this.cross, 'opacity', (P.alive ? Math.max(0, 1 - P.ads * 1.8) * (P.sprinting || W.reloading ? .25 : .9) : 0).toFixed(2));
    if (this.hitT > 0 && (this.hitT -= dt) <= 0) this.hit.className = 'hit';
    const [wn, row, pips] = this.ammo.children; X(wn, W.name || ''); X(row.children[0], String(W.mag ?? '')); X(row.children[1], String(W.reserve ?? '')); row.classList.toggle('low', W.mag <= (W.magSize || 30) * .25);
    if (pips._n !== W.magSize + '/' + W.mag) { pips._n = W.magSize + '/' + W.mag; pips.innerHTML = Array.from({ length: W.magSize || 0 }, (_, i) => `<i class="${i < W.mag ? 'f' : ''}"></i>`).join(''); }
    const h = P.health / 100; S(this.hurt, 'opacity', Math.min(1, Math.max(0, (1 - h) * 1.25 + (h < .4 ? Math.sin(G.time.t * 7) * .07 : 0))).toFixed(2));
    const segs = this.vit.firstChild.children; for (let i = 0; i < 10; i++) { const f = h * 10 - i, c = f <= 0 ? '' : h < .35 ? 'f lo' : 'f'; if (segs[i]._c !== c) segs[i]._c = segs[i].className = c; } S(this.vit, 'opacity', h < .999 ? '1' : '.45');
    this.drawTape();
    if (this.dirs) for (let i = this.dirs.length - 1; i >= 0; i--) { const d = this.dirs[i]; d.t -= dt; if (d.t <= 0) { d.remove(); this.dirs.splice(i, 1); continue; } const a = Math.atan2(d.f.x - P.pos.x, -(d.f.z - P.pos.z)) + P.yaw; d.style.transform = `rotate(${a}rad)`; d.style.opacity = Math.min(1, d.t); }
    if (this.radioT > 0 && (this.radioT -= dt) <= 0) this.radio.classList.remove('on');
    const pr = M?.prompt; this.prompt.classList.toggle('on', !!pr); if (pr) X(this.prompt.firstChild, G.pad.on ? pr.replace('Hold E', 'Hold ' + G.pad.names.sq) : G.mobile ? pr.replace('Hold E', 'Hold the hand button') : pr); this.prompt.lastChild.firstChild.style.width = Math.min(100, (M?.useT || 0) / (M?.needT || 1.4) * 100) + '%';
    const hb = this.objv.lastChild; hb.classList.toggle('on', M?.holding); if (M?.holding) hb.firstChild.style.width = M.hold * 100 + '%';
    if (M?.target?.r !== undefined && M.target && P.alive) { const p = M.target.p, v = this.v.set(p[0], 1.9, p[2]).project(G.camera), on = v.z < 1, x = on ? v.x : -v.x, y = on ? v.y : -1; const cx = Math.max(-.88, Math.min(.88, x)), cy = Math.max(-.78, Math.min(.78, y)); const d = Math.hypot(p[0] - P.pos.x, p[2] - P.pos.z); S(this.mark, 'opacity', String((d < 2.5 ? 0 : 1) * (1 - P.ads * .75))); this.mark.style.transform = `translate(${((cx + 1) / 2 * innerWidth).toFixed(1)}px,${((1 - cy) / 2 * innerHeight).toFixed(1)}px)`; X(this.mark.lastChild, Math.round(d) + ' m'); } else S(this.mark, 'opacity', '0');
    this.fadeV += Math.sign(this.fadeTo - this.fadeV) * Math.min(Math.abs(this.fadeTo - this.fadeV), dt * this.fadeK); S(this.fade, 'opacity', this.fadeV.toFixed(3));
    if (G.settings.showFps) { this._f = (this._f || 0) + 1; this._ft = (this._ft || 0) + G.time.raw; if (this._ft > .5) { X(this.fps, `${Math.round(this._f / this._ft)} fps  ${G.lighting.stats?.() || ''}`); this._f = this._ft = 0; } } else X(this.fps, '');
  }
  // Heading tape: compass ticks, objective chevron, and pips for contractors who fired in the last 3 s.
  drawTape() {
    const c = this.tc, G = this.G, P = G.player, W = 1040, half = .95, H = -G.camera.rotation.y; c.clearRect(0, 0, W, 88); c.textAlign = 'center';
    const X = a => { let d = a - H; d = Math.atan2(Math.sin(d), Math.cos(d)); return Math.abs(d) < half ? [W / 2 + d / half * W / 2, 1 - (Math.abs(d) / half) ** 3] : null; };
    for (let i = 0; i < 72; i++) { const x = X(i * Math.PI / 36); if (!x) continue; const big = i % 9 === 0; c.globalAlpha = x[1] * (big ? .95 : .4); c.fillStyle = '#bdf3ff'; if (big) { c.font = '600 26px "Barlow Condensed",sans-serif'; c.fillText(['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][i / 9], x[0], 30); } else c.fillRect(x[0] - 1, i % 3 ? 20 : 14, 2, i % 3 ? 8 : 14); }
    const b = (px, pz) => X(Math.atan2(px - P.pos.x, -(pz - P.pos.z))); const t = G.mission.target;
    if (t) { const x = b(t.p[0], t.p[2]); if (x) { c.globalAlpha = x[1]; c.fillStyle = '#ffab4d'; c.beginPath(); c.moveTo(x[0], 42); c.lineTo(x[0] + 10, 60); c.lineTo(x[0] - 10, 60); c.fill(); } }
    for (const e of G.enemies.list) { const a = 1 - (G.time.t - (e.pingT ?? -9)) / 3; if (!e.alive || a <= 0) continue; const x = b(e.pos.x, e.pos.z); if (x) { c.globalAlpha = x[1] * a; c.fillStyle = '#ff4b33'; c.fillRect(x[0] - 4, 44, 8, 14); } }
    c.globalAlpha = 1;
  }
}
