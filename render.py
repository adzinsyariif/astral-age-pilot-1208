#!/usr/bin/env python3
"""Astral Age — pilot video renderer (pure stdlib, no network).

Renders 8 procedural 540x960 scene stills (PNG) + a 60 s synth-pad WAV.
ffmpeg (build machine only) assembles the 1080x1920 vertical MP4.
Everything is original: drawn geometry, generated tones, invented titles.

Run:  python3 render.py        (from anywhere; paths resolve to this file)
Out:  scenes/scene-N.png, audio.wav
"""
import math
import os
import random
import struct
import sys
import wave
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 540, 960

# ---------------------------------------------------------------- PNG writer
def write_png(path, w, h, px):
    """px: bytearray of RGB rows, w*h*3 bytes. Pure stdlib PNG (filter 0)."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)

# ---------------------------------------------------------------- 5x7 font
FONT = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01110","10001","10000","10000","10000","10001","01110"],
    "D": ["11110","10001","10001","10001","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01110","10001","10000","10111","10001","10001","01111"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["01110","00100","00100","00100","00100","00100","01110"],
    "J": ["00111","00010","00010","00010","00010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10001","10011","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00110","01000","10000","11111"],
    "3": ["11111","00010","00100","00010","00001","10001","01110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","11110","00001","00001","10001","01110"],
    "6": ["00110","01000","10000","11110","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00010","01100"],
    "-": ["00000","00000","00000","01110","00000","00000","00000"],
    ".": ["00000","00000","00000","00000","00000","01100","01100"],
    "!": ["00100","00100","00100","00100","00100","00000","00100"],
    " ": ["00000","00000","00000","00000","00000","00000","00000"],
}

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    # -- fast solid row fill
    def _row_fill(self, y, x0, x1, r, g, b):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0); x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:(y * self.w + x1 + 1) * 3] = bytes((r, g, b)) * (x1 - x0 + 1)

    def vgrad(self, stops):
        """stops: list of (pos0..1, (r,g,b)); vertical gradient."""
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            for k in range(len(stops) - 1):
                p0, c0 = stops[k]; p1, c1 = stops[k + 1]
                if p0 <= t <= p1:
                    f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
                    r = int(c0[0] + (c1[0] - c0[0]) * f)
                    g = int(c0[1] + (c1[1] - c0[1]) * f)
                    b = int(c0[2] + (c1[2] - c0[2]) * f)
                    break
            else:
                r, g, b = stops[-1][1]
            self._row_fill(y, 0, self.w - 1, r, g, b)

    def blend_px(self, x, y, r, g, b, a):
        """Additive-ish alpha blend of one pixel; a in 0..255."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            ia = 255 - a
            px = self.px
            px[i] = (px[i] * ia + r * a) // 255
            px[i + 1] = (px[i + 1] * ia + g * a) // 255
            px[i + 2] = (px[i + 2] * ia + b * a) // 255

    def disc(self, cx, cy, rad, color, alpha=255):
        """Filled circle, solid or alpha-blended."""
        r, g, b = color
        rad = int(rad)
        if rad <= 0:
            return
        r2 = rad * rad
        for y in range(max(0, cy - rad), min(self.h - 1, cy + rad) + 1):
            dy = y - cy
            hw = int(math.sqrt(max(0, r2 - dy * dy)))
            if alpha >= 255:
                self._row_fill(y, cx - hw, cx + hw, r, g, b)
            else:
                for x in range(max(0, cx - hw), min(self.w - 1, cx + hw) + 1):
                    self.blend_px(x, y, r, g, b, alpha)

    def glow(self, cx, cy, rad, color, peak=200):
        """Soft radial glow: single disc with quadratic falloff."""
        r, g, b = color
        rad = int(rad)
        if rad <= 0:
            return
        r2 = rad * rad
        y0 = max(0, cy - rad); y1 = min(self.h - 1, cy + rad)
        for y in range(y0, y1 + 1):
            dy = y - cy
            rem = r2 - dy * dy
            if rem <= 0:
                continue
            hw = int(math.sqrt(rem))
            x0 = max(0, cx - hw); x1 = min(self.w - 1, cx + hw)
            base = (y * self.w) * 3
            for x in range(x0, x1 + 1):
                dx = x - cx
                d2 = dx * dx + dy * dy
                f = (r2 - d2) / r2
                a = int(peak * f * f)
                if a > 0:
                    i = base + x * 3
                    ia = 255 - a
                    px = self.px
                    px[i] = (px[i] * ia + r * a) // 255
                    px[i + 1] = (px[i + 1] * ia + g * a) // 255
                    px[i + 2] = (px[i + 2] * ia + b * a) // 255

    def poly(self, pts, color):
        """Scanline-filled polygon, solid color."""
        r, g, b = color
        ys = [p[1] for p in pts]
        ymin = max(0, int(min(ys))); ymax = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self._row_fill(y, int(xs[k]), int(xs[k + 1]), r, g, b)

    def chrome_poly(self, pts, phase=0.0):
        """Scanline polygon filled with horizontal chrome bands."""
        ys = [p[1] for p in pts]
        ymin = max(0, int(min(ys))); ymax = min(self.h - 1, int(max(ys)))
        n = len(pts)
        span = max(1, ymax - ymin)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            t = (y - ymin) / span + phase
            r, g, b = chrome_band(t)
            for k in range(0, len(xs) - 1, 2):
                self._row_fill(y, int(xs[k]), int(xs[k + 1]), r, g, b)

    def line(self, x0, y0, x1, y1, color, thick=1):
        """Thick line as a chain of small discs."""
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        rad = max(1, thick // 2)
        for s in range(steps + 1):
            t = s / steps
            x = int(x0 + (x1 - x0) * t); y = int(y0 + (y1 - y0) * t)
            self.disc(x, y, rad, color)

    def circle_outline(self, cx, cy, rad, color, thick=2):
        steps = max(24, int(2 * math.pi * rad / 3))
        for s in range(steps + 1):
            a = 2 * math.pi * s / steps
            self.disc(int(cx + rad * math.cos(a)), int(cy + rad * math.sin(a)),
                      max(1, thick // 2), color)

    def star(self, x, y, size, color, flare=False):
        """Bright point with optional cross flare."""
        r, g, b = color
        self.disc(x, y, max(1, size), (255, 255, 255))
        self.glow(x, y, size * 4, color, peak=90)
        if flare:
            self.line(x - size * 5, y, x + size * 5, y, color, 1)
            self.line(x, y - size * 5, x, y + size * 5, color, 1)

    def starfield(self, rng, n, y0=0, y1=None, bright=0.12):
        y1 = self.h if y1 is None else y1
        for _ in range(n):
            x = rng.randint(0, self.w - 1)
            y = rng.randint(y0, y1 - 1)
            s = rng.choice([1, 1, 1, 2, 2, 3])
            c = rng.choice([(255, 255, 255), (200, 220, 255), (255, 220, 240),
                            (180, 255, 240), (255, 240, 200)])
            if rng.random() < bright:
                self.star(x, y, s, c, flare=(s >= 3 and rng.random() < 0.5))
            else:
                self.disc(x, y, s, c)

    def text(self, s, cx, y, scale, color, glow_color=None):
        """Centered bitmap text; returns text height in px."""
        s = s.upper()
        cw = 6 * scale
        total = len(s) * cw - scale
        x = cx - total // 2
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        px0 = x + gx * scale; py0 = y + gy * scale
                        if glow_color is not None:
                            self.glow(px0 + 2 * scale, py0 + 3 * scale,
                                      3 * scale, glow_color, peak=70)
                        for yy in range(py0, py0 + scale):
                            self._row_fill(yy, px0, px0 + scale - 1, *color)
            x += cw
        return 7 * scale

# ---------------------------------------------------------------- chrome & sky
def chrome_band(t):
    """Airbrushed chrome: alternating bright/dark horizontal bands."""
    band = 0.5 + 0.5 * math.sin(t * math.pi * 7.0)
    bright = 0.45 + 0.55 * band
    top = max(0.0, 1.0 - t * 3.0)          # hot highlight near the top
    bright = min(1.0, bright + top * 0.55)
    base = (205, 215, 232)
    return (int(base[0] * bright), int(base[1] * bright), int(base[2] * bright))

def chrome_disc(cv, cx, cy, rad):
    for y in range(max(0, cy - rad), min(cv.h - 1, cy + rad) + 1):
        dy = y - cy
        rem = rad * rad - dy * dy
        if rem <= 0:
            continue
        hw = int(math.sqrt(rem))
        t = (y - (cy - rad)) / (2.0 * rad)
        r, g, b = chrome_band(t)
        cv._row_fill(y, cx - hw, cx + hw, r, g, b)
    # rim light
    cv.circle_outline(cx, cy, rad, (240, 248, 255), 3)

def chrome_ring(cv, cx, cy, rx, ry, thick, tilt=0.35):
    """Tilted elliptical ring (sheared per row), chrome-banded."""
    for y in range(max(0, cy - ry - thick), min(cv.h - 1, cy + ry + thick) + 1):
        dy = y - cy
        ccx = cx + int((y - cy) * tilt)
        for (orx, ory, inner) in ((rx, ry, False), (rx - thick, ry - thick // 2, True)):
            q = 1.0 - (dy * dy) / float(ory * ory)
            if q <= 0:
                continue
            hw = int(orx * math.sqrt(q))
            t = (y - (cy - ry)) / (2.0 * ry)
            r, g, b = chrome_band(t)
            if inner:
                cv._row_fill(y, ccx - hw, ccx + hw, 8, 6, 26)  # punch the hole
            else:
                cv._row_fill(y, ccx - hw, ccx + hw, r, g, b)

def nebula(cv, rng, clouds, palette):
    """Airbrushed nebula: big soft overlapping glows + stars."""
    for _ in range(clouds):
        x = rng.randint(-60, cv.w + 60)
        y = rng.randint(0, cv.h)
        rad = rng.randint(90, 260)
        col = rng.choice(palette)
        cv.glow(x, y, rad, col, peak=rng.randint(28, 60))

def crystal(cv, x, y, wdt, hgt, color, edge=(235, 245, 255)):
    """Faceted crystal shard pointing up."""
    pts = [(x, y - hgt), (x + wdt // 2, y - hgt // 3),
           (x + wdt // 3, y), (x - wdt // 3, y), (x - wdt // 2, y - hgt // 3)]
    cv.poly(pts, color)
    cv.line(x, y - hgt, x, y, edge, 2)
    cv.line(x, y - hgt, x + wdt // 2, y - hgt // 3, edge, 1)
    cv.line(x, y - hgt, x - wdt // 2, y - hgt // 3, edge, 1)
    cv.glow(x, y - hgt, 26, (190, 230, 255), peak=80)

# ---------------------------------------------------------------- characters
CLOAK = (64, 34, 108)       # deep violet cloak
CLOAK_DARK = (38, 18, 66)
TRIM = (90, 240, 235)       # cyan trim — the traveller's signature
HOOD = (30, 14, 52)

def draw_traveller(cv, x, y, s, back=True, staff=True, orb=True, glow_eyes=True,
                  orb_color=(225, 250, 255), orb_glow=(120, 235, 255)):
    """Hooded traveller. (x, y) = ground point under the cloak hem.
    s = height in px. back=True: seen from behind (shots 1 & 8)."""
    # cloak: wide hooded robe, wavy hem
    hem_y = y
    sh_y = y - int(0.78 * s)
    cv.poly([(x - int(0.30 * s), sh_y), (x + int(0.30 * s), sh_y),
             (x + int(0.52 * s), hem_y - int(0.06 * s)),
             (x + int(0.26 * s), hem_y), (x, hem_y - int(0.05 * s)),
             (x - int(0.26 * s), hem_y), (x - int(0.52 * s), hem_y - int(0.06 * s))],
            CLOAK)
    # cloak fold shading
    cv.poly([(x - int(0.10 * s), sh_y + 4), (x + int(0.10 * s), sh_y + 4),
             (x + int(0.16 * s), hem_y - int(0.05 * s)),
             (x - int(0.16 * s), hem_y - int(0.05 * s))], CLOAK_DARK)
    # cyan trim along the hem and shoulders
    cv.line(x - int(0.52 * s), hem_y - int(0.06 * s),
            x - int(0.26 * s), hem_y, TRIM, 3)
    cv.line(x + int(0.26 * s), hem_y,
            x + int(0.52 * s), hem_y - int(0.06 * s), TRIM, 3)
    cv.line(x - int(0.30 * s), sh_y, x + int(0.30 * s), sh_y, TRIM, 2)
    # sash
    cv.line(x - int(0.34 * s), y - int(0.42 * s),
            x + int(0.34 * s), y - int(0.42 * s), (255, 190, 90), 4)
    # hood
    hx, hy, hr = x, sh_y - int(0.16 * s), int(0.30 * s)
    cv.disc(hx, hy, hr, HOOD)
    cv.disc(hx, hy + int(0.05 * s), int(hr * 0.72), (8, 4, 18))  # face shadow
    if back:
        # hood point + faint starlight rim
        cv.poly([(hx - int(0.10 * s), hy - hr), (hx + int(0.10 * s), hy - hr),
                 (hx, hy - hr - int(0.16 * s))], HOOD)
        cv.circle_outline(hx, hy, hr, (120, 90, 190), 2)
    else:
        if glow_eyes:
            cv.disc(hx - int(0.09 * s), hy, max(2, int(0.035 * s)), (140, 250, 255))
            cv.disc(hx + int(0.09 * s), hy, max(2, int(0.035 * s)), (140, 250, 255))
            cv.glow(hx, hy, int(0.22 * s), (90, 220, 255), peak=70)
        # small sigil mark on the forehead
        cv.disc(hx, hy - int(0.16 * s), max(2, int(0.03 * s)), (255, 200, 110))
    # staff with glowing orb
    if staff:
        sx0, sy0 = x + int(0.48 * s), sh_y + int(0.05 * s)
        sx1, sy1 = x + int(0.62 * s), hem_y - int(0.02 * s)
        cv.line(sx0, sy0, sx1, sy1, (150, 150, 170), 5)
        if orb:
            cv.glow(sx0, sy0 - 8, 34, orb_glow, peak=200)
            cv.disc(sx0, sy0 - 8, 11, orb_color)

def draw_sigil(cv, cx, cy, r, color=(140, 240, 255), core=(255, 215, 130)):
    """Glowing magic circle: ring, 5-point star, rune ticks."""
    cv.glow(cx, cy, int(r * 1.5), color, peak=90)
    cv.circle_outline(cx, cy, r, color, 4)
    cv.circle_outline(cx, cy, int(r * 0.72), color, 2)
    pts = []
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        pts.append((int(cx + r * 0.92 * math.cos(a)), int(cy + r * 0.92 * math.sin(a))))
    order = [0, 2, 4, 1, 3, 0]
    for a, b in zip(order, order[1:]):
        cv.line(pts[a][0], pts[a][1], pts[b][0], pts[b][1], color, 3)
    for k in range(12):
        a = k * math.pi / 6
        x0 = int(cx + r * 1.12 * math.cos(a)); y0 = int(cy + r * 1.12 * math.sin(a))
        x1 = int(cx + r * 1.28 * math.cos(a)); y1 = int(cy + r * 1.28 * math.sin(a))
        cv.line(x0, y0, x1, y1, core, 2)
    cv.glow(cx, cy, int(r * 0.3), core, peak=190)
    cv.disc(cx, cy, max(4, int(r * 0.10)), (255, 250, 235))

def caption(cv, text, y=900, scale=3, color=(150, 230, 235)):
    cv.text(text, W // 2, y, scale, color)

# ---------------------------------------------------------------- scenes
def scene1(rng):
    """OPENING — traveller from behind before a ringed chrome planet."""
    cv = Canvas()
    cv.vgrad([(0.0, (10, 6, 34)), (0.45, (52, 16, 88)), (0.75, (120, 32, 96)),
              (1.0, (24, 8, 44))])
    nebula(cv, rng, 14, [(255, 90, 170), (120, 80, 255), (60, 200, 220), (255, 140, 90)])
    cv.starfield(rng, 260)
    cv.glow(270, 300, 260, (255, 120, 190), peak=70)
    chrome_disc(cv, 270, 300, 150)
    chrome_ring(cv, 270, 300, 235, 62, 26)
    cv.glow(270, 300, 210, (255, 160, 210), peak=40)
    # ground mist
    cv.glow(270, 930, 320, (90, 60, 160), peak=60)
    draw_traveller(cv, 270, 910, 300, back=True)
    draw_sigil(cv, 270, 185, 32)
    cv.text("ASTRAL AGE", W // 2, 72, 6, (245, 240, 255), glow_color=(150, 90, 255))
    cv.text("ONE MINUTE OF STAR MAGIC", W // 2, 132, 3, (170, 230, 240))
    return cv

def scene2(rng):
    """THE GATE OPENS — chrome causeway between crystal spires."""
    cv = Canvas()
    cv.vgrad([(0.0, (8, 10, 40)), (0.5, (30, 60, 110)), (0.8, (90, 40, 110)),
              (1.0, (20, 10, 40))])
    nebula(cv, rng, 12, [(80, 200, 255), (180, 90, 255), (255, 120, 160)])
    cv.starfield(rng, 220)
    # crystal spires left / right
    crystal(cv, 60, 700, 70, 320, (120, 90, 200))
    crystal(cv, 130, 760, 54, 220, (90, 140, 220))
    crystal(cv, 480, 700, 70, 330, (140, 100, 210))
    crystal(cv, 420, 780, 48, 200, (90, 160, 230))
    # causeway: chrome perspective strip
    cv.poly([(150, 960), (390, 960), (300, 560), (240, 560)], (160, 165, 190))
    for k in range(6):
        t = k / 6.0
        y = int(560 + (960 - 560) * t * t)
        # causeway half-width at this height (edges 240->150 / 300->390)
        hwdt = int(30 + (y - 560) / 400.0 * 90)
        cv.line(270 - hwdt, y, 270 + hwdt, y, chrome_band(t), 3)
    cv.glow(270, 520, 120, (140, 230, 255), peak=110)
    draw_traveller(cv, 270, 780, 210, back=True)
    caption(cv, "THE GATE OPENS")
    return cv

def scene3(rng):
    """CLOSE-UP — the traveller's glowing eyes under the hood."""
    cv = Canvas()
    cv.vgrad([(0.0, (6, 4, 24)), (0.6, (40, 16, 70)), (1.0, (14, 6, 30))])
    nebula(cv, rng, 8, [(150, 80, 255), (80, 200, 230)])
    cv.starfield(rng, 200)
    cv.glow(270, 420, 300, (140, 90, 220), peak=80)
    draw_traveller(cv, 270, 990, 600, back=False)
    # sigil mark glow on the forehead
    cv.glow(270, 250, 60, (255, 200, 110), peak=90)
    caption(cv, "THE TRAVELLER REMEMBERS")
    return cv

def scene4(rng):
    """THE SIGIL WAKES — staff raised, magic circle blazing in the sky."""
    cv = Canvas()
    cv.vgrad([(0.0, (12, 6, 40)), (0.5, (80, 20, 100)), (1.0, (30, 8, 50))])
    nebula(cv, rng, 14, [(255, 100, 180), (255, 180, 90), (140, 90, 255)])
    cv.starfield(rng, 240)
    draw_sigil(cv, 270, 300, 150)
    cv.glow(270, 300, 220, (255, 190, 120), peak=60)
    # ground
    cv.poly([(0, 960), (540, 960), (540, 820), (0, 820)], (26, 12, 52))
    cv.glow(270, 900, 260, (120, 70, 180), peak=50)
    draw_traveller(cv, 200, 900, 340, back=False)
    # raised beam from the orb toward the sigil
    cv.line(255, 480, 268, 360, (150, 240, 255), 4)
    cv.glow(255, 470, 40, (150, 240, 255), peak=180)
    caption(cv, "THE SIGIL WAKES")
    return cv

def scene5(rng):
    """THE TEMPLE — floating chrome monoliths, traveller small below."""
    cv = Canvas()
    cv.vgrad([(0.0, (8, 8, 36)), (0.55, (60, 30, 100)), (1.0, (18, 10, 40))])
    nebula(cv, rng, 12, [(120, 100, 255), (255, 130, 170), (70, 210, 220)])
    cv.starfield(rng, 240)
    cv.glow(270, 260, 200, (255, 150, 200), peak=60)
    # floating chrome pyramids / monoliths
    for mi, (x, y, s) in enumerate([(120, 300, 90), (420, 260, 110), (270, 180, 70),
                                    (80, 480, 60), (460, 470, 64)]):
        cv.chrome_poly([(x, y - s), (x + s // 2, y), (x, y + s // 3),
                        (x - s // 2, y)], phase=mi * 0.13)
        cv.line(x, y - s, x + s // 2, y, (240, 248, 255), 2)
        cv.line(x, y - s, x - s // 2, y, (240, 248, 255), 2)
        cv.glow(x, y, s, (150, 200, 255), peak=40)
    # ground
    cv.poly([(0, 960), (540, 960), (540, 830), (0, 830)], (22, 10, 46))
    crystal(cv, 90, 870, 46, 130, (130, 100, 210))
    crystal(cv, 460, 880, 40, 110, (100, 150, 220))
    draw_traveller(cv, 270, 900, 230, back=True)
    caption(cv, "THE TEMPLE OF CHROME")
    return cv

def scene6(rng):
    """THE STAR GATE — traveller adrift in a vortex of light streaks."""
    cv = Canvas()
    cv.vgrad([(0.0, (4, 4, 26)), (0.5, (50, 20, 90)), (1.0, (10, 30, 60))])
    nebula(cv, rng, 16, [(90, 180, 255), (255, 110, 190), (140, 90, 255)])
    # vortex streaks radiating from centre
    cx, cy = 270, 430
    for k in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.randint(60, 130); r1 = r0 + rng.randint(90, 260)
        col = rng.choice([(150, 220, 255), (255, 150, 210), (255, 230, 160), (190, 160, 255)])
        cv.line(int(cx + r0 * math.cos(a)), int(cy + r0 * math.sin(a)),
                int(cx + r1 * math.cos(a)), int(cy + r1 * math.sin(a)), col, 2)
    cv.glow(cx, cy, 190, (200, 160, 255), peak=90)
    draw_sigil(cv, cx, 400, 90)
    cv.starfield(rng, 200)
    draw_traveller(cv, 270, 830, 300, back=True)
    caption(cv, "THROUGH THE STAR GATE")
    return cv

def scene7(rng):
    """THE CRYSTAL HEART — a giant living crystal, traveller before it."""
    cv = Canvas()
    cv.vgrad([(0.0, (6, 10, 34)), (0.5, (30, 70, 110)), (1.0, (16, 8, 36))])
    nebula(cv, rng, 10, [(90, 220, 255), (160, 120, 255)])
    cv.starfield(rng, 200)
    cv.glow(270, 420, 320, (140, 230, 255), peak=100)
    # giant crystal entity
    crystal(cv, 270, 640, 260, 480, (110, 190, 235))
    cv.poly([(270, 160), (330, 420), (270, 640), (210, 420)], (170, 220, 255))
    cv.line(270, 160, 270, 640, (240, 250, 255), 3)
    cv.glow(270, 300, 120, (200, 245, 255), peak=140)
    # ground + traveller kneeling small before it
    cv.poly([(0, 960), (540, 960), (540, 850), (0, 850)], (20, 12, 44))
    draw_traveller(cv, 270, 920, 210, back=True)
    caption(cv, "THE CRYSTAL HEART", y=868)
    return cv

def scene8(rng):
    """FINALE — same framing as the opening; the traveller holds the light."""
    cv = Canvas()
    cv.vgrad([(0.0, (14, 8, 44)), (0.45, (70, 24, 100)), (0.75, (150, 60, 110)),
              (1.0, (30, 10, 48))])
    nebula(cv, rng, 14, [(255, 140, 120), (255, 190, 90), (150, 100, 255), (90, 220, 230)])
    cv.starfield(rng, 280)
    cv.glow(270, 300, 280, (255, 170, 120), peak=80)
    chrome_disc(cv, 270, 300, 150)
    chrome_ring(cv, 270, 300, 235, 62, 26)
    cv.glow(270, 930, 320, (120, 70, 170), peak=60)
    # same framing as the opening, but the staff orb now burns gold
    draw_traveller(cv, 270, 910, 300, back=True,
                   orb_color=(255, 245, 220), orb_glow=(255, 210, 120))
    draw_sigil(cv, 270, 185, 32)
    cv.text("ASTRAL AGE", W // 2, 72, 6, (255, 244, 220), glow_color=(255, 170, 90))
    cv.text("THE PILOT BEGINS", W // 2, 132, 3, (255, 220, 170))
    return cv

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]

# ---------------------------------------------------------------- audio
# Original synth pads: four dreamy chords, detuned sines + slow arpeggio.
CHORDS = [
    [110.00, 130.81, 164.81, 246.94],   # Am9
    [87.31, 110.00, 130.81, 164.81],    # Fmaj7
    [130.81, 164.81, 196.00, 246.94],   # Cmaj7
    [98.00, 123.47, 146.83, 164.81],    # G6
]
ARP_NOTES = [220.00, 261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 659.25]

def make_audio(path, seconds=60.0, sr=22050):
    n = int(seconds * sr)
    table = [math.sin(2 * math.pi * i / 8192) for i in range(8192)]
    def lookup(phase):
        return table[int(phase) & 8191]
    chord_len = seconds / len(CHORDS)
    out = [0.0] * n
    # pad voices: each chord note = sine + detuned sine + soft octave
    for ci, chord in enumerate(CHORDS):
        start = int(ci * chord_len * sr)
        end = int(min(n, (ci + 1) * chord_len * sr + 2 * sr))
        for freq in chord:
            p1 = 0.0; p2 = 0.0; p3 = 0.0
            s1 = freq * 8192 / sr
            s2 = freq * 1.004 * 8192 / sr
            s3 = freq * 2.0 * 8192 / sr
            for i in range(start, end):
                t = (i - start) / sr
                # smooth attack / release across the chord window
                env = min(1.0, t / 3.0)
                rel = max(0.0, (end - i) / sr)
                if rel < 2.0:
                    env *= rel / 2.0
                v = (lookup(p1) + 0.7 * lookup(p2) + 0.25 * lookup(p3)) * env * 0.11
                out[i] += v
                p1 += s1; p2 += s2; p3 += s3
    # slow pentatonic sparkle arpeggio, one note every 0.75 s
    step = int(0.75 * sr)
    for k in range(0, n, step):
        freq = ARP_NOTES[(k // step) % len(ARP_NOTES)]
        p1 = 0.0; p2 = 0.0
        s1 = freq * 8192 / sr; s2 = freq * 2.0 * 8192 / sr
        dur = min(step * 3, n - k)
        for i in range(dur):
            env = math.exp(-3.0 * i / dur)
            out[k + i] += (lookup(p1) + 0.3 * lookup(p2)) * env * 0.10
            p1 += s1; p2 += s2
    # global fade in/out + normalise
    peak = max(max(out), -min(out), 1e-9)
    gain = 0.8 / peak
    frames = bytearray()
    for i, v in enumerate(out):
        env = min(1.0, i / (2 * sr))
        if i > n - 3 * sr:
            env *= (n - i) / (3 * sr)
        s = int(max(-32767, min(32767, v * gain * env)))
        frames += struct.pack("<h", s)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))

# ---------------------------------------------------------------- main
def main():
    scenes_dir = os.path.join(HERE, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)
    for idx, fn in enumerate(SCENES):
        rng = random.Random(1208 + idx * 77)
        cv = fn(rng)
        out = os.path.join(scenes_dir, "scene-%d.png" % idx)
        write_png(out, W, H, cv.px)
        print("scene %d -> %s" % (idx, out))
    audio = os.path.join(HERE, "audio.wav")
    make_audio(audio)
    print("audio -> %s" % audio)

if __name__ == "__main__":
    main()
