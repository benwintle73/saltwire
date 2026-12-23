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
  const rail = G.layout.id === 1; if (rail) Object.assign(jobs, { bA: tex('ballast_a.webp', true), bN: tex('ballast_n.jpg'), bO: tex('ballast_o.webp'), fence: tex('fence.webp', true) });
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
  vec2 lvP = vec2( vMapUv.x, - vMapUv.y ) * 2.4, lvUv = ( lvP + vec2( 30., 50. ) ) / vec2( 60., 104. ), lvWv = ( lvP + vec2( 66., 50. ) ) / vec2( 96., 104. );
  vec3 lvPm = texture2D( lvPaint, lvUv ).rgb, lvWm = texture2D( lvWorld, lvWv ).rgb;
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
  if (rail) { railGround(M, T, std); M.fence = std({ map: T.fence, transparent: true, depthWrite: false, side: THREE.DoubleSide, roughness: .4, metalness: .6 }); }
  // mains lamps: onlamp / onsign wake up in a wave from the substation switch, offlamp pulses until then
  M.power = { on: { value: -1 }, at: { value: new THREE.Vector2(...(G.layout.objectives?.power ? [G.layout.objectives.power.p[0], G.layout.objectives.power.p[2]] : [0, 0])) } };
  M.onlamp = mains(em(14), M.power, .0015, 1); M.onsign = mains(em(3.2), M.power, .035, 1); M.offlamp = mains(em(7), M.power, 1, 0);
  for (const [k, m] of Object.entries(M)) if (m.isMaterial) m.name = 'level_' + k;
  return { M, T };
}
// seconds since the switch closed run through power.on; every lamp strikes a little later the further out it is, and stutters first like a tube
function mains(m, power, dead, live) {
  return hook(m, 'mains' + live, sh => {
    sh.uniforms.lvOn = power.on; sh.uniforms.lvAt = power.at;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 lvW;').replace('#include <project_vertex>', '#include <project_vertex>\nlvW = ( modelMatrix * vec4( transformed, 1. ) ).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float lvOn; uniform vec2 lvAt; varying vec3 lvW;').replace('#include <emissivemap_fragment>', /* glsl */`#include <emissivemap_fragment>
  { float h = fract( sin( dot( floor( lvW.xz * .5 ), vec2( 12.99, 78.23 ) ) ) * 437.58 ), q = lvOn < 0. ? -1. : lvOn - distance( lvW.xz, lvAt ) * .030 - h * .25;
    float k = q < 0. ? 0. : q < .5 ? step( .5, fract( q * 8. + h * 5. ) ) * .7 : 1. + 1.4 * exp( ( .5 - q ) * 4. );
    ${live ? `totalEmissiveRadiance *= max( k, ${dead.toFixed(3)} );` : `totalEmissiveRadiance *= q < 0. ? .25 + .95 * smoothstep( .2, .9, sin( lvOn * -2.6 + h * .6 ) ) : 0.;`} }`);
  });
}
// Rail yard floor: crushed stone in the track beds, trodden cinder and mud between them, moss where nobody walks. Same puddle map as the asphalt.
function railGround(M, T, std) {
  const m = M.rground = std({ map: T.bA, normalMap: T.bN, roughnessMap: T.bO, roughness: 1, metalness: 0 }); m.normalScale.setScalar(1.25); m.userData.swKind = 'ground';
  hook(m, 'rground', sh => {
    sh.uniforms.lvWorld = { value: T.gw };
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D lvWorld; vec2 lvNs;').replace('#include <color_fragment>', /* glsl */`
  vec2 lvP = vec2( vMapUv.x, - vMapUv.y ) * 2.4; vec3 lvWm = texture2D( lvWorld, ( lvP + vec2( 66., 50. ) ) / vec2( 96., 104. ) ).rgb;
  vec3 lvBig = texture2D( map, vMapUv * .13 + .3 ).rgb * 5.; float lvN = texture2D( map, vMapUv.yx * .41 ).g * 5.;
  float lvD = min( min( abs( lvP.x + 40. ), abs( lvP.x + 46.5 ) ), abs( lvP.x + 53. ) ) + 9. * step( lvP.y, -36. );
  lvD = min( lvD, abs( lvP.x + 61.1 ) + 9. * step( lvP.y, 8. ) ); float lvStone = max( step( lvP.x, -53. ) * step( lvP.y, -28. ) * .8, 0. );
  float lvBed = max( 1. - smoothstep( 1.45, 1.95, lvD + ( lvN - 1. ) * .30 ), lvStone );
  vec3 lvFineS = texture2D( map, vMapUv * 2.7 ).rgb; vec3 lvCin = mix( vec3( .105, .094, .080 ), vec3( .150, .128, .100 ), clamp( lvBig.g - .55, 0., 1. ) ) * ( .45 + lvFineS.g * 3.0 );
  float lvLoose = smoothstep( 1.02, 1.3, lvBig.b + ( lvN - 1. ) * .5 ) * ( 1. - lvBed ); lvCin = mix( lvCin * mix( .7, 1.15, smoothstep( .7, 1.2, lvBig.r ) ), diffuseColor.rgb * 1.25, lvLoose * .8 ); // stones kicked out of the beds
  float lvMoss = smoothstep( .95, 1.35, lvBig.r + lvN * .25 ) * ( 1. - lvBed * .75 ) * ( 1. - smoothstep( .1, .4, lvWm.r ) ); lvCin = mix( lvCin, vec3( .070, .092, .040 ) * ( .5 + lvFineS.g * 3. ), lvMoss * .65 );
  diffuseColor.rgb = mix( lvCin, diffuseColor.rgb * 1.45 * mix( 1., .72, smoothstep( .9, .2, lvD ) ), lvBed );
  diffuseColor.rgb *= ( .40 + 1.1 * lvWm.b ) * mix( .35, 1., lvWm.g ); lvNs = normalScale * mix( .20 + .25 * lvLoose, 1., lvBed );`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix( .93, roughnessFactor, max( lvBed, lvLoose ) );')
      .replace('#include <normal_fragment_maps>', '#define normalScale lvNs\n#include <normal_fragment_maps>\n#undef normalScale')
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= lvWm.g; reflectedLight.indirectSpecular *= mix( .3, 1., lvWm.g );');
  });
}
