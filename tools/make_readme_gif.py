"""Render the README cartoon with Pillow, DejaVu Sans Bold, DejaVu Sans Mono
and Caveat Bold. Set PYBOG_CAVEAT_FONT to the Caveat Bold TTF path if needed.
The wiresheet is an existing bench example, not a plant qualification.
"""

import os
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK = "#172d36"
P = "#fff6df"
W = "#fffefa"
T = "#008778"
M = "#92e3c0"
Y = "#ffca4b"
R = "#ff764b"
B = "#9cdaed"
G = "#d3e5da"
MEDIA = Path(__file__).resolve().parents[1] / "docs/media"
shot = (
    Image.open(MEDIA / "src/hysteresis-workbench.png").crop((0, 0, 1024, 290)).resize((1920, 544))
)


def xy(p):
    return tuple(int(a * 2) for a in p)


def line(*p, c=INK, w=5):
    d.line([xy(a) for a in p], fill=c, width=w * 2, joint="curve")
    for x, y in (p[0], p[-1]):
        circle(x, y, w / 2, c, None, 0)


def circle(x, y, r, f=P, o=INK, w=4):
    d.ellipse(xy((x - r, y - r, x + r, y + r)), fill=f, outline=o, width=w * 2)


def box(x, y, a, b, f=W, r=12, o=INK, w=4):
    d.rounded_rectangle(xy((x, y, a, b)), radius=r * 2, fill=f, outline=o, width=w * 2)


def poly(p, f, o=INK, w=4):
    d.polygon([xy(a) for a in p], fill=f)
    if o:
        line(*p, p[0], w=w, c=o)


@lru_cache(None)
def font(n, k):
    return ImageFont.truetype(
        [
            os.getenv("PYBOG_CAVEAT_FONT", "Caveat-Bold.ttf"),
            "DejaVuSans-Bold.ttf",
            "DejaVuSansMono.ttf",
        ][k],
        n * 2,
    )


def txt(x, y, s, n=32, c=INK, k=0, anc="lm"):
    d.text(xy((x, y)), s, fill=c, font=font(n, k), anchor=anc)


def arc(x, y, r, a, b, w=4, c=INK):
    d.arc(xy((x - r, y - r, x + r, y + r)), a, b, c, width=w * 2)


def start():
    global im, d
    im = Image.new("RGB", (1920, 1080), P)
    d = ImageDraw.Draw(im)
    for x in range(0, 961, 32):
        for y in range(0, 541, 32):
            circle(x, y, 1, "#e6dbc0", None, 0)


def tag(s):
    box(24, 20, 154, 64, INK, 22)
    txt(89, 41, "PyBog", 24, Y, 1, "mm")
    txt(175, 42, s, 20, INK, 1)


def face(x, y, r=44):
    circle(x, y, r, W)
    for i in [-1, 1]:
        circle(x + 10 + i * 11, y, 3, INK, None)
    arc(x + 11, y + 2, 14, 12, 155, 3)


def burst(x, y, t):
    for j in range(3):
        a = -1.25 + j * 0.53
        line(
            (x + cos(a) * 12, y + sin(a) * 12),
            (x + cos(a) * (28 + t), y + sin(a) * (28 + t)),
            c=R,
            w=5,
        )


