"""The pieces a sheet of specimens is made of, and the one sheet of rules that styles them.

A piece is a function from what it says to an element, and states no
colour, size or distance: it carries a class, and :func:`sheet` answers
the rules for those classes in a palette. ::

    tree = Tree(*self.context.size, sheet=kit.SHEET)
    tree.render(kit.stage(
        kit.section("One outline, two corners", kit.comparison(
            kit.figure(kit.well(square, height=160), label="Plain", code="corner_radius=0"),
            kit.figure(kit.well(rounded, height=160), label="Rounded", code="corner_radius=22"),
        )),
        title="Corner shapes",
    ))

A piece's class is its own name, and each line it sets carries the name
of the keyword that gave it: ``.stage`` with ``.title``, ``.subtitle`` and
``.footer``; ``.section`` with ``.heading`` and ``.note``; ``.figure`` with
``.label``, ``.code`` and ``.caption``; ``.comparison``; ``.well``; and
``.output``, a measured value. What has no such name is ``.header``, the
title with its subtitle; ``.content``, what a stage holds; ``.hairline``,
the line that follows a heading; ``.readings``, the list :func:`output`
answers, and ``.reading``, one line of it. A rule after the kit's restyles
a piece everywhere, and a keyword on one call restyles that one::

    Tree(*size, sheet=[kit.SHEET, rule(".well", border_radius=0), rule(".hairline", display="none")])
    kit.well(square, height=160, padding=20)
"""

from __future__ import annotations

from typing import Any, Mapping

from ..elements import Element, Sheet, box, canvas, row, rule, text
from .look import MONO, PALETTE, SANS, Palette, measures

__all__ = ["SHEET", "comparison", "figure", "output", "section", "sheet", "stage", "well"]


def sheet(palette: Palette = PALETTE, *, spacious: bool = True) -> Sheet:
    """The rules that style every piece in a palette, given to the tree or the element the pieces stand in."""
    title, lead, margin = measures(spacious)
    return Sheet(
        rule(":root", fill=palette.ground, ink=palette.ink, family=SANS, size=14, line_height=1.4),
        rule(".stage", width="100%", height="100%", padding=margin),
        rule(".header", margin_bottom=26, gap=8),
        rule(".title", size=title, weight=600, letter_spacing=-0.4, line_height=1.15),
        rule(".subtitle", size=lead, ink=palette.ash),
        rule(".content", flex_grow=1, flex_basis=0, min_height=0, gap=28),
        rule(".footer", margin_top=10, size=11, ink=palette.ash),
        rule(".section", gap=12),
        rule(".heading", size=18, weight=600),
        rule(".hairline", flex_grow=1, height=1, margin_left=10, align_self="center", fill=palette.rule),
        rule(".note", size=11, ink=palette.ash, max_width="36em", margin_top=4),
        rule(".comparison", display="grid", grid_auto_flow="column", grid_auto_columns="minmax(0px, 1fr)", gap=20,
             align_items="start"),
        rule(".figure", gap=8, min_width=0),
        rule(".label", size=11, letter_spacing=0.5),
        rule(".code", size=11, family=MONO, ink=palette.ash),
        rule(".caption", size=11, ink=palette.ash),
        rule(".well", fill=palette.cell, border_radius=10, overflow="hidden", gap=12, align_items="center",
             justify_content="center"),
        rule(".readings", gap=5),
        rule(".reading", gap=10, justify_content="space-between", align_items="center", size=11, ink=palette.ash),
        rule(".output", flex_shrink=0, family=MONO, ink=palette.figure, features="'tnum'"),
    )


#: The pieces' sheet at its roomier size, for a tree's ``sheet``.
SHEET = sheet()


def stage(*content: Any, title: str | None = None, subtitle: str | None = None, footer: str | None = None,
          **declared: Any) -> Element:
    """The whole surface: a title and subtitle over content that takes the room left, a footer under."""
    return _piece("stage", (
        box(_line("title", title), _line("subtitle", subtitle), classes="header") if title or subtitle else None,
        box(*content, classes="content"),
        _line("footer", footer),
    ), declared)


def section(heading: str, *content: Any, note: str | None = None, **declared: Any) -> Element:
    """Content under a heading, a hairline running on from the heading and a note under it, before the content."""
    return _piece("section", (
        box(row(_line("heading", heading), box(classes="hairline")), _line("note", note)),
        content,
    ), declared)


def comparison(*figures: Any, **declared: Any) -> Element:
    """Figures side by side in columns of one width."""
    return _piece("comparison", figures, declared)


def figure(*content: Any, label: str | None = None, code: str | None = None, caption: str | None = None,
           **declared: Any) -> Element:
    """Content with its name and the setting that made it over it, and a caption under."""
    return _piece("figure", (
        _line("label", label), _line("code", code), content, _line("caption", caption),
    ), declared)


def well(*content: Any, **declared: Any) -> Element:
    """A ground a specimen is shown on: elements stand at its centre, a function of a graphics draws over all of it."""
    return _piece("well", tuple(
        canvas(each, flex_grow=1, align_self="stretch") if callable(each) else each for each in content
    ), declared)


def output(readings: Mapping[str, Any], **declared: Any) -> Element:
    """Measured values in a list, each name at the left edge and its value at the right."""
    return _piece("readings", tuple(
        row(text(name), text(value, classes="output"), classes="reading") for name, value in readings.items()
    ), declared)


def _line(name: str, words: str | None) -> Element | None:
    """A line of text carrying the class it is styled by, or nothing where there are no words."""
    return text(words, classes=name) if words else None


def _piece(name: str, children: tuple, declared: dict[str, Any]) -> Element:
    """A box carrying a piece's class beside whatever classes the call gave it."""
    given = declared.pop("classes", None)
    classes = name if given is None else f"{name} {given}" if isinstance(given, str) else (name, *given)
    return box(*children, classes=classes, **declared)
