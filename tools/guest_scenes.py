"""
DiGi Hami - Gastlaeufer: es muss nicht immer ein Hamster sein.
Katze, Dino, Dackel, Faultier, Waschmaschine, Pinguin, Raketenschnecke,
Toast und ein Montag im Buero. Landen in extras/ und damit in der Galerie.
Wird von make_gifs.py importiert.
"""
import math
import random

from PIL import Image, ImageDraw

from make_gifs import S, W, C, OUTLINE, R_FEET, R_TRACK, Pen, hexc, place, on_track, finish, save_gif, \
    background, wheel_back, wheel_rungs, star, font, hamster_side, leg_pos, FUR_GOLD, WHEEL_AMBER, WHEEL_MINT, \
    WHEEL_BERRY

TAU = 2 * math.pi
X = "../../extras/"


def wheel(bg, band, rung, line, spoke, rim):
    return dict(bg_in=bg, bg_out=bg, band=band, rung=rung, rung_l=line, spoke=spoke, spoke_l=line, hub=rung,
                rim=rim, bokeh=None)


W_BLUE = wheel("#DCEBFA", "#2F6DB0", "#A9D2F7", "#173A63", "#5E9FDC", "#3E82C8")
W_JUNGLE = wheel("#FFF0C9", "#4E8B3A", "#C6E48B", "#26491B", "#7DB85A", "#5E9E46")
W_ICE = wheel("#CFEBFA", "#6FB7DE", "#FFFFFF", "#2B6389", "#A5D8F0", "#83C6E8")
W_SPACE = wheel("#1B1F47", "#4B3F9E", "#B7A8FF", "#120F2E", "#6F60C9", "#5A4CB5")
W_STEEL = wheel("#D9E3EA", "#7B8A96", "#E8EEF2", "#39444D", "#A9B7C1", "#92A1AC")
W_OFFICE = wheel("#EEF0F2", "#59636E", "#C3CBD3", "#2A3037", "#8C97A2", "#6C7782")


class BentPen(Pen):
    """Zeichnet direkt ins Bild, x laeuft auf der Laufflaeche entlang (alles biegt sich mit dem Rad)."""

    def __init__(self, img, k, theta):
        self.k, self.img, self.dr, self.th = k, img, ImageDraw.Draw(img), math.radians(theta)

    def P(self, x, y):
        a, r = self.th + x * self.k / R_FEET, R_FEET + y * self.k
        return (C + r * math.sin(a)) * S, (C + r * math.cos(a)) * S

    def ell(self, cx, cy, rx, ry, col, grow=0.0, angle=0):
        rx, ry = rx + grow, ry + grow
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        self.dr.polygon([self.P(cx + rx * math.cos(u) * ca - ry * math.sin(u) * sa,
                                cy + rx * math.cos(u) * sa + ry * math.sin(u) * ca)
                         for u in (TAU * i / 40 for i in range(40))], fill=col)


# Bausteine: E = Ellipse, K = Kapsel (Bein/Arm), G = Vieleck, B = dicke Linie
def E(x, y, rx, ry, col, ang=0):
    return ("E", (x, y, rx, ry, ang), col)


def K(x0, y0, x1, y1, w, col):
    return ("B", ([(x0, y0), (x1, y1)], w), col)


def B(pts, w, col):
    return ("B", (pts, w), col)


def G(pts, col):
    return ("G", pts, col)


def grp(pen, line, *items, o=OUTLINE):
    """Gruppe mit gemeinsamem Umriss: erst alles in Linienfarbe, dann die Fuellungen."""
    for g in ((o, 0.0) if line else (0.0,)):
        for kind, a, col in items:
            c = hexc(line) if g else hexc(col)
            if kind == "E":
                pen.ell(a[0], a[1], a[2], a[3], c, grow=g, angle=a[4])
            elif kind == "B":
                pts, w = a
                for a_, b_ in zip(pts, pts[1:]):                # Stueck fuer Stueck: spitze Winkel sonst mit Zacken
                    pen.line([a_, b_], c, w + 2 * g)
                for (x, y) in pts:
                    pen.ell(x, y, w / 2 + g, w / 2 + g, c)
            else:
                P = [pen.P(*p) for p in a]
                pen.dr.polygon(P, fill=c)
                if g:
                    pen.dr.line(P + [P[0], P[1]], fill=c, width=int(2 * g * S * pen.k), joint="curve")


def curve(p0, p1, p2, n=10):
    return [((1 - u) ** 2 * p0[0] + 2 * u * (1 - u) * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * u * (1 - u) * p1[1] + u * u * p2[1]) for u in (i / n for i in range(n + 1))]


