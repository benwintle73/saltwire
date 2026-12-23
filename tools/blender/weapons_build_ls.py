# python weapons_build_ls.py [size=2048] [bake]  -> assets/models/weapons_ls_glb.bin + weapons_ls_{col,orm,nrm}.webp   (level 2 only)
# Adds ls_world: a light one-piece copy on the same atlas, for the arms crate in the hold.
import sys, time
from weapons_lib import *
import weapons_longshore as LS, weapons_pack
args = sys.argv[1:]; SIZE = next((int(a) for a in args if a.isdigit()), 2048); SPP = 6 if SIZE < 2000 else 4; t0 = time.time(); reset()


def hidden(c, n):  # texel density by how visible an island is
    k = 1.
    if c.y < -205: k *= .4
    if c.y > 500: k *= .7
    if n.x > .6: k *= .62
    if n.z < -.6: k *= .55
    if n.y > .7: k *= .6
    return k


sheets = LS.build(); used = {o['mat'] for l in parts.values() for o in l}; nodes = {n: bake_material(f'ls_{n}', d, sheets) for n, d in MATS.items() if n in used}
obs = build_objects('ls', {n: m for n, (m, d) in nodes.items()}); solid = [o for n, o in obs.items() if n not in ('lens', 'screen')]; unwrap(solid, margin=.0013, scale=hidden); print('tris', tri_count(solid), {n: tri_count([o]) for n, o in obs.items()}, flush=True)
for n in ('lens', 'screen'):
    o = obs[n]; me = o.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    co = np.array([v.co for v in me.vertices]); a, b = co.min(0), co.max(0); uv = me.uv_layers.new(name='UVMap')
    for l in me.loops: v = me.vertices[l.vertex_index].co; uv.data[l.index].uv = ((v.x - a[0]) / (b[0] - a[0]), (v.z - a[2]) / (b[2] - a[2]))
    o.hide_render = True
if 'bake' in args: bake(solid, nodes, 'ls', SIZE, SPP); print('%.0fs baked' % (time.time() - t0), flush=True)
cp = []
for o in solid: c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); cp.append(c)
bpy.ops.object.select_all(action='DESELECT'); [c.select_set(True) for c in cp]; bpy.context.view_layer.objects.active = cp[0]; bpy.ops.object.join(); w = cp[0]; w.name = w.data.name = 'ls_world'
m = w.modifiers.new('d', 'DECIMATE'); m.ratio = .2; m.use_collapse_triangulate = True; apply(w); print('world tris', tri_count([w])); keep = [*obs.values(), w]
for o in keep: o.data.materials.clear(); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in keep]
bpy.ops.export_scene.gltf(filepath=f'{OUT}/weapons_ls.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_materials='NONE', export_animations=False, export_morph=False)
weapons_pack.pack('weapons_ls'); print('%.0fs done' % (time.time() - t0), {f: round(os.path.getsize(f'{OUT}/{f}') / 1e6, 2) for f in sorted(os.listdir(OUT)) if '_ls_' in f})
