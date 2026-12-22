"""The words a call is written in, read from the call itself."""

from __future__ import annotations

import linecache
import re
from collections.abc import Callable
from functools import lru_cache
from types import CodeType

__all__ = ["source"]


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
