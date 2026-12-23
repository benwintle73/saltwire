# Stage 3: soft.blend (enemy_soft.py) + hard parts -> low poly, skin weights, UV atlas, Cycles bake, LODs, enemy.glb
# usage: enemy_build.py [preview] [size=2048]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from enemy_lib import *
import enemy_hard as H, time, json
from enemy_soft import smooth01
from PIL import Image
A = sys.argv[1:]; SIZE = next((int(a[5:]) for a in A if a.startswith('size=')), 2048); FAST = 'preview' in A
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/models/enemy.glb')); t0 = time.time(); log = lambda *a: print(f'[{time.time() - t0:6.1f}]', *a, flush=True)
BONES = list(PARENT); LIVERY = True  # enemy_heavy.py switches the contractor's paint off

# ---------------------------------------------------------------- skin weights: joint-plane blends, never raw distance
def weights(rule, v):
    n = len(v); W = {b: np.zeros(n, F) for b in BONES}; one = np.ones(n, F); S = np.where(v[:, 0] >= 0, 1, -1); M = np.abs(v[:, 0]); m = np.stack([M, v[:, 1], v[:, 2]], 1); z = v[:, 2]; side = lambda b, w: (W[b + 'R'].__iadd__(np.where(S > 0, w, 0)), W[b + 'L'].__iadd__(np.where(S > 0, 0, w)))
    s, e, w = J['uarmR'], J['farmR'], J['handR']; k, a, t = J['shinR'], J['footR'], J['thighR']
    def torso(w0):
        sp = smooth01(z, 1.06, 1.18); ch = smooth01(z, 1.19, 1.33); nk = smooth01(z, 1.50, 1.60); hd = smooth01(z, 1.585, 1.665); W['hips'] += w0 * (1 - sp); W['spine'] += w0 * (sp - ch); W['chest'] += w0 * (ch - nk); W['neck'] += w0 * (nk - hd); W['head'] += w0 * hd
    if rule in ('hips', 'spine', 'chest', 'head', 'gun', 'mag') or rule[:-1] in ('hand', 'farm', 'uarm'): W[rule] += one
    elif rule == 'spinelow': W['hips'] += .45; W['spine'] += .55
    elif rule == 'bala': h = smooth01(z, 1.56, 1.665); c = 1 - smooth01(z, 1.48, 1.54); W['head'] += h; W['chest'] += c * (1 - h); W['neck'] += (1 - c) * (1 - h)
    elif rule == 'hose': h = smooth01(v[:, 1] + (z - 1.58) * 1.5, .06, .17); W['head'] += h; W['chest'] += 1 - h
    elif rule[:-1] == 'pau': d = rule[-1]; W['clav' + d] += .5; W['uarm' + d] += .5
    elif rule[:-1] == 'pau2': d = rule[-1]; W['clav' + d] += .22; W['uarm' + d] += .78
    elif rule[:-1] == 'elbow': d = rule[-1]; W['uarm' + d] += .5; W['farm' + d] += .5
    elif rule[:-1] == 'knee': d = rule[-1]; W['shin' + d] += .62; W['thigh' + d] += .38
    elif rule[:-1] == 'shin': W[rule] += one
    elif rule[:-1] == 'boot': d = rule[-1]; f = 1 - smooth01(z - .15 * (v[:, 1] - .02), .10, .165); W['foot' + d] += f; W['shin' + d] += 1 - f
    elif rule in ('coatR', 'coatL'): d = 'R' if v[:, 0].mean() > 0 else 'L'; f = smooth01(v[:, 1], -.075, .075); q = 1 - smooth01(1.035 - z, 0, .16); W['coatF' + d] += f * (1 - q); W['coatB' + d] += (1 - f) * (1 - q); W['hips'] += q  # same field as the cloth below it
    elif rule == 'coat':
        # sleeve chain
        ua, fa = unit(e - s), unit(w - e); al = (m - s) @ ua; ae = (m - e) @ unit(ua + fa); perp = m - s - al[:, None] * ua; low = smooth01(-(perp @ unit(V(.8, 0, .6))), .02, .12)  # armpit side blends wider
        arm = smooth01(al, -.035 - .02 * (1 - low), .085 + .03 * low) * (M > .11) * (z > .95); arm = np.where((ae > .0), 1, arm); fore = smooth01(ae, -.05, .05); fore = fore * (M > .22); far = np.minimum(cap(m, s, e, 0), cap(m, e, w, 0)); near = (1 - smooth01(far, .096, .135)) * (z > .9); near = np.where((z < 1.12) & (M < .30), 0, near); arm = arm * near; fore = fore * near
        side('farm', fore); side('uarm', arm * (1 - fore)); r = (1 - arm) * (1 - fore); cl = smooth01(M, .045, .165) * smooth01(z, 1.36, 1.47) * (1 - smooth01(z, 1.54, 1.60)); side('clav', r * cl); r = r * (1 - cl)
        sk = smooth01(1.035 - z, 0, .16) * (M < .34); torso(r * (1 - sk)); f = smooth01(v[:, 1], -.075, .075); side('coatF', r * sk * f); side('coatB', r * sk * (1 - f))
    elif rule == 'trouser':
        th = smooth01(.995 - z - .25 * np.maximum(0, .06 - M), 0, .13); sh = 1 - smooth01(z - .15 * (v[:, 1]), k[2] - .06, k[2] + .06); W['hips'] += 1 - th; lr = .5 + .5 * np.clip(v[:, 0] / .022, -1, 1) if 0 else (v[:, 0] > 0).astype(F); lr = np.where(z > .84, smooth01(v[:, 0], -.025, .025), lr)
        for d, c in (('R', lr), ('L', 1 - lr)): W['thigh' + d] += th * (1 - sh) * c; W['shin' + d] += th * sh * c
    else: raise Exception(rule)
    return W
