# Dockhand 12: six round pump gun. Built like a cargo tool: ochre dock paint, slab receiver, ribbed pump, side-saddle shells, open ring sight.
from weapons_lib import *
from weapons_carbine import both, ringprism_z

SIGHT_Z = 96.0
SIGHT_Y = 40.0
BZ = 14.0    # barrel axis
TZ = -20.0   # magazine tube axis


def shell(p, d, part, hull='hull', n=18):  # 12 gauge: 18.5 mm x 62 mm, brass head at p, pointing along d
    d = Vector(d).normalized(); p = Vector(p); o = [lathe('head', p, d, [(0, 10.6), (2, 10.6), (2, 9.6), (15, 9.6)], 'brass', n, .5, 1, part), lathe('hull', p + d * 15, d, [(0, 9.3), (43, 9.3), (46, 8), (45, 3)], hull, n, .5, 1, part)]; cyl('primer', p + d * -.2, p + d * 1, 3, 'steel', 12, .2, 1, part); return o


def build():
    # ---- receiver ----
    r = loft('recv', [sec(-128, octa(20, -36, 22, 9, 8)), sec(-100, octa(27, -40, 34, 11, 9)), sec(-66, octa(30, -42, 40, 12, 9)), sec(150, octa(30, -42, 40, 12, 9)), sec(172, octa(27, -38, 36, 11, 9))], 'gunmetal', 0)
    port = prism('s', [(22, 0), (112, 0), (112, 24), (30, 24), (22, 18)], 14, 50, 'dark', 0, part=None); load = box('s', (0, 82, -44), (30, 88, 40), 'dark', 0, part=None); cut(r, port, load); bevel(r, 2, 3)
    box('liner', (10, 66, 12), (6, 88, 26), 'dark', .5); box('lifter', (0, 82, -25), (24, 86, 3), 'steel', 1, 2, 'lifter', rot=(-4, 0, 0))
    ringprism_z('loadlip', rrect(21, 50, 7, 3, 0, 82), rrect(15.5, 44, 5, 3, 0, 82), -46, -38, 'gunmetal', 1.5)
    # ochre slab panels, bolted on
    def side():
        o = [prism('panel', [(-92, 24), (6, 24), (16, 16), (16, -14), (4, -28), (-70, -28), (-92, -10)], -29, -34.5, 'paint', 1.8, 2, taper=2), prism('panel2', [(-80, 14), (-44, 14), (-36, 6), (-36, -10), (-66, -10), (-80, 0)], -34, -36.4, 'gunmetal', 1, 2, taper=1.2)]
        o += [prism('rib', [(y, 18), (y + 5, 18), (y - 8, -20), (y - 13, -20)], -34, -37, 'dark', .9, 2, taper=.8) for y in (-14, -4, 6)]
        o += [prism('front', [(126, 30), (166, 28), (166, -28), (138, -34), (126, -24)], -28, -34, 'gunmetal', 1.6, 2, taper=2), prism('strap', [(-60, 33), (160, 33), (160, 28), (-60, 28)], -28, -32.5, 'dark', .9, 2, taper=.8)]
        o += [screw((x, y, z), (-1, 0, 0), 3.3) for x, y, z in ((-34.5, -86, 17), (-34.5, -72, -22), (-34.5, 0, -22), (-34.5, -30, 19), (-34, 134, 22), (-34, 158, -20), (-34, 134, -20))]
        return o
    both(side)
    # ---- lower: trigger group, grip, stock ----
    lo = prism('lower', [(-122, -30), (140, -36), (140, -46), (126, -50), (40, -50), (20, -56), (-60, -60), (-86, -48), (-122, -44)], -22, 22, 'polymer', 0); cut(lo, box('s', (0, 82, -44), (31, 90, 40), 'dark', 0, part=None)); bevel(lo, 2.4, 2)
    sidering('guard', [(36, -50), (36, -80), (28, -92), (-18, -92), (-30, -82), (-34, -52)], [(30, -50), (30, -78), (25, -86.5), (-16, -86.5), (-25, -78), (-28, -52)], -9, 9, 'gunmetal', 1.8, 2)
    lathe('safety', (-22, 20, -47), (-1, 0, 0), [(0, 5.5), (5, 5.5), (6, 4.5)], 'steel', 18, .4)
    g = []
    for t, w, d, off in ((0, 17, 28, 0), (.12, 18, 26, -1), (.3, 19, 25.5, 1), (.5, 18.5, 25, .5), (.7, 19, 25.5, .8), (.88, 19.5, 26.5, 0), (1, 20, 27.5, -1)):
        z = -54 - t * 112; cy = -50 - t * 44 + off; g.append([(x, y + cy, z - (y / d) * 4) for x, y in rrect(w, d, 11, 4)])
    loft('grip', g, 'stipple', 1.5, 2, ang=40); loft('gripcap', [[(x, y - 95, -164 - (y / 26) * 4) for x, y in rrect(21, 28.5, 11, 4)], [(x, y - 98, -176 - (y / 26) * 4) for x, y in rrect(20, 27, 10, 4)]], 'paint', 1.6, 2, ang=40)
    prism('beaver', [(-62, -44), (-104, -40), (-116, -46), (-108, -54), (-88, -62), (-68, -80)], -14, 14, 'polymer', 3, 3)
    st = prism('stock', [(-118, 20), (-160, 24), (-340, 22), (-346, 16), (-346, -108), (-326, -112), (-250, -70), (-190, -40), (-118, -40)], -20, 20, 'polymer', 0); cut(st, prism('s', [(-200, -8), (-318, -8), (-318, -80), (-256, -46), (-210, -26)], -40, -13, 'dark', 0, part=None), prism('s', [(-200, -8), (-318, -8), (-318, -80), (-256, -46), (-210, -26)], 13, 40, 'dark', 0, part=None)); bevel(st, 4, 3)
    prism('comb', [(-168, 20), (-174, 30), (-330, 30), (-336, 20)], -18, 18, 'rubber', 4, 3); prism('pad', [(-345, 26), (-362, 22), (-370, -44), (-362, -114), (-345, -110)], -21.5, 21.5, 'rubber', 4, 3)
    both(lambda: [prism('brace', [(y, -12), (y + 9, -12), (y + 1, -60), (y - 8, -56)], -13, -17, 'polymer2', 1.2, 2) for y in (-232, -262, -292)])
    # ---- barrel, vented shroud, tube, clamp, breacher ----
    tube('barrel', (0, 160, BZ), (0, 566, BZ), 12.6, 9.4, 'dark', 28, .8)
    sh = loft('shroud', [sec(172, octa(20, BZ - 4, 40, 9, 2)), sec(470, octa(20, BZ - 4, 40, 9, 2)), sec(488, octa(16, BZ - 4, 34, 7, 2))], 'gunmetal', 0)
    cut(sh, *[prism('v', [(y, 19), (y + 14, 19), (y + 19, 27), (y + 5, 27)], -40, 40, 'dark', 0, part=None) for y in range(192, 460, 26)], *[box('v', (0, y + 8, 42), (9, 14, 10), 'dark', 0, part=None) for y in range(192, 460, 26)]); bevel(sh, 1.1, 2)
    cyl('tube', (0, 160, TZ), (0, 506, TZ), 13.2, 'gunmetal', 28, .8); lathe('cap', (0, 506, TZ), (0, 1, 0), [(0, 15.5), (16, 15.5), (20, 13), (24, 7)], 'dark', 28, .7)
    for k in range(14): a = k * 2 * math.pi / 14; box('ck', (15.3 * math.cos(a), 514, TZ + 15.3 * math.sin(a)), (2, 12, 2), 'dark', .5, 1, rot=(0, -math.degrees(a), 0))
    loft('clamp', [sec(470, octa(21, -38, 32, 14, 14)), sec(494, octa(21, -38, 32, 14, 14))], 'paint', 1.8, 2); both(lambda: [screw((-21, 482, z), (-1, 0, 0), 3.4) for z in (-14, 8)])
    br = tube('breach', (0, 540, BZ), (0, 612, BZ), 18.5, 10.2, 'gunmetal', 32, 0); cut(br, *[box('t', (0, 612, BZ), (60, 12, 5.5), 'dark', 0, part=None, rot=(0, a, 0)) for a in (0, 45, 90, 135)], *[box('t', (0, y, BZ), (60, 7, 6), 'dark', 0, part=None, rot=(0, a, 0)) for y in (560, 578) for a in (0, 90)]); bevel(br, .9, 2)
    lathe('bring', (0, 536, BZ), (0, 1, 0), [(0, 16), (4, 20.5), (10, 20.5), (12, 18.5)], 'steel', 32, .5)
    # ---- side saddle, four shells nose down ----
    box('saddle', (-31.5, 72, -6), (4, 98, 40), 'polymer', 1.4, 2); box('sadtop', (-41, 72, 1), (18, 98, 9), 'polymer', 2, 2); box('sadbot', (-40, 72, -23), (16, 98, 7), 'polymer', 2, 2)
    for i in range(4): shell((-42, 36 + i * 24, 22), (0, 0, -1), 'body', 'hull' if i != 2 else 'paint', 16)
    # ---- ring sight and round counter ----
    rail(-40, 146, 40, 'gunmetal')
    Z = SIGHT_Z; box('smount', (0, SIGHT_Y, 57), (32, 46, 12), 'gunmetal', 1.8); prism('sleg', [(20, 60), (60, 60), (54, Z - 24), (28, Z - 24)], -14, 14, 'gunmetal', 1.6, 2)
    u = [(SIGHT_Y - 13, 27.5), (SIGHT_Y + 13, 27.5), (SIGHT_Y + 13, 22), (SIGHT_Y - 13, 22)]; lathe('ring', (0, 0, Z), (0, 1, 0), u, 'gunmetal', 40, 1.2, 2, closed=True); lathe('ringt', (0, 0, Z), (0, 1, 0), [(SIGHT_Y - 5, 29.4), (SIGHT_Y + 5, 29.4), (SIGHT_Y + 5, 26), (SIGHT_Y - 5, 26)], 'paint', 40, .8, 2, closed=True)
    for a in (55, 125): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); box('ear', (29 * c, SIGHT_Y, Z + 29 * s), (7, 20, 7), 'dark', 1.4, 2, rot=(0, -a, 0))
    lathe('sknob', (14, SIGHT_Y, 68), (1, 0, 0), [(0, 7), (8, 7), (9, 6)], 'steel', 18, .5); screw((-16, SIGHT_Y - 12, 57), (-1, 0, 0), 3); screw((-16, SIGHT_Y + 12, 57), (-1, 0, 0), 3)
    N_ = 32; new('lens', [(22.2 * math.cos(k * 2 * math.pi / N_), SIGHT_Y, Z + 22.2 * math.sin(k * 2 * math.pi / N_)) for k in range(N_)], [tuple(range(N_))], 'black', 'lens')
    pod = prism('pod', [(-92, 36), (-86, 64), (-70, 70), (-44, 62), (-40, 36)], -24, 20, 'polymer', 0); cut(pod, box('w', (-2, -94.5, 51.5), (31, 16, 21), 'dark', 0, part=None, rot=(-12, 0, 0))); bevel(pod, 1.6, 2)
    box('scrback', (-2, -86, 51), (33, 3, 23), 'black', .3, 1, rot=(-12, 0, 0)); box('scr', (-2, -87.8, 51), (28, .6, 18), 'black', 0, part='screen', rot=(-12, 0, 0))
    prism('podhood', [(-95, 62), (-84, 73), (-68, 74), (-42, 65), (-44, 60), (-70, 68), (-82, 67), (-92, 58)], -26, 22, 'gunmetal', 1.1, 2); prism('podside', [(-84, 38), (-80, 60), (-66, 64), (-50, 58), (-48, 38)], -23, -28, 'paint', 1.4, 2, taper=2)
    # ---- moving parts: pump (ribbed, wraps the tube) with action bars, bolt, trigger, loose shell ----
    oc = lambda k: octa(29 + k, -46 - k, 6 + k * .5, 12, 16); rg = [sec(262, oc(-6)), sec(268, oc(0))]; y = 274
    while y < 404: rg += [sec(y, oc(0)), sec(y + 2.5, oc(-4.5)), sec(y + 7, oc(-4.5)), sec(y + 9.5, oc(0))]; y += 17
    rg += [sec(414, oc(1)), sec(422, oc(1)), sec(428, oc(-6))]; loft('pump', rg, 'polymer', .9, 2, 'pump', ang=20)
    for s in (-1, 1): box('bar', (s * 17.5, 214, -20), (3.4, 120, 9), 'steel', .8, 2, 'pump'); prism('pplate', [(280, -8), (408, -8), (400, -24), (288, -24)], s * 27, s * 31.5, 'paint', 1.4, 2, 'pump', taper=1.6); [screw((s * 31.3, y, -16), (s, 0, 0), 3, 'pump') for y in (296, 392)]
    box('bolt', (7, 66, 12), (24, 84, 22), 'steel', 2, 2, 'bolt'); [box('br', (19.4, y, 12), (1.6, 3.4, 16), 'dark', .5, 1, 'bolt') for y in (82, 90, 98)]; box('ext', (19.6, 46, 15), (2, 26, 6), 'dark', .6, 1, 'bolt')
    prism('trig', [(8, -54), (-2, -54), (-4, -66), (-10, -78), (-6, -81), (1, -70), (8, -64)], -5, 5, 'steel', 1.4, 2, 'trigger')
    shell((0, -30, 0), (0, 1, 0), 'shell', n=24)
    # ---- markings ----
    L = Sheet(-380, 630, -190, 130, True); R = Sheet(-380, 630, -190, 130)
    for s in (L, R):
        s.text(-78, 18.5, 'DOCKHAND 12', 6.2); s.text(-77, 2, '12', 12); s.text(300, -16, 'PULL TO CYCLE', 4.4, s.PNT); s.text(128, 0, '6 RD', 7, s.PNT); s.text(-150, 6, 'BERTH 09', 8, s.PNT); s.text(150, 12, 'II', 7, s.ENG)
        s.poly([(474, 22), (490, 22), (490, 19), (474, 19)], s.PNT); s.line([(178, 36), (460, 36)], .5, s.ENG)
        for i in range(5): s.poly([(-90 + i * 8, -25), (-86 + i * 8, -25), (-83 + i * 8, -20), (-87 + i * 8, -20)], s.PNT)
    return {'L': L.save('dh_L'), 'R': R.save('dh_R')}


ANCHORS = dict(sight=(0, SIGHT_Y, SIGHT_Z), muzzle=(0, 614, BZ), eject=(24, 66, 12), screen=(-2, -88.2, 51), load=(0, 82, -44), pump=(0, 345, -20), trigger=(0, -2, -58))