def desk(t, end=False):
    start()
    tag("")
    line((60, 503), (915, 503), w=4)
    box(322, 337, 349, 502, T, 7)
    box(839, 337, 866, 502, T, 7)
    box(278, 320, 907, 346, Y, 8)
    # Straight-backed technician with both boots planted beside the desk
    h = sin(t * 0.6) * 1.6
    for j in [-1, 1]:
        x = 196 + j * 35
        line((196, 348), (x, 478), w=9)
        box(x - 13, 474, x + 33, 501, INK, 10)
        line((x - 6, 493), (x + 26, 493), w=3, c=Y)
    line((196, 205), (196, 355), w=10)
    line((196, 240), (264, 276), (374, 287 + 6 * sin(t * 1.65)), w=7)
    circle(374, 287 + 6 * sin(t * 1.65), 9, W)
    box(163, 222, 229, 353, Y, 14)
    box(166, 299, 226, 316, W, 1, None)
    line((197, 226), (197, 349), w=3)
    circle(197, 161 + h, 58, W)
    arc(215, 180 + h, 17, 26, 151, 4)
    arc(195, 148 + h, 62, 178, 360, 6)
    arc(195, 148 + h, 58, 180, 360, 56, Y)
    box(126, 133 + h, 275, 152 + h, Y, 8)
    line((183, 101 + h), (183, 129 + h), w=5)
    for x in (194, 233):
        circle(x, 171 + h, 17, None, INK, 3)
        circle(x + 5, 171 + h, 4, INK, None)
    line((210, 171 + h), (217, 171 + h), w=3)
    line((182, 244), (242, 295), (334, 287 - 6 * sin(t * 1.65)), w=8)
    circle(334, 287 - 6 * sin(t * 1.65), 10, W)
    if not end and t % 6 < 3:
        txt(285, 240, "tap tap", 23, T)
    global im, d
    bg = im
    im = Image.new("RGBA", bg.size)
    d = ImageDraw.Draw(im)
    box(312, 442, 776, 459, INK)
    box(390, 239, 778, 450, INK, 19)
    box(405, 251, 763, 428, W, 6, None)
    if not end:
        txt(437, 278, "Claude", 27, INK, 1)
        txt(437, 316, "Stage a second chiller."[: int(t * 1.6)], 27)
        if t > 15:
            txt(437, 347, "85% on, 60% off."[: int((t - 15) * 2)], 27)
        box(434, 371, 728, 404, M, 14, None)
        txt(447, 387, "PyBog   /   Modelica CDL", 17, INK, 1)
    else:
        txt(426, 276, "Niagara Workbench", 19, INK, 1)
        box(426, 302, 737, 407, G, 6, None)
        if t < 16:
            x = 840 - 17 * t
            y = 377 - 4 * t
            box(x - 64, y - 29, x + 36, y + 16, Y, 9)
            txt(x - 55, y - 7, ".bog", 23, INK, 1)
            poly([(x, y), (x + 6, y + 31), (x + 13, y + 21), (x + 28, y + 20)], W, INK, 3)
        else:
            im.paste(shot.resize((620, 176)), (854, 619))
            burst(780, 275, t % 6)
    box(800, 384, 860, 458, R, 12)
    arc(863, 419, 21, -90, 90, 6)
    for j in range(2):
        line(*[(816 + j * 21 + 5 * sin(t * 0.3 + k), 369 - k * 5) for k in range(8)], c=T, w=3)
    bg.paste(im, (0, -276), im)
    im = bg
    d = ImageDraw.Draw(im)
    box(291, 15, 908, 99, W, 35)
    poly([(328, 94), (264, 117), (379, 94)], W, None)
    line((328, 98), (264, 117), (379, 98), w=4)
    txt(
        601,
        56,
        "Let’s open it in Workbench!" if end else "Hey Claude, I need a chiller sequence!",
        35 if not end else 39,
        INK,
        0,
        "mm",
    )


def window(title, sub):
    start()
    tag(title)
    box(64, 99, 910, 501, INK, 20)
    box(56, 89, 902, 493, W, 20)
    for j, c in enumerate([R, Y, M]):
        circle(91 + j * 26, 120, 8, c, INK, 2)
    txt(184, 120, sub, 22, INK, 1)
    line((58, 151), (899, 151), w=3)


def source(t):
    window("CLAUDE WRITES MODELICA", "LagRequest.mo    /    threshold logic")
    box(67, 160, 891, 482, INK, 10, None)
    lines = [
        "block LagRequest",
        "  Buildings.Controls.OBC.CDL.Interfaces.RealInput loadPct;",
        "  Buildings.Controls.OBC.CDL.Interfaces.BooleanOutput lag;",
        "  Buildings.Controls.OBC.CDL.Reals.Hysteresis hys(",
        "    uLow=60, uHigh=85);",
        "equation",
        "  connect(loadPct, hys.u);",
        "  connect(hys.y, lag);",
        "end LagRequest;",
    ]
    for i, s in enumerate(lines):
        if i > t:
            break
        txt(86, 188 + i * 33, str(i + 1), 18, B, 2)
        txt(
            123,
            188 + i * 33,
            s + ("|" if i == t else ""),
            20,
            Y if i in [0, 5, 8] else M if i in [3, 4] else W,
            2,
        )