def skin(o, rule):
    W = weights(rule, verts(o)); K = np.stack([W[b] for b in BONES], 1); K[K < .02] = 0; o4 = np.argsort(-K, 1)[:, 4:]; np.put_along_axis(K, o4, 0, 1); K /= K.sum(1, keepdims=True); o.vertex_groups.clear()
    for i, b in enumerate(BONES):
        nz = np.nonzero(K[:, i])[0]
        if len(nz):
            g = o.vertex_groups.new(name=b); r = np.round(K[nz, i], 3)
            for x in np.unique(r): g.add(nz[r == x].tolist(), float(x), 'REPLACE')

# ---------------------------------------------------------------- bake materials (evaluated in bind-pose object space, so patterns are scaled in metres)
def shader(name):
    m = bpy.data.materials[name]; m.use_nodes = True; m.cycles.emission_sampling = 'NONE'; T = m.node_tree; T.nodes.clear(); N = T.nodes.new; L = T.links.new
    class E:  # tiny expression helper over math nodes
        pass
    def val(x): return x
    def math_(op, a, b=0., c=None, clamp=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b) if c is None else (a, b, c)): (L(q, n.inputs[i]) if hasattr(q, 'node') else setattr(n.inputs[i], 'default_value', float(q)))
        return n.outputs[0]
    mul = lambda a, b: math_('MULTIPLY', a, b); add = lambda a, b: math_('ADD', a, b); sub = lambda a, b: math_('SUBTRACT', a, b); clamp = lambda a: math_('ADD', a, 0, clamp=True)
    def ss(x, a, b): n = N('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; L(x, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
    geo = N('ShaderNodeNewGeometry'); tc = N('ShaderNodeTexCoord'); P = tc.outputs['Object']; sep = N('ShaderNodeSeparateXYZ'); L(P, sep.inputs[0]); X, Y, Z = sep.outputs
    def noi(scale, det=3, rough=.55, stretch=None, dist=0.):
        n = N('ShaderNodeTexNoise'); v = P
        if stretch: mp = N('ShaderNodeMapping'); L(P, mp.inputs[0]); mp.inputs['Scale'].default_value = stretch; v = mp.outputs[0]
        L(v, n.inputs['Vector']); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist; return n.outputs[0]
    def mix(f, a, b):
        n = N('ShaderNodeMix'); n.data_type = 'RGBA'; (L(f, n.inputs[0]) if hasattr(f, 'node') else setattr(n.inputs[0], 'default_value', f))
        for q, i in ((a, 6), (b, 7)): (L(q, n.inputs[i]) if hasattr(q, 'node') else setattr(n.inputs[i], 'default_value', (*q, 1)))
        return n.outputs[2]
    def edge(r):  # convex edge mask from the bevel node
        b = N('ShaderNodeBevel'); b.samples = 2 if FAST else 5; b.inputs[0].default_value = r; d = N('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L(b.outputs[0], d.inputs[0]); L(geo.outputs['Normal'], d.inputs[1]); return sub(1, d.outputs['Value'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.samples = 4 if FAST else 10; ao.inputs['Distance'].default_value = .16; AO = ao.outputs['AO']; aos = N('ShaderNodeAmbientOcclusion'); aos.samples = 3 if FAST else 6; aos.inputs['Distance'].default_value = .025; cav = sub(1, aos.outputs['AO'])
    grime = noi(9, 5, .62); fine = noi(140, 3, .6); streak = noi(26, 4, .6, (1, 1, .12)); H_ = None; metal = 0.; cr = lambda c: tuple(c)
    def scratches(sc, st): return ss(math_('ABSOLUTE', sub(noi(sc, 2, .5, st, .6), .5)), .012, .0)
    weave = lambda k: mul(add(math_('SINE', mul(add(X, mul(Y, .8)), k)), math_('SINE', mul(add(Z, mul(Y, -.35)), k))), .25)
    if name in ('coat', 'trouser'):
        a, b = ((.030, .046, .054), (.058, .080, .090)) if name == 'coat' else ((.030, .033, .038), (.052, .055, .060)); col = mix(ss(grime, .35, .7), a, b); fold = ss(edge(.012), .01, .10); col = mix(mul(fold, .5), col, (.125, .150, .155)); col = mix(mul(clamp(mul(cav, 1.2)), .75), col, (.012, .016, .019)); mud = clamp(mul(ss(Z, .82, .52), ss(streak, .40, .62))); col = mix(mul(mud, .55), col, (.070, .058, .044))
        ro = add(.50 if name == 'coat' else .70, add(mul(sub(grime, .5), .35), mul(mud, .22))); ro = sub(ro, mul(fold, .06)); H_ = add(mul(weave(2 * math.pi / .0036), .00022), mul(noi(60, 3), .0010))
        if name == 'coat':  # taped seams: sleeve line, side seam, yoke
            seams = [math_('ABSOLUTE', sub(Z, 1.02)), math_('ABSOLUTE', sub(Z, .592)), math_('ABSOLUTE', sub(math_('ABSOLUTE', X), .012))]; sm = 0.
            for q in seams[:2]: sm = add(sm, ss(q, .0075, .0065))
            hs = mul(ss(seams[2], .0072, .0062), ss(Z, 1.62, 1.64)); sm = clamp(add(sm, hs)); col = mix(mul(sm, .6), col, (.022, .030, .034)); H_ = add(H_, mul(sm, .0010)); ro = sub(ro, mul(sm, .08))
    elif name in ('plate', 'mask', 'gun', 'metal', 'door', 'soot'):
        base = dict(plate=((.150, .168, .166), (.225, .240, .230)), mask=((.060, .070, .074), (.095, .106, .108)), gun=((.022, .025, .028), (.040, .044, .048)), metal=((.10, .10, .102), (.17, .17, .172)), door=((.36, .37, .33), (.52, .52, .46)), soot=((.012, .010, .009), (.03, .024, .02)))[name]; col = mix(ss(grime, .3, .7), *base)
        e = edge(.0032 if name != 'mask' else .004); chip = ss(add(mul(e, 2.4), mul(sub(noi(95, 4, .7), .5), .9)), .42, .60); scr = mul(add(scratches(24, (1, .25, 1.4)), scratches(31, (.3, 1, 2.2))), ss(noi(14, 2), .50, .62)); col = mix(mul(clamp(scr), .45), col, (.33, .34, .33) if name in ('plate', 'door') else (.19, .19, .19)); bare = (.42, .41, .39) if name != 'gun' else (.26, .255, .25)
        if name == 'door':  # storm door: flaking hazard foot, a stencilled 7, rust weeping out of every seam and rivet
            rect = lambda q, a, b, w=.002: mul(ss(q, a - w, a + w), ss(q, b + w, b - w)); worn = ss(noi(38, 5, .7), .36, .50); ax_ = math_('ABSOLUTE', X); front = ss(Y, .12, .14); hz = mul(mul(rect(Z, 1.072, 1.128), front), ss(ax_, .20, .197)); st = ss(math_('SINE', mul(add(X, Z), 118)), -.08, .08); col = mix(mul(hz, mul(worn, .94)), col, mix(st, (.030, .030, .030), (.56, .30, .035)))
            sv = mul(front, clamp(add(mul(rect(Z, 1.522, 1.535), rect(X, .118, .176)), mul(rect(Z, 1.468, 1.535), rect(sub(X, mul(sub(Z, 1.468), .42)), .130, .146))))); col = mix(mul(sv, mul(worn, .9)), col, (.05, .055, .06))
            rust = clamp(add(mul(ss(streak, .50, .66), .55), mul(ss(add(cav, mul(sub(noi(34, 4), .5), .5)), .16, .50), 1.))); col = mix(mul(rust, .80), col, mix(noi(60, 3), (.075, .028, .010), (.23, .085, .022)))
        if name == 'plate' and LIVERY:  # contractor livery: worn amber band + tide marks on the left shoulder and chest
            ax_ = math_('ABSOLUTE', X); band = mul(mul(ss(X, -.140, -.146), ss(Z, 1.418, 1.412)), mul(ss(Z, 1.386, 1.392), ss(Y, -.13, -.11))); q = add(Z, mul(math_('SINE', mul(X, 150)), .0032)); tm = mul(mul(ss(X, -.036, -.040), ss(X, -.098, -.094)), ss(Y, 0, .02)); wv = 0.
            for zz in (1.386, 1.399, 1.412): wv = add(wv, ss(math_('ABSOLUTE', sub(q, zz)), .0030, .0022))
            kn = mul(mul(ss(Z, .575, .570), ss(Z, .553, .558)), ss(Y, .0, .02)); worn = ss(noi(70, 4, .7), .30, .42); col = mix(mul(clamp(add(band, add(mul(tm, wv), mul(kn, 1)))), mul(worn, .92)), col, (.62, .205, .022))
            sten = mul(mul(ss(Y, -.284, -.286), ss(math_('ABSOLUTE', X), .062, .060)), ss(math_('ABSOLUTE', sub(Z, 1.408)), .004, .003)); col = mix(sten, col, (.5, .17, .02))
        gr = clamp(add(mul(cav, 1.3), mul(ss(streak, .52, .68), .5))); col = mix(mul(gr, .7), col, (.028, .026, .022)); col = mix(chip, col, bare); metal = mul(chip, .9) if name != 'metal' else .9
        ro = add(dict(plate=.42, mask=.34, gun=.44, metal=.34, door=.50, soot=.85)[name], add(mul(sub(grime, .5), .3), mul(gr, .25))); ro = sub(ro, mul(chip, .10)); H_ = add(add(mul(chip, -.0005), mul(clamp(scr), -.00025)), mul(noi(260, 2), .00016 if name != 'gun' else .00034))
    elif name in ('rubber', 'glove', 'strap'):
        a, b = dict(rubber=((.016, .017, .019), (.034, .035, .037)), glove=((.018, .019, .022), (.040, .042, .046)), strap=((.040, .042, .036), (.068, .068, .058)))[name]; col = mix(ss(grime, .35, .7), a, b); e = ss(add(edge(.004), mul(sub(noi(80, 3), .5), .12)), .05, .22); col = mix(mul(e, .5), col, (.11, .11, .108)); mud = mul(ss(Z, .16, .02), ss(noi(30, 5, .65), .38, .58)); col = mix(mul(mud, .7), col, (.080, .066, .050)); col = mix(mul(clamp(mul(cav, 1.1)), .6), col, (.008, .008, .008))
        ro = add(dict(rubber=.48 if LIVERY else .74, glove=.36 if LIVERY else .56, strap=.72)[name], add(mul(sub(grime, .5), .3), mul(mud, .3))); H_ = add(mul(noi(180 if name != 'strap' else 90, 3), .0004), mul(weave(2 * math.pi / .0042), .0003 if name == 'strap' else 0))
    else: col = mix(0., (1, .36, .035), (1, .36, .035)); ro = .4; H_ = mul(fine, 0)
    bmp = N('ShaderNodeBump'); bmp.inputs['Distance'].default_value = 1.; bmp.inputs['Strength'].default_value = 1.; L(H_, bmp.inputs['Height']); dif = N('ShaderNodeBsdfDiffuse'); L(bmp.outputs[0], dif.inputs['Normal'])
    comb = N('ShaderNodeCombineColor'); L(AO, comb.inputs[0]); (L(math_('MAXIMUM', math_('MINIMUM', ro, .95), .16), comb.inputs[1])if hasattr(ro, 'node') else setattr(comb.inputs[1], 'default_value', ro)); (L(metal, comb.inputs[2]) if hasattr(metal, 'node') else setattr(comb.inputs[2], 'default_value', metal))
    ec, eo = N('ShaderNodeEmission'), N('ShaderNodeEmission'); L(col, ec.inputs[0]); L(comb.outputs[0], eo.inputs[0]); out = N('ShaderNodeOutputMaterial'); return dict(col=ec.outputs[0], orm=eo.outputs[0], nrm=dif.outputs[0], out=out.inputs[0], tree=T, m=m)

def chart_uv(o, iters, minarea):
    """few clean UV charts: label faces by the dominant axis of a smoothed normal, absorb crumbs, seam between labels, unwrap"""
    me = o.data; nf = len(me.polygons); N = np.empty(nf * 3, F); me.polygons.foreach_get('normal', N); N = N.reshape(-1, 3); ar = np.empty(nf, F); me.polygons.foreach_get('area', ar); ek = {}
    for f in me.polygons:
        for k in f.edge_keys: ek.setdefault(k, []).append(f.index)
    prs = np.array([v[:2] for v in ek.values() if len(v) > 1]); 
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    G = coo_matrix((np.ones(len(prs) * 2, F), (np.r_[prs[:, 0], prs[:, 1]], np.r_[prs[:, 1], prs[:, 0]])), shape=(nf, nf)).tocsr(); X = N * ar[:, None]; Y = X.copy()
    for _ in range(iters): Y = X * .25 + .75 * (G @ Y) / np.maximum(np.asarray(G.sum(1)), 1); L = ln(Y)[:, None]; Y = np.where(L > 0, Y, X)
    Y = Y / np.maximum(ln(Y), 1e-9)[:, None]; C = np.concatenate([np.eye(3), -np.eye(3)]).astype(F)
    if o.name.startswith('glove'): H_ = hand_frame(o.name[-1]); C = np.concatenate([H_[1:], -H_[1:], H_[:1]])
    lab = np.argmax(Y @ C.T, 1)
    for _ in range(40):
        same = lab[prs[:, 0]] == lab[prs[:, 1]]; q = prs[same]; nc, comp = connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(nf, nf)), directed=False); ca = np.bincount(comp, ar, nc); small = np.nonzero((ca < minarea))[0]
        if not len(small): break
        ch = False; b = prs[~same]; cb = comp[b]
        for c in small[np.argsort(ca[small])][:max(1, len(small) // 2)]:
            m0 = cb[:, 0] == c; m1 = cb[:, 1] == c; nb = np.r_[b[m0, 1], b[m1, 0]]
            if len(nb): lab[comp == c] = np.bincount(lab[nb]).argmax(); ch = True
        if not ch: break
    for e in me.edges: f = ek.get(tuple(sorted(e.vertices)), []); e.use_seam = bool(len(f) < 2 or lab[f[0]] != lab[f[1]])
    active(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.001); bpy.ops.object.mode_set(mode='OBJECT'); return nc

def nrm_check(o):  # closed parts must have outward normals (signed volume); keeps custom normals
    if o.name in ('coat', 'trousers', 'coat_low', 'trousers_low'): return
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); vol = bm.calc_volume(signed=True); bm.free()
    if vol < 0: print('  flipped', o.name); o.data.flip_normals()

def split_normals(o, deg=50):  # decimation rounds thin plate edges until normals face backwards: split by angle instead
    active(o); 
    if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg), keep_sharp_edges=False)

