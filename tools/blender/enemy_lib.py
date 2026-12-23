# Shared helpers for the Tidewatch contractor build: rig landmarks, SDF modelling, meshing, preview renders.
# Model space: metres, Z up, the man faces +Y, his right hand is +X. (glTF: faces -Z, right = +X, Y up)
import numpy as np, bpy, math, os
F = np.float32
WORK = os.environ.get('ENEMY_WORK', '/tmp/enemy_work'); os.makedirs(WORK, exist_ok=True)

def V(*a): return np.array(a, F)
def unit(a): a = np.asarray(a, F); return a / np.linalg.norm(a)
# ---------------------------------------------------------------- rig (right side; left mirrors x)
J = dict(hips=V(0, 0, 1.0), spine=V(0, -.012, 1.12), chest=V(0, -.018, 1.29), neck=V(0, -.022, 1.53), head=V(0, 0, 1.622), headtop=V(0, .01, 1.84),
         clavR=V(.03, .01, 1.478), uarmR=V(.188, -.018, 1.468), thighR=V(.098, 0, .955), shinR=V(.112, .014, .515), footR=V(.122, -.012, .108), toeR=V(.15, .16, .03))
J['farmR'] = J['uarmR'] + .285 * unit((.60, .03, -.80)); J['handR'] = J['farmR'] + .262 * unit((.48, .30, -.82))
for k in [k for k in J if k.endswith('R')]: J[k[:-1] + 'L'] = J[k] * V(-1, 1, 1)
GUN_BIND = V(0, .75, 1.2)
COAT = dict(coatFR=V(.12, .10, .98), coatBR=V(.12, -.11, .98)); COAT.update(coatFL=COAT['coatFR'] * V(-1, 1, 1), coatBL=COAT['coatBR'] * V(-1, 1, 1))
def hand_frame(side):
    f = unit(J['handR'] - J['farmR']); u = V(0, 1, 0); u = unit(u - f * u.dot(f)); n = np.cross(u, f)
    m = np.stack([f, u, n])
    return m if side == 'R' else m * V(-1, 1, 1)
PARENT = dict(hips=None, spine='hips', chest='spine', neck='chest', head='neck', clavL='chest', uarmL='clavL', farmL='uarmL', handL='farmL', clavR='chest', uarmR='clavR', farmR='uarmR', handR='farmR',
              thighL='hips', shinL='thighL', footL='shinL', thighR='hips', shinR='thighR', footR='shinR', coatFL='hips', coatFR='hips', coatBL='hips', coatBR='hips', gun=None, mag='gun')
HEADPOS = {**{b: J[b] for b in PARENT if b in J}, **COAT, 'gun': GUN_BIND, 'mag': GUN_BIND + V(0, .10, -.02)}

# ---------------------------------------------------------------- sdf ops
def ln(v): return np.sqrt((v * v).sum(-1))
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def sph(P, c, r): return ln(P - V(*c)) - r
def ell(P, c, r, R=None):
    q = P - V(*c); q = q @ np.asarray(R, F).T if R is not None else q; r = V(*r); k0 = ln(q / r); k1 = ln(q / (r * r)); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cap(P, a, b, r1, r2=None):
    a = V(*a); b = V(*b); r2 = r1 if r2 is None else r2; d = b - a; t = np.clip(((P - a) @ d) / d.dot(d), 0, 1); return ln(P - a - t[..., None] * d) - (r1 + (r2 - r1) * t)
def ecap(P, a, b, r1, r2, sx=1, sy=1):  # capsule with squashed x / y section (vertical-ish limbs)
    a = V(*a); b = V(*b); d = b - a; t = np.clip(((P - a) @ d) / d.dot(d), 0, 1); q = P - a - t[..., None] * d; q = q / V(sx, sy, 1); return (ln(q) - (r1 + (r2 - r1) * t)) * min(sx, sy)
