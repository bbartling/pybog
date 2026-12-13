"""Build docs/media/pybog-flow.gif from the four storyboard stills."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "docs" / "media" / "src"
OUT = REPO / "docs" / "media" / "pybog-flow.gif"
W, H = 960, 540
BAR = 52
DURATION_MS = 2200

FRAMES = (
    ("frame-modelica-cdl.jpg", "1  Modelica CDL"),
    ("frame-pybog-cli.jpg", "2  pybog convert"),
    ("wiresheet-subtract.png", "3  Niagara wire sheet (.bog)"),
    ("frame-python-oop.jpg", "4  Future: plain Python (issue 80)"),
)


def _font(size: int) -> ImageFont.ImageFont:
    for name in ("segoeui.ttf", "SegoeUI.ttf", "arial.ttf", "calibri.ttf"):
        path = Path(r"C:\Windows\Fonts") / name
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _fit(im: Image.Image) -> Image.Image:
    im = im.convert("RGB")
    inner = Image.new("RGB", (W, H - BAR), (18, 20, 24))
    src_w, src_h = im.size
    scale = min(W / src_w, (H - BAR) / src_h)
    nw, nh = max(1, int(src_w * scale)), max(1, int(src_h * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x, y = (W - nw) // 2, ((H - BAR) - nh) // 2
    inner.paste(im, (x, y))
    return inner


def _caption(text: str) -> Image.Image:
    bar = Image.new("RGB", (W, BAR), (28, 32, 40))
    draw = ImageDraw.Draw(bar)
    draw.rectangle((0, BAR - 3, W, BAR), fill=(88, 196, 140))
    draw.text((18, 12), text, fill=(236, 239, 244), font=_font(22))
    return bar


def main() -> None:
    frames: list[Image.Image] = []
    for name, title in FRAMES:
        body = _fit(Image.open(SRC / name))
        canvas = Image.new("RGB", (W, H), (18, 20, 24))
        canvas.paste(_caption(title), (0, 0))
        canvas.paste(body, (0, BAR))
        frames.append(canvas.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        OUT,
        save_all=True,
        append_images=frames[1:],
        duration=DURATION_MS,
        loop=0,
        optimize=True,
    )
    print(f"wrote {OUT.relative_to(REPO)} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
