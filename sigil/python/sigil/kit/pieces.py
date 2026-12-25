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
``.footer``; ``.section`` with ``.index``, ``.heading``, ``.note`` and ``.code``;
``.figure`` with ``.index``, ``.label``, ``.code`` and ``.caption``;
``.panel`` with ``.eyebrow``, ``.title`` and ``.note``; ``.title_card`` with
those and ``.notes``; ``.comparison``; ``.columns``; ``.well``. What has no
such name is ``.header``, the title of a stage with its subtitle, which stand in
its ``.title_row``;
``.content``, what a stage holds; ``.column``, one part of the columns;
``.head``, the line a section or a figure is headed by; ``.titles``, the
lines of a panel or a title card, and ``.titled``, a panel's title with its
note. A section, a heading or a title in the lesser register is
``.minor`` beside its own class, a title of many words is ``.title.long``
or ``.title.longer``, a well that is a dark field is ``.well.dark``, the code at the far edge of a
section is ``.code.far`` and that under a field ``.code.under``, and whatever
a rule is drawn along is ``.ruled``. A rule after the kit's restyles a piece everywhere,
and a keyword on one call restyles that one::

    kit.stage(content, stylesheet=[kit.STYLESHEET, rule(".well", background="#ffffff"), rule(".content", gap=40)])
    kit.well(square, height=160, padding=20)
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from typing import Any, Unpack

from sigil.elements import Element, box, canvas, row, text
from sigil.elements.keywords import PieceKeywords, Words
from sigil.signals import Readable, computed
from .look import title_classes

__all__ = ["classed", "columns", "comparison", "figure", "followed", "line", "panel", "piece", "present", "section", "stage", "title_card", "well"]

# How content stands in a well, as the settings of a box whose children stack downward.
_PLACES = {"start": "flex-start", "center": "center", "end": "flex-end", "stretch": "stretch"}


