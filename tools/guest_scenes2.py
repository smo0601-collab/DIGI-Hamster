"""
DiGi Hami - noch mehr Gaeste (18 Szenen): Einhorn, Kuh + Ufo, Roboter, Geist, Pizza,
Flamingo, Krabbe, Schildkroete, Oma, Sushi, Klopapier, Kaktus, Goldfisch,
Flugzeug, Gehirn, Schafe, Akku, Affe. Wird von make_gifs.py importiert.
"""
import math
import random

from PIL import Image, ImageDraw

from make_gifs import S, W, C, R_FEET, R_TRACK, Pen, hexc, on_track, finish, save_gif, background, wheel_back, \
    wheel_rungs, star, font, leg_pos, FUR_GOLD, WHEEL_AMBER, WHEEL_MINT, WHEEL_BERRY
from guest_scenes import TAU, X, E, K, B, G, grp, curve, eye, rolling, wheel, speedlines, BentPen, \
    W_BLUE, W_JUNGLE, W_ICE, W_SPACE, W_STEEL, W_OFFICE

W_PINK = wheel("#F6E6FC", "#A45FC4", "#F3D1FF", "#4E2466", "#CE9BE4", "#B877D4")
W_DISCO = wheel("#231942", "#C2347B", "#FFB3DA", "#1A0F2E", "#7A2F73", "#9C2C69")
W_SAND = wheel("#FFF1CF", "#2A8C9A", "#BFEFEF", "#124750", "#6CC0C8", "#45A6B1")
W_GHOST = wheel("#2B2547", "#5E548E", "#C9BDEB", "#17122B", "#7D72AF", "#6D63A0")
W_SKY = wheel("#BFE4FB", "#E07A3F", "#FFE0C2", "#6B3114", "#F2B48C", "#E9925C")
W_NIGHT = wheel("#1E2A52", "#4C6399", "#C5D5F7", "#101830", "#6F87BF", "#5D75AD")
RAINBOW = ("#E53950", "#FF9130", "#FFD93B", "#4CC26A", "#4B8BF0", "#9A5BE0")


class FlatPen(Pen):
    """Zeichnet direkt ins Bild; (cx, cy) = Nullpunkt in Displaypixeln, rot gegen den Uhrzeigersinn."""

    def __init__(self, img, k, cx, cy, rot=0.0, flip=False):
        self.k, self.img, self.dr, self.cx, self.cy = k, img, ImageDraw.Draw(img), cx, cy
        self.c, self.s, self.f = math.cos(math.radians(rot)), math.sin(math.radians(rot)), -1 if flip else 1

    def P(self, x, y):
        x, y = x * self.k * self.f, y * self.k
        return (self.cx + x * self.c + y * self.s) * S, (self.cy - x * self.s + y * self.c) * S

    def ell(self, cx, cy, rx, ry, col, grow=0.0, angle=0):
        rx, ry = rx + grow, ry + grow
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        self.dr.polygon([self.P(cx + rx * math.cos(u) * ca - ry * math.sin(u) * sa,
                                cy + rx * math.cos(u) * sa + ry * math.sin(u) * ca)
                         for u in (TAU * i / 40 for i in range(40))], fill=col)


def ground(ov, k, th=0.0, flip=False):
    x, y = on_track(th)
    return FlatPen(ov, k, x, y, th, flip)


