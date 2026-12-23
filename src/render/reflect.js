import * as THREE from 'three';
import { drawFS, fsMat } from './rain.js';
// Planar mirror of the wet ground at half resolution, plus a vertically smeared copy that turns lamps into long streaks on damp asphalt.
export function createReflection(G, U) {
  const R = G.renderer, o = { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter };
  const rt = new THREE.WebGLRenderTarget(4, 4, { ...o, depthBuffer: true }), a = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }), b = new THREE.WebGLRenderTarget(4, 4, { ...o, depthBuffer: false });
  U.uRefl.value = rt.texture; U.uReflB.value = b.texture; const cam = new THREE.PerspectiveCamera(), bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1), pl = new THREE.Plane(), v4 = new THREE.Vector4(), q = new THREE.Vector4(), mir = new THREE.Matrix4().makeScale(1, -1, 1), flipY = new THREE.Matrix4().makeScale(1, -1, 1);
  const blur = fsMat(/* glsl */`uniform sampler2D tD; uniform vec2 uS; uniform float uL, uBias; varying vec2 vUv; void main(){ vec3 c = vec3(0.); float w = 0.; for (int i = -6; i <= 6; i++) { float x = float(i) / 6., g = exp(-x * x * 2.2); vec2 uv = vUv + uS * (x - uBias); /* slightly biased */ if (uv.y > 1.) continue; c += min(textureLod(tD, uv, uL).rgb, vec3(90.)) * g; w += g; } gl_FragColor = vec4(c / max(w, .001), 1.); }`, { tD: { value: null }, uS: { value: new THREE.Vector2() }, uL: { value: 0 }, uBias: { value: .1 } });
  let on = true; const hide = [], was = [], lod = []; // lod: [mesh, full geometry, light geometry]
  // Puddles are rippled and half resolution: leave out what nobody can make out in them, borrow the light container model, drop far bodies.
  const SKIP = /razor|_decal|_rubber|_tarp|_wrap|_wood|backdrop_c40l|^ware_|^(yard|gate|canyon|quay).*_steel|^back.*(steel|concrete|paint)|^hole_|casing/;
  function slim(root) { const by = {}; root.traverse(o => { if (o.isMesh) { by[o.name] = o; if (SKIP.test(o.name) && !hide.includes(o)) hide.push(o); } }); for (const n in by) { const m = /^yard_c40_(\d+)$/.exec(n), l = m && by['backdrop_c40l_' + m[1]]; if (l) lod.push([by[n], by[n].geometry, l.geometry]); } }
  return {
    rt, hide, slim, lod, uMir: null, setOn(v) { on = v; U.uTier.value.w = v ? 1 : 0; }, resize(w, h, k) { rt.setSize(Math.max(8, w * k | 0), Math.max(8, h * k | 0)); a.setSize(Math.max(8, w * .25 | 0), Math.max(8, h * .25 | 0)); b.setSize(Math.max(8, w * .25 | 0), Math.max(8, h * .25 | 0)); },
    render() {
      if (!on) return; const C = G.camera; // mirror across y=0: flip world, then flip the image so winding stays correct
      cam.matrixAutoUpdate = false; cam.matrixWorldAutoUpdate = false; cam.matrixWorld.copy(mir).multiply(C.matrixWorld).multiply(flipY); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); cam.projectionMatrix.copy(C.projectionMatrix); cam.far = C.far;
      // oblique near plane at y = 0.01 so nothing below the ground leaks in
      pl.normal.set(0, 1, 0); pl.constant = -.005; pl.applyMatrix4(cam.matrixWorldInverse); v4.set(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant); const P = cam.projectionMatrix.elements; q.set((Math.sign(v4.x) + P[8]) / P[0], (Math.sign(v4.y) + P[9]) / P[5], -1, (1 + P[10]) / P[14]); v4.multiplyScalar(2 / v4.dot(q)); P[2] = v4.x; P[6] = v4.y; P[10] = v4.z + 1; P[14] = v4.w; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
      U.uReflM.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).premultiply(bias); U.uToWorld.value.copy(cam.matrixWorld); U.uCheap.value = 1; if (this.uMir) this.uMir.value = 1; for (let i = 0; i < hide.length; i++) { was[i] = hide[i].visible; hide[i].visible = false; } for (let i = 0; i < lod.length; i++) lod[i][0].geometry = lod[i][2];
      R.setRenderTarget(rt); R.render(G.scene, cam); for (let i = 0; i < hide.length; i++) hide[i].visible = was[i]; for (let i = 0; i < lod.length; i++) lod[i][0].geometry = lod[i][1]; U.uCheap.value = 0; if (this.uMir) this.uMir.value = 0;
      blur.uniforms.tD.value = rt.texture; blur.uniforms.uL.value = 2.2; blur.uniforms.uS.value.set(0, .26); drawFS(R, a, blur); blur.uniforms.tD.value = a.texture; blur.uniforms.uL.value = 0; blur.uniforms.uS.value.set(.003, .048); drawFS(R, b, blur);
    },
  };
}
