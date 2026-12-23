# Stage 2: everything that is not cloth. Fitted armour plates, mask, gloves, boots, pack, belt, hose, rifle.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from enemy_lib import *
from enemy_soft import body, coat, coat_core, head_vol, smooth01
import bmesh
from mathutils import Vector

MATS = ['coat', 'trouser', 'plate', 'rubber', 'metal', 'strap', 'mask', 'glow', 'gun', 'glove', 'paint']
def mats():
    for m in MATS:
        if m not in bpy.data.materials: bpy.data.materials.new(m)
def setmat(o, m): o.data.materials.clear(); o.data.materials.append(bpy.data.materials[m]); return o

# ---------------------------------------------------------------- plates: 2D outline -> gridded -> projected on a volume -> solid + bevel
def outer_all(P): return coat(P)
def march(o, d, f, r=.45, it=40):
    p = o + d * r
    for _ in range(it): p = p - d * np.clip(f(p), -.02, .1)[:, None] * .8
    return p
def flat_panel(outline, du, dv, inset=.0, step=.0):
    """returns bmesh of a planar outline cut on a grid, with an optional inset rim step stored in z"""
    bm = bmesh.new(); vs = [bm.verts.new((u, v, 0)) for u, v in outline]; bm.faces.new(vs)
    if inset:
        f = bm.faces[:]; bmesh.ops.inset_individual(bm, faces=f, thickness=inset, depth=0, use_even_offset=True); bmesh.ops.inset_individual(bm, faces=f, thickness=inset * .3, depth=0, use_even_offset=True); inner = f
        for v in {v for f in inner for v in f.verts}: v.co.z = step
    us = [p[0] for p in outline]; vs = [p[1] for p in outline]
    def cuts(a, b, d): n = max(1, round((b - a) / d)); return [a + (b - a) * i / n for i in range(1, n)]
    for x in cuts(min(us), max(us), du): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0), dist=du * .12)
    for y in cuts(min(vs), max(vs), dv): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0), dist=dv * .12)
    return bm
def plate(name, outline, fmap, du, dv, thick=.007, bevel=.0022, inset=.011, step=-.0022, mat='plate', R=.13):
    """fmap(u, v) (arrays) -> position on surface, outward normal"""
    k = math.pi / 180 * R; bm = flat_panel([(a * k, b) for a, b in outline], du * k, dv, inset, step); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    v = verts(o).copy(); p, n = fmap(v[:, 0] / k, v[:, 1]); setverts(o, p + n * v[:, 2:3]); o.data.update()
    fn = np.array([f.normal[:] for f in o.data.polygons]); fc = np.array([f.center[:] for f in o.data.polygons]); i = np.argmin(((fc[:, None] - p[None]) ** 2).sum(-1), 1)
    if ((fn * n[i]).sum(1)).mean() < 0: o.data.flip_normals()
    apply_mod(o, 'SOLIDIFY', thickness=thick, offset=-1, use_even_offset=True); apply_mod(o, 'BEVEL', width=bevel, segments=1, limit_method='ANGLE', angle_limit=math.radians(38), harden_normals=False); o.data.shade_smooth(); apply_mod(o, 'WEIGHTED_NORMAL', keep_sharp=False, weight=80)
    return setmat(o, mat)
def around(a, b, ref, f, off, crown=None):
    """map (degrees around axis a->b from ref direction, metres along axis) on to volume f"""
    a = V(*a); ax = unit(V(*b) - a); r = unit(ref - ax * np.dot(ref, ax)); s = np.cross(ax, r)
    def m(u, v):
        t = np.radians(u)[:, None]; d = (np.cos(t) * r + np.sin(t) * s).astype(F); o = (a + v[:, None] * ax).astype(F); p = march(o, d, f); e = off if crown is None else off + crown(u, v)[:, None]
        h = .004; q1 = march((a + v[:, None] * ax).astype(F), (np.cos(t + .06) * r + np.sin(t + .06) * s).astype(F), f); q2 = march((a + (v + .012)[:, None] * ax).astype(F), d, f)
        n = np.cross(q1 - p, q2 - p); n /= np.maximum(ln(n), 1e-9)[:, None]; n = np.where((n * d).sum(1, keepdims=True) < 0, -n, n); n = n * .5 + d * .5; n /= ln(n)[:, None]; return p + n * e, n
    return m
def flipx(o, name):
    n = dup(o, name); v = verts(n) * V(-1, 1, 1); setverts(n, v); n.data.flip_normals(); return n
