// Level materials. Vertex colour carries sqrt(tint) in rgb and baked AO in alpha; ORM.r marks bare/rusted texels that ignore the tint.
import * as THREE from 'three';
export const SKINS = 7;
const TILED = ['paint', 'panel', 'steel', 'concrete', 'wood', 'wrap', 'rubber'];

// Installs a shader patch that composes with whatever another module assigns later (or defines on the prototype).
export function hook(mat, key, patch) {
  let own = null, ownKey = null; const proto = Object.getPrototypeOf(mat);
  const run = function (sh, r) { patch(sh); const next = own || proto.onBeforeCompile; if (next) next.call(this, sh, r); };
  Object.defineProperty(mat, 'onBeforeCompile', { configurable: true, get: () => run, set: f => { own = f; } });
  Object.defineProperty(mat, 'customProgramCacheKey', { configurable: true, get: () => function () { const k = ownKey || proto.customProgramCacheKey; let s = ''; try { s = k ? k.call({ onBeforeCompile: own || proto.onBeforeCompile || '' }) : ''; } catch { s = String(own); } return 'lvl:' + key + '|' + s; }, set: f => { ownKey = f; } });
  return mat;
}
const TINT = (mean, macro) => /* glsl */`
#if defined( USE_COLOR_ALPHA )
  float lvAO = vColor.a; vec3 lvTint = vColor.rgb * vColor.rgb;
  float lvBare = ${mean ? 'texture2D( roughnessMap, vRoughnessMapUv ).r' : '0.'};
  diffuseColor.rgb *= mix( lvTint, mix( vec3( 1. ), lvTint, .22 ), lvBare ) * mix( 1., lvAO, .3 );
  ${macro ? `diffuseColor.rgb *= clamp( mix( 1., texture2D( map, vMapUv * .173 + .31 ).g / ${mean.toFixed(3)}, ${mean === .6 ? .2 : .5} ), .5, 1.5 );` : ''}
#endif`;
const AO = /* glsl */`#include <aomap_fragment>
#if defined( USE_COLOR_ALPHA )
  reflectedLight.indirectDiffuse *= vColor.a; reflectedLight.indirectSpecular *= vColor.a; reflectedLight.directDiffuse *= .62 + .38 * vColor.a; reflectedLight.directSpecular *= .45 + .55 * vColor.a;
#endif`;
export const tintHook = (m, mean = 0, macro = false) => hook(m, `t${mean}${macro}`, sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>', TINT(mean, macro)).replace('#include <aomap_fragment>', AO); });

export async function createMaterials(G, tick) {
  const L = new THREE.TextureLoader(), base = G.assetBase + 'textures/level_', an = Math.min(8, G.renderer.capabilities.getMaxAnisotropy());
  const tex = (n, srgb, o = {}) => L.loadAsync(base + n).then(t => { t.wrapS = t.wrapT = o.clamp ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.anisotropy = o.an ?? an; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.flip === false) t.flipY = false; t.needsUpdate = true; tick(); return t; });
  const jobs = {}; for (const n of [...TILED, 'asphalt']) { jobs[n + 'A'] = tex(n + '_a.webp', true); jobs[n + 'N'] = tex(n + '_n.jpg'); jobs[n + 'O'] = tex(n + '_o.webp'); }
  for (let k = 0; k < SKINS; k++) { jobs['c' + k] = tex(`cont_${k}.webp`, true); jobs['co' + k] = tex(`cont_${k}_o.webp`); }
  Object.assign(jobs, { signs: tex('signs.webp', true, { clamp: true }), decals: tex('decals.webp', true, { clamp: true }), gp: tex('ground_paint.webp', false, { clamp: true, flip: false }), gw: tex('ground_world.webp', false, { clamp: true, flip: false }), wn: tex('water_n.jpg') });
  const T = Object.fromEntries(await Promise.all(Object.entries(jobs).map(async ([k, p]) => [k, await p])));
  const M = {}, std = o => new THREE.MeshStandardMaterial(o);
  const mean = { paint: .6, panel: .71, steel: .22, concrete: .20, wood: .10, wrap: .32, rubber: .015 };
  const tiled = (n, o = {}) => tintHook(std({ map: T[n + 'A'], normalMap: T[n + 'N'], roughnessMap: T[n + 'O'], metalnessMap: T[n + 'O'], roughness: 1, metalness: 1, vertexColors: true, ...o }), mean[n], true);
  const gain = { paint: 1.12, panel: 1.1, concrete: 1.3, wood: 2.0, steel: 1.15, wrap: 1.1, rubber: 1.6 }; // lifts albedo to plausible measured values
  for (const n of TILED) { M[n] = tiled(n); M[n].color.setScalar(gain[n]); }
  M.paint.normalScale.setScalar(.45); M.panel.normalScale.setScalar(.5); M.panel.metalness = 0; M.wrap.metalness = M.rubber.metalness = M.wood.metalness = M.concrete.metalness = 0;
  M.tarp = tiled('wrap', { roughness: 2.2, metalness: 0 }); M.tarp.normalScale.setScalar(.5); // cloth and poly tarps reuse the fold map, matte
  M.razor = std({ color: 0xaab0b4, roughness: .35, metalness: .9, side: THREE.DoubleSide });
  const nrm = T.paintN.clone(); nrm.repeat.setScalar(7.2); nrm.needsUpdate = true;
  M.cont = []; for (let k = 0; k < SKINS; k++) { const m = tintHook(std({ map: T['c' + k], roughnessMap: T['co' + k], metalnessMap: T['co' + k], normalMap: nrm, roughness: 1, metalness: 1, vertexColors: true, side: THREE.DoubleSide }), 1, false); m.normalScale.setScalar(.7); m.color.setScalar(1.4); m.name = 'cont' + k; M.cont.push(m); }
  M.glass = std({ color: 0x5d7f86, roughness: .06, metalness: 0, transparent: true, opacity: .2, depthWrite: false, side: THREE.DoubleSide }); M.glass.userData.noWet = true;
  M.dglass = std({ color: 0x0b1215, roughness: .06, metalness: .3 });
  const em = i => { const m = std({ color: 0x07090a, roughness: .25, metalness: 0, emissive: 0xffffff, emissiveMap: T.signs, emissiveIntensity: i }); m.userData.noWet = true; return m; };
  M.sign = em(2.4); M.lamp = em(9); M.blink = em(12);
  M.decal = tintHook(std({ map: T.decals, transparent: true, roughness: .62, metalness: 0, vertexColors: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
  M.water = std({ color: 0x0c2a30, roughness: .14, metalness: 0, normalMap: T.wn }); M.water.normalScale.setScalar(.55); M.water.userData.noWet = true;
  M.ground = std({ map: T.asphaltA, normalMap: T.asphaltN, roughnessMap: T.asphaltO, roughness: 1, metalness: 0 }); M.ground.normalScale.setScalar(1.1);
  hook(M.ground, 'ground', sh => {
    sh.uniforms.lvPaint = { value: T.gp }; sh.uniforms.lvWorld = { value: T.gw };
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D lvPaint, lvWorld;').replace('#include <color_fragment>', /* glsl */`
  vec2 lvP = vec2( vMapUv.x, - vMapUv.y ) * 2.4, lvUv = ( lvP + vec2( 30., 50. ) ) / vec2( 60., 104. );
  vec3 lvPm = texture2D( lvPaint, lvUv ).rgb, lvWm = texture2D( lvWorld, lvUv ).rgb;
  float lvBig = texture2D( map, vMapUv * .19 + .4 ).g * 7., lvMid = texture2D( map, vMapUv.yx * .47 ).g * 7., lvFine = diffuseColor.g * 7.;
  float lvSlab = 1. - smoothstep( 4.75, 4.85, lvP.y );
  diffuseColor.rgb = mix( diffuseColor.rgb * 1.25, vec3( .150, .148, .138 ) * ( .72 + .28 * lvFine ), lvSlab * .75 );
  diffuseColor.rgb *= ( .55 + .9 * lvWm.b ) * mix( .78, 1.12, clamp( lvBig * .5, 0., 1. ) );
  float lvWear = ( lvMid - 1. ) * .16 + ( lvFine - 1. ) * .10 + ( lvBig - 1. ) * .14;
  float lvW = smoothstep( .44, .53, lvPm.r - lvWear * .5 ) * .86, lvY = smoothstep( .44, .53, lvPm.g - lvWear * .5 ) * .86;
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( .50, .50, .47 ) * ( .7 + .3 * lvWm.b ), lvW );
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( .52, .30, .035 ) * ( .7 + .3 * lvWm.b ), lvY );
  diffuseColor.rgb *= ( 1. - .7 * smoothstep( .15, .6, lvPm.b ) ) * mix( .35, 1., lvWm.g );`)
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= lvWm.g; reflectedLight.indirectSpecular *= mix( .3, 1., lvWm.g );');
  });
  for (const [k, m] of Object.entries(M)) if (m.isMaterial) m.name = 'level_' + k;
  return { M, T };
}
