#!/usr/bin/env python3
"""Sofa Fluff Denial — make.fun entry.

Draws one original 1024x1024 editorial-cartoon picture with a tiny
deterministic vector rasteriser (Python standard library only, no
Pillow in the grader): a golden retriever sits proudly in front of a
sofa whose cushion has exploded, fluff everywhere, wearing the
expression of a dog who has never touched a sofa in his life.

Rendered at 2x and box-downsampled for clean anti-aliased edges,
written as a PNG (zlib/struct) to /output/entry.png. The output
directory can be overridden with MAKEFUN_OUTPUT_DIR for local tests.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor

# ---------------------------------------------------------------- palette
INK = (74, 44, 32)          # warm brown cartoon outline
WALL = (247, 231, 199)      # warm cream
WALL_SHADE = (238, 216, 178)
FLOOR = (196, 138, 92)
FLOOR_DARK = (172, 114, 72)
RUG = (214, 96, 77)         # coral
RUG_RING = (240, 178, 120)
SOFA = (38, 122, 118)       # deep teal
SOFA_DARK = (27, 94, 92)
SOFA_LIGHT = (62, 150, 143)
SOFA_HOLE = (18, 58, 58)
FLUFF = (255, 252, 245)
FLUFF_SHADE = (214, 226, 232)
FLUFF_LINE = (168, 188, 198)
GOLD = (232, 168, 76)       # retriever coat
GOLD_LIGHT = (246, 196, 110)
GOLD_DARK = (196, 128, 52)
CREAM = (252, 238, 205)     # chest / muzzle
EAR = (186, 112, 44)
NOSE = (58, 36, 34)
TONGUE = (238, 130, 140)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- raster
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def _span(self, y, x0, x1, color, alpha):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[i:i + 3 * n] = bytes(color) * n
        else:
            a = alpha / 255.0
            b = 1.0 - a
            r, g, bl = color
            px = self.px
            for j in range(i, i + 3 * n, 3):
                px[j] = int(px[j] * b + r * a)
                px[j + 1] = int(px[j + 1] * b + g * a)
                px[j + 2] = int(px[j + 2] * b + bl * a)

    def poly(self, pts, color, alpha=255):
        """Scanline polygon fill. pts in supersampled coordinates."""
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        edges = []
        m = len(pts)
        for i in range(m):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % m]
            if yy1 != yy2:
                edges.append((x1, yy1, x2, yy2))
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for x1, yy1, x2, yy2 in edges:
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self._span(y, int(round(xs[k])), int(round(xs[k + 1])),
                           color, alpha)


def S(v):
    return v * SS


def pts(raw):
    return [(S(x), S(y)) for x, y in raw]


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=56):
    cr, sr = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0]
            + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1]
            + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def shape(*segments):
    """Join bezier segments / point lists into one polygon."""
    out = []
    for seg in segments:
        out.extend(seg[:-1] if len(seg) > 1 else seg)
    return out


class Pen:
    def __init__(self, cv):
        self.cv = cv

    def fill(self, raw, color, alpha=255):
        self.cv.poly(pts(raw), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, alpha=255):
        self.fill(ellipse_pts(cx, cy, rx, ry, rot), color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha=alpha)

    def line(self, raw, width, color, alpha=255):
        """Thick polyline with round joints (capsules per segment)."""
        r = width / 2.0
        for (x1, y1), (x2, y2) in zip(raw, raw[1:]):
            dx, dy = x2 - x1, y2 - y1
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln * r, dx / ln * r
            self.fill([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                       (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)],
                      color, alpha)
            self.circle(x2, y2, r, color, alpha)
        self.circle(raw[0][0], raw[0][1], r, color, alpha)

    def outline(self, raw, width=5.0, color=INK):
        self.line(raw + [raw[0]], width, color)

    def blob(self, raw, color, width=5.0, alpha=255):
        """Filled shape with a cartoon outline."""
        self.fill(raw, color, alpha)
        if width:
            self.outline(raw, width)

    def rounded(self, x0, y0, x1, y1, r, color, width=5.0):
        raw = shape(
            bez((x0 + r, y0), (x0, y0), (x0, y0), (x0, y0 + r), 10),
            [(x0, y1 - r)],
            bez((x0, y1 - r), (x0, y1), (x0, y1), (x0 + r, y1), 10),
            [(x1 - r, y1)],
            bez((x1 - r, y1), (x1, y1), (x1, y1), (x1, y1 - r), 10),
            [(x1, y0 + r)],
            bez((x1, y0 + r), (x1, y0), (x1, y0), (x1 - r, y0), 10),
        )
        self.blob(raw, color, width)
        return raw


# ---------------------------------------------------------------- scene
def puff(p, cx, cy, r, seed=0):
    """One cloud of cushion fluff: shaded lobes, white tops, soft line."""
    lobes = [(0.0, 0.0, 0.62), (-0.55, 0.18, 0.45), (0.55, 0.15, 0.48),
             (-0.28, -0.34, 0.44), (0.30, -0.32, 0.42), (0.0, 0.34, 0.5)]
    for dx, dy, rr in lobes:  # shaded silhouette, offset down
        p.circle(cx + dx * r, cy + dy * r + r * 0.10, rr * r, FLUFF_SHADE)
    for dx, dy, rr in lobes:
        p.circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)
    # a couple of inner curls so it reads as stuffing, not smoke
    for dx, dy, rr in lobes[1:4]:
        arc = [(cx + dx * r + rr * r * 0.55 * math.cos(t),
                cy + dy * r + rr * r * 0.55 * math.sin(t))
               for t in [2.6 + 0.22 * i for i in range(9)]]
        p.line(arc, max(2.2, r * 0.045), FLUFF_LINE)


def draw():
    cv = Canvas(W * SS, H * SS, WALL)
    p = Pen(cv)

    # ---- room ------------------------------------------------------
    p.fill([(0, 690), (1024, 690), (1024, 1024), (0, 1024)], FLOOR)
    for i, y in enumerate(range(730, 1024, 52)):  # floor boards
        p.line([(0, y), (1024, y)], 3, FLOOR_DARK, alpha=120)
    for x in range(90, 1024, 180):
        p.line([(x, 690), (x - 60, 1024)], 3, FLOOR_DARK, alpha=70)
    p.fill([(0, 672), (1024, 672), (1024, 692), (0, 692)], WALL_SHADE)
    # crooked picture frame: collateral damage, still hanging on
    frame = [(96, 84), (300, 60), (322, 232), (118, 258)]
    p.blob(frame, (150, 96, 58), 6)
    inner = [(122, 108), (282, 88), (300, 214), (140, 236)]
    p.fill(inner, (176, 216, 220))
    p.circle(238, 138, 26, (250, 205, 92))                    # sun
    p.fill([(140, 236), (196, 168), (238, 214), (268, 182),
            (300, 214), (298, 232)], (110, 168, 110))        # hills
    # small round clock, right wall, hands at "just now"
    p.circle(856, 150, 62, WHITE)
    p.outline(ellipse_pts(856, 150, 62, 62), 7, INK)
    p.line([(856, 150), (856, 108)], 7, INK)
    p.line([(856, 150), (884, 164)], 7, INK)
    p.circle(856, 150, 7, RUG)

    # rug
    p.ellipse(512, 892, 448, 118, RUG)
    p.outline(ellipse_pts(512, 892, 448, 118), 5, (168, 66, 54))
    p.ellipse(512, 892, 392, 94, RUG_RING, alpha=90)
    p.ellipse(512, 892, 330, 74, RUG, alpha=160)

    # ---- sofa ------------------------------------------------------
    p.ellipse(512, 806, 452, 52, (120, 70, 44), alpha=110)   # shadow
    for x in (150, 838):                                     # legs
        p.blob([(x, 742), (x + 34, 742), (x + 28, 812), (x + 6, 812)],
               (110, 70, 44), 4)
    p.rounded(96, 322, 928, 648, 56, SOFA_DARK, 6)           # back frame
    # three back cushions
    p.rounded(128, 348, 392, 622, 44, SOFA, 5)
    p.rounded(404, 348, 620, 622, 44, SOFA_LIGHT, 5)
    p.rounded(632, 348, 896, 622, 44, SOFA, 5)
    for cx in (260, 512, 764):                               # buttons
        for cy in (440, 536):
            p.circle(cx, cy, 9, SOFA_DARK)
    # seat cushions
    p.rounded(128, 612, 500, 726, 34, SOFA_LIGHT, 5)
    p.rounded(524, 612, 896, 726, 34, SOFA, 5)
    p.rounded(96, 612, 928, 762, 36, SOFA_DARK, 6)           # base front
    p.rounded(128, 612, 500, 712, 30, SOFA_LIGHT, 5)
    p.rounded(524, 612, 896, 712, 30, SOFA, 5)
    # arms
    p.rounded(62, 452, 196, 762, 52, SOFA, 6)
    p.rounded(828, 452, 962, 762, 52, SOFA, 6)
    p.ellipse(129, 470, 62, 34, SOFA_LIGHT)
    p.ellipse(895, 470, 62, 34, SOFA_LIGHT)
    p.line([(196, 520), (196, 740)], 4, SOFA_DARK, alpha=160)
    p.line([(828, 520), (828, 740)], 4, SOFA_DARK, alpha=160)

    # ---- the exploded cushion (left back cushion) ------------------
    hole = [(196, 392), (258, 366), (318, 388), (356, 440), (338, 500),
            (364, 552), (306, 596), (240, 584), (196, 540), (214, 478),
            (182, 440)]
    p.blob(hole, SOFA_HOLE, 6)
    # torn fabric flaps peeling back
    p.blob([(196, 392), (150, 356), (176, 428), (214, 440)], SOFA_LIGHT, 4)
    p.blob([(318, 388), (372, 348), (366, 424), (338, 440)], SOFA_LIGHT, 4)
    p.blob([(240, 584), (214, 644), (282, 622), (306, 596)], SOFA, 4)
    # stuffing bursting out of the hole
    puff(p, 252, 452, 92)
    puff(p, 182, 402, 58)
    puff(p, 340, 404, 54)
    puff(p, 222, 540, 60)
    puff(p, 330, 532, 46)
    # a second, smaller tear on the right cushion: he was thorough
    hole2 = [(700, 470), (748, 448), (788, 478), (776, 528), (724, 544),
             (692, 512)]
    p.blob(hole2, SOFA_HOLE, 5)
    puff(p, 730, 484, 46)
    puff(p, 800, 452, 38)

    # fluff settled on the sofa arms / seat
    puff(p, 132, 446, 44)
    puff(p, 898, 440, 48)
    puff(p, 806, 640, 52)
    puff(p, 196, 652, 56)

    # ---- the dog ---------------------------------------------------
    # tail, sweeping out to the right with a feathery cream tip
    tail = shape(
        bez((636, 828), (760, 856), (836, 822), (852, 752)),
        bez((852, 752), (806, 806), (724, 812), (648, 776)),
    )
    p.blob(tail, GOLD_DARK, 5)
    p.ellipse(820, 792, 34, 20, CREAM, rot=-0.7, alpha=170)

    p.ellipse(512, 916, 238, 40, (120, 70, 44), alpha=120)   # shadow

    # sitting body: proud pear silhouette
    body = shape(
        bez((512, 486), (404, 486), (356, 586), (344, 712)),
        bez((344, 712), (334, 822), (380, 884), (452, 896)),
        [(572, 896)],
        bez((572, 896), (648, 884), (692, 820), (682, 706)),
        bez((682, 706), (670, 584), (622, 486), (512, 486)),
    )
    p.blob(body, GOLD, 6)
    # haunches
    p.line(bez((392, 700), (366, 790), (378, 856), (420, 886)), 4,
           GOLD_DARK, alpha=140)
    p.line(bez((632, 700), (658, 790), (646, 856), (604, 886)), 4,
           GOLD_DARK, alpha=140)
    # cream chest bib
    chest = shape(
        bez((512, 520), (446, 520), (424, 610), (436, 716)),
        bez((436, 716), (444, 800), (472, 852), (512, 856)),
        bez((512, 856), (552, 852), (580, 800), (588, 716)),
        bez((588, 716), (600, 610), (578, 520), (512, 520)),
    )
    p.fill(chest, CREAM)
    for cx, cy in [(486, 612), (512, 632), (538, 612), (492, 692),
                   (532, 692)]:
        p.line(bez((cx, cy), (cx - 4, cy + 22), (cx + 4, cy + 40),
                   (cx, cy + 58)), 4, (226, 200, 152))

    # hind paws splayed either side
    for cx, rot in ((362, 0.42), (662, -0.42)):
        paw = ellipse_pts(cx, 898, 64, 34, rot)
        p.blob(paw, GOLD_LIGHT, 5)
        sgn = -1 if cx < 512 else 1
        for d in (-14, 10):
            tx = cx + sgn * 38 + d * 0.4
            p.line([(tx, 884 + abs(d) * 0.3), (tx + sgn * 6, 904)], 4, INK)
    # front legs, straight and formal, paws together
    for cx in (466, 558):
        leg = shape(
            bez((cx, 726), (cx - 34, 726), (cx - 36, 790), (cx - 34, 884)),
            [(cx + 34, 884)],
            bez((cx + 34, 884), (cx + 36, 790), (cx + 34, 726), (cx, 726)),
        )
        p.blob(leg, GOLD_LIGHT, 5)
        p.ellipse(cx, 892, 46, 26, GOLD_LIGHT)
        p.outline(ellipse_pts(cx, 892, 46, 26), 5)
        for d in (-16, 16):
            p.line([(cx + d, 880), (cx + d, 902)], 4, INK)

    # red collar with a round tag: a good boy, officially
    p.line(bez((428, 496), (470, 534), (554, 534), (596, 496)), 26, RUG)
    p.line(bez((428, 496), (470, 534), (554, 534), (596, 496)), 26, RUG)
    p.circle(512, 540, 17, (250, 205, 92))
    p.outline(ellipse_pts(512, 540, 17, 17), 4, INK)
    p.circle(512, 540, 5, (196, 150, 60))

    # ears first (behind head), long and wavy
    for side in (-1, 1):
        cx = 512 + side * 158
        ear = shape(
            bez((512 + side * 88, 262), (cx + side * 62, 292),
                (cx + side * 58, 436), (cx + side * 10, 528)),
            bez((cx + side * 10, 528), (cx - side * 42, 552),
                (cx - side * 66, 462), (512 + side * 106, 372)),
            bez((512 + side * 106, 372), (512 + side * 110, 318),
                (512 + side * 102, 286), (512 + side * 88, 262)),
        )
        p.blob(ear, EAR, 6)
        for k in range(3):  # wavy fur lines
            x = cx + side * (30 - k * 24)
            p.line(bez((x, 330 + k * 18), (x + side * 16, 400),
                       (x - side * 10, 452), (x + side * 4, 500 - k * 14)),
                   4, (152, 84, 32))

    # head, tilted very slightly: who, me?
    head = ellipse_pts(512, 386, 152, 140, rot=-0.045)
    p.blob(head, GOLD_LIGHT, 6)
    # soft cheek scallops where head meets ears
    for side in (-1, 1):
        for dy, r in ((428, 34), (472, 30), (508, 24)):
            p.circle(512 + side * 136, dy, r, GOLD_LIGHT)

    # muzzle
    p.ellipse(512, 462, 88, 62, CREAM)
    p.outline(ellipse_pts(512, 462, 88, 62), 4, (196, 150, 96))
    # nose
    nose = shape(
        bez((478, 430), (478, 414), (496, 406), (512, 406)),
        bez((512, 406), (528, 406), (546, 414), (546, 430)),
        bez((546, 430), (546, 452), (528, 464), (512, 464)),
        bez((512, 464), (496, 464), (478, 452), (478, 430)),
    )
    p.blob(nose, NOSE, 4)
    p.ellipse(496, 424, 13, 8, WHITE, rot=-0.5, alpha=200)
    # the denial mouth: small, tight, off to one side, whistle-adjacent
    p.line(bez((512, 464), (512, 482), (506, 490), (492, 494)), 5, INK)
    p.line(bez((492, 494), (520, 506), (548, 498), (556, 482)), 5, INK)
    p.circle(560, 478, 5, INK)
    # chin
    p.line(bez((486, 516), (512, 528), (538, 516), (546, 504)), 4,
           (196, 150, 96))

    # eyes: big, glossy, looking up and away from the wreckage
    for cx in (448, 576):
        p.ellipse(cx, 372, 30, 36, WHITE)
        p.outline(ellipse_pts(cx, 372, 30, 36), 5)
        p.circle(cx - 9, 362, 17, (52, 34, 26))              # pupil, side-eye
        p.circle(cx - 15, 354, 6, WHITE)
        p.circle(cx - 2, 370, 3, WHITE)
        # raised innocent brows
        brow = [(cx - 34 + 6.8 * k, 318 - 14 * math.sin(math.pi * k / 10))
                for k in range(11)]
        p.line(brow, 8, GOLD_DARK)
    # forehead worry wrinkles: denial takes effort
    for dy in (0, 16):
        p.line(bez((472, 292 + dy), (512, 280 + dy), (552, 292 + dy),
                   (560, 300 + dy)), 4, GOLD_DARK, alpha=150)

    # ---- evidence he cannot explain --------------------------------
    puff(p, 512, 238, 52)          # a wig of fluff on top of his head
    puff(p, 606, 452, 30)          # stuck to his cheek
    puff(p, 428, 884, 34)          # clinging to a front paw
    puff(p, 648, 300, 26)          # caught on one ear

    # ---- fluff in the air and on the floor --------------------------
    for cx, cy, r in [(120, 300, 40), (884, 300, 46), (770, 196, 34),
                      (660, 120, 28), (356, 116, 30),
                      (92, 560, 42), (936, 566, 44), (140, 806, 58),
                      (886, 812, 62), (262, 900, 66), (764, 906, 70),
                      (512, 962, 54), (96, 940, 48), (930, 946, 50)]:
        puff(p, cx, cy, r)
    # falling scraps with motion swooshes
    for cx, cy, r in [(404, 168, 16), (624, 206, 14), (300, 300, 13),
                      (726, 330, 15), (180, 700, 15), (852, 706, 14)]:
        p.line(bez((cx - 34, cy - 44), (cx - 12, cy - 30),
                   (cx - 4, cy - 16), (cx - 2, cy - 6)), 4, FLUFF_LINE)
        puff(p, cx, cy, r)
    # paw print pressed into the foreground fluff pile
    p.ellipse(764, 920, 20, 15, FLUFF_SHADE)
    for dx, dy in ((-26, -16), (-9, -24), (9, -24), (26, -16)):
        p.ellipse(764 + dx, 920 + dy, 8, 11, FLUFF_SHADE)

    return cv


# ---------------------------------------------------------------- output
def downsample(cv):
    """Box-downsample SSxSS blocks to the final 1024x1024 RGB bytes."""
    src, sw = cv.px, cv.w
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            base = ((y * SS) * sw + x * SS) * 3
            for dy in range(SS):
                i = base + dy * sw * 3
                for _ in range(SS):
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
                    i += 3
            j = (y * W + x) * 3
            out[j] = r // n
            out[j + 1] = g // n
            out[j + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"),
                     downsample(draw()))
    assert size <= 1024 * 1024, f"entry.png is {size} bytes, gate is 1 MiB"
    print(f"wrote {out_dir}/entry.png ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
