"""Words of code on a sheet: those a call is written in, read from the call itself, and lines set as a listing."""

from __future__ import annotations

import linecache
import re
from collections.abc import Callable, Sequence
from functools import lru_cache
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
    """The expression of a ``lambda`` as it is written, on one line, to stand under what it answers.

    A specimen is then said once, and the words under it are the ones that
    made it: ``figure(image(call()), code=source(call))`` for
    ``call = lambda: blur(badge, 3)``. What is typed at a prompt is in no
    file, and has no source.
    """
    code = getattr(call, "__code__", None)
    if code is None or code.co_name != "<lambda>":
        raise ValueError(f"source() reads a lambda, not {call!r}")
    words = _written(code.co_filename, code)
    if not words:
        raise ValueError(f"the source of {call!r} is in no file")
    return words


@lru_cache(maxsize=1024)
def _written(file: str, code: CodeType) -> str:
    """The words a piece of code was made from, read once: what is loaded after an edit is other code."""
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
