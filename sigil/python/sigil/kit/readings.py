"""The pieces that show values: a list, a meter, a gauge, a scrollbar, a timeline, a legend and a console.

Each takes what it shows as its first argument, a share of a whole being a
number from 0 to 1, and reads its looks from the stylesheet by class. A
measured value is ``.output`` wherever it stands, in a line that is
``.reading``. A ``.meter`` and a ``.gauge`` are a ``.track`` and the
``.bar`` over it, which in a gauge are each an ``.arc``; a ``.scrollbar``
holds its ``.thumb``; a ``.timeline`` is a ``.rail`` over ``.marks``, each
``.mark`` a ``.tick`` and an ``.eyebrow``; a ``.legend`` is a list of
``.entry``, each a ``.swatch``, a ``.label`` and a ``.caption``; and a line
of a ``.console`` carries the name of its level.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Iterable, Mapping, Unpack

from sigil import shapes
from sigil.elements import Element, box, row, rule, text
from sigil.elements.keywords import PieceKeywords
from sigil._angle import read as read_angle
from .pieces import piece

__all__ = ["console", "gauge", "legend", "meter", "output", "scrollbar", "timeline"]


def output(readings: Mapping[str, Any], **declared: Unpack[PieceKeywords]) -> Element:
    """Measured values in a list, each name at the left edge and its value at the right."""
    return piece("readings", tuple(_reading(name, value) for name, value in readings.items()), declared)


def meter(share: float, label: str | None = None, reading: Any = None, *, bar: Any = None,
          **declared: Unpack[PieceKeywords]) -> Element:
    """A bar as long as a share of its track, with a name over its left end and a reading over its right.

    ``bar`` is what the bar is filled with, where it is not the stylesheet's.
    """
    # The bar keeps its size and is slid in from the left, so a share that
    # changes moves it by less than a unit and lays nothing out again.
    return piece("meter", (
        _reading(label or "", reading) if label or reading is not None else None,
        box(box(translate_x=f"{(_share(share) - 1) * 100}%", classes="bar", **_filled(bar)), classes="track"),
    ), declared)


def gauge(share: float, reading: Any = None, *, start: float | str = "-225deg", end: float | str = "45deg",
          inner_radius: float = 5 / 6, bar: Any = None, **declared: Unpack[PieceKeywords]) -> Element:
    """A dial: an arc as far round its track as a share of it, with a reading in the middle.

    The track runs from the angle ``start`` to ``end``, clockwise from the
    right where ``end`` is the greater, and ``inner_radius`` is the ring's
    hole as a share of its radius. ``bar`` is what the arc is filled with,
    where it is not the stylesheet's.
    """
    start, end = read_angle("start", start), read_angle("end", end)
    reached = _share(share)
    return piece("gauge", (
        box(classes="track arc", border_shape=_band(start, end, inner_radius)),
        box(classes="bar arc", border_shape=_band(start, start + (end - start) * reached, inner_radius), **_filled(bar))
        if reached > 0 else None,
        text(reading, classes="output") if reading is not None else None,
    ), declared)


def scrollbar(*, view: float, content: float, at: float = 0.0, orientation: str = "vertical",
              **declared: Unpack[PieceKeywords]) -> Element:
    """A thumb as long as the share of the ``content`` that the ``view`` shows, ``at`` a share of its way along.

    ``view`` and ``content`` are one measure, whatever it is: units, lines
    or items. ``orientation`` is ``"vertical"`` or ``"horizontal"``.
    """
    if orientation not in ("vertical", "horizontal"):
        raise ValueError(f"'orientation' is 'vertical' or 'horizontal', not {orientation!r}")
    along = "horizontal" if orientation == "horizontal" else ""
    shown = _share(view / content) if content > 0 else 1.0
    at = _share(at)
    # The room before and after the thumb is shared out by how far along it
    # is, so a thumb held to its least length still ends where the track does.
    return piece(f"scrollbar {along}".strip(), (
        box(flex_grow=at, flex_basis=0),
        box(flex_basis=f"{shown * 100}%", classes=f"thumb {along}"),
        box(flex_grow=1 - at, flex_basis=0),
    ), {**({"flex_direction": "row"} if along else {}), **declared})


def timeline(marks: Iterable[float | tuple[float, str]], **declared: Unpack[PieceKeywords]) -> Element:
    """A rail with ticks under it, each at a share of the rail's length and centred over its name.

    A mark is ``(at, name)``, or ``at`` alone for a lesser tick with no name.
    """
    return piece("timeline", (box(classes="rail"), box((_mark(mark) for mark in marks), classes="marks")), declared)


def legend(entries: Iterable[tuple], **declared: Unpack[PieceKeywords]) -> Element:
    """What each colour stands for: a list of ``(colour, name)`` or ``(colour, name, note)``.

    In the place of a colour an entry may give whatever a box is filled
    with, or an element, which is shown as it is. ``flex_direction="row"``
    runs the entries across.
    """
    return piece("legend", tuple(
        row(color if isinstance(color, Element) else box(classes="swatch", background=color),
            *(text(words, classes=name) for name, words in zip(("label", "caption"), said)), classes="entry")
        for color, *said in entries
    ), declared)


def console(rows: Iterable[str | tuple[str, str]], *, visible: int | None = None,
            levels: Mapping[str, Any] | None = None, **declared: Unpack[PieceKeywords]) -> Element:
    """Lines in one voice, the last ``visible`` of those given, each in the colour of its level.

    A row is its text, or ``(text, level)`` with the level a name. The
    stylesheet colours ``warn`` and ``fail``; ``levels`` gives colours to
    those or to names of the sketch's own.
    """
    if visible is not None and visible < 0:
        raise ValueError(f"'visible' is a number of rows, not {visible!r}")
    shown = list(rows)
    if visible is not None:
        shown = shown[max(0, len(shown) - visible):]
    if levels:
        given = declared.pop("stylesheet", None)
        colors = [rule(f".{name}", color=color) for name, color in levels.items()]
        declared["stylesheet"] = colors if given is None else [*colors, given]
    return piece("console", tuple(
        text(each) if isinstance(each, str) else text(each[0], classes=each[1] or None) for each in shown
    ), declared)


def _reading(name: Any, value: Any) -> Element:
    """A name at the left edge and its measured value, where there is one, at the right."""
    return row(text(name), text(value, classes="output") if value is not None else None, classes="reading")


def _mark(mark: float | tuple[float, str]) -> Element:
    """A tick at its share of the rail, with its name centred under it."""
    at, name = mark if isinstance(mark, tuple) else (mark, None)
    return box(box(classes="tick" if name else "tick minor"), text(name, classes="eyebrow") if name else None,
               left=f"{_share(at) * 100}%", classes="mark")


def _share(value: float) -> float:
    """A share of a whole, read as the nearer end where it is beyond either."""
    return min(1.0, max(0.0, value))


def _filled(paint: Any) -> dict[str, Any]:
    """A background to state, or nothing where the stylesheet's is wanted."""
    return {} if paint is None else {"background": paint}


@lru_cache(maxsize=256)
def _band(start: float, end: float, inner_radius: float):
    """The part of a ring between two angles, as the shape of a box whose middle is the ring's."""
    return shapes.contain(shapes.sector(start=start, end=end, inner_radius=inner_radius), view_box=(-1, -1, 2, 2))