def sym(pts): return pts + [(-u, v) for u, v in reversed(pts) if abs(u) > 1e-6]
def prism(name, poly, half, mat, axis='x', bevel=.002, seg=1, x0=0., taper=1.0):
    """extrude side profile (y,z) across x"""
    n = len(poly); A = [(x0 - half * (taper if 0 else 1), y, z) for y, z in poly] + [(x0 + half, y, z) for y, z in poly]; ar = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n)); f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    if ar > 0: f = [q[::-1] for q in f]
    o = obj(name, A, f); return finish(o, mat, bevel, seg)
def finish(o, mat, bevel=.002, seg=1, ang=30):
    active(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    if bevel: apply_mod(o, 'BEVEL', width=bevel, segments=seg, limit_method='ANGLE', angle_limit=math.radians(ang), use_clamp_overlap=True)
    o.data.shade_smooth(); apply_mod(o, 'WEIGHTED_NORMAL', weight=80); return setmat(o, mat)
def box(name, c, h, mat, bevel=.003, R=None, seg=1):
    v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], F) * V(*h); v = v @ np.asarray(R, F).T if R is not None else v; o = obj(name, v + V(*c), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]); return finish(o, mat, bevel, seg)
def tube(name, a, b, r, mat, n=12, bevel=.0015, r2=None):
    a, b = V(*a), V(*b); r2 = r if r2 is None else r2; d = unit(b - a); u = unit(np.cross(d, V(.3, .9, .2) if abs(d[1]) < .9 else V(1, 0, 0))); w = np.cross(d, u); t = np.arange(n) / n * 2 * np.pi + np.pi / n; ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w
    return finish(obj(name, np.concatenate([a + ring * r, b + ring * r2]), [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]), mat, bevel)
def spline(P, n):
    P = np.array(P, float); m = len(P); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for s in np.linspace(0, m - 1 - 1e-6, n): i = int(s); t = s - i; a, b, c, d = P[i:i + 4]; out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out, F)
def sweep(name, path, rad, mat, n=10, close=True):
    path = np.array(path, F); T = np.gradient(path, axis=0); T /= ln(T)[:, None]; u = unit(np.cross(T[0], V(.2, .3, .9))); R = []
    for i, t in enumerate(T): u = unit(u - t * u.dot(t)); w = np.cross(t, u); a = np.arange(n) / n * 2 * np.pi; R.append(path[i] + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) * (rad(i) if callable(rad) else rad))
    k = len(path); f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)] + ([list(range(n))[::-1], [(k - 1) * n + j for j in range(n)]] if close else [])
    return finish(obj(name, np.concatenate(R), f), mat, 0)
def ribbon(name, pts, nrm, wid, th, mat='strap'):
    pts = np.array(pts, F); nrm = np.array(nrm, F); T = np.gradient(pts, axis=0); T /= ln(T)[:, None]; S = np.cross(T, nrm); S /= ln(S)[:, None]; k = len(pts); v = np.concatenate([pts - S * wid + nrm * th, pts + S * wid + nrm * th, pts + S * wid - nrm * th, pts - S * wid - nrm * th]); f = [[a * k + i, a * k + i + 1, ((a + 1) % 4) * k + i + 1, ((a + 1) % 4) * k + i] for a in range(4) for i in range(k - 1)] + [[0, k, 2 * k, 3 * k], [4 * k - 1, 3 * k - 1, 2 * k - 1, k - 1]]
    return finish(obj(name, v, f), mat, .0012, 1, 50)
def lowres(o, n, name):
    l = dup(o, name); apply_mod(l, 'DECIMATE', ratio=n / tris(l)); l.data.shade_smooth(); return l

