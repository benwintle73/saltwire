# The Breakwater: Tidewatch heavy trooper in storm-door armour. Same rig and animator as the contractor, other landmarks, drawn 1.17 times larger.
# Every armour plate that can be shot off rides on its own bone (door, padL, padR, visor), with a hot weak spot modelled underneath.
# usage: enemy_heavy.py [preview | clay] [size=2048]  -> assets/models/enemy_heavy.glb + enemy_heavy_{col,nrm,orm}.webp
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enemy_lib as L
from enemy_lib import *
# ---------------------------------------------------------------- landmarks (changed before the other stages read them)
J.update(hips=V(0, 0, .98), spine=V(0, -.01, 1.12), chest=V(0, -.015, 1.30), neck=V(0, .02, 1.53), head=V(0, .05, 1.60), headtop=V(0, .05, 1.82), clavR=V(.06, 0, 1.46), uarmR=V(.250, -.012, 1.44), thighR=V(.128, 0, .935), shinR=V(.146, .014, .505), footR=V(.156, -.012, .108), toeR=V(.186, .16, .03))
J['farmR'] = J['uarmR'] + .325 * unit((.50, .03, -.86)); J['handR'] = J['farmR'] + .290 * unit((.40, .34, -.84))
for k in [k for k in J if k.endswith('R')]: J[k[:-1] + 'L'] = J[k] * V(-1, 1, 1)
COAT.update(coatFR=V(.13, .15, .99), coatBR=V(.13, -.15, .99)); COAT.update(coatFL=COAT['coatFR'] * V(-1, 1, 1), coatBL=COAT['coatBR'] * V(-1, 1, 1))
PLATES = dict(door=('chest', V(0, .24, 1.32)), padR=('clavR', V(.36, -.01, 1.46)), padL=('clavL', V(-.36, -.01, 1.46)), visor=('head', V(0, .175, 1.67)))
for b, (p, c) in PLATES.items(): PARENT[b] = p
HEADPOS.update({b: J[b] for b in PARENT if b in J}); HEADPOS.update(COAT); HEADPOS.update({b: c for b, (p, c) in PLATES.items()}); HEADPOS['mag'] = GUN_BIND + V(0, .125, -.11)
import enemy_hard as H, enemy_build as E, time
from enemy_hard import prism, box, tube, sweep, spline, finish, setmat, lowres, flipx, plate, ribbon
from enemy_soft import smooth01
from PIL import Image
A = sys.argv[1:]; SIZE = next((int(a[5:]) for a in A if a.startswith('size=')), 2048); FAST = 'preview' in A; t0 = time.time(); log = lambda *a: print(f'[{time.time() - t0:6.1f}]', *a, flush=True)
MOD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/models')); MATS = H.MATS + ['door', 'heat']; K = math.pi / 180 * .13; up = V(0, 0, 1)

# ---------------------------------------------------------------- the padded pressure suit under the iron
def suit(P):
    M = mirror(P); x, y, z = M[..., 0], P[..., 1], P[..., 2]; s, e, w = J['uarmR'], J['farmR'], J['handR']; t, k, a = J['thighR'], J['shinR'], J['footR']
    q = smooth01(z, 1.05, 1.36); rx = .188 + .040 * q; ry = .140 + .028 * q; d = ((x / rx) ** 2.6 + (np.abs(y + .012) / ry) ** 2.6) ** (1 / 2.6); d = (d - 1) * ry; d = smax(d, np.maximum(z - 1.50, .93 - z), .07)
    d = smin(d, ell(P, (0, -.01, .95), (.205, .155, .12)), .06); d = smin(d, cap(P, (0, .0, 1.48), (0, .045, 1.62), .105, .088), .06); d = smin(d, cap(M, (.08, -.01, 1.47), s, .085, .098), .05)
    leg = smin(ecap(M, t + V(.01, 0, -.02), k + V(.004, 0, .02), .118, .096, 1, 1.06), cap(M, k, a + V(.002, -.004, .10), .092, .074), .04); al = P[..., 2]; leg = leg + .0055 * np.sin((al - .505) * 210) * np.exp(-((al - .53) / .075) ** 2); d = smin(d, leg, .05)
    ax = unit(e - s); u = (M - s) @ ax; arm = cap(M, s, e, .098, .082); arm = smin(arm, cap(M, e, w - (w - e) * .06, .080, .060), .03); arm = arm + .0055 * np.sin((u - .325) * 230) * np.exp(-((u - .32) / .07) ** 2); d = smin(d, arm, .045)
    d = d + .006 * np.sin((z - 1.0) * 190) * np.exp(-((z - 1.055) / .045) ** 2) * (x < .24)      # bellows at the waist
    f = 1 - np.abs(noise(P * V(1, 1, .6), 13, 4)); g = 1 - np.abs(noise(P, 24, 2)); return d - .007 * (f ** 2 - .4) - .0025 * (g ** 3 - .3)

