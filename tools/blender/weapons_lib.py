# Shared hard-surface modelling + bake helpers for the first-person weapons.
# Authoring units are millimetres: x right, y forward (muzzle), z up, bore axis x=0 z=0. Exported in metres.
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'models')
TMP = os.environ.get('WTMP', '/tmp/saltwire_weapons'); os.makedirs(TMP, exist_ok=True)
S = 0.001
parts = {}   # moving-part name -> [objects]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); parts.clear()


def new(name, verts, faces, mat, part='body'):
    me = bpy.data.meshes.new(name); me.from_pydata([Vector(v) for v in verts], [], faces); me.validate()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob['mat'] = mat
    if part: parts.setdefault(part, []).append(ob)
    return ob


def apply(ob):
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); ob.modifiers.clear(); old = ob.data; ob.data = me
    bpy.data.meshes.remove(old); return ob


def bevel(ob, w, seg=2, ang=28):
    if w <= 0: return ob
    m = ob.modifiers.new('b', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(ang); m.use_clamp_overlap = True
    return apply(ob)


def cut(ob, *cutters):
    for c in cutters:
        m = ob.modifiers.new('c', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = 'MANIFOLD'; apply(ob)
        assert len(ob.data.polygons), ob.name
        for p in parts.values():
            if c in p: p.remove(c)
        bpy.data.objects.remove(c)
    # tidy slivers left by the boolean so bevels behave
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.02); bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges); bm.to_mesh(ob.data); bm.free()
    return ob


# --- primitives -------------------------------------------------------------
def loft(name, rings, mat, bev=1, seg=2, part='body', closed=False, ang=28):
    n = len(rings[0]); v = [p for r in rings for p in r]; f = []; R = len(rings)
    for i in range(R - (0 if closed else 1)):
        a, b = i * n, ((i + 1) % R) * n
        for k in range(n): f.append((a + k, a + (k + 1) % n, b + (k + 1) % n, b + k))
    if not closed: f += [tuple(range(n))[::-1], tuple(range((R - 1) * n, R * n))]
    return bevel(new(name, v, f, mat, part), bev, seg, ang)


def sec(y, pts): return [(x, y, z) for x, z in pts]


def octa(w, z0, z1, ct, cb=None, wt=None):  # chamfered box section. w half width, wt half width at top, ct/cb chamfer heights
    cb = ct if cb is None else cb; wt = w - ct if wt is None else wt
    return [(-w + cb, z0), (w - cb, z0), (w, z0 + cb), (w, z1 - ct), (wt, z1), (-wt, z1), (-w, z1 - ct), (-w, z0 + cb)]


def rrect(w, h, r, n=4, cx=0, cz=0):  # rounded rectangle, half sizes
    out = []
    for qx, qz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); out.append((cx + qx * (w - r) + r * math.cos(a), cz + qz * (h - r) + r * math.sin(a)))
    return out


def prism(name, pts, x0, x1, mat, bev=1, seg=2, part='body', taper=0):  # side profile (y,z) extruded across x. taper insets the x1 face
    c = np.mean(pts, 0); n = len(pts); v = [(x0, y, z) for y, z in pts]
    for y, z in pts:
        d = np.array([y, z]) - c; d = d * (1 - taper / (np.hypot(*d) or 1)); v.append((x1, c[0] + d[0], c[1] + d[1]))
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)]
    return bevel(new(name, v, f, mat, part), bev, seg)


def box(name, c, s, mat, bev=1, seg=2, part='body', rot=None):  # centre, full size, rot degrees
    M = Euler([math.radians(a) for a in rot]).to_matrix() if rot else Matrix.Identity(3)
    v = [M @ Vector((((i & 1) - .5) * s[0], (((i >> 1) & 1) - .5) * s[1], ((i >> 2) - .5) * s[2])) + Vector(c) for i in range(8)]
    return bevel(new(name, v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat, part), bev, seg)


def frame(d):
    d = Vector(d).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); return u, u.cross(d), d


def ring(p, u, w, r, n, phase=0): return [p + (u * math.cos(2 * math.pi * k / n + phase) + w * math.sin(2 * math.pi * k / n + phase)) * r for k in range(n)]


def lathe(name, p0, axis, prof, mat, n=24, bev=0, seg=2, part='body', phase=0, ang=28, closed=False):  # prof [(distance along axis, radius)]
    u, w, d = frame(axis); p0 = Vector(p0); return loft(name, [ring(p0 + d * t, u, w, r, n, phase) for t, r in prof], mat, bev, seg, part, closed, ang)