# ---------------------------------------------------------------- sculpted parts (SDF, high poly)
def mask_sdf(P, raw=False):
    M = mirror(P); base = head_vol(P); d = base - .016
    # planar facets: brow, cheeks, jaw, all meeting on a centre keel
    for c, n, k in [((0, .137, 1.74), (.50, .84, .10), .006), ((0, .126, 1.785), (.34, .74, .58), .008), ((.060, .100, 1.690), (.86, .50, -.10), .006), ((.0, .150, 1.640), (.42, .84, -.36), .006), ((.052, .07, 1.625), (.70, .25, -.68), .008)]: d = smax(d, plane(M, c, n), k)
    d = smax(d, -(P[..., 1] - .018 - .25 * np.maximum(P[..., 2] - 1.74, 0)), .004); d = smax(d, P[..., 2] - 1.835, .006)
    if raw: return d
    d0 = d
    # sensor slot: one slim visor line, dropping toward the temples
    z = P[..., 2] - (1.732 - M[..., 0] * .22 - 1.2 * M[..., 0] ** 2); slot = np.maximum(np.maximum(np.abs(z) - .0052, M[..., 0] - .072), .02 - P[..., 1]); d = smax(d, -np.maximum(slot, -(d0 + .0095)), .0016)
    rec = np.maximum(np.maximum(np.abs(z + .002) - .0155, M[..., 0] - .082), .02 - P[..., 1]); d = smax(d, -np.maximum(rec, -(d0 + .0034)), .0018)
    # respirator: central wedge block with vent ribs, two angled canisters
    sn = rbox(P, (0, .132, 1.650), (.030, .026, .034), .006, rot('x', -14)); sn = smax(sn, plane(M, (.024, .150, 1.650), (.75, .62, 0)), .004); d = smin(d, sn, .005)
    for i in range(4): d = smax(d, -rbox(P, (0, .163 - .0022 * i, 1.670 - i * .0115), (.0165, .008, .0026), .001, rot('x', -14)), .0012)
    a, b = V(.046, .098, 1.652), V(.080, .146, 1.622); ax = unit(b - a); can = cyl(M, a, b, .0285, .003); can = smin(can, cyl(M, a, a + ax * .024, .0325, .003), .002); t = (M - b) @ ax; q = ln(M - b - t[..., None] * ax); can = smax(can, -np.maximum(np.maximum(q - .0215, .0165 - q), -t - .004), .001); can = smax(can, -np.maximum(q - .011, -t - .003), .001)
    ta = (M - a) @ ax; qr = ln(M - a - ta[..., None] * ax)
    for g in (.030, .0375, .045): can = smax(can, -(np.sqrt((qr - .0287) ** 2 + (ta - g) ** 2) - .0022), .0008)
    d = smin(d, can, .003)
    # temple bolts and jaw seam
    d = np.minimum(d, cyl(M, (.070, .048, 1.700), (.108, .050, 1.700), .013, .0025)); d = smax(d, -(np.abs(plane(M, (.060, .10, 1.688), (.12, .1, 1))- .0) - .0011 + 10 * np.maximum(0, .035 - M[..., 0])), .001)
    return d
def balaclava(P): return smax(smin(head_vol(P) - .006, cap(P, (0, -.02, 1.50), (0, -.004, 1.66), .072, .066), .03) - .0014 * np.sin(P[..., 2] * 520) * smooth01(-(P[..., 2] - 1.66), 0, .02), np.minimum(P[..., 1] - .03, 9) - 1.5 * np.maximum(0, 1.60 - P[..., 2]), .01)

FI = [(.090, .031, -.001, .0100), (.094, .0105, -.004, .0104), (.090, -.0105, -.003, .0100), (.082, -.0300, .001, .0088)]; PH = [(.043, .026, .021), (.047, .030, .022), (.043, .028, .021), (.034, .021, .019)]
def glove(Q, side, wrap):
    """hand-local (f, u, n). wrap: 'grip' = pistol grip with trigger finger, 'cup' = wide support grip"""
    f, u, n = Q[..., 0], Q[..., 1], Q[..., 2]
    d = rbox(Q, (.050, .001, .001), (.045, .040, .0145), .0135); d = smin(d, ell(Q, (.036, .024, .013), (.032, .019, .017)), .012); d = smin(d, ell(Q, (.040, -.024, .010), (.040, .016, .014)), .012); d = smin(d, cap(Q, (-.035, 0, 0), (.02, 0, 0), .031, .029), .016)
    A = {'grip': [(20, 52, 82), (58, 142, 205), (60, 146, 208), (60, 146, 208)], 'cup': [(30, 82, 128), (34, 88, 134), (38, 94, 140), (44, 102, 150)]}[wrap]
    for (mf, mu, mn, r), L, an in zip(FI, PH, A):
        p = V(mf, mu, mn); r = r + .0012; k = rbox(Q, p - V(.004, 0, .0085), (.0085, .0085, .005), .0035); prev = p - V(.02, 0, 0)
        for i, (l, a) in enumerate(zip(L, an)):
            q = p + l * V(math.cos(math.radians(a)), -.0015 * mu / .03, math.sin(math.radians(a))); rr = r * (1 - .07 * i); c = cap(Q, p, q, rr, rr * .93); crease = np.exp(-(ln(Q - p) / .0045) ** 2) * .0; d = smin(d, c + crease, .0045 if i else .008); p = q
        d = np.minimum(d, np.maximum(k, -100))
    T = [V(.022, .030, .010), V(.052, .046, .026), V(.082, .044, .040), V(.103, .036, .050)] if wrap == 'grip' else [V(.022, .030, .010), V(.048, .056, .022), V(.072, .070, .036), V(.090, .078, .047)]
    for i, (a, b) in enumerate(zip(T, T[1:])): d = smin(d, cap(Q, a, b, .0142 - .0012 * i, .0130 - .0012 * i), .006)
    pl = rbox(Q, (.052, .002, -.0165), (.028, .030, .004), .003); d = smin(d, pl, .002)                                        # back-of-hand guard
    d = smin(d, smax(cap(Q, (-.055, 0, 0), (.004, 0, 0), .0395, .0365), np.abs(f + .026) - .026, .003), .003)                     # wrist cuff
    d = smax(d, -(np.abs(f + .026) - .0022 + 20 * np.maximum(0, .0345 - np.sqrt(u * u + n * n))), .001)
    d = d + .0011 * noise(Q, 130, 3) * smooth01(-np.abs(f - .02), -.05, -.01); return d