def eye(pen, x, y, r=5.0, look=0.0, white=True):
    if white:
        pen.ell(x, y, r, r * 1.08, hexc("#FFFFFF"))
        pen.ell(x + r * 0.28 + look, y, r * 0.58, r * 0.68, hexc("#1B1B22"))
        pen.ell(x + r * 0.45 + look, y - r * 0.3, r * 0.22, r * 0.22, hexc("#FFFFFF"))
    else:
        pen.ell(x, y, r, r * 1.08, hexc("#1B1B22"))
        pen.ell(x + r * 0.3, y - r * 0.35, r * 0.36, r * 0.36, hexc("#FFFFFF"))


def rolling(theme, draw, name, frames=18, legs=3, rot=60, delay=55, colors=64):
    """Standardszene: Rad dreht sich, draw(ov, t, phase) malt den Laeufer."""
    imgs = []
    for f in range(frames):
        t = f / frames
        img = background(theme)
        wheel_back(img, theme, rot * t)
        wheel_rungs(img, theme, rot * t)
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw(ov, t, TAU * legs * t)
        imgs.append(finish(img, ov, wheel_aa=False))
    return save_gif(imgs, [delay] * frames, X + name, colors=colors, vivid="exact")


def speedlines(ov, t, n=5, col=(255, 255, 255, 210)):
    d = ImageDraw.Draw(ov)
    for j in range(n):
        p = (t * 3 + j * 0.37) % 1
        x, y, ln = 78 - 46 * p, 128 + j * 14, 16 + 14 * ((j * 7) % 3)
        d.rounded_rectangle([(x - ln) * S, (y - 1.5) * S, x * S, (y + 1.5) * S], radius=2 * S, fill=col)


# ---------------------------------------------------------------------------
def draw_cat(ov, t, ph):
    L, F, D, CR, PK = "#33303B", "#8E93A3", "#666B7C", "#F4F1EC", "#F49AA6"
    th = 57 + 7 * math.sin(TAU * 2 * t)                       # Laserpunkt zappelt
    x, y = on_track(th, R_FEET - 3)
    d = ImageDraw.Draw(ov)
    for r, c in ((9, (255, 60, 60, 90)), (5, (255, 30, 40, 255)), (2, (255, 220, 220, 255))):
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=c)
    pen = Pen(1.14)

    def leg(hx, p, col):
        fx, fy = leg_pos(p, hx, 13, 9)
        grp(pen, L, K(hx, -22, fx, fy - 4, 9, col), E(fx + 2.5, fy - 3, 6.5, 3.8, CR))
    leg(18, ph + math.pi, D)
    leg(-28, ph + 0.4, D)
    w = 8 * math.sin(ph)
    grp(pen, L, B(curve((-36, -34), (-66, -38 + w), (-56, -78 + w), 9), 8, F))
    grp(pen, L, E(-4, -33, 38, 18, F), E(34, -50, 21, 18.5, F),
        G([(18, -60), (18, -84), (34, -68)], F), G([(36, -68), (50, -83), (51, -58)], F))
    for sx in (-22, -9, 4):
        grp(pen, None, G([(sx - 3, -51), (sx + 4, -51), (sx + 1, -37)], D))
    grp(pen, None, G([(22, -66), (21, -77), (30, -69)], PK), G([(41, -69), (48, -76), (48, -64)], PK))
    grp(pen, None, E(43, -42, 11, 7.5, CR), E(2, -21, 26, 5.5, CR), E(47, -46, 2.6, 2, PK))
    eye(pen, 31, -53, 5.6, 0.8)
    eye(pen, 46, -53, 5.0, 0.8)
    pen.arc(45, -42, 3, 20, 160, hexc(L), 1.3)
    for a in (-3, 1, 5):
        pen.line([(50, -42 + a * 0.4), (64, -43 + a * 1.4)], hexc(L), 0.8)
    leg(24, ph, F)
    leg(-22, ph + math.pi + 0.4, F)
    x, y = on_track(-8)
    place(ov, pen.img, 1.14, x, y, -8)