def main():
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/soft.blend'); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name not in ('coat', 'trousers')]; H.mats(); coat, tro = bpy.data.objects['coat'], bpy.data.objects['trousers']; H.setmat(coat, 'coat'); H.setmat(tro, 'trouser')
    parts = H.build(None); log('hard parts')
    # long gravity folds in the skirt, diagonal pulls in the sleeves (large forms the solver is too coarse for)
    from enemy_lib import noise; v = verts(coat); n = normals(coat); z = v[:, 2]; M = np.abs(v[:, 0]); t = np.clip((1.0 - z) / .42, 0, 1) * (M < .36); f = 1 - np.abs(noise(v * V(1, 1, .16), 11, 6)) - .5 * np.abs(noise(v * V(1, 1, .22), 21, 2)); arm = smooth01(M, .24, .30) * (z > .95); q = v @ np.stack([unit((.8, .2, .56)), unit((0, 1, .1)), unit((-.5, 0, .8))], 1).astype(F); g = 1 - np.abs(noise(q * V(.35, 1, 1), 15, 9)); setverts(coat, v + n * (t * .013 * (f - .35) + arm * .008 * (g ** 2 - .4))[:, None])
    v = verts(tro); n = normals(tro); g = 1 - np.abs(noise(v * V(1, 1, 1.6) + v[:, [2, 0, 1]] * .4, 13, 4)); setverts(tro, v + n * (.007 * (g ** 2 - .4) * smooth01(np.abs(v[:, 2] - .315), 0, .03))[:, None])
    # keep the cloth from poking through fitted plates: press cloth under each plate
    from mathutils.bvhtree import BVHTree
    for soft, names in ((coat, ('chest', 'chestU', 'ab1', 'ab2', 'belt', 'harn', 'harn.001', 'pau', 'pau2', 'pau3', 'brc', 'elb', 'hip', 'pack', 'crad')), (tro, ('knee', 'shin'))):
        v = verts(soft).copy(); n = normals(soft).copy(); push = np.zeros(len(v), F)
        for lo, hi, r in parts:
            if not any(lo.name == x or lo.name in (x + 'R', x + 'L') for x in names): continue
            t = BVHTree.FromObject(lo, bpy.context.evaluated_depsgraph_get()); bb = verts(lo); a, b = bb.min(0) - .02, bb.max(0) + .02; idx = np.nonzero(((v > a) & (v < b)).all(1))[0]; from mathutils import Vector
            for i in idx:
                o = Vector(v[i] - n[i] * .035); h = t.ray_cast(o, Vector(n[i]), .075)
                if h[0] is not None: push[i] = max(push[i], .035 + .0045 - h[3])
        A_ = edges_adj(soft); p = push
        for _ in range(6): p = np.maximum(push, .5 * p + .5 * (A_ @ p))
        setverts(soft, v - n * p[:, None]); log('press', soft.name, (push > 0).sum(), push.max())
    lows = []
    def boundary_rim(lo, depth, sel):  # give open cloth edges a folded hem so tails and hood never look paper thin
        apply_mod(lo, 'SOLIDIFY', thickness=depth, offset=-1, use_rim=True)
    for o, n, rule in ((coat, 6400, 'coat'), (tro, 2300, 'trouser')):
        hi = o; l = dup(o, o.name + '_low'); apply_mod(l, 'DECIMATE', ratio=n / tris(l)); l.data.shade_smooth()
        if rule == 'coat':
            v = verts(l); inner = (v[:, 2] < 1.0) | ((v[:, 2] > 1.57)); g = l.vertex_groups.new(name='thk'); g.add(np.arange(len(v)).tolist(), 1, 'REPLACE'); 
            # duplicate skirt + hood lining as inward shell
            import bmesh; bm = bmesh.new(); bm.from_mesh(l.data); lay = bm.faces.layers.int.new('inner'); bm.verts.ensure_lookup_table(); keep = [f for f in bm.faces if all(inner[x.index] for x in f.verts)]; nv = {}; nn = [x.normal.copy() for x in bm.verts]; bed = [e for e in bm.edges if e.is_boundary]
            def dupv(x):
                if x.index not in nv: nv[x.index] = bm.verts.new(x.co - nn[x.index] * .0055)
                return nv[x.index]
            base = [(list(f.verts)) for f in keep]; nf = [bm.faces.new([dupv(x) for x in reversed(vs)]) for vs in base]
            for f in nf: f[lay] = 1
            for e in bed:
                a, b = e.verts
                if a.index in nv and b.index in nv:
                    lp = e.link_loops[0]; a, b = lp.vert, lp.link_loop_next.vert; bm.faces.new([b, a, nv[a.index], nv[b.index]])
            for f in bm.faces: f.smooth = True
            bm.to_mesh(l.data); bm.free(); l.data.update()
            for i in range(len(l.vertex_groups)): pass
        l.vertex_groups.clear(); lows.append((l, hi, rule)); log(l.name, tris(l))
    lows += parts; total = 0
    for lo, hi, r in lows:
        nrm_check(lo); hi and nrm_check(hi); skin(lo, r); total += tris(lo)
        if hi: hi.hide_render = True
    log('LOD0 tris', total, ' '.join(f'{l.name}:{tris(l)}' for l, _, _ in lows))
    # ---- UV atlas. head and rifle get more texels than the pack and coat lining
    scale = {'mask_low': 1.7, 'slit_low': .5, 'bala_low': .7, 'glove_lowR': 1.25, 'glove_lowL': 1.25, 'gun_low': 1.2, 'boot_lowR': .85, 'boot_lowL': .85, 'pack': .8, 'trousers_low': .85, 'hose': .7}
    for lo, hi, r in lows:
        while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
        lo.data.uv_layers.new(name='UVMap'); 
        if hi: nc = chart_uv(lo, 26 if lo.name in ('coat_low', 'trousers_low') else 8, .0045 if lo.name in ('coat_low', 'trousers_low') else .0009); print('  uv', lo.name, nc)
        else: active(lo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002, area_weight=.6, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    for o in bpy.context.selected_objects: o.select_set(False)
    for lo, _, _ in lows: lo.select_set(True)
    bpy.context.view_layer.objects.active = lows[0][0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for lo, _, _ in lows:
        k = scale.get(lo.name, 1.)
        if k != 1.: u = np.empty(len(lo.data.loops) * 2, F); lo.data.uv_layers[0].data.foreach_get('uv', u); lo.data.uv_layers[0].data.foreach_set('uv', u * k)
    l = lows[0][0]; me = l.data; at = me.attributes['inner'].data; u = np.empty(len(me.loops) * 2, F); me.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 2)
    for f in me.polygons:
        if at[f.index].value: u[list(f.loop_indices)] *= .45
    me.uv_layers[0].data.foreach_set('uv', u.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0016 if SIZE >= 2048 else .003, shape_method='CONCAVE' if not FAST else 'AABB'); bpy.ops.object.mode_set(mode='OBJECT'); log('uv packed')
    bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/pre.blend')
    # ---- bake
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.render.threads_mode = 'AUTO'; sh = {m: shader(m) for m in H.MATS}; imgs = {}
    soft = [(l, h) for l, h, r in lows if h]; hard = [l for l, h, r in lows if not h]
    for ps, smp in (('nrm', 1 if FAST else 4), ('col', 1 if FAST else 6), ('orm', 1 if FAST else 8)):
        im = bpy.data.images.new(ps, SIZE, SIZE, float_buffer=False, is_data=ps != 'col'); im.colorspace_settings.name = 'sRGB' if ps == 'col' else 'Non-Color'; im.generated_color = dict(nrm=(.5, .5, 1, 1), col=(.05, .06, .065, 1), orm=(1, .5, 0, 1))[ps]; imgs[ps] = im
        for s in sh.values():
            T = s['tree']; T.links.new(s[ps], s['out']); n = T.nodes.get('BAKE') or T.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = im; T.nodes.active = n; n.select = True
        sc.cycles.samples = smp; b = sc.render.bake; b.use_clear = False; b.margin = 6; b.margin_type = 'EXTEND'; typ = 'NORMAL' if ps == 'nrm' else 'EMIT'
        for l, _, _ in lows: l.hide_render = False
        # self bake for hard surface; cloth/sculpts project from the high mesh with their own low hidden from rays
        for l, h in soft: l.hide_render = True; h.hide_render = False
        for o in bpy.context.selected_objects: o.select_set(False)
        for l in hard: l.select_set(True)
        bpy.context.view_layer.objects.active = hard[0]; bpy.ops.object.bake(type=typ, use_selected_to_active=False, use_clear=False, margin=6)
        for l, h in soft:
            for o in bpy.context.selected_objects: o.select_set(False)
            l.hide_render = False; h.select_set(True); l.select_set(True); bpy.context.view_layer.objects.active = l; d = .022 if l.name in ('coat_low', 'trousers_low') else .005
            bpy.ops.object.bake(type=typ, use_selected_to_active=True, use_clear=False, cage_extrusion=d, max_ray_distance=d * 2.2, margin=6); l.hide_render = True
        px = np.empty(SIZE * SIZE * 4, F); im.pixels.foreach_get(px); a = (np.clip(px.reshape(SIZE, SIZE, 4)[::-1, :, :3], 0, 1) * 255 + .5).astype(np.uint8); 
        if ps == 'nrm': a[a[..., 2] < 118] = (128, 128, 255)  # lining faces see the back of the outer cloth
        Image.fromarray(a).save(f'{WORK}/{ps}.png'); log('baked', ps)
    # ---- join, final materials
    for l, h, r in lows:
        l.hide_render = False
        if h: bpy.data.objects.remove(h)
    glow_i = {}; from bpy import data as D
    body = join([l for l, _, _ in lows], 'body'); me = body.data; names = [m.name for m in me.materials]; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); g = np.array([n == 'glow' for n in names])[mi]
    fm = D.materials.new('tidewatch'); gm = D.materials.new('tidewatch_glow'); me.materials.clear(); me.materials.append(fm); me.materials.append(gm); me.polygons.foreach_set('material_index', g.astype(np.int32)); me.update()
    fm.use_nodes = True; T = fm.node_tree; bs = T.nodes['Principled BSDF']; X = {}
    for ps, q in (('col', 90), ('orm', 88), ('nrm', 93)):
        f = f'{WORK}/enemy_{ps}.webp'; i = Image.open(f'{WORK}/{ps}.png').convert('RGB'); i = i if ps != 'orm' or SIZE < 2048 else i.resize((SIZE // 2, SIZE // 2), Image.LANCZOS); i.save(f, quality=q, method=6); n = T.nodes.new('ShaderNodeTexImage'); n.image = D.images.load(f); n.image.colorspace_settings.name = 'sRGB' if ps == 'col' else 'Non-Color'; X[ps] = n
    T.links.new(X['col'].outputs[0], bs.inputs['Base Color']); sp = T.nodes.new('ShaderNodeSeparateColor'); T.links.new(X['orm'].outputs[0], sp.inputs[0]); T.links.new(sp.outputs[1], bs.inputs['Roughness']); T.links.new(sp.outputs[2], bs.inputs['Metallic']); nm = T.nodes.new('ShaderNodeNormalMap'); T.links.new(X['nrm'].outputs[0], nm.inputs[1]); T.links.new(nm.outputs[0], bs.inputs['Normal'])
    gt = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); gt.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat'); gn = T.nodes.new('ShaderNodeGroup'); gn.node_tree = gt; T.links.new(sp.outputs[0], gn.inputs[0])
    gm.use_nodes = True; b2 = gm.node_tree.nodes['Principled BSDF']; b2.inputs['Base Color'].default_value = (.12, .04, .01, 1); b2.inputs['Emission Color'].default_value = (1, .36, .035, 1); b2.inputs['Emission Strength'].default_value = 1.
    # ---- armature
    apply_mod(body, 'TRIANGULATE'); bpy.context.view_layer.objects.active = body
    ar = D.armatures.new('rig'); ao = D.objects.new('tidewatch', ar); sc.collection.objects.link(ao); active(ao); bpy.ops.object.mode_set(mode='EDIT'); tail = {}
    for b in BONES: e = ar.edit_bones.new(b); e.head = HEADPOS[b].tolist(); ch = [c for c in BONES if PARENT[c] == b and c not in COAT and not c.startswith('clavL')]; t = HEADPOS[ch[0]] if ch and b not in ('hips', 'gun', 'mag') else HEADPOS[b] + (V(0, 0, .12) if not b.startswith('coat') else V(0, 0, -.35)); t = J['headtop'] if b == 'head' else t; e.tail = np.asarray(t).tolist()
    for b in BONES:
        if PARENT[b]: ar.edit_bones[b].parent = ar.edit_bones[PARENT[b]]
    bpy.ops.object.mode_set(mode='OBJECT'); body.parent = ao; md = body.modifiers.new('arm', 'ARMATURE'); md.object = ao
    # ---- LOD1
    l1 = dup(body, 'body_lod1'); bpy.context.view_layer.objects.active = l1; md = l1.modifiers.new('d', 'DECIMATE'); md.ratio = 7200 / tris(l1); active(l1); bpy.ops.object.modifier_move_to_index(modifier='d', index=0); bpy.ops.object.modifier_apply(modifier='d'); l1.data.shade_smooth(); split_normals(l1); log('LOD1', tris(l1))
    ao['hand_R'] = [float(x) for x in hand_frame('R').ravel()]; ao['hand_L'] = [float(x) for x in hand_frame('L').ravel()]
    bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/enemy.blend')
    active(ao); body.select_set(True); l1.select_set(True); bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_tangents=True, export_skins=True, export_animations=False, export_image_format='WEBP', export_image_quality=90, export_extras=True, export_influence_nb=4, export_attributes=False); log('glb', os.path.getsize(OUT) / 1e6, 'MB')
if __name__ == '__main__': main()
