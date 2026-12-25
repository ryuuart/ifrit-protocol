"""The pieces a sheet of specimens is framed by: a stage, its columns, sections and figures, a well, a panel, a title card.

A piece is a function from what it says to an element, and states no
colour, size or distance: it carries a class, and the kit's stylesheet holds
the rules for those classes. A sketch's ``draw`` returns ::

    kit.stage(
        kit.section("One outline, two corners", kit.comparison(
            kit.figure(kit.well(square, height=160), label="Plain", code="corner_radius=0"),
            kit.figure(kit.well(rounded, height=160), label="Rounded", code="corner_radius=22"),
        ), code="shapes.rectangle(…)"),
        title="Corner shapes", stylesheet=kit.STYLESHEET,
    )

and so does a sketch that is a function, whose body runs once: whatever a
piece says may be a signal or a computed, and is followed.

A piece's class is its own name, and each line it sets carries the name
of the keyword that gave it: ``.stage`` with ``.title``, ``.subtitle`` and
``.footer``; ``.section`` with ``.heading``, ``.note`` and ``.code``;
``.figure`` with ``.index``, ``.label``, ``.code`` and ``.caption``;
``.panel`` with ``.eyebrow``, ``.title`` and ``.note``; ``.title_card`` with
those and ``.notes``; ``.comparison``; ``.columns``; ``.well``. What has no
such name is ``.header``, the title of a stage with its subtitle;
``.content``, what a stage holds; ``.column``, one part of the columns;
``.head``, the line a section or a figure is headed by; ``.titles``, the
lines of a panel or a title card, and ``.titled``, a panel's title with its
note. A section, a heading or a title in the lesser register is
``.minor`` beside its own class, a title of many words is ``.title.long``,
a well that is a dark field is ``.well.dark``, the code at the far edge of a
section is ``.code.far``, and whatever a rule is drawn
along is ``.ruled``. A rule after the kit's restyles a piece everywhere,
and a keyword on one call restyles that one::

    kit.stage(content, stylesheet=[kit.STYLESHEET, rule(".well", background="#ffffff"), rule(".content", gap=40)])
    kit.well(square, height=160, padding=20)
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, Unpack

from sigil.elements import Element, box, canvas, row, text
from sigil.elements.keywords import PieceKeywords
from sigil.signals import Readable, computed
from .look import SHORT_TITLE

__all__ = ["columns", "comparison", "figure", "followed", "line", "panel", "piece", "section", "stage", "title_card", "well"]

# How content stands in a well, as the settings of a box whose children stack downward.
_PLACES = {"start": "flex-start", "center": "center", "end": "flex-end", "stretch": "stretch"}


def stage(*content: Any, title: Any = None, subtitle: Any = None, footer: Any = None, ruled: bool = True,
          **declared: Unpack[PieceKeywords]) -> Element:
    """The whole surface: a title with its subtitle beside it, over content that takes the room left, a footer under.

    ``ruled`` draws a heavy rule under the title and a hairline over the
    footer. Content that opens with a section has the section's own rule
    there, and no other is drawn. A subtitle that finds no room beside the
    title stands under it.
    """
    headed = _present(title) or _present(subtitle)
    return piece("stage", (
        box(line(_register("title", title), title), line("subtitle", subtitle),
            classes=_ruled("header", ruled and not _opens_with_a_section(content))) if headed else None,
        box(*content, classes="content"),
        line(_ruled("footer", ruled), footer),
    ), declared)


def columns(*parts: Any, spans: Sequence[int] | None = None, **declared: Unpack[PieceKeywords]) -> Element:
    """Parts side by side on the sheet's twelve columns, each as many of them wide as ``spans`` says.

    Unsaid, the parts share the twelve evenly. What comes to more than
    twelve goes on in a further row::

        kit.columns(picture, readings, spans=(8, 4))
    """
    if spans is None:
        if not parts or 12 % len(parts):
            raise ValueError(f"twelve columns are not shared evenly by {len(parts)} parts: say how many each takes, as 'spans'")
        spans = (12 // len(parts),) * len(parts)
    if len(spans) != len(parts) or any(isinstance(span, bool) or span not in range(1, 13) for span in spans):
        raise ValueError(f"'spans' is a number of columns from 1 to 12 for each of the {len(parts)} parts, not {spans!r}")
    return piece("columns", tuple(box(part, classes="column", grid_column=f"span {span}")
                                  for part, span in zip(parts, spans)), declared)


def section(heading: Any, *content: Any, note: Any = None, code: Any = None, minor: bool = False,
            **declared: Unpack[PieceKeywords]) -> Element:
    """Content under a rule and a heading, with a note beside the heading and what made it at the far edge.

    ``note`` is a sentence of what is shown and ``code`` the words of code
    that made it; each goes to a line of its own where there is no room
    beside. ``minor`` is the lesser register, with a thin rule, for a part
    of a section or of a well.
    """
    register = " minor" if minor else ""
    return piece(f"section{register}", (
        box(line(f"heading{register}", heading), line("note", note), line("code far", code), classes="head"),
        content,
    ), declared)


def comparison(*figures: Any, **declared: Unpack[PieceKeywords]) -> Element:
    """Figures side by side in columns of one width."""
    return piece("comparison", figures, declared)


def figure(*content: Any, index: Any = None, label: Any = None, code: Any = None, caption: Any = None,
           **declared: Unpack[PieceKeywords]) -> Element:
    """Content with its name and the setting that made it over it, and a caption under.

    ``index`` is a number or a letter the figure is spoken of by, set light
    on ink before its name.
    """
    named = line("label", label)
    if _present(index):
        named = box(line("index", index), named, classes="head")
    return piece("figure", (named, line("code", code), content, line("caption", caption)), declared)


def well(*content: Any, place: str | None = None, dark: bool = False, **declared: Unpack[PieceKeywords]) -> Element:
    """A flat field a specimen is shown on: a function of a graphics draws over all of it, an element stands in it.

    ``place`` says where elements stand: ``"start"``, ``"center"``,
    ``"end"`` or ``"stretch"``, one word for both directions or two, down
    and then across, as CSS ``place-items`` reads them. Unsaid, it is the
    stylesheet's to say. ``dark`` makes it a dark field, for what gives off
    light: a word and a piece in it is then set light on dark, in the
    colours of :data:`sigil.kit.DARK`.
    """
    if place is not None:
        declared = {**_placed(place), **declared}
    return piece("well dark" if dark else "well", tuple(
        canvas(each, flex_grow=1, align_self="stretch") if callable(each) and not isinstance(each, Readable) else each
        for each in content), declared)


def panel(*content: Any, eyebrow: Any = None, title: Any = None, note: Any = None, ruled: bool = False,
          **declared: Unpack[PieceKeywords]) -> Element:
    """A flat field with lines of its own: a small one over a title, a note at the title's far edge, and content under.

    ``ruled`` draws a hairline between those lines and the content.
    """
    named, noted = line("title minor", title), line("note", note)
    beside = row(named, box(noted), classes="titled") if named and noted else (named, noted)
    return piece("panel", (
        box(line("eyebrow", eyebrow), beside, classes=_ruled("titles", ruled), flex_grow=0)
        if any(map(_present, (eyebrow, title, note))) else None,
        content,
    ), declared)


def title_card(title: Any, *, eyebrow: Any = None, subtitle: Any = None, notes: Iterable[Any] = (), ruled: bool = False,
               **declared: Unpack[PieceKeywords]) -> Element:
    """A title between a small line over it and a subtitle under, with notes ranged at the far edge, foot to foot.

    ``ruled`` draws a hairline under the title's lines.
    """
    beside = tuple(notes)
    return piece("title_card", (
        box(line("eyebrow", eyebrow), line("title minor", title), line("caption", subtitle), classes=_ruled("titles", ruled)),
        box(*beside, classes="notes") if beside else None,
    ), {"flex_direction": "row", **declared})


# What every piece is made with.


def line(classes: str, words: Any) -> Element | None:
    """A line of text carrying the classes it is styled by, or nothing where there are no words."""
    return text(words, classes=classes) if _present(words) else None


def piece(name: str, children: tuple, declared: PieceKeywords | dict[str, Any]) -> Element:
    """A box carrying a piece's class beside whatever classes the call gave it."""
    given = declared.pop("classes", None)
    if given is None or isinstance(given, str):
        classes = name if given is None else f"{name} {given}"
    else:
        classes = [*name.split(), *((given,) if isinstance(given, (Mapping, Readable)) else given)]
    return box(*children, classes=classes, **declared)


