"""Wire-sheet text notes (Niagara ``b:WsTextBlock``).

Workbench does not wrap a text block, so every line break has to be in the
``text`` slot. :func:`wrap_note_text` hard-wraps at a fixed column and
:func:`note_box_size` sizes the block's ``wsAnnotation`` (x, y, width,
height; components only carry x, y, width) to fit the wrapped text. The
character and line factors were measured from a block sized by hand in
Workbench 4.15: 15 lines of up to 73 characters fit in 66 x 18.
"""

from __future__ import annotations

import math
import textwrap

#: Column at which note text is hard-wrapped.
NOTE_WRAP_COLUMNS = 72
#: Wire-sheet width units per character and height units per line.
CHAR_WIDTH = 0.9
LINE_HEIGHT = 1.2
#: Narrowest body a wrapped line keeps; deeper indents are shortened instead.
MIN_BODY_COLUMNS = 20


def wrap_note_text(text: str, width: int = NOTE_WRAP_COLUMNS) -> list[str]:
    """Hard-wrap ``text`` at ``width`` columns, keeping blank lines and indents."""
    lines: list[str] = []
    for paragraph in text.replace("\r\n", "\n").split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        indent = paragraph[: len(paragraph) - len(paragraph.lstrip())]
        bullet = ""
        body = paragraph.strip()
        if body.startswith("- "):
            bullet = "- "
            body = body[2:]
        # Indent + bullet + body never exceed ``width``: an indent too deep to
        # leave MIN_BODY_COLUMNS for the body is shortened.
        keep = max(0, width - len(bullet) - MIN_BODY_COLUMNS)
        indent = indent[:keep]
        wrapped = textwrap.wrap(
            body,
            width=max(1, width - len(indent) - len(bullet)),
            break_long_words=True,
            break_on_hyphens=False,
        ) or [""]
        lines.append(indent + bullet + wrapped[0])
        pad = indent + " " * len(bullet)
        lines.extend(pad + w for w in wrapped[1:])
    while lines and not lines[-1]:
        lines.pop()
    return lines


def note_box_size(lines: list[str]) -> tuple[int, int]:
    """Wire-sheet (width, height) that fits ``lines`` without clipping."""
    longest = max((len(line) for line in lines), default=0)
    width = max(12, math.ceil(longest * CHAR_WIDTH) + 2)
    height = max(3, math.ceil(len(lines) * LINE_HEIGHT) + 1)
    return width, height


def encode_note_text(lines: list[str]) -> str:
    """Join wrapped lines for the ``text`` slot (``save()`` writes each break as ``&#xa;``)."""
    return "\n".join(lines)


def unused_private_use_char(text: str) -> str:
    """A private-use character that does not occur in ``text``."""
    used = set(text)
    for code in range(0xE000, 0xF900):
        if chr(code) not in used:
            return chr(code)
    raise ValueError("every private-use character occurs in the archive")

def note_position(
    comp_coords: dict[str, tuple[int, int]],
    start_x: int,
    start_y: int,
    row: int,
) -> tuple[int, int]:
    """Grid position for a folder note: left column, two rows below the lowest block.

    Components sit one ``row`` apart, so the extra row of clearance keeps a
    tall block in the bottom position clear of the note.
    """
    if not comp_coords:
        return start_x, start_y
    lowest = max(int(y) for _x, y in comp_coords.values())
    return start_x, lowest + 2 * row
