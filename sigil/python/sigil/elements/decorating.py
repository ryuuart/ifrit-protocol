"""The lines drawn with text, handed from the element that asks for them to the text in it.

As CSS has it, the lines an element asks for are drawn with all the text in
it and are not inherited: they stay in the colour of the element that asked
for them, an element in it that asks for lines draws its own over them, and
one that asks for none has them run on. So the type in force at an element
holds the lines of the nearest that asked for any under the names of the
declarations, and those of the elements round that one under
:data:`AROUND`, the outermost first.
"""

from __future__ import annotations

from sigil import color as colors
from sigil.text import _DECORATION
from .ink import CURRENT

__all__ = ["AROUND", "asked", "handed", "stretches"]

#: The name the lines of the elements round the nearest that asked for any are held under: a tuple of what each asked.
AROUND = "text_decorations_around"

_NAMES = _DECORATION.keys()


def asked(stated: dict) -> dict:
    """The type an element states with the lines it asks for said whole, or with nothing of them where it asks for none."""
    if _NAMES.isdisjoint(stated):
        return stated
    if stated.get("text_decoration_line", "none") == "none":
        return {name: value for name, value in stated.items() if name not in _NAMES}
    return {**_DECORATION, **stated}


def handed(inherited: dict, stated: dict) -> dict:
    """What an element is handed that keeps the lines it is in as they are asked for, whatever it states: its type to be laid over.

    ``inherited`` is the type in force round it and ``stated`` what
    :func:`asked` made of its own. The same ``inherited`` where that has no
    lines or the element states nothing they depend on.
    """
    if inherited.get("text_decoration_line", "none") == "none" or not ("color" in stated or "text_decoration_line" in stated):
        return inherited
    lines = [*inherited.get(AROUND, ()), {name: inherited[name] for name in _NAMES}]
    if "color" in stated and _plain(ink := inherited["color"]):
        lines = [{**each, "text_decoration_color": ink} if each["text_decoration_color"] == CURRENT else each
                 for each in lines]
    if "text_decoration_line" in stated:
        return {**inherited, AROUND: tuple(lines)}
    nearest = lines.pop()
    return {**inherited, **nearest, **({AROUND: tuple(lines)} if lines else {})}


def stretches(style: dict, length: int) -> tuple[dict, list[tuple[int, int, dict]]]:
    """A text's own style, and spans over all its ``length`` characters, that draw every line handed to it, the outermost first."""
    if AROUND not in style:
        return style, []
    style = dict(style)
    first, *others = *style.pop(AROUND), {name: style[name] for name in _NAMES}
    return {**style, **first}, [(0, length, each) for each in others]


def _plain(ink) -> bool:
    """Whether an element's ``color`` is a colour, which a line keeps, and not a paint, which is laid with the letters."""
    try:
        colors.rgba(ink)
    except (TypeError, ValueError):
        return False
    return True