def followed(answer: Callable[..., Any], *values: Any) -> Any:
    """What ``answer`` comes to for some values, or a computed of it where one of them is a signal or a computed."""
    if not any(isinstance(value, Readable) for value in values):
        return answer(*values)
    return computed(lambda: answer(*(value() if isinstance(value, Readable) else value for value in values)))


def _present(words: Any) -> bool:
    """Whether there is anything to say. What follows a signal is there, whatever it says now."""
    return isinstance(words, Readable) or (words is not None and words != "")


def _register(name: str, words: Any) -> str:
    """A title's class, with the one that sets it smaller where it has many words."""
    return f"{name} long" if isinstance(words, str) and len(words) > SHORT_TITLE else name


def _ruled(name: str, ruled: bool) -> str:
    """A class name, with the one a rule is drawn by where there is to be one."""
    return f"{name} ruled" if ruled else name


def _opens_with_a_section(content: Any) -> bool:
    """Whether what stands at the top left of some content is a section, whose rule is there already."""
    while content:
        first = content[0]
        if not isinstance(first, Element):
            return False
        if not isinstance(first.classes, Readable) and "section" in first.classes:
            return True
        content = first.children
    return False


def _placed(place: str) -> dict[str, str]:
    """The settings that stand a well's content where ``place`` says."""
    words = place.split() if isinstance(place, str) else ()
    if not 1 <= len(words) <= 2 or any(word not in _PLACES for word in words):
        raise ValueError(f"'place' is one or two of {', '.join(_PLACES)}, down and then across, not {place!r}")
    down, across = words[0], words[-1]
    if down == "stretch":
        # A row of a grid takes the height there is, where what stacks downward is only as tall as it is.
        return {"display": "grid", "align_items": "stretch", "justify_content": "stretch",
                "justify_items": _PLACES[across]}
    return {"justify_content": _PLACES["start" if down == "stretch" else down], "align_items": _PLACES[across]}