# ---------------------------------------------------------------- surfaces for the curved plates: (degrees or metres, metres) -> point, normal
def on(fn, eps=.004):
    def m(u, v): p = fn(u, v); a = fn(u + eps / K, v) - p; b = fn(u, v + eps) - p; n = np.cross(a, b); n /= np.maximum(ln(n), 1e-9)[:, None]; return p.astype(F), n.astype(F)
    return m
def out(m, ref):  # make the normal point away from ref
    def g(u, v): p, n = m(u, v); s = np.sign((n * (p - ref)).sum(1)); return p, n * np.where(s == 0, 1, s)[:, None]
    return g
S3 = lambda *a: np.stack([np.broadcast_to(np.asarray(q, F), np.broadcast(*a).shape) for q in a], -1)
def rrect(hw, z0, z1, r, n=4, cut=0.):  # rounded rectangle outline, metres -> plate units
    c = [(hw - r, z0 + r, -90), (hw - r, z1 - r, 0), (-hw + r, z1 - r, 90), (-hw + r, z0 + r, 180)]; o = []
    for cx, cz, a in c: o += [((cx + r * math.cos(math.radians(a + 90 * i / n))) / K, cz + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return o
def dome(name, p, n, r, h, mat='metal', k=5): n = unit(n); p = np.asarray(p, F); return tube(name, p - n * .002, p + n * h, r, mat, k, 0, r * .62)
def rivets(m, pts, r=.0085, h=.006, mat='metal', off=.0): p, n = m(np.array([a / K for a, _ in pts], F), np.array([b for _, b in pts], F)); return [dome('rv', p[i] + n[i] * off, n[i], r, h, mat) for i in range(len(p))]
def ring(name, c, ax, R, r, mat, n=16, k=6): ax = unit(ax); u = unit(np.cross(ax, V(.31, .2, .9))); w = np.cross(ax, u); t = np.linspace(0, 2 * np.pi, n + 1); return sweep(name, np.asarray(c, F) + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w) * R, r, mat, k, False)
def disc(name, c, ax, r, h, mat, k=16): ax = unit(ax); c = np.asarray(c, F); return tube(name, c, c + ax * h, r, mat, k, .001, r * .92)

def door():
    f = lambda u, v: S3(u * K * (1.06 + .42 * (v - 1.32)), .252 - .55 * (u * K) ** 2 - .35 * np.maximum(0, v - 1.44) ** 1.0 * .35 - .10 * np.maximum(0, 1.16 - v), v); m = out(on(f), V(0, 0, 1.3)); P = []
    P.append(plate('door', rrect(.232, 1.055, 1.575, .070, 4), m, 22, .08, .036, .005, inset=.034, step=-.010, mat='door'))
    P.append(plate('dfr', rrect(.120, 1.165, 1.455, .045, 3), lambda u, v: (lambda p, n: (p + n * -.006, n))(*m(u, v)), 14, .07, .012, .003, inset=.016, step=.006, mat='door'))
    edge = [(sx * .213, z) for sx in (-1, 1) for z in np.linspace(1.135, 1.495, 6)] + [(x, z) for x in np.linspace(-.145, .145, 5) for z in (1.074, 1.556)]; P += rivets(m, edge)
    c, n = m(np.array([0.], F), np.array([1.315], F)); c, n = c[0], unit(n[0]); w = c + n * .042; P += [tube('hub', c, c + n * .052, .022, 'metal', 10, .003), ring('whl', w, n, .078, .0095, 'metal', 20, 6)]
    for i in range(3): a = math.radians(90 + 120 * i); d = V(math.cos(a), 0, math.sin(a)); P.append(tube('spk', w, w + d * .078, .0075, 'metal', 6, 0))
    for sx in (-1, 1):  # dogs: the levers that clamp a watertight door
        for z in (1.205, 1.425):
            p, q = m(np.array([sx * .185 / K], F), np.array([z], F)); p, q = p[0], unit(q[0]); P += [tube('dgp', p, p + q * .022, .014, 'metal', 8, .002), prism('dog', [(p[1] + .010, z - .010), (p[1] + .024, z - .012), (p[1] + .024, z + .014), (p[1] + .010, z + .012)], .036, 'metal', bevel=.003, x0=sx * .205)]
    for sx in (-1, 1): P.append(box('hng', (sx * .150, .205, 1.585), (.026, .030, .015), 'metal', .004))
    return join(P, 'door')

def pad(side):  # storm shutter over the shoulder: a half barrel with ribs, the left one is a size larger
    big = side == 'L'; r = .185 if big else .168; c = V(.262, -.012, 1.425); drop = .15 if big else .09; hy = .168 if big else .148; arc = math.radians(82) * r
    def f(u, v):  # u = fore and aft (metres / K), v = metres along the barrel from the top
        y = u * K; a = np.clip(v / r, -1.0, math.radians(82)); ex = np.maximum(0, v - arc); R_ = r * (1 - .9 * np.maximum(0, np.abs(y) - .06) ** 1.6); d = math.radians(82)
        return S3(c[0] + R_ * np.sin(a) + ex * math.cos(d), c[1] + y, c[2] + R_ * np.cos(a) - ex * math.sin(d))
    m = out(on(f), c + V(-.05, 0, -.1)); v0, v1 = -.115, arc + drop; P = [plate('pad', rrect(hy, v0, v1, .035, 3), m, 34, .055, .020, .004, inset=.020, step=-.005, mat='door' if big else 'plate')]
    for i, v in enumerate(np.linspace(v0 + .075, v1 - .055, 5 if big else 4)):
        p, n = m(np.linspace(-hy + .030, hy - .030, 7) / K, np.full(7, v)); T = p[-1] - p[0]; P.append(sweep('rib', p + n * .001, .0075, 'plate' if big else 'metal', 6))
    P += rivets(m, [(s * (hy - .013), v) for s in (-1, 1) for v in np.linspace(v0 + .03, v1 - .03, 5)], .0075, .005); o = join(P, 'padR')
    if side == 'R': return o
    n = flipx(o, 'padL'); bpy.data.objects.remove(o); return n

def helmet(P):
    M = mirror(P); c = V(0, .052, 1.690); d = rbox(P, c, (.104, .128, .106), .062); d = smin(d, ell(P, (0, .03, 1.715), (.112, .135, .108)), .03)
    d = smax(d, plane(M, (.075, .150, 1.70), (.72, .70, .06)), .008); d = smax(d, plane(P, (0, .150, 1.758), (0, .62, .78)), .01); d = smax(d, plane(P, (0, .10, 1.594), (0, .30, -.95)), .008)
    d = smin(d, rbox(P, (0, .010, 1.796), (.016, .100, .018), .006), .004)                                                                                                          # keel over the crown
    d = smax(d, -rbox(M, (.112, .045, 1.70), (.006, .048, .032), .004), .002)
    face = rbox(P, (0, .20, 1.668), (.072, .065, .054), .012); return smax(d, -face, .003)                                                                                          # hollow behind the visor

def visor():
    f = lambda u, v: S3(u * K, .196 - 1.6 * (u * K) ** 2 - .55 * np.maximum(0, v - 1.71) + .16 * np.minimum(0, v - 1.655), v); m = out(on(f), V(0, 0, 1.68)); P = [plate('vis', [(a / K, b) for a, b in [(-.052, 1.588), (.052, 1.588), (.094, 1.622), (.100, 1.716), (.082, 1.752), (-.082, 1.752), (-.100, 1.716), (-.094, 1.622)]], m, 14, .04, .012, .003, inset=.010, step=-.003, mat='plate')]
    # three stacked louvres: the Breakwater's own face, nothing like the contractors' single slit
    for z, hw in ((1.716, .066), (1.692, .048), (1.668, .030)):
        x = np.linspace(-hw, hw, 5); p, n = m(x / K, np.full(5, z)); P += [ribbon('lv', p + n * .0015, n, .0050, .0016, 'glow'), ribbon('lb', p + n * .004 + V(0, 0, .0085), n, .0032, .006, 'metal')]
    P.append(prism('chin', [(.150, 1.598), (.196, 1.602), (.206, 1.626), (.190, 1.648), (.150, 1.648)], .034, 'metal', bevel=.004)); P += rivets(m, [(s * .084, z) for s in (-1, 1) for z in (1.632, 1.670, 1.706)], .006, .004)
    return join(P, 'visor')

def lathe(name, a, ax, prof, mat, n=14):  # [(along, radius)]
    a = np.asarray(a, F); ax = unit(ax); u = unit(np.cross(ax, V(.31, .2, .9))); w = np.cross(ax, u); t = np.arange(n) / n * 2 * np.pi; R = [a + ax * l + (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w) * r for l, r in prof]; k = len(prof)
    return finish(obj(name, np.concatenate(R), [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)] + [list(range(n))[::-1], [(k - 1) * n + j for j in range(n)]]), mat, 0)

