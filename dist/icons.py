# Draws the micro menu icons as vector shapes and writes them as textures:
#   python dist/icons.py        (run from the addon folder)
# Each icon is described on a 24 x 24 grid (x right, y down) with strokes that
# have round ends and joins, rings, dots and rounded boxes. They are
# rasterized from exact distances to the shapes, so every edge is smoothly
# anti-aliased, into Media/micro_<name>.tga: white, with the shape in the
# alpha channel (the format the game's SetTexture + SetVertexColor want, as
# Media/rounded.tga). New texture files need a full game restart to be seen.
import math, os, struct

GRID = 24.0
SIZE = 64          # texture is SIZE x SIZE pixels (32 looked soft drawn large on a dense screen)
STROKE = 2.3       # default stroke width, in grid units


def seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    L = vx * vx + vy * vy
    t = 0.0 if L == 0 else max(0.0, min(1.0, (wx * vx + wy * vy) / L))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def arc_points(cx, cy, r, a0, a1, n=20):
    # Angles in degrees, 0 = right, 90 = up (screen y is down).
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + r * math.cos(a), cy - r * math.sin(a)))
    return pts


class Icon:
    def __init__(self):
        self.shapes = []   # each: function(px, py) -> signed distance (grid units, <0 inside)
        self.cuts = []     # the same, for what is cut OUT of the shapes (minus)

    def minus(self, other):
        # Cuts another icon's shapes out of this one (a vein out of a solid
        # leaf, a disc out of a disc for a crescent).
        self.cuts += other.shapes
        return self

    def line(self, pts, w=STROKE, close=False):
        pts = list(pts)
        if close:
            pts.append(pts[0])
        def d(px, py, pts=pts, w=w):
            return min(seg_dist(px, py, *pts[i], *pts[i + 1]) for i in range(len(pts) - 1)) - w / 2
        self.shapes.append(d)
        return self

    def ring(self, cx, cy, r, w=STROKE):
        self.shapes.append(lambda px, py: abs(math.hypot(px - cx, py - cy) - r) - w / 2)
        return self

    def dot(self, cx, cy, r):
        self.shapes.append(lambda px, py: math.hypot(px - cx, py - cy) - r)
        return self

    def box(self, x0, y0, x1, y1, rad=2.0, w=STROKE, fill=False):
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - rad, (y1 - y0) / 2 - rad
        def d(px, py):
            qx, qy = abs(px - cx) - hx, abs(py - cy) - hy
            sd = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - rad
            return sd if fill else abs(sd) - w / 2
        self.shapes.append(d)
        return self

    def poly(self, pts):
        # A filled polygon (for silhouettes, which read better than line
        # art at very small sizes).
        pts = list(pts)
        n = len(pts)
        def d(px, py):
            inside = False
            best = 1e9
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                best = min(best, seg_dist(px, py, ax, ay, bx, by))
                if (ay > py) != (by > py) and px < (bx - ax) * (py - ay) / (by - ay) + ax:
                    inside = not inside
            return -best if inside else best
        self.shapes.append(d)
        return self

    def arc(self, cx, cy, r, a0, a1, w=STROKE):
        return self.line(arc_points(cx, cy, r, a0, a1), w)

    def render(self):
        k = SIZE / GRID
        out = bytearray()
        for y in range(SIZE):
            for x in range(SIZE):
                # 3 x 3 sub-samples of the exact coverage.
                a = 0.0
                for sy in (-1 / 3, 0, 1 / 3):
                    for sx in (-1 / 3, 0, 1 / 3):
                        gx, gy = (x + 0.5 + sx) / k, (y + 0.5 + sy) / k
                        dist = min(s(gx, gy) for s in self.shapes)
                        if self.cuts:
                            dist = max(dist, -min(c(gx, gy) for c in self.cuts))
                        dist *= k   # in pixels
                        a += max(0.0, min(1.0, 0.5 - dist))
                out += bytes([255, 255, 255, int(round(a / 9 * 255))])
        return bytes(out)


