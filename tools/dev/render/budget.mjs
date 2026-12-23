// node tools/shot.mjs tools/dev/render/budget.mjs [--level 2] [--q low]   cost of every place, textures per program, and proof that nothing compiles after warm-up
// Walks both light groups of a level, throws every switch (power, engines, dawn, doors, lifts) and counts programs before and after. Exit text ends in PASS or FAIL.
const P1 = { gate: [0, -3, 51, 0], canyon: [1, -9.4, 33, .05], lane: [1, 6.6, 33, 0], gap: [3, -27, 5.5, 1.57], rail: [3, -43.3, 30, 0], tracks: [3, -36.5, 6, .5], north: [4, -44, -44, 3], plaza: [4, -9.5, 4, -.25], ware: [4, 22, -4, 0], quay: [6, -3, -27, .1] };
const P2 = { deck: [0, 11, 58.6, .87], deckMid: [0, -1, 16, 0], hold: [1, 0, -26, 0], holdLane: [1, -11, -46, -1.57], holdDoor: [1, 0, -70, 0], engine: [2, 0, -78.5, .35], engineBack: [2, 6.5, -112, 3.14], crew: [4, 0, -137, 0], crewDoor: [4, 0, -163, 0], bridge: [5, 0, -168, 0], bridgeBack: [6, 0, -183, 3.14] };
const F1 = [['fight canyon', 1, -9.4, 33, 0, [[-9, 26], [-11, 24], [-7.5, 23], [-9.5, 20], [-6, 27], [-12, 19], [-8, 15]]], ['fight plaza', 4, -9.5, 4, -.25, [[-7, -4], [-5, -3], [-3, -5], [-9, -7], [-1, -4], [-6, -8], [2, -8]]]];
const F2 = [['fight deck', 0, -1, 16, 0, [[-2, 8], [0, 6], [2, 7], [-1, 3], [1, 2], [-3, 1], [3, 0]]], ['fight engine', 2, -6.5, -80, 0, [[-7, -87], [-5, -88], [-6, -90], [-8, -91], [-7, -94], [-5, -95], [-6, -98]]]];
export default async ({ ev }) => {
  const r = await ev(([P1, P2, F1, F2]) => {
    const G = __G, T = G.test, R = G.renderer, L = G.lighting, gl = R.getContext(), two = G.layout.id === 2, P = two ? P2 : P1, out = [], n0 = R.info.programs.length, keys = new Set(R.info.programs.map(p => p.cacheKey)); G.player.god = true;
    for (const k in P) { const [st, x, z, y] = P[k]; T.start(st); T.step(.4); T.pose(x, 0, z, y, 0); T.render(2); out.push(k.padEnd(13) + L.stats()); }
    for (const [k, st, x, z, y, en] of two ? F2 : F1) { T.start(st); T.step(.3); G.enemies.clear(); G.mission.queue.length = 0; T.pose(x, 0, z, y, 0); for (const [a, b] of en) G.enemies.spawn({ pos: [a, 0, b], yaw: 0, mode: 'idle' }); T.step(.35); T.pose(x, 0, z, y, 0); T.render(2); /* a jump redraws every shadow map once */ G.input.keys.add('Mouse0'); T.step(.07); T.render(1); G.input.keys.delete('Mouse0'); out.push(k.padEnd(13) + L.stats()); }
    if (two) { L.setEngines(false); T.step(1); T.render(2); L.setEngines(true); T.step(1); T.render(2); for (const d of [0, .3, .7, 1]) { L.setDawn(d); T.render(2); } for (const d of Object.values(G.layout.doors)) d.open = .5; T.pose(0, 0, -72, 0); T.render(2); T.pose(0, 0, -80, 3.14); T.render(2); G.events.emit('lift:move', {}); T.pose(0, 0, -134, 0); T.step(1); T.render(2); }
    else { L.setPower(false); T.step(.5); T.render(2); L.setPower(true); T.step(3); T.render(2); }
    let mx = 0, who = ''; const lim = gl.getParameter(gl.MAX_TEXTURE_IMAGE_UNITS), S = new Set([gl.SAMPLER_2D, gl.SAMPLER_3D, gl.SAMPLER_CUBE, gl.SAMPLER_2D_SHADOW, gl.SAMPLER_2D_ARRAY, gl.INT_SAMPLER_2D, gl.UNSIGNED_INT_SAMPLER_2D]);
    for (const p of R.info.programs) { const pr = p.program; let n = 0; for (let i = 0; i < gl.getProgramParameter(pr, gl.ACTIVE_UNIFORMS); i++) { const u = gl.getActiveUniform(pr, i); if (S.has(u.type)) n += u.size; } if (n > mx) { mx = n; who = p.name + ' ' + p.cacheKey.slice(0, 40); } }
    const fresh = R.info.programs.filter(p => !keys.has(p.cacheKey)).map(p => p.name + ' ' + p.cacheKey.slice(0, 60));
    out.push(`textures per program: most ${mx} (phones allow 16, here ${lim})  ${who}`, 'warm-up ' + JSON.stringify(L.warm), `programs ${n0} -> ${R.info.programs.length}`, ...fresh.slice(0, 8), mx <= 16 && !fresh.length ? 'PASS' : 'FAIL'); return out.join('\n'); }, [P1, P2, F1, F2]);
  console.log(r);
};