def draw_dino(ov, t, ph):
    L, F, D, CR = "#1F3D22", "#6CBF5B", "#4C9A42", "#E9F5C4"
    d = ImageDraw.Draw(ov)
    # Donut an der Angel: immer knapp ausser Reichweite
    sw = 4 * math.sin(TAU * t)
    hx, hy = 199 + sw, 100
    pen = Pen(1.14)
    dy = -2.5 * abs(math.sin(ph))

    def leg(hx_, p, col):
        fx, fy = leg_pos(p, hx_, 15, 11)
        kx, ky = (hx_ + fx) / 2 + 7, -17 + dy * 0.5 + fy * 0.5
        grp(pen, L, E(hx_, -30 + dy, 11, 13, col), B([(hx_, -28 + dy), (kx, ky), (fx, fy - 5)], 8, col),
            E(fx + 5, fy - 3.4, 9, 4, col))
    leg(-8, ph + math.pi, D)
    w = 5 * math.sin(ph)
    tail = [(-22, -46 + dy), (-74, -52 + dy + w), (-20, -26 + dy)]
    # Zacken
    for (zx, zy) in ((-33, -52), (-20, -61), (-8, -73)):
        grp(pen, L, G([(zx - 7, zy + 6 + dy), (zx - 6, zy - 8 + dy), (zx + 7, zy + dy)], "#F2A63C"))
    grp(pen, L, G(tail, F), E(-6, -45 + dy, 25, 21, F, -25), E(10, -66 + dy, 14, 18, F, 15),
        E(18, -92 + dy, 19, 16, F), E(36, -89 + dy, 19, 11.5, F))
    grp(pen, None, E(2, -42 + dy, 12, 14, CR, -20), E(12, -61 + dy, 7, 13, CR, 12))
    mo = 3 + 2.5 * math.sin(ph)                                # schnappt nach dem Donut
    grp(pen, L, G([(26, -82 + dy), (54, -84 + dy), (46, -76 + mo + dy), (28, -76 + dy)], "#A3323B"), o=1.4)
    for zx in (33, 40, 47):
        grp(pen, None, G([(zx - 3, -83.5 + dy), (zx + 3, -83.5 + dy), (zx, -78.5 + dy)], "#FFFFFF"))
    eye(pen, 23, -97 + dy, 6)
    pen.ell(50, -93 + dy, 1.4, 1.4, hexc(L))
    leg(-2, ph, F)
    for (ax, q) in ((18, 0), (23, 1.5)):                       # winzige Aermchen
        a = 9 * math.sin(ph * 2 + q)
        grp(pen, L, B([(ax, -58 + dy), (ax + 9, -56 + dy), (ax + 14, -62 + dy + a * 0.5)], 4.4, F), o=1.8)
    x, y = on_track(-8)
    place(ov, pen.img, 1.14, x, y, -6)
    d = ImageDraw.Draw(ov)
    d.line([199 * S, 54 * S, hx * S, (hy - 8) * S], fill=hexc("#5B4630"), width=int(1.6 * S))
    r = 13
    d.ellipse([(hx - r - 2) * S, (hy - r - 2) * S, (hx + r + 2) * S, (hy + r + 2) * S], fill=hexc("#7A4A22"))
    d.ellipse([(hx - r) * S, (hy - r) * S, (hx + r) * S, (hy + r) * S], fill=hexc("#FF7FB0"))
    d.ellipse([(hx - 5.5) * S, (hy - 5.5) * S, (hx + 5.5) * S, (hy + 5.5) * S], fill=hexc("#7A4A22"))
    d.ellipse([(hx - 4) * S, (hy - 4) * S, (hx + 4) * S, (hy + 4) * S], fill=hexc("#FFF0C9"))
    for i, c in enumerate(("#FFFFFF", "#FFE14D", "#4DD0E1", "#FFFFFF", "#FFE14D", "#4DD0E1", "#FFFFFF")):
        a = i * TAU / 7
        px, py = hx + 9.4 * math.cos(a), hy + 9.4 * math.sin(a)
        d.line([(px - 1.6) * S, py * S, (px + 1.6) * S, (py + 1.2) * S], fill=hexc(c), width=int(1.7 * S))


def draw_dackel(ov, t, ph):
    """Einmal rund ums Rad und immer dem eigenen Schwanz hinterher."""
    L, F, D, CR = "#3A1D0E", "#A85B2A", "#7C3F1A", "#E3A468"
    pen = BentPen(ov, 1.0, -8)
    circ = TAU * R_FEET
    rear = -circ + 118                                        # Hinterteil, von vorne gesehen
    body = [(rear + (4 - rear) * i / 70, -29 + 1.3 * math.sin(ph + i * TAU / 14)) for i in range(71)]

    def leg(hx, p, col):
        fx, fy = leg_pos(p, hx, 8, 6)
        grp(pen, L, K(hx, -20, fx, fy - 4, 9, col), E(fx + 2.5, fy - 3.2, 6.5, 3.8, CR))
    for hx in (2, rear + 2):
        leg(hx - 5, ph + math.pi, D)
    w = 9 * math.sin(ph * 2)
    grp(pen, L, B(curve((rear - 6, -34), (rear - 20, -40), (rear - 27, -50 + w), 8), 6, F))
    grp(pen, L, B(body, 27, F), E(rear + 2, -29, 17, 15, F), E(18, -46, 17, 15, F), G([(20, -57), (56, -44), (56, -36), (22, -33)], F))
    grp(pen, None, B([(x, y + 9) for x, y in body[2:-3]], 5, CR))
    grp(pen, None, G([(26, -40), (55, -40), (55, -36.5), (26, -34)], CR))
    grp(pen, L, E(56, -43, 4.4, 4, "#2A1A16"), o=0.8)
    tg = 2 * math.sin(ph)
    grp(pen, L, E(40, -29 + tg, 4, 7, "#F2788C", 15), o=1.4)
    eye(pen, 27, -51, 5, 0.6)
    fl = 7 * math.sin(ph + 0.6)
    grp(pen, L, E(9, -40 - fl * 0.5, 7.5, 14, D, 25 + fl * 2))
    # Halsband
    grp(pen, L, B([(3, -44), (5, -20)], 4.5, "#E53935"), E(7, -16, 3.6, 3.6, "#FFD23F"), o=1.2)
    for hx in (2, rear + 2):
        leg(hx, ph, F)


