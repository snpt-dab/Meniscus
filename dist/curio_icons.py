# Draws Curios' own icons as thin outline drawings and writes them as textures:
#   python dist/curio_icons.py [name ...]      (run from the addon folder; no name: all)
# Asked for by the player, of a mockup's outline icons: "they look better than
# the ones in the addon already", then "Redraw what you can, please."
# Each is drawn on a 24 x 24 grid (x right, y down) as strokes 2.2 wide with round
# ends and joins, in the way of an SVG path ("M5 12l5 5L20 7"), and written to
# Media/curio/micro_<name>.tga: white, the shape in the alpha channel, 64 x 64,
# the same file names as the addon's own icons in Media/, so that Arena.lua
# only chooses the folder (AR.OUTLINE, AR.Pic). The rest of the addon keeps
# its icons. The shapes are drawn for this addon; none is copied from a set.
import math, os, re, struct, sys

GRID, SIZE, W = 24.0, 64, 2.2
NUM = re.compile(r'[MmLlHhVvCcSsQqAaZz]|[-+]?(?:\d+\.\d*|\.\d+|\d+)')


def arc_pts(x0, y0, rx, ry, phi, large, sweep, x1, y1):
    # An SVG arc from (x0, y0) to (x1, y1), as points (the end included).
    if rx == 0 or ry == 0 or (x0 == x1 and y0 == y1):
        return [(x1, y1)]
    ph = math.radians(phi)
    c, s = math.cos(ph), math.sin(ph)
    dx, dy = (x0 - x1) / 2, (y0 - y1) / 2
    xp, yp = c * dx + s * dy, -s * dx + c * dy
    rx, ry = abs(rx), abs(ry)
    lam = xp * xp / (rx * rx) + yp * yp / (ry * ry)
    if lam > 1:
        k = math.sqrt(lam)
        rx, ry = rx * k, ry * k
    num = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp
    den = rx * rx * yp * yp + ry * ry * xp * xp
    co = math.sqrt(max(0.0, num / den)) * (1 if large != sweep else -1)
    cxp, cyp = co * rx * yp / ry, -co * ry * xp / rx
    cx, cy = c * cxp - s * cyp + (x0 + x1) / 2, s * cxp + c * cyp + (y0 + y1) / 2
    a0 = math.atan2((yp - cyp) / ry, (xp - cxp) / rx)
    a1 = math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx)
    da = a1 - a0
    if sweep and da < 0: da += 2 * math.pi
    if not sweep and da > 0: da -= 2 * math.pi
    n = max(2, int(abs(da) / math.radians(9)) + 1)
    out = []
    for i in range(1, n + 1):
        a = a0 + da * i / n
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        out.append((c * ex - s * ey + cx, s * ex + c * ey + cy))
    out[-1] = (x1, y1)
    return out


def flatten(d):
    # An SVG path as a list of polylines.
    t = NUM.findall(d)
    i, cmd = 0, None
    x = y = sx = sy = 0.0
    lx = ly = None           # the last control point, for S
    lines, cur = [], []
    def num():
        nonlocal i
        v = float(t[i]); i += 1
        return v
    while i < len(t):
        if t[i].isalpha():
            cmd = t[i]; i += 1
        rel = cmd.islower()
        c = cmd.upper()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if c == 'M':
            x, y = num() + ox, num() + oy
            sx, sy = x, y
            if len(cur) > 1: lines.append(cur)
            cur = [(x, y)]
            cmd = 'l' if rel else 'L'
            lx = None
        elif c == 'L':
            x, y = num() + ox, num() + oy
            cur.append((x, y)); lx = None
        elif c == 'H':
            x = num() + ox
            cur.append((x, y)); lx = None
        elif c == 'V':
            y = num() + oy
            cur.append((x, y)); lx = None
        elif c in 'CS':
            if c == 'C':
                x1, y1 = num() + ox, num() + oy
            else:
                x1, y1 = (2 * x - lx, 2 * y - ly) if lx is not None else (x, y)
            x2, y2, x3, y3 = num() + ox, num() + oy, num() + ox, num() + oy
            for k in range(1, 15):
                u = k / 14.0
                v = 1 - u
                cur.append((v ** 3 * x + 3 * v * v * u * x1 + 3 * v * u * u * x2 + u ** 3 * x3,
                            v ** 3 * y + 3 * v * v * u * y1 + 3 * v * u * u * y2 + u ** 3 * y3))
            lx, ly, x, y = x2, y2, x3, y3
        elif c == 'Q':
            x1, y1, x2, y2 = num() + ox, num() + oy, num() + ox, num() + oy
            for k in range(1, 13):
                u = k / 12.0
                v = 1 - u
                cur.append((v * v * x + 2 * v * u * x1 + u * u * x2, v * v * y + 2 * v * u * y1 + u * u * y2))
            x, y = x2, y2; lx = None
        elif c == 'A':
            rx, ry, phi, large, sweep = num(), num(), num(), num(), num()
            x1, y1 = num() + ox, num() + oy
            cur += arc_pts(x, y, rx, ry, phi, large != 0, sweep != 0, x1, y1)
            x, y = x1, y1; lx = None
        elif c == 'Z':
            cur.append((sx, sy)); x, y = sx, sy; lx = None
            if i < len(t) and not t[i].isalpha():
                raise ValueError('numbers after z in ' + d)
        else:
            raise ValueError(cmd)
    if len(cur) > 1: lines.append(cur)
    elif len(cur) == 1: lines.append([cur[0], cur[0]])
    return lines


