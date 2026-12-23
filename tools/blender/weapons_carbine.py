# KV-40 Marrow: 30 round carbine. Bronze ribbed heat core ("marrow") under open polymer shells, low readout dash at the rear, hooded optic.
from weapons_lib import *

SIGHT_Z = 117.0   # optic axis above bore
SIGHT_Y = 62.0    # lens plane


def both(f):  # build a side detail on -x and mirror it
    r = f(); mirror_x(r) if not isinstance(r, list) else [mirror_x(o) for o in r]; return r


def build():
    # ---- upper receiver: chamfered slab, waisted, falling away to the stock ----
    up = [sec(-150, octa(24, -16, 34, 12, 6)), sec(-118, octa(29, -18, 46, 14, 6)), sec(-60, octa(31, -18, 54, 15, 6)), sec(150, octa(31, -18, 54, 15, 6)), sec(176, octa(34, -22, 54, 15, 8)), sec(232, octa(34, -22, 54, 15, 8))]
    r = loft('upper', up, 'gunmetal', 0)
    slot = prism('s', [(52, 20), (150, 20), (156, 26), (156, 32), (52, 32)], -50, -21, 'dark', 0, part=None)      # charging handle track (left)
    port = prism('s', [(30, 14), (104, 14), (104, 36), (38, 36), (30, 30)], 17, 50, 'dark', 0, part=None)           # ejection port (right)
    n1 = prism('s', [(-104, 22), (-70, 22), (-62, 30), (-104, 30)], -50, -26, 'dark', 0, part=None)
    cut(r, slot, port, n1); bevel(r, 1.5, 2)
    box('portliner', (12, 67, 25), (8, 76, 24), 'dark', .5); box('slotliner', (-19.5, 104, 26), (3, 106, 14), 'dark', .4)
    # deep relief lines across the top flats
    for y in (-96, -84, -72): both(lambda: box('rib', (-22.6, y, 45.4), (5, 6, 15), 'dark', .8, 2, rot=(0, 45, 0)))
    # raised spine plate behind the readout, with a lifting eye and vents
    loft('spine', [sec(-146, octa(9, 26, 38, 3, 1)), sec(-116, octa(12, 36, 51, 4, 1)), sec(-74, octa(13, 44, 58, 4, 1))], 'polymer', 1.2, 2)
    for y in (-108, -99, -90): box('sv', (0, y, 52.5 + (y + 108) * .17), (13, 3.4, 3), 'black', .5, 1, rot=(9, 0, 0))
    screw((0, -132, 44.3), (0, -.35, 1), 3.2)
    # ---- lower receiver ----
    low = [(-122, -12), (232, -12), (232, -30), (140, -34), (134, -76), (128, -84), (54, -84), (46, -76), (42, -52), (-8, -52), (-22, -60), (-58, -58), (-74, -40), (-122, -30)]
    l = prism('lower', low, -25, 25, 'polymer', 0); well = box('w', (0, 91, -60), (34, 62, 80), 'dark', 0, part=None); cut(l, well); bevel(l, 2.2, 2)
    # magwell collar: flared, layered, open
    ringprism_z('collar', rrect(29.5, 43, 7, 3, 0, 91), rrect(18, 32, 3, 3, 0, 91), -88, -66, 'gunmetal', 1.6)
    for y in (66, 78, 90, 102, 114): both(lambda: box('colrib', (-30, y, -77), (3, 6, 13), 'dark', .9, 2))
    # ---- layered side armour, both sides ----
    def side():
        o = []
        o.append(prism('cheek', [(-112, -14), (20, -14), (38, 4), (146, 4), (166, -14), (166, -28), (30, -28), (12, -46), (-52, -46), (-70, -34), (-112, -26)], -24, -33.5, 'polymer2', 1.5, 2, taper=2))
        o.append(prism('cheek2', [(-40, -20), (8, -20), (22, -8), (36, -8), (36, -21), (24, -24), (6, -40), (-34, -40)], -33, -37, 'polymer', 1.1, 2, taper=1.5))
        o.append(prism('spine', [(-52, 34), (26, 34), (38, 40), (160, 40), (170, 34), (170, 30.5), (160, 36), (40, 36), (28, 30), (-52, 30)], -30, -34, 'dark', .8, 2, taper=.4))
        o.append(prism('fwdplate', [(172, 34), (226, 34), (226, -2), (206, -16), (172, -16)], -33, -37.5, 'gunmetal', 1.4, 2, taper=2))
        o.append(prism('fwdslot', [(180, 26), (218, 26), (218, 20), (186, 20)], -37, -38.6, 'dark', .5, 1, taper=.4))
        o.append(prism('rearplate', [(-112, 14), (-60, 14), (-48, 4), (-48, -8), (-112, -8)], -27.5, -33, 'gunmetal', 1.4, 2, taper=2))
        for y, z in ((-104, -20), (-62, -40), (150, -21), (178, 28), (220, -2), (178, -10), (-106, 8), (-56, 0)): o.append(screw((-33 if y < 170 else -37, y, z), (-1, 0, 0), 3.1))
        for y in (-94, -86, -78, -70): o.append(prism('vent', [(y, 9), (y + 3.4, 9), (y + 7, -4), (y + 3.6, -4)], -32, -34.2, 'black', .3, 1))
        return o
    both(side)
    # left controls: selector, mag catch, bolt release; right: assist knob
    lathe('sel', (-36, -28, -30), (-1, 0, 0), [(0, 7), (3.5, 7), (4.5, 6)], 'steel', 20, .4); box('sellev', (-41, -20, -27.5), (3.5, 22, 5.5), 'steel', 1.2, 2, rot=(12, 0, 0))
    prism('rel', [(40, -18), (58, -18), (62, -26), (58, -34), (40, -34), (36, -26)], -33, -38, 'steel', 1, 2, taper=1.4)
    for z in (-22, -26, -30): box('relrib', (-38.2, 49, z), (1.6, 14, 1.8), 'dark', .4, 1)
    both(lambda: lathe('magbtn', (-29, 34, -44), (-1, 0, 0), [(0, 6), (6, 6), (7, 5)], 'steel', 20, .5))
    cyl('assist', (30, -8, 26), (42, -20, 26), 7, 'gunmetal', 20, 1)
    # ---- trigger guard, pistol grip ----
    sidering('guard', [(46, -50), (46, -78), (38, -88), (-4, -88), (-16, -78), (-18, -50)], [(41, -50), (41, -76), (35, -83), (-2, -83), (-11, -75), (-13, -50)], -8, 8, 'gunmetal', 1.6, 2)
    g = []
    for t, w, d, off in ((0, 16.5, 27, 0), (.12, 17.5, 25, -1), (.3, 18.5, 24.5, 1.5), (.5, 18, 24, .5), (.7, 18.5, 24.5, 1), (.88, 19, 25.5, 0), (1, 19.5, 26.5, -1)):
        z = -50 - t * 112; cy = -36 - t * 40 + off; g.append([(x, y + cy, z - (y / d) * 4) for x, y in rrect(w, d, 11, 4)])
    loft('grip', g, 'stipple', 1.5, 2, ang=40)
    loft('gripcap', [[(x, y - 77, -160 - (y / 26) * 4) for x, y in rrect(20.5, 27.5, 11, 4)], [(x, y - 80, -171 - (y / 26) * 4) for x, y in rrect(19.5, 26, 10, 4)]], 'polymer2', 1.6, 2, ang=40)
    prism('beaver', [(-52, -42), (-88, -40), (-98, -46), (-92, -53), (-74, -60), (-56, -76)], -13, 13, 'polymer', 3, 3)
    for z, y in ((-78, -20.8), (-100, -28), (-122, -36)): box('fgroove', (0, y + 3.5, z), (30, 4, 3), 'polymer2', 1, 2, rot=(-18, 0, 0))
    # ---- stock: buffer tube, strut frame, cheek riser, pad ----
    cyl('buffer', (0, -148, 6), (0, -330, 6), 17, 'gunmetal', 28, 1.2)
    for y in range(-190, -166, 8): lathe('nut', (0, y, 6), (0, 1, 0), [(0, 20.5), (5, 20.5)], 'dark', 28, .8)
    st = prism('stock', [(-206, 34), (-338, 40), (-346, 34), (-346, -92), (-326, -96), (-306, -84), (-250, -24), (-206, -14)], -21, 21, 'polymer', 0); cut(st, prism('s', [(-262, -20), (-322, -20), (-322, -74), (-310, -72)], -40, 40, 'dark', 0, part=None)); bevel(st, 3, 2)
    prism('cheekrest', [(-212, 30), (-216, 40), (-330, 46), (-338, 40), (-338, 26)], -24, 24, 'rubber', 3, 3); prism('pad', [(-346, 42), (-360, 38), (-366, -30), (-360, -98), (-346, -94)], -22, 22, 'rubber', 3, 3)
    both(lambda: [prism('stplate', [(-226, 20), (-330, 24), (-330, -8), (-262, -8), (-226, 4)], -20, -24.5, 'polymer2', 1.3, 2, taper=2), screw((-24, -318, 14), (-1, 0, 0), 3.4), screw((-24, -240, 12), (-1, 0, 0), 3.4)])
    # ---- the marrow: ribbed bronze core seen through the fore-end windows ----
    prof = [(0, 17)]; y = 6
    while y < 232: prof += [(y, 17), (y + 1.2, 24.5), (y + 4.2, 24.5), (y + 5.4, 17)]; y += 9
    lathe('core', (0, 236, 6), (0, 1, 0), prof + [(236, 17)], 'bronze', 28, 0)
    # fore-end shells: top bridge, lower grip, four slanted struts per side
    top = [sec(232, octa(33, 28, 54, 15, 3)), sec(400, octa(33, 28, 54, 15, 3)), sec(462, octa(29, 28, 48, 13, 3))]; loft('fetop', top, 'gunmetal', 1.6, 2)
    bot = [sec(232, octa(34, -44, -10, 4, 15)), sec(262, octa(35, -48, -10, 4, 17)), sec(420, octa(35, -48, -10, 4, 17)), sec(462, octa(29, -38, -10, 4, 14))]; b = loft('febot', bot, 'polymer', 0)
    cut(b, *[box('g', (0, y, -53), (90, 6, 14), 'dark', 0, part=None) for y in range(276, 420, 16)]); bevel(b, 1.7, 2)
    both(lambda: [prism('strut', [(y, -14), (y + 13, -14), (y + 27, 33), (y + 14, 33)], -26, -35.5, 'polymer2', 1.4, 2, taper=1.2) for y in (232, 283, 334, 385)])
    both(lambda: [prism('ferail', [(240, -12), (440, -12), (452, -20), (440, -26), (252, -26), (240, -20)], -33, -38, 'polymer2', 1.4, 2, taper=2)] + [screw((-37, y, -19), (-1, 0, 0), 3) for y in (254, 432)] + [box('grip_rib', (-38, y, -19), (2.4, 7, 9), 'rubber', .8, 2) for y in range(276, 420, 13)])
    # nose collar, gas block, barrel, brake
    loft('nose', [sec(458, octa(31, -34, 46, 14, 14)), sec(468, octa(34, -40, 52, 16, 16)), sec(484, octa(34, -40, 52, 16, 16)), sec(494, octa(27, -30, 42, 13, 13))], 'gunmetal', 1.6, 2)
    both(lambda: [box('nosecut', (-34, 476, 6), (3, 9, 26), 'dark', 1, 2), screw((-24, 476, 45), (-.7, 0, .7), 3)])
    cyl('barrel', (0, 490, 6), (0, 560, 6), 12.5, 'dark', 28, .8); lathe('bnut', (0, 500, 6), (0, 1, 0), [(0, 16), (12, 16)], 'steel', 8, 1)
    br = loft('brake', [sec(548, octa(16, -11, 23, 6)), sec(556, octa(20, -16, 28, 8)), sec(630, octa(20, -16, 28, 8)), sec(638, octa(17, -13, 25, 7))], 'gunmetal', 0)
    cut(br, *[prism('p', [(y, -6), (y + 9, -6), (y + 17, 18), (y + 8, 18)], -50, 50, 'dark', 0, part=None) for y in (562, 582, 602)], *[box('t', (0, y, 28), (16, 7, 12), 'dark', 0, part=None) for y in (578, 600)], cyl('bo', (0, 540, 6), (0, 660, 6), 7.5, 'dark', 20, 0, part=None)); bevel(br, 1.2, 2)
    # ---- top rail, folded irons ----
    rail(118, 226, 54, 'gunmetal'); rail(236, 456, 53, 'gunmetal', w=9)
    box('iron', (0, 440, 64), (18, 22, 8), 'dark', 1.4)
    # ---- readout dash: low hooded slab across the rear of the receiver, tilted at the player ----
    dash = prism('dash', [(-70, 48), (-66, 70), (-46, 80), (-6, 79), (6, 72), (6, 48)], -26, 26, 'polymer', 0)
    cut(dash, box('win', (0, -76.5, 63.5), (42, 26, 21), 'dark', 0, part=None, rot=(-22, 0, 0))); bevel(dash, .9, 1)
    box('scrback', (0, -64.5, 63), (46, 3, 24), 'black', .3, 1, rot=(-22, 0, 0))
    scr = box('scr', (0, -66.4, 63.4), (39, .6, 18.7), 'black', 0, part='screen', rot=(-22, 0, 0))
    prism('hood', [(-71, 76), (-46, 84), (-12, 83), (-8, 78), (-45, 79), (-68, 72)], -26.5, 26.5, 'gunmetal', 1.2, 2)
    for x in (-19, 19): screw((x, -30, 83.2), (0, 0, 1), 2.8)
    for y in (-36, -28, -20): box('dvent', (0, y, 83.6), (22, 3.4, 1.6), 'black', .5, 1)
    prism('batt', [(-58, 50), (-54, 70), (-42, 76), (-4, 75), (0, 69), (0, 50)], 24, 30, 'polymer2', 1.8, 2, taper=2); prism('dcheek', [(-60, 50), (-56, 68), (-44, 75), (-14, 74), (-8, 68), (-8, 50)], -24, -30, 'polymer2', 1.4, 2, taper=2)
    for z in (54, 61, 68): lathe('btn', (-29.5, -30, z), (-1, 0, 0), [(0, 2.6), (2, 2.6), (2.6, 2)], 'rubber', 14, 0)
    # ---- hooded optic ----
    rail(14, 112, 54, 'gunmetal')
    box('mount', (0, 64, 68), (34, 78, 10), 'gunmetal', 1.6); prism('clamp', [(34, 58), (94, 58), (94, 72), (84, 76), (44, 76), (34, 72)], -15, -22, 'dark', 1.4, 2, taper=1.5)
    for y in (46, 82): lathe('clampnut', (-21, y, 66), (-1, 0, 0), [(0, 6), (5, 6), (6.5, 4.5)], 'steel', 6, .6)
    prism('neck', [(34, 70), (94, 70), (88, 93), (38, 93)], -17, 17, 'gunmetal', 1.6)
    Z = SIGHT_Z
    O = lambda w, h, c: octa(w, Z - h, Z + h, c)
    ringprism('hoodA', O(30.6, 25.6, 9), O(28.4, 23.4, 7.6), 40, 84, 'gunmetal', 1.4, 2); ringprism('hoodB', O(32.4, 27.4, 10), O(28.8, 23.8, 7.8), 34, 46, 'polymer', 1.6, 2)
    ringprism('hoodC', O(32, 27, 10), O(28.6, 23.6, 7.8), 78, 90, 'polymer', 1.6, 2); ringprism('hoodD', O(31.6, 26.6, 10), O(29, 24, 8), 52, 56, 'dark', .8, 2); ringprism('hoodE', O(31.6, 26.6, 10), O(29, 24, 8), 68, 72, 'dark', .8, 2)
    lathe('turret', (0, 61, Z + 24), (0, 0, 1), [(0, 11), (6, 11), (6, 9), (13, 9), (14, 8)], 'gunmetal', 24, .5)
    for k in range(12): a = k * math.pi / 6; box('kn', (9.2 * math.cos(a), 61 + 9.2 * math.sin(a), Z + 34), (1.6, 1.6, 6), 'dark', .3, 1, rot=(0, 0, math.degrees(a)))
    lathe('side', (30, 61, Z), (1, 0, 0), [(0, 10), (5, 10), (5, 8.5), (12, 8.5), (13, 7.5)], 'gunmetal', 24, .5); lathe('led', (-30, 41, Z + 6), (-1, 0, 0), [(0, 3), (2.4, 3), (3, 2.4)], 'steel', 14)
    new('lens', [(-28.6, SIGHT_Y, Z - 23.6), (28.6, SIGHT_Y, Z - 23.6), (28.6, SIGHT_Y, Z + 23.6), (-28.6, SIGHT_Y, Z + 23.6)], [(0, 1, 2, 3)], 'black', 'lens')
    # ---- moving parts ----
    box('bolt', (9, 68, 25), (22, 74, 19), 'steel', 1.6, 2, 'bolt'); box('boltcut', (20.6, 52, 27), (1.4, 26, 8), 'dark', .5, 1, 'bolt')
    for y in (84, 90, 96): box('boltrib', (20.4, y, 25), (1.6, 3, 15), 'dark', .5, 1, 'bolt')
    box('hslide', (-23, 130, 26), (8, 38, 10), 'steel', 1, 2, 'handle'); cyl('hknob', (-26, 138, 26), (-54, 142, 27), 6.4, 'steel', 20, 1.6, 2, 'handle')
    lathe('hgrip', (-34, 139.1, 26.3), (-28, 4, 1), [(0, 7.6), (3, 7.6), (3.6, 6.8), (5.4, 6.8), (6, 7.6), (9, 7.6), (9.6, 6.8), (11.4, 6.8), (12, 7.6), (17, 7.6)], 'dark', 20, .5, 1, 'handle')
    prism('trig', [(22, -50), (12, -50), (10, -62), (4, -74), (8, -77), (15, -66), (22, -60)], -4.5, 4.5, 'steel', 1.4, 2, 'trigger')
    # magazine: slightly swept, ribbed, witness window with stacked rounds
    M = lambda y0, y1, z, w, sl=0: [(x, y, z - (y - 91) * sl) for x, y in rrect(w, (y1 - y0) / 2, 4, 2, 0, (y0 + y1) / 2)]
    mg = loft('mag', [M(62, 120, -26, 15.5), M(62, 120, -92, 15.5), M(65, 124, -140, 15.5, .08), M(71, 132, -186, 15.5, .16), M(79, 142, -226, 15.5, .22)], 'polymer', 0, part='mag')
    cut(mg, *[prism('w', [(100, -104), (110, -104), (118, -196), (108, -196)], a, b, 'dark', 0, part=None) for a, b in ((-40, -12.5), (12.5, 40))]); bevel(mg, 1.4, 2)
    loft('magbase', [M(74, 147, -220, 18.5, .22), M(77, 151, -236, 18.5, .22)], 'polymer2', 2, 2, 'mag')
    for z in (-116, -132, -148, -164, -180, -196): 
        y = 77 + (-z - 100) * .17
        for s in (-1, 1): box('mrib', (s * 15.6, y + 6, z), (2.4, 24, 6), 'polymer2', .9, 2, 'mag', rot=(8, 0, 0))
    for i in range(10):
        z = -108 - i * 9; y = 108 + i * .85; cyl('rnd', (-11.6, y - 16, z), (-11.6, y + 8, z), 3.6, 'brass', 10, .4, 1, 'mag'); cyl('rnd', (11.6, y - 16, z), (11.6, y + 8, z), 3.6, 'brass', 10, .4, 1, 'mag')
    for x, z in ((-4, -22), (4, -26)): lathe('top', (x, 64, z), (0, 1, 0), [(0, 5), (34, 5), (38, 3.6), (44, 3.6), (52, 1)], 'brass', 12, .3, 1, 'mag')
    # ---- markings ----
    L = Sheet(-370, 650, -240, 130, True); R = Sheet(-370, 650, -240, 130)
    for s in (L, R):
        s.text(-44, 11, 'KV-40', 13); s.text(84, 12.5, 'MARROW', 8.5) if s is R else s.text(74, 9.5, 'MARROW', 8.5)
        s.text(66, 45, 'CAL 7.1 x 40   SER 0419-WR', 3.4); s.text(186, 6, 'HOT', 7, s.PNT); s.text(-222, 12, 'WREN', 9, s.PNT)
        s.poly([(196, -12), (203, -12), (199.5, -6)], s.PNT); s.text(-300, -4, 'LOW WATER SALVAGE', 4, s.PNT)
        s.circ(24, -14, 5.2, .9, s.ENG); s.line([(20.8, -16), (24, -11), (27.2, -16)], .9, s.ENG)
        for y in (150, 206): s.line([(y, 50), (y, 42)], .7, s.ENG)
        s.text(-24, -30, 'SAFE  1  30', 4.2, s.PNT); s.text(84, -100, '30', 9, s.PNT)
    for i in range(7): L.line([(-6 + i * 3.4, -5), (-5 + i * 3.4, 3)] if i % 5 != 4 else [(-22 + i * 3.4, -3), (-6 + i * 3.4, 1.5)], .55, L.ENG)  # tally scratches
    return {'L': L.save('kv_L'), 'R': R.save('kv_R')}


def ringprism_z(name, outer, inner, z0, z1, mat, bev=1, seg=2, part='body'):
    f = lambda z, P: [(x, y, z) for x, y in P]; return loft(name, [f(z0, outer), f(z1, outer), f(z1, inner), f(z0, inner)], mat, bev, seg, part, closed=True)


# Named frames in gun millimetres, consumed by the grasp solver and by src/weapons.
ANCHORS = dict(sight=(0, SIGHT_Y, SIGHT_Z), muzzle=(0, 640, 6), eject=(24, 66, 26), screen=(0, -66.8, 63.4), mag=(0, 91, -84), handle=(-46, 141, 27), trigger=(0, 12, -52))
