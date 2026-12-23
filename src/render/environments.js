import * as THREE from 'three';
// Prefiltered surroundings for reflections on metal and paint. Each place is captured once at load, stored at unit brightness, and the ones that matter now are blended
// into a single texture that every material uses, so changing place or time of day fades and never recompiles.
export function createEnvironments(G, U, { hide, zones, set, refresh, full }) {
  const R = G.renderer, { scene, viewScene, layout } = G, ship = layout.id === 2, N = 256, st = set.st;
  // never on a round number: a vertex exactly beside the camera has w = 0, and some rasterizers turn that into NaN
  const SPOTS = ship ? { deck: [-11.63, 2.61, 33.17], hold: [-1.07, 2.81, -45.43], engine: [-7.63, 2.61, -93.67], engineRed: [-7.63, 2.61, -93.67], crew: [.13, 1.71, -149.83], bridge: [.13, 1.91, -174.83], bridgeGold: [.13, 1.91, -174.83] } : { yard: [-9.23, 2.61, 5.53] };
  const pm = new THREE.PMREMGenerator(R), cubeRT = new THREE.WebGLCubeRenderTarget(N, { type: THREE.HalfFloatType, generateMipmaps: false }), cube = new THREE.CubeCamera(.1, 300, cubeRT), caps = {}, w = {};
  // three.js prefilters into a mipmapped cube. `out` has the same shape and is the only one materials ever see: programs depend on having one, so it exists before anything compiles
  for (let i = 0; i < 6; i++) { R.setRenderTarget(cubeRT, i); R.clear(); } R.setRenderTarget(null); const out = pm.fromCubemap(cubeRT.texture); out.texture.name = 'environment'; scene.environment = viewScene.environment = out.texture; scene.environmentIntensity = viewScene.environmentIntensity = 1;
  const cubeT = () => ({ value: null }), mat = new THREE.ShaderMaterial({ side: THREE.BackSide, blending: THREE.NoBlending, depthTest: false, depthWrite: false, uniforms: { tA: cubeT(), tB: cubeT(), uA: { value: new THREE.Vector3() }, uB: { value: new THREE.Vector3() }, uL: { value: 0 } }, vertexShader: THREE.ShaderChunk.cube_vert,
    fragmentShader: 'varying vec3 vWorldDirection; uniform samplerCube tA, tB; uniform vec3 uA, uB; uniform float uL; void main(){ gl_FragColor = vec4(textureLod(tA, vWorldDirection, uL).rgb * uA + textureLod(tB, vWorldDirection, uL).rgb * uB, 1.); }' });
  const mips = out.texture.mipmaps.length, boxM = new THREE.Mesh(new THREE.BoxGeometry(5, 5, 5), mat), cc = new THREE.CubeCamera(1, 10, out);
  // average colour of the capture; half taken out so a blue room does not tint blue light twice
  function gain() { const b = new Uint16Array(N * N * 4), s = [0, 0, 0], F = THREE.DataUtils.fromHalfFloat; let n = 0; for (let f = 0; f < 6; f++) { R.readRenderTargetPixels(cubeRT, 0, 0, N, N, b, f); for (let i = 0; i < b.length; i += 28) { if (!Number.isFinite(F(b[i]) + F(b[i + 1]) + F(b[i + 2]))) continue; for (let k = 0; k < 3; k++) s[k] += Math.min(F(b[i + k]), 12); n++; } } const m = s.map(v => v / n + 1e-3), l = (m[0] + m[1] + m[2]) / 3; return new THREE.Vector3(...m.map(v => 1 / (v * .6 + l * .4))); }
  // the two that weigh most, into every mip
  function blend() { const o = Object.keys(caps).sort((a, b) => w[b] - w[a]), a = o[0], b = o[1] && w[o[1]] > .004 ? o[1] : a, wb = b === a ? 0 : w[b] / (w[a] + w[b]), u = mat.uniforms; u.tA.value = caps[a].tex.texture; u.tB.value = caps[b].tex.texture; u.uA.value.copy(caps[a].g).multiplyScalar(1 - wb); u.uB.value.copy(caps[b].g).multiplyScalar(wb); const rt = R.getRenderTarget();
    for (let l = 0; l < mips; l++) { u.uL.value = l; cc.activeMipmapLevel = l; out.viewport.set(0, 0, out.width >> l, out.width >> l); cc.update(R, boxM); } out.viewport.set(0, 0, out.width, out.width); R.setRenderTarget(rt); }
  function want(id) { const o = {}; if (id === 'engine') { const k = 1 - st.amber; o.engine = 1 - k; o.engineRed = k; } else if (id === 'bridge') { o.bridge = 1 - st.dawn; o.bridgeGold = st.dawn; } else o[id] = 1; return o; }
  let last = '', skip = 0;
  return {
    async capture(tick = async () => {}) {
      const save = { ...st }, pos = G.camera.position.clone(); full();
      for (const k in SPOTS) {
        if (k === 'engine') set.setEngines(1, true); if (k === 'engineRed') set.setEngines(0, true); if (k === 'bridge') set.setDawn(0); if (k === 'bridgeGold') set.setDawn(1); G.camera.position.fromArray(SPOTS[k]); G.camera.updateMatrixWorld(); refresh(); zones.update(0, true); refresh(); full(); const undo = zones.showGroup(set.group);
        const was = hide.map(m => m.visible), rw = U.uTier.value.w; hide.forEach(m => { m.visible = false; }); U.uCheap.value = 1; U.uTier.value.w = 0; U.uVM.value = 0; cube.position.fromArray(SPOTS[k]);
        // CubeCamera renders six times with different cameras; keep view->world in sync through a hook on each face camera
        scene.add(cube); cube.updateMatrixWorld(true); const old = scene.onBeforeRender; scene.onBeforeRender = (r, s, c) => { U.uToWorld.value.copy(c.matrixWorld); }; cube.update(R, scene); scene.onBeforeRender = old; scene.remove(cube);
        hide.forEach((m, i) => { m.visible = was[i]; }); undo(); U.uCheap.value = 0; U.uTier.value.w = rw; const g = gain(); caps[k]?.tex.dispose(); caps[k] = { tex: pm.fromCubemap(cubeRT.texture), g }; await tick();
      }
      set.setEngines(save.engines, true); set.setDawn(save.dawn); G.camera.position.copy(pos); G.camera.updateMatrixWorld(); refresh(); zones.update(0, true); refresh(); last = ''; this.update(0, true);
    },
    update(dt, now) { const o = want(zones.zone.id), k = now ? 1 : 1 - Math.exp(-3 * dt); let key = ''; for (const c in caps) { w[c] = (w[c] || 0) + ((o[c] || 0) - (w[c] || 0)) * k; key += Math.round(w[c] * 60) + ','; } if (key !== last && Object.keys(caps).length && (now || ++skip % 2 === 0)) { last = key; blend(); } },
    caps, w,
  };
}