# Pieces. A drawing is a list of: a path (a string), ('d', x, y, r) a filled
# dot, ('w', width, path) a path of another width, ('t', k, dx, dy, [pieces])
# pieces made k times as large about the grid's middle and moved.
def C(cx, cy, r):
    return 'M%g %ga%g %g 0 1 0 %g 0a%g %g 0 1 0 %g 0z' % (cx - r, cy, r, r, 2 * r, r, r, -2 * r)

def R(x, y, w, h, r=2):
    return ('M%g %gh%ga%g %g 0 0 1 %g %gv%ga%g %g 0 0 1 %g %gh%ga%g %g 0 0 1 %g %gv%ga%g %g 0 0 1 %g %gz'
            % (x + r, y, w - 2 * r, r, r, r, r, h - 2 * r, r, r, -r, r, -(w - 2 * r), r, r, -r, -r, -(h - 2 * r), r, r, r, -r))

def D(x, y, r=1.15):
    return ('d', x, y, r)

def P(pts, close=False):
    return 'M' + 'L'.join('%.3f %.3f' % p for p in pts) + ('z' if close else '')

def star(cx, cy, ro, ri, n=5, turn=-90.0):
    pts = []
    for i in range(2 * n):
        a = math.radians(turn + i * 180.0 / n)
        r = ro if i % 2 == 0 else ri
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return P(pts, True)

def spark(cx, cy, r, k=0.2):
    # A four-pointed spark: hollow sides.
    q = r * k
    return ('M%g %gQ%g %g %g %gQ%g %g %g %gQ%g %g %g %gQ%g %g %g %gz'
            % (cx, cy - r, cx + q, cy - q, cx + r, cy, cx + q, cy + q, cx, cy + r, cx - q, cy + q, cx - r, cy, cx - q, cy - q, cx, cy - r))

def rays(cx, cy, r0, r1, n, turn=0.0):
    out = []
    for i in range(n):
        a = math.radians(turn + i * 360.0 / n)
        out.append(P([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))]))
    return out

def ringed(pieces, k=0.58):
    # The same emblem small inside a ring: a school's lasting kind beside its plain one.
    return [C(12, 12, 9.4), ('t', k, 0, 0, pieces)]