def R(x0, y0, x1, y1, col):
    return G([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col)


def txt(ov, x, y, s, size, col, edge=None):
    ImageDraw.Draw(ov).text((x * S, y * S), s, font=font(size), fill=hexc(col), anchor="mm",
                            stroke_width=int(2 * S) if edge else 0, stroke_fill=hexc(edge) if edge else None)


def bubble(ov, x, y, w, h, tip, s, size=12, line="#2B2440"):
    d = ImageDraw.Draw(ov)
    a, b = x - w / 2, y - h / 2
    e = b if tip[1] < y else b + h
    d.rounded_rectangle([a * S, b * S, (a + w) * S, (b + h) * S], radius=h * 0.45 * S, fill=hexc("#FFFFFF"), outline=hexc(line), width=int(2 * S))
    bx = max(a + 12, min(a + w - 12, tip[0]))
    i = 2 if e == b else -2
    d.polygon([(bx - 5) * S, (e + i) * S, tip[0] * S, tip[1] * S, (bx + 5) * S, (e + i) * S], fill=hexc("#FFFFFF"))
    d.line([(bx - 5) * S, (e + i / 3) * S, tip[0] * S, tip[1] * S, (bx + 5) * S, (e + i / 3) * S], fill=hexc(line), width=int(1.8 * S))
    txt(ov, x, y, s, size, line)


def still(theme, draw, name, frames=24, delay=80, colors=64):
    """Rad steht, nur die Figur bewegt sich -> kleine Dateien."""
    base = background(theme)
    wheel_back(base, theme, 0)
    wheel_rungs(base, theme, 0)
    imgs = []
    for f in range(frames):
        ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
        draw(ov, f / frames)
        imgs.append(finish(base.copy(), ov, wheel_aa=False))
    return save_gif(imgs, [delay] * frames, X + name, colors=colors, vivid="exact")


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# --------------------------------------------------------------------------- Laeufer
def draw_unicorn(ov, t, ph):
    L, F, D = "#5A4470", "#FFFFFF", "#E2D8EE"
    bp = BentPen(ov, 1.0, -12)
    for i, c in enumerate(RAINBOW):                             # Regenbogen haengt hinten raus
        pts = [(-30 - 9 * j, -62 + i * 6 + 3 * math.sin(ph + j * TAU / 9)) for j in range(15)]
        bp.line(pts, hexc(c), 6.6)
    pen = ground(ov, 1.08, -3)
    dy = -4 * abs(math.sin(ph))

    def leg(hx, p, col):
        fx, fy = leg_pos(p, hx, 15, 12)
        grp(pen, L, B([(hx, -30 + dy), ((hx + fx) / 2 + 3, -17 + fy * .5), (fx, fy - 6)], 8, col), E(fx + 1.5, fy - 4, 6, 4, "#B07AD0"), o=2)
    leg(17, ph + 2.6, D)
    leg(-24, ph + 0.5, D)
    grp(pen, L, E(-5, -40 + dy, 31, 16, F), B([(18, -46 + dy), (31, -70 + dy)], 17, F), E(38, -79 + dy, 15, 12, F, 20),
        E(50, -73 + dy, 8.5, 7.5, F))
    grp(pen, L, G([(25, -88 + dy), (27, -102 + dy), (36, -91 + dy)], F), o=2)
    grp(pen, "#9A6A00", G([(38, -90 + dy), (52, -113 + dy), (47, -87 + dy)], "#FFD23F"), o=1.6)
    for i, c in enumerate(RAINBOW):                             # Maehne
        w = 3 * math.sin(ph + i * 0.8)
        grp(pen, None, E(28 - i * 4.5 + w * .5, -92 + i * 9 + dy, 10 - i * .4, 6.5, c, -25 + w * 2))
    grp(pen, None, E(37, -92 + dy, 6, 4.5, RAINBOW[0], 20))
    eye(pen, 41, -81 + dy, 4.2, white=False)
    pen.arc(51, -73 + dy, 4, 30, 140, hexc(L), 1.5)
    pen.ell(41, -72 + dy, 4, 2.6, hexc("#FFB3D1"))
    leg(22, ph, F)
    leg(-19, ph + math.pi, F)
    d = ImageDraw.Draw(ov)
    for i, (sx, sy) in enumerate(((60, 62), (120, 44), (176, 72))):   # Glitzer
        r = 4 + 4 * math.sin(TAU * (t * 2 + i / 3))
        if r > 1.5:
            star(d, sx, sy, r, hexc("#FFC93B"), points=4, inner=0.35)


def draw_pizza(ov, t, ph):
    L = "#5C2A10"
    r = 50
    cx, cy = C, C + R_FEET - r
    dy = -3 * abs(math.sin(TAU * 2 * t))
    rot = -144 * t                                              # rollt im Uhrzeigersinn, 5-fach symmetrisch
    pen = FlatPen(ov, 1.0, cx, cy + dy, rot)
    grp(pen, L, E(0, 0, r - 2, r - 2, "#D98A3D"))
    grp(pen, None, E(0, 0, r - 8, r - 8, "#FFD257"))
    for i in range(5):
        a = TAU * i / 5
        px, py = 30 * math.cos(a), 30 * math.sin(a)
        grp(pen, "#8E2318", E(px, py, 8, 8, "#D8412F"), o=1.2)
        a += TAU / 10
        grp(pen, None, B([(33 * math.cos(a) - 3, 33 * math.sin(a)), (33 * math.cos(a) + 3, 33 * math.sin(a) + 2)], 4, "#4F9A3C"))
        pen.line([(4 * math.cos(a), 4 * math.sin(a)), ((r - 6) * math.cos(a), (r - 6) * math.sin(a))], hexc("#E0A13A"), 1.4)
    pen = FlatPen(ov, 1.0, cx, cy + dy)                          # Gesicht bleibt cool aufrecht
    grp(pen, L, B([(-20, -8), (-9, -8)], 15, "#1D1D26"), B([(9, -8), (20, -8)], 15, "#1D1D26"), B([(-10, -11), (10, -11)], 3, "#1D1D26"), o=1.2)
    for sx in (-20, 9):
        pen.line([(sx, -6), (sx + 7, -13)], hexc("#8FA3C7"), 2.4)
    grp(pen, L, G([(-15, 9), (17, 6), (12, 18), (1, 22), (-9, 19)], "#8C2F39"), o=1.6)
    grp(pen, None, G([(-13, 9.5), (15, 7), (14, 11), (-11, 13)], "#FFFFFF"))
    a = 6 * math.sin(TAU * 2 * t)
    for s in (-1, 1):                                            # Arme
        grp(pen, L, B([(s * 47, 4), (s * 62, 2 - a * s), (s * 64, -14 - a * s)], 3.4, L), E(s * 64, -18 - a * s, 6, 6, "#FFFFFF"), o=1.4)
        hx, hy = s * 64, -18 - a * s                             # Victory!
        grp(pen, L, B([(hx, hy), (hx - 4.5, hy - 13)], 3.6, "#FFFFFF"), B([(hx, hy), (hx + 4.5, hy - 13)], 3.6, "#FFFFFF"), E(hx, hy, 5.6, 5.6, "#FFFFFF"), o=1.4)


def draw_flamingo(ov, t, ph):
    L, F, D = "#7A1F47", "#FF86B0", "#E05C8E"
    pen = ground(ov, 1.05, -3)
    dy = -4 * abs(math.sin(ph))

    def leg(p, col):
        fx, fy = leg_pos(p, 0, 21, 18)
        grp(pen, L, B([(-2, -56 + dy), (fx * .45 - 9, -32 + fy * .6), (fx, fy - 6)], 4, col), o=1.6)
        grp(pen, L, E(fx + 5, fy - 4, 10, 4.6, "#FFFFFF"), o=1.8)
        grp(pen, None, B([(fx + 1, fy - 5), (fx + 7, fy - 4)], 2, "#3E82F0"))
    leg(ph + math.pi, D)
    n = 2.5 * math.sin(ph * 2)
    grp(pen, L, G([(-26, -70 + dy), (-46, -76 + dy + n), (-42, -66 + dy + n), (-47, -58 + dy), (-24, -58 + dy)], D))
    neck = curve((18, -70 + dy), (46, -72 + dy), (30, -98 + dy + n), 8) + curve((30, -98 + dy + n), (20, -118 + dy), (36, -122 + dy + n), 8)
    grp(pen, L, E(-4, -66 + dy, 27, 19, F, -8), B(neck, 9, F), E(39, -121 + dy + n, 12.5, 11, F))
    grp(pen, L, G([(49, -127 + dy + n), (66, -119 + dy + n), (62, -106 + dy + n), (55, -114 + dy + n), (48, -115 + dy + n)], "#FFF0E0"), o=1.8)
    grp(pen, None, G([(60, -122 + dy + n), (66, -119 + dy + n), (62, -106 + dy + n), (57, -113 + dy + n)], "#2B2230"))
    grp(pen, L, B([(28, -127 + dy + n), (49, -129 + dy + n)], 4.4, "#FFE14D"), o=1.2)          # Stirnband
    eye(pen, 42, -121 + dy + n, 4, 0.4)
    grp(pen, L, E(-8, -66 + dy, 17, 10, D, 12 + 4 * math.sin(ph)), o=1.6)
    leg(ph, F)
    for q in range(2):
        p = (t * 2 + q / 2) % 1
        pen.ell(22 - 22 * p, -128 - 10 * math.sin(math.pi * p), 2, 2.8, hexc("#4FB7F0"))


def draw_granny(ov, t, ph):
    L, SK, DR = "#33263E", "#F6D3B5", "#8E5BB5"
    speedlines(ov, t, 4, (120, 135, 150, 220))
    pen = ground(ov, 1.12, -6)
    dy = -2.5 * abs(math.sin(ph))
    # Rollator mit Flammen
    fl = 20 + 7 * math.sin(ph * 2)
    grp(pen, None, G([(26, -20), (24 - fl, -14), (26, -9)], "#FF7A1A"), G([(26, -17.5), (25 - fl * .55, -14), (26, -11)], "#FFE45C"))
    grp(pen, L, B([(26, -14), (40, -14)], 6, "#9AA7B2"), o=1.6)
    grp(pen, L, B([(36, -8), (42, -44), (30, -50)], 4, "#E53935"), B([(42, -40), (62, -8)], 4, "#E53935"), o=1.6)
    grp(pen, L, R(37, -40, 59, -25, "#C58B4E"), o=1.6)
    grp(pen, L, E(48, -44, 8, 7, "#F2A33C"), G([(41, -47), (41, -56), (47, -50)], "#F2A33C"), G([(49, -50), (55, -56), (55, -47)], "#F2A33C"), o=1.6)  # Katze im Korb
    for ex in (45, 51):
        pen.ell(ex, -45, 1.6, 2, hexc(L))
    for wx in (37, 62):
        grp(pen, L, E(wx, -7, 7, 7, "#444B55"), o=1.4)
        a = ph * 2
        pen.line([(wx - 5 * math.cos(a), -7 - 5 * math.sin(a)), (wx + 5 * math.cos(a), -7 + 5 * math.sin(a))], hexc("#DDE4EA"), 2)

    def leg(p, col):
        fx, fy = leg_pos(p, -12, 15, 12)
        grp(pen, L, B([(-10, -26 + dy), (fx, fy - 5)], 6, col), E(fx + 4, fy - 4, 8, 4.4, "#FFFFFF"), o=1.8)
        grp(pen, None, B([(fx, fy - 4), (fx + 7, fy - 4)], 1.8, "#E53935"))
    leg(ph + math.pi, "#D9AE8C")
    leg(ph, SK)
    w = 4 * math.sin(ph * 2)
    grp(pen, L, G([(-22, -62 + dy), (4, -64 + dy), (6, -24 + dy), (-34 - w, -20 + dy)], DR), E(-8, -61 + dy, 14, 10, DR))
    for (px, py) in ((-14, -34), (-4, -44), (-18, -48), (-2, -30), (-23, -29)):
        grp(pen, None, E(px, py + dy, 2.2, 2.2, "#F7D6FF"))
    grp(pen, L, E(-19, -98 + dy, 9.5, 9.5, "#D5D9E0"), E(-2, -84 + dy, 18, 17, SK), E(16, -82 + dy, 4, 3.4, SK))
    grp(pen, L, E(-6, -95 + dy, 16, 9, "#E6E9EF", -14), E(-17, -86 + dy, 6, 9, "#E6E9EF"), o=1.8)
    for ex in (3, 14):
        pen.ell(ex, -85 + dy, 6.4, 6.4, hexc(L))
        pen.ell(ex, -85 + dy, 4.8, 4.8, hexc("#EAF6FF"))
        pen.ell(ex + 1.2, -85 + dy, 2, 2.4, hexc("#1B1B22"))
    grp(pen, L, G([(3, -76 + dy), (15, -77 + dy), (10, -70 + dy)], "#8C2F39"), o=1.4)
    grp(pen, L, B([(-8, -58 + dy), (10, -48 + dy), (30, -50)], 7, DR), E(31, -51, 4.6, 4.6, SK), o=1.8)


def draw_sushi(ov, t, ph):
    L = "#3A2430"
    pen = ground(ov, 1.12, -8)
    dy = -4 * abs(math.sin(ph))

    def leg(hx, p):
        fx, fy = leg_pos(p, hx, 13, 11)
        grp(pen, None, B([(hx, -20 + dy), ((hx + fx) / 2 + 4, -11 + fy * .4), (fx, fy - 4)], 3.6, L))
        grp(pen, L, E(fx + 4, fy - 3.4, 7.5, 4, "#3E82F0"), o=1.4)
    leg(-16, ph + math.pi)
    leg(8, ph + math.pi + .5)
    grp(pen, L, B([(-22, -34 + dy), (22, -34 + dy)], 27, "#FFFFFF"))
    for (px, py) in ((-28, -30), (-26, -40), (27, -28), (-18, -25), (24, -40)):
        pen.ell(px, py + dy, 2.4, 1.5, hexc("#DFE3EA"))
    grp(pen, L, B(curve((-32, -46 + dy), (0, -62 + dy), (34, -44 + dy), 8), 15, "#FF8A5C"))
    for sx in (-24, -12, 12, 24):
        pen.line([(sx - 3, -59 + abs(sx) * .32 + dy), (sx + 3, -47 + abs(sx) * .32 + dy)], hexc("#FFC7A8"), 2.6)
    grp(pen, L, R(-6, -62 + dy, 6, -21 + dy, "#23402F"), o=1.4)
    for ex in (-15, 16):                                        # schaut panisch nach oben
        pen.ell(ex, -36 + dy, 6.6, 7.2, hexc(L))
        pen.ell(ex, -36 + dy, 5.4, 6, hexc("#FFFFFF"))
        pen.ell(ex + 1, -39 + dy, 2.5, 2.7, hexc("#1B1B22"))
    grp(pen, L, E(16, -25 + dy, 3.4, 2.6 + math.sin(ph * 2), "#8C2F39"), o=1)
    leg(-6, ph)
    leg(18, ph + .5)
    # Staebchen schnappen zu
    op = 9 + 8 * math.sin(TAU * 2 * t)
    hy = 5 * math.sin(TAU * 2 * t)
    pen = FlatPen(ov, 1.0, 0, 0)
    for s in (-1, 1):
        grp(pen, "#5C2A10", B([(178 + s * 5, 34), (132 + s * op, 112 - hy)], 5, "#C8553D"), o=1.4)


def draw_paper(ov, t, ph):
    L, P2 = "#4B5563", "#E4E9F0"
    bp = BentPen(ov, 1.0, -6)                                    # die Bahn wickelt sich einmal ums Rad
    pts = [(-14 - 8 * j, -5 - min(j, 4) * .6 - 2.2 * math.sin(ph + j * TAU / 9) * min(1, j / 4)) for j in range(37)]
    grp(bp, L, B(pts, 5, "#FFFFFF"), o=1.8)
    pen = ground(ov, 1.12, -2)
    dy = -4 * abs(math.sin(ph))

    def leg(hx, p):
        fx, fy = leg_pos(p, hx, 13, 11)
        grp(pen, None, B([(hx, -24 + dy), ((hx + fx) / 2 + 4, -12 + fy * .4), (fx, fy - 4)], 3.8, L))
        grp(pen, L, E(fx + 4, fy - 3.6, 8, 4.2, "#4CC26A"), o=1.5)
    leg(-6, ph + math.pi)
    grp(pen, L, R(-25, -76 + dy, 25, -27 + dy, "#FFFFFF"), E(0, -27 + dy, 25, 7, "#FFFFFF"), E(0, -76 + dy, 25, 9, "#FFFFFF"))
    grp(pen, None, R(-25, -76 + dy, -16, -27 + dy, P2))
    grp(pen, L, E(0, -76 + dy, 25, 9, "#FFFFFF"), o=1.6)
    grp(pen, L, E(0, -76 + dy, 10, 4, "#B98A5E"), o=1.6)
    for y in (-60, -36):
        for i in range(6):
            pen.line([(-22 + i * 8, y + dy + (2.4 if 0 < i < 5 else 1)), (-18 + i * 8, y + dy + (2.4 if 0 < i < 5 else 1))], hexc("#C5CED9"), 1.2)
    for ex in (0, 15):
        pen.ell(ex, -52 + dy, 5.6, 6.2, hexc(L))
        pen.ell(ex, -52 + dy, 4.4, 5, hexc("#FFFFFF"))
        pen.ell(ex + 1.4, -51.5 + dy, 2.2, 2.6, hexc("#1B1B22"))
    grp(pen, L, G([(1, -43 + dy), (15, -43 + dy), (12, -36 + dy), (4, -36 + dy)], "#8C2F39"), o=1.4)
    leg(6, ph)
    a = 10 * math.sin(ph)
    for s in (-1, 1):
        grp(pen, None, B([(s * 25, -50 + dy), (s * 37, -45 + dy + a * s), (s * 42, -57 + dy + a * s)], 3.6, L), E(s * 42, -59 + dy + a * s, 5, 5, L))


def draw_brain(ov, t, ph):
    L, F, D = "#7A2E4D", "#FF9FB8", "#D9668A"
    pen = ground(ov, 1.14, -2)
    dy = -5 * abs(math.sin(ph))

    def leg(hx, p):
        fx, fy = leg_pos(p, hx, 16, 13)
        grp(pen, None, B([(hx, -26 + dy), ((hx + fx) / 2 + 5, -14 + fy * .4), (fx, fy - 5)], 4.2, L))
        grp(pen, None, B([(fx, fy - 11), (fx, fy - 6)], 5, "#FFFFFF"))
        grp(pen, L, E(fx + 4, fy - 4, 9, 4.6, "#4B8BF0"), o=1.6)
    leg(-5, ph + math.pi)
    sq = 1.5 * math.sin(ph * 2)
    blobs = [(-26, -48, 14), (-20, -66, 14), (-3, -75, 15), (16, -70, 14), (28, -54, 14), (18, -38, 13), (-2, -36, 14), (-19, -37, 12)]
    grp(pen, L, E(0, -54 + dy, 32, 24, F), *[E(x, y + dy + sq * (y < -60), r, r * .92, F) for x, y, r in blobs])
    for pts in (curve((-32, -58), (-18, -48), (-24, -36)), curve((-20, -78), (-8, -66), (-16, -58)), curve((2, -86), (4, -74), (-6, -70)),
                curve((18, -82), (14, -72), (26, -66)), curve((-36, -46), (-28, -44), (-26, -50)), curve((38, -50), (28, -46), (32, -38))):
        pen.line([(x, y + dy) for x, y in pts], hexc(D), 2.4)
    grp(pen, L, B(curve((-30, -62 + dy), (4, -72 + dy), (37, -60 + dy), 8), 6, "#FFFFFF"), o=1.4)       # Stirnband
    grp(pen, None, B(curve((-6, -67.5 + dy), (8, -68 + dy), (20, -65 + dy), 4), 2, "#E53935"))
    for ex in (4, 20):                                           # Brille
        pen.ell(ex, -51 + dy, 8.4, 8.4, hexc("#2B2230"))
        pen.ell(ex, -51 + dy, 6.6, 6.6, hexc("#FFFFFF"))
        pen.ell(ex + 1.6, -51 + dy, 2.8, 3.2, hexc("#1B1B22"))
    grp(pen, L, E(13, -36 + dy, 5.5, 3 + sq * .5, "#8C2F39"), o=1.4)
    leg(5, ph)
    a = 8 * math.sin(ph)
    for s in (-1, 1):                                            # Hanteln
        hx, hy = s * 47, -58 + dy + a * s
        grp(pen, None, B([(s * 34, -46 + dy), (s * 47, -44 + dy + a * s * .5), (hx, hy)], 4.2, L))
        grp(pen, "#23272E", B([(hx - 8, hy), (hx + 8, hy)], 3, "#8C97A2"), B([(hx - 9, hy - 5), (hx - 9, hy + 5)], 5, "#59636E"), B([(hx + 9, hy - 5), (hx + 9, hy + 5)], 5, "#59636E"), o=1.2)
    p = (t * 2) % 1
    pen.ell(-34 - 14 * p, -76 - 9 * math.sin(math.pi * p) + dy, 2.4, 3.2, hexc("#4FB7F0"))


def draw_battery(ov, t, ph):
    L = "#2A3037"
    pen = ground(ov, 1.12, -10)
    dy = -3 * abs(math.sin(ph))

    def leg(hx, p):
        fx, fy = leg_pos(p, hx, 13, 9)
        grp(pen, None, B([(hx, -20 + dy), ((hx + fx) / 2 + 4, -11 + fy * .4), (fx, fy - 4)], 3.8, L))
        grp(pen, L, E(fx + 4, fy - 3.4, 8, 4, "#FF9130"), o=1.4)
    leg(-6, ph + math.pi)
    grp(pen, L, R(-9, -93 + dy, 9, -84 + dy, "#AAB4BE"), R(-22, -84 + dy, 22, -20 + dy, "#E9EEF2"))
    grp(pen, None, R(-22, -84 + dy, -14, -20 + dy, "#C9D3DB"))
    blink = (t * 3) % 1 < .6
    grp(pen, None, R(-18, -29 + dy, 18, -24 + dy, "#E53935" if blink else "#F6B0AE"))
    for ex in (-7, 11):                                          # voellig fertig
        pen.ell(ex, -66 + dy, 6.4, 6.4, hexc(L))
        pen.ell(ex, -66 + dy, 5.2, 5.2, hexc("#FFFFFF"))
        pen.ell(ex + 1.8, -65 + dy, 2.3, 2.6, hexc("#1B1B22"))
        grp(pen, None, G([(ex - 6, -73 + dy), (ex + 6, -73 + dy), (ex + 6, -67 + dy), (ex - 6, -67 + dy)], "#C9D3DB"))
    grp(pen, L, E(3, -53 + dy, 6, 4 + math.sin(ph * 2), "#8C2F39"), o=1.4)
    grp(pen, L, E(6, -47 + dy, 3.4, 5, "#F2788C"), o=1.2)
    x, y = pen.P(1, -36.5 + dy)
    txt(ov, x / S, y / S, "1 %", 11, "#E53935")
    leg(6, ph)
    a = 4 * math.sin(ph * 2)
    for s, ay in ((-1, 0), (1, -4)):                            # beide Arme nach vorn: "Stroooom!"
        grp(pen, None, B([(22, -47 + 5 * s + dy), (32 + ay, -56 + dy + a * s), (43, -60 + dy + a * s + ay)], 3.8, L), E(45, -60 + dy + a * s + ay, 4.8, 4.8, L))
    # Steckdose/Stecker am Kabel, immer knapp davor
    sw = 4 * math.sin(TAU * t)
    pen = FlatPen(ov, 1.0, 192 + sw, 116)
    pen.line(curve((8 - sw, -66), (16, -36), (0, -12)), hexc(L), 3)
    grp(pen, L, B([(0, -10), (0, -2)], 14, "#4CC26A"), o=1.8)
    grp(pen, None, B([(-4, 6), (-4, 14)], 2.8, "#8C97A2"), B([(4, 6), (4, 14)], 2.8, "#8C97A2"), G([(1, -12), (-5, -3), (0, -3), (-1, 3), (5, -6), (0, -6)], "#FFE45C"))


# --------------------------------------------------------------------------- Stehendes Rad
def draw_cow(ov, t):
    L = "#231A2B"
    d = ImageDraw.Draw(ov)
    for i, (sx, sy) in enumerate(((44, 92), (70, 150), (196, 96), (178, 168), (48, 178), (204, 134))):
        if (t * 3 + i * .37) % 1 < .75:
            star(d, sx, sy, 2.8, hexc("#FFF3B0"), points=4, inner=.35)
    by = 3 * math.sin(TAU * t)
    d.polygon([(100 * S, (76 + by) * S), (140 * S, (76 + by) * S), (180 * S, 212 * S), (60 * S, 212 * S)], fill=(255, 240, 130, 105))
    d.polygon([(110 * S, (76 + by) * S), (130 * S, (76 + by) * S), (152 * S, 217 * S), (88 * S, 217 * S)], fill=(255, 246, 170, 150))
    # Kuh, voellig gelassen
    pen = FlatPen(ov, .92, 118, 163 + 12 * math.sin(TAU * t + .6), 11 * math.sin(TAU * t))
    k = 5 * math.sin(TAU * 2 * t)
    for hx, q in ((-24, 1), (-14, -1), (16, 1), (25, -1)):
        grp(pen, L, B([(hx, 10), (hx + k * q, 27)], 7, "#FFFFFF" if q > 0 else "#DAD5E0"), E(hx + k * q, 30, 4.6, 3.2, "#5B4B5E"), o=1.8)
    grp(pen, L, B(curve((-34, -8), (-50, -4), (-48, 14 + k), 6), 3, "#FFFFFF"), E(-48, 17 + k, 3.6, 5, "#3B3140"), o=1.6)
    grp(pen, L, E(-14, 17, 9, 6, "#FFA9BE"), o=1.6)
    grp(pen, L, E(0, 0, 36, 19, "#FFFFFF"), E(38, -14, 15, 13, "#FFFFFF"))
    grp(pen, None, E(-14, -6, 11, 8, "#3B3140", 15), E(12, 6, 9, 7, "#3B3140", -20), E(-27, 6, 5, 5, "#3B3140"))
    grp(pen, L, G([(30, -25), (27, -36), (36, -27)], "#F2DDB0"), G([(43, -27), (50, -35), (49, -23)], "#F2DDB0"), E(22, -20, 7.5, 4, "#3B3140", 20), o=1.6)
    grp(pen, L, E(44, -8, 11, 7.6, "#FFB9C9"), o=1.6)
    pen.ell(41, -8, 1.4, 1.8, hexc(L))
    pen.ell(48, -8, 1.4, 1.8, hexc(L))
    eye(pen, 34, -18, 3.8, .3)
    eye(pen, 45, -19, 3.6, .3)
    # Ufo
    pen = FlatPen(ov, 1.0, 120, 62 + by, 2 * math.sin(TAU * t))
    grp(pen, L, E(0, -13, 23, 20, "#A7E8F5"))
    grp(pen, None, E(0, -14, 10, 11, "#7BD05A"), E(-7, -17, 3.4, 5, "#1B1B22", -18), E(7, -17, 3.4, 5, "#1B1B22", 18))
    pen.arc(0, -11, 4, 25, 155, hexc(L), 1.4)
    pen.arc(-4, -18, 14, 195, 245, hexc("#FFFFFF"), 2.4)
    grp(pen, L, E(0, 4, 50, 13, "#B9C3D6"))
    grp(pen, None, E(0, 0, 44, 7, "#DCE3EF"))
    for i in range(5):
        on = (int(t * 8) + i) % 2
        grp(pen, L, E(-34 + 17 * i, 7 + 3 * (1 - abs(i - 2) / 2), 3.6, 3.2, "#FFE45C" if on else "#E53950"), o=1)
    if .3 < t < .62:
        bubble(ov, 186, 112, 48, 23, (164, 143), "Muh?", 12)


def draw_robot(ov, t):
    L, F, D = "#141021", "#9FB3C8", "#7790A8"
    beat = int(t * 8)
    d = ImageDraw.Draw(ov)
    cols = ("#FF4F9A", "#4DE1FF", "#FFE45C", "#7CFF8A")
    for i, (x, y) in enumerate(((48, 84), (70, 46), (170, 46), (194, 84), (40, 140), (200, 140))):   # Lichtpunkte
        c = cols[(beat + i) % 4]
        d.ellipse([(x - 9) * S, (y - 7) * S, (x + 9) * S, (y + 7) * S], fill=hexc(c, 130))
    pen = FlatPen(ov, 1.0, 120, 44)                              # Discokugel
    pen.line([(0, -26), (0, -16)], hexc("#C9BDEB"), 2)
    grp(pen, L, E(0, 0, 17, 17, "#D9DEEA"), o=1.8)
    for r_ in range(-2, 3):
        for q in range(-2, 3):
            if r_ * r_ + q * q <= 6:
                grp(pen, None, R(q * 6 - 2.4, r_ * 6 - 2.4, q * 6 + 2.4, r_ * 6 + 2.4, cols[(q + r_ * 2 + beat) % 4] if (q + r_ + beat) % 3 == 0 else "#AEB8CC"))
    sd = math.sin(TAU * 2 * t)
    sn = max(-1, min(1, 1.7 * sd))                               # eckige Bewegungen
    hop = -5 * abs(math.sin(TAU * 4 * t))
    pen = ground(ov, 1.08, 0)
    bx = 7 * sn
    for s in (-1, 1):
        lift = max(0, s * sn) * 9
        grp(pen, L, B([(bx + s * 11, -30 + hop), (s * 15, -8 - lift)], 7, D), G([(s * 15 - 10, -lift), (s * 15 - 8, -9 - lift), (s * 15 + 8, -9 - lift), (s * 15 + 10, -lift)], F), o=2)
    for s in (-1, 1):                                            # Arme: einer hoch, einer runter
        up = s * sn
        ex, ey = bx + s * 38, -58 + hop
        hx, hy = ex + s * 4, ey - 26 * up
        grp(pen, L, B([(bx + s * 22, -60 + hop), (ex, ey), (hx, hy)], 7, D), o=2)
        grp(pen, L, E(hx, hy - 3 * (1 if up > 0 else -1), 7, 7, F), o=1.8)
        grp(pen, None, B([(hx, hy - 6 * (1 if up > 0 else -1)), (hx, hy - 12 * (1 if up > 0 else -1))], 4.4, "#231942"))
    grp(pen, L, R(bx - 22, -70 + hop, bx + 22, -28 + hop, F))
    grp(pen, L, R(bx - 14, -62 + hop, bx + 14, -44 + hop, "#22304A"), o=1.4)
    for i in range(4):                                           # Equalizer auf der Brust
        h = 3 + 11 * abs(math.sin(TAU * 2 * t + i * 1.3))
        grp(pen, None, R(bx - 12 + i * 6.4, -46 - h + hop, bx - 7.6 + i * 6.4, -46 + hop, cols[i]))
    grp(pen, None, E(bx - 9, -36 + hop, 3, 3, "#E53950"), E(bx, -36 + hop, 3, 3, "#FFE45C"), E(bx + 9, -36 + hop, 3, 3, "#4CC26A"))
    hd = bx * 1.5
    grp(pen, L, B([(bx, -72 + hop), (hd, -76 + hop)], 8, D), o=2)
    grp(pen, L, B([(hd, -108 + hop), (hd, -118 + hop)], 2.6, D), E(hd, -121 + hop, 4.6, 4.6, cols[beat % 4]), o=1.6)
    grp(pen, L, R(hd - 24, -107 + hop, hd + 24, -77 + hop, F), E(hd - 27, -92 + hop, 4, 7, D), E(hd + 27, -92 + hop, 4, 7, D))
    grp(pen, None, R(hd - 19, -102 + hop, hd + 19, -84 + hop, "#22304A"))
    for s in (-1, 1):
        pen.arc(hd + s * 9, -92 + hop, 5, 195, 345, hexc("#4DE1FF"), 3)
    pen.line([(hd - 5, -88 + hop), (hd + 5, -88 + hop)], hexc("#4DE1FF"), 2)


def draw_ghost(ov, t):
    L = "#1A1530"
    # 0-.45 schwebt stolz, .45-.85 erschrickt vor der Maus
    sc = ease((t - .45) / .06) * (1 - ease((t - .86) / .12))
    sh = 2.4 * math.sin(TAU * 12 * t) * sc
    x, y = 100 + sh - 8 * sc, 112 + 5 * math.sin(TAU * 2 * t) * (1 - sc) - 20 * sc
    pen = FlatPen(ov, 1.1, x, y)
    pts = [(-34 * math.cos(u), -6 - 40 * math.sin(u)) for u in (math.pi * i / 14 for i in range(15))]
    pts += [(34 - 68 * i / 24, 40 + 5 * math.cos(TAU * 3.5 * i / 24 + TAU * 2 * t)) for i in range(25)]
    for s in (-1, 1):
        ay = 6 * math.sin(TAU * 2 * t + s) * (1 - sc) - 36 * sc
        grp(pen, L, B([(s * 28, 6), (s * 44, 4 + ay)], 13, "#FFFFFF"))
    grp(pen, L, G(pts, "#FFFFFF"))
    for s in (-1, 1):
        grp(pen, None, B([(s * 24, 6), (s * 34, 5 + (6 * math.sin(TAU * 2 * t + s) * (1 - sc) - 36 * sc) * .3)], 12, "#FFFFFF"))
        if sc > .5:
            pen.ell(s * 13, -14, 10, 12, hexc(L))
            pen.ell(s * 13, -14, 8, 10, hexc("#FFFFFF"))
            pen.ell(s * 13 + 2, -11, 3, 3.4, hexc(L))
        else:
            pen.ell(s * 12, -14, 5.4, 7.4, hexc(L))
            pen.ell(s * 12 + 1.6, -17, 1.8, 2.2, hexc("#FFFFFF"))
        pen.ell(s * 22, -2, 5, 3, hexc("#FFB3D1"))
    if sc > .5:
        grp(pen, None, E(0, 10, 8, 11, L), E(0, 15, 5, 5, "#E0607E"))
    else:
        pen.arc(0, -4, 8, 20, 160, hexc(L), 2.2)
    # Maeuschen
    hop = -5 * sc * abs(math.sin(TAU * 6 * t))
    pen = ground(ov, .95, 34, True)
    pen.cy += hop
    grp(pen, L, B(curve((-16, -6), (-34, -2), (-36, -16), 6), 2.6, "#F2A0AE"), o=1)
    grp(pen, L, E(0, -12, 18, 12, "#A9A3B8"), E(17, -20, 12, 10, "#A9A3B8"), E(9, -31, 7.5, 7.5, "#A9A3B8"), E(22, -31, 7, 7, "#A9A3B8"), o=1.8)
    grp(pen, None, E(9, -31, 4.6, 4.6, "#F2A0AE"), E(22, -31, 4.2, 4.2, "#F2A0AE"), E(29, -18, 2.4, 2, "#F2A0AE"))
    pen.ell(17, -21, 1.9, 2.3, hexc(L))
    pen.ell(24, -21, 1.9, 2.3, hexc(L))
    if sc > .5:
        bubble(ov, 176, 118, 48, 25, (163, 160), "Buh!", 14)


def draw_crab(ov, t):
    L, F, D = "#6B1A12", "#F2583E", "#C93F2A"
    th = 24 * math.sin(TAU * t)
    ph = TAU * 4 * t
    pen = ground(ov, 1.1, th)
    dy = -3 * abs(math.sin(ph))
    for s in (-1, 1):                                            # Beine wuseln
        for j in range(3):
            q = 4 * math.sin(ph + j * 2 + s)
            grp(pen, L, B([(s * (20 + j * 5), -22 + dy), (s * (33 + j * 7), -26 + dy + j * 4 - q), (s * (35 + j * 8), -3 - max(0, q))], 4.4, D), o=1.6)
    for s in (-1, 1):                                            # Scheren mit Rumbarasseln
        a = 9 * math.sin(ph + (0 if s > 0 else math.pi))
        ax, ay = s * 50, -62 + dy + a
        grp(pen, L, B([(s * 28, -34 + dy), (s * 45, -40 + dy), (ax, ay + 6)], 7, F), o=2)
        grp(pen, "#5C2A10", B([(ax, ay), (ax + s * 5, ay - 14)], 3.6, "#D9A35F"), E(ax + s * 8, ay - 23, 9, 11, "#4CC26A" if s > 0 else "#FFD23F", s * 20), o=1.6)
        grp(pen, None, B([(ax + s * 1, ay - 22), (ax + s * 15, ay - 26)], 3, "#E53950"))
        grp(pen, L, E(ax, ay + 2, 11, 9, F), o=2)
        pen.line([(ax - s * 2, ay - 6), (ax + s * 1, ay + 1)], hexc(L), 2)
    grp(pen, L, E(0, -28 + dy, 33, 21, F))
    grp(pen, None, E(0, -38 + dy, 22, 6, "#FF8A70"), E(0, -14 + dy, 20, 4.5, "#FFC2A8"))
    for s in (-1, 1):
        grp(pen, L, B([(s * 10, -46 + dy), (s * 11, -56 + dy)], 4, F), o=1.6)
        pen.ell(s * 11, -61 + dy, 8.6, 8.8, hexc(L))
        pen.ell(s * 11, -61 + dy, 7, 7.2, hexc("#FFFFFF"))
        pen.ell(s * 11 + 2.6 * math.cos(TAU * t), -60 + dy, 3.3, 3.6, hexc("#1B1B22"))
        pen.ell(s * 20, -25 + dy, 4.5, 3, hexc("#FF9FB0"))
    grp(pen, L, G([(-10, -29 + dy), (10, -29 + dy), (6, -20 + dy), (-6, -20 + dy)], "#8C2F39"), o=1.5)
    d = ImageDraw.Draw(ov)
    for q in range(3):                                           # Noten steigen auf
        p = (t * 2 + q / 3) % 1
        x, y = (56, 184, 120)[q] + 7 * math.sin(TAU * p), 112 - 60 * p
        if p < .85:
            c = hexc(("#E53950", "#2A6DB0", "#8E5BB5")[q])
            d.ellipse([(x - 5) * S, (y - 3.6) * S, (x + 4) * S, (y + 3.6) * S], fill=c)
            d.line([(x + 3.2) * S, y * S, (x + 3.2) * S, (y - 16) * S, (x + 10) * S, (y - 11) * S], fill=c, width=int(2.2 * S))


def draw_turtle(ov, t):
    L, F, SH = "#21402A", "#8FD06A", "#3F8F5B"
    th = 60 * math.sin(TAU * t)
    v = math.cos(TAU * t)
    pen = ground(ov, 1.08, th)
    ln = 5 * v
    grp(pen, "#23272E", E(-24, -5, 5, 5, "#FFE45C"), E(24, -5, 5, 5, "#FFE45C"), o=1.6)
    grp(pen, "#23272E", B([(-44, -18), (-34, -12), (34, -12), (44, -18)], 5, "#E0457B"), o=1.8)
    for hx in (-18, 15):
        grp(pen, L, B([(hx + ln * .4, -28), (hx, -19)], 11, F))
    pen.ell(0, 0, 0, 0, hexc(F))
    grp(pen, L, B([(-28 + ln, -28), (-39 + ln, -24)], 6, F), B([(20 + ln, -40), (37 + ln * 1.6, -56)], 13, F), E(45 + ln * 1.6, -64, 15, 13, F))
    dome = [(-33 + ln, -26)] + [(-33 * math.cos(u) + ln, -28 - 34 * math.sin(u)) for u in (math.pi * i / 12 for i in range(13))] + [(33 + ln, -26)]
    grp(pen, L, G(dome, SH))
    grp(pen, None, E(ln, -48, 9, 7, "#6DBB7E"), E(-18 + ln, -40, 7, 7, "#6DBB7E"), E(18 + ln, -40, 7, 7, "#6DBB7E"))
    grp(pen, L, B([(-33 + ln, -27), (33 + ln, -27)], 6, "#E9D49A"), o=1.8)
    hx, hy = 45 + ln * 1.6, -64
    hel = [(hx - 16 * math.cos(u), hy - 5 - 13 * math.sin(u)) for u in (math.pi * i / 10 for i in range(11))]
    grp(pen, L, G(hel, "#E53935"), o=1.8)
    grp(pen, None, B([(hx - 9, hy - 9), (hx + 8, hy - 9)], 2.6, "#FFFFFF"))
    eye(pen, hx + 5, hy + 1, 4.6, .8 if v > 0 else -2.4)
    pen.arc(hx + 7, hy + 5, 5, 20, 150, hexc(L), 1.7)
    a = 26 * math.sin(TAU * t + .6)
    grp(pen, L, B([(10 + ln, -38), (18 + ln, -56), (14 + ln - a * .5, -76)], 8, F), o=2)
    if abs(v) < .32:
        txt(ov, 120, 62, "Huiii!", 19, "#E0457B", "#FFFFFF")


def draw_cactus(ov, t):
    L, F, D = "#1F4A2C", "#5DB35F", "#3E8F47"
    pop = .56
    sad = t > pop
    pen = ground(ov, 1.12, -14)
    sw = 0 if sad else 2 * math.sin(TAU * 3 * t)
    jump = -9 * math.sin(math.pi * min(1, max(0, (t - pop) / .1)))
    reach = 0 if sad else ease(t / .4)
    pen.cy += jump
    ax = [(17, -46), (30, -46), (31 + 4 * reach, -62 - 3 * reach)]
    grp(pen, L, B([(-15, -40), (-29, -42), (-30, -58 + (12 if sad else 0))], 11, F), B(ax if not sad else [(17, -44), (29, -42), (31, -30)], 11, F),
        B([(0, -30), (sw, -76)], 33, F))
    for (x, y) in ((-9, -84), (9, -86), (-12, -44), (12, -38), (0, -92), (-30, -52), (29, -46), (13, -76), (-14, -70)):
        pen.line([(x - 2.4, y - 2.4), (x + 2.4, y + 2.4)], hexc("#EAF7D0"), 1.3)
        pen.line([(x - 2.4, y + 2.4), (x + 2.4, y - 2.4)], hexc("#EAF7D0"), 1.3)
    grp(pen, "#8E2A5A", *[E(sw + 7 * math.cos(TAU * i / 5), -98 + 5 * math.sin(TAU * i / 5), 5, 4.4, "#FF7FB0") for i in range(5)], o=1.4)
    pen.ell(sw, -98, 3.4, 3, hexc("#FFE14D"))
    for s in (-1, 1):
        if sad:
            pen.ell(s * 8, -64, 5.6, 6, hexc("#FFFFFF"))
            pen.ell(s * 8 + 1, -62, 2.6, 2.9, hexc("#1B1B22"))
        else:
            eye(pen, s * 8 + sw * .6, -64, 5.4, 1.2)
        pen.ell(s * 14 + sw * .5, -54, 3.6, 2.4, hexc("#FF9FB0"))
    if sad:
        pen.arc(0, -46, 5, 200, 340, hexc(L), 2)
        if t > .7:
            pen.ell(-10, -52 + 14 * ((t * 4) % 1), 2.2, 3, hexc("#4FB7F0"))
    else:
        grp(pen, L, G([(-6 + sw * .5, -54), (8 + sw * .5, -54), (1 + sw * .5, -46)], "#8C2F39"), o=1.2)
    grp(pen, "#5C2A10", G([(-20, -28), (20, -28), (15, 0), (-15, 0)], "#D9713C"), R(-23, -33, 23, -24, "#E98A52"))
    if t < pop:                                                 # der neue Freund schwebt heran ...
        u = ease(t / pop)
        bx, by = 212 - 60 * u, 84 + 26 * u + 3 * math.sin(TAU * 3 * t)
        p2 = FlatPen(ov, 1.0, bx, by)
        p2.line(curve((0, 30), (6, 48), (-2, 66)), hexc("#5B4630"), 1.6)
        grp(p2, "#7A1420", E(0, 0, 23, 27, "#E8354A"), G([(-4, 30), (4, 30), (0, 25)], "#E8354A"), o=1.8)
        p2.ell(-9, -12, 4, 6, hexc("#FFB3BC"))
        for s in (-1, 1):
            eye(p2, s * 8 - 2, -2, 4.4, -2)
        p2.arc(-2, 6, 6, 20, 160, hexc("#7A1420"), 1.8)
    elif t < pop + .14:                                         # ... und PENG
        d = ImageDraw.Draw(ov)
        r = 38 + 60 * (t - pop)
        star(d, 158, 104, r + 4, hexc("#E8354A"), points=11, inner=.6)
        star(d, 158, 104, r - 3, hexc("#FFE45C"), points=11, inner=.6)
        txt(ov, 158, 104, "PENG!", 15, "#7A1420")
    else:
        p = (t - pop - .14) / (1 - pop - .14)
        p2 = FlatPen(ov, 1.0, 0, 0)
        for i, (x0, y0) in enumerate(((140, 100), (158, 88), (176, 104), (152, 120), (170, 122))):
            yy = min(y0 + 110 * p + i * 3, 196 + (i % 3) * 5 - abs(x0 - 120) * .25)
            grp(p2, "#7A1420", E(x0 + 6 * math.sin(6 * p + i), yy, 5, 2.8, "#E8354A", 40 * math.sin(5 * p + i)), o=1)
        if t > .74:
            bubble(ov, 158, 72, 50, 24, (124, 96), "Ups.", 13)


def draw_fish(ov, t):
    L, F, D = "#7A2E0A", "#FF8A2A", "#E0601A"
    d = ImageDraw.Draw(ov)
    water = Image.new("RGBA", ov.size, (0, 0, 0, 0))
    dw = ImageDraw.Draw(water)
    lvl = lambda x: 58 + 2.6 * math.sin(TAU * (x / 80 + t)) + 1.2 * math.sin(TAU * (x / 40 - t))
    pts = [(x * S, lvl(x) * S) for x in range(0, 241, 4)]
    dw.polygon(pts + [(240 * S, 240 * S), (0, 240 * S)], fill=(90, 190, 236, 150))
    dw.line(pts, fill=(255, 255, 255, 255), width=int(2.4 * S))
    mask = Image.new("L", ov.size, 0)
    r = R_TRACK - 1.6
    ImageDraw.Draw(mask).ellipse([(C - r) * S, (C - r) * S, (C + r) * S, (C + r) * S], fill=255)
    ov.alpha_composite(Image.composite(water, Image.new("RGBA", ov.size, (0, 0, 0, 0)), mask))
    for (x, h, c) in ((58, 52, "#2F9E5B"), (68, 36, "#4CC26A"), (182, 44, "#2F9E5B")):                     # Seegras
        y0 = C + math.sqrt(100 ** 2 - (x - C) ** 2) - 1
        d.line([((x + 5 * math.sin(TAU * t + i * .6) * i / 8) * S, (y0 - h * i / 8) * S) for i in range(9)], fill=hexc(c), width=int(6 * S), joint="curve")
    pen = ground(ov, 1.0, 14)                                    # Schatztruhe geht auf und zu
    o = max(0, math.sin(TAU * t)) * 12
    grp(pen, "#4A2A12", G([(-17, -18 - o), (17, -18 - o * .3), (17, -27 - o * .3), (-14, -28 - o)], "#B8702E"), o=1.6)
    if o > 3:
        grp(pen, None, E(-7, -18, 4, 3.4, "#FFD23F"), E(1, -19, 4, 3.4, "#FFE45C"), E(9, -18, 4, 3.4, "#FFD23F"))
    grp(pen, "#4A2A12", R(-17, -17, 17, 0, "#B8702E"), R(-3, -17, 3, -9, "#FFD23F"), o=1.6)
    v = math.cos(TAU * t)
    x, y = 120 + 44 * math.sin(TAU * t), 122 + 13 * math.sin(TAU * 2 * t)
    fl = v < 0
    wv = 7 * math.sin(TAU * 5 * t)
    pen = FlatPen(ov, 1.12, x, y, 0, fl)
    grp(pen, L, G([(-24, 0), (-46, -17 + wv), (-39, wv * .5), (-46, 17 + wv)], D), G([(-12, -17), (2, -33), (13, -17)], D), o=2.2)
    grp(pen, L, E(0, 0, 29, 21, F))
    grp(pen, None, E(-3, 9, 18, 8, "#FFC27A"), B(curve((-10, -14), (-4, 0), (-10, 13), 6), 5, "#FFFFFF"))
    grp(pen, L, E(-3, 5, 9, 5, D, 20 + wv * 2), o=1.4)
    grp(pen, "#23272E", B([(8, -6), (-16, -9)], 2, "#23272E"), E(15, -5, 11, 10, "#C9F1FF"), o=2)          # Taucherbrille
    pen.ell(17, -4, 5, 5.6, hexc("#FFFFFF"))
    pen.ell(19, -4, 2.7, 3.1, hexc("#1B1B22"))
    grp(pen, "#23272E", B([(1, -8), (-2, -22), (2, -38)], 4, "#FFE45C"), o=1.3)                        # Schnorchel
    grp(pen, None, B([(1.4, -35), (2, -38)], 4, "#E53935"))
    pen.arc(23, 5, 4, 60, 170, hexc(L), 1.8)
    for q in range(4):
        p = (t * 2 + q / 4) % 1
        bx = (92, 150, 110, 168)[q] + 4 * math.sin(TAU * p)
        by, br = 190 - 126 * p, 2 + q % 3 * 1.3
        d.ellipse([(bx - br) * S, (by - br) * S, (bx + br) * S, (by + br) * S], outline=hexc("#FFFFFF"), width=int(1.4 * S))


def draw_plane(ov, t):
    L = "#5A2B10"
    d = ImageDraw.Draw(ov)
    for (x, y, r) in ((58, 92, 12), (72, 88, 15), (88, 93, 11), (160, 176, 12), (174, 171, 14), (188, 177, 10)):
        d.ellipse([(x - r) * S, (y - r * .8) * S, (x + r) * S, (y + r * .8) * S], fill=hexc("#FFFFFF"))
    R0 = 58
    pos = lambda u: (C + R0 * math.sin(TAU * u), C + R0 * math.cos(TAU * u))
    for j in range(1, 10):                                       # Kringel aus Rauch
        x, y = pos(t - .1 - j * .055)
        r = 7.5 - j * .6
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=hexc("#F4F6FA" if j % 2 else "#DDE6F2"))
    x, y = pos(t)
    pen = FlatPen(ov, .98, x, y, 360 * t)
    grp(pen, L, G([(-38, -6), (-48, -22), (-36, -22), (-26, -6)], "#3E82F0"), o=2)
    f = FUR_GOLD
    grp(pen, L, E(-2, -21, 14, 13, "#F2A84E"), E(-11, -31, 5, 5, "#F2A84E"), E(6, -32, 5, 5, "#F2A84E"), o=2)
    w = 4 * math.sin(TAU * 6 * t)
    grp(pen, L, B(curve((-10, -12), (-24, -16), (-38, -28 + w), 6), 5, "#FFE45C"), o=1.4)
    grp(pen, None, E(5, -16, 9, 7, "#FFF0D6"))
    grp(pen, "#23272E", B([(-14, -25), (4, -25)], 3, "#23272E"), E(1, -24, 5, 5, "#BFEFFF"), E(11, -24, 4.4, 5, "#BFEFFF"), o=1.4)
    pen.ell(2, -24, 1.9, 2.3, hexc("#1B1B22"))
    pen.ell(12, -24, 1.8, 2.3, hexc("#1B1B22"))
    grp(pen, L, E(12, -17, 2.4, 1.8, "#F2788C"), o=.6)
    pen.arc(9, -14, 3.6, 10, 170, hexc(L), 1.5)
    grp(pen, L, B([(-34, -2), (-8, 1), (22, 0)], 17, "#E53935"), o=2.2)
    grp(pen, None, B([(-34, 1), (20, 2)], 4, "#FFFFFF"))
    grp(pen, L, E(-4, 6, 21, 5, "#3E82F0", -6), o=2)
    grp(pen, "#23272E", E(4, 17, 5, 5, "#59636E"), o=1.4)
    grp(pen, L, E(33, 0, 4, 4, "#FFD23F"), o=1.6)
    h = 21 * abs(math.cos(TAU * 5 * t)) + 4
    grp(pen, None, E(36, 0, 2.2, h, "#8A5A2C"))


