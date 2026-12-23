import * as THREE from 'three';
import { drawFS, fsMat } from './rain.js';
import { NL, GRID } from './lightdefs.js';
import { NF } from './shader.js';
const HF = THREE.HalfFloatType, V2 = () => ({ value: new THREE.Vector2() }), T = () => ({ value: null });
const DEP = `uniform highp sampler2D tDepth; uniform vec2 uNF; float lin(float z){ return uNF.x * uNF.y / (uNF.y - z * (uNF.y - uNF.x)); }`;
export function createPost(G, U) {
  const R = G.renderer, rt = (o = {}) => new THREE.WebGLRenderTarget(4, 4, { type: HF, depthBuffer: false, ...o });
  const depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType); const world = rt({ depthBuffer: true, depthTexture, samples: 4 }), view = rt({ depthBuffer: true, samples: 4 }), vol = [rt(), rt()], ao = [rt({ type: THREE.UnsignedByteType }), rt({ type: THREE.UnsignedByteType })], NB = 6, dn = Array.from({ length: NB }, () => rt()), up = Array.from({ length: NB - 1 }, () => rt()), ana = [rt(), rt()];
  const uNF = { value: new THREE.Vector2(.05, 400) }, uP = { value: new THREE.Vector4() }, uRot = { value: new THREE.Matrix4() }, pick = {}; for (const k of ['uLP', 'uLD', 'uLC', 'uLS', 'uSM', 'uDynW', 'uFP', 'uFC', 'uGrid', 'uShadow', 'uNoise', 'uTime']) pick[k] = U[k];
  // ---- volumetric in-scattering: fog and rain lit by the real lights through the real shadow maps ----
  const mVol = fsMat(/* glsl */`${DEP} uniform vec4 uP; uniform mat4 uRot; uniform vec4 uLP[${NL}], uLD[${NL}], uLC[${NL}], uLS[${NL}], uFP[${NF}], uFC[${NF}]; uniform mat4 uSM[16]; uniform vec3 uDynW; uniform sampler2D uGrid, uNoise; uniform highp sampler2DShadow uShadow; uniform float uTime, uSteps; varying vec2 vUv;
    float tile(int t, vec3 p){ vec4 q = uSM[t] * vec4(p, 1.); q.xyz /= q.w; if (q.w <= 0. || any(greaterThan(abs(q.xy - .5), vec2(.498)))) return 1.; return textureLod(uShadow, vec3((q.xy + vec2(float(t & 3), float(t >> 2))) * .25, q.z - .0002), 0.); }
    void main(){ float z = lin(textureLod(tDepth, vUv, 0.).r); vec3 vd = vec3((vUv.x * 2. - 1.) * uP.x, (vUv.y * 2. - 1.) * uP.y, -1.); float il = length(vd); vec3 rd = normalize(mat3(uRot) * vd), ro = uRot[3].xyz; float D = min(z * il, 62.);
      float j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056,.00583715)))); vec3 S = vec3(0.); float n = uSteps, prev = 0., tr = 1.;
      for (float i = 0.; i < n; i++) { float u = (i + j) / n, t = D * u * mix(u, 1., .35), dt = t - prev; prev = t; vec3 p = ro + rd * t; if (p.y < -2.5) break;
        float dens = (.0065 + .012 * exp(-max(p.y, 0.) * .30)) * (.45 + 1.1 * textureLod(uNoise, p.xz * .021 + p.y * .03 + uTime * vec2(.006, .003), 0.).r); vec3 L = vec3(0.);
        ivec2 cell = clamp(ivec2(floor((p.xz - vec2(${GRID.o[0]}.,${GRID.o[1]}.)) / ${GRID.cell}.)), ivec2(0), ivec2(${GRID.w - 1}, ${GRID.h - 1})); vec4 g = texelFetch(uGrid, ivec2(cell.x * ${GRID.k}, cell.y), 0) * 255.;
        for (int k = 0; k < 4; k++) { int a = int(g[k] + .5); if (a >= ${NL}) break; vec3 tl = uLP[a].xyz - p; float d2 = dot(tl, tl), d = sqrt(d2), r = uLP[a].w; if (d > r) continue; tl /= d; float w = 1. - d2 * d2 / (r * r * r * r), s = smoothstep(uLD[a].w, uLC[a].w, -dot(tl, uLD[a].xyz)); if (s < .002) continue; int ti = int(uLS[a].x); float sh = ti >= 0 ? tile(ti, p) : 1.; if (sh > 0. && uLS[a].y >= 0.) sh = min(sh, mix(1., tile(int(uLS[a].y), p), uDynW[int(uLS[a].y) - 13]));
          float c = dot(rd, tl), ph = .034 + .07 * pow(max(c, 0.), 3.) + .17 * pow(max(c, 0.), 14.); L += uLC[a].rgb * uLS[a].z * s * w * w * sh * ph / (d2 + 1.6); }
        for (int k = 0; k < ${NF}; k++) if (uFC[k].w > 0.) { vec3 tl = uFP[k].xyz - p; L += uFC[k].rgb * .07 / (dot(tl, tl) + .8); }
        S += L * dens * dt * tr; tr *= exp(-dens * dt); }
      gl_FragColor = vec4(min(S, vec3(12.)), z); }`, { ...pick, tDepth: { value: depthTexture }, uNF, uP, uRot, uSteps: { value: 14 } });
  const mVolB = fsMat(`uniform sampler2D tD; uniform vec2 uS; varying vec2 vUv; void main(){ vec4 c = textureLod(tD, vUv, 0.); vec3 s = c.rgb * .3; float w = .3; for (int i = -3; i <= 3; i++) { if (i == 0) continue; vec4 q = textureLod(tD, vUv + uS * float(i), 0.); float g = exp(-float(i * i) * .16) * .3 * exp(-abs(q.a - c.a) / (.08 * c.a + .12)); s += q.rgb * g; w += g; } gl_FragColor = vec4(s / w, c.a); }`, { tD: T(), uS: V2() });
  // ---- SSAO, half res: spiral obscurance with normals from depth ----
  const mAO = fsMat(/* glsl */`${DEP} uniform vec4 uP; uniform vec2 uPx; uniform float uN; varying vec2 vUv; vec3 pos(vec2 uv){ float z = lin(textureLod(tDepth, uv, 0.).r); return vec3((uv * 2. - 1.) * uP.xy, -1.) * z; }
    void main(){ vec3 p = pos(vUv); float z = -p.z; if (z > 70.) { gl_FragColor = vec4(1.); return; } vec3 a = pos(vUv + vec2(uPx.x, 0.)) - p, b = p - pos(vUv - vec2(uPx.x, 0.)), c = pos(vUv + vec2(0., uPx.y)) - p, d = p - pos(vUv - vec2(0., uPx.y)); vec3 n = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(d.z) ? c : d));
      float ph = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056,.00583715)))) * 6.2832, R = .75, o = 0.; vec2 sr = R / (z * uP.xy) * .5; sr = min(sr, vec2(.16)); 
      for (float i = 0.; i < uN; i++) { float r = (i + .5) / uN, t = i * 2.399963 * 1.7 + ph; vec3 v = pos(vUv + vec2(cos(t), sin(t)) * r * sr) - p; float vv = dot(v, v), vn = dot(v, n) - .012 * z * .35 - .01; float f = max(R * R - vv, 0.) / (R * R); o += f * f * max(vn / (sqrt(vv) + .06), 0.); }
      float k = clamp(1. - o * 2.6 / uN, 0., 1.); gl_FragColor = vec4(mix(k, 1., smoothstep(40., 70., z)), fract(z / 64. * 16.), z / 80., 1.); }`, { tDepth: { value: depthTexture }, uNF, uP, uPx: V2(), uN: { value: 9 } });
  const mAOB = fsMat(`uniform sampler2D tD; uniform vec2 uS; varying vec2 vUv; void main(){ vec3 c = texture2D(tD, vUv).rgb; float s = c.r, w = 1.; for (int i = -2; i <= 2; i++) { if (i == 0) continue; vec3 q = texture2D(tD, vUv + uS * float(i)).rgb; float g = max(0., 1. - abs(q.b - c.b) * 60.); s += q.r * g; w += g; } gl_FragColor = vec4(s / w, c.g, c.b, 1.); }`, { tD: T(), uS: V2() });
  // ---- bloom ----
  const COMP = /* glsl */`uniform sampler2D tW, tV, tVol, tAO; uniform float uAO, uAds, uAsp; float swSight(vec2 uv){ vec2 q = (uv - .5) * vec2(uAsp, 1.); return 1. - .7 * uAds * smoothstep(.17, .10, length(q)); } // aiming thins the fog inside the sight
    #ifdef SW_FINE
    ${DEP}
    // depth-aware upsample of the quarter-res fog: keeps thin beams from picking up the fog behind them in steps
    vec3 fogUp(vec2 uv){ float z = lin(textureLod(tDepth, uv, 0.).r); vec2 sz = vec2(textureSize(tVol, 0)), p = uv * sz - .5, f = fract(p); ivec2 b = ivec2(floor(p)), hi = ivec2(sz) - 1; vec3 s = vec3(0.); float w = 0.;
      for (int i = 0; i < 4; i++) { ivec2 o = ivec2(i & 1, i >> 1); vec4 q = texelFetch(tVol, clamp(b + o, ivec2(0), hi), 0); vec2 m = mix(1. - f, f, vec2(o)); float g = (m.x * m.y + .02) / (.02 + abs(q.a - z) / z); s += q.rgb * g; w += g; } return s / w; }
    #else
    vec3 fogUp(vec2 uv){ return textureLod(tVol, uv, 0.).rgb; }
    #endif
    vec3 comp(vec2 uv, vec2 ca){ vec3 w = ca.x == 0. && ca.y == 0. ? texture2D(tW, uv).rgb : vec3(texture2D(tW, uv + ca).r, texture2D(tW, uv).g, texture2D(tW, uv - ca).b); float a = mix(1., texture2D(tAO, uv).r, uAO); float l = dot(w, vec3(.3,.6,.1)); w *= mix(a, 1., clamp(l * 1.1, 0., .8)); w += fogUp(uv) * swSight(uv); vec4 v = texture2D(tV, uv); return w * (1. - clamp(v.a, 0., 1.)) + v.rgb; }`;
  const cu = { tW: { value: world.texture }, tV: { value: view.texture }, tVol: { value: vol[0].texture }, tAO: { value: ao[0].texture }, uAO: { value: 1 }, uAds: { value: 0 }, uAsp: { value: 1.78 } };
  const mPre = fsMat(`${COMP} uniform vec2 uPx; varying vec2 vUv; void main(){ vec3 s = vec3(0.); float w = 0.; for (int i = 0; i < 4; i++) { vec3 c = min(comp(vUv + uPx * (vec2(float(i & 1), float(i >> 1)) * 2. - 1.) , vec2(0.)), vec3(30.)); float k = 1. / (1. + max(c.r, max(c.g, c.b)) * .35); s += c * k; w += k; } gl_FragColor = vec4(s / w, 1.); }`, { ...cu, uPx: V2() });
  const mDn = fsMat(`uniform sampler2D tD; uniform vec2 uPx; varying vec2 vUv; void main(){ vec2 h = uPx; vec3 a = texture2D(tD, vUv).rgb * .5; for (int i = 0; i < 4; i++) a += texture2D(tD, vUv + h * (vec2(float(i & 1), float(i >> 1)) * 2. - 1.)).rgb * .125; gl_FragColor = vec4(a, 1.); }`, { tD: T(), uPx: V2() });
  const mUp = fsMat(`uniform sampler2D tD, tE; uniform vec2 uPx; uniform float uK; varying vec2 vUv; void main(){ vec3 a = texture2D(tD, vUv).rgb * .25; a += (texture2D(tD, vUv + uPx * vec2(1.,0.)).rgb + texture2D(tD, vUv - uPx * vec2(1.,0.)).rgb + texture2D(tD, vUv + uPx * vec2(0.,1.)).rgb + texture2D(tD, vUv - uPx * vec2(0.,1.)).rgb) * .125; a += (texture2D(tD, vUv + uPx).rgb + texture2D(tD, vUv - uPx).rgb + texture2D(tD, vUv + uPx * vec2(1.,-1.)).rgb + texture2D(tD, vUv + uPx * vec2(-1.,1.)).rgb) * .0625; gl_FragColor = vec4(mix(texture2D(tE, vUv).rgb, a, uK), 1.); }`, { tD: T(), tE: T(), uPx: V2(), uK: { value: .62 } });
  const mAna = fsMat(`uniform sampler2D tD; uniform float uS, uTh; varying vec2 vUv; void main(){ vec3 c = vec3(0.); float w = 0.; for (int i = -7; i <= 7; i++) { float x = float(i), g = exp(-abs(x) * .33); c += max(texture2D(tD, vUv + vec2(x * uS, 0.)).rgb - uTh, 0.) * g; w += g; } gl_FragColor = vec4(c / w, 1.); }`, { tD: T(), uS: { value: 0 }, uTh: { value: 0 } });
  // ---- final: lens rain, chromatic aberration, bloom, filmic curve, grade, vignette, grain, sRGB ----
  const mFin = fsMat(/* glsl */`#define SW_FINE
${COMP} uniform sampler2D tB, tA, uNoise; uniform vec2 uRes, uSrc; uniform float uTime, uExp, uLens, uHurt, uSharp; varying vec2 vUv;
    vec3 curve(vec3 x){ x = max(x, 0.); return (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); }
    vec2 drops(vec2 uv, float t, out float m){ vec2 a = vec2(uRes.x / uRes.y, 1.); m = 0.; vec2 o = vec2(0.); for (int k = 0; k < 2; k++) { float s = k == 0 ? 5. : 9.; vec2 p = uv * a * s; p.y += k == 0 ? t * .05 : 0.; vec2 c = floor(p), f = fract(p) - .5; vec4 r = fract(sin(vec4(dot(c, vec2(12.9, 78.2)), dot(c, vec2(39.3, 11.1)), dot(c, vec2(73.1, 52.2)), dot(c, vec2(27.6, 57.5))) + float(k) * 3.) * 43758.5); float life = fract(t * (.05 + .06 * r.z) + r.w), on = step(.80, r.x) * smoothstep(0., .04, life) * smoothstep(1., .45, life); vec2 q = f - (r.yz - .5) * .6; q.y *= .8; float rad = .05 + .10 * r.w, d = length(q); float h = smoothstep(rad, rad * .3, d) * on; o -= q * h * (k == 0 ? .30 : .2); m = max(m, h); } return o; }
    void main(){ vec2 uv = vUv, c = uv - .5; float m = 0.; if (uLens > .01) { vec2 o = drops(uv, uTime, m); uv += o * uLens; } float r2 = dot(c, c); vec2 ca = c * r2 * .0052;
      vec3 col = comp(uv, ca); if (uSharp > .01) { vec2 px = 1. / uSrc; vec3 bl = (texture2D(tW, uv + vec2(px.x, 0.)).rgb + texture2D(tW, uv - vec2(px.x, 0.)).rgb + texture2D(tW, uv + vec2(0., px.y)).rgb + texture2D(tW, uv - vec2(0., px.y)).rgb) * .25, ce = texture2D(tW, uv).rgb; col += clamp(ce - bl, -.06 * (ce + .05), .06 * (ce + .05) * 4.) * uSharp * (1. - texture2D(tV, uv).a); }
      vec3 b = texture2D(tB, uv).rgb, a = texture2D(tA, uv).rgb; col = mix(col, b, .085 + .05 * m) + b * .035 + a * vec3(.35, .62, 1.) * .16;
      { float k = 1. - swSight(uv); vec3 lo = b; col = max(mix(col, col + (col - lo) * .8 - lo * .12, k), col * .35); } /* local contrast in the sight */ col *= uExp; float v = 1. - smoothstep(.12, .78, r2 * 1.35) * .52; col *= v;
      // grade: pull highlights amber, shadows navy/teal, keep a readable floor
      vec3 t = curve(col * .92); float l = dot(t, vec3(.2126,.7152,.0722)); t = mix(vec3(l), t, 1.12); t *= mix(vec3(.90,1.01,1.07), vec3(1.05,1.,.93), smoothstep(.05, .62, l)); t = max(t, 0.); t += vec3(.0030,.0072,.0100) * (1. - smoothstep(0., .22, l));
      t = mix(t, t * vec3(1.25,.42,.36) + vec3(.05,0.,0.) * r2, uHurt * smoothstep(.05, .5, r2));
      t = mix(t * 12.92, 1.055 * pow(max(t, 1e-5), vec3(1. / 2.4)) - .055, step(.0031308, t)); vec2 np = gl_FragCoord.xy / 256. + fract(uTime * vec2(7.13, 3.71)) * 3.; float g = texture2D(uNoise, np).a - .5; t += g * (.030 - .018 * l) ; gl_FragColor = vec4(t, 1.); }`,
    { ...cu, tDepth: { value: depthTexture }, uNF, tB: { value: up[0].texture }, tA: { value: ana[1].texture }, uNoise: U.uNoise, uRes: V2(), uSrc: V2(), uTime: U.uTime, uExp: { value: 1.42 }, uLens: { value: .5 }, uHurt: { value: 0 }, uSharp: { value: 0 } });
  const cfg = { ao: 9, vol: 14, volRes: .25 }; let W = 4, H = 4, hurt = 0; const white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
  const px = (m, k, r) => m.uniforms[k].value.set(1 / r.width, 1 / r.height);
  return {
    world, view, cfg, fin: mFin,
    resize(w, h, s, samples) {
      W = Math.max(16, Math.round(w * s)); H = Math.max(16, Math.round(h * s)); for (const t of [world, view]) { if (t.samples !== samples) { t.samples = samples; t.dispose(); } t.setSize(W, H); }
      const hw = W >> 1, hh = H >> 1; ao.forEach(t => t.setSize(hw, hh)); vol.forEach(t => t.setSize(Math.max(8, W * cfg.volRes | 0), Math.max(8, H * cfg.volRes | 0))); let a = hw, b = hh; for (let i = 0; i < NB; i++) { dn[i].setSize(Math.max(2, a), Math.max(2, b)); if (i < NB - 1) up[i].setSize(Math.max(2, a), Math.max(2, b)); a >>= 1; b >>= 1; } ana.forEach(t => t.setSize(dn[2].width, dn[2].height)); mFin.uniforms.uRes.value.set(w, h); mFin.uniforms.uSrc.value.set(W, H); mFin.uniforms.uSharp.value = s < .98 ? .55 : .12;
    },
    get size() { return [W, H]; },
    // world depth effects: call after the world pass, before the viewmodel
    effects() {
      const C = G.camera; uP.value.set(1 / C.projectionMatrix.elements[0], 1 / C.projectionMatrix.elements[5], 0, 0); uNF.value.set(C.near, C.far); uRot.value.copy(C.matrixWorld);
      if (cfg.vol) { mVol.uniforms.uSteps.value = cfg.vol; drawFS(R, vol[0], mVol); mVolB.uniforms.tD.value = vol[0].texture; mVolB.uniforms.uS.value.set(1 / vol[0].width, 0); drawFS(R, vol[1], mVolB); mVolB.uniforms.tD.value = vol[1].texture; mVolB.uniforms.uS.value.set(0, 1 / vol[0].height); drawFS(R, vol[0], mVolB); }
      if (cfg.ao) { mAO.uniforms.uN.value = cfg.ao; px(mAO, 'uPx', world); drawFS(R, ao[0], mAO); mAOB.uniforms.tD.value = ao[0].texture; mAOB.uniforms.uS.value.set(1.4 / ao[0].width, 0); drawFS(R, ao[1], mAOB); mAOB.uniforms.tD.value = ao[1].texture; mAOB.uniforms.uS.value.set(0, 1.4 / ao[0].height); drawFS(R, ao[0], mAOB); cu.tAO.value = ao[0].texture; } else cu.tAO.value = white;
    },
    finish(dt, lens) {
      px(mPre, 'uPx', world); drawFS(R, dn[0], mPre); for (let i = 1; i < NB; i++) { mDn.uniforms.tD.value = dn[i - 1].texture; px(mDn, 'uPx', dn[i - 1]); drawFS(R, dn[i], mDn); }
      for (let i = NB - 2; i >= 0; i--) { mUp.uniforms.tD.value = i === NB - 2 ? dn[NB - 1].texture : up[i + 1].texture; mUp.uniforms.tE.value = dn[i].texture; px(mUp, 'uPx', dn[i + 1]); drawFS(R, up[i], mUp); }
      mAna.uniforms.tD.value = dn[2].texture; mAna.uniforms.uS.value = 1.6 / dn[2].width; mAna.uniforms.uTh.value = 1.6; drawFS(R, ana[0], mAna); mAna.uniforms.tD.value = ana[0].texture; mAna.uniforms.uS.value = 5.5 / dn[2].width; mAna.uniforms.uTh.value = 0; drawFS(R, ana[1], mAna);
      const P = G.player, f = mFin.uniforms; cu.uAds.value = P.ads || 0; cu.uAsp.value = W / H; f.uLens.value = lens; hurt += ((P.alive ? Math.max(0, 1 - P.health / 55) : 1) - hurt) * Math.min(1, dt * 5); f.uHurt.value = hurt; drawFS(R, null, mFin);
    },
    calls: () => 6 + NB * 2 + (cfg.vol ? 3 : 0) + (cfg.ao ? 3 : 0),
  };
}
