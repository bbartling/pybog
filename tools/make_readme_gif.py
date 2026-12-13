"""Render the README animation. Run with Python and Pillow 10.1 or newer.

The trace comes from the deadband cassette. The Workbench still is the owner's
lockstep_hys, pre_y_start=false bench capture, cropped to the connected blocks.
"""
from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "docs/media"
SIZE = (1080, 560)
PAPER = "#F4F1E8"
INK = "#172A29"
MUTED = "#53645E"
RULE = "#C9CEC3"
TEAL = "#006657"
MINT = "#ACF1CF"
ORANGE = "#FF9D59"
WHITE = "#FFFFFF"
FONT_FILES = {
    "display": ("segoeuib.ttf", "DejaVuSans-Bold.ttf"),
    "text": ("segoeui.ttf", "DejaVuSans.ttf"),
    "mono": ("consola.ttf", "DejaVuSansMono.ttf"),
}
TITLES = ("", "Compile the wire sheet.",
          "Open it in Workbench.", "Replay it in Python.")
STAGES = ("Modelica CDL", "pybog convert", "Workbench", "Python preview")


@lru_cache
def font(size, face):
    for name in FONT_FILES[face]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def label(draw, x, y, text, size=20, color=INK, face="text", anchor="lt"):
    draw.text((x, y), text, fill=color, font=font(size, face), anchor=anchor)


def base(stage):
    im = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(im)
    # A switching signal doubles as the wordmark's icon.
    d.rounded_rectangle((36, 24, 75, 63), radius=9, fill=TEAL)
    d.line([(43, 49), (52, 49), (52, 37), (65, 37), (65, 44)], fill=MINT, width=3)
    label(d, 86, 26, "PyBog", 31, face="display")
    label(d, 1044, 34, "CONTROL SEQUENCES   /   HYSTERESIS", 19, MUTED, "mono", "rt")
    d.line((36, 79, 1044, 79), fill=RULE, width=1)
    label(d, 36, 99, TITLES[stage], 55, face="display")
    for i, name in enumerate(STAGES):
        x = 36 + i * 255
        d.rectangle((x, 493, x+241, 496), fill=TEAL if i == stage else RULE)
        label(d, x, 511, f"0{i+1}", 18, TEAL if i == stage else MUTED, "mono")
        label(d, x+35, 507, name, 22, TEAL if i == stage else MUTED,
              "display" if i == stage else "text")
    return im


def panel(d):
    d.rounded_rectangle((36, 179, 1044, 464), radius=15, fill=INK)


def source(trace, selected=None):
    im = base(0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((36, 99, 1044, 464), radius=15, fill=INK)
    label(d, 65, 132, "MODELICA CDL", 19, ORANGE, "mono")
    label(d, 61, 183, "Turn CDL into", 60, PAPER, "display")
    label(d, 61, 249, "a wire sheet.", 60, MINT, "display")
    label(d, 66, 354, "CDL.Reals.Hysteresis h(", 22, PAPER, "mono")
    label(d, 66, 385, "  uLow=1.0, uHigh=2.0);", 22, PAPER, "mono")
    d.line((517, 134, 517, 429), fill=MUTED)
    label(d, 552, 147, "Hysteresis", 31, WHITE, "display")
    label(d, 553, 196, "Input signal  /  u", 20, MINT)
    left, right = 553, 949
    x = lambda i: round(left + i*(right-left)/(len(trace)-1))
    y = lambda v: round(410 - 53*v)
    for v, name in ((1, "LOW"), (2, "HIGH")):
        d.line((left, y(v), right, y(v)), fill=MUTED)
        label(d, right+9, y(v)-7, name, 16, MINT, "mono")
    points = [(x(i), y(row["inputs"]["u"])) for i, row in enumerate(trace)]
    if len(points) > 1:
        d.line(points, fill=ORANGE, width=4, joint="curve")
    for px, py in points:
        d.ellipse((px-4, py-4, px+4, py+4), fill=ORANGE)
    if selected is not None:
        px, py = points[selected]
        d.ellipse((px-10, py-10, px+10, py+10), outline=ORANGE, width=2)
    label(d, left, 415, "0 s", 16, PAPER, "mono")
    label(d, right, 415, f"{trace[-1]['t']} s", 16, PAPER, "mono", "rt")
    return im


def convert(show_result):
    im = base(1)
    d = ImageDraw.Draw(im)
    panel(d)
    label(d, 66, 211, "TERMINAL", 17, MINT, "mono")
    label(d, 67, 265, "$", 32, ORANGE, "mono")
    label(d, 106, 265, "pybog convert deadband.json -o deadband.bog", 31, WHITE, "mono")
    if show_result:
        label(d, 106, 321, "Wrote deadband.bog (1 CDL block(s))", 24, MINT, "mono")
    d.line((67, 383, 1012, 383), fill=MUTED)
    label(d, 67, 402, "Normalized CDL-JSON input", 21, PAPER)
    label(d, 1012, 402, "Niagara archive output", 21, PAPER, anchor="rt")
    return im


def workbench():
    im = base(2)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((36, 178, 1044, 467), radius=8, fill=WHITE, outline=RULE)
    # Preserve the real diagram and values. Remove only blank grid and the note.
    with Image.open(MEDIA / "src/hysteresis-workbench.png") as shot:
        crop = shot.crop((8, 16, 1018, 304)).convert("RGB")
        crop.thumbnail((978, 280), Image.Resampling.LANCZOS)
        im.paste(crop, ((SIZE[0]-crop.width)//2, 182))
    return im


def python_preview(trace, count):
    im = base(3)
    d = ImageDraw.Draw(im)
    panel(d)
    label(d, 65, 209, "PYTHON EMITTER   /   PROTOTYPE", 19, MINT, "mono")
    label(d, 66, 270, "seq.reset(t0=0)", 27, WHITE, "mono")
    label(d, 66, 316, 'seq.step(1, {"u": 2.5})', 27, WHITE, "mono")
    label(d, 66, 406, "Future Python output tracking  /  #80", 19, PAPER)
    d.line((520, 205, 520, 438), fill=MUTED)
    label(d, 555, 210, "Deadband replay", 25, WHITE, "display")
    for i, row in enumerate(trace):
        x = 578 + 65*i
        if i < count:
            val = row["expected"]["hys_false.y"]
            color = ORANGE if val else MINT
            d.ellipse((x-12, 304, x+12, 328), fill=color if val else INK, outline=color, width=3)
            label(d, x, 347, str(int(val)), 23, color, "mono", "mt")
        else:
            d.line((x-3, 316, x+3, 316), fill=MUTED, width=2)
    label(d, 555, 406, "Output y   /   1-second samples", 19, PAPER)
    return im


def main():
    cassette = ROOT / "validation/cxf_parity/deadband.lockstep.json"
    trace = json.loads(cassette.read_text(encoding="utf-8"))["steps"]
    # The full trace is the poster for README viewers that disable animation.
    sequence = [(source(trace), 1800), (source(trace, 3), 650), (source(trace, 6), 650),
                (convert(False), 650),
                (convert(True), 2200), (workbench(), 4200)]
    sequence.extend((python_preview(trace, n), 160) for n in range(1, len(trace)))
    sequence.append((python_preview(trace, len(trace)), 2600))
    frames = [im.quantize(colors=192, method=Image.Quantize.MEDIANCUT) for im, _ in sequence]
    frames[0].save(MEDIA / "pybog-flow.gif", save_all=True, append_images=frames[1:],
                   duration=[ms for _, ms in sequence], loop=0, optimize=True, disposal=1)


if __name__ == "__main__":
    main()
