// 20 simulated minutes of abuse: random kills, clear() and respawns while paths are being computed, stage jumps, a wandering player.
//   MINS=20 node tools/shot.mjs tools/dev/enemies/stress.mjs --w 320 --h 180 --q low
export default async ({ ev }) => {
  const mins = +(process.env.MINS || 20); let seed = 7, tot = null; const t0 = Date.now();
  for (let m = 0; m < mins; m++) {
    const r = await ev(([seed, m]) => {
      const G = __G, E = G.enemies, N = E.nav, D = E.dir, p = G.player, T = G.THREE, rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, o = { kills: 0, clears: 0, spawns: 0, midPath: 0, throws: 0, err: '', bad: 0, owner: 0, noPath: 0, wall: 0, pathInWall: 0, stuck: 0, maxQ: 0, grace: 0 };
      const cells = window.__cells || (window.__cells = [...N.walk.keys()].filter(c => N.walk[c])), spot = () => { const c = cells[rnd() * cells.length | 0]; return [N.cx(c % N.w), 0, N.cz(c / N.w | 0)]; };
      if (m === 0) { const q = G.physics.boxes.filter(b => Math.hypot(b.x + 14, b.z + 29.35) < .5 && b.hy > 3); o.mast = q.map(b => [b.x, b.z, b.hx, b.hz]); o.mastBlocked = q.length > 0 && q.every(b => !N.ok(b.x, b.z)); }
      if (m % 4 === 0) { G.test.start(m / 4 % 5 | 0); } const wait = window.__wait || (window.__wait = new Map()); let tele = 0; const st0 = new Map();
      const off = G.events.on('player:damage', () => { }), offF = G.events.on('enemy:fire', () => o.shots = (o.shots || 0) + 1); p.damage && 0;
      for (let f = 0; f < 3600; f++) {
        if (!p.alive || rnd() < .0004) { p.alive = true; p.health = 100; }
        if (--tele < 0) { const s = spot(); p.pos.set(s[0], 0, s[2]); tele = 400 + rnd() * 700; } p.yaw += (rnd() - .5) * .1;
        try {
          const L = E.list.filter(e => e.alive); if (L.length < 8 && rnd() < .05) { const s = spot(); E.spawn({ pos: s, yaw: rnd() * 6.28, squad: 's', mode: ['guard', 'patrol', 'alert'][rnd() * 3 | 0], path: [spot(), spot(), spot()].map(q => [q[0], q[2]]) }); o.spawns++; }
          for (const e of L) if (rnd() < (e.req.live ? .01 : .0006)) { if (e.req.live) o.midPath++; if (e.damage(rnd() < .4 ? 200 : 30, { part: ['head', 'torso', 'limb'][rnd() * 3 | 0], point: e.pos.clone().setY(1.3), dir: new T.Vector3(rnd() - .5, 0, rnd() - .5).normalize(), force: 1 + rnd() })) o.kills++; }
          if (rnd() < .0012 || (N.job && rnd() < .004)) { E.clear(); o.clears++; if (rnd() < .7) for (let k = 0; k < 5; k++) { E.spawn({ pos: spot(), yaw: 0, squad: 's', mode: 'alert' }); o.spawns++; } }
          G.test.step(1 / 60);
        } catch (x) { o.throws++; o.err = o.err || String(x.stack).slice(0, 400); }
        o.maxQ = Math.max(o.maxQ, N.queue.length);
        for (const e of E.pool) { if (e.free || !e.alive) { if (e.cover) o.owner++; wait.delete(e); continue; } if (!Number.isFinite(e.pos.x + e.pos.z + e.vel.x + e.yaw + e.body.P[4].y)) { o.bad++; o.err = o.err || 'nonfinite ' + JSON.stringify([e.st, e.pos, e.vel, e.yaw, e.age, e.body.P[4], e.stag, e.aimYaw, Object.fromEntries(['drop','spd','crouch','stance','runW','moveW','phase','duty','bob','lean','pitch','kneel','pelYaw','stumble','aimW'].map(k => [k, e.anim[k]])), e.anim.foot.map(f => [f.p, f.h, f.t, f.dur, f.from, f.to]), e.anim.hitPos, e.anim.hitBody, m, f]); } if (e.goal && !e.pathOk && !e.req.live && e.st !== 'patrol') { const w = (wait.get(e) || 0) + 1; wait.set(e, w); if (w === 120) o.noPath++; } else wait.delete(e); if (e.pathOk && !e.goal) { o.orphan = (o.orphan || 0) + 1; o.err = o.err || 'orphan ' + e.st + ' ' + e.age; } if (f % 30 === 0) { const q = N.cell(e.pos.x, e.pos.z); if (q < 0 || N.clear[q] < .1) o.wall++; for (let i = 0; i < e.path.length; i += 2) if (!N.ok(e.path[i], e.path[i + 1])) o.pathInWall++; } st0.set(e, e.stats.stuck); }
        for (const c of D.covers) if (c.owner && (!c.owner.alive || c.owner.cover !== c)) o.owner++;
      }
      off(); offF(); for (const v of st0.values()) o.stuck += v; o.seed = seed; return o;
    }, [seed, m]); seed = r.seed; if (!tot) { tot = { ...r }; } else for (const k in r) if (typeof r[k] === 'number' && k !== 'seed') tot[k] = k === 'maxQ' ? Math.max(tot[k], r[k]) : (tot[k] || 0) + r[k]; if (r.err && !tot.err) tot.err = r.err; if (r.throws) { console.log('minute', m, r.err); if (r.throws > 50) break; }
  }
  delete tot.seed; console.log(JSON.stringify(tot), 'wall s', (Date.now() - t0) / 1000 | 0);
};