def draw_sheep(ov, t):
    L = "#1A2140"
    d = ImageDraw.Draw(ov)
    for i, (sx, sy) in enumerate(((58, 60), (88, 40), (150, 42), (42, 104), (198, 100))):
        star(d, sx, sy, 3 + math.sin(TAU * (2 * t + i / 5)), hexc("#FFF3B0"), points=4, inner=.35)
    d.ellipse([168 * S, 50 * S, 194 * S, 76 * S], fill=hexc("#FFE9A8"))
    d.ellipse([161 * S, 46 * S, 186 * S, 71 * S], fill=hexc("#1E2A52"))
    n = int(t * 3)
    u = (t * 3) % 1
    pen = ground(ov, 1.0, 0)                                     # Zaun
    for px in (-13, 13):
        grp(pen, "#3A2412", B([(px, 0), (px, -34)], 6, "#C58B4E"), o=1.8)
    for py in (-26, -13):
        grp(pen, "#3A2412", B([(-23, py), (23, py)], 5, "#D9A35F"), o=1.8)
    x = -30 + 300 * u
    h = max(0.0, math.sin(math.pi * min(1, max(0, (u - .2) / .6))))
    dx = max(-92, min(92, x - 120))
    gy = C + math.sqrt(max(0, R_FEET ** 2 - dx * dx))
    y = min(gy, 212) - 62 * h
    if u < .2 or u > .8:
        y -= 5 * abs(math.sin(TAU * 5 * u))
    pen = FlatPen(ov, 1.0, x, y, 16 * math.cos(math.pi * min(1, max(0, (u - .2) / .6))) if 0 < h else 0)
    fc, wool = ("#4A3D50", "#FFFFFF") if n < 2 else ("#F2A84E", "#FFFFFF")
    sp = 7 * h
    for hx, q in ((-15, -1), (-8, -1), (9, 1), (16, 1)):
        grp(pen, L, B([(hx, -12), (hx + q * sp, -2)], 5, fc), o=1.6)
    grp(pen, L, *[E(20 * math.cos(TAU * i / 8), -25 + 12 * math.sin(TAU * i / 8), 9.5, 9, wool) for i in range(8)], E(0, -25, 20, 13, wool))
    grp(pen, L, E(27, -31, 11, 12, fc), o=1.8)
    if n == 2:                                                   # Moment mal, das ist doch ...
        grp(pen, L, E(20, -43, 5, 5, fc), E(33, -43, 5, 5, fc), o=1.6)
        grp(pen, None, E(20, -43, 2.8, 2.8, "#F9A9B5"), E(33, -43, 2.8, 2.8, "#F9A9B5"), E(31, -26, 7, 5.5, "#FFF0D6"), E(36, -29, 2, 1.6, "#F2788C"))
    else:
        grp(pen, L, E(17, -34, 6, 3.4, fc, -25), o=1.4)
        grp(pen, None, E(24, -41, 7, 5, wool), E(30, -41, 5, 4.4, wool))
    pen.ell(28, -33, 3.4, 3.8, hexc("#FFFFFF"))
    pen.ell(29, -33, 1.9, 2.2, hexc("#1B1B22"))
    if .12 < u < .92:
        txt(ov, 120, 92, ("1", "2", "Hä?")[n], (34, 34, 26)[n], "#FFE9A8", "#1A2140")


