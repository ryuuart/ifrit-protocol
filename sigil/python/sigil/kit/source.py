"""Words of code on a sheet: those a call is written in, read from the call itself, and lines set as a listing."""

from __future__ import annotations

import ast
import linecache
import re
from collections.abc import Callable, Sequence
from functools import lru_cache
from inspect import unwrap
from types import CodeType
from typing import Any, Unpack

from sigil.color import Color
from sigil.elements import Element, Span, span, text
from sigil.elements.keywords import PieceKeywords
from .look import PALETTE
from .pieces import followed, piece

__all__ = ["listing", "source"]


def listing(*lines: Any, marked: str | Sequence[str] = (), accent: Color = PALETTE.warm,
            **declared: Unpack[PieceKeywords]) -> Element:
    """Lines of code as they are written, with the words that do the work in the accent.

    ``marked`` is those words, one text or several, set so wherever they
    stand whole: ``"border"`` is not marked in ``border_shape``::

        kit.listing("met = scene.raycast(x, y)", "met[0].point", marked=("raycast", "point"))

    ``accent`` is the colour of those words, to be given on a sheet in
    another palette and in a dark field (``accent=kit.DARK.warm``): a
    stretch of a text takes no colour from a rule.
    """
    words = sorted((marked,) if isinstance(marked, str) else marked, key=len, reverse=True)

    def parts(*lines: str) -> tuple[str | Span, ...]:
        whole = "\n".join(lines)
        if not words:
            return (whole,)
        split = re.split(f"({'|'.join(map(_whole, words))})", whole)
        return tuple(span(part, color=accent, font_weight=700) if place % 2 else part
                     for place, part in enumerate(split) if part)

    return piece("listing", (text(followed(parts, *lines)),), declared)


def _whole(word: str) -> str:
    """The pattern of a word that is no part of a longer name."""
    before, after = r"(?<!\w)" if re.match(r"\w", word) else "", r"(?!\w)" if re.search(r"\w$", word) else ""
    return before + re.escape(word) + after


def source(call: Callable[..., object]) -> str:
    """The words a function is written in: the expression of a ``lambda`` on one line, and the lines of one with a name.

    A specimen is then said once, and the words under it are the ones that
    made it: ``figure(image(call()), code=source(call))`` for
    ``call = lambda: blur(badge, 3)``. A function or a method that was
    defined by name is shown as it stands, from the margin on, without the
    sentence that documents it and what decorates it, for
    ``listing(source(hatch), marked="clip")``. What is typed at a prompt is
    in no file, and has no source.
    """
    code = getattr(unwrap(call), "__code__", None)
    if code is None:
        raise ValueError(f"source() reads a function, not {call!r}")
    words = (_written if code.co_name == "<lambda>" else _defined)(_Loaded(code))
    if not words:
        raise ValueError(f"the source of {call!r} is in no file")
    return words


class _Loaded:
    """A piece of code as it was loaded, which one that says the same is not: a comment may have changed between the two.

    The words of one are read when they are first asked for and kept for as
    long as there are not a thousand others asked for since. A file that is
    edited is loaded again as other code, whose words are then read.
    """

    __slots__ = ("code",)

    def __init__(self, code: CodeType) -> None:
        self.code = code

    def __hash__(self) -> int:
        return id(self.code)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Loaded) and self.code is other.code


@lru_cache(maxsize=1024)
def _defined(loaded: _Loaded) -> str:
    """The lines of a function that was defined by name, without its documentation."""
    code = loaded.code
    file = code.co_filename
    linecache.checkcache(file)
    lines = linecache.getlines(file)
    written = "".join(lines)
    for node in ast.walk(ast.parse(written)) if written else ():
        # A function's code begins with the first of what decorates it, where it is decorated.
        if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == code.co_name
                and min([node.lineno, *(each.lineno for each in node.decorator_list)]) == code.co_firstlineno):
            shown = range(node.lineno, node.end_lineno + 1)
            documented, *stated = node.body
            if ast.get_docstring(node) is not None and stated and node.lineno < documented.lineno and documented.end_lineno < stated[0].lineno:
                first = documented.end_lineno + 1
                while not lines[first - 1].strip():
                    first += 1
                shown = [line for line in shown if not documented.lineno <= line < first]
            margin, stands = lines[node.lineno - 1][:node.col_offset], set()
            for held in ast.walk(node):
                # The lines of a string that reach past the function's own margin are of the string, and stand as they are.
                if isinstance(held, (ast.Constant, ast.JoinedStr)):
                    within = range(held.lineno + 1, held.end_lineno + 1)
                    if any(lines[line - 1].strip() and not lines[line - 1].startswith(margin) for line in within):
                        stands.update(within)
            return "".join(lines[line - 1] if line in stands else lines[line - 1].removeprefix(margin) for line in shown).rstrip()
    return ""


@lru_cache(maxsize=1024)
def _written(loaded: _Loaded) -> str:
    """The words a piece of code was made from."""
    code = loaded.code
    file = code.co_filename
    # Each instruction knows where it is written; those that belong to the lambda as a whole are at no column of it.
    written = [place for place in code.co_positions() if None not in place and place[2:] != (0, 0)]
    first, start = min((line, column) for line, _, column, _ in written)
    last, stop = max((line, column) for _, line, _, column in written)
    linecache.checkcache(file)
    # A column counts the bytes of a line.
    lines = [linecache.getline(file, line).encode() for line in range(first, last + 1)]
    if not all(lines):
        return ""
    lines[-1] = lines[-1][:stop]
    lines[0] = lines[0][start:]
    words = b"".join(lines).decode()
    words = re.sub(r"([(\[{])\s*\n\s*", r"\1", words)
    words = re.sub(r",?\s*\n\s*([)\]}])", r"\1", words)
    return re.sub(r"\s*\n\s*", " ", words)