def boot(P):
    a = J['footR']; t = J['toeR']; dr = unit((t - a) * V(1, 1, 0)); rt = np.cross(dr, V(0, 0, 1)); o = V(a[0], a[1], 0); q = P - o; y, x, z = q @ dr, q @ rt, P[..., 2]
    L = np.stack([x, y, z], -1); wd = .046 + .008 * smooth01(y, .02, .12) - .004 * smooth01(-y, 0, .08)
    up = ell(L, (0, .055, .046), (.049, .150, .053)); up = smin(up, ell(L, (0, .148, .040), (.049, .060, .039)), .03); up = smin(up, ell(L, (0, -.030, .062), (.044, .056, .072)), .03); up = smin(up, cap(L, (0, .035, .075), (0, 0, .13), .044, .050), .04)
    k = J['shinR'] - V(a[0], a[1], 0); kx, ky = float(k @ rt), float(k @ dr); top = V(kx * .55, ky * .55 - .004, .335); sh = ecap(L, (0, -.008, .10), top, .051, .073, .95, 1.06); up = smin(up, smax(sh, z - .335, .004), .03)
    up = up + .0016 * np.sin((z - .10) * 260 + 2 * noise(L, 18, 2)) * np.exp(-((z - .135) / .035) ** 2) + .0012 * noise(L, 38, 5)
    out = np.sqrt((x / wd) ** 2 + (np.maximum(np.abs(y - .056) - .10, 0) / .054) ** 2) - 1; sole = smax(out * .046 - .004, np.abs(z - .017) - .017, .004); sole = smax(sole, -(np.maximum(np.abs(y + .002) - .02, z - .010)), .003)
    tread = np.maximum(np.abs((y % .024) - .012) - .0035, z - .009); sole = smax(sole, -np.maximum(tread, (np.abs(x) < .012) * 1.), .0015); d = np.minimum(smax(up, .018 - z, .003), sole)
    cap_ = smax(smax(up - .0045, .138 - y - .25 * (z - .03), .003), .02 - z, .003); d = smin(d, cap_, .0015)                         # toe cap
    for zz, tilt in ((.150, .35), (.225, .12), (.300, 0)):
        w = z - zz - tilt * (y - .02) * -.6; d = smin(d, smax(up - .0045, np.abs(w) - .0105, .002), .0015); d = smin(d, rbox(L, (.056 + (zz - .15) * .1, .02, zz - tilt * 0), (.007, .013, .013), .003), .002)
    return d

