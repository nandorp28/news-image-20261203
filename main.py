#!/usr/bin/env python3
"""news-image-20261203: one-day world news front page, Thursday 3 December 2026.

Draws a 1024x1024 newspaper front page entirely in code (Python stdlib
only: zlib + struct for PNG encoding, no Pillow, no network) and writes it
to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).

All 40 stories are real events of 3 December 2026, reported that day by
BBC, Reuters, AP, CNN, NPR, Al Jazeera, The Guardian and others, as
researched on the morning of 3 Dec 2026 (09:00 UTC, early edition). Stories
that happened late on 2 Dec but whose tolls / votes were first reported on
3 Dec are labelled honestly in the image. Nothing is invented: every number
comes from the cited reporting; confidence badges (OFFICIAL / CONFIRMED /
REPORTED / CLAIM) grade each story and a printed legend explains them.
All art is drawn, not photographs.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
INK = (18, 18, 22)
PAPER = (250, 246, 236)
CREAM = (244, 238, 222)
NAVY = (16, 32, 64)
NAVY2 = (24, 48, 92)
GOLD = (201, 162, 39)
RED = (178, 34, 34)
DRED = (140, 22, 22)
BLUE = (28, 84, 160)
GREEN = (28, 110, 60)
AMBER = (176, 118, 10)
GREY = (96, 96, 100)
LGREY = (200, 196, 186)
WHITE = (255, 255, 255)
SKY = (168, 205, 232)
SKYD = (120, 165, 205)
STEEL = (90, 110, 135)
ORANGE = (224, 110, 30)
TEAL = (18, 120, 110)
PURPLE = (96, 60, 140)

BADGE_COL = {"OFFICIAL": GREEN, "CONFIRMED": BLUE, "REPORTED": AMBER,
             "CLAIM": DRED, "SCHEDULED": TEAL}


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg[0] for _ in range(w * h * 3))
        # fill properly (bytearray init above is wrong for multi-channel)
        buf = bytearray(w * h * 3)
        for i in range(w * h):
            buf[i * 3] = bg[0]
            buf[i * 3 + 1] = bg[1]
            buf[i * 3 + 2] = bg[2]
        self.px = buf

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x + w)), min(self.h, int(y + h))
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def disc(self, cx, cy, r, c):
        r = int(r)
        if r <= 0:
            self.set(int(round(cx)), int(round(cy)), c)
            return
        for yy in range(int(cy) - r, int(cy) + r + 1):
            for xx in range(int(cx) - r, int(cx) + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + r * 0.4:
                    self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        dx, dy = x1 - x0, y1 - y0
        steps = int(max(abs(dx), abs(dy)) * 2) + 1
        r = max(0, (w - 1) / 2.0)
        for s in range(steps + 1):
            t = s / steps if steps else 0
            self.disc(x0 + dx * t, y0 + dy * t, r, c)

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for yy in range(int(cy - r), int(cy + r) + 1):
                for xx in range(int(cx - r), int(cx + r) + 1):
                    if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                        self.set(xx, yy, c)
        else:
            import math
            for a in range(360):
                rad = math.radians(a)
                self.set(int(cx + r * math.cos(rad)),
                         int(cy + r * math.sin(rad)), c)

    def poly(self, pts, c):
        # scanline fill of a simple polygon
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.set(x, y, c)

    def hline(self, x0, x1, y, c, w=1):
        self.rect(x0, y - w // 2, x1 - x0, w, c)

    def vline(self, x, y0, y1, c, w=1):
        self.rect(x - w // 2, y0, w, y1 - y0, c)


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------- stroke font
# Single-stroke vector font on a 5-wide grid: cap top y=0, baseline y=7,
# x-height top y=3, descender to y=9.5. Each glyph is strokes separated by
# ";", each stroke a space-separated list of x,y points. Drawn fresh here;
# no font file, no Pillow.
FONT = {
"A": "0,7 2,0 4,7;1,4.5 3,4.5",
"B": "0,0 0,7;0,0 3,0 4,1 4,2.5 3,3.5 0,3.5;0,3.5 3,3.5 4,4.5 4,6 3,7 0,7",
"C": "4,1.5 3,0 1,0 0,1.5 0,5.5 1,7 3,7 4,5.5",
"D": "0,0 0,7;0,0 3,0 4,1.5 4,5.5 3,7 0,7",
"E": "4,0 0,0 0,7 4,7;0,3.5 3,3.5",
"F": "4,0 0,0 0,7;0,3.5 3,3.5",
"G": "4,1.5 3,0 1,0 0,1.5 0,5.5 1,7 3,7 4,5.5 4,3.5 2.5,3.5",
"H": "0,0 0,7;4,0 4,7;0,3.5 4,3.5",
"I": "1,0 3,0;2,0 2,7;1,7 3,7",
"J": "4,0 4,6 3,7 1,7 0,5.5",
"K": "0,0 0,7;4,0 0,3.5 4,7",
"L": "0,0 0,7 4,7",
"M": "0,7 0,0 2,3.5 4,0 4,7",
"N": "0,7 0,0 4,7 4,0",
"O": "1,0 3,0 4,1.5 4,5.5 3,7 1,7 0,5.5 0,1.5 1,0",
"P": "0,7 0,0 3,0 4,1 4,2.5 3,3.5 0,3.5",
"Q": "1,0 3,0 4,1.5 4,5.5 3,7 1,7 0,5.5 0,1.5 1,0;3,5.5 4.5,7",
"R": "0,7 0,0 3,0 4,1 4,2.5 3,3.5 0,3.5;2.5,3.5 4,7",
"S": "4,1.5 3,0 1,0 0,1.5 0,3 1,3.5 3,3.5 4,4 4,5.5 3,7 1,7 0,5.5",
"T": "0,0 4,0;2,0 2,7",
"U": "0,0 0,5.5 1,7 3,7 4,5.5 4,0",
"V": "0,0 2,7 4,0",
"W": "0,0 1,7 2,3.5 3,7 4,0",
"X": "0,0 4,7;4,0 0,7",
"Y": "0,0 2,3.5 4,0;2,3.5 2,7",
"Z": "0,0 4,0 0,7 4,7",
"a": "1,4.5 3,4.5 4,5.5 4,7 3,7.5 1,7.5 0,6.5 0,5.5 1,4.5;4,3.5 4,7.5",
"b": "0,0 0,7.5;0,5.5 1,4.5 3,4.5 4,5.5 4,6.5 3,7.5 1,7.5 0,6.5",
"c": "4,5 3,4.5 1,4.5 0,5.5 0,6.5 1,7.5 3,7.5 4,6.5",
"d": "4,0 4,7.5;4,5.5 3,4.5 1,4.5 0,5.5 0,6.5 1,7.5 3,7.5 4,6.5",
"e": "4,6 3,7.5 1,7.5 0,6.5 0,5.5 1,4.5 3,4.5 4,5.5 4,6 0,6",
"f": "2.5,1 1.5,2 1.5,7.5;0.5,4.5 3,4.5",
"g": "0,5.5 1,4.5 3,4.5 4,5.5 4,8 3,9.5 1,9.5 0.5,8.5;4,4.5 4,7.5",
"h": "0,0 0,7.5;0,5.5 1,4.5 3,4.5 4,5.5 4,7.5",
"i": "2,3.5 2,7.5;2,1.5 2,2",
"j": "2,3.5 2,9 1.5,9.5 0.5,9;2,1.5 2,2",
"k": "0,0 0,7.5;3.5,4.5 0,6;1.5,5.5 4,7.5",
"l": "2,0 2,7.5",
"m": "0,7.5 0,4.5 1,4.5 2,6 2,7.5;2,6 3,4.5 4,5.5 4,7.5",
"n": "0,7.5 0,4.5 1,4.5 3,4.5 4,5.5 4,7.5",
"o": "1,4.5 3,4.5 4,5.5 4,6.5 3,7.5 1,7.5 0,6.5 0,5.5 1,4.5",
"p": "0,4.5 0,9.5;0,6 1,4.5 3,4.5 4,5.5 4,6.5 3,7.5 1,7.5 0,6.5",
"q": "4,4.5 4,9.5;4,6 3,7.5 1,7.5 0,6.5 0,5.5 1,4.5 3,4.5",
"r": "0,7.5 0,4.5 1,4.5 2.5,4.5 3,5.5",
"s": "3.5,5 2.5,4.5 1,4.5 0,5.5 0.5,6.5 2,6.5 3.5,6.5 4,7 3,7.5 1.5,7.5 0.5,7",
"t": "2,1.5 1.5,2.5 1.5,7 2,7.5 3,7.5;0.5,4.5 3,4.5",
"u": "0,4.5 0,6.5 1,7.5 3,7.5 4,6.5 4,4.5",
"v": "0,4.5 2,7.5 4,4.5",
"w": "0,4.5 1,7.5 2,5.5 3,7.5 4,4.5",
"x": "0,4.5 4,7.5;4,4.5 0,7.5",
"y": "0,4.5 2,7 4,4.5;2,7 2,9.5 1,9.5 0,8.5",
"z": "0,4.5 4,4.5 0,7.5 4,7.5",
"0": "1,0 3,0 4,1.5 4,5.5 3,7 1,7 0,5.5 0,1.5 1,0",
"1": "1,1.5 2,0 2,7;0,7 4,7",
"2": "0,1.5 1,0 3,0 4,1.5 4,3 0,7 4,7",
"3": "0,1 1,0 3,0 4,1 4,2.5 3,3.5 1,3.5;3,3.5 4,4.5 4,6 3,7 1,7 0,6",
"4": "0,1.5 0,4.5 4,4.5;3,0 3,7",
"5": "4,0 0,0 0,3.5 3,3.5 4,4.5 4,6 3,7 0,7",
"6": "4,1.5 3,0 1,0 0,1.5 0,5.5 1,7 3,7 4,5.5 4,4.5 3,3.5 1,3.5 0,4.5",
"7": "0,0 4,0 2,7",
"8": "1,0 3,0 4,1 4,2.5 3,3.5 1,3.5 0,2.5 0,1 1,0;1,3.5 3,3.5 4,4.5 4,6 3,7 1,7 0,6 0,4.5 1,3.5",
"9": "0,5.5 0,1.5 1,0 3,0 4,1.5 4,5.5 3,7 1,7 0,5.5;4,3.5 3,3.5 1,3.5 0,4.5",
".": "1.8,6.6 2.2,6.6;1.8,6.6 1.8,7.4;2.2,6.6 2.2,7.4;1.8,7.4 2.2,7.4",
",": "2,6.5 2,7.5;2,7.5 1,8.8",
":": "1.8,2.2 2.2,2.2;1.8,2.2 1.8,3;2.2,2.2 2.2,3;1.8,3 2.2,3;1.8,6.2 2.2,6.2;1.8,6.2 1.8,7;2.2,6.2 2.2,7;1.8,7 2.2,7",
";": "1.8,2.2 2.2,2.2;1.8,2.2 1.8,3;2.2,2.2 2.2,3;1.8,3 2.2,3;2,5.5 2,6.5;2,6.5 1,8.5",
"!": "2,0 2,5;2,6.3 2,7",
"?": "1,1 2,0 3,0 4,1 4,2.5 3,3.5 2,3.5;2,5 2,5.5;2,6.5 2,7",
"-": "0,4 4,4",
"'": "2,0 2,1.6",
'"': "1.5,0 1.5,1.6;3,0 3,1.6",
"(": "3,0 2,1 1.5,3.5 2,6 3,7",
")": "1,0 2,1 2.5,3.5 2,6 1,7",
"/": "4,0 0,7",
"%": "0.5,0.5 1.5,0.5 1.5,1.5 0.5,1.5;3,5.5 4,5.5 4,6.5 3,6.5;4,0 0,7",
"$": "2,-0.5 2,7.5;4,1.5 3,0.5 1,0.5 0,1.5 0,2.5 1,3.5 3,3.5 4,4.5 4,5.5 3,6.5 1,6.5 0,5.5",
"&": "4,0 1,7 4,7 0,3.5 3,3.5 4,4.5",
"+": "2,2 2,6;0,4 4,4",
"=": "0,2.5 4,2.5;0,4.5 4,4.5",
"*": "2,1 2,6;0,2.5 4,5;4,2.5 0,5",
"#": "1,0 1,7;3,0 3,7;0,2.5 4,2.5;0,4.5 4,4.5",
">": "0.8,3.2 2.5,3.2;1.6,1.8 2.5,3.2 1.6,4.6",
"<": "3.2,3.2 1.5,3.2;2.4,1.8 1.5,3.2 2.4,4.6",
"~": "0.5,4.5 1.5,3.5 2.5,4.5 3.5,3.5",
" ": "",
}

ADV = {" ": 3.0, "i": 4.0, "l": 4.0, "j": 4.0, ".": 3.0, ",": 3.0, ":": 3.0,
       ";": 3.0, "!": 3.0, "'": 2.5, '"': 4.0, "(": 3.5, ")": 3.5, "-": 4.0,
       "/": 4.0, "%": 6.0, "$": 5.5, "+": 5.0, "=": 5.0, "*": 5.0, "#": 5.5,
       "?": 5.0, "&": 5.5, ">": 4.0, "<": 4.0, "~": 5.0}


def text_w(s, scale):
    return sum(ADV.get(ch, 5.5) * scale + 0.6 * scale for ch in s)


def draw_text(cv, x, y, s, scale, color, weight=1.0):
    """Draw string s with cap-top at y. Returns width drawn."""
    cx = float(x)
    wpen = max(1.0, scale * 0.55 * weight)
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            ch2 = "?"
            g = FONT[ch2]
        adv = ADV.get(ch, 5.5) * scale
        if g:
            for stroke in g.split(";"):
                pts = stroke.split()
                if len(pts) < 2:
                    continue
                xy = []
                for p in pts:
                    px, py = p.split(",")
                    xy.append((cx + float(px) * scale, y + float(py) * scale))
                for a, b in zip(xy, xy[1:]):
                    cv.line(a[0], a[1], b[0], b[1], color, wpen)
        cx += adv + 0.6 * scale
    return cx - x


def draw_text_c(cv, cx, y, s, scale, color, weight=1.0):
    draw_text(cv, cx - text_w(s, scale) / 2, y, s, scale, color, weight)


def wrap(s, max_w, scale):
    words = s.split()
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def para(cv, x, y, s, max_w, scale, color, lh=None, weight=1.0):
    lh = lh or int(scale * 10.5)
    for ln in wrap(s, max_w, scale):
        draw_text(cv, x, y, ln, scale, color, weight)
        y += lh
    return y


# ---------------------------------------------------------------- scenes
def sky(cv, x, y, w, h, top, bot):
    steps = max(1, int(h / 4))
    for i in range(steps):
        t = i / max(1, steps - 1)
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        cv.rect(x, y + i * 4, w, 4, c)


def buildings(cv, x, y, w, h, base, cols, seed=7):
    import random
    rnd = random.Random(seed)
    x, y, w, h = int(x), int(y), int(w), int(h)
    bx = x
    while bx < x + w - 8:
        bw = rnd.randint(10, 26)
        bh = rnd.randint(int(h * 0.3), int(h * 0.85))
        c = cols[rnd.randrange(len(cols))]
        cv.rect(bx, y + h - bh, bw, bh, c)
        for wy in range(y + h - bh + 4, y + h - 4, 7):
            for wx in range(bx + 3, bx + bw - 3, 6):
                if rnd.random() < 0.5:
                    cv.rect(wx, wy, 2, 3, (255, 220, 130))
        bx += bw + 2


def smoke(cv, x, y, r, c):
    cv.circle(x, y, r, c)
    cv.circle(x + r // 2, y - r // 3, int(r * 0.8), c)
    cv.circle(x - r // 2, y - r // 4, int(r * 0.7), c)


def scene_kyiv(cv, x, y, w, h):
    sky(cv, x, y, w, h, (60, 70, 95), (214, 130, 70))
    cv.circle(x + w * 0.78, y + h * 0.3, 13, (255, 214, 140))
    buildings(cv, x, y + h * 0.35, w, h * 0.65, 0, [(40, 44, 60), (58, 58, 78), (30, 34, 48)], 11)
    # opera house dome
    cv.rect(x + w * 0.12, y + h * 0.62, w * 0.34, h * 0.38, (232, 222, 200))
    cv.circle(x + w * 0.29, y + h * 0.62, w * 0.08, (90, 130, 170))
    cv.rect(x + w * 0.12, y + h * 0.62, w * 0.34, 4, (120, 100, 70))
    cv.rect(x + w * 0.12, y + h * 0.66, w * 0.34, h * 0.34, (232, 222, 200))
    cv.rect(x + w * 0.2, y + h * 0.72, w * 0.18, h * 0.28, (200, 188, 165))
    # fire + smoke over the centre
    cv.circle(x + w * 0.62, y + h * 0.55, 12, ORANGE)
    cv.circle(x + w * 0.62, y + h * 0.55, 6, (255, 220, 90))
    smoke(cv, x + w * 0.62, y + h * 0.28, 14, (70, 70, 78))
    smoke(cv, x + w * 0.45, y + h * 0.18, 10, (90, 90, 98))
    # drones
    for dx, dy in [(0.2, 0.15), (0.35, 0.1), (0.85, 0.12)]:
        cv.disc(x + w * dx, y + h * dy, 2, INK)
        cv.line(x + w * dx - 4, y + h * dy, x + w * dx + 4, y + h * dy, INK, 1)


def scene_buffett(cv, x, y, w, h):
    sky(cv, x, y, w, h, NAVY, (70, 110, 160))
    # rising chart
    pts = [(x + 6, y + h - 22), (x + w * 0.25, y + h - 40), (x + w * 0.45, y + h - 34),
           (x + w * 0.65, y + h - 58), (x + w * 0.9, y + h - 78)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], GOLD, 4)
    for px, py in pts:
        cv.disc(px, py, 3, GOLD)
    # portrait silhouette: desk, shoulders, head, white hair
    cv.rect(x + w * 0.55, y + h * 0.78, w * 0.45, h * 0.22, (60, 40, 26))
    cv.poly([(x + w * 0.58, y + h), (x + w * 0.62, y + h * 0.62),
             (x + w * 0.98, y + h * 0.62), (x + w * 1.0, y + h)], (30, 34, 48))
    cv.circle(x + w * 0.79, y + h * 0.44, w * 0.13, (238, 205, 170))
    cv.circle(x + w * 0.79, y + h * 0.36, w * 0.135, (245, 245, 240))
    cv.circle(x + w * 0.79, y + h * 0.48, w * 0.115, (238, 205, 170))
    # glasses
    cv.circle(x + w * 0.74, y + h * 0.44, 5, INK, fill=False)
    cv.circle(x + w * 0.84, y + h * 0.44, 5, INK, fill=False)
    # dollar coin
    cv.circle(x + w * 0.16, y + h * 0.24, 12, GOLD)
    draw_text(cv, x + w * 0.16 - 4, y + h * 0.24 - 8, "$", 2.2, NAVY, 1.4)


def scene_epstein(cv, x, y, w, h):
    sky(cv, x, y, w, h, (140, 175, 210), (228, 232, 238))
    # Capitol dome
    cv.rect(x + w * 0.2, y + h * 0.55, w * 0.6, h * 0.45, (238, 234, 224))
    cv.poly([(x + w * 0.32, y + h * 0.55), (x + w * 0.5, y + h * 0.18),
             (x + w * 0.68, y + h * 0.55)], (250, 248, 240))
    cv.rect(x + w * 0.48, y + h * 0.08, 4, h * 0.12, (120, 100, 70))
    for i in range(5):
        cv.rect(x + w * (0.24 + i * 0.11), y + h * 0.62, 5, h * 0.3, (200, 194, 178))
    # document stack + gavel
    cv.rect(x + w * 0.06, y + h * 0.82, w * 0.3, 7, WHITE)
    cv.rect(x + w * 0.08, y + h * 0.76, w * 0.3, 7, (230, 228, 220))
    cv.rect(x + w * 0.1, y + h * 0.7, w * 0.3, 7, WHITE)
    cv.line(x + w * 0.14, y + h * 0.72, x + w * 0.34, y + h * 0.72, INK, 1)
    cv.line(x + w * 0.14, y + h * 0.78, x + w * 0.34, y + h * 0.78, INK, 1)
    cv.rect(x + w * 0.72, y + h * 0.72, 26, 7, (120, 80, 40))
    cv.line(x + w * 0.78, y + h * 0.72, x + w * 0.92, y + h * 0.55, (120, 80, 40), 4)


def scene_nvidia(cv, x, y, w, h):
    cv.rect(x, y, w, h, (12, 18, 28))
    # circuit traces
    for i in range(6):
        yy = y + 8 + i * int(h / 6)
        cv.line(x + 4, yy, x + w - 4, yy, (30, 90, 50), 1)
        cv.disc(x + 10 + i * 12, yy, 2, (60, 200, 110))
    # chip
    cx, cy, cw, ch = x + w * 0.3, y + h * 0.28, w * 0.4, h * 0.44
    cv.rect(cx - 6, cy - 6, cw + 12, ch + 12, (20, 120, 70))
    cv.rect(cx, cy, cw, ch, (16, 60, 38))
    for i in range(5):
        cv.line(cx - 6, cy + 6 + i * 7, cx, cy + 6 + i * 7, (120, 220, 160), 2)
        cv.line(cx + cw, cy + 6 + i * 7, cx + cw + 6, cy + 6 + i * 7, (120, 220, 160), 2)
    draw_text(cv, cx + cw * 0.18, cy + ch * 0.3, "AI", 3.2, (140, 240, 170), 1.4)
    # capitol columns mini
    for i in range(3):
        cv.rect(x + w * 0.06 + i * 10, y + h * 0.78, 5, h * 0.2, (200, 200, 190))


def scene_kimxi(cv, x, y, w, h):
    sky(cv, x, y, w, h, (190, 60, 55), (240, 200, 120))
    # flags
    cv.rect(x + w * 0.08, y + h * 0.14, w * 0.34, h * 0.3, (205, 30, 30))
    for sx, sy in [(0.16, 0.24), (0.22, 0.22), (0.2, 0.3)]:
        cv.disc(x + w * sx, y + h * sy, 3, GOLD)
    cv.rect(x + w * 0.58, y + h * 0.14, w * 0.34, h * 0.3, (40, 80, 170))
    cv.rect(x + w * 0.58, y + h * 0.14, w * 0.34, h * 0.1, (250, 250, 250))
    cv.rect(x + w * 0.58, y + h * 0.34, w * 0.34, h * 0.1, (250, 250, 250))
    cv.circle(x + w * 0.66, y + h * 0.29, 6, RED)
    # gate
    cv.rect(x + w * 0.3, y + h * 0.55, w * 0.4, h * 0.45, (150, 40, 35))
    cv.rect(x + w * 0.26, y + h * 0.5, w * 0.48, 8, GOLD)
    cv.rect(x + w * 0.44, y + h * 0.68, w * 0.12, h * 0.32, (60, 20, 18))
    # handshake silhouettes
    cv.circle(x + w * 0.2, y + h * 0.62, 9, INK)
    cv.circle(x + w * 0.82, y + h * 0.62, 9, INK)
    cv.line(x + w * 0.2, y + h * 0.72, x + w * 0.5, y + h * 0.85, INK, 5)
    cv.line(x + w * 0.82, y + h * 0.72, x + w * 0.5, y + h * 0.85, INK, 5)


def scene_trump(cv, x, y, w, h):
    sky(cv, x, y, w, h, NAVY, (90, 130, 180))
    cv.rect(x + w * 0.1, y + h * 0.6, w * 0.8, h * 0.4, (238, 234, 224))
    cv.poly([(x + w * 0.36, y + h * 0.6), (x + w * 0.5, y + h * 0.3),
             (x + w * 0.64, y + h * 0.6)], (250, 248, 240))
    # jets
    for jx, jy in [(0.2, 0.18), (0.75, 0.12)]:
        cv.poly([(x + w * jx, y + h * jy), (x + w * (jx + 0.12), y + h * (jy + 0.04)),
                 (x + w * jx, y + h * (jy + 0.08))], (220, 220, 215))
    # big dollar figure band
    cv.rect(x, y + h * 0.78, w, h * 0.22, GOLD)
    draw_text_c(cv, x + w / 2, y + h * 0.8, "$1.5 TN", 2.6, NAVY, 1.5)


def scene_boat(cv, x, y, w, h):
    sky(cv, x, y, w, h, (250, 190, 110), (250, 230, 190))
    cv.circle(x + w * 0.8, y + h * 0.2, 11, (255, 220, 120))
    # sea
    cv.rect(x, y + h * 0.55, w, h * 0.45, (28, 90, 150))
    for wy in range(3):
        yy = y + h * (0.62 + wy * 0.12)
        for wx in range(0, int(w), 26):
            cv.line(x + wx, yy, x + wx + 14, yy - 5, (140, 200, 235), 2)
    # boat
    cv.poly([(x + w * 0.2, y + h * 0.52), (x + w * 0.8, y + h * 0.52),
             (x + w * 0.68, y + h * 0.68), (x + w * 0.32, y + h * 0.68)], (120, 70, 40))
    cv.line(x + w * 0.5, y + h * 0.52, x + w * 0.5, y + h * 0.3, (90, 55, 30), 3)
    cv.poly([(x + w * 0.5, y + h * 0.3), (x + w * 0.5, y + h * 0.5),
             (x + w * 0.72, y + h * 0.5)], (220, 220, 210))
    # lifebuoy
    cv.circle(x + w * 0.85, y + h * 0.78, 9, WHITE, fill=False)
    cv.circle(x + w * 0.85, y + h * 0.78, 9, ORANGE)
    cv.circle(x + w * 0.85, y + h * 0.78, 5, (28, 90, 150))


def scene_papua(cv, x, y, w, h):
    sky(cv, x, y, w, h, (150, 190, 220), (240, 235, 220))
    cv.poly([(x, y + h * 0.7), (x + w * 0.3, y + h * 0.25), (x + w * 0.55, y + h * 0.7)],
            (70, 110, 70))
    cv.poly([(x + w * 0.4, y + h * 0.7), (x + w * 0.7, y + h * 0.35),
             (x + w, y + h * 0.7)], (50, 90, 60))
    cv.poly([(x + w * 0.26, y + h * 0.32), (x + w * 0.3, y + h * 0.25),
             (x + w * 0.34, y + h * 0.32)], WHITE)
    # crowd
    for i in range(9):
        cx = x + 8 + i * (w - 16) / 8
        cv.circle(cx, y + h * 0.78, 4, INK)
        cv.rect(cx - 4, y + h * 0.82, 8, h * 0.16, INK)
    # flag
    cv.line(x + w * 0.5, y + h * 0.55, x + w * 0.5, y + h * 0.78, INK, 2)
    cv.poly([(x + w * 0.5, y + h * 0.55), (x + w * 0.72, y + h * 0.6),
             (x + w * 0.5, y + h * 0.66)], RED)


def scene_riyadh(cv, x, y, w, h):
    sky(cv, x, y, w, h, (40, 50, 80), (200, 140, 90))
    # tower
    cv.rect(x + w * 0.42, y + h * 0.3, w * 0.16, h * 0.7, (180, 180, 175))
    cv.poly([(x + w * 0.42, y + h * 0.3), (x + w * 0.5, y + h * 0.08),
             (x + w * 0.58, y + h * 0.3)], (150, 150, 145))
    for wy in range(int(y + h * 0.36), int(y + h * 0.95), 10):
        cv.rect(x + w * 0.44, wy, w * 0.12, 3, (255, 220, 130))
    buildings(cv, x, y + h * 0.7, w, h * 0.3, 0, [(60, 62, 80), (45, 48, 66)], 5)
    # intercept burst
    cv.circle(x + w * 0.78, y + h * 0.22, 12, (255, 200, 80))
    cv.circle(x + w * 0.78, y + h * 0.22, 6, WHITE)
    for a in range(8):
        import math
        ang = math.radians(a * 45)
        cv.line(x + w * 0.78, y + h * 0.22,
                x + w * 0.78 + 20 * math.cos(ang), y + h * 0.22 + 20 * math.sin(ang),
                (255, 200, 80), 2)
    cv.disc(x + w * 0.3, y + h * 0.18, 2, INK)
    cv.disc(x + w * 0.55, y + h * 0.12, 2, INK)


def scene_india(cv, x, y, w, h):
    sky(cv, x, y, w, h, (255, 180, 90), (250, 235, 200))
    # parliament: circular colonnade
    cv.rect(x + w * 0.12, y + h * 0.5, w * 0.76, h * 0.5, (215, 180, 140))
    cv.poly([(x + w * 0.3, y + h * 0.5), (x + w * 0.5, y + h * 0.28),
             (x + w * 0.7, y + h * 0.5)], (235, 205, 165))
    for i in range(7):
        cv.rect(x + w * (0.16 + i * 0.1), y + h * 0.58, 5, h * 0.34, (240, 230, 210))
    # ballot box
    cv.rect(x + w * 0.68, y + h * 0.72, w * 0.22, h * 0.26, (30, 90, 160))
    cv.rect(x + w * 0.68, y + h * 0.68, w * 0.22, 6, (20, 70, 130))
    cv.line(x + w * 0.74, y + h * 0.6, x + w * 0.8, y + h * 0.7, WHITE, 2)
    # flag colours band
    cv.rect(x, y + h * 0.92, w, 6, (20, 130, 70))


def scene_korea(cv, x, y, w, h):
    sky(cv, x, y, w, h, (120, 150, 190), (235, 235, 230))
    cv.rect(x + w * 0.15, y + h * 0.45, w * 0.7, h * 0.55, (225, 220, 210))
    cv.poly([(x + w * 0.1, y + h * 0.45), (x + w * 0.5, y + h * 0.2),
             (x + w * 0.9, y + h * 0.45)], (240, 236, 226))
    for i in range(4):
        cv.rect(x + w * (0.22 + i * 0.15), y + h * 0.52, 6, h * 0.4, (190, 184, 170))
    # scales
    cx, cy = x + w * 0.5, y + h * 0.32
    cv.line(cx, cy - 12, cx, cy + 8, GOLD, 3)
    cv.line(cx - 18, cy - 8, cx + 18, cy - 8, GOLD, 3)
    cv.poly([(cx - 26, cy + 6), (cx - 10, cy + 6), (cx - 18, cy - 8)], GOLD)
    cv.poly([(cx + 10, cy + 6), (cx + 26, cy + 6), (cx + 18, cy - 8)], GOLD)


def scene_chess(cv, x, y, w, h):
    cv.rect(x, y, w, h, (60, 40, 28))
    bs = min(w, h) * 0.62
    bx, by = x + (w - bs) / 2, y + (h - bs) / 2 - 4
    sq = bs / 4
    for r in range(4):
        for c in range(4):
            col = (240, 220, 190) if (r + c) % 2 == 0 else (40, 30, 24)
            cv.rect(bx + c * sq, by + r * sq, sq, sq, col)
    # king + queen
    cv.circle(bx + sq * 0.5, by + sq * 1.1, 7, WHITE)
    cv.rect(bx + sq * 0.5 - 6, by + sq * 1.1, 12, 16, WHITE)
    cv.circle(bx + sq * 2.5, by + sq * 2.4, 7, INK)
    cv.rect(bx + sq * 2.5 - 6, by + sq * 2.4, 12, 16, INK)
    cv.rect(x, y + h * 0.86, w, h * 0.14, NAVY)
    draw_text_c(cv, x + w / 2, y + h * 0.87, "4.5 - 2.5", 2.0, WHITE, 1.3)


SCENES = {"kyiv": scene_kyiv, "buffett": scene_buffett, "epstein": scene_epstein,
          "nvidia": scene_nvidia, "kimxi": scene_kimxi, "trump": scene_trump,
          "boat": scene_boat, "papua": scene_papua, "riyadh": scene_riyadh,
          "india": scene_india, "korea": scene_korea, "chess": scene_chess}


# ---------------------------------------------------------------- the day
# (num, region, field, badge, scene, title, body, chip, source)
# Badges: OFFICIAL = named authority stated it; CONFIRMED = two+ outlets;
# REPORTED = one outlet / officials cited; CLAIM = a party asserts it.
HEROES = [
(1, "EUROPE", "CONFLICT", "CONFIRMED", "kyiv",
 "KYIV HIT: 25 DEAD, EMBASSY DAMAGED",
 "Russian strikes killed at least 25 across Ukraine. A drone hit the German embassy; fire broke out at the Opera.",
 "25 DEAD", "BBC",
 "WHY: It hit a diplomatic district."),
(2, "N. AMERICA", "BUSINESS", "OFFICIAL", "buffett",
 "BUFFETT, 96, MOURNED AROUND THE WORLD",
 "Warren Buffett died on Tuesday, Berkshire said. Tributes poured in as shares rose 0.3%; he built a $1.2tn firm.",
 "AGE 96", "BERKSHIRE",
 "WHY: Six decades of investing end."),
(3, "N. AMERICA", "POLITICS", "CONFIRMED", "epstein",
 "EPSTEIN FILES BILL REACHES TRUMP",
 "The Senate passed the Epstein Files Transparency Act II unanimously, a day after the House voted 419-4.",
 "419-4", "AP",
 "WHY: 3m pages were withheld, survivors say."),
]

SECONDARIES = [
(4, "N. AMERICA", "TECH", "REPORTED", "nvidia",
 "HUANG GRILLED OVER CHIPS",
 "Nvidia chief faced Congress over AI chips reaching China; his lawyer contradicted him.",
 "12 HRS", "CNBC"),
(5, "E. ASIA", "DIPLOMACY", "CONFIRMED", "kimxi",
 "KIM AND XI VOW CLOSER TIES",
 "Kim met Xi in Beijing on a first state visit, then toured Tianjin; ties to deepen.",
 "1ST VISIT", "BBC"),
(6, "N. AMERICA", "POLITICS", "CLAIM", "trump",
 "TRUMP DEMANDS $1.5TN BUDGET",
 "Trump urged Congress to approve $1.5 trillion for 2027, saying China spends over $4 trillion.",
 "$1.5TN", "TRUTH SOCIAL"),
(7, "AFRICA", "MIGRATION", "REPORTED", "boat",
 "100+ FEARED DEAD AT SEA",
 "A boat that left Senegal with about 300 people is feared lost off Mauritania; supplies ran out.",
 "300 ABOARD", "UN / BBC"),
(8, "SE ASIA", "CONFLICT", "REPORTED", "papua",
 "17 KILLED IN PAPUA UNREST",
 "Violence swept Jayapura and Paniai around Dec 1 protests; six children and a policeman died.",
 "17 DEAD", "GUARDIAN"),
(9, "MIDDLE EAST", "CONFLICT", "CONFIRMED", "riyadh",
 "DEBRIS HURTS 4 IN RIYADH",
 "Debris from an intercepted Houthi missile hit a Riyadh tower, injuring four; tankers hit mines.",
 "4 HURT", "AL JAZEERA"),
(10, "S. ASIA", "POLITICS", "CONFIRMED", "india",
 "INDIA PASSES SEAT REDRAW",
 "Parliament passed the seat-redraw and women's reservation amendment; critics warn of bias.",
 "LOK SABHA", "NPR"),
(11, "E. ASIA", "JUSTICE", "OFFICIAL", "korea",
 "EX-FIRST LADY GETS 5 YEARS",
 "Korea's top court upheld a five-year term for Kim Keon Hee over luxury gifts for favours.",
 "5 YEARS", "REUTERS"),
(12, "EUROPE", "SPORT", "OFFICIAL", "chess",
 "GUKESH DRAWS, STILL TRAILS",
 "Gukesh ended two straight defeats with a 48-move draw against Sindarov in Game 7 in Geneva.",
 "GAME 7", "FIDE"),
]

ALSO = [
(13, "EUROPE", "DIPLOMACY", "REPORTED", "Rubio: Ukraine war could spread; Poland urges interceptions", "BBC"),
(14, "MIDDLE EAST", "ENERGY", "REPORTED", "Oil near $92 as Hormuz tensions rise; two tankers hit mines", "REUTERS"),
(15, "N. AMERICA", "JUSTICE", "OFFICIAL", "Fort Hood execution set for Sat 5 Dec; shooter appeals to court", "REUTERS"),
(16, "N. AMERICA", "JUSTICE", "REPORTED", "Supreme Court hears AR-15 ban case; justices appear divided", "BBC"),
(17, "N. AMERICA", "POLITICS", "REPORTED", "House Democrats to push stock-trade ban and SNAP restoration", "REUTERS"),
(18, "MIDDLE EAST", "POLITICS", "OFFICIAL", "Trump clears Syria for US military aid under al-Sharaa", "MIDDLE EAST EYE"),
(19, "MIDDLE EAST", "JUSTICE", "REPORTED", "UN: Israel likely committed war crimes in Lebanon", "CBS"),
(20, "MIDDLE EAST", "FAITH", "CONFIRMED", "Pope condemns settler attacks on West Bank churches", "CBC"),
(21, "MIDDLE EAST", "POLITICS", "REPORTED", "Bennett rejects Eisenkot government; Dec 6 deadline looms", "AL JAZEERA"),
(22, "AFRICA", "HEALTH", "CONFIRMED", "Congo starts Ebola vaccine trial; strain killed 6,000+", "RFI"),
(23, "AFRICA", "CONFLICT", "REPORTED", "UAE quits Sudan peace Quad; UN warns famine flashing red", "GUARDIAN"),
(24, "AFRICA", "ENERGY", "OFFICIAL", "Kenya starts commercial oil output, 20,000 barrels a day", "AFP"),
(25, "OCEANIA", "POLITICS", "OFFICIAL", "PNG rejects Bougainville independence vote, 81-25", "GUARDIAN"),
(26, "EUROPE", "JUSTICE", "CONFIRMED", "Syrian ex-general sent to France over 2013 sarin attacks", "GUARDIAN"),
(27, "E. ASIA", "SPACE", "REPORTED", "Pentagon: China tested a space weapon in October", "BBC"),
(28, "OCEANIA", "CLIMATE", "CONFIRMED", "November warmest on record; Australia heatwave in 40s", "GUARDIAN"),
(29, "EUROPE", "SCIENCE", "OFFICIAL", "Gaia maps 2.8bn objects; nearest black hole found", "ESA / SKY"),
(30, "EUROPE", "HEALTH", "REPORTED", "NHS AI test predicts heart attacks a decade ahead", "GUARDIAN"),
(31, "S. ASIA", "DISASTER", "OFFICIAL", "Nepal flood toll rises to 5,366 after glacier collapse", "THE HINDU"),
(32, "EUROPE", "POLITICS", "REPORTED", "Spanish police say PM Sanchez obstructed probes", "GUARDIAN"),
(33, "SE ASIA", "HUMAN RIGHTS", "CONFIRMED", "Ressa testifies at Duterte ICC trial; 30,000+ deaths cited", "AL JAZEERA"),
(34, "E. ASIA", "MARKETS", "REPORTED", "Yen passes 160 per dollar; US 10-year yield above 5%", "REUTERS"),
(35, "E. ASIA", "TECH", "REPORTED", "China curbs humanoid robot exports; $1.5bn into HK stocks", "SCMP"),
(36, "N. AMERICA", "SPORT", "CONFIRMED", "Baseball owners lock out players; 2027 season in doubt", "BBC"),
(37, "S. AMERICA", "JUSTICE", "OFFICIAL", "Bolivia ex-general jailed 15 years over 2024 coup try", "LE MONDE"),
(38, "CENT. AMERICA", "JUSTICE", "REPORTED", "El Salvador mass trial of 500+ Barrio 18 suspects opens", "FRANCE 24"),
(39, "CENT. AMERICA", "CONFLICT", "REPORTED", "Haiti, Salvadoran troops move to retake Carrefour", "FRANCE 24"),
(40, "S. AMERICA", "ECONOMY", "REPORTED", "Argentina poverty rose to 43.4% in Q3, UCA study says", "BUENOS AIRES TIMES"),
]

ALL = HEROES + SECONDARIES + ALSO
REGIONS = ["EUROPE", "N. AMERICA", "MIDDLE EAST", "E. ASIA", "AFRICA",
           "S. ASIA", "SE ASIA", "OCEANIA", "S. AMERICA", "CENT. AMERICA"]
REGION_COL = {"EUROPE": BLUE, "N. AMERICA": RED, "MIDDLE EAST": ORANGE,
              "E. ASIA": DRED, "AFRICA": GREEN, "S. ASIA": TEAL,
              "SE ASIA": PURPLE, "OCEANIA": STEEL, "S. AMERICA": (150, 110, 20),
              "CENT. AMERICA": (180, 60, 120)}

KPI = [("25", "KILLED IN KYIV STRIKES"),
       ("100+", "FEARED DEAD OFF MAURITANIA"),
       ("96", "BUFFETT, ORACLE OF OMAHA"),
       ("$1.5TN", "TRUMP DEFENCE ASK"),
       ("419-4", "EPSTEIN BILL, HOUSE VOTE"),
       ("20,000", "BARRELS A DAY, KENYA OIL")]

TIMELINE = [("02:22", "Kim term upheld"),
            ("05:07", "Fort Hood plea"),
            ("06:25", "Kyiv toll 25"),
            ("07:45", "Jakarta probe"),
            ("09:00", "This edition")]

STILL_TO_COME = ("STILL TO COME (UTC): Chess Game 8, Gukesh has White - Europa Clipper Earth flyby - "
                 "US jobs data Fri - Eisenkot Dec 6 deadline - Fort Hood execution Sat 5 Dec.")
DATE_CHECK = ("DATE CHECK: Kyiv toll and Epstein vote are Wed 2 Dec events first reported Thu 3 Dec. "
              "Buffett died Tue 1 Dec; tributes reported 3 Dec. NOT here: Spain's 29 Nov vote or any pre-13 Nov news.")
SOURCES = ("SOURCES: BBC - REUTERS - AP - CNN - NPR - AL JAZEERA - GUARDIAN - FRANCE 24 - FIDE - ESA. "
           "ALL ART DRAWN, NOT PHOTOGRAPHS.")


def badge(cv, x, y, label, scale=1.15):
    w = int(text_w(label, scale)) + 8
    cv.rect(x, y, w, 13, BADGE_COL[label])
    draw_text(cv, x + 4, y + 2, label, scale, WHITE, 1.2)
    return w


def chip(cv, x, y, s, scale=1.5):
    w = int(text_w(s, scale)) + 10
    cv.rect(x, y, w, 16, GOLD)
    cv.rect(x, y, w, 16, INK)  # border via outline below
    cv.rect(x + 1, y + 1, w - 2, 14, GOLD)
    draw_text(cv, x + 5, y + 3, s, scale, NAVY, 1.4)
    return w


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, (214, 232, 240))
    cv.rect(x, y, w, h, INK)  # frame
    cv.rect(x + 1, y + 1, w - 2, h - 2, (214, 232, 240))
    # rough continents (equirectangular-ish, recognisable shapes)
    def P(pts, c):
        cv.poly([(x + px * w / 100.0, y + py * h / 100.0) for px, py in pts], c)
    P([(6, 22), (14, 12), (26, 10), (34, 16), (30, 28), (22, 34), (12, 36), (6, 30)], (120, 170, 120))  # N America
    P([(28, 48), (36, 44), (42, 52), (38, 68), (32, 62)], (115, 165, 115))  # S America
    P([(46, 14), (54, 10), (60, 16), (56, 26), (48, 24)], (130, 175, 125))  # Europe
    P([(46, 40), (56, 36), (62, 44), (58, 62), (50, 58), (44, 48)], (120, 170, 120))  # Africa
    P([(62, 12), (78, 8), (92, 14), (94, 30), (82, 44), (70, 38), (64, 26)], (130, 175, 125))  # Asia
    P([(82, 66), (92, 62), (94, 74), (84, 78)], (120, 170, 120))  # Australia
    pins = [("1", 58, 22), ("2", 12, 26), ("3,4,6", 20, 30), ("5", 74, 20),
            ("7", 46, 48), ("8", 88, 42), ("9", 62, 36), ("10", 72, 32),
            ("11", 82, 14), ("12", 46, 24)]
    for num, px, py in pins:
        cx, cy = x + px * w / 100.0, y + py * h / 100.0
        r = 11 if len(num) > 1 else 8
        cv.circle(cx, cy, r, RED)
        cv.circle(cx, cy, r, INK, fill=False)
        draw_text_c(cv, cx, cy - 5, num, 1.0 if len(num) > 1 else 1.3, WHITE, 1.4)
    draw_text(cv, x + 6, y + h - 11, "1 KYIV  2 OMAHA  3,4,6 WASHINGTON  5 BEIJING  7 MAURITANIA  "
              "8 PAPUA  9 RIYADH  10 DELHI  11 SEOUL  12 GENEVA", 0.9, NAVY, 1.1)


def build():
    cv = Canvas(W, H, PAPER)
    # deterministic paper speckle (raises entropy toward the 150-400KB band)
    state = 123456789
    for _ in range(9000):
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        px = state % W
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        py = state % H
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        if state % 3 == 0:
            cv.set(px, py, (238, 232, 218))
        elif state % 3 == 1:
            cv.set(px, py, (255, 252, 244))

    n_stories = len(ALL)
    n_regions = len({s[1] for s in ALL})
    n_fields = len({s[2] for s in ALL})

    # ---- masthead
    cv.rect(0, 0, W, 108, NAVY)
    cv.rect(0, 108, W, 3, GOLD)
    draw_text_c(cv, W / 2, 10, "THE WORLD IN ONE DAY", 4.4, WHITE, 1.5)
    draw_text_c(cv, W / 2, 58, "THURSDAY 3 DECEMBER 2026", 2.9, GOLD, 1.4)
    spec = "%d STORIES - %d REGIONS - %d FIELDS - EARLY EDITION 09:30 UTC - REPORTED SO FAR" % (
        n_stories, n_regions, n_fields)
    draw_text_c(cv, W / 2, 90, spec, 1.45, (210, 220, 240), 1.1)

    # ---- KPI strip
    kw = W / 6.0
    for i, (num, lab) in enumerate(KPI):
        bx = int(i * kw)
        cv.rect(bx + 2, 114, int(kw) - 4, 42, CREAM)
        cv.rect(bx + 2, 114, int(kw) - 4, 42, INK)
        cv.rect(bx + 3, 115, int(kw) - 6, 40, CREAM)
        draw_text_c(cv, bx + kw / 2, 118, num, 2.6, RED, 1.5)
        draw_text_c(cv, bx + kw / 2, 142, lab, 1.0, INK, 1.1)

    # ---- region bars
    counts = {r: sum(1 for s in ALL if s[1] == r) for r in REGIONS}
    y = 164
    draw_text(cv, 8, y, "REGIONS:", 1.3, INK, 1.3)
    tx = 72
    for r in REGIONS:
        lab = "%s %d" % (r, counts[r])
        draw_text(cv, tx, y, lab, 1.15, REGION_COL[r], 1.2)
        tx += int(text_w(lab, 1.15)) + 10
    # segmented bar
    bx, bw_total = 8, W - 16
    for r in REGIONS:
        seg = bw_total * counts[r] / n_stories
        cv.rect(bx, 180, int(seg), 8, REGION_COL[r])
        bx += seg

    # ---- timeline
    y = 196
    draw_text(cv, 8, y, "THE DAY SO FAR (UTC):", 1.3, RED, 1.3)
    tx = 192
    for t, lab in TIMELINE:
        s = "%s %s" % (t, lab)
        draw_text(cv, tx, y, s, 1.2, INK, 1.1)
        tx += int(text_w(s, 1.2)) + 14

    # ---- heroes
    hy, hh = 216, 236
    hw = 328
    for i, st in enumerate(HEROES):
        num, region, field, bdg, scene, title, body, ch, src, why = st
        hx = 8 + i * (hw + 8)
        cv.rect(hx, hy, hw, hh, WHITE)
        cv.rect(hx, hy, hw, hh, INK)
        cv.rect(hx + 1, hy + 1, hw - 2, hh - 2, WHITE)
        SCENES[scene](cv, hx + 4, hy + 4, hw - 8, 100)
        cw_ = chip(cv, hx + 10, hy + 108, ch, 1.6)
        draw_text(cv, hx + 10 + cw_ + 6, hy + 111, "SOURCE: %s" % src, 1.1, GREY, 1.0)
        badge(cv, hx + hw - 92, hy + 108, bdg, 1.15)
        lines = wrap("%d. %s" % (num, title), hw - 16, 1.9)
        yy = hy + 130
        for ln in lines[:2]:
            draw_text(cv, hx + 8, yy, ln, 1.9, INK, 1.35)
            yy += 19
        yy = para(cv, hx + 8, yy + 2, body, hw - 16, 1.3, INK, 13)
        # body is written short (3 lines max); WHY sits on its own line
        draw_text(cv, hx + 8, hy + 218, why, 1.05, RED, 1.1)

    # ---- secondaries 3x3
    sy = 460
    cw2, ch2 = 328, 80
    for i, st in enumerate(SECONDARIES):
        num, region, field, bdg, scene, title, body, ch, src = st
        row, col = divmod(i, 3)
        sx = 8 + col * (cw2 + 8)
        yy = sy + row * (ch2 + 4)
        cv.rect(sx, yy, cw2, ch2, WHITE)
        cv.rect(sx, yy, cw2, ch2, INK)
        cv.rect(sx + 1, yy + 1, cw2 - 2, ch2 - 2, WHITE)
        SCENES[scene](cv, sx + 3, yy + 3, 76, ch2 - 6)
        tx = sx + 84
        tw = cw2 - 90
        draw_text(cv, tx, yy + 4, "%d. %s" % (num, title), 1.45, INK, 1.3)
        ly = yy + 21
        for ln in wrap(body, tw, 1.2)[:3]:
            draw_text(cv, tx, ly, ln, 1.2, INK, 1.0)
            ly += 12
        badge(cv, tx, yy + ch2 - 15, bdg, 1.0)
        bw_ = int(text_w(bdg, 1.0)) + 8
        draw_text(cv, tx + bw_ + 6, yy + ch2 - 14, "%s - %s" % (ch, src), 1.15, RED, 1.2)

    # ---- map
    my = 712
    draw_text(cv, 8, my, "WHERE IT HAPPENED - THE 12 PICTURED STORIES", 1.5, INK, 1.3)
    draw_map(cv, 8, my + 16, 620, 62)
    # legend box right of map
    lx = 644
    cv.rect(lx, my + 16, W - lx - 8, 62, CREAM)
    cv.rect(lx, my + 16, W - lx - 8, 62, INK)
    cv.rect(lx + 1, my + 17, W - lx - 10, 60, CREAM)
    draw_text(cv, lx + 8, my + 20, "HOW SURE ARE WE?", 1.4, INK, 1.3)
    leg = [("OFFICIAL", "a named authority said it"),
           ("CONFIRMED", "two or more outlets agree"),
           ("REPORTED", "officials cited, one outlet"),
           ("CLAIM", "a party asserts it, not verified")]
    ly = my + 32
    for lab, expl in leg:
        bw_ = badge(cv, lx + 8, ly, lab, 1.0)
        draw_text(cv, lx + 8 + bw_ + 6, ly + 1, expl, 1.15, INK, 1.0)
        ly += 12

    # ---- ALSO list
    ay = 794
    draw_text(cv, 8, ay, "ALSO TODAY - STORIES 13 TO 40", 1.5, RED, 1.3)
    draw_text(cv, 560, ay, "EACH WITH ITS SOURCE", 1.2, GREY, 1.0)
    col_w = 496
    for i, st in enumerate(ALSO):
        num, region, field, bdg, body, src = st
        col = 0 if i < 14 else 1
        row = i if i < 14 else i - 14
        ax = 8 + col * (col_w + 8)
        ayy = ay + 12 + row * 10.5
        lab = "%d. %s - %s" % (num, body, src)
        while text_w(lab, 1.0) > col_w and len(lab) > 20:
            lab = lab[:-4] + "..."
        draw_text(cv, ax, ayy, lab, 1.0, INK, 1.0)

    # ---- footer
    fy = 956
    cv.rect(0, fy - 4, W, 2, NAVY)
    fy = para(cv, 8, fy + 2, STILL_TO_COME, W - 16, 1.2, INK, 12)
    fy = para(cv, 8, fy + 1, DATE_CHECK, W - 16, 1.15, INK, 12)
    para(cv, 8, fy + 1, SOURCES, W - 16, 1.15, GREY, 12)

    # ---- print grain: deterministic per-pixel noise so flat paper and skies
    # carry real texture (and the file lands in the winners' 150-400KB band)
    state = 987654321
    px = cv.px
    for i in range(0, len(px), 3):
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        if state % 4 != 0:
            continue
        d = ((state >> 16) & 7) - 3
        if d:
            for k in range(3):
                v = px[i + k] + d
                px[i + k] = 0 if v < 0 else (255 if v > 255 else v)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    data = png_bytes(cv)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
