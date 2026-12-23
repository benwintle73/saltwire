// Everything on the ship that moves: doors, lift ride, the engine and its gauges, valves, hanging chains, radar, screens, drips.
import * as THREE from 'three';
const HP = Math.PI / 2, TAU = Math.PI * 2, UP = new THREE.Vector3(0, 1, 0), ORDER = [0, 5, 2, 7, 4, 1, 6, 3], CRANK_Y = 1.72, PIN = .46, ROD = 1.35;
export function createLife({ G, M, P, W, groups, place }) {
  const { layout } = G, m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), s = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), E = place.engine;
  // one InstancedMesh per material of a model; at(i) writes the matrix composed in p, q, s
  const many = (lib, n, zone, name, shadow = false) => { const list = Object.entries(lib).map(([k, g]) => { const o = new THREE.InstancedMesh(g, M[k], n); o.name = name; o.castShadow = shadow; o.receiveShadow = true; o.frustumCulled = false; o.matrixAutoUpdate = false; groups[zone].add(o); return o; }); return { list, at(i) { m4.compose(p, q, s); for (const o of list) o.setMatrixAt(i, m4); }, flush() { for (const o of list) o.instanceMatrix.needsUpdate = true; }, show(v) { for (const o of list) o.visible = v; }, fit() { for (const o of list) { o.instanceMatrix.needsUpdate = true; o.computeBoundingSphere(); o.frustumCulled = true; } } }; };
  const still = q.identity().clone(), ease = (a, b, r, dt) => a + (b - a) * (1 - Math.exp(-r * dt));

  // ---- doors
  const zoneAt = z => (layout.zones.find(o => z >= o.z0 && z < o.z1) || layout.zones[0]).id, doors = [];
  for (const id in layout.doors) { const d = layout.doors[id], o = { d, was: -1 }; if (d.kind === 'liftDoor') o.leaf = many(W.m_leaf, 2, zoneAt(d.z), 'door_' + id); else { o.slab = [many(W.m_waterdoor, 1, 'hold', 'door_water'), many(W.m_waterdoor, 1, 'engine', 'door_waterN')]; o.wheel = [many(W.m_doorwheel, 1, 'hold', 'door_wheel'), many(W.m_doorwheel, 1, 'engine', 'door_wheelN')]; o.spin = 0; } doors.push(o); }
  const moveDoor = o => { const { d } = o, k = +d.open || 0, u = k * k * (3 - 2 * k); s.copy(ONE);
    if (o.leaf) { [-1, 1].forEach((g, i) => { p.set(d.x + g * (.425 + .8 * u), 0, d.z); q.setFromAxisAngle(UP, g > 0 ? 0 : Math.PI); o.leaf.at(i); }); o.leaf.flush(); }
    else { p.set(d.x, 2.62 * u, d.z); q.copy(still); for (const x of o.slab) { x.at(0); x.flush(); } p.y += 1.235; q.setFromEuler(e.set(0, 0, k * 9)); for (const x of o.wheel) { x.at(0); x.flush(); } } };

  // ---- lift ride: light from passing decks slides over the door seams
  const bars = many({ pass: new THREE.PlaneGeometry(1, 1) }, 4, 'deck', 'lift_pass'); const barsIn = { deck: bars }; for (const z of ['hold', 'engine', 'crew']) barsIn[z] = many({ pass: new THREE.PlaneGeometry(1, 1) }, 4, z, 'lift_pass');
  { const uv = new THREE.PlaneGeometry(1, 1).attributes.uv; for (const z in barsIn) for (const o of barsIn[z].list) { const a = o.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) a.setXY(i, .5, .5); } }
  M.pass.emissiveMap = null; M.pass.emissive.set(0xcfe6ff); let ride = 0, rideT = 0; G.events.on('lift:move', () => { ride = 1; }); G.events.on('lift:start', () => { ride = 1; }); G.events.on('lift:stop', () => { ride = 0; });
  const cabs = Object.values(layout.lifts).flatMap(l => [[l.x, l.z], [l.x, l.z + l.dz]]).map(([x, z]) => ({ x, z, b: barsIn[zoneAt(z)] })); for (const c of cabs) c.b.show(false);

  // ---- main engine
  const N = E.crank.length, crank = many(W.m_crank, N, 'engine', 'eng_crank'), rod = many(W.m_rod, N, 'engine', 'eng_rod'), rock = many(W.m_rocker, N, 'engine', 'eng_rocker'), push = many(W.m_push, N, 'engine', 'eng_push'), fly = many(W.m_fly, 1, 'engine', 'eng_fly'), fans = many(W.m_fan, E.fans.length, 'engine', 'eng_fan'), needles = many(W.m_needle, E.needles.length, 'engine', 'eng_needle');
  let on = true, rpm = 1, ang = 0, fanA = 0, T = 0;
  const engine = dt => {
    rpm = on ? ease(rpm, 1, .5, dt) : Math.max(0, rpm - dt * (.05 + .22 * rpm)); ang = (ang + dt * 7.2 * rpm) % (TAU * 64); fanA = (fanA + dt * (2 + 9 * rpm)) % TAU; s.copy(ONE);
    for (let i = 0; i < N; i++) {
      const c = E.crank[i], a = ang + ORDER[i] * TAU / N, x = Math.sin(a) * PIN, y = Math.cos(a) * PIN; p.set(c[0], c[1], c[2]); q.setFromEuler(e.set(0, 0, -a)); crank.at(i);
      p.set(x, c[1] + y, c[2]); q.setFromEuler(e.set(0, 0, Math.asin(x / ROD))); rod.at(i);
      const r = E.rock[i], lift = Math.max(0, Math.sin(a * 1 + 1.9)) ** 1.5, tilt = .15 * lift; p.set(r[0], r[1], r[2]); q.setFromEuler(e.set(0, 0, tilt)); rock.at(i); p.set(1.5, 4.12 + .11 * lift, r[2]); q.setFromEuler(e.set(0, 0, .25)); push.at(i);
    }
    p.fromArray(E.fly); q.setFromEuler(e.set(0, 0, -ang)); fly.at(0); fly.flush(); crank.flush(); rod.flush(); rock.flush(); push.flush();
    E.fans.forEach((f, i) => { p.set(f[0], f[1], f[2]); q.setFromAxisAngle(UP, f[3] * HP).multiply(q2.setFromEuler(e.set(0, 0, fanA + i))); fans.at(i); }); fans.flush();
    E.needles.forEach((n, i) => { p.set(n[0], n[1], n[2]); s.setScalar(n[4]); q.setFromAxisAngle(UP, n[3]).multiply(q2.setFromEuler(e.set(0, 0, 2.1 - rpm * (2.2 + (i * 37 % 10) * .13) - .05 * rpm * Math.sin(T * (5 + i % 4) + i)))); needles.at(i); }); needles.flush(); M.engineLamp.emissiveIntensity = .6 + 3.4 * rpm; M.engineGlow.emissiveIntensity = .05 + rpm * (.30 + .05 * Math.sin(ang * 4));
  };

  // ---- quick closing valves: wheel runs shut in 1.6 s, the lamp above goes from green to red
  const VS = layout.objectives.valves.map(v => ({ x: Math.sign(v.p[0]) * 13.75, z: v.p[2], s: Math.sign(v.p[0]) })), wheels = many(P.m_wheel, VS.length, 'engine', 'valve_wheel'), lg = many(W.m_lampG, VS.length, 'engine', 'valve_g'), lr = many(W.m_lampR, VS.length, 'engine', 'valve_r'), shut = VS.map(() => 0), want = VS.map(() => 0); let valveDirty = true;
  const valves = dt => { let live = valveDirty; shut.forEach((v, i) => { if (v !== want[i]) { live = true; shut[i] = v < want[i] ? Math.min(want[i], v + dt / 1.6) : Math.max(want[i], v - dt / 1.6); } }); if (!live) return; valveDirty = false;
    VS.forEach((v, i) => { const k = shut[i]; s.copy(ONE); p.set(v.x - v.s * (.50 + .04 * (1 - k)), 1.18, v.z); q.setFromAxisAngle(UP, -v.s * HP).multiply(q2.setFromEuler(e.set(0, 0, -11 * k * (2 - k)))); wheels.at(i); q.setFromAxisAngle(UP, -v.s * HP); const dz = -v.s * -.61; p.set(v.x - v.s * .13, 1.70, v.z + dz); s.setScalar(k > .95 ? .001 : 1); lg.at(i); p.y = 1.56; s.setScalar(k > .95 ? 1 : .001); lr.at(i); }); wheels.flush(); lg.flush(); lr.flush(); };

  // ---- hanging things, all rocking with the slow roll of the hull
  const HANG = [
    ['m_hook', 'deck', [[...(place.deck.craneTip || [1.6, 17.6, 33.5]), 0, 7.5]]], ['m_hook', 'hold', [[-.8, 11.2, -50.4, .6, 3.4]]], ['m_hook', 'engine', [[0, 8.6, -99.2, .4, 1.0]]],
    ['m_chain5', 'hold', [[-10.4, 11.3, -47.4], [6.1, 11.3, -51.2], [3.4, 11.3, -28.2], [-5.6, 11.3, -69.6], [9.4, 11.3, -45.2]]], ['m_chain3', 'hold', [[-2.2, 5.4, -46.4], [8.6, 5.4, -46.1], [-12.6, 5.4, -46.2]]], ['m_chain3', 'engine', [[-4.4, 9.0, -83.5], [4.4, 9.0, -112.6], [4.4, 9.0, -84.6]]],
    ['m_lamp', 'crew', [[-2.6, 2.7, -147], [2.6, 2.7, -147], [-2.6, 2.7, -153], [-3.4, 2.7, -162]]],
  ].map(([n, zone, at]) => ({ at, zone, m: many(P[n], at.length, zone, 'hang_' + n) })), cable = {};
  for (const h of HANG) if (h.at[0].length > 3) { h.len = h.at[0].at(-1); h.rope = many({ steel: P.stem.steel }, 2, h.zone, 'hang_rope'); }
  const hang = t => { const roll = .024 * Math.sin(t * .43) + .012 * Math.sin(t * .27 + 1); for (const h of HANG) { if (!groups[h.zone].visible) continue; h.at.forEach((a, i) => { const f = h.len ? .8 : 1; e.set(.018 * f * Math.sin(t * .71 + i * 2.1 + a[2]) + .006 * Math.sin(t * 1.9 + i), h.len ? .25 * Math.sin(t * .13) : i, roll * 1.5 + .012 * f * Math.sin(t * .93 + i * 1.3)); q.setFromEuler(e);
      if (h.len) { for (let k = 0; k < 2; k++) { p.set(k ? .07 : -.07, 0, 0).applyQuaternion(q2.setFromAxisAngle(UP, e.y)); p.x += a[0]; p.y += a[1]; p.z += a[2]; s.set(1, -h.len, 1); h.rope.at(k); } h.rope.flush(); p.set(0, -h.len, 0).applyQuaternion(q); p.x += a[0]; p.y += a[1]; p.z += a[2]; } else p.set(a[0], a[1], a[2]); s.copy(ONE); h.m.at(i); }); h.m.flush(); } };

  // ---- radar scanners on the mast, seen from the deck
  const radar = many(P.m_radar, 2, 'deck', 'radar'), scan = t => { if (!groups.deck.visible) return; [[0, 21.95, -8, 1.9, 1], [0, 23.95, -8, -2.6, .7]].forEach(([x, y, z, w, k], i) => { p.set(x, y, z); q.setFromAxisAngle(UP, t * w); s.setScalar(k); radar.at(i); }); radar.flush(); };

  // ---- drips from the hatch joints and the pipes: thin falling streaks, one draw per zone
  const D = [['hold', 12.9, [[-4, -39.4], [6.2, -39.4], [-8.4, -53.6], [2.2, -61.5], [-1.4, -24.4], [10.2, -61.5], [0, -30.8], [-6.5, -34], [2.6, -45.6]]], ['engine', 4.4, [[-12.4, -82], [12.1, -99], [-6.2, -111], [6.5, -77.4]]]].map(([zone, y, at]) => ({ zone, y, at, m: many({ glassy: new THREE.CylinderGeometry(.004, .007, .16, 4) }, at.length, zone, 'drips') }));
  const drips = t => { for (const d of D) { if (!groups[d.zone].visible) continue; d.at.forEach(([x, z], i) => { const per = 1.7 + (i * 7 % 5) * .55, f = (t + i * .83) % per, y = d.y - 4.9 * f * f; p.set(x, y, z); q.copy(still); s.setScalar(y > .05 ? 1 : .0001); d.m.at(i); }); d.m.flush(); } };

  let first = true;
  return {
    setValve(k, v) { if (k in want) { want[k] = v ? 1 : 0; valveDirty = true; } }, setEngines(v) { on = !!v; },
    update(dt) {
      T += dt; for (const o of doors) if ((+o.d.open || 0) !== o.was) { o.was = +o.d.open || 0; moveDoor(o); }
      if (first || groups.engine.visible) { engine(dt); valves(dt); } else if (!on) rpm = Math.max(0, rpm - dt * .2);
      hang(T); scan(T); drips(T); M.sign.userData.time.value = T; M.water.userData.time.value = T; M.water.userData.drop.value = G.camera.position.z < -166 ? 21 : 0;
      if (ride) { rideT += dt; const f = (rideT * .75) % 1; for (const c of cabs) { const v = Math.abs(G.camera.position.z - c.z) < 3; c.b.show(v); if (!v) continue; for (let i = 0; i < 4; i++) { const g = i & 1 ? 1 : -1, hi = i > 1; p.set(c.x, hi ? 2.44 - ((f + .5) % 1) * 2.4 : 2.44 - f * 2.4, c.z + g * 1.855); q.setFromAxisAngle(UP, g > 0 ? Math.PI : 0); s.set(.014, .55, 1); c.b.at(i); } c.b.flush(); } } else if (rideT) { rideT = 0; for (const c of cabs) c.b.show(false); }
      if (first) { for (const h of [...D.map(d => d.m), crank, rod, rock, push, fly, fans, needles]) h.fit(); for (const c of cabs) c.b.show(false); first = false; }
    },
  };
}
