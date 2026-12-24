"""The pieces a sheet of specimens is framed by: a stage, its sections and figures, a well, a panel, a title card.

A piece is a function from what it says to an element, and states no
colour, size or distance: it carries a class, and the kit's stylesheet holds
the rules for those classes. A sketch's ``draw`` returns ::

    kit.stage(
        kit.section("One outline, two corners", kit.comparison(
            kit.figure(kit.well(square, height=160), label="Plain", code="corner_radius=0"),
            kit.figure(kit.well(rounded, height=160), label="Rounded", code="corner_radius=22"),
        )),
        title="Corner shapes", stylesheet=kit.STYLESHEET,
    )

A piece's class is its own name, and each line it sets carries the name
of the keyword that gave it: ``.stage`` with ``.title``, ``.subtitle`` and
``.footer``; ``.section`` with ``.heading`` and ``.note``; ``.figure`` with
``.label``, ``.code`` and ``.caption``; ``.panel`` with ``.eyebrow``,
``.title`` and ``.note``; ``.title_card`` with those and ``.notes``;
``.comparison``; ``.well``. What has no such name is ``.header``, the
title of a stage with its subtitle; ``.content``, what a stage holds;
``.hairline``, the line that follows a heading; ``.titles``, the lines of a
panel or a title card, and ``.titled``, a panel's title with its note. A
heading in the lesser register is ``.heading.minor``, and whatever a
hairline is ruled along is ``.ruled`` beside its own class. A rule after the
kit's restyles a piece everywhere, and a keyword on one call restyles that
one::

    kit.stage(content, stylesheet=[kit.STYLESHEET, rule(".well", border_radius=0), rule(".hairline", display="none")])
    kit.well(square, height=160, padding=20)
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Unpack

from sigil.elements import Element, box, canvas, row, text
from sigil.elements.keywords import PieceKeywords
from sigil.signals import Readable

__all__ = ["comparison", "figure", "line", "panel", "piece", "section", "stage", "title_card", "well"]

# How content stands in a well, as the settings of a box whose children stack downward.
_PLACES = {"start": "flex-start", "center": "center", "end": "flex-end", "stretch": "stretch"}


def stage(*content: Any, title: str | None = None, subtitle: str | None = None, footer: str | None = None,
          ruled: bool = False, **declared: Unpack[PieceKeywords]) -> Element:
    """The whole surface: a title and subtitle over content that takes the room left, a footer under.

    ``ruled`` draws a hairline under the title and over the footer.
    """
    return piece("stage", (
        box(line("title", title), line("subtitle", subtitle), classes=_ruled("header", ruled))
        if title or subtitle else None,
        box(*content, classes="content"),
        line(_ruled("footer", ruled), footer),
    ), declared)


def section(heading: str, *content: Any, note: str | None = None, minor: bool = False,
            **declared: Unpack[PieceKeywords]) -> Element:
    """Content under a heading, a hairline running on from the heading and a note under it, before the content.

    ``minor`` sets the heading in the lesser register, for a section
    inside a well or a panel.
    """
    return piece("section", (
        box(row(line("heading minor" if minor else "heading", heading), box(classes="hairline")), line("note", note)),
        content,
    ), declared)


def comparison(*figures: Any, **declared: Unpack[PieceKeywords]) -> Element:
    """Figures side by side in columns of one width."""
    return piece("comparison", figures, declared)


def figure(*content: Any, label: str | None = None, code: str | None = None, caption: str | None = None,
           **declared: Unpack[PieceKeywords]) -> Element:
    """Content with its name and the setting that made it over it, and a caption under."""
    return piece("figure", (
        line("label", label), line("code", code), content, line("caption", caption),
    ), declared)


def well(*content: Any, place: str | None = None, **declared: Unpack[PieceKeywords]) -> Element:
    """A ground a specimen is shown on: a function of a graphics draws over all of it, an element stands in it.

    ``place`` says where elements stand: ``"start"``, ``"center"``,
    ``"end"`` or ``"stretch"``, one word for both directions or two, down
    and then across, as CSS ``place-items`` reads them. Unsaid, it is the
    stylesheet's to say.
    """
    if place is not None:
        declared = {**_placed(place), **declared}
    return piece("well", tuple(
        canvas(each, flex_grow=1, align_self="stretch") if callable(each) else each for each in content
    ), declared)


def panel(*content: Any, eyebrow: str | None = None, title: str | None = None, note: str | None = None,
          ruled: bool = False, **declared: Unpack[PieceKeywords]) -> Element:
    """A bordered region: a small line over a title, a note at the title's far edge, and content under them.

    ``ruled`` draws a hairline between those lines and the content.
    """
    beside = row(line("title", title), line("note", note), classes="titled") if title and note else (
        line("title", title), line("note", note))
    return piece("panel", (
        box(line("eyebrow", eyebrow), beside, classes=_ruled("titles", ruled), flex_grow=0)
        if eyebrow or title or note else None,
        content,
    ), declared)


def title_card(title: str, *, eyebrow: str | None = None, subtitle: str | None = None, notes: Iterable[Any] = (),
               ruled: bool = False, **declared: Unpack[PieceKeywords]) -> Element:
    """A title between a small line over it and a subtitle under, with notes ranged at the far edge, foot to foot.

    ``ruled`` draws a hairline under the title's lines.
    """
    beside = tuple(notes)
    return piece("title_card", (
        box(line("eyebrow", eyebrow), line("title", title), line("subtitle", subtitle),
            classes=_ruled("titles", ruled)),
        box(*beside, classes="notes") if beside else None,
    ), {"flex_direction": "row", **declared})


# What every piece is made with.


def line(classes: str, words: str | None) -> Element | None:
    """A line of text carrying the classes it is styled by, or nothing where there are no words."""
    return text(words, classes=classes) if words else None


def piece(name: str, children: tuple, declared: PieceKeywords | dict[str, Any]) -> Element:
    """A box carrying a piece's class beside whatever classes the call gave it."""
    given = declared.pop("classes", None)
    if given is None or isinstance(given, str):
        classes = name if given is None else f"{name} {given}"
    else:
        classes = [*name.split(), *((given,) if isinstance(given, (Mapping, Readable)) else given)]
    return box(*children, classes=classes, **declared)


def _ruled(name: str, ruled: bool) -> str:
    """A class name, with the one a hairline is drawn by where there is to be one."""
    return f"{name} ruled" if ruled else name


def _placed(place: str) -> dict[str, str]:
    """The settings that stand a well's content where ``place`` says."""
    words = place.split() if isinstance(place, str) else ()
    if not 1 <= len(words) <= 2 or any(word not in _PLACES for word in words):
        raise ValueError(f"'place' is one or two of {', '.join(_PLACES)}, down and then across, not {place!r}")
    down, across = words[0], words[-1]
    # Content that stacks downward is as tall as it is, so stretched down it stands at the top.
    return {"justify_content": _PLACES["start" if down == "stretch" else down], "align_items": _PLACES[across]}
