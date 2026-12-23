// Gentle aim help for thumbs (touch and controller). Looking slows near a visible enemy (.see is set),
// and the view drifts toward its chest while aiming or firing. Never used with a mouse.
import * as THREE from 'three';
export class Assist {
  constructor(G) { this.G = G; this.see = null; this.n = 0; this.v = new THREE.Vector3(); this.f = new THREE.Vector3(); }
  update(dt, pull = 3.4) {
    const G = this.G, P = G.player; if (!P.alive) { this.see = null; return; }
    if (this.n++ % 6 === 0) {
      let best = null, ba = .1;
      for (const e of G.enemies.list) { if (!e.alive) continue; const v = this.v.set(e.pos.x, e.pos.y + 1.2, e.pos.z).sub(P.eyePos), d = v.length(); if (d > 38) continue; const a = P.forward.angleTo(v); if (a < ba + .25 / d && G.physics.clear(P.eyePos, this.f.set(e.pos.x, e.pos.y + 1.45, e.pos.z))) { best = e; ba = a; } }
      this.see = best;
    }
    const e = this.see; if (!e || !e.alive || !(P.ads > .4 || G.input.has('Mouse0'))) return;
    const dx = e.pos.x - P.eyePos.x, dz = e.pos.z - P.eyePos.z, d = Math.hypot(dx, dz), ty = Math.atan2(-dx, -dz), tp = Math.atan2(e.pos.y + 1.2 - P.eyePos.y, d);
    let a = ty - (P.yaw + P.recoil.y); a = Math.atan2(Math.sin(a), Math.cos(a)); const b = tp - (P.pitch + P.recoil.x), k = Math.min(1, dt * pull);
    if (Math.abs(a) < .14) P.yaw += a * k; if (Math.abs(b) < .12) P.pitch += b * k * .8;
  }
}
