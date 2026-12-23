// Keyboard + mouse. Tests drive it by writing to .keys / calling .look() directly.
export class Input {
  constructor(el) {
    this.el = el; this.keys = new Set(); this.pressed = new Set(); this.dx = this.dy = 0; this.wheel = 0; this.locked = false; this.enabled = true;
    addEventListener('keydown', e => { if (e.repeat) return; if (this.locked) { if (['Tab', 'Space', 'KeyS', 'KeyF', 'KeyD', 'KeyR', 'ControlLeft', 'AltLeft'].includes(e.code)) e.preventDefault(); this.down(e.code); } });
    addEventListener('keyup', e => this.up(e.code));
    el.addEventListener('mousedown', e => { if (this.locked && document.pointerLockElement !== el) this.lock(); else if (this.locked) this.down('Mouse' + e.button); });
    addEventListener('mouseup', e => this.up('Mouse' + e.button));
    addEventListener('mousemove', e => { if (this.locked && document.pointerLockElement === el) { if (Math.abs(e.movementX) < 400 && Math.abs(e.movementY) < 400) this.look(e.movementX, e.movementY); } });
    addEventListener('wheel', e => { if (this.locked) this.wheel += Math.sign(e.deltaY); }, { passive: true });
    addEventListener('contextmenu', e => e.preventDefault()); addEventListener('blur', () => this.keys.clear());
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === el; if (!this.locked) this.keys.clear(); this.onlock?.(this.locked); });
  }
  // Browsers refuse to re-capture the mouse for about a second after Esc, so a failed try is repeated once.
  async lock() {
    if (this.locking) return; this.locking = true;
    const grab = async o => { await this.el.requestPointerLock(o); await new Promise(r => setTimeout(r, 60)); if (document.pointerLockElement !== this.el) throw new Error('no lock'); };
    try { for (let i = 0; i < 3; i++) { try { await grab({ unadjustedMovement: true }); return; } catch { if (document.pointerLockElement === this.el) return; } try { await grab(); return; } catch (e) { if (document.pointerLockElement === this.el) return; if (i === 2) this.onlockfail?.(e); else await new Promise(r => setTimeout(r, 700)); } } }
    finally { this.locking = false; }
  }
  down(c) { if (!this.keys.has(c)) this.pressed.add(c); this.keys.add(c); }
  up(c) { this.keys.delete(c); }
  look(x, y) { this.dx += x; this.dy += y; }
  has(...c) { return this.enabled && c.some(k => this.keys.has(k)); }
  hit(...c) { return this.enabled && c.some(k => this.pressed.has(k)); }
  // semantic actions — the only thing game code should read
  get fire() { return this.has('Mouse0'); } get firePressed() { return this.hit('Mouse0'); } get ads() { return this.has('Mouse2'); }
  get reload() { return this.hit('KeyR'); } get use() { return this.has('KeyE', 'KeyF'); }
  get slot() { return this.hit('Digit1') ? 0 : this.hit('Digit2') ? 1 : this.hit('Digit3') ? 2 : (this.enabled && (this.wheel || this.hit('KeyQ'))) ? 'next' : null; }
  endFrame() { this.pressed.clear(); this.dx = this.dy = 0; this.wheel = 0; }
}