def rbox(P, c, h, r=.0, R=None):
    q = P - V(*c); q = q @ np.asarray(R, F).T if R is not None else q; q = np.abs(q) - (V(*h) - r); return ln(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
def plane(P, c, n): return (P - V(*c)) @ unit(n)
def cyl(P, a, b, r, rnd=0.0):
    a = V(*a); b = V(*b); d = b - a; L = np.linalg.norm(d); d = d / L; t = (P - a) @ d; q = ln(P - a - t[..., None] * d) - (r - rnd); y = np.abs(t - L / 2) - (L / 2 - rnd)
    return np.sqrt(np.maximum(q, 0) ** 2 + np.maximum(y, 0) ** 2) + np.minimum(np.maximum(q, y), 0) - rnd
def rot(ax, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], F)
_rng = np.random.RandomState(7); _lat = _rng.rand(64, 64, 64).astype(F) * 2 - 1
def noise(P, freq, seed=0):  # value noise, C1
    q = P * F(freq) + F(seed * 17.3); i = np.floor(q).astype(np.int32); f = q - i; f = f * f * (3 - 2 * f); i &= 63; j = (i + 1) & 63; L = _lat
    x0, y0, z0, x1, y1, z1 = i[..., 0], i[..., 1], i[..., 2], j[..., 0], j[..., 1], j[..., 2]; fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    a = L[x0, y0, z0] * (1 - fx) + L[x1, y0, z0] * fx; b = L[x0, y1, z0] * (1 - fx) + L[x1, y1, z0] * fx; c = L[x0, y0, z1] * (1 - fx) + L[x1, y0, z1] * fx; d = L[x0, y1, z1] * (1 - fx) + L[x1, y1, z1] * fx
    return (a * (1 - fy) + b * fy) * (1 - fz) + (c * (1 - fy) + d * fy) * fz
def mirror(P): return np.concatenate([np.abs(P[..., :1]), P[..., 1:]], -1)

# ---------------------------------------------------------------- narrow band surface nets
def mesh_sdf(f, lo, hi, h, B=12, project=2):
    lo = V(*lo); n = np.ceil((V(*hi) - lo) / h).astype(int) + 1; nb = np.ceil(n / B).astype(int); n = nb * B + 1
    g = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3); c = lo + (g * B + B / 2) * F(h); dc = f(c.astype(F))
    D = np.empty(n, F); act = np.abs(dc) < B * h * 1.25
    for (i, j, k), d in zip(g, dc): D[i * B:i * B + B + 1, j * B:j * B + B + 1, k * B:k * B + B + 1] = d
    o = np.stack(np.meshgrid(*[np.arange(B + 1)] * 3, indexing='ij'), -1).reshape(-1, 3); A = g[act]
    for s in range(0, len(A), 96):
        a = A[s:s + 96]; P = (lo + (a[:, None] * B + o[None]) * F(h)).astype(F); d = f(P.reshape(-1, 3)).reshape(len(a), B + 1, B + 1, B + 1)
        for (i, j, k), e in zip(a, d): D[i * B:i * B + B + 1, j * B:j * B + B + 1, k * B:k * B + B + 1] = e
    S = D < 0; m = np.zeros(np.array(n) - 1, np.int8)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): m += S[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k]
    C = np.argwhere((m > 0) & (m < 8)); idx = -np.ones(m.shape, np.int32); idx[tuple(C.T)] = np.arange(len(C)); acc = np.zeros((len(C), 3), F); cnt = np.zeros(len(C), F)
    corner = lambda o: D[C[:, 0] + o[0], C[:, 1] + o[1], C[:, 2] + o[2]]
    for ax in range(3):
        for p in (0, 1):
            for q in (0, 1):
                a = [0, 0, 0]; a[(ax + 1) % 3] = p; a[(ax + 2) % 3] = q; b = list(a); b[ax] = 1; da, db = corner(a), corner(b); x = (da < 0) != (db < 0); t = np.where(x, da / np.where(x, da - db, 1), 0)
                pt = np.tile(np.array(a, F), (len(C), 1)); pt[:, ax] = t; acc[x] += pt[x]; cnt[x] += 1
    v = (lo + (C + acc / cnt[:, None]) * h).astype(F); Q = []
    for ax in range(3):
        a1, a2 = (ax + 1) % 3, (ax + 2) % 3; s0 = [slice(0, n[i]) for i in range(3)]; s1 = list(s0); s0[ax] = slice(0, n[ax] - 1); s1[ax] = slice(1, n[ax]); s0, s1 = tuple(s0), tuple(s1)
        E = np.argwhere(S[s0] != S[s1]); E = E[(E[:, a1] > 0) & (E[:, a2] > 0) & (E[:, a1] < n[a1] - 1) & (E[:, a2] < n[a2] - 1)]
        inn = S[tuple(E.T)]; e1 = np.eye(3, dtype=int)[a1]; e2 = np.eye(3, dtype=int)[a2]; q = np.stack([idx[tuple((E - o).T)] for o in (0 * e1, e1, e1 + e2, e2)], -1); q[~inn] = q[~inn][:, ::-1]; Q.append(q)
    Q = np.concatenate(Q); Q = Q[(Q >= 0).all(1)]
    for _ in range(project):
        e = h * .5; d = f(v); gr = np.stack([f(v + np.eye(3, dtype=F)[i] * e) - f(v - np.eye(3, dtype=F)[i] * e) for i in range(3)], -1) / (2 * e); v = v - (np.clip(d, -h, h) / np.maximum((gr * gr).sum(-1), .3))[:, None] * gr
    return v.astype(F), Q

