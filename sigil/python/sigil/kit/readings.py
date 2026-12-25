"""The pieces that show values: a list, a meter, a gauge, a scrollbar, a timeline, a legend and a console.

Each takes what it shows as its first argument, a share of a whole being a
number from 0 to 1, and reads its looks from the stylesheet by class. A
value may be a signal or a computed, and the piece then follows it. A
measured value is ``.output`` wherever it stands, in a line that is
``.reading``. A ``.meter`` and a ``.gauge`` are a ``.track`` and the
``.bar`` over it, each an ``.arc`` in a gauge; a meter of several shares is
``.parts``, each ``.bar`` a ``.part``, the ``.second`` and the ``.third``
after the first, and the ``.rest`` of the whole; a ``.scrollbar`` holds its ``.thumb``; a ``.timeline`` is a ``.rail`` over ``.marks``, each
``.mark`` a ``.tick`` and an ``.eyebrow``, the ``.first`` and the ``.last`` at the ends of the rail, with ``.now``
where it stands at; a ``.legend`` is a list of
``.entry``, each a ``.swatch``, a ``.label`` and a ``.caption``; and a line
of a ``.console`` carries the name of its level.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import lru_cache
from typing import Any, Unpack

from sigil import shapes
from sigil.elements import Element, box, row, rule, text
from sigil.elements.keywords import PieceKeywords, Words
from sigil.signals import Readable, computed, each
from sigil._angle import read as read_angle
from .numbers import numbered, signed
from .pieces import followed, line, piece, present

__all__ = ["console", "gauge", "legend", "meter", "output", "scrollbar", "timeline"]


def output(readings: Mapping[str, Any], **declared: Unpack[PieceKeywords]) -> Element:
    """Measured values in a list, each name at the left edge and its value at the right."""
    return piece("readings", tuple(_reading(name, value) for name, value in readings.items()), declared)


def meter(share: float | Readable[float] | Sequence[float | Readable[float]], label: Words = None, reading: Words = None, *,
          bar: Any = None, track: bool = True, **declared: Unpack[PieceKeywords]) -> Element:
    """A bar as long as a share of its track, with a name over its left end and a reading over its right.

    Several shares are the parts of one bar, laid end to end, the first in
    the accent and those after it in ink and a grey. ``bar`` is what the bar
    is filled with, where it is not the stylesheet's, and a list of that for
    each part of several. The track is a whole that could be filled: a bar
    that is only longer or shorter than another has none, ``track=False``::

        kit.meter(0.72, "Load", "72%")
        kit.meter((0.52, 0.21))
        kit.meter((points / largest, faces / largest), bar=(INK, GREY), track=False)
    """
    said = _reading(label, reading) if label is not None or reading is not None else None
    if isinstance(share, (tuple, list)):
        return piece("meter", (said, _parts(share, bar, track)), declared)
    # A bar keeps its size and is slid in from the left, so a share that
    # changes moves it by less than a unit and lays nothing out again.
    return piece("meter", (said, box(box(translate_x=followed(_slid, share), classes="bar", **_filled(bar)), classes="track",
                                     **({} if track else {"background": "transparent"}))), declared)


def _parts(shares: Sequence[Any], bar: Any, track: bool) -> Element:
    """A bar in parts, each as much of it as its share and none past its end, over what they leave of the track."""
    fills = bar if isinstance(bar, (tuple, list)) else (bar,) * len(shares)
    if len(fills) != len(shares):
        raise ValueError(f"'bar' is a fill for each of the {len(shares)} shares, not {bar!r}")

    def held(*before: float) -> float:
        """What is left of the bar for the last of some shares."""
        *before, share = map(_share, before)
        return min(share, max(0.0, 1.0 - sum(before)))

    def part(length: Any, classes: str, **filled: Any) -> Element:
        # What has no length has no room beside it either.
        return box(classes=classes, flex_grow=length, display=followed(lambda length: "none" if length <= 0 else None, length), **filled)

    left = followed(lambda *shares: max(0.0, 1.0 - sum(map(_share, shares))), *shares)
    return box((part(followed(held, *shares[:place + 1]), ("bar part", "bar part second", "bar part third")[place % 3], **_filled(fill))
                for place, fill in enumerate(fills)), part(left, "part rest", **({} if track else {"background": "transparent"})),
               classes="track parts")


def gauge(share: float | Readable[float], reading: Words = None, *, start: float | str = "-225deg", end: float | str = "45deg",
          inner_radius: float = 5 / 6, bar: Any = None, **declared: Unpack[PieceKeywords]) -> Element:
    """A dial: an arc as far round its track as a share of it, with a reading in the middle.

    The track runs from the angle ``start`` to ``end``, clockwise from the
    right where ``end`` is the greater, and ``inner_radius`` is the ring's
    hole as a share of its radius. ``bar`` is what the arc is filled with,
    where it is not the stylesheet's.
    """
    start, end = read_angle("start", start), read_angle("end", end)

    def reached(share: float):
        return _band(start, start + (end - start) * _share(share), inner_radius)

    return piece("gauge", (
        box(classes="track arc", border_shape=_band(start, end, inner_radius)),
        box(classes="bar arc", border_shape=followed(reached, share), **_filled(bar)),
        text(signed(reading), classes="output") if reading is not None else None,
    ), declared)


def scrollbar(*, view: float, content: float, at: float | Readable[float] = 0.0, orientation: str = "vertical",
              **declared: Unpack[PieceKeywords]) -> Element:
    """A thumb as long as the share of the ``content`` that the ``view`` shows, ``at`` a share of its way along.

    ``view`` and ``content`` are one measure, whatever it is: units, lines
    or items. ``orientation`` is ``"vertical"`` or ``"horizontal"``.
    """
    if orientation not in ("vertical", "horizontal"):
        raise ValueError(f"'orientation' is 'vertical' or 'horizontal', not {orientation!r}")
    along = "horizontal" if orientation == "horizontal" else ""
    shown = _share(view / content) if content > 0 else 1.0
    # The room before and after the thumb is shared out by how far along it
    # is, so a thumb held to its least length still ends where the track does.
    return piece(f"scrollbar {along}".strip(), (
        box(flex_grow=followed(_share, at), flex_basis=0),
        box(flex_basis=f"{shown * 100}%", classes=f"thumb {along}"),
        box(flex_grow=followed(lambda at: 1 - _share(at), at), flex_basis=0),
    ), {**({"flex_direction": "row"} if along else {}), **declared})


def timeline(marks: Iterable[float | tuple[float, str]], *, at: float | Readable[float] | None = None,
             **declared: Unpack[PieceKeywords]) -> Element:
    """A rail with ticks under it, each at a share of the rail's length and over the middle of its name.

    The name at either end of the rail is ranged to that end, so that none
    stands out of the column.

    A mark is ``(share, name)``, or a share alone for a lesser tick with no
    name. ``at`` is the share where it stands now, marked across the rail. A
    ruler is one too, its marks the shares its numbers stand at::

        kit.timeline([(unit / 4, f"{unit}") for unit in range(5)], at=size / 4)
    """
    return piece("timeline", (
        box(classes="rail"), box((_mark(mark) for mark in marks), classes="marks"),
        box(classes="now", left=followed(_along, at)) if at is not None else None,
    ), declared)


def legend(entries: Iterable[tuple] | Readable[Iterable[tuple]], **declared: Unpack[PieceKeywords]) -> Element:
    """What each colour stands for: a list of ``(colour, name)`` or ``(colour, name, note)``.

    In the place of a colour an entry may give whatever a box is filled
    with, or an element, which is shown as it is. ``flex_direction="row"``
    runs the entries across. A signal or a computed of the entries is
    followed as they come and go.
    """
    def entry(given: tuple) -> Element:
        color, *said = given
        return row(color if isinstance(color, Element) else box(classes="swatch", background=color),
                   *(text(words, classes=name) for name, words in zip(("label", "caption"), said)), classes="entry")

    return piece("legend", (_each(entries, entry),), declared)


def console(rows: Iterable[Words | tuple[Words, Any]] | Readable[Iterable[Any]], *, visible: int | None = None,
            levels: Mapping[str, Any] | None = None, **declared: Unpack[PieceKeywords]) -> Element:
    """Lines in one voice, the last ``visible`` of those given, each in the colour of its level.

    A row is its text, or ``(text, level)`` with the level a name. The
    stylesheet colours ``warn`` and ``fail``; ``levels`` gives colours to
    those or to names of the sketch's own. A signal or a computed of the
    rows is followed as it gains and loses them.
    """
    if visible is not None and visible < 0:
        raise ValueError(f"'visible' is a number of rows, not {visible!r}")

    def last(rows: Iterable[Any]) -> list[Any]:
        rows = list(rows)
        return rows if visible is None else rows[max(0, len(rows) - visible):]

    if levels:
        given = declared.pop("stylesheet", None)
        colors = [rule(f".{name}", color=color) for name, color in levels.items()]
        declared["stylesheet"] = colors if given is None else [*colors, given]
    return piece("console", (_each(followed(last, rows), lambda given: text(
        given[0], classes=given[1] or None) if isinstance(given, tuple) else text(given)),), declared)


def _each(items: Any, made: Callable[[Any], Element]) -> Any:
    """An element for each item there is, or for each there is at the time where they come and go."""
    if not isinstance(items, Readable):
        return [made(item) for item in items]
    return each(computed(lambda: numbered(items())), lambda item: made(item[0]))


def _reading(name: Any, value: Any) -> Element:
    """A name at the left edge and its measured value, where there is one, at the right."""
    return row(text(name if name is not None else ""), text(signed(value), classes="output") if value is not None else None,
               classes="reading")


def _mark(mark: float | tuple[float, str]) -> Element:
    """A tick at its share of the rail, with its name centred under it, or ranged to the end of the rail it stands at."""
    at, name = mark if isinstance(mark, tuple) else (mark, None)
    tick = followed(lambda name: "tick" if present(name) else "tick minor", name)
    return box(box(classes=tick), line("eyebrow", name), left=followed(_along, at),
               classes=["mark", {"first": followed(lambda at: at <= 0, at), "last": followed(lambda at: at >= 1, at)}])


def _share(value: float) -> float:
    """A share of a whole, read as the nearer end where it is beyond either."""
    return min(1.0, max(0.0, value))


def _along(share: float) -> str:
    """How far along what holds it a share stands."""
    return f"{_share(share) * 100}%"


def _slid(share: float) -> str:
    """How far a bar as long as its track is slid along it to reach a share of it."""
    return f"{(_share(share) - 1) * 100}%"


def _filled(paint: Any) -> dict[str, Any]:
    """A background to state, or nothing where the stylesheet's is wanted."""
    return {} if paint is None else {"background": paint}


@lru_cache(maxsize=256)
def _band(start: float, end: float, inner_radius: float):
    """The part of a ring between two angles, as the shape of a box whose middle is the ring's."""
    return shapes.contain(shapes.sector(start=start, end=end, inner_radius=inner_radius), view_box=(-1, -1, 2, 2))