# ---------------------------------------------------------------- assembly
def rifle():
    P = []; g = lambda *a, **k: P.append(prism(*a, **k))
    g('rcv', [(-.115, .004), (-.115, .054), (-.085, .066), (.155, .066), (.175, .052), (.175, -.002), (.120, -.020), (-.055, -.014)], .0205, 'gun', bevel=.003); g('rcvp', [(-.070, .012), (-.070, .046), (-.055, .056), (.060, .056), (.075, .044), (.075, .020), (.055, .008)], .0235, 'gun', bevel=.0015)
    g('port', [(.085, .022), (.085, .050), (.145, .050), (.150, .040), (.140, .022)], .0225, 'metal', bevel=.0012); g('rail', [(-.05, .064), (-.035, .080), (.235, .080), (.250, .064)], .0105, 'metal', bevel=.0015)
    for i in range(10): P.append(box('rt', (0, -.018 + i * .025, .0822), (.0125, .0075, .0032), 'metal', .001, seg=1))
    g('hg', [(.165, .058), (.190, .069), (.350, .063), (.385, .046), (.372, .012), (.345, -.004), (.185, -.012), (.165, -.004)], .0225, 'gun', bevel=.0045); g('hgp', [(.200, .010), (.200, .050), (.330, .047), (.352, .036), (.340, .010)], .0262, 'gun', bevel=.0018)
    for i in range(4): P += [prism('vent', [(.214 + i * .032, .018), (.222 + i * .032, .042), (.236 + i * .032, .042), (.228 + i * .032, .018)], .0268, 'metal', bevel=.0008, seg=1)]
    P += [tube('brl', (0, .36, .033), (0, .455, .033), .0092, 'metal', 10), tube('muz', (0, .432, .033), (0, .508, .033), .0172, 'metal', 8, .002), tube('bore', (0, .505, .033), (0, .5095, .033), .0085, 'rubber', 8, 0), tube('gas', (0, .33, .054), (0, .405, .052), .0065, 'metal', 8)]
    for i in range(3): P.append(box('ms', (0, .452 + i * .018, .033), (.0182, .0038, .0065), 'rubber', .0008, seg=1))
    g('stk', [(-.110, .050), (-.150, .050), (-.300, .060), (-.310, .054), (-.310, .026), (-.180, .018), (-.110, .012)], .0145, 'gun', bevel=.003); g('stk2', [(-.300, .040), (-.310, -.052), (-.285, -.062), (-.262, -.050), (-.248, -.006), (-.215, .024)], .0135, 'gun', bevel=.003); g('strut', [(-.262, -.040), (-.255, -.022), (-.105, .004), (-.100, -.012)], .009, 'gun', bevel=.002); g('butt', [(-.306, .064), (-.322, .060), (-.326, -.060), (-.306, -.066)], .0185, 'rubber', bevel=.003)
    g('grip', [(-.030, -.008), (.022, -.012), (.012, -.050), (.004, -.112), (-.044, -.106), (-.034, -.050)], .0150, 'rubber', bevel=.006, seg=3)
    g('mag', [(.068, -.010), (.122, -.014), (.134, -.090), (.152, -.160), (.100, -.172), (.082, -.095)], .0125, 'gun', bevel=.0025); g('magb', [(.099, -.163), (.153, -.150), (.158, -.166), (.103, -.181)], .0155, 'rubber', bevel=.002); g('well', [(.058, -.004), (.130, -.008), (.134, -.036), (.064, -.034)], .0185, 'gun', bevel=.002)
    P += [box('tg1', (0, .042, -.050), (.005, .024, .0022), 'metal', .001, rot('x', 6)), box('tg2', (0, .064, -.034), (.005, .0022, .017), 'metal', .001), box('trg', (0, .030, -.030), (.003, .003, .014), 'metal', .001, rot('x', 15))]
    g('opt', [(-.008, .082), (-.012, .124), (.006, .134), (.088, .134), (.112, .120), (.108, .082)], .0195, 'gun', bevel=.004); P += [box('lens', (0, .1115, .108), (.0125, .0022, .0115), 'glow', .001), box('oeye', (0, -.0105, .106), (.0125, .002, .0125), 'rubber', .001), box('omnt', (0, .05, .078), (.0165, .034, .008), 'metal', .0015), tube('chg', (.018, .02, .058), (.036, .014, .058), .0055, 'metal', 8), box('lite', (-.031, .30, .035), (.0095, .038, .0125), 'gun', .003), box('led', (-.0235, -.02, .034), (.0012, .012, .0025), 'glow', .0004, seg=1), box('led', (.0240, -.02, .034), (.0012, .012, .0025), 'glow', .0004, seg=1)]
    mg = [x for x in P if x.name.split('.')[0] in ('mag', 'magb')]; o = join([x for x in P if x not in mg], 'gun_low'); m = join(mg, 'mag_low'); setverts(o, verts(o) + GUN_BIND); setverts(m, verts(m) + GUN_BIND); return o, m