# ---------------------------------------------------------------- blender glue
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def obj(name, v, f, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist() if isinstance(f, np.ndarray) else f); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if smooth: me.shade_smooth()
    return o
def verts(o): a = np.empty(len(o.data.vertices) * 3, F); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def setverts(o, v): o.data.vertices.foreach_set('co', np.asarray(v, F).ravel()); o.data.update()
def normals(o): a = np.empty(len(o.data.vertices) * 3, F); o.data.vertex_normals.foreach_get('vector', a); return a.reshape(-1, 3)
def active(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
def apply_mod(o, typ, **kw):
    active(o); m = o.modifiers.new('m', typ)
    for k, v in kw.items(): setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier=m.name); return o
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)
def join(objs, name):
    active(objs[0]); [o.select_set(True) for o in objs]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o
def dup(o, name): n = o.copy(); n.data = o.data.copy(); n.name = name; bpy.context.scene.collection.objects.link(n); return n
def edges_adj(o):
    e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); from scipy.sparse import coo_matrix, diags
    n = len(o.data.vertices); A = coo_matrix((np.ones(len(e) * 2, F), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); d = np.asarray(A.sum(1)).ravel(); return diags(1 / np.maximum(d, 1)) @ A
def preview(name, views=('front', 'side', 'back'), res=(520, 1000), c=(0, 0, .95), ortho=2.05, samples=12, objs=None, dark=False):
    """clay/colour turntable strip -> WORK/name.png"""
    from PIL import Image
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = False; s.cycles.max_bounces = 3; s.render.resolution_x, s.render.resolution_y = res; s.render.film_transparent = False; s.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .06, .075, 1) if not dark else (.01, .013, .02, 1)
    tmp = []
    for i, (loc, e, col, sz) in enumerate([((-2.5, 3, 3.2), 260, (1, .82, .62), 1.2), ((3.5, -1, 2.4), 200, (.6, .8, 1), 1.0), ((1.2, 3.5, .8), 40, (.8, .9, 1), 2)]):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.color = col; l.size = sz; o = bpy.data.objects.new('l', l); s.collection.objects.link(o); tmp.append((o, V(*loc)))
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = ortho; co = bpy.data.objects.new('c', cam); s.collection.objects.link(co); s.camera = co; from mathutils import Vector
    ims = []; A = dict(front=180, side=90, back=0, q=145, bq=35, left=270, fl=215)
    for v in views:
        a = math.radians(A[v] if isinstance(v, str) else v); cc = Vector(c); R = lambda p: Vector((-(p[0]) * math.cos(a) + p[1] * math.sin(a), -p[0] * math.sin(a) - p[1] * math.cos(a), p[2]))
        d = Vector((math.sin(a), -math.cos(a), .06)); co.location = cc + d * 5; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        for o, p in tmp: o.location = Vector((0, 0, 0)) + R(p) + Vector((c[0], c[1], c[2] - .95)); o.rotation_euler = (cc - o.location).to_track_quat('-Z', 'Y').to_euler()
        s.render.filepath = f'{WORK}/_p.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(f'{WORK}/_p.png').convert('RGB'))
    W = Image.new('RGB', (sum(i.width for i in ims), res[1])); x = 0
    for i in ims: W.paste(i, (x, 0)); x += i.width
    W.save(f'{WORK}/{name}.png'); [bpy.data.objects.remove(o) for o, _ in tmp]; bpy.data.objects.remove(co)