def helpers(t):
    start()
    tag("INSIDE THE LAPTOP")
    box(45, 87, 916, 482, INK, 28)
    box(56, 98, 905, 467, W, 20)
    poly([(46, 483), (916, 483), (950, 509), (914, 518), (46, 518), (10, 509)], G)
    box(412, 490, 546, 503, INK, 6)
    # Claude is an orange pencil. PyBog is a toolbox.
    y = 322 + 5 * sin(t * 0.44)
    for x in (154, 202):
        line((x, y + 34), (x, 400), (x + 13, 400), w=6)
    box(139, y - 99, 217, y + 50, R, 13)
    poly([(139, y - 87), (178, y - 138), (217, y - 87)], Y)
    poly([(166, y - 122), (178, y - 138), (190, y - 122)], INK)
    box(139, y + 16, 217, y + 33, G, 3)
    for x in (171, 198):
        circle(x, y - 53, 5, INK)
    arc(185, y - 45, 17, 12, 167)
    line((139, y - 14), (108, y + 6), (127, y + 27), w=5)
    line((217, y - 15), (250, y - 3), (273, y - 16), w=5)
    circle(274, y - 16, 8, W)
    txt(178, 433, "Claude", 25, INK, 1, "mm")
    v = 323 + 4 * cos(t * 0.43)
    box(728, v - 73, 808, v - 20, Y, 10)
    box(682, v - 50, 854, v + 53, T, 14)
    box(682, v - 50, 854, v - 15, M, 8)
    for x in [702, 810]:
        box(x, v - 24, x + 22, v - 6, Y, 4)
    for x in [742, 782]:
        circle(x, v + 8, 5, W, None)
    arc(763, v + 12, 18, 10, 165, 4, W)
    for x in [721, 811]:
        line((x, v + 54), (x, 400), (x + 12, 400), w=6)
    line((682, v + 10), (651, v + 24), (633, v - 11), w=6)
    circle(633, v - 11, 9, W)
    line((854, v + 8), (872, v - 9), (860, v - 55), w=6)
    circle(860, v - 55, 10, W)
    txt(767, 433, "PyBog", 25, INK, 1, "mm")
    if t < 14 or t >= 39:
        sending = t < 14
        left = 86 if sending else 347
        box(left, 116, left + 518, 179, P, 23)
        x = left + 92 if sending else left + 417
        poly([(x - 12, 175), (x + 10, 197), (x + 17, 175)], P, None)
        line((x - 12, 178), (x + 10, 197), (x + 17, 178), w=3)
        txt(
            left + 259,
            146,
            "PyBog, check my chiller logic?" if sending else "Chill. I’ve got your .bog!",
            34,
            INK,
            0,
            "mm",
        )
        p = min(1, max(0, (t - 2 if sending else t - 40) / 10))
        p = (1 - cos(p * pi)) / 2
        if not sending:
            p = 1 - p
        x = 333 + 245 * p
        h = 302 - 69 * sin(p * pi)
        box(x - 49, h - 49, x + 49, h + 52, Y if not sending else B, 10)
        txt(x, h + 5, ".mo" if sending else ".bog", 29, INK, 1, "mm")
        if p in (0, 1):
            burst(x + 48, h - 42, 3)
    else:
        txt(480, 152, "Claude + PyBog", 37, T, 1, "mm")
        box(300, 198, 616, 428, P, 15)
        box(394, 186, 520, 211, Y, 7)
        for j, name in enumerate(
            [
                "Compile Modelica",
                "Check CDL",
                "Simulate loads",
                "Map Niagara blocks",
                "Inspect archive",
            ]
        ):
            k = 242 + j * 39
            circle(327, k, 13, M if t >= 16 + j * 5 else W, INK, 3)
            if t >= 16 + j * 5:
                line((320, k), (326, k + 6), (335, k - 6), w=3)
            txt(351, k, name, 21, INK, 1)
        txt(481, 448, "Illustrated build", 15, T, 1, "mm")