def gun():
    """Tidebreaker drum gun. Grips sit where the contractor's rifle has them, so the same hands fit."""
    P = []; g = lambda *a, **k: P.append(prism(*a, **k))
    g('rcv', [(-.190, -.006), (-.200, .070), (-.165, .094), (.150, .094), (.190, .070), (.190, -.008), (.080, -.026), (-.110, -.026)], .040, 'gun', bevel=.007, seg=2); g('rcp', [(-.165, .014), (-.165, .060), (-.140, .076), (.120, .076), (.150, .056), (.150, .012), (.10, .004), (-.13, .004)], .046, 'plate', bevel=.003)
    g('top', [(-.130, .090), (-.110, .118), (.080, .118), (.110, .090)], .026, 'gun', bevel=.004); P += [box('hl', (0, -.02 + i * .032, .121), (.020, .009, .004), 'metal', .001) for i in range(4)]
    g('hg', [(.185, .060), (.205, .070), (.330, .068), (.345, .050), (.335, -.004), (.200, -.010)], .030, 'rubber', bevel=.006, seg=2)
    P += [lathe('jkt', (0, .33, .033), (0, 1, 0), [(0, .046), (.018, .052), (.050, .052), (.060, .043), (.300, .043), (.310, .053), (.340, .056), (.350, .048)], 'gun', 12), lathe('muz', (0, .67, .033), (0, 1, 0), [(0, .030), (.020, .030), (.024, .046), (.110, .058), (.118, .052), (.119, .034), (.060, .026)], 'metal', 12), tube('bore', (0, .728, .033), (0, .732, .033), .027, 'rubber', 10, 0)]
    for i in range(6):  # cooling slots round the jacket
        a = i * math.pi / 3 + math.pi / 6; d = V(math.cos(a), 0, math.sin(a)); R = np.stack([np.cross(V(0, 1, 0), d), V(0, 1, 0), d], 1); P += [box('slt', V(0, .435 + j * .085, .033) + d * .0405, (.0085, .030, .005), 'soot', .002, R) for j in range(3)]
    g('grip', [(-.030, -.020), (.022, -.022), (.012, -.055), (.004, -.118), (-.046, -.112), (-.034, -.052)], .0165, 'rubber', bevel=.006, seg=2); P += [box('tg1', (0, .042, -.056), (.006, .026, .003), 'metal', .001), box('trg', (0, .030, -.038), (.003, .004, .014), 'metal', .001)]
    g('yoke', [(.070, -.014), (.180, -.014), (.180, -.040), (.070, -.040)], .030, 'metal', bevel=.004); P += [sweep('hose', spline([(-.034, -.17, .05), (-.075, -.24, .02), (-.095, -.32, -.02), (-.085, -.40, .02)], 14), .012, 'rubber', 7), box('gl', (.047, .02, .052), (.0015, .034, .0045), 'glow', .0004), box('gl', (-.047, .02, .052), (.0015, .034, .0045), 'glow', .0004)]
    o = join(P, 'gun'); c = V(0, .068, -.125)  # drum: a ribbed keg with its flat face to the front
    M_ = [lathe('drm', c, (0, 1, 0), [(0, .070), (.004, .102), (.016, .108), (.030, .108), (.036, .100), (.078, .100), (.084, .108), (.100, .108), (.110, .100), (.114, .074), (.110, .066)], 'plate', 16), disc('drc', c + V(0, .112, 0), (0, 1, 0), .034, .012, 'metal', 10), box('dst', c + V(0, .057, .098), (.034, .050, .012), 'metal', .004)]
    for i in range(6): a = i * math.pi / 3; M_.append(tube('drh', c + V(math.cos(a) * .070, .106, math.sin(a) * .070), c + V(math.cos(a) * .070, .119, math.sin(a) * .070), .013, 'gun', 8, 0))
    M_.append(box('dgl', c + V(0, .057, -.108), (.010, .030, .003), 'glow', .001)); m = join(M_, 'mag'); setverts(o, verts(o) + GUN_BIND); setverts(m, verts(m) + GUN_BIND); return o, m