def stage(*content: Any, title: Words = None, subtitle: Words = None, footer: Words = None, ruled: bool = True,
          **declared: Unpack[PieceKeywords]) -> Element:
    """The whole surface: a title with its subtitle beside it, over content that takes the room left, a footer under.

    ``ruled`` draws a heavy rule under the title and a hairline over the
    footer. Content that opens with a section has the section's own rule
    there, and no other is drawn. The title stands on the first eight of the
    sheet's twelve columns and the subtitle on the last four; one that finds
    no room beside the title stands under it. A title is set smaller where
    it has more than 26 letters, and again where it has more than 34.
    """
    held = box(*content, classes="content")
    headed = present(title) or present(subtitle)
    return piece("stage", (
        box(box(_titled(title), line("subtitle", subtitle), classes="title_row"),
            classes=["header", {"ruled": _parted_by_a_rule(held.children) if ruled else False}],
            display=_while_said(title, subtitle)) if headed else None,
        held,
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


def section(heading: Words, *content: Any, index: Words = None, note: Words = None, code: Words = None, minor: bool = False,
            **declared: Unpack[PieceKeywords]) -> Element:
    """Content under a rule and a heading, with a note beside the heading and what made it at the far edge.

    ``index`` is a number or a letter the section is spoken of by, set light
    on ink before its heading. ``note`` is a sentence of what is shown and
    ``code`` the words of code that made it; each goes to a line of its own where there is no room
    beside. ``minor`` is the lesser register, with a thin rule, for a part
    of a section or of a well.
    """
    register = " minor" if minor else ""
    return piece(f"section{register}", (
        box(line("index", index), line(f"heading{register}", heading), line("note", note), line("code far", code), classes="head"),
        content,
    ), declared)


def comparison(*figures: Any, columns: int | None = None, **declared: Unpack[PieceKeywords]) -> Element:
    """Figures side by side in columns of one width, all in one row, or so many ``columns`` to a row.

    Fields that stand under a name of one line each start at one height,
    since what is said of them stands under them.
    """
    if columns is not None:
        if isinstance(columns, bool) or not isinstance(columns, int) or columns < 1:
            raise ValueError(f"'columns' is how many figures stand in a row, 1 or more, not {columns!r}")
        # A column gives no more to a figure that asks for more.
        declared = {"grid_auto_flow": "row", "grid_template_columns": f"repeat({columns}, minmax(0px, 1fr))", **declared}
    return piece("comparison", figures, declared)


def figure(*content: Any, index: Words = None, label: Words = None, code: Words = None, caption: Words = None,
           **declared: Unpack[PieceKeywords]) -> Element:
    """Content with its name over it, the setting that made it, and a caption under.

    ``index`` is a number or a letter the figure is spoken of by, set light
    on ink before its name. ``code`` stands under a well or a picture, so
    that the wells of a comparison start at one height however long the
    settings are, and over content of any other sort, which it introduces.
    """
    named = line("label", label)
    if present(index):
        named = box(line("index", index), named, classes="head", display=_while_said(index, label))
    pictured = _is_a_picture(content)
    said = line("code under" if pictured else "code", code)
    return piece("figure", (named, *((content, said) if pictured else (said, content)), line("caption", caption)), declared)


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


def panel(*content: Any, eyebrow: Words = None, title: Words = None, note: Words = None, ruled: bool = False,
          **declared: Unpack[PieceKeywords]) -> Element:
    """A flat field with lines of its own: a small one over a title, a note at the title's far edge, and content under.

    ``ruled`` draws a hairline between those lines and the content.
    """
    named, noted = line("title minor", title), line("note", note)
    beside = row(named, box(noted), classes="titled") if named and noted else (named, noted)
    return piece("panel", (
        box(line("eyebrow", eyebrow), beside, classes=_ruled("titles", ruled), flex_grow=0,
            display=_while_said(eyebrow, title, note))
        if any(map(present, (eyebrow, title, note))) else None,
        content,
    ), declared)


def title_card(title: Words, *, eyebrow: Words = None, subtitle: Words = None, notes: Iterable[Any] = (), ruled: bool = False,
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


def line(classes: Any, words: Words) -> Element | None:
    """A line of text carrying the classes it is styled by, or nothing where there are no words.

    A line that follows a signal takes no room while that has none.
    """
    if not isinstance(words, Readable):
        return text(words, classes=classes) if present(words) else None
    return text(words, classes=classes, display=_while_said(words))


def _while_said(*words: Any) -> Any:
    """The ``display`` of what holds some lines: its own while any of them says something, and none while none does."""
    return followed(lambda *words: None if any(map(present, words)) else "none", *words)


def piece(name: str, children: tuple, declared: PieceKeywords | dict[str, Any]) -> Element:
    """A box carrying a piece's class beside whatever classes the call gave it."""
    return box(*children, classes=classed(name, declared.pop("classes", None)), **declared)


def classed(name: str, given: Any) -> Any:
    """A piece's class beside whatever classes a call gave: names, a list of them, a mapping, or a signal of any."""
    if given is None or isinstance(given, str):
        return name if given is None else f"{name} {given}"
    return [*name.split(), *((given,) if isinstance(given, (Mapping, Readable)) else given)]


def followed(answer: Callable[..., Any], *values: Any) -> Any:
    """What ``answer`` comes to for some values, or a computed of it where one of them is a signal or a computed."""
    if not any(isinstance(value, Readable) for value in values):
        return answer(*values)
    return computed(lambda: answer(*(value() if isinstance(value, Readable) else value for value in values)))


def present(words: Any) -> bool:
    """Whether there is anything to say. What follows a signal may have, whatever it says now."""
    return isinstance(words, Readable) or (words is not None and words != "")


def _titled(words: Words) -> Element | None:
    """A stage's title, with the class that sets it smaller where it has many words, now or later."""
    return line(followed(title_classes, words), words)


def _ruled(name: str, ruled: bool) -> str:
    """A class name, with the one a rule is drawn by where there is to be one."""
    return f"{name} ruled" if ruled else name


def _parted_by_a_rule(content: Any) -> bool | Readable[bool]:
    """Whether a rule is wanted over some content: not where what stands at its top left is a section, which has its own.

    What comes and goes is asked again whenever it does.
    """
    try:
        return not _opens_with_a_section(content, _still)
    except _Followed:
        return computed(lambda: _is_parted_now(content))


def _is_parted_now(content: Any) -> bool:
    """Whether a rule is wanted at this moment. Content that fails has none of its own, and raises where it is shown.

    To raise here too would fail the header, which no boundary round that content covers.
    """
    try:
        return not _opens_with_a_section(content, _now)
    except Exception:
        return True


class _Followed(Exception):
    """Something was met whose value is a signal's or a computed's."""


def _still(value: Any) -> Any:
    if isinstance(value, Readable):
        raise _Followed
    return value


def _now(value: Any) -> Any:
    while isinstance(value, Readable):
        value = value()
    return value


def _opens_with_a_section(content: Any, read: Callable[[Any], Any]) -> bool:
    """Whether the first element in some content, or the first in that, is a section."""
    first = next(_each(content, read), None)
    while isinstance(first, Element):
        if "section" in read(first.classes):
            return True
        first = next(_each(first.children, read), None)
    return False


def _each(content: Any, read: Callable[[Any], Any]) -> Iterator[Any]:
    """What is there of some content, in order and out of the lists it comes in."""
    content = read(content)
    if isinstance(content, (list, tuple)):
        for part in content:
            yield from _each(part, read)
    elif content is not None and content is not False:
        yield content


def _is_a_picture(content: Any) -> bool:
    """Whether some content is one field or one picture and nothing else."""
    content = [*_each(content, lambda value: value)]
    if len(content) != 1 or not isinstance(content[0], Element):
        return False
    classes = content[0].classes
    return content[0].kind.name in ("image", "canvas") or (not isinstance(classes, Readable) and "well" in classes)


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
    return {"justify_content": _PLACES[down], "align_items": _PLACES[across]}
