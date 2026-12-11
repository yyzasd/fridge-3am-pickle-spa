#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. — "Pickle Jar Spa Night".

Pure Pillow drawing, no text. Renders at 2048x2048 and downsamples to a
1024x1024 PNG at /output/entry.png (override with ENTRY_OUTPUT for testing).
Deterministic: no randomness, no clock, no external assets.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersampling factor; all coordinates below are in 1024-space
W = 1024

INK = (18, 32, 54)          # outline navy
BG_TOP = (38, 66, 102)
BG_BOT = (13, 26, 46)
SHELF = (52, 92, 132)
SHELF_DARK = (30, 56, 86)
WARM = (255, 214, 130)
GLASS = (190, 228, 245)
BRINE_TOP = (146, 196, 110)
BRINE_BOT = (74, 128, 62)
PICKLE = (96, 160, 76)
PICKLE_DARK = (64, 122, 54)
PICKLE_LIGHT = (168, 214, 138)
CHEEK = (244, 150, 140)


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(img, x0, y0, x1, y1, top, bot):
    d = ImageDraw.Draw(img)
    steps = max(1, int(y1 - y0))
    for i in range(steps):
        t = i / max(1, steps - 1)
        d.rectangle(box(x0, y0 + i, x1, y0 + i + 1), fill=lerp(top, bot, t))


def thick_line(d, pts, fill, width):
    d.line([(sc(x), sc(y)) for x, y in pts], fill=fill, width=sc(width), joint="curve")
    for x, y in pts:
        r = width / 2
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def arc(d, cx, cy, rx, ry, start, end, fill, width):
    d.arc(box(cx - rx, cy - ry, cx + rx, cy + ry), start, end,
          fill=fill, width=sc(width))


def glow(base, cx, cy, radius, color, max_alpha):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 40
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(max_alpha * (1 - i / steps) ** 1.6)
        d.ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=color + (a,))
    base.alpha_composite(layer)


def steam(base, cx, cy, height, phase):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = []
    for i in range(41):
        t = i / 40
        x = cx + math.sin(t * math.pi * 2.2 + phase) * 26 * (0.4 + t)
        y = cy - height * t
        pts.append((x, y))
    for wdt, alpha in ((30, 60), (18, 88), (9, 118)):
        d.line([(sc(x), sc(y)) for x, y in pts], fill=(235, 246, 255, alpha),
               width=sc(wdt), joint="curve")
    layer = layer.filter(ImageFilter.GaussianBlur(sc(6)))
    base.alpha_composite(layer)


def pickle_head(d, cx, top, w, h, tilt=0):
    """A pickle head poking out of the brine. Returns face centre y."""
    x0, x1 = cx - w / 2, cx + w / 2
    d.rounded_rectangle(box(x0, top, x1, top + h), radius=sc(w / 2),
                        fill=PICKLE, outline=INK, width=sc(7))
    # lighter belly sheen
    d.rounded_rectangle(box(x0 + w * 0.16, top + h * 0.14, x0 + w * 0.42, top + h * 0.8),
                        radius=sc(w * 0.13), fill=PICKLE_LIGHT)
    # bumps
    for bx, by in ((0.78, 0.22), (0.86, 0.48), (0.74, 0.7), (0.2, 0.6), (0.62, 0.12)):
        px, py = x0 + w * bx, top + h * by
        d.ellipse(box(px - 6, py - 6, px + 6, py + 6), fill=PICKLE_DARK)
    return top + h * 0.46


def happy_face(d, cx, cy, spread=30, mouth_w=17):
    arc(d, cx - spread, cy, 15, 12, 200, 340, INK, 7)   # closed eye (∩ flipped = ∪ of bliss)
    arc(d, cx + spread, cy, 15, 12, 200, 340, INK, 7)
    arc(d, cx, cy + 16, mouth_w, 13, 15, 165, INK, 7)  # smile
    for sx in (-1, 1):
        d.ellipse(box(cx + sx * (spread + 16) - 15, cy + 12,
                      cx + sx * (spread + 16) + 15, cy + 34), fill=CHEEK)


