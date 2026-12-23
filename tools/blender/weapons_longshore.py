# Longshore 9: heavy semi-automatic marksman rifle, 9 rounds. A ship's fitting that became a rifle: sea-grey enamel hull plates over a dark keel,
# and a long-recoil action: the whole barrel slides back between two hydraulic buffers with every shot (part "barrel").
from weapons_lib import *
from weapons_carbine import both, ringprism_z

SIGHT_Z = 108.0   # optic axis above bore
SIGHT_Y = 2.0     # eyepiece plane
BZ = 8.0          # barrel axis
MAG_Y = 104.0


def build():
    # ---- receiver ----
    r = loft('recv', [sec(-150, octa(22, -16, 28, 11, 6)), sec(-124, octa(29, -20, 36, 12, 6)), sec(-95, octa(31, -20, 41, 13, 6)), sec(-86, octa(32, -20, 55, 15, 6)), sec(186, octa(32, -20, 55, 15, 6)), sec(204, octa(29, -20, 48, 13, 6))], 'gunmetal', 0)
    slot = prism('s', [(34, 19), (150, 19), (157, 25), (157, 32), (34, 32)], -50, -22, 'dark', 0, part=None); port = prism('s', [(42, 10), (128, 10), (128, 37), (52, 37), (42, 28)], 17, 50, 'dark', 0, part=None)
    cut(r, slot, port); bevel(r, 1.6, 3)
    box('portliner', (11, 85, 24), (8, 90, 28), 'dark', .5); box('slotliner', (-20, 95, 26), (3, 124, 14), 'dark', .4)
    # keel: one long dark spine from trigger to cradle
    low = [(-124, -14), (212, -14), (212, -34), (170, -40), (160, -78), (152, -86), (54, -86), (46, -78), (42, -54), (-8, -54), (-22, -62), (-58, -60), (-76, -42), (-124, -32)]
    l = prism('keel', low, -26, 26, 'polymer', 0); cut(l, box('w', (0, MAG_Y, -60), (37, 84, 80), 'dark', 0, part=None)); bevel(l, 2.4, 2)
    ringprism_z('collar', rrect(31, 56, 7, 3, 0, MAG_Y), rrect(19.5, 43.5, 3, 3, 0, MAG_Y), -91, -68, 'gunmetal', 1.8, 2)
    for y in (66, 79, 92, 105, 118, 131, 144): both(lambda: box('colrib', (-31.4, y, -79.5), (3, 6.4, 14), 'dark', 1, 2))

    # ---- hull plates: thick enamel over the receiver, stepped like shell plating ----
    def side():
        o = [prism('hull1', [(-118, -10), (6, -10), (22, 4), (30, 4), (30, -30), (14, -47), (-50, -47), (-70, -36), (-118, -28)], -25, -35, 'enamel', 2, 3, taper=2.2),
             prism('hull2', [(24, 5), (168, 5), (186, -10), (186, -37), (174, -37), (166, -64), (36, -64), (36, -28)], -25, -37.5, 'enamel', 2.2, 3, taper=2.4),
             prism('hull3', [(-116, 23), (-84, 28), (-62, 41), (20, 41), (28, 34), (28, 12), (8, -4), (-102, -4), (-116, 6)], -28.5, -34, 'enamel', 1.8, 3, taper=2.2),
             prism('inlay', [(48, -8), (156, -8), (168, -18), (160, -52), (52, -52)], -37, -39.4, 'gunmetal', 1.1, 2, taper=1.4),
             prism('strake', [(-52, 45), (30, 45), (38, 40), (178, 40), (178, 35.5), (36, 35.5), (28, 40.5), (-52, 40.5)], -26, -34.5, 'dark', .9, 2, taper=.6),
             prism('hullslot', [(-90, 23), (-30, 23), (-24, 18), (-90, 18)], -33.6, -35, 'dark', .5, 1, taper=.4)]
        o += [prism('gill', [(y, 14), (y + 5, 14), (y - 2, 1), (y - 7, 1)], -33.5, -35.6, 'dark', .5, 1) for y in (-84, -73, -62, -51, -40)]
        for y, z, x in ((-108, -19, -35), (-60, -39, -35), (8, -39, -35), (18, -6, -35), (176, -30, -37.5), (44, -58, -37.5), (158, -58, -37.5), (30, -20, -37.5), (-109, 16, -34), (14, 34, -34), (-10, 4, -34)): o.append(screw((x + .4, y, z), (-1, 0, 0), 3.4))
        return o
    both(side)
    # selector, mag paddle, forward knob
    lathe('sel', (-33, -34, -30), (-1, 0, 0), [(0, 8), (4.6, 8), (5.6, 7)], 'steel', 22, .5); box('sellev', (-39.6, -24, -27), (4, 24, 6), 'steel', 1.4, 2, rot=(14, 0, 0))
    both(lambda: prism('paddle', [(40, -66), (52, -66), (56, -84), (50, -92), (42, -88)], -24, -31, 'steel', 1.2, 2, taper=1))
    lathe('fknob', (32, 8, 24), (1, -.5, 0), [(0, 9), (9, 9), (9, 7.4), (13, 7.4), (14, 6.4)], 'steel', 22, .6)
    # deck: ribs behind the dash, lifting eye
    for y in (-136, -127, -118, -109): box('deckrib', (0, y, 37.4 + (y + 118) * .22), (25, 4.4, 4.4), 'dark', 1, 2, rot=(12, 0, 0))
    # ---- guard, grip (same grip as the carbine so the glove closes the same way) ----
    sidering('guard', [(46, -52), (46, -82), (37, -93), (-6, -93), (-18, -82), (-20, -52)], [(40.5, -52), (40.5, -80), (34, -87.5), (-3, -87.5), (-12.5, -78), (-14.5, -52)], -8.5, 8.5, 'gunmetal', 1.8, 2)
    g = []
    for t, w, d, off in ((0, 17, 27.5, 0), (.12, 18, 25.5, -1), (.3, 19, 25, 1.5), (.5, 18.5, 24.5, .5), (.7, 19, 25, 1), (.88, 19.5, 26, 0), (1, 20, 27, -1)):
        z = -52 - t * 112; cy = -37 - t * 40 + off; g.append([(x, y + cy, z - (y / d) * 4) for x, y in rrect(w, d, 11, 4)])
    loft('grip', g, 'stipple', 1.5, 2, ang=40)
    loft('gripcap', [[(x, y - 78, -162 - (y / 26) * 4) for x, y in rrect(21, 28, 11, 4)], [(x, y - 81, -174 - (y / 26) * 4) for x, y in rrect(20, 26.5, 10, 4)]], 'gunmetal', 1.8, 2, ang=40)
    prism('beaver', [(-52, -44), (-90, -41), (-101, -47), (-94, -55), (-76, -62), (-56, -78)], -13.5, 13.5, 'polymer', 3, 3)
    # ---- stock: open steel frame, enamel cheek plate, thick pad ----
    cyl('spine', (0, -148, 6), (0, -344, 6), 15, 'gunmetal', 28, 1.2)
    for y in (-196, -186, -176): lathe('nut', (0, y, 6), (0, 1, 0), [(0, 19.5), (6, 19.5)], 'dark', 28, .9)
    st = prism('stock', [(-206, 30), (-352, 36), (-360, 28), (-360, -104), (-338, -108), (-318, -92), (-262, -30), (-206, -18)], -20, 20, 'polymer', 0); cut(st, prism('s', [(-270, -22), (-338, -22), (-338, -88), (-324, -80)], -40, 40, 'dark', 0, part=None)); bevel(st, 3.4, 3)
    prism('cheek', [(-198, 34), (-206, 52), (-330, 56), (-340, 48), (-340, 32)], -23, 23, 'rubber', 4, 3); both(lambda: [cyl('cpost', (-15, y, 20), (-15, y, 40), 5, 'steel', 16, .6) for y in (-222, -322)])
    prism('pad', [(-360, 40), (-376, 35), (-383, -36), (-376, -112), (-360, -108)], -22, 22, 'rubber', 4, 3)
    both(lambda: [prism('stplate', [(-222, 18), (-346, 22), (-346, -12), (-262, -12), (-222, 2)], -19, -25, 'enamel', 1.8, 3, taper=2.4), screw((-24.6, -334, 5), (-1, 0, 0), 3.6), screw((-24.6, -238, 8), (-1, 0, 0), 3.6)])
    # ---- cradle: a trough that carries the sliding barrel. Side strakes are enamel, slots show the barrel and buffers ----
    b = loft('cradle', [sec(200, octa(33, -44, -4, 4, 14)), sec(226, octa(35, -50, -4, 4, 17)), sec(446, octa(35, -50, -4, 4, 17)), sec(500, octa(29, -36, -4, 4, 13))], 'polymer', 0)
    cut(b, *[box('g', (0, y, -55), (90, 6, 14), 'dark', 0, part=None) for y in range(242, 440, 16)]); bevel(b, 1.8, 2)
    both(lambda: [prism('strakelow', [(204, -6), (478, -6), (496, -14), (496, -24), (220, -30), (204, -24)], -32, -39, 'enamel', 1.8, 3, taper=2.2)] + [screw((-38.4, y, -16), (-1, 0, 0), 3.2) for y in (216, 480)] + [box('grib', (-39.4, y, -17), (2.6, 7, 10), 'rubber', .8, 2) for y in range(262, 402, 14)])
    both(lambda: [prism('post', [(y, -8), (y + 15, -8), (y + 33, 34), (y + 17, 34)], -27, -36, 'gunmetal', 1.6, 2, taper=1.4) for y in (204, 298, 392)])
    both(lambda: prism('gunwale', [(200, 46), (452, 46), (470, 38), (470, 28), (200, 28)], -24, -37, 'enamel', 2, 3, taper=2.4))
    both(lambda: [prism('gwslot', [(y, 40), (y + 26, 40), (y + 22, 34), (y - 4, 34)], -36.6, -38, 'dark', .5, 1, taper=.4) for y in (222, 262, 302, 342)] + [screw((-36.7, y, 37), (-1, 0, 0), 3.2) for y in (208, 384, 456)])
    # hydraulic buffers: fixed dark cylinders, bright rods belong to the barrel
    both(lambda: [cyl('buffer', (-15.5, 196, 37), (-15.5, 420, 37), 8.6, 'dark', 22, .8), lathe('bcap', (-15.5, 414, 37), (0, 1, 0), [(0, 10.4), (12, 10.4), (14, 9), (14, 5)], 'bronze', 22, .6)] + [lathe('bring', (-15.5, y, 37), (0, 1, 0), [(0, 9.7), (5, 9.7)], 'steel', 22, .6) for y in (230, 330)])
    both(lambda: prism('bow', [(460, 44), (482, 44), (492, 34), (492, -10), (460, -10)], -20.5, -33, 'gunmetal', 1.8, 2, taper=1.6))
    # bipod folded forward under the barrel
    box('bphinge', (0, 488, -33), (46, 24, 14), 'gunmetal', 2, 2)
    both(lambda: [cyl('leg', (-17, 486, -35), (-15, 640, -26), 5.6, 'dark', 16, .8), cyl('leg2', (-15.4, 618, -27.3), (-14.8, 676, -23.9), 4, 'steel', 16, .6), box('foot', (-14.7, 680, -24), (11, 14, 11), 'rubber', 2.4, 2)] + [lathe('legring', (-17 + (y - 486) * .013, y, -35 + (y - 486) * .058), (0, 1, .06), [(0, 7.2), (6, 7.2)], 'gunmetal', 16, .6) for y in (520, 612)])
    # ---- sliding barrel group ----
    lathe('barrel', (0, 190, BZ), (0, 1, 0), [(0, 15.5), (250, 15.5), (262, 13.4), (530, 12.2)], 'gunmetal', 30, 0, part='barrel')
    for k in range(6): a = k * math.pi / 3 + math.pi / 6; box('flute', (14.6 * math.cos(a), 310, BZ + 14.6 * math.sin(a)), (4.6, 210, 4.4), 'dark', 1.4, 2, 'barrel', rot=(0, -math.degrees(a), 0))
    for y in (470, 478, 486): lathe('heat', (0, y, BZ), (0, 1, 0), [(0, 17), (4.6, 17)], 'bronze', 30, .7, part='barrel')
    yk = prism('yoke', [(512, 48), (540, 48), (550, 38), (550, -8), (512, -8)], -27, 27, 'enamel', 0, part='barrel'); cut(yk, *[box('ykc', (s * 27, 532, 8), (14, 60, 26), 'dark', 0, part=None) for s in (-1, 1)]); bevel(yk, 2, 3)
    for s in (-1, 1): cyl('rod', (s * 15.5, 380, 37), (s * 15.5, 520, 37), 5.2, 'steel', 18, .4, 1, 'barrel'); lathe('rodnut', (s * 15.5, 548, 37), (0, 1, 0), [(0, 7), (6, 7), (7.4, 5.6)], 'steel', 6, .6, 2, 'barrel')
    box('fsight', (0, 530, 52), (9, 20, 10), 'dark', 1.4, 2, 'barrel')
    lathe('bnut', (0, 690, BZ), (0, 1, 0), [(0, 16), (5, 18.5), (14, 18.5), (16, 16.5)], 'steel', 8, 1, part='barrel')
    # muzzle: three great swept baffles
    br = loft('brake', [sec(704, octa(18, BZ - 18, BZ + 18, 7)), sec(712, octa(26, BZ - 22, BZ + 22, 10)), sec(824, octa(26, BZ - 22, BZ + 22, 10)), sec(836, octa(20, BZ - 18, BZ + 18, 8))], 'gunmetal', 0, part='barrel')
    cut(br, *[prism('p', [(y, BZ - 13), (y + 17, BZ - 13), (y + 9, BZ + 13), (y - 8, BZ + 13)], *x, 'dark', 0, part=None) for y in (728, 760, 792) for x in ((-60, -12), (12, 60))], *[box('t', (0, y, BZ + 22), (20, 8, 12), 'dark', 0, part=None) for y in (742, 774, 806)], cyl('bo', (0, 700, BZ), (0, 860, BZ), 8.2, 'dark', 24, 0, part=None)); bevel(br, 1.4, 2)
    cyl('liner', (0, 704, BZ), (0, 716, BZ), 9.5, 'black', 20, .3, 1, 'barrel')
    loft('band', [sec(713, octa(27.2, BZ - 23.2, BZ + 23.2, 10.4)), sec(720, octa(27.2, BZ - 23.2, BZ + 23.2, 10.4))], 'paint', .8, 2, 'barrel')
    # ---- readout dash, set low so the eyepiece looks over it ----
    dash = prism('dash', [(-90, 44), (-86, 69), (-66, 75), (-18, 72), (-8, 64), (-8, 44)], -29, 29, 'polymer', 0); cut(dash, box('win', (0, -98, 57.5), (49, 30, 24.6), 'dark', 0, part=None, rot=(-24, 0, 0))); bevel(dash, 1, 2)
    box('scrback', (0, -83, 57.5), (53, 3, 27), 'black', .3, 1, rot=(-24, 0, 0)); box('scr', (0, -85, 58), (46, .6, 22.5), 'black', 0, part='screen', rot=(-24, 0, 0))
    prism('hood', [(-86, 71), (-64, 78.5), (-24, 75.5), (-19, 70), (-62, 74), (-84, 67.5)], -30, 30, 'enamel', 1.3, 2); both(lambda: prism('dcheek', [(-80, 48), (-76, 68), (-60, 75), (-28, 72), (-20, 65), (-20, 48)], -27, -33, 'gunmetal', 1.6, 2, taper=2))
    for y in (-48, -40, -32): box('dvent', (0, y, 77.3), (24, 3.6, 1.6), 'black', .5, 1, rot=(-4, 0, 0))
    # ---- optic: a squat deck telescope. Rectangular eyepiece, prism house, round objective ----
    Z = SIGHT_Z; rail(8, 196, 55, 'gunmetal')
    for y0 in (24, 132): prism('ring', [(y0, 58), (y0 + 30, 58), (y0 + 27, Z - 26), (y0 + 3, Z - 26)], -18, 18, 'gunmetal', 1.8, 2); both(lambda: [prism('clamp', [(y0 + 1, 57), (y0 + 29, 57), (y0 + 29, 69), (y0 + 22, 74), (y0 + 8, 74), (y0 + 1, 69)], -16, -23.5, 'dark', 1.5, 2, taper=1.6), lathe('cnut', (-22.6, y0 + 15, 64), (-1, 0, 0), [(0, 6.4), (5.4, 6.4), (7, 4.8)], 'steel', 6, .6)])
    O = lambda w, h, c: octa(w, Z - h, Z + h, c)
    ringprism('eye', O(37, 30.5, 11), O(33.2, 26.7, 8.6), 0, 26, 'rubber', 1.6, 3); ringprism('eye2', O(38.4, 32, 11.6), O(34, 27.5, 9), 18, 34, 'gunmetal', 1.6, 2)
    ph = loft('prism', [sec(34, O(35.4, 29, 10.6)), sec(118, O(35.4, 29, 10.6)), sec(134, O(31, 27, 11))], 'enamel', 0); cut(ph, loft('in', [sec(20, O(31, 24.6, 8)), sec(150, O(26, 22, 8))], 'dark', 0, part=None)); bevel(ph, 2, 3); f = lambda y, o: sec(y, o); loft('bore', [f(30, O(31.4, 25, 8.2)), f(140, O(26.6, 22.6, 8.2)), f(140, O(25.4, 21.4, 7.6)), f(30, O(30.2, 23.8, 7.6))], 'bore', 0, closed=True)
    both(lambda: [prism('pplate', [(44, Z - 14), (108, Z - 14), (112, Z - 6), (112, Z + 12), (104, Z + 17), (44, Z + 17)], -34.5, -38.6, 'gunmetal', 1.3, 2, taper=1.8)] + [screw((-38.2, y, z), (-1, 0, 0), 2.8) for y in (51, 104) for z in (Z - 8, Z + 11)])
    u = [(128, 27), (150, 27), (166, 35.5), (206, 35.5), (206, 31.5), (168, 31.5), (150, 24), (128, 24)]; lathe('obj', (0, 0, Z), (0, 1, 0), u, 'gunmetal', 40, 1.2, 2, closed=True)
    for y in (174, 182, 190): lathe('objrib', (0, y, Z), (0, 1, 0), [(0, 37), (4, 37), (4, 34.6), (0, 34.6)], 'dark', 40, .7, 2, closed=True)
    lathe('objglass', (0, 196, Z), (0, 1, 0), [(0, 31.8), (1, 31.8), (1.6, 28), (3, 14)], 'glass', 40, 0)
    lathe('turret', (0, 78, Z + 27), (0, 0, 1), [(0, 15), (6, 15), (6, 12.6), (18, 12.6), (20, 11)], 'gunmetal', 28, .6); lathe('tcap', (0, 78, Z + 46.6), (0, 0, 1), [(0, 9), (1.6, 9), (2.4, 8)], 'bronze', 24, .4)
    for k in range(18): a = k * math.pi / 9; box('kn', (12.8 * math.cos(a), 78 + 12.8 * math.sin(a), Z + 39.5), (1.7, 1.9, 9), 'dark', .4, 1, rot=(0, 0, math.degrees(a)))
    lathe('side', (34, 78, Z), (1, 0, 0), [(0, 14), (5, 14), (5, 11.6), (15, 11.6), (17, 10)], 'gunmetal', 28, .6)
    for k in range(16): a = k * math.pi / 8; box('kn', (46.5, 78 + 11.8 * math.cos(a), Z + 11.8 * math.sin(a)), (8, 1.9, 1.7), 'dark', .4, 1, rot=(math.degrees(a), 0, 0))
    new('lens', [(-33.4, SIGHT_Y, Z - 27), (33.4, SIGHT_Y, Z - 27), (33.4, SIGHT_Y, Z + 27), (-33.4, SIGHT_Y, Z + 27)], [(0, 1, 2, 3)], 'black', 'lens')
    # ---- moving parts ----
    box('bolt', (10, 84, 24), (22, 92, 21), 'steel', 1.8, 2, 'bolt'); box('boltcut', (21.4, 66, 27), (1.4, 34, 9), 'dark', .5, 1, 'bolt')
    for y in (104, 111, 118): box('boltrib', (21.2, y, 24), (1.6, 3.4, 17), 'dark', .5, 1, 'bolt')
    box('hslide', (-24, 128, 26), (8, 44, 11), 'steel', 1.2, 2, 'handle'); cyl('harm', (-26, 138, 26), (-46, 141, 27), 5.4, 'steel', 18, .8, 2, 'handle')
    lathe('hbar', (-49, 122, 27), (0, 1, 0), [(0, 6), (2, 8.4), (8, 8.4), (9, 7.2), (14, 7.2), (15, 8.4), (24, 8.4), (25, 7.2), (30, 7.2), (31, 8.4), (37, 8.4), (39, 6)], 'dark', 22, .5, 1, 'handle')
    prism('trig', [(22, -52), (12, -52), (10, -64), (4, -77), (8, -80), (15, -68), (22, -62)], -4.8, 4.8, 'steel', 1.4, 2, 'trigger')
    M = lambda z, w, d, y=0: [(x, yy + y, z) for x, yy in rrect(w, d, 5, 3, 0, MAG_Y)]
    mg = loft('mag', [M(-26, 17, 40), M(-96, 17, 40), M(-146, 17, 40.6, 3), M(-166, 17, 41, 5)], 'gunmetal', 0, part='mag')
    cut(mg, *[prism('w', [(84, -102), (128, -102), (131, -148), (90, -148)], a, b_, 'dark', 0, part=None) for a, b_ in ((-40, -12.6), (12.6, 40))]); bevel(mg, 1.6, 2)
    loft('magbase', [M(-160, 20.4, 44, 5), M(-178, 20.4, 44, 6.4)], 'paint', 2.4, 3, 'mag')
    for y in (76, 90, 104, 118, 132): box('mbrib', (0, y + 6, -178), (30, 6, 3), 'dark', 1, 1, 'mag')
    for s in (-1, 1): box('mspine', (s * 17, 72, -124), (3, 7, 74), 'dark', 1, 2, 'mag'); box('mspine', (s * 17, 139, -124), (3, 7, 74), 'dark', 1, 2, 'mag')
    for i, z in enumerate((-110, -124.5, -139)):
        for s in (-1, 1): cyl('rnd', (s * 9.6, 74 + i * 1.6, z), (s * 9.6, 118 + i * 1.6, z), 6.6, 'brass', 14, .5, 1, 'mag'); lathe('tip', (s * 9.6, 118 + i * 1.6, z), (0, 1, 0), [(0, 5), (8, 4.4), (17, 1.4)], 'steel', 12, 0, part='mag')
    for x, z in ((-5, -21), (5, -27)): lathe('top', (x, 68, z), (0, 1, 0), [(0, 7), (44, 7), (49, 5), (57, 5), (68, 1.2)], 'brass', 14, .3, 1, 'mag')
    # ---- markings: draught marks along the hull, like a ship's bow ----
    L = Sheet(-390, 850, -240, 170, True); R = Sheet(-390, 850, -240, 170)
    for s in (L, R):
        s.text(58, -23, 'LONGSHORE', 12.5); s.text(60, -39, '9', 15); s.text(80, -37, 'CAL 12.6 x 61', 4.6); s.text(80, -44.5, 'SER 0907-WR', 4.6)
        s.text(-50, 32.5, 'HEAVY LIFT', 6.4, s.PNT); s.text(-46, -28, 'SAFE   1', 4.6, s.PNT); s.text(-300, 6, 'LOW WATER SALVAGE', 5, s.PNT); s.text(-104, -20.5, 'WREN', 8, s.PNT)
        for i in range(9): y = 236 + i * 26; s.text(y + 3, -25.3, str(i + 1), 4.6, s.PNT); s.line([(y, -22.5), (y, -27.5)], .8, s.PNT)
        s.text(408, 37, 'KEEP CLEAR', 4.6, s.PNT); s.poly([(396, 33), (403, 33), (399.5, 40)], s.PNT)
        s.circ(147, -42, 6, 1, s.ENG); s.line([(143, -42), (151, -42)], 1, s.ENG); s.line([(147, -46), (147, -38)], 1, s.ENG)
        s.text(50, SIGHT_Z + 2, '2.5 x 60', 6.4, s.PNT); s.text(94, -170, '9 RD', 9, s.PNT)
    for i in range(9): L.line([(-10 + i * 3.4, -14), (-9 + i * 3.4, -23)] if i % 5 != 4 else [(-26 + i * 3.4, -16), (-10 + i * 3.4, -21)], .6, L.ENG)
    return {'L': L.save('ls_L'), 'R': R.save('ls_R')}


ANCHORS = dict(sight=(0, SIGHT_Y, SIGHT_Z), muzzle=(0, 838, BZ), eject=(26, 84, 25), screen=(0, -85, 58), mag=(0, MAG_Y, -84), handle=(-49, 141, 27), trigger=(0, 12, -54))