def build():
    out_ = []; add = lambda o, rule, hi=None: out_.append((o, hi, rule)); s, e, w = J['uarmR'], J['farmR'], J['handR']; k, a, t = J['shinR'], J['footR'], J['thighR']
    v, q = mesh_sdf(suit, (-.62, -.30, .10), (.62, .30, 1.72), .0050); hi = setmat(obj('suit_hi', v, q), 'coat'); log('suit', len(v)); add(lowres(hi, 5200, 'suit_low'), 'suit', hi)
    v, q = mesh_sdf(helmet, (-.14, -.12, 1.56), (.14, .22, 1.86), .0018); hi = setmat(obj('helm_hi', v, q), 'mask'); add(lowres(hi, 1500, 'helm_low'), 'head', hi)
    for side, wrap in (('R', 'grip'), ('L', 'cup')):
        G_ = 1.13; v, q = mesh_sdf(lambda Q: H.glove(Q / F(G_), side, wrap) * F(G_), (-.08, -.075, -.055), (.19, .135, .10), .0017); Hf = hand_frame(side); o = obj('glove_hi' + side, J['hand' + side] + v @ Hf, q)
        if side == 'L': o.data.flip_normals()
        setmat(o, 'glove'); add(lowres(o, 1100, 'glove_low' + side), 'hand' + side, o)
    B_ = F(1.20); o0 = V(a[0], a[1], 0); v, q = mesh_sdf(lambda P: H.boot((P - o0) / B_ + o0) * B_, (.02, -.17, -.004), (.32, .30, .42), .0028); o = setmat(obj('boot_hiR', v, q), 'rubber'); l = lowres(o, 1000, 'boot_lowR'); add(l, 'bootR', o); add(flipx(l, 'boot_lowL'), 'bootL', flipx(o, 'boot_hiL')); log('sculpts')
    add(door(), 'door'); add(pad('R'), 'padR'); add(pad('L'), 'padL'); add(visor(), 'visor'); log('plates')
    # ---- weak spots: a hot core behind the door, a bearing in each shoulder, the face, and the furnace grate on the back
    c = V(0, .150, 1.325); y = V(0, 1, 0); P = [lathe('cor', c, y, [(0, .150), (.020, .150), (.030, .138), (.034, .108), (.022, .100)], 'metal', 18), disc('hot', c + y * .018, y, .100, .016, 'heat', 18), disc('hub', c + y * .030, y, .026, .018, 'metal', 10)]
    for i in range(6): q_ = i * math.pi / 3; d = V(math.cos(q_), 0, math.sin(q_)); P.append(box('bar', c + y * .036 + d * .062, (.040, .005, .006), 'metal', .002, rot('y', -math.degrees(q_))))
    for sx in (-1, 1): P += [sweep('pip', spline([(sx * .135, .150, 1.26), (sx * .165, .165, 1.20), (sx * .150, .165, 1.12), (sx * .09, .150, 1.075)], 12), .014, 'rubber', 7), sweep('pip', spline([(sx * .12, .150, 1.41), (sx * .145, .155, 1.46), (sx * .11, .135, 1.50)], 9), .012, 'metal', 7)]
    add(join(P, 'core'), 'chest')
    P = [lathe('brg', s + V(.066, 0, .012), (1, 0, .30), [(0, .092), (.040, .092), (.052, .078), (.050, .064), (.042, .062)], 'metal', 14), disc('hot', s + V(.108, 0, .024), (1, 0, .30), .062, .014, 'heat', 14), dome('hb', s + V(.122, 0, .028), (1, 0, .30), .018, .012, 'metal', 8)]; o = join(P, 'brgR'); add(o, 'clavR'); add(flipx(o, 'brgL'), 'clavL')
    add(join([box('fbk', (0, .128, 1.668), (.074, .010, .056), 'metal', .003), lathe('fce', (0, .134, 1.675), y, [(0, .050), (.012, .046), (.022, .030), (.026, .012)], 'heat', 12), box('fb1', (0, .160, 1.675), (.060, .004, .0045), 'metal', .001), box('fb2', (0, .150, 1.63), (.040, .012, .012), 'rubber', .003)], 'face'), 'head')
    # ---- back: collar bulwark, two boilers, furnace grate, fog horn, warning lamp
    f = lambda u, v: S3((.185 + .10 * (v - 1.45)) * np.sin(u * K / .185), .02 - (.175 + .05 * (v - 1.45)) * np.cos(u * K / .185), v); m = out(on(f), V(0, 0, 1.55)); hw = .185 * math.radians(118)
    add(join([plate('clr', [(x / K, z) for x, z in [(-hw, 1.455), (hw, 1.455), (hw, 1.555), (hw * .80, 1.600), (hw * .50, 1.690), (hw * .25, 1.715), (-hw * .25, 1.715), (-hw * .50, 1.690), (-hw * .80, 1.600), (-hw, 1.555)]], m, 14, .05, .018, .004, inset=.016, step=-.004)] + rivets(m, [(hw * q_, 1.480) for q_ in (-.9, -.7, .7, .9)] + [(hw * q_, 1.665) for q_ in (-.36, 0, .36)], .008, .006), 'collar'), 'chest')
    P = [prism('case', [(-.140, 1.075), (-.205, 1.060), (-.230, 1.090), (-.230, 1.470), (-.200, 1.505), (-.140, 1.505)], .180, 'plate', bevel=.010, seg=2), box('fur', (0, -.232, 1.235), (.052, .012, .105), 'heat', .003), box('frm', (0, -.236, 1.352), (.066, .022, .013), 'metal', .004), box('frm', (0, -.236, 1.118), (.066, .022, .013), 'metal', .004)]
    P += [box('frs', (x, -.236, 1.235), (.012, .022, .118), 'metal', .004) for x in (-.060, .060)] + [box('grt', (0, -.252, 1.150 + i * .034), (.052, .006, .006), 'metal', .002) for i in range(6)]
    for sx in (-1, 1): P += [lathe('blr', (sx * .128, -.262, 1.075), up, [(0, .030), (.016, .060), (.045, .068), (.385, .068), (.415, .058), (.432, .026)], 'door' if sx < 0 else 'plate', 14)] + [ring('hoop', (sx * .128, -.262, z), up, .069, .0065, 'metal', 14, 5) for z in (1.16, 1.40)]
    P += [sweep('hdr', spline([(-.128, -.262, 1.505), (-.128, -.262, 1.540), (-.09, -.262, 1.560), (.09, -.262, 1.560), (.128, -.262, 1.540), (.128, -.262, 1.505)], 18), .013, 'metal', 7)]
    h = V(.205, -.215, 1.735); P += [sweep('hrp', spline([(.150, -.262, 1.545), (.185, -.250, 1.600), (.205, -.235, 1.670), h - V(0, .005, .01)], 10), .015, 'metal', 7), lathe('hrn', h, (0, 1, .04), [(-.040, .012), (-.032, .034), (0, .036), (.012, .020), (.110, .024), (.170, .034), (.215, .056), (.236, .078), (.242, .078), (.236, .070), (.200, .040), (.15, .024)], 'metal', 16), box('hbk', (.200, -.150, 1.655), (.010, .016, .070), 'metal', .003)]
    q_ = V(-.215, -.200, 1.700); P += [tube('mst', (-.185, -.215, 1.46), q_, .012, 'metal', 8), lathe('lmb', q_, up, [(0, .026), (.010, .038), (.020, .038), (.024, .030)], 'metal', 10), tube('lmp', q_ + V(0, 0, .022), q_ + V(0, 0, .082), .027, 'glow', 10, .003, .022), lathe('lmc', q_ + V(0, 0, .080), up, [(0, .036), (.012, .036), (.028, .016)], 'metal', 10)]
    for i in range(4): d = V(math.cos(i * math.pi / 2 + .78), math.sin(i * math.pi / 2 + .78), 0); P.append(tube('cg', q_ + d * .035 + V(0, 0, .016), q_ + d * .035 + V(0, 0, .086), .0035, 'metal', 5, 0))
    add(join(P, 'pack'), 'chest'); log('back')
    # ---- storm skirt: four iron aprons on the coat bones, straps, belt
    def apron(name, a0, a1, z0, z1, off):
        f = lambda u, v: S3((.262 + off + .06 * (1 - v)) * np.sin(u * K / .2), (.196 + off + .17 * (1 - v)) * np.cos(u * K / .2) - .005, v); m = out(on(f), V(0, 0, .8)); r = lambda d: .2 * math.radians(d); c_ = [(r(a0 + 5), z0), (r(a1 - 5), z0), (r(a1), z0 + .045), (r(a1), z1), (r(a0), z1), (r(a0), z0 + .045)]
        zz = (z0 + z1) / 2; return join([plate(name, [(x / K, z) for x, z in c_], m, 16, .06, .014, .0035, inset=.017, step=-.004), plate(name + 'b', [(x / K, z) for x, z in [(r(a0 + 9), zz - .012), (r(a1 - 9), zz - .012), (r(a1 - 9), zz + .012), (r(a0 + 9), zz + .012)]], lambda u, v: (lambda p, n: (p + n * .006, n))(*m(u, v)), 20, .03, .008, .002, inset=0, mat='metal')] + rivets(m, [(r(a), z) for a in (a0 + 7, (a0 + a1) / 2, a1 - 7) for z in (z1 - .022,)] + [(r(a), zz) for a in (a0 + 14, a1 - 14)], .008, .012), name)
    F_, S_, B2 = apron('apF', 7, 62, .665, 1.000, .000), apron('apS', 56, 112, .715, 1.005, .016), apron('apB', 116, 172, .665, 1.000, .004); add(join([F_, S_], 'apFR'), 'coatFR'); add(flipx(F_, 'apFL'), 'coatFL'); add(B2, 'coatBR'); add(flipx(B2, 'apBL'), 'coatBL')
    n = 28; th = np.arange(n) / n * 2 * np.pi; R_ = lambda r, z: np.stack([(.236 + r) * np.sin(th), (.186 + r) * np.cos(th) - .005, np.full(n, z)], 1); v = np.concatenate([R_(-.03, 1.000), R_(.018, 1.000), R_(.018, 1.052), R_(-.03, 1.052)]); P = [finish(obj('belt', v, [[a_ * n + i, a_ * n + (i + 1) % n, (a_ + 1) * n + (i + 1) % n, (a_ + 1) * n + i] for a_ in range(3) for i in range(n)]), 'strap', .003), box('bkl', (0, .196, 1.026), (.050, .010, .030), 'metal', .005)]
    P += [box('pch', (sx * .205, .100, 1.000), (.026, .050, .050), 'strap', .007, rot('z', -sx * 28)) for sx in (-1, 1)]; add(join(P, 'belt'), 'hips')
    # ---- limbs: bracers, elbow cups, knee blocks, greaves, toe irons
    def cylmap(a_, b_, ref, r, r2, crown=0.):  # degrees around, metres along
        ax = unit(b_ - a_); rf = unit(ref - ax * ax.dot(ref)); sd = np.cross(ax, rf); Lg = np.linalg.norm(b_ - a_)
        def f(u, v): t_ = np.radians(u * K / (math.pi / 180 * .13)); rr = r + (r2 - r) * v / Lg + crown * np.exp(-(np.degrees(t_) / 16) ** 2); return (a_ + v[:, None] * ax + (np.cos(t_) * rr)[:, None] * rf + (np.sin(t_) * rr)[:, None] * sd).astype(F)
        return f, a_
    def limb(n_, a_, b_, ref, r, r2, oc, rule, crown=.0, th_=.014, mat='plate', riv=()):
        f, o_ = cylmap(a_, b_, ref, r, r2, crown); ax = unit(b_ - a_)
        def m(u, v): p, nn = on(f)(u, v); c_ = o_ + ((p - o_) @ ax)[:, None] * ax; g = np.sign((nn * (p - c_)).sum(1)); return p, nn * np.where(g == 0, 1, g)[:, None]
        o = plate(n_, oc, m, 20, .05, th_, .0035, inset=.014, step=-.004, mat=mat); p, nn = m(np.array([q[0] for q in riv] or [0], F), np.array([q[1] for q in riv] or [0], F)); o = join([o] + [dome('rv', p[i], nn[i], .0075, .006) for i in range(len(riv))], n_ + 'R'); add(o, rule + 'R'); add(flipx(o, n_ + 'L'), rule + 'L')
    limb('brc', e, w, V(.9, .30, .45), .094, .080, [(-78, .055), (78, .055), (84, .10), (76, .235), (50, .262), (-50, .262), (-76, .235), (-84, .10)], 'farm', .006, riv=[(-62, .075), (62, .075), (-56, .235), (56, .235)])
    limb('grv', k + V(0, 0, -.02), a + V(0, .02, 0), V(.10, 1, 0), .118, .118, [(-72, .030), (-40, .010), (40, .010), (72, .030), (76, .16), (66, .285), (-66, .285), (-76, .16)], 'shin', .012, .018, riv=[(-58, .05), (58, .05), (-56, .262), (56, .262), (-62, .16), (62, .16)])
    limb('kne', k + V(0, 0, .105), k + V(0, 0, -.08), V(.10, 1, 0), .118, .124, [(-42, .010), (42, .010), (58, .045), (58, .125), (40, .165), (-40, .165), (-58, .125), (-58, .045)], 'knee', .020, .018, riv=[(-44, .085), (44, .085)])
    limb('elb', e - unit(e - s) * .055, e + unit(e - s) * .10, V(.75, -.62, .25), .098, .096, [(-46, .014), (46, .014), (58, .05), (46, .105), (-46, .105), (-58, .05)], 'elbow', .012)
    d = unit((J['toeR'] - a) * V(1, 1, 0)); R = np.stack([np.cross(d, up), d, up], 1); o = box('toe', V(a[0], a[1], 0) + d * .205 + V(0, 0, .046), (.062, .056, .040), 'metal', .012, R, 2); add(o, 'footR'); add(flipx(o, 'toeL'), 'footL')
    g_, m_ = gun(); add(g_, 'gun'); add(m_, 'mag'); log('all parts'); return out_

