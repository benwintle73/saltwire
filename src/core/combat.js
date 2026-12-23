import * as THREE from 'three';
// Every bullet in the game goes through fire(). Resolves world vs. bodies, applies damage, emits events for fx/audio/hud.
export class Combat {
  constructor(G) { this.G = G; this.stats = { shots: 0, hits: 0, heads: 0, kills: 0, damage: 0 }; }
  // {origin,dir,source:'player'|enemy, damage, headMult=2, limbMult=.8, range=120, falloff:[near,far,minFactor], muzzle?:Vector3 (tracer start), tracer?:bool, force?}
  fire(s) {
    const { physics, enemies, player, events } = this.G, range = s.range || 120;
    const w = physics.raycast(s.origin, s.dir, range); let dist = w ? w.dist : range, res = { type: w ? 'world' : 'none', dist };
    if (s.source === 'player') {
      const e = enemies.raycast?.(s.origin, s.dir, dist);
      if (e) {
        const [a, b, m] = s.falloff || [25, 60, 0.6], f = THREE.MathUtils.clamp((e.dist - a) / (b - a), 0, 1), mult = e.part === 'head' ? (s.headMult ?? 2) : e.part === 'limb' ? (s.limbMult ?? .8) : 1;
        const dmg = s.damage * (1 + (m - 1) * f) * mult; const killed = e.enemy.damage(dmg, { part: e.part, point: e.point, dir: s.dir, force: s.force || 1, source: 'player' });
        this.stats.damage += dmg; res = { type: 'enemy', dist: e.dist, point: e.point, normal: e.normal, part: e.part, enemy: e.enemy, killed, damage: dmg };
        events.emit('enemy:hit', { ...res, dir: s.dir }); if (killed) { this.stats.kills++; if (e.part === 'head') this.stats.heads++; }
      }
    } else if (player.alive) { // enemy bullet vs player capsule (approximated by a vertical segment)
      const p = player.pos, h = player.height, dx = p.x - s.origin.x, dz = p.z - s.origin.z, t = dx * s.dir.x + dz * s.dir.z, l2 = s.dir.x ** 2 + s.dir.z ** 2, k = t / (l2 || 1);
      if (k > 0 && k < dist) { const cx = s.origin.x + s.dir.x * k - p.x, cz = s.origin.z + s.dir.z * k - p.z, y = s.origin.y + s.dir.y * k, m = Math.hypot(cx, cz);
        if (m < player.radius && y > p.y && y < p.y + h) { res = { type: 'player', dist: k, point: new THREE.Vector3(p.x, y, p.z) }; player.damage(s.damage, s.origin.clone()); }
        else if (m < 2.2 && y > p.y - .5 && y < p.y + h + 1) events.emit('bullet:whiz', { point: new THREE.Vector3(p.x + cx, y, p.z + cz), dist: m }); }
    }
    if (res.type === 'world') { res.point = w.point; res.normal = w.normal; res.surface = w.surface; events.emit('impact', { point: w.point, normal: w.normal, surface: w.surface, dir: s.dir, source: s.source, power: s.force || 1 }); }
    const end = res.point || s.origin.clone().addScaledVector(s.dir, range);
    if (s.tracer !== false) events.emit('tracer', { from: (s.muzzle || s.origin).clone(), to: end.clone(), source: s.source });
    return res;
  }
}