def draw_monkey(ov, t):
    L, F, SK = "#3B2110", "#9A5F33", "#F0C493"
    a = 27 * math.sin(TAU * t)
    pen = FlatPen(ov, 1.02, 120, 22, a)                           # Drehpunkt = oberste Sprosse
    k = 7 * math.sin(TAU * t - 1)
    v = math.cos(TAU * t)
    grp(pen, L, B(curve((-14, 122), (-44, 132 + k), (-42, 100 + k), 8), 6, F), o=2)
    for s in (-1, 1):
        grp(pen, L, B([(s * 9, 124), (s * 15 + k, 142), (s * 10 + k * 1.6, 155)], 9, F), E(s * 10 + k * 1.6 + 3, 157, 7.5, 5, SK), o=2)
    grp(pen, L, B([(3, 4), (9, 48), (12, 92)], 9, F), E(1, 2, 6.5, 6.5, SK))
    grp(pen, L, E(0, 108, 20, 24, F))
    grp(pen, None, E(2, 112, 13, 16, SK))
    grp(pen, L, E(-25, 71, 8.5, 8.5, F), E(25, 71, 8.5, 8.5, F), E(0, 70, 24, 22, F))
    grp(pen, None, E(-25, 71, 5, 5, SK), E(25, 71, 5, 5, SK), E(-8, 66, 10, 10.5, SK), E(8, 66, 10, 10.5, SK), E(0, 79, 16, 10.5, SK))
    for s in (-1, 1):
        if abs(v) > .35:
            pen.ell(s * 8, 66, 3.4, 4, hexc("#1B1B22"))
            pen.ell(s * 8 + 1, 64.6, 1.2, 1.4, hexc("#FFFFFF"))
        else:
            pen.arc(s * 8, 68, 4, 200, 340, hexc("#1B1B22"), 2)
    grp(pen, None, E(-2.4, 74, 1.3, 1, L), E(2.4, 74, 1.3, 1, L))
    grp(pen, L, G([(-8, 79), (8, 79), (4, 87), (-4, 87)], "#8C2F39"), o=1.2)
    hx, hy = -43, 96 + 8 * math.sin(TAU * 2 * t)                 # Banane wird geschwenkt
    grp(pen, "#7A5A00", B(curve((hx - 7, hy - 23), (hx - 14, hy - 6), (hx + 6, hy + 5), 8), 8, "#FFD93B"), o=1.8)
    grp(pen, None, E(hx - 7, hy - 25, 2.4, 2.4, "#5C3A10"))
    grp(pen, L, B([(-15, 98), (-31, 104), (hx, hy)], 8, F), E(hx, hy, 5.6, 5.6, SK), o=2)


