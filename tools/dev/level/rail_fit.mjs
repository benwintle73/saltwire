// Visual surface against collider: rays from outside at knee, waist and eye height into every rail yard box; prints gaps over 5 cm. Then plays the switch.
export default async ({ ev, shot }) => {
  await ev(() => { __G.test.start(0); __G.enemies.clear?.(); document.querySelectorAll('body > *:not(#view):not(script)').forEach(e => { if (e.id !== 'view') e.style.visibility = 'hidden'; }); __G.viewScene.visible = false; });
  if (!process.env.NOFIT) console.log(await ev(() => {
    const { THREE, level, layout, scene } = __G, L = layout || __G.layout, R = new THREE.Raycaster(), out = []; const ms = []; level.group.traverse(o => { if (o.isMesh && /^yard/.test(o.name) && !/arc|_decal/.test(o.name)) { o.visible = true; o.material.side; ms.push(o); } });
    const K = ['boxcar', 'tankcar', 'flatcar', 'loco', 'buffer', 'sleepers', 'workbench', 'wheelset', 'signalbox', 'transformer', 'switchgear'];
    for (const k of K) { const b = L.boxes.find(b => b.kind === k); if (!b) { out.push(k + ' missing'); continue; } const c = Math.cos(b.yaw || 0), s = Math.sin(b.yaw || 0), r = [];
      for (const [dx, dz, half, w] of [[1, 0, b.hx, b.hz], [-1, 0, b.hx, b.hz], [0, 1, b.hz, b.hx], [0, -1, b.hz, b.hx]]) for (const y of [.5, 1, 1.5, 2.2]) { if (y > b.h) continue; let best = 9; const hits = []; for (let t = -.9; t <= .91; t += .1) { const lx = dx * (half + .8) + (dz ? t * w : 0), lz = dz * (half + .8) + (dx ? t * w : 0); R.set(new THREE.Vector3(b.x + lx * c + lz * s, y, b.z - lx * s + lz * c), new THREE.Vector3(-(dx * c + dz * s), 0, -(-dx * s + dz * c))); R.far = 3; const h = R.intersectObjects(ms, false)[0]; hits.push(h ? h.distance - .8 : 9); } hits.sort((a, b) => a - b); r.push(`${dx}${dz}@${y}: min ${hits[0].toFixed(2)} med ${hits[hits.length >> 1].toFixed(2)}`); }
      out.push(k + '  ' + r.join(' | ')); }
    return out.join('\n'); }));
  await ev(() => __G.test.pose(-58.2, 0, -36.2, .35, .1)); await shot('y3_sw0');
  await ev(() => { __G.level.setPower(true); __G.lighting.setPower?.(true); });
  console.log(await ev(() => 'switch ' + __G.level.materials.power.on.value)); for (let i = 1; i < 4; i++) { await ev(n => __G.level.update(n), [0, .3, .28, 2.2][i]); await shot('y3_sw' + i); }
};
