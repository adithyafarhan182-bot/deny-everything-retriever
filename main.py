#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, zero remorse.

Pure-stdlib editorial cartoon. A tiny supersampling rasterizer (2x) draws
bold vector-style shapes -- polygons, ellipses, thick strokes, fluff clouds
and a hand-stroked speech bubble -- then box-downsamples to 1024x1024 and
writes a real PNG to /output/entry.png. Deterministic, no network.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
CW, CH = W * S, H * S

INK = (58, 38, 28)         # warm brown outline
WALL = (246, 231, 199)
WALL_D = (238, 216, 178)
FLOOR = (196, 116, 82)
FLOOR_D = (176, 98, 68)
SUN = (252, 214, 120)
SUN_RING = (240, 178, 84)
TEAL = (23, 107, 112)
TEAL_D = (16, 82, 88)
TEAL_L = (42, 140, 143)
CORAL = (224, 84, 66)
CORAL_D = (190, 60, 48)
GOLD = (232, 164, 76)
GOLD_D = (196, 124, 48)
GOLD_L = (246, 196, 116)
CREAM = (253, 240, 214)
FLUFF = (255, 252, 246)
FLUFF_SH = (203, 216, 228)
PINK = (238, 150, 140)
RED = (198, 52, 52)


class Canvas:
    def __init__(self):
        self.buf = bytearray(CW * CH * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
        if x1 < x0:
            return
        row = (y * CW + x0) * 3
        self.buf[row:row + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def poly(self, pts, color):
        """Scanline polygon fill. pts in 1024-space."""
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(p)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                ax, ay = p[i]
                bx, by = p[(i + 1) % n]
                if (ay <= yc < by) or (by <= yc < ay):
                    xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), color)

    def ellipse_pts(self, cx, cy, rx, ry, rot=0.0, seg=56):
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(seg):
            t = 2 * math.pi * i / seg
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        return pts

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, outline=None, ow=5):
        if outline is not None:
            self.poly(self.ellipse_pts(cx, cy, rx + ow, ry + ow, rot), outline)
        self.poly(self.ellipse_pts(cx, cy, rx, ry, rot), color)

    def circle(self, cx, cy, r, color):
        cx, cy, r = cx * S, cy * S, r * S
        for y in range(int(cy - r), int(cy + r) + 1):
            dy = y + 0.5 - cy
            if abs(dy) >= r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            self._span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), color)

    def line(self, pts, width, color, closed=False):
        """Thick round-capped stroke through pts (1024-space)."""
        seq = list(pts) + ([pts[0]] if closed else [])
        r = width / 2.0
        for (ax, ay), (bx, by) in zip(seq, seq[1:]):
            dist = math.hypot(bx - ax, by - ay)
            steps = max(1, int(dist / max(1.5, r * 0.55)))
            for i in range(steps + 1):
                t = i / steps
                self.circle(ax + (bx - ax) * t, ay + (by - ay) * t, r, color)

    def rrect_pts(self, x0, y0, x1, y1, r):
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for i in range(9):
                t = math.radians(a0 + i * 11.25)
                pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        return pts

    def rrect(self, x0, y0, x1, y1, r, color, outline=None, ow=5):
        if outline is not None:
            self.poly(self.rrect_pts(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow), outline)
        self.poly(self.rrect_pts(x0, y0, x1, y1, r), color)

    def bezier(self, p0, p1, p2, p3, n=28):
        pts = []
        for i in range(n + 1):
            t = i / n
            u = 1 - t
            pts.append((
                u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
        return pts

    def cloud(self, cx, cy, scale, bumps):
        """A fluff puff: union of circles, one clean ink outline, soft shading."""
        for dx, dy, r in bumps:
            self.circle(cx + dx * scale, cy + dy * scale, r * scale + 4.5, INK)
        for dx, dy, r in bumps:
            self.circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)
        for dx, dy, r in bumps[::2]:
            arc = self.ellipse_pts(cx + dx * scale, cy + dy * scale + r * scale * 0.18,
                                   r * scale * 0.62, r * scale * 0.5, seg=24)[4:11]
            self.line(arc, 3.2, FLUFF_SH)


# Hand-stroked capitals for the speech bubble: segments in a unit box.
GLYPHS = {
    "I": [[(.5, 0), (.5, 1)], [(.18, 0), (.82, 0)], [(.18, 1), (.82, 1)]],
    "T": [[(.05, 0), (.95, 0)], [(.5, 0), (.5, 1)]],
    "E": [[(.85, 0), (.15, 0), (.15, 1), (.85, 1)], [(.15, .5), (.72, .5)]],
    "X": [[(.12, 0), (.88, 1)], [(.88, 0), (.12, 1)]],
    "P": [[(.18, 1), (.18, 0), (.78, 0), (.88, .22), (.78, .46), (.18, .46)]],
    "L": [[(.2, 0), (.2, 1), (.85, 1)]],
    "D": [[(.18, 1), (.18, 0), (.55, 0), (.88, .28), (.88, .72), (.55, 1), (.18, 1)]],
    " ": [],
}


def draw_text(cv, text, cx, cy, height, color):
    gw = height * 0.72
    total = gw * len(text)
    x = cx - total / 2
    for ch in text:
        if ch == "O":
            ring = cv.ellipse_pts(x + gw / 2, cy, gw * 0.4, height / 2, seg=36)
            cv.line(ring, height * 0.17, color, closed=True)
        elif ch == ".":
            cv.circle(x + gw / 2, cy + height * 0.42, height * 0.1, color)
        else:
            for seg in GLYPHS[ch]:
                cv.line([(x + px * gw, cy - height / 2 + py * height) for px, py in seg],
                        height * 0.17, color)
        x += gw


PUFF = [(0, 0, 34), (-30, 8, 25), (30, 8, 26), (-14, -16, 24), (16, -14, 22), (0, 16, 26)]
DRIFT = [(0, 0, 46), (-58, 12, 34), (58, 12, 36), (-28, -18, 32), (30, -16, 30),
         (-92, 22, 24), (94, 22, 25), (0, 24, 38)]


def background(cv):
    cv.poly([(0, 0), (1024, 0), (1024, 1024), (0, 1024)], WALL)
    # wallpaper dots, kept quiet so the gag stays loud
    for row, y in enumerate(range(56, 760, 92)):
        for x in range(48 + (46 if row % 2 else 0), 1024, 92):
            cv.circle(x, y, 5, WALL_D)
    # proud-portrait sun disc behind the suspect
    cv.circle(512, 452, 348, SUN_RING)
    cv.circle(512, 452, 334, SUN)
    for i in range(24):  # short rays peeking past the disc edge
        t = 2 * math.pi * i / 24 + 0.13
        cv.line([(512 + 356 * math.cos(t), 452 + 356 * math.sin(t)),
                 (512 + 386 * math.cos(t), 452 + 386 * math.sin(t))], 9, SUN_RING)
    # floor + rug
    cv.poly([(0, 838), (1024, 838), (1024, 1024), (0, 1024)], FLOOR)
    cv.line([(0, 838), (1024, 838)], 7, INK)
    for x in range(-80, 1100, 150):
        cv.line([(x, 1024), (x + 90, 842)], 4, FLOOR_D)
    cv.ellipse(512, 952, 430, 66, (146, 64, 74), outline=INK, ow=5)
    cv.ellipse(512, 952, 372, 50, (176, 84, 88))
    # tilted picture frame: the sofa, back when it was innocent
    cv.poly([(58, 92), (268, 66), (292, 238), (82, 264)], INK)
    cv.poly([(72, 104), (256, 82), (276, 226), (92, 248)], CREAM)
    cv.rrect(112, 140, 240, 196, 16, TEAL)
    cv.rrect(104, 176, 248, 216, 14, TEAL_D)
    cv.rrect(150, 158, 202, 196, 10, CORAL)          # the cushion, alive
    cv.circle(176, 132, 13, GOLD)                    # a much younger suspect
    cv.ellipse(176, 150, 17, 12, GOLD)
    cv.line([(92, 248), (276, 226)], 5, INK)


def sofa(cv):
    # legs
    for x in (128, 852):
        cv.rrect(x, 852, x + 44, 912, 10, INK)
    # backrest and its two surviving cushions
    cv.rrect(96, 452, 928, 756, 64, TEAL, outline=INK, ow=6)
    cv.rrect(140, 492, 392, 690, 44, TEAL_L, outline=TEAL_D, ow=4)
    cv.rrect(632, 492, 884, 690, 44, TEAL_L, outline=TEAL_D, ow=4)
    for cx in (266, 758):                            # tuft buttons
        cv.circle(cx, 590, 11, TEAL_D)
        cv.circle(cx - 3, 586, 4, TEAL_L)
    # seat base
    cv.rrect(84, 700, 940, 874, 42, TEAL_D, outline=INK, ow=6)
    cv.rrect(150, 712, 386, 806, 34, TEAL, outline=INK, ow=5)   # left seat, intact
    cv.rrect(638, 712, 874, 806, 34, TEAL, outline=INK, ow=5)   # right seat, intact
    # arms, drawn proud of the seat
    cv.rrect(52, 566, 196, 862, 58, TEAL, outline=INK, ow=6)
    cv.rrect(828, 566, 972, 862, 58, TEAL, outline=INK, ow=6)
    cv.ellipse(124, 600, 58, 40, TEAL_L)
    cv.ellipse(900, 600, 58, 40, TEAL_L)


def wreckage(cv):
    """The exploded centre cushion: torn coral shell, spring, escaping fluff."""
    # burst ticks around the crater
    for ang in (200, 232, 262, 292, 322, 352):
        t = math.radians(ang)
        cv.line([(512 + 252 * math.cos(t), 742 + 118 * math.sin(t)),
                 (512 + 292 * math.cos(t), 742 + 140 * math.sin(t))], 10, CORAL_D)
    # torn shell halves slumped either side of the suspect, zigzag seam up
    left = [(196, 812), (204, 724), (244, 756), (272, 712), (310, 750),
            (340, 716), (378, 752), (402, 724), (410, 812)]
    right = [(614, 812), (622, 724), (660, 752), (686, 716), (716, 750),
             (752, 712), (782, 756), (820, 724), (828, 812)]
    for flap in (left, right):
        cv.poly(flap, CORAL)
        cv.line(flap, 7, INK, closed=True)
        cv.line([(flap[0][0] + 26, 788), (flap[-1][0] - 26, 788)], 6, CORAL_D)
    # one escaped spring, still boinging on the left seat
    spring = [(214 + i * 14, 668 + (24 if i % 2 else -24) * (1 - i / 16)) for i in range(9)]
    cv.line(spring, 8, (120, 128, 138))
    cv.line(spring, 3.5, (205, 214, 224))
    cv.circle(204, 668, 13, CORAL_D)                 # the button that fled
    cv.circle(200, 664, 4, CREAM)
    # coral fabric shards still airborne
    for pts in ([(258, 352), (294, 340), (288, 366), (266, 374)],
                [(752, 318), (786, 330), (772, 354), (750, 342)]):
        cv.poly(pts, CORAL)
        cv.line(pts, 5, INK, closed=True)


def dog(cv):
    # wagging tail, motion arcs included in the denial
    tail = cv.bezier((668, 800), (792, 796), (838, 700), (806, 612))
    cv.line(tail, 66, INK)
    cv.line(tail, 50, GOLD)
    cv.line(tail[-9:], 50, GOLD_L)
    for r in (58, 88):
        arc = cv.ellipse_pts(812, 612, r, r * 0.8, seg=36)[26:34]
        cv.line(arc, 7, GOLD_D)
    # seated body: haunches wide, chest out, chin up
    cv.ellipse(512, 716, 216, 196, GOLD, outline=INK, ow=6)
    cv.ellipse(512, 724, 128, 168, CREAM)            # chest blaze
    cv.ellipse(356, 788, 92, 104, GOLD, rot=18, outline=INK, ow=6)   # haunches
    cv.ellipse(668, 788, 92, 104, GOLD, rot=-18, outline=INK, ow=6)
    cv.ellipse(352, 884, 84, 34, GOLD_L, outline=INK, ow=5)           # hind paws
    cv.ellipse(672, 884, 84, 34, GOLD_L, outline=INK, ow=5)
    for x in (322, 356, 642, 676):
        cv.line([(x, 862), (x, 892)], 6, GOLD_D)
    # left front leg planted straight, like a statue of innocence
    cv.poly([(428, 636), (484, 636), (478, 792), (434, 792)], GOLD)
    cv.line([(428, 636), (434, 792)], 8, INK)
    cv.line([(484, 636), (478, 792)], 8, INK)
    cv.ellipse(456, 800, 54, 30, GOLD_L, outline=INK, ow=5)
    for x in (438, 466):
        cv.line([(x, 782), (x, 812)], 6, GOLD_D)
    # right paw raised mid-shrug, clear of the ear: "who, me?"
    arm = cv.bezier((592, 648), (700, 680), (748, 646), (740, 584))
    cv.line(arm, 72, INK)
    cv.line(arm, 56, GOLD)
    cv.ellipse(738, 544, 56, 66, GOLD_L, rot=-12, outline=INK, ow=6)  # paw to camera
    cv.ellipse(738, 564, 26, 20, PINK)                                # main pad
    for dx, dy in ((-34, 516), (-12, 504), (12, 504), (34, 518)):
        cv.ellipse(738 + dx, dy, 11, 15, PINK)
    # ears first, so the head sits over them (retriever-short, wavy tips)
    cv.ellipse(348, 404, 62, 128, GOLD_D, rot=14, outline=INK, ow=6)
    cv.ellipse(676, 404, 62, 128, GOLD_D, rot=-14, outline=INK, ow=6)
    cv.ellipse(358, 420, 32, 92, GOLD, rot=14)
    cv.ellipse(666, 420, 32, 92, GOLD, rot=-14)
    # head
    cv.ellipse(512, 368, 188, 172, GOLD, outline=INK, ow=6)
    cv.ellipse(512, 300, 150, 104, GOLD_L)           # forehead light
    # collar + tag, freshly polished for the portrait
    collar = cv.bezier((404, 512), (470, 562), (554, 562), (620, 512))
    cv.line(collar, 34, INK)
    cv.line(collar, 24, RED)
    cv.circle(512, 562, 24, INK)
    cv.circle(512, 562, 19, SUN)
    cv.circle(512, 562, 7, SUN_RING)
    # muzzle
    cv.ellipse(512, 452, 112, 76, CREAM, outline=INK, ow=5)
    cv.ellipse(512, 418, 46, 31, (52, 34, 30))
    cv.ellipse(496, 408, 15, 9, (140, 110, 100))
    cv.line([(512, 446), (512, 472)], 7, INK)
    mouth = cv.bezier((452, 486), (492, 474), (536, 474), (574, 484))  # flat, smug
    cv.line(mouth, 8, INK)
    cv.line([(574, 484), (586, 474)], 8, INK)        # the tiniest smirk hook
    cv.ellipse(398, 452, 30, 17, PINK)               # unbothered blush
    cv.ellipse(626, 452, 30, 17, PINK)
    # eyes: half-lidded, glancing hard away from the evidence
    for cx in (434, 590):
        cv.ellipse(cx, 352, 37, 42, FLUFF, outline=INK, ow=5)
        cv.circle(cx - 17, 340, 15, INK)             # pupils fleeing left
        cv.circle(cx - 22, 334, 5, FLUFF)
        lid = cv.bezier((cx - 40, 330), (cx - 8, 306), (cx + 26, 308), (cx + 40, 332))
        cv.line(lid, 13, GOLD_D)                     # heavy, calm lids
        brow = cv.bezier((cx - 42, 292), (cx, 272), (cx + 40, 276), (cx + 46, 294))
        cv.line(brow, 11, INK)                       # brows up: "moi?"


def fluff_and_bubble(cv):
    # burst cushion shell slumped at the front edge of the seat, either side
    for flap in ([(186, 856), (198, 764), (238, 798), (268, 756), (304, 794),
                  (334, 762), (352, 856)],
                 [(672, 856), (690, 762), (720, 794), (756, 756), (786, 798),
                  (826, 764), (838, 856)]):
        cv.poly(flap, CORAL)
        cv.line(flap, 7, INK, closed=True)
    # the throne itself: a drift of stuffing the dog has claimed
    cv.cloud(512, 838, 1.55, DRIFT)
    cv.cloud(300, 884, 1.0, DRIFT)
    cv.cloud(724, 884, 1.0, DRIFT)
    cv.cloud(128, 618, 0.72, PUFF)                   # on both sofa arms
    cv.cloud(896, 618, 0.72, PUFF)
    cv.cloud(196, 946, 0.95, DRIFT)                  # floor drifts
    cv.cloud(828, 946, 0.95, DRIFT)
    # airborne evidence, still settling
    for cx, cy, s in ((238, 420, 0.62), (788, 392, 0.7), (168, 300, 0.5),
                      (856, 268, 0.55), (322, 560, 0.55), (706, 700, 0.5),
                      (262, 700, 0.45), (900, 480, 0.5)):
        cv.cloud(cx, cy, s, PUFF)
    # one incriminating tuft on the nose, unacknowledged
    cv.cloud(556, 402, 0.34, PUFF)
    # small stuffing bits still raining down
    for cx, cy, r in ((210, 452, 10), (812, 440, 11), (292, 262, 9), (724, 238, 9),
                      (140, 700, 10), (884, 706, 10), (380, 640, 8), (648, 420, 8)):
        cv.circle(cx, cy, r + 3.5, INK)
        cv.circle(cx, cy, r, FLUFF)
    # a halo of fluff, worn with total sincerity
    halo = cv.ellipse_pts(512, 158, 118, 30, rot=-5, seg=48)
    cv.line(halo, 30, INK, closed=True)
    cv.line(halo, 20, FLUFF, closed=True)
    for i in range(0, 48, 6):
        x, y = halo[i]
        cv.circle(x, y, 17, FLUFF)
    cv.cloud(430, 216, 0.5, PUFF)                    # tuft stuck to the head
    # speech bubble: the entire defence, in two words
    cv.poly([(676, 196), (640, 300), (724, 212)], INK)
    cv.poly([(682, 192), (654, 282), (716, 206)], FLUFF)
    cv.rrect(648, 48, 982, 208, 52, FLUFF, outline=INK, ow=6)
    draw_text(cv, "IT", 815, 98, 48, INK)
    draw_text(cv, "EXPLODED.", 815, 164, 45, RED)


def render():
    cv = Canvas()
    background(cv)
    sofa(cv)
    wreckage(cv)
    dog(cv)
    fluff_and_bubble(cv)
    # box-downsample 2x -> 1024x1024 RGB rows
    src, out = cv.buf, bytearray(W * H * 3)
    stride = CW * 3
    for y in range(H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4] + 2) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5] + 2) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", render())


if __name__ == "__main__":
    main()
