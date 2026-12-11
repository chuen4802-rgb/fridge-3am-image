#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A procedural flat illustration drawn with Python's standard library only
(zlib + struct for PNG encoding, math for geometry). Writes
/output/entry.png (1024x1024).

The joke, readable at thumbnail size: deep inside a dark fridge at 3 a.m.,
the leftovers are holding a secret meeting around a little table (a
container lid), a carton of milk stands guard in a helmet with a
flashlight, and a slice of cake hides in the corner with a fork stuck in
it, pretending it was never touched (note the bite taken out of it).
A pickle jar plays cards on the top shelf.

Deterministic: fixed constants only -- no randomness, no clock, no
network, no file reads. The PNG has no timestamps, so two runs produce
byte-identical output.
"""

import math
import struct
import zlib

W = H = 1024
S = 2  # supersampling factor: draw at 2048, downsample for smooth edges
DW, DH = W * S, H * S
OUT = "/output/entry.png"

buf = bytearray(DW * DH * 3)

# ---------------------------------------------------------------- palette
INK = (28, 32, 48)          # outlines / dark lines
WALL_TOP = (30, 46, 84)
WALL_BOT = (10, 16, 36)
SIDE_WALL = (15, 25, 52)
SHELF = (46, 62, 100)
SHELF_HI = (78, 100, 146)
GLOW = (255, 226, 150)      # fridge bulb light
CREAM = (242, 227, 194)     # tabletop lid
CREAM_DK = (201, 168, 106)
WOOD = (176, 138, 84)
WHITE = (248, 248, 244)
BOWL = (240, 238, 230)
SOUP = (232, 138, 60)
NOODLE = (214, 72, 60)
NOODLE_LID = (245, 240, 228)
LEAF = (93, 168, 93)        # green container
LEAF_DK = (63, 125, 63)
MILK_BLUE = (70, 130, 200)
GABLE = (158, 196, 232)
HELMET = (150, 156, 168)
HELMET_DK = (118, 124, 138)
SILVER = (200, 206, 214)
CAKE = (244, 170, 190)
FROST = (255, 205, 220)
CAKE_CRUMB = (250, 235, 210)
PLATE = (232, 236, 240)
EGG = (245, 242, 235)
CARTON = (168, 128, 84)
JAM_RED = (190, 60, 60)
JAM_ORG = (220, 130, 50)
PICKLE = (70, 120, 70)
JAR_GLASS = (126, 164, 116)
BOTTLE_G = (24, 60, 50)
BOTTLE_B = (24, 44, 80)
SWEAT = (150, 200, 240)


# ------------------------------------------------------- low level (device)
def _span(y, x0, x1, c, a=1.0):
    if y < 0 or y >= DH:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(DW - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    if a >= 1.0:
        i0 = (y * DW + x0) * 3
        n = x1 - x0 + 1
        buf[i0:i0 + n * 3] = bytes(c) * n
    else:
        r0, g0, b0 = c
        for x in range(x0, x1 + 1):
            i = (y * DW + x) * 3
            buf[i] = int(buf[i] + (r0 - buf[i]) * a)
            buf[i + 1] = int(buf[i + 1] + (g0 - buf[i + 1]) * a)
            buf[i + 2] = int(buf[i + 2] + (b0 - buf[i + 2]) * a)


def _circle(cx, cy, r, c, a=1.0):
    r = float(r)
    y0 = int(math.ceil(cy - r))
    y1 = int(math.floor(cy + r))
    for y in range(y0, y1 + 1):
        dy = y - cy
        d2 = r * r - dy * dy
        if d2 < 0:
            continue
        dx = math.sqrt(d2)
        _span(y, cx - dx, cx + dx, c, a)


def _ellipse(cx, cy, rx, ry, c, a=1.0):
    rx = float(rx)
    ry = float(ry)
    y0 = int(math.ceil(cy - ry))
    y1 = int(math.floor(cy + ry))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        d2 = 1.0 - dy * dy
        if d2 < 0:
            continue
        dx = rx * math.sqrt(d2)
        _span(y, cx - dx, cx + dx, c, a)


def _poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    y0 = int(math.ceil(min(ys)))
    y1 = int(math.floor(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, y0p = pts[i]
            x1, y1p = pts[(i + 1) % n]
            if (y0p <= y < y1p) or (y1p <= y < y0p):
                xs.append(x0 + (y - y0p) * (x1 - x0) / (y1p - y0p))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            _span(y, xs[j], xs[j + 1], c, a)


# ------------------------------------------------- high level (final coords)
def R(x0, y0, x1, y1, c, a=1.0):
    _span_y = None
    y0d = int(round(y0 * S))
    y1d = int(round(y1 * S))
    for y in range(y0d, y1d + 1):
        _span(y, x0 * S, x1 * S, c, a)


def C(cx, cy, r, c, a=1.0):
    _circle(cx * S, cy * S, r * S, c, a)


def E(cx, cy, rx, ry, c, a=1.0):
    _ellipse(cx * S, cy * S, rx * S, ry * S, c, a)


def P(pts, c, a=1.0):
    _poly([(x * S, y * S) for x, y in pts], c, a)


def L(x0, y0, x1, y1, c, w, a=1.0):
    x0d, y0d, x1d, y1d = x0 * S, y0 * S, x1 * S, y1 * S
    dist = math.hypot(x1d - x0d, y1d - y0d)
    steps = max(1, int(dist / max(1.0, w * S * 0.5)) + 1)
    for i in range(steps + 1):
        t = i / steps
        _circle(x0d + (x1d - x0d) * t, y0d + (y1d - y0d) * t,
                w * S / 2.0, c, a)


def RR(x0, y0, x1, y1, r, c, a=1.0):
    R(x0 + r, y0, x1 - r, y1, c, a)
    R(x0, y0 + r, x1, y1 - r, c, a)
    C(x0 + r, y0 + r, r, c, a)
    C(x1 - r, y0 + r, r, c, a)
    C(x0 + r, y1 - r, r, c, a)
    C(x1 - r, y1 - r, r, c, a)


def eye(cx, cy, r, lx=0.0, ly=0.0):
    """A pair-ready single eye; lx/ly shift the pupil (look direction)."""
    C(cx, cy, r, WHITE)
    C(cx + lx * r * 0.35, cy + ly * r * 0.35, r * 0.45, INK)
    C(cx + lx * r * 0.35 - r * 0.16, cy + ly * r * 0.35 - r * 0.16,
      r * 0.15, WHITE)


def bg_gradient():
    for y in range(DH):
        t = y / (DH - 1)
        r = int(WALL_TOP[0] + (WALL_BOT[0] - WALL_TOP[0]) * t)
        g = int(WALL_TOP[1] + (WALL_BOT[1] - WALL_TOP[1]) * t)
        b = int(WALL_TOP[2] + (WALL_BOT[2] - WALL_TOP[2]) * t)
        i0 = y * DW * 3
        buf[i0:i0 + DW * 3] = bytes((r, g, b)) * DW


# ------------------------------------------------------------------- scene
def draw_scene():
    bg_gradient()

    # fridge interior frame: darker side walls for depth
    P([(34, 34), (120, 34), (96, 990), (34, 990)], SIDE_WALL)
    P([(990, 34), (904, 34), (928, 990), (990, 990)], SIDE_WALL)
    R(34, 34, 990, 60, (18, 28, 56))

    # ---- top shelf: eggs, jam jars, pickle jar playing cards
    # egg carton
    R(118, 252, 252, 296, CARTON)
    for ex in (140, 175, 210, 240):
        E(ex, 250, 15, 17, EGG)
        E(ex - 4, 244, 5, 6, (255, 255, 250))
    # jam jars
    R(300, 236, 352, 296, JAM_RED)
    R(296, 226, 356, 238, (60, 40, 40))
    C(326, 266, 12, (220, 110, 110))
    R(368, 246, 414, 296, JAM_ORG)
    R(364, 236, 418, 248, (60, 40, 40))
    # pickle jar with two playing cards leaning on it
    P([(706, 296), (726, 244), (750, 250), (730, 296)], WHITE)
    P([(672, 296), (690, 252), (712, 258), (694, 296)], WHITE)
    P([(724, 268), (730, 260), (736, 268), (730, 276)], JAM_RED)
    P([(688, 274), (694, 266), (700, 274), (694, 282)], JAM_RED)
    RR(770, 196, 852, 296, 10, JAR_GLASS)
    R(764, 184, 858, 200, (90, 96, 104))
    E(792, 240, 12, 18, PICKLE)
    E(818, 252, 12, 18, PICKLE)
    E(806, 276, 12, 16, PICKLE)
    R(770, 210, 852, 218, (255, 255, 255), 0.18)

    # ---- little wall clock, hands at 3:00
    C(884, 150, 36, (240, 240, 235))
    C(884, 150, 36, INK, 0.0)  # no-op keeps shape explicit
    for k in range(12):
        ang = k * math.pi / 6.0
        C(884 + 30 * math.sin(ang), 150 - 30 * math.cos(ang), 2.2, INK)
    L(884, 150, 906, 150, INK, 4)   # hour hand -> 3
    L(884, 150, 884, 128, INK, 3)   # minute hand -> 12
    C(884, 150, 3.5, INK)

    # ---- shelves
    R(34, 296, 990, 312, SHELF)
    R(34, 296, 990, 300, SHELF_HI)
    R(34, 788, 990, 804, SHELF)
    R(34, 788, 990, 792, SHELF_HI)

    # ---- fridge bulb glow (many faint concentric circles: no banding)
    for k in range(36, 0, -1):
        C(512, 72, 30 + k * 11, GLOW, 0.012)
    # light cone down to the table
    P([(474, 96), (550, 96), (726, 788), (298, 788)], GLOW, 0.05)
    # bulb fixture + bulb
    R(486, 34, 538, 58, (70, 76, 90))
    C(512, 74, 26, (255, 240, 200))
    C(512, 74, 15, (255, 250, 225))

    # ---- milk guard's flashlight beam (behind the characters)
    P([(272, 574), (272, 592), (478, 628), (478, 700)], GLOW, 0.25)

    # ---- the meeting table: a container lid on a little stand
    P([(482, 690), (542, 690), (556, 788), (468, 788)], WOOD)
    E(512, 788, 60, 10, WOOD)
    E(512, 648, 218, 56, CREAM_DK)
    E(512, 644, 210, 52, CREAM)
    E(512, 644, 150, 34, (246, 234, 204))
    # tiny agenda paper with a pie chart on the table
    P([(470, 622), (548, 616), (554, 652), (476, 658)], WHITE)
    P([(512, 638), (512, 625), (525, 638)], JAM_RED)
    P([(512, 638), (525, 638), (512, 651)], LEAF)
    P([(512, 638), (512, 651), (499, 638)], MILK_BLUE)
    P([(512, 638), (499, 638), (512, 625)], (240, 200, 60))
    L(556, 620, 590, 612, (240, 200, 60), 4)
    L(590, 612, 596, 610, INK, 4)

    # ---- leftover 1: green container, back centre, chairing the meeting
    RR(458, 478, 566, 592, 18, LEAF)
    RR(450, 462, 574, 492, 12, LEAF_DK)
    R(458, 492, 566, 498, (255, 255, 255), 0.25)
    eye(496, 540, 11, 0, 1)
    eye(534, 540, 11, 0, 1)
    L(508, 566, 524, 566, INK, 3)
    L(460, 556, 424, 596, LEAF_DK, 7)
    C(424, 596, 6, LEAF_DK)
    L(564, 556, 600, 596, LEAF_DK, 7)
    C(600, 596, 6, LEAF_DK)

    # ---- leftover 2: noodle takeout box, left, chopstick raised
    P([(268, 540), (392, 524), (404, 612), (280, 628)], NOODLE)
    P([(272, 566), (398, 552), (400, 578), (274, 592)], NOODLE_LID)
    eye(315, 548, 10, 1, 1)
    eye(350, 544, 10, 1, 1)
    L(322, 580, 340, 580, INK, 3)
    L(276, 590, 240, 640, NOODLE, 7)
    C(240, 640, 6, NOODLE)
    L(396, 560, 430, 520, NOODLE, 7)
    C(430, 520, 6, NOODLE)
    L(430, 520, 452, 492, (150, 100, 50), 4)

    # ---- leftover 3: soup bowl, right, chopsticks in
    P([(640, 556), (762, 556), (748, 622), (654, 622)], BOWL)
    E(701, 556, 56, 14, SOUP)
    L(700, 540, 740, 470, (150, 100, 50), 5)
    L(714, 542, 750, 478, (150, 100, 50), 5)
    eye(672, 592, 10, -1, 1)
    eye(726, 592, 10, -1, 1)
    L(688, 606, 706, 606, INK, 3)
    L(646, 590, 622, 626, BOWL, 7)
    L(756, 590, 780, 626, BOWL, 7)

    # ---- milk carton standing guard, left
    E(140, 706, 20, 8, INK)
    E(176, 706, 20, 8, INK)
    RR(108, 492, 206, 700, 10, WHITE)
    P([(108, 492), (206, 492), (188, 448), (126, 448)], GABLE)
    RR(146, 432, 168, 452, 4, MILK_BLUE)
    R(108, 560, 206, 620, MILK_BLUE)
    C(157, 590, 20, WHITE)
    C(157, 590, 8, MILK_BLUE)
    # helmet
    E(157, 440, 38, 26, HELMET)
    R(116, 438, 198, 450, HELMET_DK)
    C(157, 414, 6, HELMET_DK)
    # determined eyes + brows
    eye(138, 520, 9, 1, 0)
    eye(172, 520, 9, 1, 0)
    L(126, 500, 150, 506, INK, 4)
    L(164, 506, 188, 500, INK, 4)
    L(150, 548, 166, 548, INK, 3)
    # arm + flashlight aimed at the table
    L(206, 580, 238, 592, WHITE, 8)
    P([(232, 578), (268, 570), (274, 592), (238, 600)], (120, 126, 138))
    C(270, 581, 7, (255, 240, 160))

    # ---- cake hiding in the corner, fork stuck in it, bite taken
    E(858, 706, 98, 20, (200, 204, 210))
    E(858, 702, 92, 18, PLATE)
    # wedge with a bite-shaped notch on its left edge
    P([(800, 640), (812, 660), (800, 672), (812, 686), (796, 700),
       (936, 700), (936, 616)], CAKE)
    L(802, 664, 936, 648, CAKE_CRUMB, 6)
    L(802, 682, 936, 668, CAKE_CRUMB, 6)
    L(800, 640, 936, 616, FROST, 12)
    C(880, 630, 7, FROST)
    # fork stuck in the top, handle up
    L(884, 612, 912, 526, SILVER, 9)
    C(912, 524, 7, SILVER)
    # nervous sideways-glancing eyes + sweat drop
    eye(852, 668, 8, -1, 0)
    eye(890, 664, 8, -1, 0)
    E(922, 640, 5, 8, SWEAT)
    C(924, 636, 2, WHITE)
    # crumbs on the plate
    C(820, 712, 3, (120, 80, 60))
    C(900, 716, 3, (120, 80, 60))

    # ---- bottom shelf silhouettes: two bottles
    RR(112, 820, 134, 852, 4, BOTTLE_G)
    RR(96, 850, 150, 988, 12, BOTTLE_G)
    RR(896, 830, 918, 862, 4, BOTTLE_B)
    RR(880, 860, 934, 988, 12, BOTTLE_B)

    # ---- soft vignette: darken the edges a little
    for i in range(8):
        a = 0.05 - i * 0.006
        R(34, 34 + i * 12, 990, 46 + i * 12, (0, 0, 0), a)
        R(34, 978 - i * 12, 990, 990 - i * 12, (0, 0, 0), a)
        R(34 + i * 12, 34, 46 + i * 12, 990, (0, 0, 0), a)
        R(978 - i * 12, 34, 990 - i * 12, 990, (0, 0, 0), a)


# --------------------------------------------------------------------- png
def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row = bytearray()
        y0 = (y * S) * DW * 3
        y1 = (y * S + 1) * DW * 3
        for x in range(W):
            i0 = y0 + (x * S) * 3
            i1 = y1 + (x * S) * 3
            r = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
            g = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) // 4
            b = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) // 4
            row += bytes((r, g, b))
        raw += row
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
           _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    draw_scene()
    n = write_png(OUT)
    print("wrote %s %d bytes %dx%d" % (OUT, n, W, H))
