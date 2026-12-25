"""The pieces that set numbers large or in columns: one figure that is live, and a table of many.

A ``.numeral`` is its ``.number`` with a ``.unit``, between a ``.label`` and a
``.caption``. A ``.table`` is one grid of ``.cell``: a cell after the first
column is ``.measured``, one of the heads ``.heads`` and one of the row that
is spoken of ``.marked``.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any, Unpack

from sigil.elements import Element, box, row, text
from sigil.elements.keywords import PieceKeywords
from sigil.signals import Readable
from .pieces import followed, line, piece

__all__ = ["numeral", "table"]


def numeral(value: Any, unit: Any = None, *, label: Any = None, caption: Any = None, minor: bool = False,
            **declared: Unpack[PieceKeywords]) -> Element:
    """One figure as large as a sheet has them, in the accent, with its unit beside it and a line over and under.

    It is for the value a sheet is about, which is live. ``minor`` is the
    lesser register, in ink, for one of several.
    """
    register = " minor" if minor else ""
    number = text(value, classes=f"number{register}")
    unit = line(f"number{register} unit", unit)
    return piece("numeral", (
        line("label", label),
        row(number, unit, align_items="baseline", gap=6) if unit else number,
        line("caption", caption),
    ), declared)


def table(rows: Iterable[Sequence[Any]], *, heads: Sequence[Any] | None = None, marked: int | Readable[int] | None = None,
          **declared: Unpack[PieceKeywords]) -> Element:
    """Rows under hairlines, what each is about at the left and what was measured of it in columns ranged right.

    A cell is words, a number, a signal of either or an element. ``heads``
    names the columns, and ``marked`` is the place of the row that is spoken
    of, counted from 0, which is set in the accent. The first column takes
    the room the others leave; ``grid_template_columns`` says otherwise.
    """
    rows = [tuple(cells) for cells in rows]
    count = len(heads) if heads is not None else len(rows[0]) if rows else 0
    for cells in rows:
        if len(cells) != count:
            raise ValueError(f"every row of a table has {count} cells, as its first line does, not {len(cells)}: {cells!r}")
    others = f" repeat({count - 1}, auto)" if count > 1 else ""
    return piece("table", (
        [_cell(column, words, "heads") for column, words in enumerate(heads)] if heads is not None else None,
        [_cell(column, words, {"marked": followed(lambda marked, place=place: marked == place, marked)})
         for place, cells in enumerate(rows) for column, words in enumerate(cells)],
    ), {"grid_template_columns": f"minmax(0px, 1fr){others}", **declared})


def _cell(column: int, content: Any, beside: Any) -> Element:
    classes = ["cell", {"measured": column > 0}, beside]
    if isinstance(content, Element):
        return box(content, classes=classes)
    return text(content if content is not None else "", classes=classes)