def wire():
    start()
    tag("NIAGARA WORKBENCH")
    txt(928, 42, "Hysteresis example", 29, T, 0, "rm")
    box(0, 109, 960, 396, W, 0)
    im.paste(shot, (0, 224))
    for j, s in enumerate(["Compare", "Hold state", "Output"]):
        x = [190, 612, 863][j]
        txt(x, 465, s, 34, INK, 0, "mm")
        line((x, 438), (x, 409), c=T, w=4)
        line((x - 8, 418), (x, 408), (x + 8, 418), c=T, w=4)


def fan(x, y, t):
    circle(x, y, 63, W)
    for j in range(4):
        a = t * 0.28 + pi * j / 2

        def p(u, v, a=a):
            return (x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a))

        poly([p(5, -3), p(38, -17), p(50, -11), p(48, 5), p(6, 6)], M, INK, 3)
    circle(x, y, 12, Y)


def pump(x, y, index, lift):
    """End-suction pump with a flanged discharge and a finned motor."""
    paint, shade, gleam = (
        ("#da4939", "#963131", "#ff9472"),
        ("#237abc", "#165087", "#71c4f3"),
    )[index]
    steel, silver = "#506776", "#c1d5dc"
    # The arms wave out of phase while the original springy knees do the work.
    for side in (-1, 1):
        hand = (x + side * 101, y + 15 - 69 * lift)
        line((x + 42 * side, y + 8), (x + 90 * side, y - 7), hand, w=5)
        circle(*hand, 7, Y, INK, 3)
        line((x + 18 * side, y + 36), (x + 42 * side, y + 66), (x + 28 * side, 447), w=6)
        foot = x + side * 36
        box(foot - 16, 440, foot + 16, 455, steel, 7, INK, 3)
        line((foot - 12, 451), (foot + 12, 451), c=Y, w=2)
    # Cast motor, terminal box and fan shroud.
    box(x + 6, y - 36, x + 67, y + 30, steel, 10)
    box(x + 52, y - 31, x + 78, y + 24, steel, 9)
    box(x + 24, y - 51, x + 53, y - 34, silver, 4, INK, 3)
    for k in range(5):
        v = y - 26 + k * 11
        line((x + 21, v), (x + 60, v), c=silver, w=3)
        line((x + 65, v + 2), (x + 71, v + 2), w=2)
    # Volute, outlet flange, faceplate and bolts.
    u = x - 19
    box(u - 39, y - 76, u - 6, y, paint, 5)
    line((u - 32, y - 70), (u - 32, y - 43), c=gleam, w=4)
    box(u - 50, y - 83, u + 5, y - 69, steel, 4, INK, 3)
    line((u - 43, y - 78), (u - 2, y - 78), c=silver, w=3)
    circle(u, y, 58, shade)
    circle(u - 2, y - 3, 53, paint, None)
    arc(u, y, 51, 182, 290, 4, gleam)
    circle(u, y, 42, steel, INK, 3)
    for j in range(8):
        a = j * pi / 4
        circle(u + 47 * cos(a), y + 47 * sin(a), 4, silver, INK, 2)
    face(u, y, 37)
    box(x + 19, y + 19, x + 70, y + 44, INK, 5)
    txt(x + 44, y + 31, f"P-{index + 1}", 16, W, 1, "mm")
    if lift > 0.92:
        burst(x + 56, y - 56, 4)