def icons():
    I = {}
    SH = 'M12 3l8 3v5.5c0 4.7-3.2 8.2-8 9.5-4.8-1.3-8-4.8-8-9.5V6z'
    HEART = 'M12 20.5l-7.3-7.4a4.7 4.7 0 0 1 6.6-6.7l.7.7.7-.7a4.7 4.7 0 0 1 6.6 6.7z'
    DROP = 'M12 3.5c3.7 4.6 6 7.7 6 10.7a6 6 0 0 1-12 0c0-3 2.3-6.1 6-10.7z'
    SWORD = ['M20.5 3.5l-6 1-8.2 8.2 5 5 8.2-8.2z', 'M4.5 11l8.5 8.5', 'M7.3 16.7L3.5 20.5']
    WAND = ['M4 20L14.5 9.5', 'M18 2.5v6', 'M15 5.5h6', D(10, 5, 1.0), D(20, 13, 1.0)]
    BOW = ['M7 3.5c9 2 10.500 15 .5 17', 'M7 3.5l.5 17', 'M3 12h15.5', 'M15.5 9l3.200 3-3.200 3']
    FLAME = ['M12 3c.5 3.5 5.5 5.5 5.5 11a5.5 5.5 0 0 1-11 0c0-2.3 1-4 2.3-5.2.2 1.7.9 2.7 2.2 3.2-.9-3.3-.3-6.300 1-9z']
    FLAKE = rays(12, 12, 0, 9, 6, 90)
    for i in range(6):
        a = math.radians(90 + i * 60)
        bx, by = 12 + 5.6 * math.cos(a), 12 + 5.6 * math.sin(a)
        for s in (-1, 1):
            b = a + s * math.radians(50)
            FLAKE.append(P([(bx, by), (bx + 2.9 * math.cos(b), by + 2.9 * math.sin(b))]))
    MOON = ['M12 3.2a8.8 8.8 0 1 0 8.8 8.8 6.800 6.800 0 0 1-8.8-8.8z']
    LEAF = ['M5 19.5c-.5-9 4.5-15 14.5-15 .5 9-4.5 15-14.5 15z', 'M5 19.5l8.5-8.5']
    HEX6 = [star(12, 12, 9.6, 5.5, 6)]
    # the controls
    I['play'] = ['M7 4.5v15l12.5-7.5z']
    I['pause'] = [R(6, 5, 4, 14, 1), R(14, 5, 4, 14, 1)]
    I['step'] = ['M5 5v14l10.5-7z', 'M19 5v14']
    I['pointer'] = ['M7.9 20.300L3.5 3.5l16.800 4.400-6.200 3 5.600 5.600-3.200 3.200-5.600-5.600z']
    I['journal'] = [R(5, 3, 14, 18, 2), 'M9 3v18', 'M12.5 8h3', 'M12.5 12h3']
    I['right'] = ['M5 12h14', 'M13 6l6 6-6 6']
    I['up'] = ['M12 19V5', 'M6 11l6-6 6 6']
    I['down'] = ['M12 5v14', 'M6 13l6 6 6-6']
    I['check'] = ['M5 12.5l4.5 4.5L19 7.5']
    I['clear'] = ['M6.5 6.5l11 11', 'M17.5 6.5l-11 11']
    I['help'] = [C(12, 12, 9), 'M9.6 9.3a2.5 2.5 0 1 1 3.600 2.600c-.8.5-1.200 1.100-1.200 2', D(12, 16.8)]
    I['eye'] = ['M2.5 12C5 7.3 8.2 5 12 5s7 2.300 9.5 7c-2.5 4.700-5.700 7-9.5 7s-7-2.300-9.5-7z', C(12, 12, 2.6)]
    I['chat'] = ['M5 4.5h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-7l-4.500 4v-4H5a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2z']
    I['collection'] = [R(8, 3, 12, 15, 2), 'M4.5 7.5v11.5a2 2 0 0 0 2 2h8.5']
    I['focus'] = [C(12, 12, 6.5), 'M12 2.5v4', 'M12 17.5v4', 'M2.5 12h4', 'M17.5 12h4', D(12, 12)]
    # (a wait of some rounds: an arrow coming round)
    I['hearth'] = ['M19.5 12a7.5 7.5 0 1 1-2.700-5.770', 'M19.800 3.800v4.700h-4.700']
    I['flight'] = ['M20.5 3.5c-7.5 0-12.5 4-12.5 10.5V16h2c6.500 0 10.500-5 10.500-12.500z', 'M3.5 20.5L15 9']
    I['legacy'] = ['M7 4h10l4 5.5L12 20.5 3 9.5z', 'M3 9.5h18', 'M9.5 4L8 9.5l4 11 4-11L14.5 4']
    I['achievement'] = [C(12, 9, 5.5), 'M8.7 13.6L7 21l5-2.600 5 2.600-1.700-7.400']
    I['star'] = [star(12, 12.6, 9.6, 4.3, 5)]
    I['bound'] = [R(5, 11, 14, 9.5, 2), 'M8 11V7.5a4 4 0 0 1 8 0V11', D(12, 15.7)]
    I['skull'] = ['M12 3a8 8 0 0 0-5 14.300V20.5h10v-3.200A8 8 0 0 0 12 3z', C(9, 12, 1.5), C(15, 12, 1.5), 'M10.3 20.5v-2.200', 'M13.7 20.5v-2.200']
    I['group'] = [C(9, 8, 3.2), 'M3 20.5v-1.500a4.5 4.5 0 0 1 4.500-4.500h3a4.5 4.5 0 0 1 4.500 4.500v1.500', 'M16 4.900a3.2 3.2 0 0 1 0 6.200', 'M21 20.5v-1.500a4.5 4.5 0 0 0-3.400-4.300']
    I['character'] = [C(12, 7.5, 3.7), 'M5 20.5v-1.500a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v1.500']
    I['talent'] = [C(12, 12, 9), 'M12 8v8', 'M8 12h8']
    I['spell'] = [spark(10, 13.5, 7.5), 'M18.5 2.5v5', 'M16 5h5']
    I['buff'] = ['M6.5 12l5.500-5.500 5.500 5.500', 'M6.5 18l5.500-5.500 5.500 5.500']
    I['revive'] = [HEART, 'M12 9.300v5', 'M9.5 11.800h5']
    # the five stats
    # (a barbell: a bent arm in thin outline came out as a blob)
    I['stat_str'] = ['M9.500 12h5', R(5.5, 6, 4, 12, 1.5), R(14.5, 6, 4, 12, 1.5), 'M2.500 9.500v5', 'M21.500 9.500v5']
    I['stat_agi'] = ['M13 3L5 13.5h6.500L10.500 21 19 10.500h-6.500z']
    I['stat_sta'] = [HEART]
    I['stat_int'] = ['M9 16.500v-1.200a6 6 0 1 1 6 0v1.200z', 'M10 20.500h4']
    I['stat_spi'] = [spark(12, 12, 9.5)]
    # what a card does
    I['stat_melee'] = SWORD
    I['wpn_sword'] = SWORD
    I['stat_ap'] = ['M4 4l11.500 11.500', 'M20 4L8.500 15.500', 'M13 18l5-5', 'M11 18l-5-5', 'M15.500 15.500L20 20', 'M8.500 15.500L4 20']
    I['stat_ranged'] = BOW
    I['wpn_bow'] = BOW
    I['class_hunter'] = BOW
    I['stat_spell'] = WAND
    I['wpn_wand'] = WAND
    I['stat_heal'] = ['M9.5 4h5v5.500H20v5h-5.500V20h-5v-5.500H4v-5h5.500z']
    I['stat_guard'] = [SH, 'M8.700 11.800l2.300 2.300 4.300-4.300']
    I['stat_defense'] = [SH]
    I['stat_resist'] = [SH, 'M12 3v18']
    I['role_healer'] = [DROP, 'M12 10.800v5', 'M9.5 13.300h5']
    # the schools: a school's plain emblem, and the same in a ring
    I['stat_fire_dmg'] = FLAME
    I['stat_fire'] = ringed(FLAME)
    I['stat_frost_dmg'] = FLAKE
    I['stat_frost'] = ringed(FLAKE)
    I['stat_holy_dmg'] = [C(12, 12, 4)] + rays(12, 12, 7, 9.5, 8)
    I['stat_shadow_dmg'] = MOON
    I['stat_shadow'] = ringed(MOON)
    I['stat_nature_dmg'] = LEAF
    I['stat_nature'] = ringed(LEAF)
    I['stat_arcane_dmg'] = HEX6
    I['stat_arcane'] = ringed(HEX6)
    I['school_fang'] = ['M7 4h10c0 7.500-3 13-8 16.500 1.200-5.500.2-11-2-16.500z']
    # (an eye with lashes under it: the evil eye)
    I['school_hex'] = ['M2.500 10.500C5 6 8.200 4 12 4s7 2 9.500 6.500c-2.500 4.500-5.700 6.500-9.500 6.500s-7-2-9.500-6.500z', C(12, 10.5, 2.4), 'M12 19.500v1.500', 'M6.500 18l-.8 1.500', 'M17.500 18l.8 1.500']
    I['school_iron'] = ['M7 7h13.500c0 2.500-2 4-4.500 4h-1.500v3.500l2.500 2v2.500H7.500v-2.500l2.500-2V11C7 11 4.500 9.500 3.500 7z']
    I['school_storm'] = ['M7.5 15.500a4 4 0 0 1-.3-8 5.500 5.500 0 0 1 10.500 1.400 3.400 3.400 0 0 1 .3 6.600', 'M12.500 12l-2.500 4h4l-2.500 4.500']
    I['school_venom'] = [DROP, 'M9.500 14.500a2.500 2.500 0 0 0 2.500 2.500']
    # afflictions
    I['dispel_poison'] = ['M9 3.500h6', 'M10 3.500v5.500L5.200 17.500a2 2 0 0 0 1.800 3h10a2 2 0 0 0 1.800-3L14 9V3.500', 'M8 14.500h8']
    I['dispel_disease'] = [C(12, 7.7, 3.7), C(7.6, 15.3, 3.7), C(16.4, 15.3, 3.7)]
    I['dispel_curse'] = ['M5.500 20.500V10.500a6.500 6.500 0 0 1 13 0v10l-2.200-2-2.100 2-2.200-2-2.200 2-2.100-2z', D(9.7, 10.5), D(14.3, 10.5)]
    I['dispel_magic'] = [C(12, 12, 9), 'M5.700 5.700l12.600 12.600']
    # weapons
    I['wpn_dagger'] = ['M18.500 5.500l-5 .8-4.700 4.700 4.200 4.200 4.700-4.700z', 'M6.500 9.500l8 8', 'M9 15l-4.500 4.500']
    I['wpn_axe'] = ['M5 20.500L15.500 6', 'M12.300 5c2.700-2 6.500-1.500 8.700 1.200l-5.500 6.800c-2.300-1.800-3.700-4.500-3.200-8z']
    I['wpn_mace'] = ['M4.500 19.500l6.700-6.700', C(14.5, 9.5, 4.3), 'M14.500 2.500v2', 'M21.500 9.500h-2', 'M19.500 4.500l-1.400 1.400', 'M19.500 14.500l-1.400-1.400', 'M9.500 4.500l1.400 1.400']
    I['wpn_crossbow'] = ['M12 4.500v16', 'M3.500 9.500c3-5.500 14-5.500 17 0', 'M3.500 9.500L12 15l8.500-5.500']
    I['wpn_gun'] = ['M3 8h16.500v3.500H11l-2 2.500v5H5.500v-5.500L3 11z', 'M19.500 8l1.500-1.500']
    I['wpn_thrown'] = ['M4.500 19.500l8-8', 'M12.500 11.500l1.500-6 4.500 4.500z', 'M4.500 19.500v-4', 'M4.500 19.500h4']
    I['wpn_staff'] = ['M4.500 20.500L14.300 9.700', C(16.8, 6.8, 3.6)]
    I['wpn_polearm'] = ['M3.500 20.500L14 10', 'M14 10l1-6 5 5z', 'M11 9.500l3.500 3.500']
    I['wpn_fist'] = ['M7 11V8.500a2 2 0 0 1 4 0V8a2 2 0 0 1 4 0v.5a2 2 0 0 1 4 0V14a6.500 6.500 0 0 1-6.500 6.500h-1A6.500 6.500 0 0 1 5 14v-1a2 2 0 0 1 2-2h3.500']
    # an ability's own emblem
    I['armor_leather'] = ['M8.500 3.500L12 5.500l3.500-2 5 3.500-2.500 4-1.500-1v10.500h-9V10l-1.500 1-2.500-4z', 'M12 9.500v5']
    I['armor_mail'] = [R(3, 8, 11, 8, 4), R(10, 8, 11, 8, 4)]
    I['armor_plate'] = ['M5 20.500v-8a7 7 0 0 1 14 0v8h-4.500v-6h-5v6z', 'M12 5.500v4.500']
    I['class_druid'] = ['M12 11.500c-3 0-5.500 2.700-5.500 5.300 0 1.700 1.300 2.700 2.800 2.700 1 0 1.700-.5 2.700-.5s1.700.5 2.700.5c1.500 0 2.800-1 2.800-2.700 0-2.600-2.500-5.300-5.500-5.300z', C(5.3, 10.2, 1.6), C(9.4, 5.6, 1.6), C(14.6, 5.6, 1.6), C(18.7, 10.2, 1.6)]
    I['class_mage'] = rays(12, 12, 0, 9.3, 6, 30)
    I['class_paladin'] = [R(5.5, 4, 13, 6.5, 1.5), 'M12 10.500v10']
    I['class_priest'] = ['M12 3.500v17', 'M7 8.500h10']
    I['class_rogue'] = ['M3.500 9c3-1.500 5.500-1.500 8.500 0 3-1.500 5.500-1.500 8.500 0 0 4.500-2 7-4.500 7-2 0-3-1.500-4-3-1 1.500-2 3-4 3-2.500 0-4.500-2.500-4.500-7z', D(8, 12, 1.0), D(16, 12, 1.0)]
    I['class_shaman'] = ['M2.500 19l6-9.500 3.500 5 2.500-3.500 7 8z']
    I['class_warlock'] = [C(12, 14.5, 6), 'M7.700 10.300C5.500 8.500 5 6 5.500 3.500c1.500 1.500 3 2.500 5 3', 'M16.300 10.300c2.200-1.800 2.700-4.300 2.200-6.800-1.500 1.500-3 2.500-5 3', D(9.8, 14, 1.0), D(14.2, 14, 1.0)]
    I['class_warrior'] = ['M6 3.500v17', 'M6 4.500h12.500l-3 4 3 4H6']
    I['food'] = ['M12 7.500c-2-1.500-6.500-1-6.500 4 0 4.500 3 9 6.500 8 3.500 1 6.500-3.500 6.500-8 0-5-4.500-5.500-6.500-4z', 'M12 7.500c0-2 1-3.500 3-4']
    I['leader'] = ['M4.500 18L3 7.500l5.200 4L12 5l3.800 6.500 5.200-4L19.500 18z']
    I['potion'] = ['M10 3.500h4', 'M10.500 3.500v4.200a7 7 0 1 0 3 0V3.500', 'M5.500 14.500h13']
    I['prof_aid'] = ['M4 11h16a8 8 0 0 1-16 0z', 'M13.500 11l5-7.500']
    I['prof_herb'] = ['M12 20.500v-9', 'M12 11.500c0-4-2.500-6.500-7-6.500 0 4 2.500 6.500 7 6.500z', 'M12 14.500c0-3 2-5 6.500-5 0 3.500-2.500 5-6.500 5z']
    I['prof_hide'] = ['M5.500 4c2 1.500 4.500 1.500 6.500 0 2 1.500 4.500 1.500 6.500 0-1.500 2.700-1.500 5.300 0 8-1.500 2.700-1.500 5.300 0 8-2-1.500-4.500-1.500-6.500 0-2-1.500-4.500-1.500-6.500 0 1.500-2.700 1.500-5.300 0-8-1.500-2.700-1.500-5.300 0-8z']
    I['skin'] = ['M6 4.500c2.500 4 3 9 1.500 15', 'M11.500 4.500c2.500 4 3 9 1.500 15', 'M17 4.500c2.500 4 3 9 1.500 15']
    return I