def draw_snail(ov, t, ph):
    L, F, D = "#3B2A4A", "#F2C98A", "#D9A35F"
    speedlines(ov, t, 5, (190, 200, 255, 220))
    pen = Pen(1.14)
    j = 1.2 * math.sin(ph * 2)
    grp(pen, L, B(curve((-52, -5), (0, -3), (34, -7), 8), 10, F), B(curve((30, -8), (48, -12), (44, -38), 8), 14, F),
        E(45, -40, 12, 11, F))
    for (sx, ex) in ((41, 33), (49, 43)):                       # Fuehler wehen nach hinten
        grp(pen, L, B(curve((sx, -48), (sx + 3, -62), (ex, -69 + j), 6), 3.4, F), o=1.6)
        grp(pen, L, E(ex, -72 + j, 5.6, 5.6, "#FFFFFF"), o=1.6)
        pen.ell(ex + 2.4, -72 + j, 3.0, 3.4, hexc("#1B1B22"))
    grp(pen, L, E(51, -35, 3.6, 4.6, "#8C2F39"), o=1.2)          # "Aaaah!"
    grp(pen, L, E(-6, -34 + j * .4, 29, 27, "#E5637F"))
    pts = [(-6 + (25 - 23 * i / 44) * math.cos(i * 0.32), -34 + j * .4 + (23 - 21 * i / 44) * math.sin(i * 0.32))
           for i in range(45)]
    pen.line(pts, hexc("#A83355"), 3)
    # Rakete obendrauf
    fl = 20 + 9 * math.sin(ph * 3) + 4 * math.cos(ph * 2)
    ry = -71 + j
    full, pen = pen, Pen(1.14)
    grp(pen, None, G([(-37, ry - 8), (-39 - fl, ry), (-37, ry + 8)], "#FF7A1A"),
        G([(-37, ry - 4.5), (-38 - fl * .55, ry), (-37, ry + 4.5)], "#FFE45C"))
    grp(pen, L, G([(-34, ry - 8), (-44, ry - 18), (-20, ry - 9)], "#E53935"),
        G([(-34, ry + 7), (-44, ry + 15), (-20, ry + 8)], "#E53935"),
        G([(12, ry - 9), (30, ry), (12, ry + 9)], "#E53935"), G([(-36, ry - 9), (13, ry - 9), (13, ry + 9), (-36, ry + 9)], "#F3F4F8"))
    grp(pen, L, E(1, ry, 4.6, 4.6, "#5BC8F5"), o=1.6)
    grp(pen, L, B([(-20, ry - 8), (-20, ry + 12)], 2.4, "#8A6B4A"), o=0.8)
    dx = int(-13 * S * 1.14)
    full.img.alpha_composite(pen.img.transform(pen.img.size, Image.AFFINE, (1, 0, -dx, 0, 1, 0)))
    pen = full
    x, y = on_track(-2)
    place(ov, pen.img, 1.14, x, y, -2)


