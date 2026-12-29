"""Render the illustrated README walkthrough with Pillow and DejaVu fonts."""

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MEDIA = Path(__file__).resolve().parents[1] / "docs/media"
shot = Image.open(MEDIA / "src/hysteresis-workbench.png").convert("RGB").crop((0, 0, 1024, 304))
white, muted, mint, blue, orange = "#f5f8fc", "#aac0d4", "#66e6bb", "#85c8ff", "#ffae84"
ink, pane = "#101c2b", "#1b3045"
frames, delays = [], []


@lru_cache
def font(size, style):
    return ImageFont.truetype("DejaVuSans" + style + ".ttf", size)


def scene(stage, step):
    im = Image.new("RGB", (1120, 640), "#0b1523")
    d = ImageDraw.Draw(im)

    def box(x, y, w, h, c, r=10):
        d.rounded_rectangle((x, y, x + w, y + h), r, fill=c)

    def label(x, y, s, size=20, c=white, style=""):
        d.text((x, y), s, font=font(size, style), fill=c, anchor="lt")

    def strong(x, y, s, n=20, c=white):
        label(x, y, s, n, c, "-Bold")

    def code(x, y, s, c=white, n=21):
        label(x, y, s, n, c, "Mono")

    def tick(x, y):
        d.ellipse((x, y, x + 26, y + 26), fill=mint)
        d.line([(x + 6, y + 13), (x + 11, y + 18), (x + 20, y + 8)], fill=ink, width=3)

    strong(39, 28, "PyBog", 28, mint)
    for i, name in enumerate(["Prompt", "Modelica", "Docker", "Archive", "Workbench"]):
        x = 212 + i * 174
        label(x, 32, name, 19, white if i == stage else muted, "-Bold" if i == stage else "")
        box(x, 64, 155, 4, mint if i <= stage else pane, 2)
    box(65, 92, 990, 496, "#94a8bc", 23)
    box(67, 94, 986, 492, "#060b12", 22)
    box(555, 100, 10, 6, pane, 3)
    box(82, 113, 956, 455, ink, 7)
    d.polygon(
        [(65, 585), (1055, 585), (1103, 599), (1086, 610), (34, 610), (17, 599)], fill="#8194ac"
    )
    d.polygon([(65, 585), (1055, 585), (1103, 599), (17, 599)], fill="#d2deea")
    box(475, 586, 170, 7, "#8498ac", 3)
    box(82, 113, 956, 51, pane, 5)
    strong(
        108,
        129,
        [
            "Claude   /   Plant controls",
            "Claude   /   LagRequest.mo",
            "Docker Desktop   /   PyBog",
            "PyBog   /   Build output",
            "Niagara Workbench   /   Wire Sheet",
        ][stage],
        20,
    )
    label(839, 130, "Illustrated demo" if stage != 4 else "Bench capture", 16, muted)
    if stage == 0:
        strong(136, 205, "Technician", 19, orange)
        box(135, 242, 850, 165, "#273a4e", 18)
        for k, line in enumerate(
            [
                "Stage a second chiller from plant load.",
                "Start with the 85% on / 60% off thresholds.",
                "Test the deadband before adding timers.",
            ]
        ):
            if step >= k:
                label(163, 263 + k * 45, line, 26)
        if step >= 3:
            strong(136, 444, "Claude", 19, orange)
            label(136, 479, "I’ll model the load thresholds in Modelica CDL.", 25)
    if stage == 1:
        label(125, 190, "Lag chiller request    /    threshold logic only", 20, mint)
        for k, line in enumerate(
            [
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
        ):
            if k <= step:
                code(123, 236 + k * 34, str(k + 1), muted)
                code(
                    168,
                    236 + k * 34,
                    line,
                    orange if k in (0, 5, 8) else mint if k in (3, 4) else white,
                )
    if stage == 2:
        box(131, 196, 860, 337, "#245383", 18)
        box(133, 198, 856, 333, "#10253b", 17)
        strong(167, 224, "PyBog", 29, blue)
        code(359, 230, "ghcr.io/bbartling/pybog-toolchain", muted, 19)
        for k, item in enumerate(
            [
                "OpenModelica syntax and compilation",
                "CDL validation",
                "Simulation against expected outputs",
                "CXF export and Niagara block mapping",
                "Offline archive inspection",
            ]
        ):
            y = 279 + k * 47
            if step > k:
                tick(169, y)
            else:
                d.ellipse((169, y, 195, y + 26), outline=blue if step == k else pane, width=3)
            label(216, y + 2, item, 22, white if step >= k else muted)
    if stage == 3:
        label(141, 216, "WINDOWS    /    DOCUMENTS    /    PYBOG", 18, muted, "-Bold")
        box(138, 264, 842, 122, pane, 14)
        box(164, 283, 92, 84, mint)
        strong(175, 314, ".bog", 25, ink)
        strong(285, 307, "LagRequest.bog", 34)
        if step:
            strong(140, 434, "Next, open the file in Workbench.", 28, mint)
            label(140, 485, "The technician reviews the wiresheet on an isolated bench.", 21)
    if stage == 4:
        strong(109, 191, "Hysteresis example", 26)
        label(435, 196, "Reference capture from the existing bench", 19, muted)
        im.paste(shot.resize((956, 284), Image.Resampling.LANCZOS), (82, 243))
        label(109, 538, "Separate example showing the threshold logic only", 17, mint)
    return im


def add(im, ms):
    frames.append(im)
    delays.append(ms)


for stage, timing in enumerate(
    [[330, 420, 1800, 1900], [160] * 8 + [2800], [550] * 5 + [1500], [850, 1750], [1650]]
):
    for step, ms in enumerate(timing):
        im = scene(stage, step)
        if stage == 2 and step == 0:
            for inset in [20, 40, 60]:
                add(im.crop((inset, inset * 5 // 4, 1120 - inset, 640)).resize(im.size), 90)
        if stage == 2:
            im = im.crop((80, 100, 1040, 640)).resize(im.size)
        add(im, ms)
# Hold the full-width bench capture for readers on smaller displays.
detail = Image.new("RGB", (1120, 640), ink)
draw = ImageDraw.Draw(detail)
draw.text((38, 39), "Niagara Workbench", font=font(28, "-Bold"), fill=mint)
draw.text((38, 86), "Hysteresis   /   Reference wiresheet", font=font(25, ""), fill=white)
detail.paste(shot.resize((1120, 333), Image.Resampling.LANCZOS), (0, 151))
for x, title, caption in [
    (38, "01   Compare", "Low and high limits"),
    (412, "02   Hold", "Remember the last state"),
    (823, "03   Output", "Boolean command"),
]:
    draw.text((x, 519), title, font=font(23, "-Bold"), fill=mint)
    draw.text((x, 560), caption, font=font(21, ""), fill=white)
add(detail, 4800)
palette = Image.new("RGB", (560, 320 * 5))
for n, i in enumerate([3, 12, 21, 23, -1]):
    palette.paste(frames[i].resize((560, 320)), (0, 320 * n))
palette = palette.quantize(192)
out = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in frames]
out[0].save(
    MEDIA / "pybog-flow.gif",
    save_all=True,
    append_images=out[1:],
    duration=delays,
    loop=0,
    optimize=False,
)
