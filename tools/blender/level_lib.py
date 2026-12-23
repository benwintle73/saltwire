import gzip
# Small modelling kit on top of bmesh: bevelled parts, tubes, extrusions, trusses, baked vertex AO, compact GLB writer.
# Coordinates are three.js style (Y up, metres). Vertex colour: rgb = sqrt(linear tint), a = AO. UV v is up.
import bpy, bmesh, numpy as np, json, struct, os, functools
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, '../../assets/textures'); MODELS = os.path.join(HERE, '../../assets/models')
ATLAS = json.load(open(os.path.join(TEX, 'level_atlas.json')))
TILE = dict(panel=2.2, paint=1.7, steel=1.3, concrete=2.6, wood=1.1, rubber=.9, wrap=1.2, glass=1., tarp=1.6, asphalt=2.4)
rng = np.random.default_rng(5)
# LO=1 python level_*.py ... writes the phone set level_*_lo.glb.bin: same shapes and sizes, without bevels, bolts and round sections nobody sees on a small screen
LO = os.environ.get('LO') == '1'
def lo_seg(seg, r): return seg if not LO else min(seg, 3 if r < .03 else 4 if r < .07 else 6 if r < .2 else 8 if r < .4 else 12 if r < .8 else 18)
def lo_path(P, tol):  # drop points that lie on the line through their neighbours
    if not LO or len(P) < 3: return P
    keep = [0]
    for i in range(1, len(P) - 1):
        a, b = P[keep[-1]], P[i + 1]; d = b - a; L = np.linalg.norm(d)
        if L < 1e-6 or max(np.linalg.norm(np.cross(P[j] - a, d)) / L for j in range(keep[-1] + 1, i + 1)) > tol: keep.append(i)
    return P[keep + [len(P) - 1]]
