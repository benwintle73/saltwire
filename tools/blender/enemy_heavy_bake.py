# UV atlas, Cycles bake, LOD1, armature and export for the Breakwater (called by enemy_heavy.py)
import json
from enemy_lib import *
import enemy_build as E
from PIL import Image
def run(lows, SIZE, FAST, MOD, MATS, weights, log):
    E.weights = weights; E.LIVERY = False; E.FAST = FAST; D = bpy.data; sc = bpy.context.scene
    for lo, hi, r in lows:
        E.nrm_check(lo); hi and E.nrm_check(hi); E.skin(lo, r)
        while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
        lo.data.uv_layers.new(name='UVMap')
        if hi: E.chart_uv(lo, 26 if lo.name == 'suit_low' else 8, .0060 if lo.name == 'suit_low' else .0012)
        else: active(lo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002, area_weight=.6, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    def all_uv(): 
        for o in bpy.context.selected_objects: o.select_set(False)
        for lo, _, _ in lows: lo.select_set(True)
        bpy.context.view_layer.objects.active = lows[0][0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    all_uv(); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT'); scale = dict(door=1.25, visor=1.5, helm_low=1.15, suit_low=.75, pack=.8, collar=.8, gun=1.2, boot_lowR=.8, boot_lowL=.8, core=.9)
    for lo, _, _ in lows:
        k = scale.get(lo.name, 1.)
        if k != 1.: u = np.empty(len(lo.data.loops) * 2, F); lo.data.uv_layers[0].data.foreach_get('uv', u); lo.data.uv_layers[0].data.foreach_set('uv', u * k)
    all_uv(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0014, shape_method='CONCAVE' if not FAST else 'AABB'); bpy.ops.object.mode_set(mode='OBJECT'); log('uv packed')
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sh = {m: E.shader(m) for m in MATS}; soft = [(l, h) for l, h, r in lows if h]; hard = [l for l, h, r in lows if not h]
    for ps, smp in (('nrm', 1 if FAST else 4), ('col', 1 if FAST else 6), ('orm', 1 if FAST else 8)):
        im = D.images.new(ps, SIZE, SIZE, float_buffer=False, is_data=ps != 'col'); im.colorspace_settings.name = 'sRGB' if ps == 'col' else 'Non-Color'
        for s in sh.values():
            T = s['tree']; T.links.new(s[ps], s['out']); n = T.nodes.get('BAKE') or T.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = im; T.nodes.active = n; n.select = True
        sc.cycles.samples = smp; sc.render.bake.margin_type = 'EXTEND'; typ = 'NORMAL' if ps == 'nrm' else 'EMIT'
        for l, _, _ in lows: l.hide_render = False
        for l, h in soft: l.hide_render = True; h.hide_render = False
        for o in bpy.context.selected_objects: o.select_set(False)
        for l in hard: l.select_set(True)
        bpy.context.view_layer.objects.active = hard[0]; bpy.ops.object.bake(type=typ, use_selected_to_active=False, use_clear=False, margin=6)
        for l, h in soft:
            for o in bpy.context.selected_objects: o.select_set(False)
            l.hide_render = False; h.select_set(True); l.select_set(True); bpy.context.view_layer.objects.active = l; d = .016 if l.name == 'suit_low' else .006
            bpy.ops.object.bake(type=typ, use_selected_to_active=True, use_clear=False, cage_extrusion=d, max_ray_distance=d * 2.2, margin=6); l.hide_render = True
        px = np.empty(SIZE * SIZE * 4, F); im.pixels.foreach_get(px); a = (np.clip(px.reshape(SIZE, SIZE, 4)[::-1, :, :3], 0, 1) * 255 + .5).astype(np.uint8)
        if ps == 'nrm': a[a[..., 2] < 118] = (128, 128, 255)
        i = Image.fromarray(a); i = i.resize((SIZE // 2, SIZE // 2), Image.LANCZOS) if ps == 'orm' else i; i.save(f'{MOD}/enemy_heavy_{ps}.webp', quality=dict(col=86, orm=84, nrm=88)[ps], method=6); log('baked', ps)
    for l, h, r in lows:
        l.hide_render = False
        if h: D.objects.remove(h)
    body = join([l for l, _, _ in lows], 'body'); me = body.data; names = [m.name for m in me.materials]; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); g = np.array([{'glow': 1, 'heat': 2}.get(n, 0) for n in names])[mi]
    me.materials.clear(); [me.materials.append(D.materials.new(n)) for n in ('breakwater', 'breakwater_glow', 'breakwater_heat')]; me.polygons.foreach_set('material_index', g.astype(np.int32)); me.update(); apply_mod(body, 'TRIANGULATE')
    ar = D.armatures.new('rig'); ao = D.objects.new('breakwater', ar); sc.collection.objects.link(ao); active(ao); bpy.ops.object.mode_set(mode='EDIT')
    for b in E.BONES: e = ar.edit_bones.new(b); e.head = HEADPOS[b].tolist(); e.tail = (HEADPOS[b] + V(0, 0, .12)).tolist()
    for b in E.BONES:
        if PARENT[b]: ar.edit_bones[b].parent = ar.edit_bones[PARENT[b]]
    bpy.ops.object.mode_set(mode='OBJECT'); body.parent = ao; md = body.modifiers.new('arm', 'ARMATURE'); md.object = ao
    import bmesh
    def only(name, keep):  # the lit parts stay whole at LOD1: they are what you aim at from far away
        o = dup(body, name); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index > 0) != keep], context='FACES'); bm.to_mesh(o.data); bm.free(); return o
    lit, l1 = only('lit', True), only('dull', False); md = l1.modifiers.new('d', 'DECIMATE'); md.ratio = 8000 / tris(l1); active(l1); bpy.ops.object.modifier_move_to_index(modifier='d', index=0); bpy.ops.object.modifier_apply(modifier='d'); l1.data.shade_smooth(); E.split_normals(l1)
    active(l1); lit.select_set(True); bpy.ops.object.join(); l1 = bpy.context.view_layer.objects.active; l1.name = 'body_lod1'; log('LOD0', tris(body), 'LOD1', tris(l1))
    ao['hand_R'] = [float(x) for x in hand_frame('R').ravel()]; ao['hand_L'] = [float(x) for x in hand_frame('L').ravel()]
    active(ao); body.select_set(True); l1.select_set(True); f = f'{MOD}/enemy_heavy.glb'; bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_yup=True, export_tangents=True, export_skins=True, export_animations=False, export_image_format='NONE', export_extras=True, export_influence_nb=4, export_attributes=False); log('glb', os.path.getsize(f) / 1e6, 'MB')