def draw_toast(ov, t, ph):
    L, CRUST, IN = "#4A2A12", "#B8702E", "#F7DDA8"
    ham = hamster_side(0.72, FUR_GOLD, phase=ph, amp=11, lift=8, bob=2, mouth_open=True, ear_back=True, eye_style="open")
    x, y = on_track(-37)
    place(ov, ham, 0.72, x, y, -37)
    pen = Pen(1.0)
    dy = -4 * abs(math.sin(ph))

    def leg(hx, p):
        fx, fy = leg_pos(p, hx, 13, 11)
        grp(pen, L, B([(hx, -24 + dy), ((hx + fx) / 2 + 5, -13 + fy * .4), (fx, fy - 4)], 3.6, L), o=0)
        grp(pen, L, E(fx + 4, fy - 3.4, 8, 4, "#E53935"), o=1.6)
    leg(-6, ph + math.pi)
    a = 14 * math.sin(ph)
    grp(pen, None, B([(-24, -48 + dy), (-36, -56 + dy - a * .4), (-42, -70 + dy + a)], 3.6, L), E(-42, -72 + dy + a, 5, 5, L))

    def bread(m, c):
        return [G([(-26 + m, -72 + dy), (26 - m, -72 + dy), (24 - m, -22 - m + dy), (-24 + m, -22 - m + dy)], c),
                E(-15, -75 + dy, 15 - m, 13 - m, c), E(15, -75 + dy, 15 - m, 13 - m, c), E(0, -76 + dy, 16 - m, 11 - m, c)]
    grp(pen, L, *bread(0, CRUST))
    grp(pen, None, *bread(4.5, IN))
    grp(pen, "#D9A400", G([(-13, -83 + dy), (6, -85 + dy), (8, -73 + dy), (-11, -71 + dy)], "#FFE45C"), o=1.2)  # Butter
    # Angstblick nach hinten
    for ex in (-9, 9):
        pen.ell(ex, -58 + dy, 7, 7.6, hexc(L))
        pen.ell(ex, -58 + dy, 5.8, 6.4, hexc("#FFFFFF"))
        pen.ell(ex - 2.8, -57 + dy, 2.6, 2.9, hexc("#1B1B22"))
    grp(pen, L, E(0, -40 + dy, 7, 5.5 + 1.4 * math.sin(ph * 2), "#8C2F39"), o=1.6)
    leg(6, ph)
    grp(pen, None, B([(24, -48 + dy), (37, -54 + dy + a * .4), (42, -68 + dy - a)], 3.6, L), E(42, -70 + dy - a, 5, 5, L))
    for q in range(3):                                         # Kruemel fliegen
        p = (t * 3 + q / 3) % 1
        pen.ell(-28 - 26 * p, -26 - 22 * math.sin(math.pi * p) + q * 5, 2, 1.7, hexc(CRUST))
    x, y = on_track(25)
    place(ov, pen.img, 1.0, x, y, 25)


def draw_office(ov, t, ph):
    L, SUIT, SD, SKIN = "#23272E", "#4A6FA5", "#34517C", "#F3C7A1"
    pen = Pen(1.2)
    dy = -3 * abs(math.sin(ph))

    def leg(p, col):
        fx, fy = leg_pos(p, -2, 19, 13)
        grp(pen, L, B([(-2, -36 + dy), ((fx - 2) / 2 + 6, -20 + fy * .5), (fx, fy - 6)], 9, col), E(fx + 4, fy - 3.6, 8.5, 4, "#2B2B30"), o=2)

    def arm(p, col, case):
        a = math.sin(p)
        hx, hy = 4 + 22 * a, -44 + dy - 5 * abs(a)
        if case:
            grp(pen, L, G([(hx - 15, hy + 5), (hx + 15, hy + 5), (hx + 15, hy + 25), (hx - 15, hy + 25)], "#9A5B2E"), o=2)
            grp(pen, None, G([(hx - 15, hy + 12), (hx + 15, hy + 12), (hx + 15, hy + 14), (hx - 15, hy + 14)], "#6E3E1C"), E(hx, hy + 13, 2.6, 2.6, "#FFD23F"))
        grp(pen, L, B([(0, -66 + dy), (hx * .4 - 4, -52 + dy), (hx, hy)], 8, col), E(hx, hy + 1, 4.8, 4.8, SKIN), o=2)
    leg(ph + math.pi, SD)
    arm(ph, SD, True)
    grp(pen, L, B([(4, -84 + dy), (2, -72 + dy)], 11, SKIN))
    grp(pen, L, B([(1, -66 + dy), (-1, -42 + dy)], 26, SUIT))
    grp(pen, None, G([(2, -78 + dy), (10, -76 + dy), (11, -58 + dy)], "#FFFFFF"))
    w = 6 * math.sin(ph * 2)                                    # Krawatte weht
    grp(pen, L, B(curve((8, -74 + dy), (-10, -76 + dy), (-31, -72 + dy + w), 7), 5, "#E53935"), o=1.6)
    leg(ph, SUIT)
    grp(pen, L, E(8, -95 + dy, 17, 18, SKIN), E(25, -92 + dy, 4.5, 3.6, SKIN), E(-6, -93 + dy, 4, 5, SKIN))
    grp(pen, L, E(2, -110 + dy, 12, 6.5, "#5B3A22", -12), E(14, -111 + dy, 9, 5.5, "#5B3A22", 12), E(-6, -103 + dy, 5, 8, "#5B3A22", 20), o=1.8)
    grp(pen, None, E(2, -110 + dy, 12, 6.5, "#5B3A22", -12), E(14, -111 + dy, 9, 5.5, "#5B3A22", 12), E(-6, -103 + dy, 5, 8, "#5B3A22", 20))
    for ex in (10, 20):                                        # muede Augen
        pen.ell(ex, -96 + dy, 4.4, 4.6, hexc("#FFFFFF"))
        pen.ell(ex + 1, -95 + dy, 2.2, 2.4, hexc("#1B1B22"))
        pen.dr.rectangle([*pen.P(ex - 4.8, -101.5 + dy), *pen.P(ex + 4.8, -96.5 + dy)], fill=hexc("#E0AE86"))
        pen.arc(ex, -92 + dy, 4, 20, 160, hexc("#B98A95"), 1.4)
    pen.arc(16, -80 + dy, 5, 200, 340, hexc(L), 1.8)
    arm(ph + math.pi, SUIT, False)
    p = (t * 2) % 1                                            # Schweisstropfen
    pen.ell(-14 - 12 * p, -104 - 8 * math.sin(math.pi * p) + dy, 2.4, 3.2, hexc("#4FB7F0"))
    x, y = on_track(0)
    place(ov, pen.img, 1.2, x, y, 0)