def build(soft):
    """returns [(low, high or None, rule)]"""
    out = []; add = lambda o, rule, hi=None: out.append((o, hi, rule)); f = outer_all; T0 = V(0, -.02, 0)
    pr = lambda *a: print('  hard:', *a, flush=True)
    # sculpts
    v, q = mesh_sdf(mask_sdf, (-.14, -.02, 1.55), (.14, .20, 1.86), .0013); mh = setmat(obj('mask_hi', v, q), 'mask'); pr('mask', len(v)); add(lowres(mh, 3400, 'mask_low'), 'head', mh)
    def slit(P): M = mirror(P); z = P[..., 2] - (1.732 - M[..., 0] * .22 - 1.2 * M[..., 0] ** 2); r = mask_sdf(P, True); return np.maximum.reduce([np.abs(z) - .0060, M[..., 0] - .073, .02 - P[..., 1], r + .0065, -(r + .0115)])
    v, q = mesh_sdf(slit, (-.09, .0, 1.68), (.09, .17, 1.76), .0016, project=0); s = setmat(obj('slit', v, q), 'glow'); add(lowres(s, 260, 'slit_low'), 'head')
    v, q = mesh_sdf(balaclava, (-.14, -.15, 1.47), (.14, .17, 1.88), .0035); bh = setmat(obj('bala_hi', v, q), 'strap'); add(lowres(bh, 700, 'bala_low'), 'bala', bh)
    for side, wrap in (('R', 'grip'), ('L', 'cup')):
        v, q = mesh_sdf(lambda Q: glove(Q, side, wrap), (-.07, -.065, -.045), (.165, .115, .085), .0014); H = hand_frame(side); w = J['hand' + side]; o = obj('glove_hi' + side, w + v @ H, q)
        if side == 'L': o.data.flip_normals()
        setmat(o, 'glove'); pr('glove', len(v)); add(lowres(o, 1700, 'glove_low' + side), 'hand' + side, o)
    v, q = mesh_sdf(boot, (.02, -.14, -.004), (.26, .26, .35), .0021); o = setmat(obj('boot_hiR', v, q), 'rubber'); pr('boot', len(v)); l = lowres(o, 1350, 'boot_lowR'); add(l, 'bootR', o); add(flipx(l, 'boot_lowL'), 'bootL', flipx(o, 'boot_hiL'))
    # chest armour: keeled breastplate + two abdominal lames + collar plate
    fwd = V(0, 1, 0); up = V(0, 0, 1); fc_ = coat_core; C = lambda off, cr=None: around((0, -.02, 0), (0, -.02, 1), fwd, fc_, off, cr)
    keel = lambda u, v: .012 * np.exp(-(u / 9) ** 2) * smooth01(v, 1.25, 1.36) + .006 * smooth01(v, 1.27, 1.33) * (1 - smooth01(v, 1.41, 1.47))
    add(plate('chest', sym([(0, 1.238), (16, 1.238), (24, 1.252), (44, 1.262), (58, 1.300), (62, 1.375), (54, 1.440), (40, 1.474), (22, 1.482), (13, 1.462), (0, 1.460)]), C(.010, keel), 12, .045, .009, .0028, inset=.012, step=-.003), 'chest')
    pec = sym([(0, 1.330), (12, 1.330), (18, 1.345), (40, 1.350), (49, 1.372), (46, 1.418), (36, 1.448), (22, 1.454), (14, 1.436), (0, 1.434)]); add(plate('chestU', pec, C(.0165, keel), 12, .04, .009, .0026, inset=.009, step=-.0025), 'chest')
    add(plate('stern', sym([(0, 1.262), (12, 1.264), (16, 1.286), (10, 1.312), (0, 1.314)]), C(.016, keel), 7, .03, .007, .002, inset=0), 'chest')
    add(plate('ab1', sym([(0, 1.176), (34, 1.186), (52, 1.206), (56, 1.234), (30, 1.236), (0, 1.232)]), C(.010, lambda u, v: .006 * np.exp(-(u / 11) ** 2)), 9, .03, .007, inset=0), 'spine')
    add(plate('ab2', sym([(0, 1.108), (32, 1.116), (48, 1.132), (52, 1.160), (30, 1.164), (0, 1.160)]), C(.008, lambda u, v: .005 * np.exp(-(u / 11) ** 2)), 9, .03, .007, inset=0), 'spinelow')
    # shoulders: three overlapping lames
    s, e, w = J['uarmR'], J['farmR'], J['handR']; ax = unit(e - s); ref = V(.62, .02, .78)
    def lame(n, oc, off, cr, rule, **k):
        a = plate(n + 'R', oc, around(s, e, ref, f, off, cr), 20, .042, .008, .0026, **k); add(a, rule + 'R'); add(flipx(a, n + 'L'), rule + 'L')
    dome = lambda u, v: .010 * np.exp(-((v + .0) / .05) ** 2)
    lame('pau1', [(-74, -.012), (-40, -.050), (0, -.062), (42, -.050), (76, -.010), (70, .040), (40, .062), (0, .070), (-38, .062), (-70, .038)], .018, dome, 'pau'); lame('pau2', [(-64, .050), (0, .064), (64, .050), (58, .096), (30, .112), (0, .118), (-30, .112), (-58, .096)], .013, None, 'pau2', inset=0); lame('pau3', [(-54, .100), (0, .114), (54, .100), (44, .142), (0, .166), (-44, .142)], .009, None, 'uarm', inset=0)
    # forearm bracers, elbow cops
    def limb(n, a, b, ref, oc, off, cr, rule, du=22, dv=.05, **k):
        o = plate(n + 'R', oc, around(a, b, ref, f if n in ('brc', 'elb') else lower, off, cr), du, dv, .007, .0024, **k); add(o, rule + 'R'); add(flipx(o, n + 'L'), rule + 'L')
    ro = V(.9, .25, .55); limb('brc', e, w, ro, [(-70, .075), (-34, .058), (34, .058), (70, .075), (62, .170), (34, .212), (-34, .212), (-62, .170)], .009, lambda u, v: .005 * np.exp(-(u / 20) ** 2), 'farm')
    limb('elb', e - ax * .05, e + ax * .1, V(.75, -.62, .25), [(-48, .020), (0, .004), (48, .020), (56, .055), (40, .090), (0, .102), (-40, .090), (-56, .055)], .008, lambda u, v: .012 * np.exp(-(u / 28) ** 2 - ((v - .055) / .035) ** 2), 'elbow', inset=0)
    # knees + greaves
    k, a, t = J['shinR'], J['footR'], J['thighR']; rf = V(.10, 1, 0)
    def lower(P):
        M = mirror(P); return np.minimum(smin(ecap(M, t, k + V(.004, 0, .02), .112, .092, 1, 1.05), cap(M, k + V(.004, -.002, 0), a + V(.002, -.005, .17), .088, .076), .03), boot(P) if P[:, 2].min() < .36 else 9)
    limb('knee', (k[0], k[1] - .005, k[2] + .1), (k[0], k[1] - .005, k[2] - .1), rf, [(-34, .034), (-20, .018), (20, .018), (34, .034), (50, .072), (46, .112), (20, .146), (0, .154), (-20, .146), (-46, .112), (-50, .072)], .008, lambda u, v: .012 * np.exp(-(u / 24) ** 2) + .009 * np.exp(-((v - .080) / .022) ** 2), 'knee', 18, .036, inset=.009)
    limb('shin', (k[0], k[1] - .006, k[2]), (a[0], a[1] - .002, a[2]), rf, [(-66, .080), (-30, .070), (0, .082), (30, .070), (66, .080), (60, .200), (46, .262), (20, .300), (-20, .300), (-46, .262), (-60, .200)], .013, lambda u, v: .012 * np.exp(-(u / 13) ** 2), 'shin', 20, .07)
    pr('plates')
    # belt, pouches, hip plates
    n = 40; th = np.linspace(0, 360, n + 1)[:-1]; m = around((0, -.012, 0), (0, -.012, 1), fwd, fc_, .004); ring = [m(th, np.full(n, z))[0] for z in (1.054, 1.096)]; m2 = around((0, -.012, 0), (0, -.012, 1), fwd, fc_, .0095); ro_ = [m2(th, np.full(n, z))[0] for z in (1.056, 1.094)]
    v = np.concatenate([ring[0], ro_[0], ro_[1], ring[1]]); fc = [[a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i] for a in range(3) for i in range(n)]; add(finish(obj('belt', v, fc), 'strap', .001, 1), 'hips')
    def onbelt(n_, ang, z, h, mat, lid=True, rule='hips', out_=0.):
        p, nn = around((0, -.012, 0), (0, -.012, 1), fwd, fc_, .008)(np.array([float(ang)]), np.array([float(z)])); p, nn = p[0], unit(nn[0] * V(1, 1, 0)); R = np.stack([np.cross(nn, up), nn, up], 1); o = [box(n_, p + nn * (h[1] + out_), h, mat, .004, R)]
        if lid: o += [box(n_, p + nn * (h[1] + .003 + out_) + up * (h[2] - .012), (h[0] + .003, h[1] + .003, .016), mat, .004, R), box(n_, p + nn * (2 * h[1] + .006 + out_) + up * (h[2] - .026), (.009, .003, .012), 'metal', .001, R)]
        add(join(o, n_), rule)
    onbelt('buckle', 0, 1.075, (.026, .006, .021), 'metal', False); onbelt('mag1', -27, 1.050, (.034, .016, .058), 'strap'); onbelt('mag2', -52, 1.046, (.034, .016, .058), 'strap'); onbelt('util', 40, 1.050, (.044, .021, .046), 'strap'); onbelt('can', -112, 1.035, (.030, .027, .060), 'strap'); onbelt('pch', 128, 1.040, (.050, .024, .050), 'strap')
    H = plate('hipR', [(66, .800), (84, .780), (104, .800), (112, .90), (108, 1.0), (92, 1.030), (74, 1.026), (62, .97), (60, .87)], around((0, -.012, 0), (0, -.012, 1), fwd, fc_, .021), 11, .05, .007, .0024, inset=.011); add(H, 'coatR'); add(flipx(H, 'hipL'), 'coatL')
    # shoulder harness
    for sg in (1, -1):
        c = V(.098, -.02, 1.33); an = np.radians(np.linspace(-6, 176, 22)); d = np.stack([0 * an, np.cos(an), np.sin(an)], -1).astype(F); p = march(np.tile(c, (22, 1)).astype(F), d, fc_, .4); p = p + d * .005
        add(ribbon('harn', p * V(sg, 1, 1), d, .019, .0028), 'chest')
    # back pack: chamfered case, side radio, top roll, whip aerial
    B = [prism('pack', [(-.150, 1.135), (-.235, 1.135), (-.262, 1.165), (-.272, 1.400), (-.246, 1.458), (-.150, 1.470)], .132, 'plate', bevel=.010, seg=3), prism('packp', [(-.200, 1.195), (-.268, 1.195), (-.283, 1.215), (-.288, 1.350), (-.276, 1.372), (-.200, 1.372)], .092, 'plate', bevel=.005), prism('packv', [(-.20, 1.392), (-.279, 1.392), (-.272, 1.424), (-.20, 1.43)], .070, 'rubber', bevel=.002), box('radio', (-.150, -.205, 1.330), (.026, .040, .105), 'gun', .006), box('radf', (-.1765, -.205, 1.360), (.003, .028, .040), 'rubber', .001), box('batt', (.146, -.205, 1.255), (.020, .044, .085), 'gun', .006)]
    for x in (-.075, .075): B += [box('pstr', (x, -.206, 1.30), (.013, .0865, .171), 'strap', .003)]
    for i in range(5): B += [box('rib', (0, -.2885, 1.225 + i * .027), (.066, .004, .0065), 'metal', .0015, seg=1)]
    B += [tube('roll', (-.150, -.205, 1.507), (.150, -.205, 1.507), .046, 'coat', 16, .006), tube('rs', (-.082, -.205, 1.507), (-.060, -.205, 1.507), .0485, 'strap', 16, .001), tube('rs', (.060, -.205, 1.507), (.082, -.205, 1.507), .0485, 'strap', 16, .001), tube('ab', (-.152, -.222, 1.43), (-.152, -.224, 1.475), .0095, 'metal', 8), tube('ae', (-.152, -.224, 1.47), (-.170, -.268, 1.905), .0042, 'rubber', 6, 0, .0022), box('pled', (-.1802, -.205, 1.405), (.0015, .010, .004), 'glow', .0005, seg=1), box('pled2', (.100, -.2615, 1.432), (.018, .002, .004), 'glow', .0005, R=rot('x', 0), seg=1)]
    add(join(B, 'pack'), 'chest')
    # chest radio, lamp, hose from respirator
    p, nn = C(.024)(np.array([-33.]), np.array([1.462])); nn = unit(nn[0] * V(1, 1, .3)); R = np.stack([np.cross(nn, up), nn, unit(np.cross(np.cross(nn, up), nn))], 1); p = p[0]; add(join([box('crad', p + nn * .004, (.020, .013, .036), 'gun', .003, R), box('cled', p + nn * .0175 + R[:, 2] * .018, (.010, .001, .0028), 'glow', .0004, R, 1), tube('cant', p + R[:, 2] * .034 + R[:, 0] * .012, p + R[:, 2] * .075 + R[:, 0] * .014, .004, 'rubber', 8)], 'chestrad'), 'chest')
    path = spline([(.016, .148, 1.622), (.040, .168, 1.585), (.085, .160, 1.545), (.128, .118, 1.520), (.146, .055, 1.545), (.140, -.03, 1.575), (.122, -.12, 1.55), (.105, -.185, 1.50)], 44); add(sweep('hose', path, lambda i: .0135 if i % 2 else .0112, 'rubber', 7), 'hose')
    g_, m_ = rifle(); add(g_, 'gun'); add(m_, 'mag'); pr('all'); return out

