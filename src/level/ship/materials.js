// Ship materials: the shared tiled sets from level 1 that are worth their download, plus the ship's own floors, grating and atlases.
import * as THREE from 'three';
import { hook, tintHook } from '../materials.js';
export const LIVERY = [0, 1, 3, 4, 6]; // which container skins sail on this ship
export const GROUND = { x0: -14, z0: -187, x1: 14, z1: 63 };
export async function createShipMaterials(G, tick) {
  const L = new THREE.TextureLoader(), base = G.assetBase + 'textures/', an = Math.min(8, G.renderer.capabilities.getMaxAnisotropy());
  const tex = (n, srgb, o = {}) => L.loadAsync(base + n).then(t => { t.wrapS = t.wrapT = o.clamp ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.anisotropy = an; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (o.flip === false) t.flipY = false; t.needsUpdate = true; tick(); return t; });
  const jobs = {}, J = (k, f, s, o) => { jobs[k] = tex(f, s, o); };
  for (const n of ['paint', 'panel', 'steel', 'wood']) { J(n + 'A', `level_${n}_a.webp`, true); if (n !== 'wood') J(n + 'N', `level_${n}_n.jpg`); J(n + 'O', `level_${n}_o.webp`); }
  for (const n of ['rubber', 'wrap', 'concrete']) J(n + 'A', `level_${n}_a.webp`, true);
  LIVERY.forEach((s, k) => { J('c' + k, `level_cont_${s}.webp`, true); J('co' + k, `level_cont_${s}_o.webp`); });
  for (const n of ['deck', 'chequer', 'lino', 'carpet']) { J(n + 'A', `ship_${n}_a.webp`, true); J(n + 'N', `ship_${n}_n.webp`); J(n + 'O', `ship_${n}_o.webp`); }
  J('grate', 'ship_grate.webp', true); J('signs', 'ship_signs.webp', true, { clamp: true }); J('decals', 'ship_decals.webp', true, { clamp: true }); J('world', 'ship_ground.webp', false, { clamp: true, flip: false });
  const T = Object.fromEntries(await Promise.all(Object.entries(jobs).map(async ([k, p]) => [k, await p]))), M = {}, std = o => new THREE.MeshStandardMaterial(o), D = THREE.DoubleSide;
  const mean = { paint: .6, panel: .71, steel: .22, wood: .10 }, gain = { paint: 1.12, panel: 1.1, wood: 2.0, steel: 1.15 };
  for (const n in mean) { M[n] = tintHook(std({ map: T[n + 'A'], normalMap: T[n + 'N'] || null, roughnessMap: T[n + 'O'], metalnessMap: T[n + 'O'], roughness: 1, metalness: 1, vertexColors: true }), mean[n], true); M[n].color.setScalar(gain[n]); }
  // calmer than on the quay: a working ship is repainted every season, so half of the streaks go
  for (const n of ['paint', 'panel']) { const m = M[n], tint = m.onBeforeCompile; m.onBeforeCompile = () => { }; hook(m, 'soft' + n, sh => { tint(sh); sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', `vec4 sampledDiffuseColor = texture2D( map, vMapUv ); sampledDiffuseColor.rgb = mix( vec3( ${mean[n].toFixed(2)} ), sampledDiffuseColor.rgb, .5 ); diffuseColor *= sampledDiffuseColor;`); }); }
  M.paint.normalScale.setScalar(.45); M.panel.normalScale.setScalar(.35); M.panel.metalness = M.wood.metalness = 0;
  const plain = (n, g, r, o = {}) => { const m = tintHook(std({ map: T[n], roughness: r, metalness: 0, vertexColors: true, ...o })); m.color.setScalar(g); return m; };
  M.inox = tintHook(std({ map: T.panelA, roughnessMap: T.panelO, roughness: .75, metalness: .72, vertexColors: true }), mean.panel); M.inox.color.setScalar(1.25); // clean brushed steel for the places people live in
  M.rubber = plain('rubberA', 1.6, .78); M.tarp = plain('wrapA', 1.25, .95, { side: D }); M.wrap = plain('wrapA', 1.1, .32, { side: D }); M.concrete = plain('concreteA', 1.3, .88); M.leather = plain('wrapA', 1.15, .46);
  M.grate = plain('grate', 1.1, .5, { side: D, alphaTest: .3, metalness: .5 });
  const nrm = T.paintN.clone(); nrm.repeat.setScalar(7.2); nrm.needsUpdate = true;
  M.cont = LIVERY.map((s, k) => { const m = tintHook(std({ map: T['c' + k], roughnessMap: T['co' + k], metalnessMap: T['co' + k], normalMap: nrm, roughness: 1, metalness: 1, vertexColors: true, side: D }), 1, false); m.normalScale.setScalar(.7); m.color.setScalar(1.4); m.name = 'level_cont' + s; return m; });
  M.glass = std({ color: 0x7fa6b0, roughness: .05, metalness: 0, transparent: true, opacity: .13, depthWrite: false, side: D }); M.dglass = std({ color: 0x0b1318, roughness: .06, metalness: .3 });
  const em = i => { const m = std({ color: 0x07090a, roughness: .3, metalness: 0, emissive: 0xffffff, emissiveMap: T.signs, emissiveIntensity: i }); m.userData.noWet = true; return m; };
  M.sign = em(1.9); M.sign.userData.time = { value: 0 };
  // live screens: radar sweep, blinking rack lights, a faint rolling band on everything else. Rectangles are cells of the sign atlas (ship_atlas.json)
  hook(M.sign, 'live', sh => { sh.uniforms.scT = M.sign.userData.time; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float scT;').replace('#include <emissivemap_fragment>', /* glsl */`#include <emissivemap_fragment>
  { vec2 u = vEmissiveMapUv; const vec4 RA = vec4( 0.14990, 0.83386, 0.39893, 0.99948 ), LE = vec4( 0.43604, 0.02343, 0.56006, 0.08490 ), TV = vec4( 0.00049, 0.25156, 0.24951, 0.41718 );
    vec2 a = ( u - RA.xy ) / ( RA.zw - RA.xy ), b = ( u - LE.xy ) / ( LE.zw - LE.xy ), c = ( u - TV.xy ) / ( TV.zw - TV.xy );
    if ( all( greaterThan( a, vec2( 0. ) ) ) && all( lessThan( a, vec2( 1. ) ) ) ) { vec2 d = ( a - vec2( .5 ) ) * vec2( 1.5, 1. ); float w = fract( ( atan( d.y, d.x ) - scT * 1.6 ) / 6.2832 ); totalEmissiveRadiance *= .55 + 1.9 * exp( - w * 5. ); totalEmissiveRadiance += vec3( .0, .10, .07 ) * exp( - w * 7. ) * step( length( d ), .46 ); }
    else if ( all( greaterThan( b, vec2( 0. ) ) ) && all( lessThan( b, vec2( 1. ) ) ) ) { vec2 k = floor( b * vec2( 24., 8. ) ); float h = fract( sin( dot( k, vec2( 12.98, 78.2 ) ) ) * 43758.5 ); totalEmissiveRadiance *= .25 + 1.4 * step( .4, fract( scT * ( .4 + h * 2.4 ) + h * 7. ) ); }
    else if ( all( greaterThan( c, vec2( 0. ) ) ) && all( lessThan( c, vec2( 1. ) ) ) ) totalEmissiveRadiance *= .75 + .25 * sin( scT * 9. ) * sin( scT * 3.7 ) + .2 * step( .5, fract( scT * .23 ) );
    else totalEmissiveRadiance *= 1. + .05 * sin( u.y * 340. - scT * 5. ); }`); }); M.lamp = em(8); M.engineLamp = em(4); M.engineGlow = std({ color: 0x120a04, roughness: .8, metalness: 0, emissive: 0xff7a22, emissiveIntensity: .35 }); M.pass = em(3); M.caseglow = std({ color: 0x9fb0b8, roughness: .9, metalness: 0, emissive: 0xbfe6f2, emissiveIntensity: .10 }); // foam washed by the strip in the lid
  M.glassy = std({ color: 0xbfd6e0, roughness: .1, metalness: 0, emissive: 0x8fb4c4, emissiveIntensity: .35 });
  M.decal = tintHook(std({ map: T.decals, transparent: true, roughness: .6, metalness: 0, vertexColors: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
  // ---- floors. swKind 'ground' gives them the mirror and the puddles of the lighting module
  const floor = (n, tile, tint, o = {}) => {
    const m = std({ map: T[n + 'A'], normalMap: T[n + 'N'], roughnessMap: T[n + 'O'], metalnessMap: T[n + 'O'], roughness: 1, metalness: 1, ...o }); m.userData.swKind = 'ground'; m.userData.tile = tile;
    return hook(m, 'floor' + tile, sh => {
      sh.uniforms.flTint = { value: new THREE.Color(tint) }; sh.uniforms.flWorld = { value: T.world };
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D flWorld; uniform vec3 flTint;').replace('#include <color_fragment>', /* glsl */`
  vec2 flP = vec2( vMapUv.x, - vMapUv.y ) * ${tile.toFixed(3)}; vec3 flW = texture2D( flWorld, ( flP - vec2( ${GROUND.x0}., ${GROUND.z0}. ) ) / vec2( ${GROUND.x1 - GROUND.x0}., ${GROUND.z1 - GROUND.z0}. ) ).rgb;
  diffuseColor.rgb *= mix( flTint, vec3( 1. ), texture2D( roughnessMap, vRoughnessMapUv ).r * .8 ) * ( .72 + .56 * flW.b ) * clamp( .62 + .5 * texture2D( map, vMapUv * .137 + .37 ).g / ${n === 'chequer' ? '.17' : n === 'carpet' ? '.25' : '.55'}, .7, 1.25 ) * mix( .45, 1., flW.g );`)
        .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= flW.g; reflectedLight.indirectSpecular *= mix( .3, 1., flW.g );');
    });
  };
  M.floorDeck = floor('deck', 3, '#8a4a3a'); M.floorHold = floor('deck', 3.01, '#7f8c88'); M.floorEngine = floor('chequer', 1.2, '#ffffff', { color: 0xd8d4cc }); M.floorLino = floor('lino', 2, '#8fa3a8'); M.floorCarpet = floor('carpet', 1, '#5a6f86'); M.floorBridge = floor('carpet', 1.01, '#46566c');
  // ---- open sea: two crossed swells move the surface, the lighting module paints it
  M.water = std({ color: 0x0b2a33, roughness: .12, metalness: 0 }); M.water.userData.noWet = true; M.water.userData.time = { value: 0 }; M.water.userData.drop = { value: 0 };
  hook(M.water, 'swell', sh => {
    sh.uniforms.seaT = M.water.userData.time; sh.uniforms.seaD = M.water.userData.drop; // the bridge stands higher above the sea than the plane says
    sh.vertexShader = sh.vertexShader.replace('#include <common>', /* glsl */`#include <common>
uniform float seaT, seaD;
vec3 seaH( vec2 p ) { vec3 r = vec3( 0. ); vec4 w[4]; w[0] = vec4( .35, .94, 74., 1.5 ); w[1] = vec4( -.62, .78, 41., .8 ); w[2] = vec4( .9, .43, 23., .42 ); w[3] = vec4( .1, -1., 12.5, .17 );
  for ( int i = 0; i < 4; i ++ ) { float k = 6.2832 / w[i].z, a = dot( w[i].xy, p ) * k + seaT * sqrt( 9.8 * k ), s = sin( a ); r.x += w[i].w * s; r.yz += w[i].w * k * cos( a ) * w[i].xy; } return r; }`)
      .replace('#include <beginnormal_vertex>', 'vec2 seaP = ( modelMatrix * vec4( position, 1. ) ).xz; vec3 seaV = seaH( seaP ) * smoothstep( 420., 160., length( position.xz ) ); vec3 objectNormal = normalize( vec3( - seaV.y, 1., - seaV.z ) );')
      .replace('#include <begin_vertex>', 'vec3 transformed = position; transformed.y += seaV.x - seaD;');
  });
  for (const [k, m] of Object.entries(M)) if (m.isMaterial) m.name = 'ship_' + k;
  return { M, T };
}
