import * as THREE from 'three';
import { NL, NTILE, GRID, GI } from './lightdefs.js';
// Shared uniforms (live objects: every hooked material points at the same values) and the GLSL that replaces three's light loop.
export const NF = 4; // pooled flash lights
export function createUniforms() {
  const v = (...a) => new THREE.Vector4(...a), f = n => new Float32Array(n);
  return {
    uToWorld: { value: new THREE.Matrix4() }, uVM: { value: 0 }, uTime: { value: 0 }, uCheap: { value: 0 },
    uLP: { value: f(NL * 4) }, uLD: { value: f(NL * 4) }, uLC: { value: f(NL * 4) }, uLS: { value: f(NL * 4) }, uSM: { value: f(NTILE * 16) }, uDynW: { value: new THREE.Vector3() },
    uShadow: { value: null }, uGI: { value: null }, uGrid: { value: null }, uRainH: { value: null }, uNoise: { value: null },
    uFP: { value: f(NF * 4) }, uFC: { value: f(NF * 4) }, uVD: { value: f(12) }, uVC: { value: f(12) },
    uSky: { value: new THREE.Vector3(.135, .235, .275) }, uBolt: { value: v(.3, .8, -.5, 0) }, uFog: { value: v(.0046, .0068, .16, 1) }, // base density, ground density, falloff, amount
    uTier: { value: v(8, 4, 1, 1) }, // max lights per pixel, shadow taps, wet detail, planar reflection on
    uRefl: { value: null }, uReflB: { value: null }, uReflM: { value: new THREE.Matrix4() }, uPud: { value: null }, uPudR: { value: v(-30, -50, 60, 104) }, uWet: { value: 1 }, uEnvK: { value: 1 },
  };
}
// haze colour by direction; the sky, the fog and the fallback reflection all use this, so silhouettes dissolve into the same light
export const HAZE = /* glsl */`
uniform vec4 uBolt;
vec3 swHaze(vec3 d){
  float up = max(d.y, 0.), h = exp(-up * 5.5);
  vec3 c = mix(vec3(.006,.0145,.020), vec3(.012,.029,.036), h);
  vec2 q = normalize(d.xz + 1e-5);
  float n = max(dot(q, vec2(.10,-.995)), 0.), a = max(dot(q, vec2(-.62,-.784)), 0.), s = max(dot(q, vec2(.5,.866)), 0.), e = max(dot(q, vec2(.86,-.5)), 0.);
  c += h * h * (vec3(.022,.055,.064) * pow(n, 7.) + vec3(.080,.038,.014) * pow(a, 12.) + vec3(.066,.036,.018) * pow(s, 4.) + vec3(.02,.045,.052) * pow(e, 5.));
  return c + uBolt.w * vec3(.16,.2,.26) * (.35 + .65 * h);
}`;
const PARS = /* glsl */`
#define NL ${NL}
#define NF ${NF}
uniform mat4 uToWorld; uniform float uVM, uTime, uCheap, uWet, uEnvK; uniform vec4 uLP[NL], uLD[NL], uLC[NL], uLS[NL]; uniform mat4 uSM[${NTILE}]; uniform vec3 uDynW, uSky;
uniform highp sampler2DShadow uShadow; uniform highp sampler3D uGI; uniform sampler2D uGrid, uRainH, uNoise; uniform vec4 uFP[NF], uFC[NF], uVD[3], uVC[3], uFog, uTier;
#if defined(SW_GROUND) || defined(SW_WATER)
uniform sampler2D uRefl, uReflB; uniform mat4 uReflM;
#endif
#ifdef SW_GROUND
uniform sampler2D uPud; uniform vec4 uPudR;
#endif
${HAZE}
float swIGN(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056,.00583715)))); }
float swHash(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float swTile(int t, vec3 p, float rad, int taps){
  vec4 c = uSM[t] * vec4(p, 1.); if (c.w <= 0.) return 1.; c.xyz /= c.w; if (any(greaterThan(abs(c.xyz - .5), vec3(.5)))) return 1.;
  vec2 o = vec2(float(t & 3), float(t >> 2)); vec2 lo = o * .25 + .0006, hi = o * .25 + .2494, uv = (c.xy + o) * .25; float z = c.z - .00012;
  if (taps <= 1) return texture(uShadow, vec3(clamp(uv, lo, hi), z));
  float ph = swIGN(gl_FragCoord.xy) * 6.2832, s = 0.;
  for (int i = 0; i < taps; i++) { float r = sqrt((float(i) + .5) / float(taps)) * rad, a = float(i) * 2.399963 + ph; s += texture(uShadow, vec3(clamp(uv + vec2(cos(a), sin(a)) * r, lo, hi), z)); }
  return s / float(taps);
}
// hard limits: one static tile + at most one dynamic tile per light
float swStat = 1.; // static part of the last shadow lookup
float swShadow(int i, vec3 wp, vec3 gn, float d){
  vec4 s = uLS[i]; swStat = 1.; if (s.x < 0.) return 1.; int taps = uCheap > .5 ? 1 : int(uTier.y); float tx = d * s.w;
  vec3 p = wp + gn * (.012 + tx * 1.7); float r = .00028 * (1. + 9. / (d + 2.));
  float v = swTile(int(s.x), p, r, taps); swStat = v;
  if (s.y >= 0. && v > .01 && uCheap < .5) v = min(v, mix(1., swTile(int(s.y), wp + gn * (.01 + tx), r * 1.3, taps), uDynW[int(s.y) - 13]));
  return v;
}
float swAtten(int i, vec3 toL, float d2, float d){
  vec4 D = uLD[i]; float R = uLP[i].w; if (d > R) return 0.;
  float c = -dot(toL, D.xyz), s = smoothstep(D.w, uLC[i].w, c), w = d2 / (R * R); w = 1. - w * w; return s * w * w / (d2 + .3);
}
ivec2 swCell(vec3 wp){ return clamp(ivec2(floor((wp.xz - vec2(${GRID.o[0]}.,${GRID.o[1]}.)) / ${GRID.cell}.)), ivec2(0), ivec2(${GRID.w - 1}, ${GRID.h - 1})); }
vec4 swProbe(vec3 wp, vec3 n, out vec3 L1){
  vec3 g = (wp + n * .55 - vec3(${GI.o[0]}., ${GI.o[1]}, ${GI.o[2]}.)) / vec3(${GI.s[0]}., ${GI.s[1]}, ${GI.s[2]}.) + .5;
  float ny = ${GI.n[1]}., y = clamp(g.y, .5, ny - .5); vec2 uv = g.xz / vec2(${GI.n[0]}., ${GI.n[2]}.);
  L1 = texture(uGI, vec3(uv, (y + ny) / (2. * ny))).xyz; return max(texture(uGI, vec3(uv, y / (2. * ny))), 0.);
}
float swExposed(vec3 wp, vec3 n){ return smoothstep(-.32, -.04, wp.y + max(n.y, 0.) * .1 - texture(uRainH, (wp.xz + n.xz * .14 + vec2(32., 54.)) / vec2(64., 112.)).r); }
// expanding drop rings, one hash cell per ring, no texture
vec2 swRipple(vec2 p, float t){
  vec2 r = vec2(0.);
  for (int k = 0; k < 2; k++) { vec2 q = p + float(k) * vec2(3.37, 7.91), c = floor(q), f = fract(q); float h = swHash(c + float(k) * 19.), T = t * (1.1 + h * .5) + h * 13., ph = fract(T); vec2 o = .3 + .4 * vec2(swHash(c + floor(T) * 1.7), swHash(c.yx + floor(T) * 2.3)) - f; float d = length(o) + 1e-4, w = (d - ph * .3) * 62.; r += o / d * sin(clamp(w, -9.42, 9.42)) * smoothstep(1., .0, ph) * step(d, .3); p *= 1.63; }
  return r;
}
float swFogAmt(vec3 a, vec3 b){ vec3 v = b - a; float d = length(v), k = uFog.z, dy = v.y; float ea = exp(-k * max(a.y, -2.)), eb = exp(-k * max(b.y, -2.)); float g = abs(dy) > .05 ? (ea - eb) / (k * dy) : ea; return (1. - exp(-(uFog.x * d + uFog.y * d * abs(g)))) * uFog.w; }
vec3 swF(vec3 f0, float vh){ return f0 + (1. - f0) * pow(1. - vh, 5.); }
`;
// wetness: runs after normal maps, before the BRDF setup
const WET = /* glsl */`
vec3 swP = (uToWorld * vec4(-vViewPosition, 1.)).xyz; mat3 swR = mat3(uToWorld); vec3 swGN = normalize(swR * nonPerturbedNormal), swWN = swR * normal; vec3 swEye = uToWorld[3].xyz; float swDist = length(vViewPosition);
float swPud = 0., swExp = 0., swAO = 1.;
if (uVM < .5) {
#ifdef SW_WATER
  { float t = uTime; vec2 p = swP.xz; vec2 a = texture(uNoise, p * .031 + t * vec2(.006,.011)).rg + texture(uNoise, p * .083 - t * vec2(.013,.007)).gr + .6 * texture(uNoise, p * .27 + t * vec2(-.02,.03)).rg + .35 * texture(uNoise, p * .71 + t * vec2(.05,-.04)).gr * smoothstep(40., 8., swDist) - 1.36;
    float far = 1. / (1. + swDist * .02); swWN = normalize(vec3(a.x * .52 * far, 1., a.y * .62 * far)); normal = normalize(swWN * swR); roughnessFactor = .07; diffuseColor.rgb = vec3(.004,.012,.015); swPud = 1.; swExp = 1.; }
#else
  #ifndef SW_NOWET
  swExp = swExposed(swP, swGN) * uWet;
  #endif
  #ifdef SW_GROUND
  { vec2 pu = (swP.xz - uPudR.xy) / uPudR.zw; vec4 pm = texture(uPud, pu); swAO = mix(1., pm.g, .85);
    float hgt = texture(uNoise, swP.xz * .61).g; float lvl = pm.r + (hgt - .5) * .22; swPud = smoothstep(.40, .58, lvl) * swExp; float damp = smoothstep(.0, .35, lvl) * swExp;
    float w = mix(.35, 1., swExp); diffuseColor.rgb *= mix(1., mix(.40, .26, swPud), w); float rg = roughnessFactor;
    roughnessFactor = mix(rg, mix(.20 + .20 * rg, .13 + .13 * rg, damp), w); roughnessFactor = mix(roughnessFactor, .045, swPud);
    vec3 fl = vec3(0., 1., 0.); if (uCheap < .5 && uTier.z > .5 && swDist < 26.) { vec2 rp = swRipple(swP.xz * 3.1, uTime) * (1. - smoothstep(10., 26., swDist)); fl.xz += rp * .075; }
    { vec2 gr = texture(uNoise, swP.xz * 1.7).ga + texture(uNoise, swP.zx * .43).bg - 1.; float nf = 1. / (1. + swDist * .06); swWN = normalize(swWN + vec3(gr.x, 0., gr.y) * .07 * nf * w); } // stone grain: breaks streaks into glints even where the normal map has mipped away
    fl.xz += (texture(uNoise, swP.xz * .35 + uTime * vec2(.02,.013)).rg - .5) * .014;
    swWN = normalize(mix(mix(swWN, vec3(0.,1.,0.), damp * .3 + .42 * w), normalize(fl), swPud)); normal = normalize(swWN * swR); }
  #else
  if (swExp > .01) {
    float up = smoothstep(.55, .85, swGN.y), por = (1. - metalnessFactor) * smoothstep(.25, .8, roughnessFactor), wet = swExp * (.62 + .38 * up);
    #ifdef SW_STATIC
    if (uCheap < .5 && uTier.z > .5 && swDist < 30.) {
      float side = abs(swGN.x) > abs(swGN.z) ? swP.z : swP.x, fade = 1. - smoothstep(16., 30., swDist);
      if (up < .9) { vec2 q = vec2(side * .72, swP.y * .055 + uTime * .035); vec4 n1 = texture(uNoise, q), n2 = texture(uNoise, vec2(side * 2.3, swP.y * .16 + uTime * .11)); // slow sheets + quick rivulets
        float m = smoothstep(.52, .66, n1.r) * .7 + smoothstep(.62, .74, n2.g) * .8; m *= fade * (1. - up); wet += m * .5 * swExp; vec3 tg = abs(swGN.x) > abs(swGN.z) ? vec3(0.,0.,1.) : vec3(1.,0.,0.); swWN = normalize(swWN + tg * (n2.g - .5) * m * .55); }
      if (up > .1) { vec2 rp = swRipple(swP.xz * 4.3, uTime); swWN = normalize(swWN + vec3(rp.x, 0., rp.y) * .10 * up * fade * swExp); }
      normal = normalize(swWN * swR);
    }
    #endif
    wet = min(wet, 1.); diffuseColor.rgb *= mix(1., .52, wet * por); roughnessFactor = mix(roughnessFactor, max(.09, roughnessFactor * mix(.62, .32, up)), wet);
  }
  #endif
#endif
}
`;
const LIGHTS = /* glsl */`
vec3 swV = normalize(swEye - swP); vec3 swL1; vec4 swA = swProbe(swP, swGN, swL1); float swLitS = .02, swLitD = .02;
#define SW_ADD(DIRW, COL) directLight.color = (COL); directLight.direction = normalize((DIRW) * swR); directLight.visible = true; RE_Direct(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
if (uVM > .5) {
#ifdef USE_CLEARCOAT
material.clearcoat *= .55; // the gun rig is brighter than the yard: keep rain beads from turning into glitter
#endif
for (int i = 0; i < 3; i++) { SW_ADD(uVD[i].xyz, uVC[i].rgb) }
  // weak shoulder fill, tinted and scaled by the nearest lamp, so the flank turned to the eye in a reload is dark but not black
  directLight.color = vec3(.40,.52,.58) + uVC[0].rgb * .12; directLight.direction = normalize(vec3(-.55,.62,.80)); RE_Direct(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight); }
else {
  ivec2 cell = swCell(swP); int left = uCheap > .5 ? 3 : int(uTier.x);
  for (int k = 0; k < ${GRID.k}; k++) { vec4 g = texelFetch(uGrid, ivec2(cell.x * ${GRID.k} + k, cell.y), 0) * 255.;
    for (int j = 0; j < 4; j++) { int i = int(g[j] + .5); if (i >= NL || left <= 0) { k = 9; break; } left--;
      vec3 tl = uLP[i].xyz - swP; float d2 = dot(tl, tl), d = sqrt(d2); tl /= d; float at = swAtten(i, tl, d2, d); if (at * uLC[i].x + at * uLC[i].y + at * uLC[i].z < .004) continue;
      float nl = max(dot(swWN, tl), dot(swGN, tl)); if (nl <= 0.) continue; float sh = swShadow(i, swP, swGN, d); { float e = at * dot(uLC[i].rgb, vec3(.33)); swLitS += e * swStat; swLitD += e * sh; } if (sh < .004) continue; SW_ADD(tl, uLC[i].rgb * at * sh) } }
}
for (int i = 0; i < NF; i++) { if (uFC[i].w <= 0.) continue; vec3 tl = uFP[i].xyz - swP; float d2 = dot(tl, tl), R = uFP[i].w; if (d2 > R * R) continue; float w = 1. - d2 / (R * R); tl /= sqrt(d2) + 1e-4; if (dot(swGN, tl) < -.2) continue; SW_ADD(tl, uFC[i].rgb * w * w / (d2 + .25)) }
if (uBolt.w > .001) { SW_ADD(normalize(uBolt.xyz), vec3(.75,.88,1.1) * uBolt.w * 3.2 * swA.w * swA.w) }
`;
const INDIRECT = /* glsl */`
{
  float lift = .55 + .45 * swGN.y; vec3 nn = swWN; vec3 E = swA.rgb * max(vec3(.12), vec3(1. + dot(swL1, nn))); vec3 S = uSky * swA.w * (.62 + .38 * nn.y) + uBolt.w * vec3(.5,.6,.75) * swA.w;
  irradiance += (E * .92 + S + vec3(.018,.028,.032)) * swAO;
  vec3 R = reflect(-swV, swWN); float ek = uEnvK * (1. + 1.7 * uVM), occ = clamp(dot(swA.rgb, vec3(.6)) + swA.w * 1.1 + .05, .16 * uVM, 1.3) * swAO;
  #if defined(USE_ENVMAP)
  vec3 rr = normalize(mix(R, swWN, material.roughness * material.roughness * material.roughness * material.roughness));
  radiance += textureLod(envMap, envMapRotation * rr, roughnessToMip(material.roughness)).rgb * ek * occ;
  #ifdef USE_CLEARCOAT
  { vec3 cr = reflect(-swV, swR * geometryClearcoatNormal); clearcoatRadiance += textureLod(envMap, envMapRotation * cr, roughnessToMip(material.clearcoatRoughness)).rgb * uEnvK * occ; }
  #endif
  #endif
  #if defined(SW_GROUND) || defined(SW_WATER)
  if (uTier.w > .5 && uCheap < .5) {
    // sharp mirror in standing water; on damp asphalt the vertically smeared copy, broken up by the stone grain
    vec4 c = uReflM * vec4(swP, 1.); vec2 uv = c.xy / c.w; vec2 dv = swWN.xz; float near = 1. / (1. + swDist * .12);
    #ifdef SW_WATER
    vec3 sharp = textureLod(uRefl, uv + dv * vec2(.10,.30) * (.35 + near), 1.5).rgb, soft = textureLod(uReflB, uv + dv * vec2(.12,.2), .5).rgb; vec3 pr = mix(sharp, soft, .55);
    #else
    vec2 side = normalize(vec2(-swV.z, swV.x) + 1e-5), fw = vec2(side.y, -side.x); vec2 sv = vec2(dot(dv, side), dot(dv, fw));
    vec3 soft = textureLod(uReflB, uv + sv * vec2(.13,.42), material.roughness * 2.2).rgb; vec3 sharp = min(textureLod(uRefl, uv + sv * vec2(.35,.9), .6).rgb, vec3(9.)); soft /= 1. + .9 * max(soft.r, max(soft.g, soft.b)); /* lit walls glow, lamps streak */ vec3 pr = mix(soft * 3.7, sharp * 1.15 + soft * .3, swPud);
    #endif
    vec2 eg = smoothstep(vec2(0.), vec2(.03), uv) * smoothstep(vec2(0.), vec2(.03), 1. - uv); radiance = mix(radiance, pr, eg.x * eg.y);
    #ifdef SW_WATER
    // open harbour: wave faces tipped to the horizon catch the city glow, and the lamps leave broken glints
    { vec3 q = reflect(-swV, swWN); radiance += swHaze(normalize(vec3(q.x, abs(q.y) * .6 + .01, q.z))) * 1.5;
      for (int i = 0; i < 13; i++) { vec3 tl = uLP[i].xyz - swP; float d2 = dot(tl, tl); vec3 h = normalize(tl / sqrt(d2) + swV); float nh = max(dot(swWN, h), 0.), q2 = nh * nh * (.0004 - 1.) + 1.; radiance += uLC[i].rgb / (d2 + 40.) * min(.0004 / (q2 * q2 * 3.14), 50.) * .03 * smoothstep(-.4, .4, -dot(tl / sqrt(d2), uLD[i].xyz)); } }
    #endif
  } else {
    vec3 q = normalize(vec3(R.x, abs(R.y) + .02, R.z)); radiance = mix(radiance, swHaze(q) * 1.6, .7) ;
    if (uCheap < .5) for (int i = 0; i < 13; i++) { vec3 tl = uLP[i].xyz - swP; float d2 = dot(tl, tl), d = sqrt(d2); if (uLC[i].x + uLC[i].y + uLC[i].z < .01) continue; tl /= d; vec3 h = normalize(tl + swV); float a = max(material.roughness, .12); a *= a; float nh = max(dot(swWN, h), 0.), q2 = nh * nh * (a * a - 1.) + 1.; radiance += uLC[i].rgb / (d2 + 20.) * min(a * a / (q2 * q2 * 3.14), 60.) * .02 * smoothstep(-.3, .5, -dot(tl, uLD[i].xyz)); }
  }
  #endif
  #ifndef SW_WATER
  // a body between lamp and ground also blocks the glow around the lamp: long shadows stay visible on wet asphalt
  if (uVM < .5) { float k = clamp(swLitD / swLitS, 0., 1.); k = mix(1., k, smoothstep(.03, .25, swLitS)); irradiance *= mix(.25, 1., k); radiance *= mix(.22, 1., k); }
  #endif
}
`;
const FOG = /* glsl */`
gl_FragColor.rgb = min(gl_FragColor.rgb, vec3(40.));
#if defined(STANDARD) && !defined(SW_WATER)
if (uVM > .5) { float e = 1. - abs(dot(normal, normalize(vViewPosition))); e *= e; gl_FragColor.rgb += (uVC[0].rgb * .09 + vec3(.02,.032,.038)) * e * e * e * smoothstep(.1, .8, normal.y) * metalnessFactor; } // narrow edge light on metal only, in the lamp's own colour
#endif
#ifdef USE_FOG
if (uVM < .5) { float f = swFogAmt(swEye, swP);
#ifndef SW_STATIC
  // characters: a cool wet rim that grows with distance, and less haze than the set, so they stay readable at 30 m
  { float far = smoothstep(8., 26., length(vViewPosition)), e = 1. - abs(dot(normal, normalize(vViewPosition))); f *= 1. - .55 * far; gl_FragColor.rgb = gl_FragColor.rgb * (1. - .6 * far) + vec3(.55, .72, .78) * e * e * far * .34; }
#endif
  gl_FragColor.rgb = mix(gl_FragColor.rgb, swHaze(-swV), f); }
#endif
`;
export function installHook(U) {
  THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG\n float fogFactor = 1. - exp(-fogDensity * vFogDepth); gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, fogFactor);\n#endif`; // unlit sprites: plain exponential
  const patch = (sh, m) => {
    const kind = m.userData.swKind || 'std'; for (const k in U) sh.uniforms[k] = U[k];
    const def = (kind === 'ground' ? '#define SW_GROUND\n' : kind === 'water' ? '#define SW_WATER\n' : '') + (m.userData.noWet ? '#define SW_NOWET\n' : '') + (m.userData.swStatic ? '#define SW_STATIC\n' : '');
    const rep = (a, b) => { if (!sh.fragmentShader.includes(a)) console.warn('render hook: missing', a, m.name); sh.fragmentShader = sh.fragmentShader.replace(a, () => b); };
    sh.fragmentShader = def + sh.fragmentShader; rep('#include <lights_pars_begin>', '#include <lights_pars_begin>\n' + PARS);
    rep('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + WET); rep('#include <lights_fragment_begin>', '#include <lights_fragment_begin>\n' + LIGHTS); rep('#include <lights_fragment_maps>', INDIRECT); rep('#include <fog_fragment>', FOG);
    // metalness is needed by the wet block, so it must be declared earlier than three does it: order is already roughness, metalness, normal
  };
  const key = m => 'sw' + (m.userData.swKind || '') + (m.userData.noWet ? 'n' : '') + (m.userData.swStatic ? 's' : '');
  const P = THREE.MeshStandardMaterial.prototype; P.onBeforeCompile = function (sh) { patch(sh, this); }; P.customProgramCacheKey = function () { return key(this); };
  // materials that carry their own onBeforeCompile (level tint/AO): run theirs, then ours
  const done = new WeakSet();
  return function adopt(root) { root.traverse(o => { const ms = o.material; if (!ms) return; for (const m of Array.isArray(ms) ? ms : [ms]) {
    if (!m.isMeshStandardMaterial || done.has(m)) continue; done.add(m); const d = Object.getOwnPropertyDescriptor(m, 'onBeforeCompile'); if (!d) continue; const kd = Object.getOwnPropertyDescriptor(m, 'customProgramCacheKey');
    if (d.set) { m.onBeforeCompile = sh => patch(sh, m); m.customProgramCacheKey = () => key(m); }
    else { const f = d.value, k = kd?.value; m.onBeforeCompile = (sh, r) => { f.call(m, sh, r); patch(sh, m); }; m.customProgramCacheKey = () => key(m) + (k ? k.call(m) : f.toString()); } m.needsUpdate = true;
  } }); };
}