def shapes(pieces, k=1.0, dx=0.0, dy=0.0):
    # Every stroke as (segments, half width), every dot as (x, y, r).
    segs, dots = [], []
    def tr(p):
        return ((p[0] - 12) * k + 12 + dx, (p[1] - 12) * k + 12 + dy)
    for it in pieces:
        if isinstance(it, str):
            it = ('w', W, it)
        if it[0] == 'd':
            x, y = tr((it[1], it[2]))
            dots.append((x, y, it[3] * (k if k < 1 else 1)))
        elif it[0] == 'w':
            for line in flatten(it[2]):
                pts = [tr(p) for p in line]
                for i in range(len(pts) - 1):
                    segs.append((pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], it[1] / 2))
        elif it[0] == 't':
            s2, d2 = shapes(it[4], k * it[1], dx + it[2], dy + it[3])
            segs += s2; dots += d2
    return segs, dots


def render(pieces):
    segs, dots = shapes(pieces)
    k = SIZE / GRID
    out = bytearray()
    for py in range(SIZE):
        gy = (py + 0.5) / k
        for px in range(SIZE):
            gx = (px + 0.5) / k
            best = 99.0
            for ax, ay, bx, by, hw in segs:
                vx, vy = bx - ax, by - ay
                wx, wy = gx - ax, gy - ay
                L = vx * vx + vy * vy
                u = 0.0 if L == 0 else max(0.0, min(1.0, (wx * vx + wy * vy) / L))
                ex, ey = wx - u * vx, wy - u * vy
                dd = math.sqrt(ex * ex + ey * ey) - hw
                if dd < best: best = dd
            for x, y, r in dots:
                dd = math.hypot(gx - x, gy - y) - r
                if dd < best: best = dd
            a = max(0.0, min(1.0, 0.5 - best * k))
            out += bytes([255, 255, 255, int(round(a * 255))])
    return bytes(out)


def main():
    want = sys.argv[1:]
    folder = os.path.join('Media', 'curio')
    os.makedirs(folder, exist_ok=True)
    header = bytes([0, 0, 2]) + bytes(9) + struct.pack('<HHBB', SIZE, SIZE, 32, 40)
    n = 0
    for name, pieces in sorted(icons().items()):
        if want and name not in want: continue
        open(os.path.join(folder, 'micro_%s.tga' % name), 'wb').write(header + render(pieces))
        n += 1
    print(n, 'written to', folder)


if __name__ == '__main__':
    main()