def cyl(name, p0, p1, r, mat, n=24, bev=.8, seg=2, part='body', phase=0):
    d = Vector(p1) - Vector(p0); return lathe(name, p0, d, [(0, r), (d.length, r)], mat, n, bev, seg, part, phase)


def tube(name, p0, p1, r, ri, mat, n=24, bev=.6, seg=2, part='body'):  # open bore
    d = Vector(p1) - Vector(p0); L = d.length; return lathe(name, p0, d, [(0, r), (L, r), (L, ri), (0, ri)], mat, n, bev, seg, part, closed=True)


def ringprism(name, outer, inner, y0, y1, mat, bev=1, seg=2, part='body'):  # hollow frame along y: xz outlines with equal point counts
    return loft(name, [sec(y0, outer), sec(y1, outer), sec(y1, inner), sec(y0, inner)], mat, bev, seg, part, closed=True)


def sidering(name, outer, inner, x0, x1, mat, bev=1, seg=2, part='body'):  # hollow frame in side profile (trigger guards)
    f = lambda x, P: [(x, y, z) for y, z in P]; return loft(name, [f(x0, outer), f(x1, outer), f(x1, inner), f(x0, inner)], mat, bev, seg, part, closed=True)


def screw(p, n, r=3, part='body', mat='steel', h=1.6):  # socket-head screw, slightly proud
    u, w, d = frame(n); p = Vector(p)
    return loft('screw', [ring(p + d * t, u, w, q, 12) for t, q in ((-1, r), (h - .5, r), (h, r - .5), (h, r * .52), (h - 1.3, r * .5))], mat, 0, 1, part)


def mirror_x(ob, part='body'):
    me = ob.data.copy(); me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals(); o = bpy.data.objects.new(ob.name + '_m', me); bpy.context.collection.objects.link(o); o['mat'] = ob['mat']; parts.setdefault(part, []).append(o); return o


def move(ob, d): ob.data.transform(Matrix.Translation(Vector(d))); return ob


