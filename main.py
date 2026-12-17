#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first latte art.

Pure-stdlib procedural storybook illustration. Renders one deterministic
1024x1024 PNG: a tiny ruffled owl in a cafe apron, one eye half-shut,
pouring steamed milk into a big ceramic mug whose foam heart came out
hilariously crooked. Supersampled 2x, then box-downsampled.
"""
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024
SS = 2
SW = W * SS
SH = H * SS
BUF = bytearray(SW * SH * 3)

# ---------------------------------------------------------------- palette
INK = (74, 44, 28)
WALL_TOP = (252, 228, 183)
WALL_BOT = (243, 192, 145)
WALL_LINE = (232, 178, 128)
SKY = (255, 240, 196)
SKY_LOW = (255, 214, 156)
SUN = (255, 196, 84)
WOOD = (158, 102, 60)
WOOD_DARK = (122, 74, 42)
WOOD_LIGHT = (186, 130, 80)
OWL = (151, 99, 60)
OWL_DARK = (108, 66, 38)
OWL_DEEP = (82, 49, 29)
OWL_LIGHT = (190, 138, 90)
CREAM = (255, 240, 208)
FACE = (255, 246, 220)
AMBER = (245, 166, 52)
PUPIL = (43, 27, 20)
BEAK = (240, 138, 48)
BEAK_DARK = (205, 102, 34)
CHEEK = (247, 168, 150)
APRON = (35, 128, 120)
APRON_DARK = (24, 96, 92)
APRON_LIGHT = (72, 162, 152)
SCARF = (206, 64, 58)
SCARF_DARK = (168, 44, 44)
STEEL = (196, 205, 213)
STEEL_DARK = (138, 150, 160)
STEEL_LIGHT = (232, 238, 242)
MILK = (255, 252, 244)
MUG = (216, 76, 62)
MUG_DARK = (176, 52, 44)
MUG_LIGHT = (238, 118, 98)
COFFEE = (96, 55, 32)
COFFEE_DARK = (70, 38, 22)
FOAM = (255, 248, 229)
FOAM_SHADE = (240, 222, 190)
FOAM_LINE = (214, 182, 140)
STEAM = (233, 210, 182)
LEAF = (96, 150, 92)
LAMP = (255, 205, 110)
BOARD = (74, 84, 78)
PAPER = (255, 251, 240)


# ---------------------------------------------------------------- raster
def _span(y, x0, x1, color):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0))
    x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0 + 1
    BUF[i:i + n * 3] = bytes(color) * n


def rect(x0, y0, x1, y1, color):
    for yy in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(yy, x0 * SS, x1 * SS, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0 = int(cy - ry)
    y1 = int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy - cy) / ry if ry else 0.0
        if abs(t) > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        _span(yy, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = int(min(ys))
    y1 = int(max(ys))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        yc = yy + 0.5
        hits = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                hits.append(x_a + (yc - y_a) * (x_b - x_a) / (y_b - y_a))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            _span(yy, hits[i], hits[i + 1], color)


def stamp(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def thick_line(p0, p1, width, color):
    dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    steps = max(2, int(dist / 1.6))
    for i in range(steps + 1):
        t = i / steps
        stamp(p0[0] + (p1[0] - p0[0]) * t,
              p0[1] + (p1[1] - p0[1]) * t, width / 2.0, color)


def polyline(points, width, color):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color)


def bezier(p0, p1, p2, p3, width, color, taper=0.0):
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
             + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
        y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
             + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
        w = width * (1.0 - taper * t)
        stamp(x, y, max(0.8, w / 2.0), color)


def bezier_points(p0, p1, p2, p3, steps=36):
    out = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        out.append((mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
                    + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
                    mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
                    + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def ellipse_ring(cx, cy, rx, ry, width, color, a0=0.0, a1=360.0):
    steps = max(24, int(abs(a1 - a0) * 1.4))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            thick_line(prev, p, width, color)
        prev = p


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def outlined_ellipse(cx, cy, rx, ry, fill, line=INK, lw=5.0):
    ellipse(cx, cy, rx + lw / 2.0, ry + lw / 2.0, line)
    ellipse(cx, cy, rx, ry, fill)


def outlined_polygon(points, fill, line=INK, lw=5.0):
    polygon(points, fill)
    closed = list(points) + [points[0]]
    polyline(closed, lw, line)


# ---------------------------------------------------------------- text
# hand-set 5x7 bitmap letters, only what the picture says out loud
FONT = {
    "a": ("00110", "01001", "01001", "01111", "10001", "10001", "01111"),
    "c": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "e": ("01110", "10001", "10000", "11110", "10000", "10001", "01110"),
    "f": ("01110", "10001", "10000", "11110", "10000", "10000", "10000"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("11010", "10101", "10101", "10101", "10101", "10101", "10101"),
    "n": ("10110", "11001", "10001", "10001", "10001", "10001", "10001"),
    "o": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "r": ("10110", "11001", "10001", "11110", "10100", "10010", "10001"),
    "s": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "t": ("00100", "00100", "01110", "00100", "00100", "00101", "00010"),
    "u": ("10001", "10001", "10001", "10001", "10001", "10011", "01101"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(text, x, y, scale, color):
    # overlapping round stamps turn the bitmap into soft storybook lettering
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    stamp(cx + (col_i + 0.5) * scale,
                          y + (row_i + 0.5) * scale,
                          scale * 0.60, color)
        cx += 6 * scale
    return cx - x


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------- scene
def background():
    for yy in range(SH):
        t = yy / SH
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        _span(yy, 0, SW - 1, col)
    for x in (512, 960):
        rect(x, 0, x + 3, 836, WALL_LINE)
    rect(0, 806, W, 812, WALL_LINE)
    # arched morning window, upper left behind the owl
    arch = [(58, 560), (58, 250)]
    for i in range(25):
        a = math.pi - math.pi * i / 24.0
        arch.append((208 + 150 * math.cos(a), 250 - 150 * math.sin(a)))
    arch.append((358, 560))
    outlined_polygon(arch, SKY, WOOD_DARK, 9)
    ellipse(208, 470, 138, 110, SKY_LOW)
    circle(262, 196, 56, (255, 222, 140))
    circle(262, 196, 42, SUN)
    polygon([(66, 560), (66, 478), (140, 438), (214, 478), (214, 560)],
            (226, 158, 116))
    polygon([(196, 560), (196, 500), (272, 462), (350, 500), (350, 560)],
            (210, 140, 104))
    rect(200, 104, 216, 560, WOOD_DARK)
    rect(58, 318, 358, 334, WOOD_DARK)
    rect(40, 552, 376, 578, WOOD)
    polygon([(292, 552), (306, 512), (346, 512), (358, 552)], MUG)
    for dx, dy, r in ((-18, -34, 20), (6, -52, 24), (30, -32, 19)):
        circle(326 + dx, 512 + dy, r, LEAF)
    # little menu board, upper right, kept simple
    rounded_rect(756, 150, 976, 340, 14, WOOD_DARK)
    rounded_rect(768, 162, 964, 328, 10, BOARD)
    draw_text("MENU", 866 - text_width("MENU", 4) // 2, 182, 4, PAPER)
    rect(800, 228, 932, 233, (210, 220, 205))
    for i, wdt in enumerate((118, 92, 128)):
        rect(800, 252 + i * 26, 800 + wdt, 258 + i * 26, (190, 204, 192))
        circle(944, 255 + i * 26, 6, LAMP)
    # string of warm bulbs along the top right
    prev = (726, 34)
    for i in range(1, 6):
        x = 726 + i * 56
        y = 34 + 26 * math.sin(math.pi * i / 5.0)
        thick_line(prev, (x, y), 4, INK)
        mx = (prev[0] + x) / 2.0
        my = (prev[1] + y) / 2.0 + 12
        circle(mx, my, 13, (255, 228, 168))
        circle(mx, my, 8, LAMP)
        prev = (x, y)


def counter():
    rect(0, 832, W, H, WOOD)
    rect(0, 832, W, 858, WOOD_LIGHT)
    rect(0, 858, W, 866, WOOD_DARK)
    for x in (150, 360, 570, 780):
        rect(x, 866, x + 5, H, WOOD_DARK)
    for y in (922, 978):
        rect(0, y, W, y + 4, (140, 88, 50))
    ellipse(352, 852, 238, 26, (140, 88, 50))
    ellipse(716, 940, 252, 30, (140, 88, 50))


def owl_body():
    # tail feathers peeking at the lower left
    for dx in (-196, -168, -136):
        polygon([(352 + dx + 34, 742), (352 + dx - 6, 756),
                 (352 + dx, 806), (352 + dx + 46, 792)], OWL_DARK)
    # main plump body
    outlined_ellipse(352, 552, 222, 286, OWL, INK, 6)
    ellipse(168, 600, 52, 128, OWL_LIGHT)
    ellipse(536, 600, 52, 128, OWL_LIGHT)
    ellipse(352, 668, 150, 168, CREAM)
    for row in range(3):
        for col in range(4):
            cx = 268 + col * 56 + (28 if row % 2 else 0)
            cy = 640 + row * 52
            ellipse_ring(cx, cy, 24, 15, 4, (232, 206, 168), 15, 165)
    # ruffled ear tufts, tips flopping outward with sleepiness
    polygon([(214, 334), (168, 252), (222, 282), (246, 228), (284, 306),
             (308, 340)], OWL)
    polygon([(490, 334), (538, 256), (484, 286), (460, 232), (422, 308),
             (398, 340)], OWL)
    polyline([(214, 334), (168, 252), (222, 282), (246, 228), (284, 306)],
             6, INK)
    polyline([(490, 334), (538, 256), (484, 286), (460, 232), (422, 308)],
             6, INK)
    # one stray feather curling up from the crown
    bezier((356, 272), (348, 212), (398, 184), (432, 212), 13, OWL_DARK)
    bezier((356, 272), (348, 212), (398, 184), (432, 212), 6, OWL_LIGHT)
    circle(436, 216, 12, OWL_DARK)
    # face disc: two overlapping cream lobes
    ellipse(272, 442, 104, 112, FACE)
    ellipse(432, 442, 104, 112, FACE)
    ellipse(352, 520, 108, 76, FACE)
    for i, cx in enumerate((292, 352, 412)):
        polyline([(cx - 26, 348 + (i % 2) * 8), (cx, 366 + (i % 2) * 8),
                  (cx + 26, 348 + (i % 2) * 8)], 6, OWL_LIGHT)
    ellipse(214, 524, 38, 24, CHEEK)
    ellipse(490, 524, 38, 24, CHEEK)


def owl_face():
    # ---- left eye: half-shut, heavy sleepy lid with short lashes
    outlined_ellipse(272, 448, 56, 60, (255, 255, 255), INK, 5)
    circle(282, 462, 40, AMBER)
    circle(288, 468, 21, PUPIL)
    circle(296, 458, 7, (255, 255, 255))
    lid = [(212, 448)]
    for i in range(21):
        a = math.pi - math.pi * i / 20.0
        lid.append((272 + 60 * math.cos(a), 448 - 64 * math.sin(a)))
    lid.append((332, 448))
    for i in range(21):
        t = i / 20.0
        lid.append((332 - 120 * t, 448 + 26 * math.sin(math.pi * t)))
    polygon(lid, OWL)
    bezier((214, 450), (252, 486), (296, 486), (330, 450), 7, INK)
    for dx, dy in ((-40, 16), (-14, 26), (14, 26), (40, 16)):
        thick_line((272 + dx, 462 + dy), (272 + dx - 3, 478 + dy), 6, INK)
    bezier((232, 522), (262, 540), (292, 540), (314, 520), 5,
           (214, 178, 138))
    bezier((216, 392), (258, 376), (304, 380), (330, 398), 11, OWL_DEEP)
    # ---- right eye: wide open, locked onto the mug in concentration
    outlined_ellipse(434, 444, 60, 64, (255, 255, 255), INK, 5)
    circle(448, 458, 43, AMBER)
    circle(456, 466, 23, PUPIL)
    circle(466, 454, 8, (255, 255, 255))
    circle(442, 478, 4, (255, 255, 255))
    ellipse_ring(434, 444, 60, 64, 5, INK, 180, 360)
    for dx in (-40, 0, 40):
        thick_line((434 + dx, 388), (434 + dx + dx // 5, 368), 6, INK)
    bezier((380, 372), (424, 348), (474, 350), (500, 374), 11, OWL_DEEP)
    # tiny open beak, tongue peeking in concentration
    outlined_polygon([(322, 516), (382, 516), (352, 556)], BEAK, INK, 5)
    polygon([(336, 534), (368, 534), (352, 556)], BEAK_DARK)
    ellipse(352, 546, 11, 7, (244, 130, 140))
    # floating Zzz drifting from the sleepy side
    for cx, cy, s, col in ((168, 330, 13, APRON_DARK),
                           (130, 278, 17, APRON),
                           (86, 218, 22, APRON_LIGHT)):
        polyline([(cx - s, cy - s), (cx + s, cy - s), (cx - s, cy + s),
                  (cx + s, cy + s)], max(6, s // 2), col)


def apron_and_wings():
    # apron bib + skirt
    apron = [(258, 626), (446, 626), (488, 842), (216, 842)]
    outlined_polygon(apron, APRON, INK, 6)
    polygon([(258, 626), (446, 626), (454, 682), (250, 682)], APRON_LIGHT)
    # short straps disappearing under the neckerchief
    thick_line((284, 634), (306, 586), 19, APRON_DARK)
    thick_line((420, 634), (398, 586), 19, APRON_DARK)
    # neckerchief: a modest triangle with a knot, not a cape
    polygon([(298, 582), (406, 582), (352, 654)], SCARF)
    polyline([(298, 582), (406, 582), (352, 654), (298, 582)], 5, SCARF_DARK)
    circle(352, 590, 16, SCARF_DARK)
    circle(352, 590, 10, SCARF)
    circle(284, 640, 9, LAMP)
    circle(420, 640, 9, LAMP)
    # waist tie bow at the side
    polygon([(224, 716), (170, 688), (178, 738)], APRON_DARK)
    polygon([(224, 716), (174, 752), (206, 772)], APRON_DARK)
    circle(226, 722, 12, APRON_LIGHT)
    # name badge with a tiny mug icon, on the bib
    outlined_ellipse(304, 700, 31, 31, PAPER, INK, 4)
    rect(291, 690, 314, 711, MUG)
    ellipse_ring(318, 700, 8, 9, 5, MUG_DARK, -80, 80)
    bezier((298, 682), (292, 672), (304, 666), (300, 658), 4, STEEL_DARK)
    # pocket with a spoon and thermometer poking out
    rounded_rect(356, 750, 454, 828, 12, APRON_DARK)
    rounded_rect(366, 760, 444, 818, 9, APRON)
    thick_line((390, 762), (382, 726), 8, STEEL_DARK)
    ellipse(380, 718, 11, 14, STEEL)
    ellipse(380, 718, 6, 8, STEEL_LIGHT)
    thick_line((422, 762), (430, 730), 7, MUG_DARK)
    circle(432, 722, 9, MUG)
    for x in range(240, 470, 34):
        thick_line((x, 826), (x + 18, 826), 4, APRON_LIGHT)
    # left wing: a rounded arm hugging the body, drawn as a fat curve
    bezier((226, 596), (164, 656), (152, 734), (184, 792), 94, INK)
    bezier((226, 596), (164, 656), (152, 734), (184, 792), 82, OWL)
    # visible feather arcs down the wing's outer edge
    for i in range(3):
        bezier((168 + i * 24, 636), (148 + i * 24, 700),
               (152 + i * 24, 748), (176 + i * 22, 782), 6, OWL_DARK)
    # striped towel draped over the wing tip, hanging at a sleepy angle
    towel = [(132, 736), (218, 722), (236, 822), (152, 838)]
    outlined_polygon(towel, PAPER, INK, 5)
    thick_line((178, 730), (196, 830), 4, (226, 214, 196))
    for i in range(3):
        thick_line((144 + i * 5, 766 + i * 24), (224 - i * 2, 754 + i * 24),
                   8, MUG_LIGHT)
    # little orange feet peeking under the apron hem
    for cx in (288, 416):
        ellipse(cx, 854, 38, 15, BEAK)
        for dx in (-22, 0, 22):
            thick_line((cx + dx, 845), (cx + dx, 863), 5, BEAK_DARK)


def pitcher_and_pour():
    # right wing: a rounded arm reaching out to the pitcher handle
    bezier((498, 592), (556, 542), (596, 506), (620, 480), 90, INK)
    bezier((498, 592), (556, 542), (596, 506), (620, 480), 78, OWL)
    for i in range(3):
        bezier((522 + i * 26, 566 - i * 22), (562 + i * 24, 534 - i * 22),
               (596 + i * 16, 504 - i * 18), (618 + i * 6, 486 - i * 12),
               5, OWL_DARK)
    # tilted stainless pitcher with a proper pointed spout
    body = [(622, 430), (716, 402), (752, 452), (730, 552), (648, 568),
            (610, 502)]
    outlined_polygon(body, STEEL, INK, 6)
    polygon([(622, 430), (660, 420), (648, 564), (648, 568), (610, 502)],
            STEEL_LIGHT)
    polygon([(716, 402), (752, 452), (730, 552), (694, 560), (698, 446)],
            STEEL_DARK)
    # bright spout lip so the pour's origin reads at a glance
    polygon([(716, 402), (792, 434), (752, 454), (714, 430)], STEEL_LIGHT)
    polyline([(716, 402), (792, 434)], 6, INK)
    polyline([(792, 434), (752, 454)], 5, STEEL_DARK)
    ellipse(672, 420, 50, 15, MILK)
    ellipse_ring(672, 420, 50, 15, 5, STEEL_DARK)
    # handle loop, gripped by feather fingers on the handle itself
    ellipse_ring(608, 492, 30, 50, 13, STEEL_DARK, 50, 330)
    ellipse_ring(608, 492, 30, 50, 6, STEEL_LIGHT, 90, 270)
    for dx, dy in ((-6, 0), (4, 16), (-4, 32)):
        ellipse(606 + dx, 462 + dy, 19, 12, OWL)
        ellipse_ring(606 + dx, 462 + dy, 19, 12, 4, OWL_DARK, 0, 180)
    # one clean milk stream arcing from spout to coffee
    bezier((788, 438), (808, 528), (752, 604), (732, 664), 14, MILK)
    bezier((788, 438), (808, 528), (752, 604), (732, 664), 6,
           (255, 255, 255))
    for cx, cy, r in ((814, 536, 7), (782, 600, 6), (822, 486, 5)):
        circle(cx, cy, r, MILK)


def crooked_heart(cx, cy, scale, rot_deg):
    """A heart that tried its best: one huge lobe, one shy lobe, bent tip."""
    raw = []
    # from the deep top notch around the oversized left lobe
    raw += bezier_points((4, -30), (-34, -98), (-108, -94), (-120, -30))
    raw += bezier_points((-120, -30), (-128, 28), (-66, 76), (14, 116))
    # tip kicked sideways, up the right side to the small shy lobe
    raw += bezier_points((14, 116), (40, 74), (72, 42), (90, 2))
    raw += bezier_points((90, 2), (110, -34), (82, -70), (46, -64))
    raw += bezier_points((46, -64), (24, -54), (10, -42), (4, -30))
    a = math.radians(rot_deg)
    pts = []
    for x, y in raw:
        # squash vertically: we see the coffee surface at an angle
        x2, y2 = x * scale, y * scale * 0.58
        pts.append((cx + x2 * math.cos(a) - y2 * math.sin(a),
                    cy + x2 * math.sin(a) + y2 * math.cos(a)))
    return pts


def mug():
    # handle first, behind the body
    ellipse_ring(916, 792, 52, 88, 30, MUG_DARK)
    ellipse_ring(916, 792, 52, 88, 18, MUG)
    ellipse_ring(916, 792, 52, 88, 7, MUG_LIGHT, -120, 40)
    # saucer
    outlined_ellipse(716, 938, 238, 34, PAPER, INK, 5)
    ellipse(716, 934, 178, 24, (238, 226, 204))
    # mug body: big, foreground, slightly tapered with a rounded base
    body = [(522, 700), (910, 700), (888, 884), (844, 922), (588, 922),
            (544, 884)]
    outlined_polygon(body, MUG, INK, 7)
    polygon([(522, 700), (606, 700), (592, 918), (588, 922), (544, 884)],
            MUG_LIGHT)
    polygon([(838, 700), (910, 700), (888, 884), (844, 922), (820, 922)],
            MUG_DARK)
    rect(538, 838, 894, 862, PAPER)
    mini = crooked_heart(716, 808, 0.30, -14)
    polygon(mini, PAPER)
    # rim and coffee surface
    outlined_ellipse(716, 700, 196, 80, PAPER, INK, 7)
    ellipse(716, 700, 178, 68, COFFEE)
    ellipse_ring(716, 700, 166, 60, 9, FOAM_SHADE)
    # THE crooked heart: huge, lopsided, unmistakable
    heart = crooked_heart(690, 698, 1.10, -14)
    shadow = [(x + 7, y + 8) for x, y in heart]
    polygon(shadow, FOAM_SHADE)
    polygon(heart, FOAM)
    polyline(heart + [heart[0]], 6, FOAM_LINE)
    # inner swirl lines so the two unequal lobes read clearly
    bezier((600, 676), (622, 652), (656, 650), (672, 668), 6, FOAM_LINE)
    bezier((700, 662), (716, 648), (736, 654), (740, 670), 6, FOAM_LINE)
    bezier((640, 720), (664, 738), (694, 740), (716, 726), 6, FOAM_LINE)
    # dotted foam trail showing the pour wandering off course
    for cx, cy, r in ((756, 640, 7), (778, 668, 6), (800, 700, 7),
                      (818, 734, 6)):
        circle(cx, cy, r, FOAM)
    # a brave foam drip escaping over the rim, plus splats
    bezier((596, 742), (584, 776), (592, 806), (586, 838), 17, FOAM)
    circle(586, 846, 13, FOAM)
    for cx, cy, r in ((858, 664, 14), (884, 702, 10), (556, 662, 11)):
        circle(cx, cy, r, FOAM)
        circle(cx + r, cy + 4, max(3, r // 2), FOAM)
    # small splash where the stream lands, clear of the heart's notch
    for ang in (-60, -25, 15, 55):
        a = math.radians(ang - 90)
        thick_line((732, 664),
                   (732 + 28 * math.cos(a), 664 + 24 * math.sin(a)),
                   7, MILK)
    circle(732, 662, 13, MILK)
    # gentle tan steam wisps on the mug's far side, clear of the pour
    for x0, sway, top in ((868, 20, 486), (828, -16, 522)):
        bezier((x0, 612), (x0 + sway, 568), (x0 - sway, 534),
               (x0 + sway // 2, top), 11, STEAM)
        bezier((x0, 612), (x0 + sway, 568), (x0 - sway, 534),
               (x0 + sway // 2, top), 6, (255, 252, 244))


def foreground_extras():
    # croissant on a plate, lower left
    outlined_ellipse(132, 934, 104, 26, PAPER, INK, 5)
    for cx, cy, rx, ry in ((76, 916, 34, 24), (118, 902, 42, 30),
                           (164, 904, 40, 28), (198, 918, 30, 21)):
        outlined_ellipse(cx, cy, rx, ry, (222, 158, 84), INK, 4)
    for x in (100, 140, 178):
        bezier((x, 886), (x - 8, 906), (x - 6, 924), (x + 4, 936), 5,
               (186, 116, 56))
    # scattered coffee beans with their centre crease
    beans = [(300, 952, 24), (452, 966, 20), (520, 934, 17),
             (958, 952, 21), (388, 922, 15)]
    for cx, cy, r in beans:
        ellipse(cx, cy, r, int(r * 0.72), COFFEE)
        bezier((cx - r + 5, cy), (cx - 4, cy - 7), (cx + 4, cy + 7),
               (cx + r - 5, cy), 4, COFFEE_DARK)
    # spoon resting by the saucer
    thick_line((486, 972), (596, 946), 10, STEEL_DARK)
    ellipse(614, 942, 30, 15, STEEL)
    ellipse(614, 942, 20, 9, STEEL_LIGHT)
    # speech bubble: earnest, hopeful, doomed
    rounded_rect(340, 48, 730, 158, 36, INK)
    rounded_rect(347, 55, 723, 151, 32, PAPER)
    polygon([(468, 151), (542, 151), (480, 234)], PAPER)
    polyline([(468, 151), (480, 234), (542, 151)], 6, INK)
    msg = "almost...!"
    draw_text(msg, 535 - text_width(msg, 5) // 2, 84, 5, INK)
    # one tiny sparkle of misplaced confidence
    cx, cy, s = 958, 560, 14
    polyline([(cx, cy - s), (cx, cy + s)], 6, SUN)
    polyline([(cx - s, cy), (cx + s, cy)], 6, SUN)
    circle(cx, cy, 5, SUN)


def render():
    background()
    counter()
    owl_body()
    apron_and_wings()
    owl_face()
    pitcher_and_pour()
    mug()
    foreground_extras()
    # downsample 2x2 box -> final image
    out = bytearray(W * H * 3)
    for y in range(H):
        row0 = (2 * y) * SW * 3
        row1 = (2 * y + 1) * SW * 3
        base = y * W * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            o = base + 3 * x
            out[o] = (BUF[i0] + BUF[i0 + 3] + BUF[i1] + BUF[i1 + 3]) >> 2
            out[o + 1] = (BUF[i0 + 1] + BUF[i0 + 4] + BUF[i1 + 1]
                          + BUF[i1 + 4]) >> 2
            out[o + 2] = (BUF[i0 + 2] + BUF[i0 + 5] + BUF[i1 + 2]
                          + BUF[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main(argv):
    out_path = argv[1] if len(argv) > 1 else "/output/entry.png"
    size = write_png(out_path, render())
    print(f"wrote {out_path} {W}x{H} {size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