def icons():
    # Every icon is drawn inside the same 16 x 16 "live area" in the middle of
    # the 24 x 24 grid (4..20 on both axes) and with the same stroke, so they
    # read as one set: equal weight, equal apparent size, equal gaps between
    # neighbours. The 4-unit margin all round is the breathing room.
    I = {}
    # head and shoulders
    I['character'] = Icon().ring(12, 8.2, 3.2).arc(12, 21.5, 7.0, 25, 155)
    # a smith's hammer: a handle, and a square steel head set across it
    # with a flat face at one end and a wedge (the peen) at the other. (The
    # head was a round-ended bar, and it read as a croquet mallet.)
    def _hm(a, b, hx=14.2, hy=9.8, k=0.7071):   # a along the handle, b across it
        return (hx + (a + b) * k, hy + (b - a) * k)
    I['profession'] = (Icon().line([_hm(-11.6, 0), _hm(0, 0)], w=2.6)
                       .poly([_hm(-2.7, 5.0), _hm(2.7, 5.0), _hm(2.7, -2.4), _hm(1.0, -6.4), _hm(-0.6, -6.4), _hm(-2.7, -2.4)]))
    # open book
    I['spell'] = Icon().box(4.5, 6.5, 19.5, 17.5, rad=2).line([(12, 6.5), (12, 17.5)])
    # three linked points (same stroke as everything else)
    I['talent'] = (Icon().dot(12, 6.5, 2.7).dot(6.2, 17.3, 2.7).dot(17.8, 17.3, 2.7)
                   .line([(12, 6.5), (6.2, 17.3), (17.8, 17.3)], close=True))
    # diamond
    I['achievement'] = Icon().line([(12, 4.8), (19.2, 12), (12, 19.2), (4.8, 12)], close=True)
    # shield
    I['legacy'] = Icon().line([(6, 5.2), (18, 5.2), (18, 12), (12, 19), (6, 12)], close=True)
    # exclamation mark
    I['quest'] = Icon().line([(12, 5.2), (12, 14)], w=2.8).dot(12, 18.6, 1.7)
    # flag on a pole
    I['guild'] = Icon().line([(8, 4.8), (8, 19.4)]).line([(8, 5.8), (17.4, 5.8), (17.4, 12), (8, 12)])
    # two heads over a line
    I['group'] = Icon().ring(8.2, 9.6, 2.9).ring(15.8, 9.6, 2.9).line([(5.2, 18), (18.8, 18)])
    # four tiles
    I['collection'] = (Icon().box(5, 5, 11, 11, 1.5, fill=True).box(13, 5, 19, 11, 1.5, fill=True)
                       .box(5, 13, 11, 19, 1.5, fill=True).box(13, 13, 19, 19, 1.5, fill=True))
    # compass
    I['journal'] = Icon().ring(12, 12, 7.0).line([(9.6, 14.4), (14.4, 9.6)], w=3.0)
    # bag with a handle
    I['store'] = Icon().box(6, 10, 18, 19.4, rad=2).arc(12, 10, 3.4, 0, 180)
    # three bars
    I['mainmenu'] = Icon().line([(6, 7.4), (18, 7.4)]).line([(6, 12), (18, 12)]).line([(6, 16.6), (18, 16.6)])
    # question mark: a hook, a stem, a dot
    hook = arc_points(12, 9, 3.8, 180, -45, 24) + [(12, 14.6)]
    I['help'] = Icon().line(hook, w=2.5).dot(12, 18.8, 1.7)
    # ── marks used outside the micro menu (heavier: drawn at 10-12 px) ──
    # up arrow: "better than what you wear"
    I['up'] = Icon().line([(5.5, 12.5), (12, 6), (18.5, 12.5)], w=3.6).line([(12, 7), (12, 19)], w=3.6)
    # chevrons: one more / one less of a pinned recipe (drawn at 10-12 px)
    I['chev_up'] = Icon().line([(4.5, 15.8), (12, 8.3), (19.5, 15.8)], w=3.6)
    I['chev_down'] = Icon().line([(4.5, 8.2), (12, 15.7), (19.5, 8.2)], w=3.6)
    # the same arrow to the right: "from this value to that one" (the Curios report)
    I['right'] = Icon().line([(11.5, 5.5), (18, 12), (11.5, 18.5)], w=3.6).line([(5, 12), (17, 12)], w=3.6)
    # (Curios, the fight's controls: run it, hold it, one turn)
    I['play'] = Icon().line([(7.5, 5), (18.5, 12), (7.5, 19)], w=3.4, close=True)
    I['pause'] = Icon().line([(8, 5.5), (8, 18.5)], w=3.8).line([(16, 5.5), (16, 18.5)], w=3.8)
    I['step'] = Icon().line([(5.5, 5.5), (14, 12), (5.5, 18.5)], w=3.2, close=True).line([(18.5, 5.5), (18.5, 18.5)], w=3.4)
    # as far as it goes for now: the same arrow, up against a ceiling
    I['cap'] = (Icon().line([(5, 4.6), (19, 4.6)], w=3.0)
                .line([(6.2, 15.2), (12, 9.4), (17.8, 15.2)], w=3.4).line([(12, 10.4), (12, 20)], w=3.4))
    # wrench: gear needs repair
    I['repair'] = Icon().arc(8.6, 8.6, 4.0, 180, 450, w=3.0).line([(11.4, 11.4), (18.6, 18.6)], w=3.4)
    # envelope: mail waiting
    I['mail'] = Icon().box(4.2, 6.6, 19.8, 17.4, rad=2).line([(5.2, 8.2), (12, 13.2), (18.8, 8.2)], w=2.0)
    # speech bubble: a whisper you haven't answered
    I['chat'] = Icon().box(4.2, 5, 19.8, 15.6, rad=3.2).line([(8.4, 15.6), (8.4, 19.6), (12.6, 15.6)], w=2.0)
    # arrowhead (points up; turned in game): the way to your corpse
    I['pointer'] = Icon().line([(12, 4.6), (18.2, 18.6), (12, 15.2), (5.8, 18.6)], w=2.6, close=True)
    # star burst: a self-buff has dropped
    I['buff'] = Icon().line([(12, 4.4), (14.2, 9.8), (19.6, 12), (14.2, 14.2), (12, 19.6), (9.8, 14.2), (4.4, 12), (9.8, 9.8)], w=2.2, close=True)
    # drumstick: pet food
    I['food'] = Icon().dot(9.6, 9.6, 4.6).line([(12.6, 12.6), (18.2, 18.2)], w=2.6).dot(18.6, 18.6, 1.8)
    # a foaming mug: food and drink
    I['mug'] = (Icon().box(5.6, 8.6, 14.6, 19.6, rad=1.6, w=2.0)
                .arc(14.8, 13.8, 3.5, -78, 78, w=2.0)
                .dot(7.3, 7.4, 2.0).dot(10.1, 6.4, 2.2).dot(12.9, 7.4, 2.0))
    # the hearthstone's swirl: a spiral wound from the middle outward
    # (clockwise, the tail ending low on the left, as the stone's rune does)
    I['hearth'] = Icon().line([(12.2 + (1.7 + 6.6 * t) * math.cos(math.radians(745 - 520 * t)),
                                11.8 - (1.7 + 6.6 * t) * math.sin(math.radians(745 - 520 * t)))
                               for t in [i / 60.0 for i in range(61)]], w=3.1)
    # ── who someone is: class, faction, race (player tooltips) ──
    # One plain emblem each, in the set's stroke: what the class is known
    # by, a banner shape for the faction, a sign for the race.
    import math as _m
    def rays(ic, cx, cy, r0, r1, n, w, turn=0.0):
        for i in range(n):
            a = turn + 2 * _m.pi * i / n
            ic.line([(cx + r0 * _m.cos(a), cy + r0 * _m.sin(a)), (cx + r1 * _m.cos(a), cy + r1 * _m.sin(a))], w=w)
        return ic
    # warrior: a sword
    I['class_warrior'] = Icon().line([(8.8, 15.2), (18.6, 5.4)], w=2.6).line([(6.2, 12.2), (11.8, 17.8)], w=2.4).dot(5.6, 18.4, 1.8)
    # paladin: a war hammer
    I['class_paladin'] = Icon().line([(12, 10.5), (12, 20)], w=2.6).box(6.2, 4.4, 17.8, 10.6, rad=1.6, fill=True)
    # hunter: a drawn bow
    I['class_hunter'] = (Icon().arc(5.6, 12, 8.8, -52, 52, w=2.3).line([(11, 5.1), (11, 18.9)], w=1.7)
                         .line([(5, 12), (19.6, 12)], w=2.0).line([(16.6, 9.2), (19.6, 12), (16.6, 14.8)], w=2.0))
    # rogue: a dagger, point down
    I['class_rogue'] = Icon().poly([(12, 20.4), (9.3, 10.2), (14.7, 10.2)]).line([(7.6, 9.6), (16.4, 9.6)], w=2.4).line([(12, 9), (12, 4.6)], w=2.6)
    # priest: a cross
    I['class_priest'] = Icon().line([(12, 4.6), (12, 19.8)], w=2.8).line([(7.2, 9.6), (16.8, 9.6)], w=2.8)
    # shaman: a bolt of lightning
    I['class_shaman'] = Icon().poly([(14, 3.8), (7, 13.2), (11.4, 13.2), (9.8, 20.4), (17.2, 10.4), (12.8, 10.4)])
    # mage: a six-pointed spark
    I['class_mage'] = rays(Icon().dot(12, 12, 1.9), 12, 12, 2.6, 8.0, 6, 2.2, turn=_m.pi / 2)
    # warlock: a flame
    I['class_warlock'] = Icon().line([(12, 3.8), (16.4, 10.6), (17.2, 15), (14.6, 19.2), (9.4, 19.2), (6.8, 15), (8.2, 10.4), (10.6, 12.8)], w=2.2, close=True)
    # druid: a paw print
    I['class_druid'] = Icon().dot(12, 15.4, 3.8).dot(6.6, 11.2, 1.9).dot(10, 7.2, 1.9).dot(14, 7.2, 1.9).dot(17.4, 11.2, 1.9)
    # monk, death knight, demon hunter, evoker (should the client have them): a plain ring
    I['class_other'] = Icon().ring(12, 12, 6.2)
    # Alliance: a shield.  Horde: a swallow-tailed banner.
    I['faction_alliance'] = Icon().line([(6, 5.2), (18, 5.2), (18, 12.4), (12, 20), (6, 12.4)], w=2.3, close=True)
    I['faction_horde'] = Icon().line([(7, 4.6), (17, 4.6), (17, 19.6), (12, 14.8), (7, 19.6)], w=2.3, close=True)
    # races
    # human: a lion's head, face on (Stormwind's lion): a mane of tufts, eyes, nose
    _mane = []
    for _i in range(18):
        _a = _m.pi / 2 + _m.pi * _i / 9
        _r = 9.6 if _i % 2 == 0 else 7.0
        _mane.append((12 + _r * _m.cos(_a), 12.4 - _r * _m.sin(_a)))
    I['race_human'] = (Icon().line(_mane, w=2.1, close=True).dot(9.3, 11.0, 1.3).dot(14.7, 11.0, 1.3)
                       .poly([(10.2, 13.4), (13.8, 13.4), (12, 15.8)]).line([(12, 15.8), (12, 17.4)], w=1.6))
    I['race_dwarf'] = Icon().poly([(4.2, 8.6), (19.8, 8.6), (19.8, 11.8), (15.2, 12.6), (14.4, 15.6), (17.4, 15.6),
                                  (17.4, 19.6), (6.6, 19.6), (6.6, 15.6), (9.6, 15.6), (8.8, 12.6), (4.2, 11.4)])       # an anvil
    I['race_nightelf'] = (Icon().poly(arc_points(11, 12, 8, 40, 320, 28) + arc_points(15.5, 12, 5.39, 287.6, 72.4, 24))   # a crescent moon, filled, with a star
                          .dot(16.4, 11.6, 1.5))
    I['race_gnome'] = rays(Icon().ring(12, 12, 3.8, w=2.2), 12, 12, 6.0, 8.2, 6, 3.0)                                                      # a cog
    I['race_orc'] = (Icon().line([(12, 4.4), (12, 20)], w=2.4)                                                                             # a two-bladed axe
                     .poly([(12, 6.2), (5.8, 4.6), (6.8, 9.4), (5.8, 13.8), (12, 12.2)])
                     .poly([(12, 6.2), (18.2, 4.6), (17.2, 9.4), (18.2, 13.8), (12, 12.2)]))
    I['race_scourge'] = Icon().ring(12, 10.4, 5.4, w=2.2).box(9, 13.4, 15, 19, rad=1.2, w=2.0).dot(10, 10.6, 1.25).dot(14, 10.6, 1.25)     # a skull
    I['race_tauren'] = Icon().arc(12, 6.4, 7.2, 180, 360, w=2.6).ring(12, 17.6, 2.0, w=1.9)                                               # horns and a nose ring
    I['race_troll'] = (Icon().line([(6.2, 4.8), (17.8, 4.8), (12, 17.4)], w=2.2, close=True)                                # a tusked mask
                       .line([(8.8, 8.6), (11, 9.8)], w=1.9).line([(15.2, 8.6), (13, 9.8)], w=1.9)
                       .line([(8.2, 14.6), (6.4, 19.8)], w=2.0).line([(15.8, 14.6), (17.6, 19.8)], w=2.0))
    I['race_bloodelf'] = (Icon().line([(4.2, 10.4), (8.6, 6.4), (12, 11.2), (15.4, 6.4), (19.8, 10.4)], w=2.3)             # a phoenix
                          .dot(12, 7.6, 1.5).line([(12, 11.2), (12, 16.4)], w=2.3)
                          .line([(12, 16.4), (8.8, 20.2)], w=1.8).line([(12, 16.4), (12, 20.6)], w=1.8).line([(12, 16.4), (15.2, 20.2)], w=1.8))
    I['race_draenei'] = Icon().line([(12, 3.8), (18, 10.6), (12, 20.2), (6, 10.6)], w=2.2, close=True).line([(6, 10.6), (18, 10.6)], w=1.7)  # a crystal
    # sky elf (Forever's own): a wing
    I['race_skyelf'] = (Icon().line([(4.4, 15.6), (8.2, 9.2), (13.4, 6.2), (19.8, 5.6)], w=2.2)
                        .line([(19.8, 5.6), (17.6, 10.2), (12.8, 11.6)], w=2.0)
                        .line([(16.2, 10.6), (14.2, 14.4), (9.6, 15.2)], w=2.0)
                        .line([(12.6, 14.8), (10.4, 18.2), (4.4, 15.6)], w=2.0))
    I['race_other'] = Icon().ring(12, 9, 3.6).arc(12, 22, 7.0, 25, 155)                                                                     # head and shoulders

    # ── what kind of affliction (debuff icons): magic, curse, disease, poison ──
    I['dispel_magic'] = Icon().line([(12, 4.4), (14.2, 9.8), (19.6, 12), (14.2, 14.2), (12, 19.6), (9.8, 14.2), (4.4, 12), (9.8, 9.8)], w=2.4, close=True)   # a spark
    I['dispel_curse'] = Icon().arc(13.2, 12, 6.6, 60, 300, w=2.8).dot(15.4, 12, 1.9)                                                                           # a waning moon and its star
    I['dispel_disease'] = Icon().ring(12, 7.6, 3.0, w=2.2).ring(7.6, 15.4, 3.0, w=2.2).ring(16.4, 15.4, 3.0, w=2.2)                                             # a cluster
    I['dispel_poison'] = Icon().line([(12, 3.8), (16.6, 11.2), (17.4, 14.6), (15.6, 18.2), (12, 19.8), (8.4, 18.2), (6.6, 14.6), (7.4, 11.2)], w=2.4, close=True)  # a drop
    # the healer's sign in a group: a plus
    I['role_healer'] = Icon().line([(12, 5), (12, 19)], w=3.4).line([(5, 12), (19, 12)], w=3.4)
    # the group's leader (0.1.799): a crown of our own, solid (it is drawn
    # as small as ten pixels in a party member's bubble, where line art
    # goes to mush): three points with a ball on each, over a band.
    crown = [(5.2, 15.6), (4.0, 8.4), (8.6, 11.6), (12, 5.6), (15.4, 11.6), (20.0, 8.4), (18.8, 15.6)]
    I['leader'] = (Icon().poly(crown).line(crown, w=1.4, close=True)
                   .dot(4.0, 7.6, 1.5).dot(12, 4.8, 1.6).dot(20.0, 7.6, 1.5)
                   .line([(5.6, 19.0), (18.4, 19.0)], w=2.2))
    # ── character stats page ──
    # strength: a flexed arm, in outline: the fist curled in at the top, the bicep's swell at the right
    def fit(pts, k=0.86):
        return [(12 + (x - 12) * k, 12 + (y - 12) * k) for x, y in pts]
    I['stat_str'] = (Icon()
        .line(fit([(12.4, 13.0), (13.5, 11.2), (15.5, 10.2), (17.6, 10.1), (19.8, 11.0), (21.4, 12.8), (22, 15),
                   (21.2, 17.8), (19, 20), (16, 21.5), (13, 22), (8.5, 21.6), (4.8, 20.6), (2.6, 19.5), (2.0, 18.2),
                   (2.2, 13), (3.2, 8), (5.2, 4.4), (7.6, 2.6), (10, 2), (12, 2.8), (13, 5), (12.4, 6.4), (11, 7),
                   (9.6, 6.7), (9, 6)]), w=1.9)
        .line(fit([(15, 14), (13, 12.9), (10.5, 13.2), (8.5, 14.4), (7.4, 16)]), w=1.7)
        .line(fit([(9.96, 6.8), (9.0, 8.5), (9.2, 11.5), (8.7, 13.5), (8, 15)]), w=1.7))
    # agility: a bolt
    I['stat_agi'] = Icon().line([(13.4, 4.6), (7.4, 13.2), (11.8, 13.2), (10.6, 19.4), (16.6, 10.8), (12.2, 10.8)], w=2.1, close=True)
    # stamina: a heart
    heart = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        hx = 16 * math.sin(t) ** 3
        hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        heart.append((12 + hx * 0.44, 11.4 - hy * 0.44))
    I['stat_sta'] = Icon().line(heart, w=2.2, close=True)
    # intellect: a lit bulb
    I['stat_int'] = Icon().ring(12, 10, 5.2).line([(9.8, 17.4), (14.2, 17.4)], w=2.2).line([(10.6, 20), (13.4, 20)], w=2.0)
    # spirit: a four-point spark
    I['stat_spi'] = Icon().line([(12, 4.4), (14.2, 9.8), (19.6, 12), (14.2, 14.2), (12, 19.6), (9.8, 14.2), (4.4, 12), (9.8, 9.8)], w=2.2, close=True)
    # fire: a flame
    I['stat_fire'] = Icon().line([(12, 4.4), (15.6, 9), (17.2, 13.6), (15.8, 17.4), (12, 19.4), (8.2, 17.4), (6.8, 13.6), (8.8, 10.2), (10.6, 12.2)], w=2.2, close=True)
    # nature: a leaf with its vein
    I['stat_nature'] = (Icon().line([(5.4, 18.6), (5.8, 11.2), (10.8, 6), (18.6, 5.4), (18, 13.2), (12.8, 18.2)], w=2.2, close=True)
                        .line([(5.4, 18.6), (13.4, 10.6)], w=2.0))
    # frost: a six-armed flake
    flake = Icon()
    for ang in (90, 30, 150):
        a = math.radians(ang)
        dx, dy = 7.4 * math.cos(a), 7.4 * math.sin(a)
        flake.line([(12 - dx, 12 + dy), (12 + dx, 12 - dy)], w=2.1)
    I['stat_frost'] = flake.dot(12, 12, 1.6)
    # shadow: a crescent moon
    I['stat_shadow'] = Icon().arc(11.4, 12, 7.2, 62, 298, w=2.3).arc(16.2, 12, 6.2, 118, 242, w=2.3)
    # arcane: a five-point star
    star = []
    for i in range(10):
        a = math.radians(90 + i * 36)
        r = 7.8 if i % 2 == 0 else 3.4
        star.append((12 + r * math.cos(a), 12.6 - r * math.sin(a)))
    I['stat_arcane'] = Icon().line(star, w=2.0, close=True)
    # ── a school's spell DAMAGE (0.1.796): the school's own emblem, SOLID.
    # Its resistance is the same emblem in OUTLINE (hollow, as the armor
    # shield is): one rule for every school, and no second picture to learn.
    flame = [(12, 4.4), (15.6, 9), (17.2, 13.6), (15.8, 17.4), (12, 19.4), (8.2, 17.4), (6.8, 13.6), (8.8, 10.2), (10.6, 12.2)]
    I['stat_fire_dmg'] = Icon().poly(flame).line(flame, w=2.2, close=True)
    leaf = [(5.4, 18.6), (5.8, 11.2), (10.8, 6), (18.6, 5.4), (18, 13.2), (12.8, 18.2)]
    # (no vein: with one cut out, the solid leaf and the outlined one looked
    # alike at the tooltip's 14 pixels. Seen on a rendered sheet.)
    I['stat_nature_dmg'] = Icon().poly(leaf).line(leaf, w=2.2, close=True)
    # (a flake has nothing to fill: a solid six-sided crystal, the arms' tips
    # out of its corners. A small core looked like the outlined flake.)
    core = Icon()
    for ang in (90, 30, 150):
        a = math.radians(ang)
        dx, dy = 8.2 * math.cos(a), 8.2 * math.sin(a)
        core.line([(12 - dx, 12 + dy), (12 + dx, 12 - dy)], w=2.3)
    I['stat_frost_dmg'] = core.poly([(12 + 6.3 * math.cos(math.radians(a)), 12 - 6.3 * math.sin(math.radians(a)))
                                     for a in (30, 90, 150, 210, 270, 330)])
    I['stat_shadow_dmg'] = Icon().dot(11.4, 12, 8.35).minus(Icon().dot(16.2, 12, 5.05))
    I['stat_arcane_dmg'] = Icon().poly(star).line(star, w=2.0, close=True)
    # (holy has no resistance, so no outline: a sun)
    sun = Icon().dot(12, 12, 4.1)
    for k in range(8):
        ca, sa = math.cos(math.radians(k * 45)), math.sin(math.radians(k * 45))
        sun.line([(12 + ca * 6.6, 12 + sa * 6.6), (12 + ca * 8.4, 12 + sa * 8.4)], w=2.0)
    I['stat_holy_dmg'] = sun
    # melee: a sword (blade, guard, pommel)
    I['stat_melee'] = Icon().line([(8.6, 15.4), (18.6, 5.4)], w=2.5).line([(6.4, 12.4), (11.6, 17.6)], w=2.3).dot(5.8, 18.2, 1.7)
    # ranged: a bow, its string, an arrow
    I['stat_ranged'] = (Icon().arc(5.6, 12, 8.8, -52, 52, w=2.3).line([(11, 5.1), (11, 18.9)], w=1.7)
                        .line([(5, 12), (19.6, 12)], w=2.0).line([(16.6, 9.2), (19.6, 12), (16.6, 14.8)], w=2.0))
    # attack power (0.1.857): two crossed swords, the melee sword and its
    # mirror, each a little shorter so the two guards stay apart
    ap = Icon()
    for m in ((lambda x: x), (lambda x: 24 - x)):
        ap.line([(m(7.6), 16.4), (m(19.0), 5.0)], w=2.2)
        ap.line([(m(7.1), 12.9), (m(11.1), 16.9)], w=2.0)
        ap.dot(m(5.6), 18.4, 1.5)
    I['stat_ap'] = ap
    # focus (0.1.857): an eye for the focus frame's mark. Solid, the iris cut
    # out around a pupil: it is drawn at ten pixels, where an outline is lost
    lens = ([(2.6 + 18.8 * t / 16, 12 - 6.4 * math.sin(math.pi * t / 16)) for t in range(17)]
            + [(21.4 - 18.8 * t / 16, 12 + 6.4 * math.sin(math.pi * t / 16)) for t in range(1, 16)])
    I['focus'] = Icon().poly(lens).line(lens, w=1.0, close=True).minus(Icon().ring(12, 12, 3.5, w=2.0))
    # spell: a wand and a spark at its tip
    I['stat_spell'] =(Icon().line([(5.6, 18.4), (14.2, 9.8)], w=2.6)
                       .line([(17.4, 3.8), (17.4, 9.6)], w=1.9).line([(14.5, 6.7), (20.3, 6.7)], w=1.9))
    # spell healing (0.1.895; seen in a comparison in words alone, beside "Spell Damage"):
    # a solid disc with a cross cut out of it. A bare cross would stand right before a
    # number that begins with a plus, and read as one.
    # a bank tab given no picture (0.1.896): a strongbox, lid line and clasp
    I['bank_tab'] = (Icon().box(4.2, 6.6, 19.8, 18.4, rad=2.4, w=1.7).line([(4.6, 11.2), (9.6, 11.2)], w=1.5)
                     .line([(14.4, 11.2), (19.4, 11.2)], w=1.5).box(10.4, 9.2, 13.6, 13.4, rad=1.0, fill=True))
    I['stat_heal'] = Icon().dot(12, 12, 9.4).minus(Icon().line([(12, 7.0), (12, 17.0)], w=3.6).line([(7.0, 12), (17.0, 12)], w=3.6))
    # defense: a shield
    I['stat_defense'] = Icon().line([(6, 5.2), (18, 5.2), (18, 12), (12, 19), (6, 12)], close=True)
    # resistances: a halved shield
    I['stat_resist'] = Icon().line([(6, 5.2), (18, 5.2), (18, 12), (12, 19), (6, 12)], close=True).line([(12, 5.2), (12, 19)], w=2.0)
    # the Defense skill: the shield with a chevron on it (armor is the plain shield)
    I['stat_guard'] = (Icon().line([(6, 5.2), (18, 5.2), (18, 12), (12, 19), (6, 12)], close=True)
                       .line([(9, 9.2), (12, 12.4), (15, 9.2)], w=1.9))
    # A potion: a round flask with a short neck and a lip.
    I['potion'] = (Icon().arc(12, 14.6, 5.3, 110, 430)
                   .line([(10.2, 9.7), (10.2, 5.6)]).line([(13.8, 9.7), (13.8, 5.6)])
                   .line([(8.9, 4.9), (15.1, 4.9)], w=2.0))
    # The group finder's eye: the two lids only (the pupil is drawn in game,
    # so it can look about).
    I['eye'] = Icon().arc(12, 15.9, 8.9, 26, 154, w=2.0).arc(12, 8.1, 8.9, 206, 334, w=2.0)
    # A remembered gathering node on the world map: a dot in a thin ring.
    I['node'] = Icon().dot(12, 12, 3.4).ring(12, 12, 8.6, w=1.6)
    # The same for ore: a diamond in a thin diamond (a herb keeps the ring).
    I['node_ore'] = (Icon().line([(12, 2.6), (21.4, 12), (12, 21.4), (2.6, 12)], close=True, w=1.6)
                     .line([(12, 10.4), (13.6, 12), (12, 13.6), (10.4, 12)], close=True, w=4.0))
    # And for treasure (0.1.871): a square in a thin square.
    I['node_chest'] = Icon().box(4.4, 4.4, 19.6, 19.6, rad=2.6, w=1.6).box(9.3, 9.3, 14.7, 14.7, rad=1.2, fill=True)
    # Skinnable (the bestiary's trait strip): a skinning knife, point up and
    # to the right: a stubby handle, a guard across it, and a blade with a
    # straight back and a full curved belly. (It was the smith's hammer.)
    def _kn(u, v, gx=10.2, gy=13.8, k=0.7071):   # u along the knife, v across it (belly side +)
        return (gx + (u + v) * k, gy + (v - u) * k)
    I['skin'] = (Icon().line([_kn(-8.2, 0.4), _kn(-1.6, 0.4)], w=3.4)
                 .line([_kn(-0.4, -2.6), _kn(-0.4, 3.6)], w=1.9)
                 .poly([_kn(0.4, -1.1), _kn(12.4, -1.1), _kn(13.6, -0.3), _kn(12.2, 1.2), _kn(9.6, 2.6),
                        _kn(6.4, 3.2), _kn(3.2, 3.0), _kn(0.4, 2.2)]))
    # Inspect (by the target frame): a magnifying glass.
    I['inspect'] = Icon().ring(10.2, 10.2, 6.2, w=2.0).line([(15.0, 15.0), (20.2, 20.2)], w=2.6)
    # Professions (the trainer's header, beside your skill): one emblem each.
    # first aid: a cross
    # (two layers: the kit, a white case with a handle; and the cross that
    # is laid on it in red)
    I['prof_kit'] = (Icon().box(3.6, 7.4, 20.4, 20.0, rad=3.0, fill=True)
                     .line([(9.2, 7.4), (9.2, 4.9), (14.8, 4.9), (14.8, 7.4)], w=1.9))
    I['prof_aid'] = Icon().line([(12, 10.3), (12, 17.1)], w=3.0).line([(8.6, 13.7), (15.4, 13.7)], w=3.0)
    # (0.1.655: first aid in the family's own manner: one bold cross and a
    # small one beside it, in one colour, no case)
    I['prof_cross'] = (Icon().line([(10.4, 8.6), (10.4, 19.4)], w=3.9).line([(5.0, 14.0), (15.8, 14.0)], w=3.9)
                       .line([(18.3, 4.4), (18.3, 9.0)], w=1.9).line([(16.0, 6.7), (20.6, 6.7)], w=1.9))
    # Revive Pet (0.1.806), beside Mend Pet's two crosses: the same small
    # cross, with a solid heart where the bold cross stands
    I['revive'] = (Icon().dot(7.8, 12.2, 3.5).dot(13.0, 12.2, 3.5).poly([(4.7, 13.9), (16.1, 13.9), (10.4, 20.2)])
                   .line([(18.3, 4.4), (18.3, 9.0)], w=1.9).line([(16.0, 6.7), (20.6, 6.7)], w=1.9))
    # the professions window's own mark: a hammer and a pick, crossed
    def _hm2(a, b, hx=17.9, hy=6.6, k=0.7071):
        return (hx + (a + b) * k, hy + (b - a) * k)
    # (0.1.656: longer handles, smaller heads, out to the edge of the grid)
    I['prof_tools'] = (Icon().line([_hm2(-18.6, 0), _hm2(0, 0)], w=2.0)
                       .poly([_hm2(-1.9, 3.6), _hm2(1.9, 3.6), _hm2(1.9, -1.7), _hm2(0.7, -4.6), _hm2(-0.5, -4.6), _hm2(-1.9, -1.7)])
                       .arc(14.3, 15.6, 11.6, 106, 154, w=2.2).line([(19.4, 19.9), (6.7, 6.9)], w=2.0))
    # engineering: a gear
    g = Icon().ring(12, 12, 4.7, w=2.4)
    for k in range(8):
        ca, sa = math.cos(math.radians(k * 45)), math.sin(math.radians(k * 45))
        g.line([(12 + ca * 6.4, 12 + sa * 6.4), (12 + ca * 7.6, 12 + sa * 7.6)], w=2.7)
    I['prof_gear'] = g
    # herbalism: a leaf with its midrib
    I['prof_herb'] = (Icon().arc(18, 18, 12, 90, 180, w=2.0).arc(6, 6, 12, -90, 0, w=2.0)
                      .line([(4.8, 19.2), (13.6, 10.4)], w=1.8))
    # mining: a pick
    I['prof_pick'] = Icon().arc(8.5, 18, 12.5, 18, 82, w=2.7).line([(5.8, 19.6), (16.2, 8.8)], w=2.4)
    # tailoring: a needle with a loop of thread
    I['prof_needle'] = (Icon().line([(5.6, 18.4), (17.6, 6.4)], w=2.0).ring(17.9, 6.1, 1.7, w=1.4)
                        .arc(15.5, 12.0, 5.8, 70, -160, w=1.5))
    # fishing: a hook
    I['prof_hook'] = (Icon().ring(15.5, 5.6, 1.6, w=1.5).line([(15.5, 7.4), (15.5, 14.6)], w=2.2)
                      .arc(12, 14.6, 3.5, 0, -180, w=2.2).line([(8.5, 14.6), (8.5, 11.2), (10.6, 13.2)], w=2.0))
    # leatherworking: a stretched hide
    I['prof_hide'] = Icon().line([(7, 5), (10, 6.6), (14, 6.6), (17, 5), (18.6, 7.4), (16.6, 10), (16.6, 14), (19, 17),
                                  (17, 19.4), (14, 17.6), (10, 17.6), (7, 19.4), (5, 17), (7.4, 14), (7.4, 10),
                                  (5.4, 7.4)], close=True, w=1.9)
    # ── What a character can wear and wield (the Roster, 0.1.811) ──────────
    # Armour: one tunic, heavier by the kind: cloth an outline, leather laced
    # down the front, mail with its rings, plate solid.
    TUNIC = [(8.6, 4.4), (10.2, 6.0), (13.8, 6.0), (15.4, 4.4), (20.6, 7.6), (18.6, 11.4), (16.4, 10.2), (16.4, 19.8),
             (7.6, 19.8), (7.6, 10.2), (5.4, 11.4), (3.4, 7.6)]
    I['armor_cloth'] = Icon().line(TUNIC, close=True, w=1.8)
    I['armor_leather'] = (Icon().line(TUNIC, close=True, w=1.8)
                          .line([(10.4, 9.4), (13.6, 12.0), (10.4, 14.6), (13.6, 17.2)], w=1.3)
                          .line([(13.6, 9.4), (10.4, 12.0), (13.6, 14.6), (10.4, 17.2)], w=1.3))
    m = Icon().line(TUNIC, close=True, w=1.8)
    for ry, xs in ((9.6, (10.2, 13.8)), (12.4, (12.0,)), (15.2, (10.2, 13.8)), (17.6, (12.0,))):
        for rx in xs:
            m.dot(rx, ry, 1.05)
    I['armor_mail'] = m
    I['armor_plate'] = (Icon().poly(TUNIC).line(TUNIC, close=True, w=1.8)
                        .minus(Icon().line([(12, 8.4), (12, 18.2)], w=1.2).line([(8.8, 13.4), (15.2, 13.4)], w=1.2)))
    # Weapons, each a silhouette that differs from the others at a glance.
    # sword: a long blade, a crossguard, a pommel
    I['wpn_sword'] = (Icon().line([(7.6, 16.4), (19.6, 4.4)], w=2.3).line([(5.6, 13.0), (11.0, 18.4)], w=2.0)
                      .line([(4.4, 19.6), (7.0, 17.0)], w=2.4))
    # dagger: a short broad leaf of a blade, point down
    I['wpn_dagger'] = (Icon().poly([(12, 21.4), (8.6, 12.0), (12, 9.6), (15.4, 12.0)])
                       .line([(7.8, 9.0), (16.2, 9.0)], w=1.9).line([(12, 8.6), (12, 3.6)], w=2.4))
    # axe: a haft right through, and a bearded blade hanging off one side
    I['wpn_axe'] = (Icon().line([(4.6, 20.4), (17.4, 4.6)], w=2.1)
                    .poly([(13.2, 9.4), (17.0, 5.2), (21.6, 7.6), (22.0, 14.6), (17.6, 16.6), (17.4, 12.6)]))
    # mace: a haft and a flanged ball
    mc = Icon().line([(4.8, 19.6), (13.4, 11.0)], w=2.3).dot(15.8, 8.2, 4.3)
    for k in range(8):
        ca, sa = math.cos(math.radians(k * 45 + 22.5)), math.sin(math.radians(k * 45 + 22.5))
        mc.line([(15.8 + ca * 4.2, 8.2 + sa * 4.2), (15.8 + ca * 5.8, 8.2 + sa * 5.8)], w=1.7)
    I['wpn_mace'] = mc
    # staff: a long pole with an orb in a crook
    I['wpn_staff'] = Icon().line([(4.6, 20.4), (15.0, 8.0)], w=2.0).ring(17.2, 6.2, 3.0, w=1.9).dot(17.2, 6.2, 0.9)
    # polearm: a long pole, a spear point and a crossbar
    I['wpn_polearm'] = (Icon().line([(4.0, 20.6), (15.6, 8.8)], w=1.9)
                        .poly([(21.0, 3.0), (18.9, 9.9), (14.3, 5.3)])
                        .line([(11.6, 9.6), (15.0, 13.0)], w=1.7))
    # bow: a curved limb and its string
    I['wpn_bow'] = (Icon().arc(1.0, 12, 13.5, -48, 48, w=2.5).line([(10.0, 2.0), (10.0, 22.0)], w=1.1)
                    .line([(10.0, 12), (20.4, 12)], w=1.4).poly([(22.6, 12), (18.6, 9.6), (18.6, 14.4)]))
    # crossbow: a stock with a bow laid across it
    I['wpn_crossbow'] = (Icon().line([(12, 21.0), (12, 5.0)], w=2.4).arc(12, 16.4, 10.6, 38, 142, w=2.2)
                         .line([(3.8, 9.9), (12, 12.6), (20.2, 9.9)], w=1.1))
    # gun: a barrel, a lock and a stock dropping away
    I['wpn_gun'] = (Icon().line([(9.0, 9.2), (21.2, 9.2)], w=2.6)
                    .poly([(10.6, 8.0), (10.6, 12.4), (6.6, 13.4), (3.4, 18.6), (1.8, 16.4), (4.4, 10.8), (7.4, 8.0)])
                    .arc(11.6, 12.6, 2.2, 180, 360, w=1.2))
    # wand: a short rod with a spark at its tip
    I['wpn_wand'] = (Icon().line([(5.0, 19.4), (13.4, 11.0)], w=2.1)
                     .poly([(17.0, 2.2), (18.4, 5.8), (22.0, 7.2), (18.4, 8.6), (17.0, 12.2), (15.6, 8.6), (12.0, 7.2), (15.6, 5.8)]))
    # fist weapon: a punching blade over its two bars and grip
    I['wpn_fist'] = (Icon().poly([(12, 2.2), (16.6, 13.0), (7.4, 13.0)])
                     .line([(7.2, 13.0), (7.2, 21.0)], w=2.0).line([(16.8, 13.0), (16.8, 21.0)], w=2.0)
                     .line([(7.2, 17.6), (16.8, 17.6)], w=2.0))
    # thrown: a four-pointed throwing star
    st = Icon().poly([(12, 2.4), (14.2, 9.8), (21.6, 12), (14.2, 14.2), (12, 21.6), (9.8, 14.2), (2.4, 12), (9.8, 9.8)])
    I['wpn_thrown'] = st.minus(Icon().dot(12, 12, 1.5))
    # skull: a boss, in the bestiary's list (0.1.820). Solid, with big eye
    # sockets, a nose notch and three teeth: of four tried on a sheet this
    # one still read as a skull at 11 pixels.
    I['skull'] = (Icon().box(3.8, 2.4, 20.2, 17.0, rad=7.0, fill=True).box(7.6, 14.0, 16.4, 21.2, rad=1.6, fill=True)
                  .minus(Icon().dot(8.5, 10.4, 2.9).dot(15.5, 10.4, 2.9).poly([(12, 13.8), (10.8, 16.4), (13.2, 16.4)])
                         .line([(10.6, 18.8), (10.6, 21.6)], w=1.1).line([(13.4, 18.8), (13.4, 21.6)], w=1.1)))
    # star: a rare, in the bestiary's list and on its page (0.1.849, asked
    # for: "add a star for rares in the list"). Solid, five points, as
    # large as the box allows: it is drawn at 12 pixels.
    big = []
    for i in range(10):
        a = math.radians(90 + i * 36)
        r = 10.4 if i % 2 == 0 else 4.5
        big.append((12 + r * math.cos(a), 12.9 - r * math.sin(a)))
    I['star'] = Icon().poly(big).line(big, w=1.0, close=True)
    # A padlock: what a recipe makes binds to its maker (0.1.865, asked for:
    # "a hint that something i was crafting was soulbound on pickup"). Solid
    # body, a stout shackle, the keyhole cut out: it is drawn at 12 pixels.
    hole = Icon().dot(12, 14.4, 1.7).line([(12, 14.4), (12, 17.4)], w=1.5)
    I['bound'] = (Icon().box(5.6, 10.6, 18.4, 20.6, rad=2.2, fill=True).minus(hole)
                  .line([(8.4, 11.0), (8.4, 8.2)] + arc_points(12, 8.2, 3.6, 180, 0) + [(15.6, 8.2), (15.6, 11.0)], w=2.4))
    # A wing: a flight master, among the marks of who you can talk to in
    # the bestiary (0.1.875). Solid, raised, three feathers on its lower
    # edge: it is drawn at 13 pixels.
    wing = [(4.4, 15.2), (5.4, 10.2), (9.2, 6.6), (14.4, 5.0), (20.0, 4.8), (18.0, 8.2), (19.4, 8.6),
            (16.2, 11.8), (17.4, 12.4), (13.4, 15.4), (14.2, 16.2), (9.4, 18.6), (6.0, 18.4)]
    I['flight'] = Icon().poly(wing).line(wing, w=1.0, close=True)
    # Two coins, one in front of the other: an auctioneer.
    I['coins'] = Icon().dot(15.0, 9.2, 5.0).dot(9.4, 14.6, 5.4).minus(Icon().ring(9.4, 14.6, 6.2, w=1.5))
    # (the mark that empties a search field: two strokes, drawn about ten pixels across)
    I['clear'] = Icon().line([(3.4, 3.4), (20.6, 20.6)], w=2.9).line([(20.6, 3.4), (3.4, 20.6)], w=2.9)
    # reload: the round Reload button at the bottom left of the screen
    # (asked for: "make a round button and an icon for it"). Most of a ring,
    # open at the right, ending in a solid arrowhead that points on round
    # the way a clock's hand goes. Stout: it is drawn at 14 pixels.
    # The ring's middle is a little left of and under the box's, so ring and
    # head together sit in the middle of the disc.
    ra, rr, ox, oy = math.radians(48), 7.3, 11.1, 12.7
    ex, ey = ox + rr * math.cos(ra), oy - rr * math.sin(ra)       # where the ring ends
    tx, ty = math.sin(ra), math.cos(ra)                           # the way it goes on from there
    head = [(ex + tx * 5.6, ey + ty * 5.6), (ex - ty * 4.3, ey + tx * 4.3), (ex + ty * 4.3, ey - tx * 4.3)]
    I['reload'] = Icon().arc(ox, oy, rr, 52, 318, w=2.7).poly(head).line(head, w=0.9, close=True)
    # The Arena's schools that no emblem above stands for (the others wear
    # the solid school emblems): a fang, an anvil, a bolt of lightning.
    fang = [(6.6, 4.8), (17.4, 4.8), (17.8, 9.4), (16.0, 14.0), (12.6, 18.0), (8.8, 20.2), (10.6, 15.4), (9.6, 11.4), (7.0, 8.4)]
    I['school_fang'] = Icon().poly(fang).line(fang, w=1.4, close=True)
    anvil = [(4.2, 8.2), (9.0, 6.8), (20.0, 6.8), (20.0, 10.2), (16.6, 11.8), (15.0, 14.2), (15.0, 15.6), (18.6, 17.2), (18.6, 19.6),
             (6.4, 19.6), (6.4, 17.2), (10.0, 15.6), (10.0, 14.2), (8.6, 11.2), (4.2, 9.6)]
    I['school_iron'] = Icon().poly(anvil).line(anvil, w=1.0, close=True)
    bolt = [(10.6, 3.8), (16.4, 3.8), (13.2, 9.8), (17.8, 9.8), (8.4, 20.6), (10.8, 12.8), (6.4, 12.8)]
    I['school_storm'] = Icon().poly(bolt).line(bolt, w=1.2, close=True)
    # (and two made solid to stand beside those: the poison's drop filled,
    # the eye with its pupil)
    drop = [(12, 3.8), (16.6, 11.2), (17.4, 14.6), (15.6, 18.2), (12, 19.8), (8.4, 18.2), (6.6, 14.6), (7.4, 11.2)]
    I['school_venom'] = Icon().poly(drop).line(drop, w=2.4, close=True)
    I['school_hex'] = Icon().arc(12, 15.9, 8.9, 26, 154, w=2.0).arc(12, 8.1, 8.9, 206, 334, w=2.0).dot(12, 12, 2.7)
    # Curios' supplies on a mission (asked for in the place of the game's item
    # pictures): a roll of bandage with its loose end, a jar of salve, an
    # elixir in a cone flask half full, a tonic in a tall bottle with a plus,
    # a whetstone with a spark off its corner.
    I['supply_bandage'] = (Icon().ring(10.2, 10.6, 5.4, w=2.4).dot(10.2, 10.6, 1.7)
                           .line([(10.2, 16.0), (19.4, 16.0), (19.4, 19.4)], w=2.4))
    I['supply_salve'] = (Icon().box(5.4, 9.6, 18.6, 19.8, rad=2.6, w=2.3)
                         .line([(5.6, 6.0), (18.4, 6.0)], w=3.0).line([(8.6, 14.7), (15.4, 14.7)], w=2.0))
    cone = [(10.1, 4.9), (10.1, 9.4), (5.2, 18.9), (18.8, 18.9), (13.9, 9.4), (13.9, 4.9)]
    I['supply_elixir'] = (Icon().line(cone, w=2.2).line([(8.5, 4.7), (15.5, 4.7)], w=2.2)
                          .poly([(7.6, 14.2), (16.4, 14.2), (18.8, 18.9), (5.2, 18.9)]))
    I['supply_tonic'] = (Icon().box(7.0, 9.6, 17.0, 20.0, rad=2.4, w=2.2)
                         .line([(10.3, 9.0), (10.3, 6.0)], w=2.0).line([(13.7, 9.0), (13.7, 6.0)], w=2.0)
                         .line([(9.2, 4.9), (14.8, 4.9)], w=2.4)
                         .line([(12, 12.4), (12, 17.2)], w=1.9).line([(9.6, 14.8), (14.4, 14.8)], w=1.9))
    stone = [(4.6, 15.0), (14.4, 7.4), (18.6, 12.0), (8.8, 19.6)]
    I['supply_whetstone'] = (Icon().poly(stone).line(stone, w=1.6, close=True)
                             .line([(18.0, 3.8), (18.0, 7.4)], w=1.5).line([(16.2, 5.6), (19.8, 5.6)], w=1.5))
    # A rest on a Curios expedition's map: a campfire, a flame over two
    # crossed logs.
    fire = [(12, 3.6), (14.8, 6.8), (16.0, 9.9), (14.9, 12.4), (12, 13.7), (9.1, 12.4), (8.0, 9.9), (9.6, 7.6), (10.9, 8.9)]
    I['path_rest'] = (Icon().poly(fire).line(fire, w=1.6, close=True)
                      .line([(5.6, 19.6), (18.4, 15.6)], w=2.3).line([(5.6, 15.6), (18.4, 19.6)], w=2.3))
    return I


def main():
    os.makedirs('Media', exist_ok=True)
    header = bytes([0, 0, 2]) + bytes(9) + struct.pack('<HHBB', SIZE, SIZE, 32, 40)
    for name, icon in icons().items():
        path = os.path.join('Media', 'micro_%s.tga' % name)
        open(path, 'wb').write(header + icon.render())
        print(path)
    # A clear square: a spacer of an exact width inside a line of text
    # (Tooltip.lua, "the words in one column").
    small = bytes([0, 0, 2]) + bytes(9) + struct.pack('<HHBB', 8, 8, 32, 40)
    open(os.path.join('Media', 'blank.tga'), 'wb').write(small + bytes(8 * 8 * 4))
    print(os.path.join('Media', 'blank.tga'))


if __name__ == '__main__':
    main()