# ---------------------------------------------------------------------------
def scene_sloth(name="faultier_chillt.gif", frames=30, delay=110):
    L, F, D, CR = "#3D2E22", "#A38A6D", "#7F6950", "#EBDCC3"
    imgs = []
    fnt = font(13)
    for f in range(frames):
        t = f / frames
        sw = 0                                                  # hier bewegt sich nichts. Auch das Rad nicht.
        img = background(W_JUNGLE)
        wheel_back(img, W_JUNGLE, sw)
        wheel_rungs(img, W_JUNGLE, sw)
        # Faultier haengt an den oberen Sprossen; Ebene dreht sich um die Nabe mit
        pen = Pen(1.0)
        pen.P = lambda x, y: (x * S, y * S)
        breath = 1.2 * math.sin(TAU * 2 * t)
        for (gx, hx) in ((84, 82), (148, 154)):                 # hintere Arme/Beine
            grp(pen, L, B(curve((gx + 10, 21), (gx + 3, 60), (hx + 8, 88), 8), 11, D))
        grp(pen, L, E(122, 98 + breath, 47, 25 + breath, F, 4))
        grp(pen, None, E(124, 90 + breath, 34, 13, CR, 4))
        for (gx, hx) in ((66, 82), (166, 156)):
            grp(pen, L, B(curve((gx, 27), (gx - 5, 62), (hx, 94 + breath), 8), 12, F))
            for c in (-4.5, 0, 4.5):                             # Krallen um die Sprosse
                grp(pen, L, B([(gx + c, 25), (gx + c, 16)], 2.4, "#F6EBD2"), o=1)
        hy = 116 + breath
        grp(pen, L, E(72, hy, 25, 23, F))
        grp(pen, None, E(72, hy + 2, 20, 16.5, CR))
        for s_ in (-1, 1):                                      # Augenflecken
            grp(pen, None, E(72 + s_ * 10, hy, 7.5, 4.6, D, s_ * 22))
        op = 1.0 if 0.35 < t < 0.55 else 0.0                    # macht EINMAL kurz die Augen auf
        for s_ in (-1, 1):
            if op:
                pen.ell(72 + s_ * 9, hy - 1, 3.0, 3.2, hexc("#17130F"))
                pen.ell(72 + s_ * 9 + 1, hy - 2, 1.1, 1.1, hexc("#FFFFFF"))
            else:
                pen.arc(72 + s_ * 9, hy - 3, 3.4, 20, 160, hexc("#17130F"), 1.6)
        grp(pen, None, E(72, hy + 5, 4, 2.8, "#4A3528"))
        pen.arc(72, hy + 6, 7.5, 25, 155, hexc(L), 1.7)
        lay = pen.img.crop((0, 0, W * S, W * S)).rotate(-sw, resample=Image.BICUBIC)
        img.alpha_composite(lay)
        if 0.35 < t < 0.8:
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([82 * S, 156 * S, 174 * S, 184 * S], radius=12 * S, fill=hexc("#FFFFFF"), outline=hexc(L), width=int(2 * S))
            d.polygon([88 * S, 158 * S, 78 * S, 143 * S, 102 * S, 158 * S], fill=hexc("#FFFFFF"))
            d.line([88 * S, 157 * S, 78 * S, 143 * S, 102 * S, 157 * S], fill=hexc(L), width=int(2 * S))
            d.text((128 * S, 170 * S), "Gleich …" if t < 0.6 else "Morgen.", font=fnt, fill=hexc(L), anchor="mm")
        imgs.append(finish(img))
    return save_gif(imgs, [delay] * frames, X + name, colors=64, vivid="exact")


