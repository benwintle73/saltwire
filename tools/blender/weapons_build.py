# python weapons_build.py [size=2048] [kv] [dh] [hand]  -> assets/models/weapons.glb + weapons_*_{col,orm,nrm}.webp
# With no part names everything is baked; geometry is always rebuilt because the UV layout and GLB belong together.
import sys, time
from weapons_lib import *
import weapons_carbine as KV, weapons_shotgun as DH, weapons_hands as H

args = sys.argv[1:]; SIZE = next((int(a) for a in args if a.isdigit()), 2048); which = [a for a in args if not a.isdigit()] or ['kv', 'dh', 'hand']; t0 = time.time(); SPP = 6 if SIZE < 2000 else 3; keep = []
log = lambda *a: print('%5.0fs' % (time.time() - t0), *a, flush=True)
reset()


def hidden(c, n):  # texel density by how visible an island is
    k = 1.
    if c.y < -205: k *= .4
    if n.x > .6: k *= .62
    if n.z < -.6: k *= .55
    if n.y > .7: k *= .6
    return k


for mod, k in ((KV, 'kv'), (DH, 'dh')):
    parts.clear(); sheets = mod.build(); nodes = {n: bake_material(f'{k}_{n}', d, sheets) for n, d in MATS.items()}; used = {o['mat'] for l in parts.values() for o in l}
    for n in list(nodes):
        if n not in used: bpy.data.materials.remove(nodes.pop(n)[0])
    obs = build_objects(k, {n: m for n, (m, d) in nodes.items()}); solid = [o for n, o in obs.items() if n not in ('lens', 'screen')]; unwrap(solid, scale=hidden); log(k, 'tris', tri_count(solid), {n: tri_count([o]) for n, o in obs.items()})
    for n in ('lens', 'screen'):  # planar 0..1 uv for the shader surfaces
        o = obs[n]; me = o.data
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        co = np.array([v.co for v in me.vertices]); a, b = co.min(0), co.max(0); uv = me.uv_layers.new(name='UVMap')
        for l in me.loops: v = me.vertices[l.vertex_index].co; uv.data[l.index].uv = ((v.x - a[0]) / (b[0] - a[0]), (v.z - a[2]) / (b[2] - a[2]))
        o.hide_render = True
    if k in which: bake(solid, nodes, k, SIZE, SPP, {f'{k}_shell': (0, 0, -.4), f'{k}_lifter': (0, 0, 0)}); log(k, 'baked')
    for o in obs.values(): o.hide_render = True; keep.append(o)

# ---- hands ----
parts.clear(); low, arm, led, hi = H.build(fine='hand' in which); nodes = {n: bake_material(f'h_{n}', d, {}) for n, d in MATS.items() if n in {o['mat'] for o in arm}}; nodes['sleeve'] = H.leather(True); lm = H.leather()
for o in arm: o.data.materials.clear(); o.data.materials.append(nodes[o['mat']][0]); finish(o)
bpy.ops.object.select_all(action='DESELECT')
for o in arm: o.select_set(True)
bpy.context.view_layer.objects.active = arm[0]; bpy.ops.object.join(); plates = arm[0]; low.data.materials.append(lm[0]); unwrap([low, plates], margin=.002, scale=lambda c, n: (.5 if c.y < -265 else .8 if c.y < -75 else 1.)); log('hand tris', tri_count([low]), tri_count([plates]))
if hi:
    hi.data.materials.append(lm[0]); tm = bpy.data.materials.new('target'); tm.use_nodes = True; ti = tm.node_tree.nodes.new('ShaderNodeTexImage'); tm.node_tree.nodes.active = ti; low.data.materials[0] = tm; sc = cycles(SPP); b = sc.render.bake; b.margin = 6
    for key, typ in (('col', 'EMIT'), ('orm', 'EMIT'), ('nrm', 'NORMAL')):
        im = bpy.data.images.new(f'hand_{key}', SIZE, SIZE, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; ti.image = im
        for m, d in [lm, *nodes.values()]: d['img'].image = im; m.node_tree.nodes.active = d['img']; m.node_tree.links.new(d[key].outputs[0], d['out'].inputs[0])
        sc.cycles.samples = SPP if key != 'nrm' else 4; bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low; hi.hide_render = plates.hide_render = False
        b.use_selected_to_active = True; b.cage_extrusion = .003; b.max_ray_distance = .008; b.use_clear = True; bpy.ops.object.bake(type=typ, normal_space='TANGENT')
        bpy.ops.object.select_all(action='DESELECT'); plates.select_set(True); bpy.context.view_layer.objects.active = plates; low.hide_render = True; b.use_selected_to_active = False; b.use_clear = False; bpy.ops.object.bake(type=typ, normal_space='TANGENT', use_clear=False); low.hide_render = False
        save(im, 'hand', key, SIZE)
    bpy.data.objects.remove(hi); log('hand baked')
bpy.ops.object.select_all(action='DESELECT'); plates.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low; bpy.ops.object.join(); low.name = low.data.name = 'hand_mesh'; led.name = led.data.name = 'hand_led'
ad = bpy.data.armatures.new('hand_rig'); ar = bpy.data.objects.new('hand_rig', ad); bpy.context.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT'); eb = {}
def bone(n, a, b, par=None): e = ad.edit_bones.new(n); e.head = Vector(a) * S; e.tail = Vector(b) * S; e.parent = eb.get(par); eb[n] = e
bone('hand', (0, 0, 0), (0, 60, 0)); bone('forearm', (0, 0, 0), (0, -200, 0), 'hand')
for n in ['thumb'] + H.FING:
    J = H.SK[n]['J']
    for i in range(3): bone(f'{n}{i + 1}', J[i], J[i + 1], 'hand' if i == 0 else f'{n}{i}')
bpy.ops.object.mode_set(mode='OBJECT')
for o in (low, led): o.parent = ar; m = o.modifiers.new('a', 'ARMATURE'); m.object = ar
keep += [low, led, ar]
for o in keep:  # one placeholder material: the runtime assigns its own
    o.hide_render = False
    if o.type == 'MESH': o.data.materials.clear(); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
bpy.ops.object.select_all(action='DESELECT')
for o in keep: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/weapons.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_materials='NONE', export_animations=False, export_skins=True, export_def_bones=False, export_all_influences=False, export_morph=False)
log('done', os.path.getsize(f'{OUT}/weapons.glb') / 1e6, 'MB', {f: round(os.path.getsize(f'{OUT}/{f}') / 1e6, 2) for f in sorted(os.listdir(OUT)) if f.endswith('.webp')})
