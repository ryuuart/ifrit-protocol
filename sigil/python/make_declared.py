"""Writes ``sigil/elements/_declared.py``: the keywords and the attributes of an element, from the table of declarations.

A type checker takes the keywords of a call from one kind of class and the
attributes of a thing and of what it has come to from others, and none can be
made of another, so all are written out from ``sigil/elements/declarations.py``. Run it from
anywhere after a change to that::

    python python/make_declared.py
"""

from __future__ import annotations

import ast
import builtins
import importlib
import pathlib
import sys
import types
import typing
from collections import abc

ELEMENTS = pathlib.Path(__file__).with_name("sigil") / "elements"
TABLE, WRITTEN = ELEMENTS / "declarations.py", ELEMENTS / "_declared.py"

HEAD = '''"""The declarations of an element as keywords and as attributes, for an editor and a type checker.

Written by python/make_declared.py from declarations.py: change that and run it.

A keyword is held to its name and offers the values it has words for, and
takes any value. The values of a dictionary that is spread into a call are
of one type together, which a checker holds against every name there is, so
a call given ``**dict(width=64, color="red")`` would be marked for each of
them. An attribute is held to its value too.
"""

from __future__ import annotations

import builtins
from typing import Any, Generic, TypedDict, TypeVar

from .declarations import (
{names}
)

__all__ = ["Attribute", "Attributes", "Computed", "ComputedAttributes", "Declarations", "ImageDeclarations",
           "RuleDeclarations", "SpanDeclarations", "TextDeclarations", "TypeDeclarations"]

Answer = TypeVar("Answer", covariant=True)
Given = TypeVar("Given", contravariant=True)


class Attribute(Generic[Answer, Given]):
    """An attribute read as one type and assigned another, since a signal may be assigned. It is only an annotation."""

    def __get__(self, thing: object, kind: type | None = None) -> Answer: ...

    def __set__(self, thing: object, value: Given) -> None: ...


class Computed(Generic[Answer]):
    """An attribute that is only read. It is only an annotation."""

    def __get__(self, style: object, kind: type | None = None) -> Answer: ...
'''

# Each class of keywords, with what it extends, the part of the table it adds and what it is.
KEYWORDS = (
    ("TypeDeclarations", "TypedDict", "OfType", "What the text of an element and a stretch of it may state."),
    ("SpanDeclarations", "TypeDeclarations", "OfSpans", "What a span may state."),
    ("Declarations", "TypeDeclarations", "OfElements", "What an element of any kind may state."),
    ("TextDeclarations", "Declarations", "OfTexts", "What a text may state."),
    ("ImageDeclarations", "Declarations", "OfImages", "What an image may state."),
    ("RuleDeclarations", "TextDeclarations, ImageDeclarations", None,
     "What a rule may state, whichever kind of element it matches."),
)


# What states other declarations, or what an element is for a moment, and so has come to nothing by itself.
_STATING = frozenset({"border", "border_top", "border_right", "border_bottom", "border_left", "flex", "outline", "transition",
                      "text_decoration", "text_emphasis", "white_space", "starting_style", "ending_style"})


def written() -> str:
    """The whole file as it should stand."""
    declarations = importlib.import_module("sigil.elements.declarations")
    table, used, attributes, computed = {}, set(), [], []
    for part in ast.parse(TABLE.read_text(encoding="utf-8")).body:
        if isinstance(part, ast.ClassDef) and part.name in declarations.__all__:
            hints = typing.get_type_hints(getattr(declarations, part.name))
            table[part.name] = stated = {}
            for each in part.body:
                if isinstance(each, ast.AnnAssign):
                    name, takes = each.target.id, ast.unparse(each.annotation)
                    stated[name] = takes
                    used |= {inside.id for inside in ast.walk(each.annotation) if isinstance(inside, ast.Name)}
                    if part.name == "OfSpans":
                        continue  # A span is a value, and has no attributes to assign.
                    attributes.append(f"    {name}: Attribute[{answered(hints[name])}, {takes}]\n")
                    if name not in _STATING:
                        computed.append(f"    {name}: Computed[{come_to(name, hints[name])}]\n")
    names = sorted(used - vars(builtins).keys())
    lines = [HEAD.replace("{names}", "\n".join(f"    {name}," for name in names))]
    for name, extends, adds, what in KEYWORDS:
        lines.append(f'\n\nclass {name}({extends}, total=False):\n    """{what}"""\n')
        if adds:
            lines += ["\n", *(f"    {each}: {takes} | object\n" for each, takes in table[adds].items())]
    lines.append('\n\nclass Attributes:\n    """Every declaration an element may state, by its name."""\n\n    __slots__ = ()\n\n')
    lines += sorted(attributes)
    lines.append('\n\nclass ComputedAttributes:\n    """What every declaration has come to, by its name."""\n\n    __slots__ = ()\n\n')
    return "".join([*lines, *sorted(computed)])


def answered(hint) -> str:
    """The type a declaration is read as.

    What was written is read back, which is mostly its simplest form. A
    union of all it may be would have every use of it checked for each, so
    it is the simplest one, a number before text, beside ``Any``. What takes
    a number or several values in a list is read as either.
    """
    found, waiting = set(), [hint]
    while waiting:
        each = waiting.pop()
        origin = typing.get_origin(each)
        if origin is typing.Union or origin is types.UnionType:
            waiting += typing.get_args(each)
        else:
            found.add(str if origin is typing.Literal else each if isinstance(each, type) else origin)
    if float in found or int in found:
        return "Any" if abc.Sequence in found or tuple in found else "builtins.float | Any"
    return "builtins.str | Any" if str in found else "Any"


def come_to(name: str, hint) -> str:
    """The type a declaration is answered as once it is worked out."""
    if name in ("width", "height") or name.startswith(("padding_", "border_")) and not name.endswith(
            ("_color", "_style", "_radius", "_shape", "border_width")):
        return "builtins.float"
    return "Any" if name.endswith("color") or name == "background" else answered(hint)


def stand_in() -> None:
    """Puts an empty module in the place of what is written here, which the package imports.

    A file that is missing or broken is so written all the same. It is called before the package is imported.
    """
    before = types.ModuleType("sigil.elements._declared")
    before.Attribute = object
    before.Attributes = type("Attributes", (), {"__slots__": ()})
    before.ComputedAttributes = type("ComputedAttributes", (), {"__slots__": ()})
    for keywords, *_ in KEYWORDS:
        setattr(before, keywords, typing.TypedDict(keywords, {}, total=False))
    sys.modules[before.__name__] = before


if __name__ == "__main__":
    stand_in()
    WRITTEN.write_text(written(), encoding="utf-8")
    print(f"wrote {WRITTEN}")