def scene_washer(name="waschmaschine.gif", frames=20, delay=100):
    L = "#2C3A45"
    rnd = random.Random(4)
    bub = [(rnd.uniform(40, 200), rnd.random(), rnd.uniform(2.5, 6)) for _ in range(7)]
    imgs = []

    def sock(pen, c1, c2):
        grp(pen, L, G([(-8, -22), (8, -22), (8, 4), (20, 9), (20, 19), (-2, 19), (-8, 10)], c1), E(17, 14, 7, 5.5, c1), E(-1, 12, 8, 7.5, c1), o=2)
        grp(pen, None, G([(-8, -22), (8, -22), (8, -16), (-8, -16)], c2), G([(-8, -9), (8, -9), (8, -4), (-8, -4)], c2), E(18, 14, 5, 4.6, c2))

    def pants(pen):
        grp(pen, L, G([(-22, -14), (22, -14), (25, 14), (5, 16), (0, 4), (-5, 16), (-25, 14)], "#FFFFFF"), o=2)
        grp(pen, None, G([(-22, -14), (22, -14), (22, -9), (-22, -9)], "#FF7F9F"))
        for (x, y) in ((-14, 0), (13, 0), (0, -3), (-17, 9), (18, 9)):
            grp(pen, None, E(x - 1.5, y, 2.2, 2.2, "#E53950"), E(x + 1.5, y, 2.2, 2.2, "#E53950"), G([(x - 3.4, y + 1), (x + 3.4, y + 1), (x, y + 5)], "#E53950"))
    items = [(lambda p: sock(p, "#E5534B", "#FFE08A"), 0), (pants, 2.1), (lambda p: sock(p, "#5B8DEF", "#FFFFFF"), 4.2)]
    for f in range(frames):
        t = f / frames
        img = background(W_STEEL)
        wheel_back(img, dict(W_STEEL, hub="#C9D4DB"), 60 * t)
        wheel_rungs(img, W_STEEL, 60 * t)
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        for fn, ph in items:
            a = ph + TAU * t                                    # im Uhrzeigersinn, oben faellt es durch
            r = 62 - 20 * max(0, math.cos(a - 0.9)) ** 2
            x, y = C - r * math.sin(a), C + r * math.cos(a)
            pen = Pen(1.15)
            pen.P = lambda px, py, n=pen.img.size[0]: (n / 2 + px * S * 1.15, n / 2 + py * S * 1.15)
            fn(pen)
            lay = pen.img.rotate(-math.degrees(TAU * t) + ph * 50, resample=Image.BICUBIC)
            n = lay.size[0]
            tmp = Image.new("RGBA", ov.size, (0, 0, 0, 0))
            tmp.paste(lay, (int(x * S - n / 2), int(y * S - n / 2)))
            ov.alpha_composite(tmp)
        # Wasser: halb durchsichtig, nur innerhalb der Trommel
        lvl = lambda x: 166 + 4 * math.sin(TAU * (x / 80 + t * 2)) + 2 * math.sin(TAU * (x / 43 - t))
        water = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        dw = ImageDraw.Draw(water)
        pts = [(x * S, lvl(x) * S) for x in range(0, 241, 4)]
        dw.polygon(pts + [(240 * S, 240 * S), (0, 240 * S)], fill=(86, 178, 232, 165))
        dw.line(pts, fill=(255, 255, 255, 255), width=int(2.6 * S))
        for bx, bp, br in bub:
            p = (bp + t) % 1
            y = 216 - 46 * p
            bx += 3 * math.sin(TAU * 2 * p)
            dw.ellipse([(bx - br) * S, (y - br) * S, (bx + br) * S, (y + br) * S], outline=(255, 255, 255, 255), width=int(1.4 * S))
        mask = Image.new("L", ov.size, 0)
        ImageDraw.Draw(mask).ellipse([(C - R_TRACK + 1.6) * S, (C - R_TRACK + 1.6) * S, (C + R_TRACK - 1.6) * S, (C + R_TRACK - 1.6) * S], fill=255)
        ov.alpha_composite(Image.composite(water, Image.new("RGBA", ov.size, (0, 0, 0, 0)), mask))
        # Quietscheente bleibt voellig entspannt
        pen = Pen(1.0)
        grp(pen, "#8A5A00", E(0, -12, 24, 13, "#FFD83D"), G([(-20, -17), (-32, -26), (-14, -22)], "#FFD83D"), E(13, -32, 13.5, 13, "#FFD83D"))
        grp(pen, "#8A5A00", G([(24, -34), (37, -30), (24, -26)], "#FF8A1F"), E(-4, -13, 11, 6, "#F5C21B"), o=1.6)
        eye(pen, 17, -35, 3.2, white=False)
        dx = 120 + 9 * math.sin(TAU * t)
        slope = math.degrees(math.atan((lvl(dx + 14) - lvl(dx - 14)) / 28))
        place(ov, pen.img, 1.0, dx, lvl(dx) + 5, -slope)
        imgs.append(finish(img, ov, wheel_aa=False))
    return save_gif(imgs, [delay] * frames, X + name, colors=48, vivid="exact")