def draw():
    img = Image.new("RGBA", (sc(W), sc(W)), BG_BOT + (255,))
    d = ImageDraw.Draw(img)

    # ---- fridge interior -------------------------------------------------
    vgrad(img, 0, 0, W, W, BG_TOP, BG_BOT)
    d = ImageDraw.Draw(img)
    # side walls
    d.polygon([(0, 0), (sc(64), 0), (sc(64), sc(W)), (0, sc(W))], fill=(22, 42, 68))
    d.polygon([(sc(W), 0), (sc(W - 64), 0), (sc(W - 64), sc(W)), (sc(W), sc(W))],
              fill=(22, 42, 68))
    # back-wall panel lines
    for x in (256, 512, 768):
        d.line([(sc(x), sc(70)), (sc(x), sc(880))], fill=(30, 54, 84), width=sc(4))

    # warm light: glow + cone + fixture
    glow(img, 512, 120, 560, WARM, 120)
    cone = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(cone)
    cd.polygon([(sc(452), sc(96)), (sc(572), sc(96)), (sc(830), sc(860)),
                (sc(194), sc(860))], fill=WARM + (34,))
    img.alpha_composite(cone.filter(ImageFilter.GaussianBlur(sc(18))))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(448, 44, 576, 92), radius=sc(16),
                        fill=(240, 244, 248), outline=INK, width=sc(6))
    d.ellipse(box(478, 78, 546, 128), fill=(255, 232, 170), outline=INK, width=sc(6))
    glow(img, 512, 104, 130, (255, 226, 150), 150)
    d = ImageDraw.Draw(img)

    # ---- upper shelf with sleepy extras (dim, background) ----------------
    for ex in (150, 216, 282):  # eggs
        d.ellipse(box(ex - 30, 158, ex + 30, 234), fill=(226, 232, 238),
                  outline=INK, width=sc(5))
        arc(d, ex - 11, 200, 8, 6, 200, 340, INK, 4)
        arc(d, ex + 11, 200, 8, 6, 200, 340, INK, 4)
    d.rounded_rectangle(box(104, 220, 328, 254), radius=sc(10),
                        fill=(120, 140, 164), outline=INK, width=sc(5))
    # cheese wedge, asleep
    d.polygon([(sc(716), sc(254)), (sc(716), sc(158)), (sc(884), sc(254))],
              fill=(240, 196, 92), outline=INK, width=sc(6))
    for hx, hy, hr in ((830, 238, 13), (742, 192, 10)):
        d.ellipse(box(hx - hr, hy - hr, hx + hr, hy + hr), fill=(214, 162, 62))
    arc(d, 752, 226, 11, 8, 200, 340, INK, 5)
    arc(d, 792, 214, 11, 8, 200, 340, INK, 5)
    for sx0, sx1 in ((84, 344), (680, 940)):  # two shelf segments, gap for steam
        d.rounded_rectangle(box(sx0, 254, sx1, 278), radius=sc(8),
                            fill=SHELF, outline=INK, width=sc(5))
        d.rectangle(box(sx0, 278, sx1, 292), fill=SHELF_DARK)

    # ---- main shelf -------------------------------------------------------
    shelf_y = 852
    d.rounded_rectangle(box(56, shelf_y, 968, shelf_y + 30), radius=sc(10),
                        fill=SHELF, outline=INK, width=sc(6))
    d.rectangle(box(56, shelf_y + 30, 968, shelf_y + 52), fill=SHELF_DARK)
    # cold mist pooling on the shelf
    glow(img, 512, shelf_y + 6, 470, (170, 210, 240), 60)
    d = ImageDraw.Draw(img)

    # ---- the pickle jar (centrepiece) ------------------------------------
    jx0, jx1, jy0, jy1 = 318, 706, 468, shelf_y
    # soft shadow
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse(box(jx0 - 26, shelf_y - 26, jx1 + 26, shelf_y + 30),
                               fill=(4, 10, 20, 140))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(sc(12))))
    d = ImageDraw.Draw(img)

    # brine body
    brine = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vgrad(brine, jx0 + 8, 512, jx1 - 8, jy1 - 8, BRINE_TOP, BRINE_BOT)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(box(jx0 + 8, 500, jx1 - 8, jy1 - 8),
                                           radius=sc(46), fill=255)
    img.paste(brine, (0, 0), mask)
    d = ImageDraw.Draw(img)

    # submerged pickle bodies seen through the glass
    for cx, top, w, h in ((420, 560, 104, 280), (512, 586, 112, 254), (604, 560, 104, 280)):
        d.rounded_rectangle(box(cx - w / 2, top, cx + w / 2, top + h),
                            radius=sc(w / 2), fill=PICKLE_DARK, outline=(44, 92, 40),
                            width=sc(5))
        for bx, by in ((0.3, 0.3), (0.7, 0.5), (0.4, 0.72)):
            px, py = cx - w / 2 + w * bx, top + h * by
            d.ellipse(box(px - 7, py - 7, px + 7, py + 7), fill=(52, 106, 46))

    # bubbles in the brine
    for bx, by, br in ((372, 640, 11), (392, 706, 8), (466, 770, 12), (556, 716, 9),
                       (648, 668, 12), (628, 756, 8), (512, 800, 10), (430, 612, 7),
                       (596, 616, 7), (362, 772, 9), (668, 800, 10)):
        d.ellipse(box(bx - br, by - br, bx + br, by + br),
                  outline=(220, 244, 205), width=sc(4))
        d.ellipse(box(bx - br * 0.45, by - br * 0.55, bx - br * 0.05, by - br * 0.15),
                  fill=(240, 252, 230))

    # pickle heads above the surface
    fy1 = pickle_head(d, 420, 306, 118, 222)   # left: towel on head
    fy2 = pickle_head(d, 512, 282, 126, 246)   # centre: cucumber slices
    fy3 = pickle_head(d, 604, 306, 118, 222)   # right: tiny drink

    # brine surface (covers head bottoms, sells immersion)
    d.ellipse(box(jx0 + 6, 488, jx1 - 6, 548), fill=(178, 222, 146),
              outline=(96, 150, 80), width=sc(5))
    for rx, ry, rw in ((420, 522, 74), (512, 528, 80), (604, 522, 74)):
        arc(d, rx, ry, rw, 15, 15, 165, (240, 252, 226), 5)
    for bx, by, br in ((362, 514, 10), (668, 510, 12), (470, 540, 8), (566, 538, 9)):
        d.ellipse(box(bx - br, by - br, bx + br, by + br), fill=(226, 248, 210),
                   outline=(120, 176, 96), width=sc(4))

    # faces (drawn after surface so nothing covers them)
    happy_face(d, 420, fy1 - 12)
    happy_face(d, 604, fy3 - 12)
    # centre pickle: cucumber slices over the eyes, serene smile
    fy2 -= 14
    for sx in (-32, 32):
        cx = 512 + sx
        d.ellipse(box(cx - 27, fy2 - 30, cx + 27, fy2 + 24), fill=(196, 232, 168),
                  outline=(74, 138, 66), width=sc(6))
        d.ellipse(box(cx - 18, fy2 - 21, cx + 18, fy2 + 15), fill=(226, 246, 204))
        for dx, dy in ((-8, -6), (8, -6), (0, 6)):
            d.ellipse(box(cx + dx - 4, fy2 - 3 + dy - 5, cx + dx + 4, fy2 - 3 + dy + 5),
                      fill=(168, 214, 138))
    arc(d, 512, fy2 + 26, 18, 13, 15, 165, INK, 7)
    for sx in (-1, 1):
        d.ellipse(box(512 + sx * 52 - 15, fy2 + 18, 512 + sx * 52 + 15, fy2 + 40),
                  fill=CHEEK)

    # left pickle: folded towel turban
    d.rounded_rectangle(box(360, 272, 480, 336), radius=sc(30),
                        fill=(250, 250, 252), outline=INK, width=sc(7))
    d.arc(box(390, 246, 454, 306), 180, 360, fill=(250, 250, 252), width=sc(28))
    d.arc(box(390, 246, 454, 306), 180, 360, fill=INK, width=sc(5))
    thick_line(d, [(376, 316), (464, 316)], (196, 220, 236), 7)

    # right pickle: arm over the rim holding a tiny drink
    thick_line(d, [(648, 498), (722, 460)], INK, 38)
    thick_line(d, [(648, 498), (722, 460)], PICKLE, 28)
    d.polygon([(sc(704), sc(382)), (sc(766), sc(382)), (sc(756), sc(468)),
               (sc(714), sc(468))], fill=(255, 170, 92), outline=INK, width=sc(6))
    d.polygon([(sc(708), sc(408)), (sc(762), sc(408)), (sc(756), sc(468)),
               (sc(714), sc(468))], fill=(244, 116, 66))
    d.ellipse(box(716, 364, 750, 398), fill=(255, 214, 92), outline=INK, width=sc(5))
    thick_line(d, [(748, 386), (778, 330)], (232, 84, 108), 12)
    d.ellipse(box(700, 436, 744, 480), fill=PICKLE, outline=INK, width=sc(6))

    # glass jar outline + rim + highlights (over everything inside)
    d.rounded_rectangle(box(jx0, jy0, jx1, jy1), radius=sc(52),
                        outline=GLASS, width=sc(13))
    d.rounded_rectangle(box(jx0 - 14, jy0 - 24, jx1 + 14, jy0 + 18), radius=sc(22),
                        outline=GLASS, width=sc(14))
    hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.rounded_rectangle(box(jx0 + 34, 560, jx0 + 66, 800), radius=sc(16),
                         fill=(255, 255, 255, 92))
    hd.rounded_rectangle(box(jx1 - 58, 580, jx1 - 38, 720), radius=sc(10),
                         fill=(255, 255, 255, 60))
    img.alpha_composite(hl.filter(ImageFilter.GaussianBlur(sc(4))))
    d = ImageDraw.Draw(img)
    # condensation droplets on the glass
    for dx, dy, dr in ((356, 610, 7), (344, 700, 9), (676, 640, 7), (664, 742, 9),
                       (392, 806, 6), (640, 820, 6)):
        d.ellipse(box(dx - dr, dy - dr, dx + dr, dy + dr), fill=(214, 240, 252),
                   outline=(150, 196, 224), width=sc(3))

    # tiny rubber duck floating at the front edge of the brine
    d.ellipse(box(338, 494, 410, 536), fill=(255, 206, 64), outline=INK, width=sc(5))
    d.ellipse(box(354, 462, 402, 508), fill=(255, 206, 64), outline=INK, width=sc(5))
    d.polygon([(sc(358), sc(480)), (sc(328), sc(488)), (sc(358), sc(498))],
              fill=(244, 140, 52), outline=INK, width=sc(4))
    d.ellipse(box(368, 474, 378, 484), fill=INK)
    arc(d, 382, 516, 18, 11, 15, 165, (214, 160, 36), 5)

    # steam above the jar
    steam(img, 430, 396, 150, 0.4)
    steam(img, 522, 376, 168, 2.4)
    steam(img, 612, 396, 146, 4.2)
    d = ImageDraw.Draw(img)

    # ---- queue left: milk carton in a bathrobe, holding a towel ----------
    mx = 196
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse(box(mx - 96, shelf_y - 18, mx + 96, shelf_y + 24),
                               fill=(4, 10, 20, 130))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(sc(10))))
    d = ImageDraw.Draw(img)
    # carton body + gable
    d.rounded_rectangle(box(mx - 72, 556, mx + 72, shelf_y), radius=sc(14),
                        fill=(244, 247, 250), outline=INK, width=sc(7))
    d.polygon([(sc(mx - 72), sc(556)), (sc(mx), sc(478)), (sc(mx + 72), sc(556))],
              fill=(214, 228, 240), outline=INK, width=sc(7))
    d.rounded_rectangle(box(mx - 26, 462, mx + 26, 492), radius=sc(8),
                        fill=(120, 176, 224), outline=INK, width=sc(6))
    d.rectangle(box(mx - 72, 556, mx + 72, 580), fill=(120, 176, 224))
    d.line([(sc(mx - 72), sc(580)), (sc(mx + 72), sc(580))], fill=INK, width=sc(5))
    # bathrobe wrap
    d.polygon([(sc(mx - 72), sc(648)), (sc(mx), sc(724)), (sc(mx + 72), sc(648)),
               (sc(mx + 72), sc(shelf_y)), (sc(mx - 72), sc(shelf_y))],
              fill=(238, 150, 172))
    d.line([(sc(mx - 72), sc(648)), (sc(mx), sc(724)), (sc(mx + 72), sc(648))],
           fill=INK, width=sc(6), joint="curve")
    d.rectangle(box(mx - 72, 788, mx + 72, 816), fill=(214, 108, 140))
    d.line([(sc(mx - 72), sc(788)), (sc(mx + 72), sc(788))], fill=INK, width=sc(5))
    d.line([(sc(mx - 72), sc(816)), (sc(mx + 72), sc(816))], fill=INK, width=sc(5))
    d.rounded_rectangle(box(mx - 20, 780, mx + 20, 824), radius=sc(8),
                        fill=(250, 250, 252), outline=INK, width=sc(5))
    # unimpressed face
    for sx in (-34, 34):
        d.ellipse(box(mx + sx - 9, 596, mx + sx + 9, 618), fill=INK)
        thick_line(d, [(mx + sx - 18, 584), (mx + sx + 18, 590)], INK, 7)
    thick_line(d, [(mx - 20, 644), (mx + 20, 644)], INK, 7)
    # arms holding a folded towel stack
    thick_line(d, [(mx - 72, 692), (mx - 34, 748)], INK, 38)
    thick_line(d, [(mx + 72, 692), (mx + 34, 748)], INK, 38)
    thick_line(d, [(mx - 72, 692), (mx - 34, 748)], (238, 150, 172), 28)
    thick_line(d, [(mx + 72, 692), (mx + 34, 748)], (238, 150, 172), 28)
    d.rounded_rectangle(box(mx - 58, 716, mx + 58, 752), radius=sc(12),
                        fill=(250, 250, 252), outline=INK, width=sc(6))
    d.rounded_rectangle(box(mx - 50, 682, mx + 50, 718), radius=sc(12),
                        fill=(196, 226, 244), outline=INK, width=sc(6))
    # slipper feet
    for sx in (-42, 42):
        d.ellipse(box(mx + sx - 30, shelf_y - 14, mx + sx + 30, shelf_y + 12),
                  fill=(250, 250, 252), outline=INK, width=sc(5))

    # ---- queue right: carrot in a swim cap, arms crossed -----------------
    cx = 828
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse(box(cx - 92, shelf_y - 18, cx + 92, shelf_y + 24),
                               fill=(4, 10, 20, 130))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(sc(10))))
    d = ImageDraw.Draw(img)
    # green tops poking from under the cap
    for dx, lean in ((-30, -26), (0, 0), (30, 26)):
        thick_line(d, [(cx + dx, 512), (cx + dx + lean, 438)], (84, 160, 84), 17)
    # carrot body
    d.polygon([(sc(cx - 78), sc(560)), (sc(cx + 78), sc(560)), (sc(cx + 16), sc(shelf_y)),
               (sc(cx - 16), sc(shelf_y))], fill=(242, 140, 60), outline=INK, width=sc(7))
    for ly, lw in ((640, 62), (716, 46), (788, 30)):
        thick_line(d, [(cx - lw, ly), (cx - lw + 34, ly + 6)], (208, 104, 40), 8)
    # swim cap
    d.pieslice(box(cx - 84, 462, cx + 84, 612), 180, 360,
               fill=(58, 134, 255), outline=INK, width=sc(7))
    d.rounded_rectangle(box(cx - 84, 530, cx + 84, 562), radius=sc(14),
                        fill=(38, 104, 214), outline=INK, width=sc(6))
    d.ellipse(box(cx - 16, 452, cx + 16, 484), fill=(255, 214, 92), outline=INK, width=sc(5))
    # impatient face: side-eye toward the jar, flat mouth
    for sx in (-34, 34):
        d.ellipse(box(cx + sx - 15, 592, cx + sx + 15, 622), fill=(255, 255, 255),
                  outline=INK, width=sc(5))
        d.ellipse(box(cx + sx - 16, 600, cx + sx - 2, 616), fill=INK)
        thick_line(d, [(cx + sx - 18, 582), (cx + sx + 18, 588)], INK, 7)
    arc(d, cx, 668, 20, 12, 200, 340, INK, 7)  # frown
    # crossed arms
    thick_line(d, [(cx - 70, 686), (cx + 54, 738)], INK, 38)
    thick_line(d, [(cx + 70, 686), (cx - 54, 738)], INK, 38)
    thick_line(d, [(cx - 70, 686), (cx + 54, 738)], (242, 140, 60), 27)
    thick_line(d, [(cx + 70, 686), (cx - 54, 738)], (242, 140, 60), 27)
    # tapping foot + motion ticks
    d.ellipse(box(cx + 6, shelf_y - 16, cx + 76, shelf_y + 10),
              fill=(242, 140, 60), outline=INK, width=sc(5))
    for tx, ty in ((cx + 92, shelf_y - 44), (cx + 104, shelf_y - 16), (cx + 92, shelf_y + 12)):
        thick_line(d, [(tx, ty), (tx + 22, ty - 8)], (170, 210, 240), 7)

    # ---- fridge frame ------------------------------------------------------
    d.rounded_rectangle(box(18, 18, W - 18, W - 18), radius=sc(36),
                        outline=(120, 164, 204), width=sc(10))
    d.rounded_rectangle(box(34, 34, W - 34, W - 34), radius=sc(28),
                        outline=(52, 92, 132), width=sc(5))

    # vignette
    vig = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for i in range(30):
        a = int(90 * (i / 30) ** 2)
        vd.rounded_rectangle(box(i * 2, i * 2, W - i * 2, W - i * 2), radius=sc(40),
                             outline=(4, 8, 16, a), width=sc(4))
    img.alpha_composite(vig)

    return img.convert("RGB").resize((W, W), Image.LANCZOS)


def main():
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img = draw()
    img.save(out, "PNG", optimize=True)
    os.chmod(out, 0o644)


if __name__ == "__main__":
    main()
