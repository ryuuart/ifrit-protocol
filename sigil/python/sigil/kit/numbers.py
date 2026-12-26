"""The pieces that set numbers large or in columns: one figure that is live, and a table of many.

A ``.numeral`` is its ``.number`` with a ``.unit``, between a ``.label`` and a
``.caption``, and what stands in the room beside the figure is ``.aside``; a
figure of more than four characters is ``.number.long``. A
``.table`` is one grid of ``.cell``: a cell after the first column is
``.measured``, one of the heads ``.heads`` and one of the row that is spoken
of ``.marked``, and one of a further column of words ``.measured.left``. A
``.tag`` is the ``.index`` a row is spoken of by before its name.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from functools import lru_cache
from typing import Any, Unpack

from sigil import _ticks
from sigil.elements import Element, box, row, text
from sigil.elements.keywords import PieceKeywords, Words
from sigil.signals import Readable, computed, each
from sigil.text import layout
from .look import SANS
from .pieces import followed, line, piece

__all__ = ["listed", "numeral", "signed", "table", "tag"]

# What of a numeral's keywords is said of its figure and not of the box round it and its lines.
_OF_TYPE = ("color", "font_family", "font_size", "font_stretch", "font_style", "font_variation_settings", "font_weight",
            "letter_spacing", "line_height")


def numeral(value: Words, unit: Words = None, *, label: Words = None, caption: Words = None, aside: Any = None,
            minor: bool = False, **declared: Unpack[PieceKeywords]) -> Element:
    """One figure as large as a sheet has them, in the accent, with its unit beside it and a line over and under.

    It is for the value a sheet is about, which is live. ``minor`` is the
    lesser register, in ink, for one of several. A figure of up to four
    characters is set the largest and a longer one smaller, and neither is
    held to the column it stands in: a figure that is to keep one size, or
    has more than six characters, states its ``font_size``, which with the
    other words for type is said of the figure alone. ``color`` is of the
    figure and its unit, and ``color="currentcolor"`` that of the words round it.
    The strokes of the first character start at the edge of the column and
    those of the last end as far from the unit, whichever they are: figures
    are all of one width, and a 1 fills less of it than an 8::

        kit.numeral(reading, "px", font_size=90)

    ``aside`` is content for the room a figure of one digit or two leaves at
    its right, a small table or a drawing. It takes all of that room and ends
    level with the figure's foot::

        kit.numeral(3, aside=kit.table(met, heads=("in common", "square units")))
    """
    register = " minor" if minor else ""
    of_type = {name: declared.pop(name) for name in _OF_TYPE if name in declared}
    value = signed(value)
    size = [] if minor else [{"long": followed(lambda words: len(str(words)) > 4, value)}]
    if not minor:
        style = {"font_family": of_type.get("font_family", SANS), "font_weight": of_type.get("font_weight", 700)}
        for side, margin in enumerate(("margin_left", "margin_right")):
            of_type[margin] = followed(lambda words, family, weight, side=side: _bearing(str(words), side, family, weight),
                                       value, *style.values())
    number = text(value, classes=[*f"number{register}".split(), *size], **of_type)
    if (unit := line(f"number{register} unit", unit)) is not None and "color" in of_type:
        unit = unit.replace(color=of_type["color"])
    figure = row(number, unit, align_items="baseline", gap=6 if minor else 10) if unit else number
    return piece("numeral", (
        line("label", label),
        figure if aside is None else row(box(figure, flex_shrink=0), box(aside, classes="aside"), align_items="flex-end"),
        line("caption", caption),
    ), declared)


@lru_cache(maxsize=256)
def _bearing(words: str, side: int, family: Any, weight: Any) -> str:
    """The margin that takes off the white at the left of a figure, side 0, or at its right, side 1."""
    if not words.strip():
        return "0"
    # Only the character at that side is measured, since the others say nothing of its white.
    made = layout(words[-1 if side else 0], font_family=family, font_weight=weight, font_size=100,
                  font_variant_numeric="tabular-nums")
    left, _, wide, _ = made.outline().bounds()
    return f"{-(made.width - left - wide if side else left) / 100:.4f}em"


def table(rows: Iterable[Sequence[Any]] | Readable[Iterable[Sequence[Any]] | None], *, heads: Sequence[Words] | None = None,
          marked: int | Readable[int | None] | None = None, left: Collection[int] = (), min_rows: int = 0,
          **declared: Unpack[PieceKeywords]) -> Element:
    """Rows under hairlines, what each is about at the left and what was measured of it in columns ranged right.

    A cell is words, a number, a signal of either or an element. ``heads``
    names the columns, and ``marked`` is the place of the row that is spoken
    of, counted from 0, which is set in the accent, the code and the captions
    in it too. ``left`` is the places of further columns that hold words,
    counted from 0, which are ranged left with their heads. The first column
    takes the room the others leave; ``grid_template_columns`` says otherwise::

        kit.table([(kit.tag(1, "Halo"), "under it", 0.14)], heads=("", "where", "share"), left=(1,))

    ``rows`` may be a signal or a computed of the rows, for a table that
    gains and loses them as :func:`sigil.signals.each` does its items:
    ``None`` is no rows, and each is known by what is in it. A row of it is
    made when it first appears, so what changes in a row that stays is a
    signal in its cell. ``min_rows`` is how many rows stand from the start:
    those there is nothing for yet are hairlines and room, so that a table
    that fills keeps its height.
    """
    if isinstance(rows, Readable):
        return _following(rows, heads, marked, left, min_rows, declared)
    rows = [tuple(cells) for cells in listed(rows)]
    if marked is not None and not isinstance(marked, Readable) and marked not in range(len(rows)):
        raise ValueError(f"'marked' is the place of one of the table's {len(rows)} rows, counted from 0, not {marked!r}")
    return piece("table", (
        _heads(heads, left),
        [_cells(cells, followed(lambda marked, place=place: marked == place, marked), left)
         for place, cells in enumerate(_even(rows, heads))],
        [_blank(columns) for _, columns in _unfilled(rows, min_rows, heads)],
    ), {"grid_template_columns": _tracks(rows, heads), **declared})


def tag(index: Words, *name: Any, **declared: Unpack[PieceKeywords]) -> Element:
    """The number or the letter something is spoken of by, light on ink as over a figure, before its name.

    It ties the row of a table to the figure with that ``index``, or stands
    by itself over a part of a picture.
    """
    return piece("tag", (line("index", index), name), declared)


def _following(rows: Readable, heads: Sequence[Any] | None, marked: Any, left: Collection[int], min_rows: int,
               declared: Any) -> Element:
    """A table whose rows come and go."""
    given = computed(lambda: _even([tuple(cells) for cells in listed(rows())], heads))

    def shown(cells: tuple, place: Readable[int]) -> list[Element]:
        return _cells(cells, marked is not None and followed(lambda marked, place: marked == place, marked, place), left)

    # Each empty row is known by its place, so one that a row takes goes, and the others are left as they are.
    unfilled = each(computed(lambda: _unfilled(given(), min_rows, heads)), lambda empty: _blank(empty[1])) if min_rows else None
    return piece("table", (_heads(heads, left), each(given, shown), unfilled), {
        "grid_template_columns": _tracks(None, heads) if heads is not None else computed(lambda: _tracks(given(), None)),
        **declared})


def listed(items: Iterable[Any] | None) -> list[Any]:
    """What a piece is given to list, as a list, with nothing in it where that is ``None``."""
    return [] if items is None else [*items]


def signed(words: Any) -> Any:
    """What is said of a value, with the sign of what is below zero as wide as a figure, where a hyphen is a stroke."""
    if isinstance(words, Readable):
        return computed(lambda: signed(words()))
    if isinstance(words, bool) or not isinstance(words, (str, int, float)):
        return words
    given = str(words)
    shown = _ticks.signed(given)
    return words if shown == given else shown


def _even(rows: list[tuple], heads: Sequence[Any] | None) -> list[tuple]:
    """The rows as they are given, where each has a cell for every column."""
    count = len(heads) if heads is not None else len(rows[0]) if rows else 0
    for cells in rows:
        if len(cells) != count:
            raise ValueError(f"every row of a table has {count} cells, as its first line does, not {len(cells)}: {cells!r}")
    return rows


def _tracks(rows: Any, heads: Sequence[Any] | None) -> str:
    """The columns of a table: the first as wide as is left, and each other as wide as what it holds."""
    first = heads if heads is not None else next(iter(rows), ())
    return " ".join(["minmax(0px, 1fr)", *["auto"] * (len(tuple(first)) - 1)])


def _heads(heads: Sequence[Any] | None, left: Collection[int]) -> list[Element] | None:
    return None if heads is None else [_cell(column, words, "heads", left) for column, words in enumerate(heads)]


def _cells(cells: tuple, marked: Any, left: Collection[int]) -> list[Element]:
    """The cells of one row, in the accent where it is the one that is spoken of."""
    return [_cell(column, signed(words) if column else words, {"marked": marked}, left)
            for column, words in enumerate(cells)]


def _unfilled(rows: Sequence[tuple], min_rows: int, heads: Sequence[Any] | None) -> list[tuple[int, int]]:
    """The rows a table is short of the number it is to have, each as its place and how many cells it has."""
    columns = len(tuple(heads if heads is not None else next(iter(rows), ("",))))
    return [(place, columns) for place in range(len(rows), min_rows)]


def _blank(columns: int) -> list[Element]:
    """The cells of a row with nothing in it, which is as high as a line of words."""
    return [_cell(column, "\N{NO-BREAK SPACE}", {}) for column in range(columns)]


def _cell(column: int, content: Any, beside: Any, left: Collection[int] = ()) -> Element:
    classes = ["cell", {"measured": column > 0, "left": column > 0 and column in left}, beside]
    if isinstance(content, Element):
        return box(content, classes=classes)
    return text(content if content is not None else "", classes=classes)