def scene_penguin(name="pinguin_rutscht.gif", frames=32, delay=60):
    """Halfpipe auf dem Bauch."""
    L, BK, CR, OR = "#1C2430", "#36455C", "#FFFFFF", "#FF9A2E"
    rnd = random.Random(9)
    snow = [(rnd.uniform(24, 216), rnd.random(), rnd.uniform(1.2, 2.4)) for _ in range(14)]
    imgs = []
    for f in range(frames):
        t = f / frames
        img = background(W_ICE)
        wheel_back(img, W_ICE, 0)
        wheel_rungs(img, W_ICE, 0)
        d = ImageDraw.Draw(img)
        for (x, p, r) in snow:
            y = 20 + 200 * ((p + t) % 1)
            if (x - C) ** 2 + (y - C) ** 2 < 98 ** 2:
                d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=hexc("#FFFFFF"))
        th = 62 * math.sin(TAU * t)
        v = math.cos(TAU * t)
        pen = Pen(1.12)
        fw = 9 * math.sin(TAU * 4 * t)
        grp(pen, L, E(-44, -20, 9, 4.5, OR, 25), E(-43, -12, 9, 4.5, OR, 5))
        grp(pen, L, B([(6, -34), (-6, -48 - fw), (-17, -54 - fw)], 9, BK))
        grp(pen, L, E(-2, -20, 41, 19, BK), E(35, -36, 21, 20, BK))
        grp(pen, None, E(4, -13, 34, 10.5, CR), E(42, -32, 13, 12.5, CR), E(38, -40, 10, 8, CR))
        grp(pen, L, G([(52, -38), (68, -32), (52, -27)], OR), o=1.8)
        eye(pen, 41, -40, 4.4, white=False)
        pen.ell(36, -29, 4.6, 3, hexc("#F9A9B5"))
        ws = 5 * math.sin(TAU * 4 * t + 1)                      # Schal flattert
        grp(pen, L, B(curve((16, -34), (-2, -46), (-20, -42 + ws), 6), 7, "#E53935"), B([(17, -44), (20, -18)], 8, "#E53935"), o=2)
        grp(pen, L, B([(4, -14), (-10, -9), (-20, -10 + fw * .3)], 8, BK))
        if abs(v) > 0.45:                                       # Eisspritzer
            for q in range(4):
                pen.ell(-50 - 7 * q, -4 - ((f * 5 + q * 7) % 11), 2.4 - q * .3, 2.2 - q * .3, hexc("#FFFFFF"))
        lay = pen.img
        k = 1.12
        if v < 0:                                               # rueckwaerts gibt's nicht: umdrehen
            lay = lay.transpose(Image.FLIP_LEFT_RIGHT)          # Bodenpunkt liegt in der Mitte -> passt
        x, y = on_track(th)
        place(img, lay, k, x, y, th)
        if abs(v) < 0.3:
            ImageDraw.Draw(img).text((120 * S, 74 * S), "Juhuuu!", font=font(19), fill=hexc("#E53935"), anchor="mm",
                                     stroke_width=int(2 * S), stroke_fill=hexc("#FFFFFF"))
        imgs.append(finish(img))
    return save_gif(imgs, [delay] * frames, X + name, colors=64, vivid="exact")


GUESTS = {
    "katze": lambda: rolling(W_BLUE, draw_cat, "katze_jagt_laserpunkt.gif"),
    "dino": lambda: rolling(W_JUNGLE, draw_dino, "dino_will_donut.gif", legs=2, delay=60),
    "dackel": lambda: rolling(WHEEL_MINT, draw_dackel, "dackel_ohne_ende.gif", frames=12, legs=2, delay=75),
    "faultier": scene_sloth,
    "waschmaschine": scene_washer,
    "pinguin": scene_penguin,
    "schnecke": lambda: rolling(W_SPACE, draw_snail, "schnecke_mit_rakete.gif", rot=120, delay=45),
    "toast": lambda: rolling(WHEEL_BERRY, draw_toast, "toast_auf_der_flucht.gif"),
    "montag": lambda: rolling(W_OFFICE, draw_office, "montag_im_hamsterrad.gif", legs=2, delay=60),
}