def srgb(h):  # '#rrggbb' -> linear
    if not isinstance(h, str): return np.array(h, float)
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def Rm(r): return np.array((Matrix.Rotation(r[1], 4, 'Y') @ Matrix.Rotation(r[0], 4, 'X') @ Matrix.Rotation(r[2], 4, 'Z')).to_3x3())
@functools.lru_cache(None)
def _box(sx, sy, sz, b, seg):
    if LO and b < .05: b = 0
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if b: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(b, sx * .45, sy * .45, sz * .45), segments=seg, profile=.6, affect='EDGES')
    bm.verts.index_update(); V = np.array([v.co for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); return V, F
class Mesh:
    def __init__(s, name): s.name = name; s.parts = {}
    # core: polygons in, per-loop area weighted normals inside `ang`, uv by box projection (local) or explicit per-loop uvs
    def add(s, V, F, mat, tint='#ffffff', at=(0, 0, 0), rot=(0, 0, 0), ang=50, uv=None, long=None, ao=None):
        V = np.asarray(V, float)
        if LO and mat in ('steel', 'paint', 'rubber') and np.ptp(V, axis=0).max() < .06: return s  # bolts, studs
        R = Rm(rot); W = V @ R.T + np.asarray(at, float); fn, fa, fc = [], [], []
        for f in F:
            p = W[f]; n = np.zeros(3)
            for i in range(1, len(f) - 1): n += np.cross(p[i] - p[0], p[i + 1] - p[0])
            l = np.linalg.norm(n); fn.append(n / (l or 1)); fa.append(l / 2); fc.append(p.mean(0))
        fn, fa = np.array(fn), np.array(fa); adj = {}
        for i, f in enumerate(F):
            for v in f: adj.setdefault(v, []).append(i)
        co = np.cos(np.radians(ang)); off = rng.random(2) * 7; ln = fn @ R; ext = V.max(0) - V.min(0) if len(V) else np.ones(3); T = TILE.get(mat, 1.); tint = srgb(tint); jit = 1 + rng.normal(0, .035) if mat != 'cont' else 1.
        for i, f in enumerate(F):
            N = []
            for v in f: a = [k for k in adj[v] if fn[k] @ fn[i] > co]; n = (fn[a] * (fa[a] ** 1.5 + 1e-9)[:, None]).sum(0); N.append(n / (np.linalg.norm(n) or 1))
            if callable(uv): U = np.array([uv(V[v], ln[i]) for v in f])
            elif uv is not None: U = np.asarray(uv[i], float)
            else:
                ax = int(np.argmax(np.abs(ln[i]))); a, b = [(2, 1), (0, 2), (0, 1)][ax]
                if mat == 'wood':  # grain (u) along the longest side of the part, face centred on one plank
                    if ext[b] > ext[a]: a, b = b, a
                    U = np.stack([V[f][:, a] / T + off[0], (V[f][:, b] - V[:, b].min()) / T + np.floor(off[1] * 8) / 8 + (.0625 - ext[b] / T / 2 if ext[b] < .16 else 0)], 1)
                else: U = V[f][:, [a, b]] / T + off
            q = s.parts.setdefault(mat, []); col = np.sqrt(np.clip(tint * jit, 0, 1))
            for j in range(1, len(f) - 1): q.append((W[[f[0], f[j], f[j + 1]]], np.array([N[0], N[j], N[j + 1]]), U[[0, j, j + 1]], col, fc[i], -1 if ao is None else ao))
        return s
    def box(s, c, d, mat='paint', tint='#ffffff', b=.012, rot=(0, 0, 0), seg=1, **k): V, F = _box(*[round(float(x), 5) for x in d], b, seg); return s.add(V, F, mat, tint, c, rot, **k)
    def b2(s, lo, hi, mat='paint', tint='#ffffff', b=.012, **k): lo, hi = np.array(lo, float), np.array(hi, float); return s.box((lo + hi) / 2, np.abs(hi - lo), mat, tint, b, **k)
    def strut(s, a, b, w, h=None, mat='paint', tint='#ffffff', bev=0, up=(0, 1, 0), caps=True):  # box beam a->b
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); z = d / L; u = np.array(up, float); x = np.cross(u, z)
        if np.linalg.norm(x) < 1e-3: x = np.cross((1, 0, 0), z)
        x /= np.linalg.norm(x); y = np.cross(z, x); V, F = _box(round(w, 5), round(h or w, 5), round(L, 5), bev, 1); F = F if caps else [f for f in F if np.ptp(V[f][:, 2]) > 1e-6]; R = np.stack([x, y, z], 1); return s._pre(V, F, R, (a + b) / 2, mat, tint)
    def _pre(s, V, F, R, at, mat, tint, **k):  # like add with a raw 3x3 (keeps local uv along the beam)
        T = TILE.get(mat, 1.); off = rng.random(2) * 5
        def uv(v, n): ax = int(np.argmax(np.abs(n))); a, b = [(2, 1), (0, 2), (0, 1)][ax]; a, b = (a, b) if ax == 2 or mat == 'wood' else ((b, a) if ax == 0 else (a, b)); return np.array([v[a], v[b]]) / T + off
        U = []; 
        for f in F:
            p = V[f]; n = np.cross(p[1] - p[0], p[2] - p[0]); U.append([uv(V[v], n) for v in f])
        return s.add(V @ R.T, F, mat, tint, at, uv=U, **k)
    def lathe(s, prof, seg=16, mat='steel', tint='#ffffff', at=(0, 0, 0), rot=(0, 0, 0), ang=40, capb=True, capt=True, **k):  # prof [(r,y)...] bottom to top
        seg = lo_seg(seg, max(p[0] for p in prof)); V, F, U = [], [], []; a = np.arange(seg) * 2 * np.pi / seg; T = TILE.get(mat, 1.); acc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(prof, float), axis=0).T))])
        for r, y in prof: V += [(r * np.cos(t), y, -r * np.sin(t)) for t in a]
        rm = max(p[0] for p in prof)
        for i in range(len(prof) - 1):
            for j in range(seg): k2 = (j + 1) % seg; F.append([i * seg + j, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + j]); u0, u1 = j * 2 * np.pi / seg * rm / T, (j + 1) * 2 * np.pi / seg * rm / T; U.append([(u0, acc[i] / T), (u1, acc[i] / T), (u1, acc[i + 1] / T), (u0, acc[i + 1] / T)])
        cap = lambda q: [(V[v][0] / T, V[v][2] / T) for v in q]
        if capb and prof[0][0] > 0: q = list(range(seg))[::-1]; F.append(q); U.append(cap(q))
        if capt and prof[-1][0] > 0: q = list(range((len(prof) - 1) * seg, len(prof) * seg)); F.append(q); U.append(cap(q))
        return s.add(V, F, mat, tint, at, rot, ang, uv=U, **k)
    def cyl(s, a, b, r, seg=10, mat='steel', tint='#ffffff', bev=0, r2=None, **k):
        bev = 0 if LO else bev; a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); q = Vector((0, 1, 0)).rotation_difference(Vector(d / L)); r2 = r if r2 is None else r2
        pr = [(r, 0), (r2, L)] if not bev else [(r - bev, 0), (r, bev), (r2, L - bev), (r2 - bev, L)]; t = Mesh('t'); t.lathe(pr, seg, mat, tint, **k); R = np.array(q.to_matrix())
        for P, N, U, C, c, o in t.parts.get(mat, []): s.parts.setdefault(mat, []).append((P @ R.T + a, N @ R.T, U, C, R @ c + a, o))
        return s
    def tube(s, pts, r, seg=6, mat='rubber', tint='#ffffff', caps=True):  # swept round section
        P = lo_path(np.array(pts, float), max(.012, r * .7)); seg = lo_seg(seg, r); n = len(P); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); u = np.cross(t[0], (0, 1, 0)); u = np.array([1., 0, 0]) if np.linalg.norm(u) < .1 else u / np.linalg.norm(u); V, F, U = [], [], []; T = TILE.get(mat, 1.); acc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) / T
        for i in range(n): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); V += [P[i] + r * (np.cos(a) * u + np.sin(a) * w) for a in np.arange(seg) * 2 * np.pi / seg]
        for i in range(n - 1):
            for j in range(seg): k = (j + 1) % seg; F.append([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j]); c = 2 * np.pi * r / seg / T; U.append([(j * c, acc[i]), ((j + 1) * c, acc[i]), ((j + 1) * c, acc[i + 1]), (j * c, acc[i + 1])])
        if caps: F += [list(range(seg))[::-1], list(range((n - 1) * seg, n * seg))]; U += [[(0, 0)] * seg] * 2
        return s.add(V, F, mat, tint, ang=70, uv=U)
    def hang(s, a, b, sag, r=.012, n=10, **k): a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n)[:, None]; P = a + (b - a) * t; P[:, 1] -= (4 * sag * t * (1 - t))[:, 0]; return s.tube(P, r, k.pop('seg', 5), **k)
    def extrude(s, prof, depth, mat='paint', tint='#ffffff', at=(0, 0, 0), rot=(0, 0, 0), b=0, n=1, **k):  # ccw xy profile, centred along z
        m = len(prof); bm = bmesh.new(); vs = [bm.verts.new((*p, -depth / 2)) for p in prof]; f = bm.faces.new(vs[::-1]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if b and not LO: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=1, affect='EDGES', clamp_overlap=True)
        if n > 1:
            for i in range(1, n): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -depth / 2 + depth * i / n), plane_no=(0, 0, 1))
        big = [f for f in bm.faces if len(f.verts) > 4]; big and bmesh.ops.triangulate(bm, faces=big)
        bm.verts.index_update(); V = np.array([v.co for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); return s.add(V, F, mat, tint, at, rot, **k)
    def quad(s, c, w, h, mat, rect, rot=(0, 0, 0), tint='#ffffff', off=0, ao=1.):  # atlas card facing +z before rot
        r = (ATLAS['decals'] if mat == 'decal' else ATLAS['signs'])[rect] if isinstance(rect, str) else rect; V = [(-w / 2, -h / 2, off), (w / 2, -h / 2, off), (w / 2, h / 2, off), (-w / 2, h / 2, off)]
        return s.add(V, [[0, 1, 2, 3]], mat, tint, c, rot, uv=[[(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]], ao=ao)
    def sw(s, c, d, col, mat='lamp', rot=(0, 0, 0), b=0):  # solid emissive block: all uvs on one swatch
        r = ATLAS['signs']['c_' + col]; m = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); V, F = _box(*[round(float(x), 5) for x in d], b, 1); return s.add(V, F, mat, '#ffffff', c, rot, uv=lambda v, n: m, ao=1.)
    def truss(s, a, b, w, h, n, mat='paint', tint='#ffffff', c=.08, d=.05, sides='xy'):  # box truss a->b, w horizontal, h vertical, open 4 chords
        a, b = np.array(a, float), np.array(b, float); z = (b - a) / np.linalg.norm(b - a); x = np.cross((0, 1, 0), z); x = np.array([1., 0, 0]) if np.linalg.norm(x) < .01 else x / np.linalg.norm(x); y = np.cross(z, x); K = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; pt = lambda k, t: a + (b - a) * t + x * K[k][0] * w / 2 + y * K[k][1] * h / 2
        for k in range(4): s.strut(pt(k, 0), pt(k, 1), c, c, mat, tint)
        for i in range(n):
            for k in range(4): k2 = (k + 1) % 4; A, B = (k, k2) if i % 2 else (k2, k); s.strut(pt(A, i / n), pt(B, (i + 1) / n), d, d, mat, tint, caps=False); i and not LO and s.strut(pt(k, i / n), pt(k2, i / n), d, d, mat, tint, caps=False)
        return s
    def ladder(s, x, z, y0, y1, yaw=0, tint='#c9a227', cage=False):  # faces +z before yaw
        R = Rm((0, yaw, 0)); p = lambda a, y, b: R @ np.array([a, y, b]) + (x, 0, z)
        for q in (-.22, .22): s.strut(p(q, y0, 0), p(q, y1, 0), .05, .02, 'paint', tint)
        for y in np.arange(y0 + .25, y1, .3): s.cyl(p(-.22, y, 0), p(.22, y, 0), .013, 5, 'steel')
        if cage:
            for y in np.arange(y0 + 2.3, y1 + .1, .9): s.tube([p(.36 * np.sin(t), y, .36 - .36 * np.cos(t)) for t in np.linspace(-2.6, 2.6, 9)], .016, 4, 'paint', tint)
            for t in (-1.8, 0 + np.pi, 1.8): s.strut(p(.36 * np.sin(t), y0 + 2.3, .36 - .36 * np.cos(t)), p(.36 * np.sin(t), y1, .36 - .36 * np.cos(t)), .03, .01, 'paint', tint)
        return s
    def rail(s, pts, h=1.05, step=1.6, tint='#c9a227', mat='paint', r=.022, kick=True, seg=6):  # handrail along a polyline
        P = np.array(pts, float)
        for a, b in zip(P[:-1], P[1:]):
            L = np.linalg.norm(b - a); n = max(1, round(L / step))
            for y in (h, h * .55): s.cyl(a + (0, y, 0), b + (0, y, 0), r, seg, mat, tint, capb=False, capt=False)
            kick and s.strut(a + (0, .07, 0), b + (0, .07, 0), .012, .12, mat, tint)
            for i in range(n + 1): q = a + (b - a) * i / n; s.cyl(q, q + (0, h, 0), r, seg, mat, tint, capb=False)
        return s
    def merge(s, o, at=(0, 0, 0), yaw=0):
        R = Rm((0, yaw, 0)); at = np.array(at, float)
        for m, q in o.parts.items(): s.parts.setdefault(m, []).extend((P @ R.T + at, N @ R.T, U, C, R @ c + at, a) for P, N, U, C, c, a in q)
        return s
    def bake(s, rays=40, dist=1.6, ground=0., floor=.28, extra=None):  # hemisphere AO against own geometry + ground
        T = [t for m, q in s.parts.items() if m not in ('decal', 'glass', 'dglass', 'sign', 'lamp', 'onlamp', 'onsign', 'offlamp', 'fence') for t in q]; V = np.concatenate([t[0] for t in T]) if T else np.zeros((0, 3)); G = np.array([[-300, ground, -300], [300, ground, -300], [300, ground, 300], [-300, ground, 300]]) if ground is not None else np.zeros((0, 3)); n = len(V)
        polys = [(i, i + 1, i + 2) for i in range(0, n, 3)] + ([(n, n + 1, n + 2), (n, n + 2, n + 3)] if ground is not None else []); bvh = BVHTree.FromPolygons([tuple(v) for v in V] + [tuple(v) for v in G], polys)
        i = np.arange(rays) + .5; ph = i * 2.399963; ct = np.sqrt(1 - i / rays); st = np.sqrt(1 - ct ** 2); D = np.stack([st * np.cos(ph), ct, st * np.sin(ph)], 1); memo = {}; s.ao = {}
        for m, q in s.parts.items():
            A = np.ones((len(q), 3))
            for ti, (P, N, U, C, c, o) in enumerate(q):
                if o >= 0: A[ti] = o; continue
                fnrm = np.cross(P[1] - P[0], P[2] - P[0]); fnrm /= np.linalg.norm(fnrm) or 1
                for j in range(3):
                    dl = np.linalg.norm(c - P[j]); key = (*np.round(P[j], 3), *np.round(N[j], 1), round(dl))
                    if key in memo: A[ti, j] = memo[key]; continue
                    y = N[j]; x = np.cross(y, (0, 1, 0) if abs(y[1]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); z = np.cross(x, y); W = D @ np.stack([x, y, z]); d = c - P[j]; org = Vector(P[j] + fnrm * .006 + d * min(.25, .02 / (dl + 1e-6) + .13)); h = 0  # sample pulled into the face so big panels are not blackened by their edges
                    for w in W: r = bvh.ray_cast(org, Vector(w), dist); h += (1 - (r[3] / dist)) ** .8 if r[0] is not None else 0
                    A[ti, j] = memo[key] = max(floor, 1 - h / rays)
            s.ao[m] = A
        return s
    def tris(s): return {m: len(q) for m, q in s.parts.items()}
def write_glb(path, meshes):
    if LO: path = path.replace('.glb', '_lo.glb')
    buf = bytearray(); views, acc, ms, nodes, mats = [], [], [], [], []
    def push(a, ct, ty, target, norm=False, mm=False):
        while len(buf) % 4: buf.append(0)
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=target)); buf.extend(a.tobytes()); d = dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=ty)
        if norm: d['normalized'] = True
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    tot = 0
    for M in meshes:
        pr = []
        for m, q in M.parts.items():
            if not q: continue
            P = (np.round(np.concatenate([t[0] for t in q]) * 2048) / 2048).astype('<f4'); N = np.concatenate([t[1] for t in q]); U = (np.round(np.concatenate([t[2] for t in q]) * 8192) / 8192).astype('<f4'); C = np.repeat(np.array([t[3] for t in q]), 3, 0); A = M.ao[m].reshape(-1, 1) if hasattr(M, 'ao') else np.ones((len(P), 1)); col = (np.clip(np.concatenate([C, A], 1), 0, 1) * 255 + .5).astype('u1'); nn = np.zeros((len(N), 4), 'i1'); nn[:, :3] = np.round(np.clip(N, -1, 1) * 127)
            rec = np.concatenate([np.round(P, 4).view('u4').reshape(-1, 3) if 0 else (np.round(P * 2e3)).astype('i8'), nn.astype('i8'), np.round(U * 4096).astype('i8'), col.astype('i8')], 1); _, ix, inv = np.unique(rec, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); order = np.argsort(ix); rank = np.empty_like(order); rank[order] = np.arange(len(order)); ix = ix[order]; inv = rank[inv]
            if m not in mats: mats.append(m)
            I = inv.astype('<u4' if len(ix) > 65535 else '<u2'); at = dict(POSITION=push(P[ix], 5126, 'VEC3', 34962, mm=True), NORMAL=push(nn[ix], 5120, 'VEC3', 34962, True), TEXCOORD_0=push(U[ix], 5126, 'VEC2', 34962), COLOR_0=push(col[ix], 5121, 'VEC4', 34962, True)); views[acc[at['NORMAL']]['bufferView']]['byteStride'] = 4
            pr.append(dict(attributes=at, indices=push(I, 5125 if I.itemsize == 4 else 5123, 'SCALAR', 34963), material=mats.index(m))); tot += len(I) // 3
        ms.append(dict(name=M.name, primitives=pr)); nodes.append(dict(name=M.name, mesh=len(ms) - 1)); print(f'{M.name:14s} {sum(M.tris().values()):7d}', {k: v for k, v in M.tris().items()})
    j = dict(asset=dict(version='2.0', generator='saltwire level_lib'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, materials=[dict(name=m) for m in mats], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))]); js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    while len(buf) % 4: buf.append(0)
    raw = (struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(buf)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + buf)
    with open(path, 'wb') as f: f.write(gzip.compress(raw, 9, mtime=0))  # .glb.bin is a gzipped GLB, level.js inflates it
    print(path, tot, 'tris', os.path.getsize(path) / 1e6, 'MB')