if __name__ == '__main__':
    reset(); mats(); parts = build(None); n = 0
    for lo, hi, r in parts:
        n += tris(lo)
        if hi: hi.hide_render = True
        print(lo.name, tris(lo), r)
    print('total', n)
    cols = dict(coat=(.05, .07, .08), plate=(.25, .27, .26), rubber=(.02, .02, .022), metal=(.2, .2, .21), strap=(.06, .055, .045), mask=(.10, .11, .12), glow=(1, .35, .03), gun=(.05, .055, .06), glove=(.03, .03, .035), trouser=(.05, .05, .055), paint=(.5, .2, .05))
    for m in bpy.data.materials:
        if m.name in cols: m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*cols[m.name], 1); b.inputs['Roughness'].default_value = .45
    bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/hard.blend'); preview('hard', ('front', 'q', 'side', 'back')); preview('head', ('front', 'q', 'side'), (700, 700), (0, .03, 1.68), .42, 24); preview('gun', ('side', 'q', 'left'), (900, 500), tuple(GUN_BIND + V(0, .09, 0)), .9, 24)
    preview('hands', (90, 0, 180, 270), (600, 600), tuple(J['handR'] + V(0, .03, -.05)), .3, 24); preview('handl', (90, 0, 180, 270), (600, 600), tuple(J['handL'] + V(0, .03, -.05)), .3, 24); preview('bootp', ('side', 'q', 'back'), (600, 600), (.12, .05, .25), .6, 24)