# ---------------------------------------------------------------- skin
W0 = E.weights
def weights(rule, v):
    if rule != 'suit': return W0(rule, v) if rule not in PLATES and not rule.startswith('coat') and not rule.startswith('clav') and not rule.startswith('foot') else {b: (np.ones if b == rule else np.zeros)(len(v), F) for b in E.BONES}
    n = len(v); W = {b: np.zeros(n, F) for b in E.BONES}; S = v[:, 0] >= 0; m = np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1); z = v[:, 2]; s, e, w = J['uarmR'], J['farmR'], J['handR']
    def side(b, q): W[b + 'R'] += np.where(S, q, 0); W[b + 'L'] += np.where(S, 0, q)
    ua, fa = unit(e - s), unit(w - e); near = 1 - smooth01(np.minimum(cap(m, s, e, 0), cap(m, e, w, 0)), .112, .145); near = np.where((z < 1.14) & (m[:, 0] < .30), 0, near); arm = smooth01((m - s) @ ua, -.03, .09) * near; fore = smooth01((m - e) @ unit(ua + fa), -.055, .055) * near * (m[:, 0] > .28)
    side('farm', fore); side('uarm', arm * (1 - fore)); r = (1 - arm) * (1 - fore); cl = smooth01(m[:, 0], .08, .21) * smooth01(z, 1.33, 1.43); side('clav', r * cl); r = r * (1 - cl)
    th = smooth01(.955 - z - .3 * np.maximum(0, .07 - m[:, 0]), 0, .12); kz = J['shinR'][2]; sh = 1 - smooth01(z, kz - .06, kz + .06); lr = np.where(z > .80, smooth01(v[:, 0], -.03, .03), S)
    for d, c in (('R', lr), ('L', 1 - lr)): W['thigh' + d] += r * th * (1 - sh) * c; W['shin' + d] += r * th * sh * c
    r = r * (1 - th); sp, ch, nk, hd = smooth01(z, 1.04, 1.14), smooth01(z, 1.18, 1.30), smooth01(z, 1.50, 1.56), smooth01(z, 1.56, 1.62)
    for b, q in (('hips', 1 - sp), ('spine', sp - ch), ('chest', ch - nk), ('neck', nk - hd), ('head', hd)): W[b] += r * q
    return W

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for m in MATS + ['soot']: bpy.data.materials.new(m) if m not in bpy.data.materials else 0
    lows = build(); n = {}
    for lo, hi, r in lows: n[lo.name] = tris(lo)
    log('LOD0 tris', sum(n.values()), n)
    if 'clay' in A:
        cols = dict(coat=(.05, .06, .065), plate=(.20, .22, .22), door=(.50, .50, .45), rubber=(.02, .02, .022), metal=(.13, .13, .13), strap=(.07, .06, .045), mask=(.10, .11, .12), glow=(1, .45, .05), heat=(1, .16, .02), soot=(.03, .02, .02), gun=(.05, .055, .06), glove=(.03, .03, .035))
        for m in bpy.data.materials:
            m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*cols.get(m.name, (.2, .2, .2)), 1); b.inputs['Roughness'].default_value = .5
            if m.name in ('glow', 'heat'): b.inputs['Emission Color'].default_value = (*cols[m.name], 1); b.inputs['Emission Strength'].default_value = 2
        for lo, hi, r in lows:
            if hi: hi.hide_render = True
            if r in ('gun', 'mag'): setverts(lo, verts(lo) + V(.12, -.42, -.14))
        preview('heavy_clay', ('front', 'q', 'side', 'back'), (560, 1000), (0, .05, .92), 2.0, 10)
        for lo, hi, r in lows:
            if r in PLATES or r in ('gun', 'mag'): lo.hide_render = True
        preview('heavy_bare', ('front', 'q', 'side'), (560, 700), (0, .05, 1.35), 1.1, 10); return
    import enemy_heavy_bake as Bk; Bk.run(lows, SIZE, FAST, MOD, MATS + ['soot'], weights, log)
if __name__ == '__main__': main()
