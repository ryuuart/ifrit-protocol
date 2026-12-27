"""How an outline is shown: ink where it is as it was at the first size, red where it gives, and a hairline for what was there before.

A drawing is in millimetres. The width of its lines is not, so a small thing drawn large has no thicker an edge.
"""

from collections.abc import Sequence

import numpy as np

from sigil import Path, Transform, kit
from sigil.elements import Element, Span, box, span, text
from sigil.plot import dimension, path, plot

INK, ASH, RED, ROSE, GREY, PAPER, CELL = (kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.warm, kit.PALETTE.rose, kit.PALETTE.sky,
                                          kit.PALETTE.background, kit.PALETTE.cell)
CARD = "#fdfcf8"                                # a thing that is cut out, on the field it lies on


def placed(outline: Path, x: float = 0, y: float = 0, turn: float = 0, scale: float = 1) -> Path:
    return outline.transformed(Transform.translate(x, y) @ Transform.rotate(turn) @ Transform.scale(scale))


def view(*outlines: Path, margin: float = 0.06) -> tuple[float, float, float, float]:
    """All of some outlines, and round them a share of the longer side."""
    boxes = np.array([outline.bounds() for outline in outlines if outline.segments()])
    (left, top), (right, bottom) = boxes[:, :2].min(0), (boxes[:, :2] + boxes[:, 2:]).max(0)
    room = margin * max(right - left, bottom - top)
    return left - room, top - room, right - left + 2 * room, bottom - top + 2 * room


def drawing(*layers, of, height: float, **declared) -> Element:
    """Layers in a well, one over another, showing what ``of`` says: outlines, or the four numbers of a view."""
    seen = tuple(of) if isinstance(of[0], (int, float, np.floating)) else view(*of)
    return kit.well(plot(*layers, view_box=seen, clip=True), height=height, place="stretch", **{"padding": 0, **declared})


def filled(outline: Path, color=INK) -> list:
    return [path(outline, fill=color)] if outline.segments() else []


def lined(outline: Path, color=ASH, width: float = 1, **dashes) -> list:
    return [path(outline, stroke=color, stroke_width=width, **dashes)] if outline.segments() else []


def two_inks(parts, width: float = 2.25, x: float = 0, y: float = 0) -> list:
    """What keeps in ink over what gives in red."""
    return [*lined(placed(parts.gives, x, y), RED, width), *lined(placed(parts.keeps, x, y), INK, width)]


def measured(value: float | str, start, end, **said):
    words = value if isinstance(value, str) or value is None else f"{value:z.4g}"
    return dimension(words, start, end, **{"font_size": 11, "color": INK, **said})


def small(words, **said) -> Element:
    return text(words, classes="caption", **said)


def code(words, **said) -> Element:
    return text(words, classes="code", **said)


def wrong(words: str) -> Span:
    """The name of what does not do."""
    return span(words, color=RED)


def crossing(heads: Sequence, rows: Sequence[tuple], *, lead: float = 150, gap: tuple[float, float] = (16, 16), **declared) -> Element:
    """Rows against columns: what heads each, and where they meet a cell. A row is its head and its cells."""
    return box(box(), *heads, *(cell for head, *cells in rows for cell in (head, *cells)), display="grid",
               grid_template_columns=f"{lead}px repeat({len(heads)}, minmax(0px, 1fr))", row_gap=gap[0], column_gap=gap[1], **declared)