def plant(t):
    start()
    tag("MEANWHILE, IN THE CARTOON PLANT…")
    line((88, 456), (879, 456), w=4)
    for x in (631, 807):
        poly([(x - 49, 171), (x + 49, 171), (x + 74, 416), (x - 74, 416)], B)
        box(x - 79, 413, x + 79, 452, T)
        for k in range(6):
            line((x - 42, 279 + k * 18), (x + 42, 279 + k * 18), w=4)
        fan(x, 192, t)
        for j in range(3):
            line(
                *[(x - 34 + 34 * j + 6 * sin(t * 0.4 + k), 117 - k * 5) for k in range(7)], c=T, w=3
            )
    for i, x in enumerate((153, 394)):
        h = abs(sin(t * 0.22 + i * pi / 2))
        y = 345 - 63 * h
        pump(x, y, i, h)
    box(75, 99, 485, 161, W, 27)
    txt(280, 129, "We’re pumped!", 40, INK, 0, "mm")
    txt(480, 498, "PyBog    /    Bench test before field use.", 26, T, 0, "mm")


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def mix(c, a):
    c = tuple(int(c[i : i + 2], 16) for i in (1, 3, 5))
    n = tuple(int(INK[i : i + 2], 16) for i in (1, 3, 5))
    return tuple(int(n[i] + (c[i] - n[i]) * a) for i in range(3))


def endcard(t, last):
    """Closing card for Bens Software Solutions LLC; t is seconds, last is the final scene."""
    global im, d
    im = last.resize((1920, 1080))
    d = ImageDraw.Draw(im)
    r = ease(t / 0.7) * 552 + 1
    circle(480, 270, r, INK, None, 0)
    if t < 0.7:
        return
    a, p, u = ease((t - 0.6) / 0.9), ease((t - 1.0) / 0.8), ease((t - 1.3) / 0.9)
    s, m = ease((t - 2.0) / 0.8), ease((t - 2.6) / 0.7)
    title = "Bens Software Solutions"
    tw = d.textlength(title, font=font(50, 1)) / 2
    lw = d.textlength("LLC", font=font(26, 1)) / 2 + 30
    x0 = 480 - (tw + 18 + lw) / 2
    y = 222 + (1 - a) * 15
    txt(x0, y, title, 50, mix(W, a), 1)
    if p:
        px = x0 + tw + 18
        box(px, y - 21, px + lw, y + 21, mix(Y, p), 21, None, 0)
        txt(px + lw / 2, y, "LLC", 26, INK, 1, "mm")
    half = u * (tw + 18 + lw) / 2
    if u:
        box(480 - half, 300, 480 + half, 306, Y, 3, None, 0)
    if s:
        txt(480, 354 + (1 - s) * 8, "Creative full-stack development for smart buildings", 40, mix(M, s), 0, "mm")
    if m:
        sub = "BUILDING AUTOMATION  \u2022  FAULT DETECTION  \u2022  CONTROLS"
        txt(480, 410, sub, 18, mix("#aabec6", m), 1, "mm")


if __name__ == "__main__":
    frames = []
    times = []

    def add(ms=80, frame=None):
        frames.append((im if frame is None else frame).resize((960, 540), Image.Resampling.LANCZOS))
        times.append(ms)

    for t in range(32):
        desk(t)
        add()
    for j in range(1, 10):
        f = (1 - cos(j * pi / 9)) / 2
        add(60, im.crop(xy((399 * f, 104 * f, 960 - 192 * f, 540 - 228 * f))))
    for t in range(9):
        source(t)
        add(200 if t != 8 else 2250)
    for t in range(53):
        helpers(t)
        add(800 if t in [1, 51] else 120)
    for t in range(28):
        desk(t, True)
        add()
    wire()
    add(4300)
    for t in range(48):
        plant(t)
        add()
    last = frames[-1]
    for k in range(100):
        endcard(k / 20, last)
        add(50 if k < 99 else 3000)
    board = Image.new("RGB", (960, 1080))
    for i, j in enumerate([29, 49, 57, 84, 95, 111, 131, 143]):
        board.paste(frames[j].resize((480, 270)), (i % 2 * 480, i // 2 * 270))

    pal = board.quantize(192, method=Image.Quantize.MAXCOVERAGE)
    out = [a.quantize(palette=pal, dither=Image.Dither.NONE) for a in frames]
    out[0].save(
        MEDIA / "pybog-flow-v4.gif",
        save_all=True,
        append_images=out[1:],
        duration=times,
        loop=0,
        optimize=False,
    )