GUESTS2 = {
    "einhorn": lambda: rolling(W_PINK, draw_unicorn, "einhorn_galoppiert.gif", frames=15, legs=2, delay=65),
    "kuh": lambda: still(W_SPACE, draw_cow, "kuh_entfuehrt.gif", 24, 90),
    "roboter": lambda: still(W_DISCO, draw_robot, "roboter_tanzt.gif", 24, 80),
    "geist": lambda: still(W_GHOST, draw_ghost, "geist_erschrickt.gif", 30, 90),
    "pizza": lambda: rolling(W_JUNGLE, draw_pizza, "pizza_rollt.gif", frames=15, delay=65),
    "flamingo": lambda: rolling(W_SAND, draw_flamingo, "flamingo_joggt.gif", frames=16, legs=2, delay=60),
    "krabbe": lambda: still(W_SAND, draw_crab, "krabbe_tanzt.gif", 20, 90, 48),
    "schildkroete": lambda: still(W_BLUE, draw_turtle, "schildkroete_skatet.gif", 28, 65),
    "oma": lambda: rolling(W_OFFICE, draw_granny, "oma_rast.gif", frames=15, legs=3, delay=50),
    "sushi": lambda: rolling(WHEEL_MINT, draw_sushi, "sushi_fluechtet.gif", frames=16, legs=2, delay=60),
    "klopapier": lambda: rolling(W_BLUE, draw_paper, "klopapier_rennt.gif", frames=15, legs=2, delay=65),
    "kaktus": lambda: still(W_SAND, draw_cactus, "kaktus_kuschelt.gif", 36, 95),
    "goldfisch": lambda: still(W_ICE, draw_fish, "goldfisch_taucht.gif", 28, 90),
    "flieger": lambda: still(W_SKY, draw_plane, "hami_fliegt.gif", 28, 70),
    "gehirn": lambda: rolling(WHEEL_MINT, draw_brain, "gehirn_joggt.gif", frames=16, legs=2, delay=60),
    "schafe": lambda: still(W_NIGHT, draw_sheep, "schafe_springen.gif", 42, 80),
    "akku": lambda: rolling(WHEEL_BERRY, draw_battery, "akku_verzweifelt.gif", frames=15, legs=2, delay=70),
    "affe": lambda: still(W_JUNGLE, draw_monkey, "affe_schaukelt.gif", 26, 70),
}
