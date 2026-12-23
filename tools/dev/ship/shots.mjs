// node tools/shot.mjs tools/dev/ship/shots.mjs --w 960 --h 540 --level 2   env: V=comma list of views, BRIGHT=1 flat dev lights, PFX=file prefix, OFF=1 engines stopped and valves shut, OPEN=door ids, DAWN=0..1
const R = Math.PI, H = R / 2;
const views = {
  dStart: [11, 0, 58.6, .87, .02], dFront: [0, 0, 14, 0, .28], dLane: [11.4, 0, 50, .06, .02], dLash: [-7, 0, 42, .1, .22], dLift: [0, 0, 2.4, 0, .1], dCrane: [4, 0, 14, -.9, .35], dSea: [12.6, 0, 26, -H, .0], dAft: [0, 0, 20, R, .1], dHatch: [-6, 0, 24, .6, .02],
  hIn: [0, 0, -25.6, 0, .12], hMid: [-6.5, 0, -46.6, -.7, .2], hAisle: [2.6, 0, -30, 0, .1], hDoor: [0, 0, -66, 0, .12], hBack: [1, 0, -70, R, .2], hArms: [4.4, 0, -25.9, -2.2, -.35], hExit: [0, 0, -24.6, -1.3, 0], hSide: [-11.6, 0, -45, H * .6, .1], hUp: [2, 0, -46.6, .4, .9],
  eIn: [0, 0, -78.2, 0, .12], eFly: [2.6, 0, -82.4, .5, .15], eSide: [6.4, 0, -86, .5, .15], eWest: [-6.6, 0, -84, -.45, .2], eGen: [7.6, 0, -95, -1.3, .05], eValve: [-10.6, 0, -107, H, .02], eNorth: [5, 0, -110.8, .3, .1], eCrank: [4.6, 0, -91.1, H, -.05], eTop: [5.6, 0, -108.6, 2.6, .5],
  cLob: [0, 0, -137, 0, 0], cLobW: [2, 0, -139, 1.1, 0], cHall: [-6.1, 0, -140.6, 0, 0], cCab: [-8, 0, -144.3, H * .93, -.12], cCab2: [8.0, 0, -150.3, -H * .95, -.12], cCabE: [12.6, 0, -156.2, H, -.1], cMess: [-3.8, 0, -143.4, -.45, -.08], cMess2: [3.8, 0, -148, .5, -.05], cGal: [.6, 0, -151, -.8, -.05], cLou: [0, 0, -159, .9, -.05], cLouE: [3, 0, -160.2, -1.2, -.05],
  bIn: [0, 0, -167.4, 0, -.02], bHelm: [0, 0, -179.6, 0, -.1], bWest: [6, 0, -178.6, .9, -.02], bBack: [0, 0, -183.4, R, -.02], bOut: [-4.6, 0, -185.2, -.2, -.25], bWing: [12.4, 0, -178, -.5, -.08],
  cabD: [0, 0, -7.6, R, 0], cabN: [.6, 0, -5.4, 0, 0],
};
export default async ({ ev, shot }) => {
  await ev(() => { __G.test.start(0); __G.enemies.clear?.(); document.querySelectorAll('body > *:not(#view):not(script)').forEach(e => { if (e.id !== 'view') e.style.visibility = 'hidden'; }); __G.viewScene.visible = false; });
  if (process.env.BRIGHT) await ev(() => { const { THREE, scene } = __G; const h = new THREE.HemisphereLight(0xdfeaff, 0x6a6258, 2.2), d = new THREE.DirectionalLight(0xffe8cc, 2.0); d.position.set(-30, 40, 30); scene.add(h, d); if (scene.fog) scene.fog = null; });
  if (process.env.OFF) await ev(() => { __G.level.setEngines(false); __G.level.setValve(0, true); __G.level.setValve(1, true); });
  if (process.env.RED) await ev(() => __G.lighting.setEngines?.(false, true));
  if (process.env.DAWN) await ev(d => __G.lighting.setDawn?.(d), +process.env.DAWN);
  if (process.env.RIDE) await ev(() => __G.events.emit('lift:start', { id: 'down' }));
  if (process.env.OPEN) await ev(l => l.split(',').forEach(k => { __G.layout.doors[k].open = 1; }), process.env.OPEN);
  const all = Object.keys(views), want = process.env.V ? process.env.V.split(',').flatMap(k => k.endsWith('*') ? all.filter(a => a.startsWith(k.slice(0, -1))) : [k]) : all;
  for (const k of want) { await ev(v => { __G.test.pose(...v); for (let i = 0; i < 8; i++) __G.level.update(.25); }, views[k]); await shot((process.env.PFX || 'sh_') + k); console.log(k, await ev(() => { const { renderer: r, scene, camera } = __G; r.info.autoReset = false; r.info.reset(); r.render(scene, camera); const i = r.info.render; const o = `draws ${i.calls} tris ${i.triangles}`; r.info.autoReset = true; return o; })); }
};