def rail(y0, y1, z, mat='gunmetal', part='body', w=10.5, pitch=10.0):  # accessory rail with real teeth
    box('railbase', (0, (y0 + y1) / 2, z + 1.5), (w * 1.5, y1 - y0, 4), mat, .6, 1, part); n = int((y1 - y0) // pitch)
    for i in range(n):
        y = y0 + (i + .5) * pitch + ((y1 - y0) - n * pitch) / 2; h = pitch * .27
        pts = [(-w * .75, z + 3), (w * .75, z + 3), (w, z + 5.2), (w, z + 6.4), (w - 1.6, z + 8), (-w + 1.6, z + 8), (-w, z + 6.4), (-w, z + 5.2)]
        loft('tooth', [sec(y - h, pts), sec(y + h, pts)], mat, .45, 1, part)


# --- engraving (red) / paint marks (green): drawn in gun millimetres, projected during the bake -----------
class Sheet:
    PX = 6
    ENG, PNT = (255, 0, 0), (0, 255, 0)
    def __init__(s, u0, u1, v0, v1, flip=False): s.b = (u0, u1, v0, v1); s.flip = flip; s.im = Image.new('RGB', (int((u1 - u0) * s.PX), int((v1 - v0) * s.PX))); s.d = ImageDraw.Draw(s.im)
    def p(s, u, v): return ((u - s.b[0]) * s.PX, (s.b[3] - v) * s.PX)
    # u is the left end of the text as laid out on the sheet; left-side sheets are seen with +y to the left, so they flip
    def text(s, u, v, t, size, col=ENG, font='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', rot=0):
        f = ImageFont.truetype(font, int(size * s.PX)); w = int(f.getlength(t)) + 8; h = int(size * s.PX * 1.5); t_ = Image.new('L', (w, h)); ImageDraw.Draw(t_).text((4, h // 2), t, 255, f, anchor='lm')
        if rot: t_ = t_.rotate(rot, expand=True)
        if s.flip: t_ = t_.transpose(Image.FLIP_LEFT_RIGHT)
        x, y = s.p(u, v); s.im.paste(Image.new('RGB', t_.size, col), (int(x), int(y - t_.size[1] / 2)), t_)
    def poly(s, pts, col): s.d.polygon([s.p(*q) for q in pts], fill=col)
    def line(s, pts, w, col): s.d.line([s.p(*q) for q in pts], fill=col, width=int(w * s.PX), joint='curve')
    def circ(s, u, v, r, w, col): x, y = s.p(u, v); q = r * s.PX; s.d.ellipse((x - q, y - q, x + q, y + q), outline=col, width=int(w * s.PX))
    def save(s, n): f = f'{TMP}/{n}.png'; s.im.save(f); return f, s.b


# --- bake materials: base / wear colour (linear), roughness, metalness, wear amount, bump kind --------------
MATS = {
    'polymer':  dict(base=(.034, .036, .039), wear=(.105, .108, .112), rough=.56, metal=0, wmetal=0, amt=.75, bump='grain'),
    'polymer2': dict(base=(.060, .064, .068), wear=(.15, .155, .16), rough=.5, metal=0, wmetal=0, amt=.75, bump='grain'),
    'stipple':  dict(base=(.030, .031, .033), wear=(.08, .08, .085), rough=.7, metal=0, wmetal=0, amt=.5, bump='stipple'),
    'rubber':   dict(base=(.022, .022, .024), wear=(.05, .05, .05), rough=.78, metal=0, wmetal=0, amt=.4, bump='grain'),
    'gunmetal': dict(base=(.155, .158, .165), wear=(.56, .54, .51), rough=.40, metal=1, wmetal=1, amt=1.15, bump='pit'),
    'dark':     dict(base=(.085, .088, .095), wear=(.50, .48, .46), rough=.36, metal=1, wmetal=1, amt=1.1, bump='pit'),
    'steel':    dict(base=(.42, .41, .40), wear=(.66, .64, .61), rough=.30, metal=1, wmetal=1, amt=.8, bump='brush'),
    'bronze':   dict(base=(.44, .235, .105), wear=(.80, .50, .27), rough=.34, metal=1, wmetal=1, amt=1.0, bump='brush'),
    'brass':    dict(base=(.62, .42, .16), wear=(.8, .62, .32), rough=.26, metal=1, wmetal=1, amt=.5, bump='brush'),
    'paint':    dict(base=(.42, .145, .018), wear=(.30, .29, .28), rough=.46, metal=0, wmetal=1, amt=1.5, bump='pit'),
    'enamel':   dict(base=(.150, .185, .190), wear=(.52, .50, .47), rough=.42, metal=0, wmetal=1, amt=1.2, bump='pit'),   # sea-grey deck paint over steel
    'bore':     dict(base=(.012, .013, .015), wear=(.03, .03, .03), rough=.62, metal=0, wmetal=0, amt=.1, bump='grain', plain=True),   # inside of tubes: takes no markings
    'glass':    dict(base=(.010, .022, .040), wear=(.02, .04, .06), rough=.16, metal=1, wmetal=1, amt=.1, bump='grain'),
    'hull':     dict(base=(.018, .105, .12), wear=(.05, .2, .22), rough=.42, metal=0, wmetal=0, amt=.5, bump='grain'),
    'black':    dict(base=(.012, .012, .013), wear=(.03, .03, .03), rough=.5, metal=0, wmetal=0, amt=.2, bump='grain'),
}


class N:  # tiny node-graph helper
    def __init__(s, nt): s.nt = nt
    def add(s, t, i=None, **k):
        n = s.nt.nodes.new(t)
        for a, b in k.items(): setattr(n, a, b)
        for a, b in (i or {}).items(): s.set(n, a, b)
        return n
    def set(s, n, a, b):
        q = n.inputs[a]
        if isinstance(b, bpy.types.NodeSocket): s.nt.links.new(b, q)
        else: q.default_value = b
    def m(s, op, a, b=0., c=0., clamp=False): return s.add('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def mul(s, a, b, clamp=False): return s.m('MULTIPLY', a, b, clamp=clamp)
    def plus(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mx(s, a, b): return s.m('MAXIMUM', a, b, clamp=True)
    def ss(s, x, a, b): return s.add('ShaderNodeMapRange', {'Value': x, 'From Min': a, 'From Max': b}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b):
        c = lambda v: (*v, 1) if isinstance(v, tuple) else v
        return s.add('ShaderNodeMix', {0: f, 6: c(a), 7: c(b)}, data_type='RGBA').outputs[2]
    def fmix(s, f, a, b): return s.add('ShaderNodeMix', {0: f, 2: a, 3: b}, data_type='FLOAT').outputs[0]
    def scale(s, v, k): return s.add('ShaderNodeVectorMath', {0: v, 'Scale': k}, operation='SCALE').outputs[0]
    def noise(s, vec, scale, detail=4., rough=.55, sc=(1, 1, 1)):
        v = s.add('ShaderNodeVectorMath', {0: vec, 1: sc}, operation='MULTIPLY').outputs[0]; return s.add('ShaderNodeTexNoise', {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs[0]


def bake_material(name, d, sheets):
    """Material with three switchable outputs: colour (emit), AO/rough/metal (emit), bumped surface (normal)."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); g = N(nt)
    geo = g.add('ShaderNodeNewGeometry'); P = geo.outputs['Position']; mm = g.scale(P, 1000.)
    AO = lambda dist, inside=False, k=8: g.add('ShaderNodeAmbientOcclusion', {'Distance': dist}, samples=k, inside=inside).outputs['AO']
    ao, tight, edge = AO(.022), AO(.005), g.sub(1., AO(.0022, True, 12))
    big, mid, fine = g.noise(P, 28., 5.), g.noise(P, 130., 5., .62), g.noise(P, 700., 3.)
    scr, scr2 = g.noise(P, 300., 2., .5, (1, .06, 1)), g.noise(P, 260., 2., .5, (.4, .5, .05)); A = d['amt']
    # worn edges: convexity broken up by noise, plus sparse scratches and rubbed patches
    e = g.plus(g.plus(edge, g.mul(g.sub(mid, .5), .55)), g.mul(g.sub(big, .5), .5)); w = g.mul(g.ss(e, .34, .60), A, True)
    sc = g.mul(g.ss(g.m('MAXIMUM', scr, g.sub(scr2, .02)), .70, .745), g.ss(big, .46, .62)); w = g.mx(w, g.mul(sc, .55 * min(1, A)))
    if d['bump'] == 'pit': w = g.mx(w, g.mul(g.ss(g.plus(g.mul(mid, .7), g.mul(big, .5)), .74, .80), .35 * A))
    grime = g.mul(g.sub(1., g.ss(tight, .35, .95)), g.ss(big, .3, .6), True)
    sep = g.add('ShaderNodeSeparateXYZ', {0: mm}); ns = g.add('ShaderNodeSeparateXYZ', {0: geo.outputs['Normal']}); engr = paint = 0.
    for side, (img, b) in ({} if d.get('plain') else sheets).items():
        u, v = (sep.outputs[1], sep.outputs[2]) if side != 'T' else (sep.outputs[0], sep.outputs[1])
        uv = g.add('ShaderNodeCombineXYZ', {0: g.m('DIVIDE', g.sub(u, float(b[0])), float(b[1] - b[0])), 1: g.m('DIVIDE', g.sub(v, float(b[2])), float(b[3] - b[2]))}).outputs[0]
        t = g.add('ShaderNodeTexImage', {0: uv}, extension='CLIP'); t.image = bpy.data.images.load(img, check_existing=True); t.image.colorspace_settings.name = 'Non-Color'
        c = g.add('ShaderNodeSeparateColor', {0: t.outputs[0]}); k = g.m('GREATER_THAN', {'L': g.mul(ns.outputs[0], -1.), 'R': ns.outputs[0], 'T': ns.outputs[2]}[side], .8)
        engr = g.mx(engr, g.mul(c.outputs[0], k)); paint = g.mx(paint, g.mul(c.outputs[1], k))
    paint = g.mul(paint, g.sub(1., g.ss(g.plus(mid, g.mul(w, .8)), .56, .66)), True)
    col = g.scale(g.mix(w, d['base'], d['wear']), g.plus(.72, g.mul(big, .56)))
    col = g.mix(g.mul(grime, .75), col, (.05, .038, .028) if d['metal'] else (.020, .017, .013)); col = g.mix(g.mul(paint, .9), col, (.52, .53, .50)); col = g.mix(g.mul(engr, .7), col, (.018, .017, .016))
    r = g.plus(g.plus(d['rough'], g.mul(g.sub(big, .5), .34)), g.mul(g.sub(mid, .5), .30)); r = g.fmix(g.mul(w, .75), r, .27 if d['wmetal'] else .42)
    r = g.fmix(paint, g.plus(r, g.mul(grime, .28)), .55); r = g.mx(g.fmix(engr, r, .75), .16)
    me = g.mul(g.fmix(w, float(d['metal']), float(d['wmetal'])), g.sub(1., g.mul(g.mx(grime, g.mx(paint, engr)), .8)), True)
    h = g.mul(engr, -.45)  # millimetres
    if d['bump'] == 'grain': h = g.plus(h, g.mul(fine, .035))
    if d['bump'] == 'pit': h = g.plus(g.plus(h, g.mul(g.ss(mid, .62, .74), -.09)), g.mul(fine, .02))
    if d['bump'] == 'brush': h = g.plus(h, g.mul(scr, .03))
    if d['bump'] == 'stipple': vo = g.add('ShaderNodeTexVoronoi', {'Vector': mm, 'Scale': .52, 'Smoothness': .2}, feature='SMOOTH_F1'); h = g.plus(h, g.mul(g.ss(vo.outputs[0], .55, .1), .55))
    h = g.plus(h, g.mul(g.plus(sc, w), -.05)); bp = g.add('ShaderNodeBump', {'Strength': 1., 'Distance': .001, 'Height': h})
    orm = g.add('ShaderNodeCombineColor', {0: ao, 1: r, 2: me}).outputs[0]; out = g.add('ShaderNodeOutputMaterial'); img = g.add('ShaderNodeTexImage')
    return mat, dict(col=g.add('ShaderNodeEmission', {'Color': col}), orm=g.add('ShaderNodeEmission', {'Color': orm}), nrm=g.add('ShaderNodeBsdfDiffuse', {'Normal': bp.outputs[0]}), out=out, img=img)


def finish(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.dissolve_degenerate(bm, dist=1e-3, edges=bm.edges); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    me = ob.data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    m = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 80; m.mode = 'FACE_AREA'
    m = ob.modifiers.new('t', 'TRIANGULATE'); m.keep_custom_normals = True; apply(ob)
    me = ob.data; nl = [Vector(c.vector) for c in me.corner_normals]; fix = False  # slivers can end up with nonsense weighted normals
    for p in me.polygons:
        for i in p.loop_indices:
            if nl[i].dot(p.normal) < .25: nl[i] = Vector(p.normal); fix = True
    if fix: me.normals_split_custom_set(nl)


def build_objects(prefix, mats):
    """Join each moving part and scale to metres. mats: kind -> material"""
    obs = {}
    for part, lst in parts.items():
        if not lst: continue
        for o in lst: o.data.materials.clear(); o.data.materials.append(mats[o['mat']]); finish(o)
        bpy.ops.object.select_all(action='DESELECT')
        for o in lst: o.select_set(True)
        bpy.context.view_layer.objects.active = lst[0]
        if len(lst) > 1: bpy.ops.object.join()
        o = lst[0]; o.name = f'{prefix}_{part}'; o.data.name = o.name; o.data.transform(Matrix.Scale(S, 4)); obs[part] = o
    return obs


def _islands(bm, uv):
    bm.faces.ensure_lookup_table(); seen = set()
    for f0 in bm.faces:
        if f0.index in seen: continue
        isl = [f0]; seen.add(f0.index); q = [f0]
        while q:
            for l in q.pop().loops:
                for k in l.edge.link_loops:
                    if k.face.index not in seen and (l[uv].uv - k.link_loop_next[uv].uv).length < 1e-6 and (l.link_loop_next[uv].uv - k[uv].uv).length < 1e-6: seen.add(k.face.index); q.append(k.face); isl.append(k.face)
        yield isl


def unwrap(obs, margin=.0016, scale=None):
    """One atlas over all parts (UVMap) + a metric box projection for tiling rain/detail (UVDetail, 1 unit = 1 m)."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=.2, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:  # equalise texel density per island, then shrink what the player hardly sees
        bm = bmesh.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.active
        for isl in _islands(bm, uv):
            A = sum(f.calc_area() for f in isl) or 1e-12; U = 0
            for f in isl:
                q = [l[uv].uv for l in f.loops]; U += abs(sum(q[i].x * q[i - 1].y - q[i - 1].x * q[i].y for i in range(len(q)))) / 2
            c = sum((f.calc_center_median() * f.calc_area() for f in isl), Vector()) / A; n = sum((f.normal * f.calc_area() for f in isl), Vector()) / A
            k = math.sqrt(A / max(U, 1e-12)) * (scale(c / S, n) if scale else 1)
            q = [l[uv].uv for f in isl for l in f.loops]; ext = max(max(a.x for a in q) - min(a.x for a in q), max(a.y for a in q) - min(a.y for a in q)); pts = [v.co for f in isl for v in f.verts]; diag = (Vector([max(p[i] for p in pts) for i in range(3)]) - Vector([min(p[i] for p in pts) for i in range(3)])).length
            k = min(k, 1.6 * diag / max(ext, 1e-9))  # degenerate slivers must not blow up the atlas
            for f in isl:
                for l in f.loops: l[uv].uv *= k
        bm.to_mesh(o.data); bm.free()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, margin=margin, margin_method='FRACTION', shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:
        me = o.data; d = me.uv_layers.new(name='UVDetail'); me.uv_layers.active_index = 0
        for p in me.polygons:
            a = max(range(3), key=lambda i: abs(p.normal[i])); i, j = ((1, 2), (0, 1), (0, 1))[a] if a != 1 else (0, 2)
            for li in p.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; d.data[li].uv = (co[i], co[j])


def cycles(samples):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
    if not sc.world: sc.world = bpy.data.worlds.new('w')
    return sc


def bake(obs, nodes, prefix, size, samples=6, offsets={}):
    """Bake colour / ORM / normal of the assembled weapon into webp atlases."""
    sc = cycles(samples); bpy.ops.object.select_all(action='DESELECT'); cp = []
    for o in obs: c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); c.data.transform(Matrix.Translation(Vector(offsets.get(o.name, (0, 0, 0))))); c.select_set(True); cp.append(c); o.hide_render = True
    bpy.context.view_layer.objects.active = cp[0]
    if len(cp) > 1: bpy.ops.object.join()
    J = cp[0]; b = sc.render.bake; b.margin = max(3, size // 400); b.margin_type = 'EXTEND'; b.use_selected_to_active = False
    for key, typ in (('col', 'EMIT'), ('orm', 'EMIT'), ('nrm', 'NORMAL')):
        im = bpy.data.images.new(f'{prefix}_{key}', size, size, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        for m, d in nodes.values(): d['img'].image = im; m.node_tree.nodes.active = d['img']; m.node_tree.links.new(d[key].outputs[0], d['out'].inputs[0])
        sc.cycles.samples = samples if key != 'nrm' else 3
        bpy.ops.object.bake(type=typ, normal_space='TANGENT'); save(im, prefix, key, size)
    bpy.data.objects.remove(J)
    for o in obs: o.hide_render = False


def save(im, prefix, key, size):
    a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(size, size, 4)[::-1, :, :3]
    if key == 'col': a = np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055)  # store sRGB
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/weapons_{prefix}_{key}.webp', quality={'col': 88, 'orm': 86, 'nrm': 91}[key], method=5)


def tri_count(obs): return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)


def preview(path, cam, target, fov=54, size=(960, 540), samples=24):
    """Quick Cycles look (metres): warm key, cyan rim, dim teal fill."""
    sc = cycles(samples); sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = size
    for o in [o for o in bpy.data.objects if o.name.startswith('_pv')]: bpy.data.objects.remove(o)
    cd = bpy.data.cameras.new('_pv'); c = bpy.data.objects.new('_pvcam', cd); bpy.context.collection.objects.link(c); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = 12 / math.tan(math.radians(fov / 2)); cd.clip_start = .01
    c.location = cam; c.rotation_euler = (Vector(target) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    for loc, col, e, s in (((-.9, -.1, .7), (1, .62, .3), 14, .25), ((.6, 1.0, .5), (.35, .75, 1), 16, .5), ((.1, -.9, .9), (.6, .75, .9), 5, .8)):
        l = bpy.data.lights.new('_pv', 'AREA'); l.energy = e; l.color = col; l.size = s; o = bpy.data.objects.new('_pvl', l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, .1, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.05, .08, .1, 1); sc.view_settings.view_transform = 'AgX'
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def preview_materials():  # plain principled look for modelling previews
    r = {}
    for k, d in MATS.items():
        m = bpy.data.materials.new('pv_' + k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*d['base'], 1); b.inputs['Metallic'].default_value = d['metal']; b.inputs['Roughness'].default_value = d['rough']; r[k] = m
    return r
