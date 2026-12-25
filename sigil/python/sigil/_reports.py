"""What a report of a mistake says of an author's own lines.

Many a mistake comes to light long after the line that made it has run: what
a thing states is read as its tree is laid out, and a rule as it matches. What
may be wrong later therefore keeps the calls that made it, a :data:`Site`,
which costs little to note, and has an error say them by :func:`blame` where
one is raised of it. An error keeps them in its notes, so they are shown
wherever it is: by a window, by a test and by Python itself.

:func:`told` is an error as someone writing a sketch is told it: their own
lines, with none of the package's between them.
"""

from __future__ import annotations

import linecache
import os
import traceback
from collections.abc import Iterable
from itertools import islice
from types import CodeType
from typing import TypeAlias, TypeVar
from weakref import WeakKeyDictionary

__all__ = ["PACKAGE", "Site", "about", "begins", "beside", "blame", "blame_made", "is_blamed", "lines", "names_a_line", "renewed",
           "restated", "told"]

#: The directory of the package, whose own lines are of no use to someone fixing a sketch.
PACKAGE = os.path.dirname(os.path.abspath(__file__)) + os.sep
# That of Python's own library, which a sketch may call and is no sketch itself.
_LIBRARY = os.path.dirname(os.path.abspath(os.__file__)) + os.sep

#: Calls of an author's that were under way, the outermost first: the code each is written in, and the offset of the
#: instruction there. It holds no frame, and so nothing of what the functions held.
Site: TypeAlias = tuple[tuple[CodeType, int], ...]

Raised = TypeVar("Raised", bound=BaseException)

# How many lines the decorators over a function are looked through for the function itself.
_DECORATED = 40
# What an error holds the words under that it is about.
_ABOUT = "_sigil_about"
# How a note of these begins its lines, and one of another error that was raised along with the one it is on.
_FILE = ':\n  File "'
_BESIDE = "and "

# The code that took the place of one that a site may still hold, as a save gives it to what is running. What ran does
# in either the same at the same offsets, on other lines.
_RENEWED: WeakKeyDictionary[CodeType, CodeType] = WeakKeyDictionary()


def renewed(codes: dict[CodeType, CodeType]) -> None:
    """Notes that each code is now written as another, whose lines are the ones to say."""
    for before, now in codes.items():
        # One that is put back is itself again.
        _RENEWED.pop(now, None)
        if now is not before:
            _RENEWED[before] = now


def begins(function: object) -> Site:
    """Where a function of an author's begins, as a site that an error of what it answered is blamed on."""
    code = getattr(function, "__code__", None)
    return () if code is None or code.co_filename.startswith(PACKAGE) else ((code, 0),)


def _line_of_def(code: CodeType) -> int:
    """The line that says ``def``, below the decorators a function begins with."""
    for line in range(code.co_firstlineno, code.co_firstlineno + _DECORATED):
        if linecache.getline(code.co_filename, line).lstrip().startswith(("def ", "async def ")):
            return line
    return code.co_firstlineno


def lines(site: Site) -> str:
    """The calls of a site as Python shows those of a traceback."""
    shown = []
    for code, offset in site:
        seen = set()
        while code in _RENEWED and code not in seen:
            seen.add(code)
            code = _RENEWED[code]
        line, last, column, end = next(islice(code.co_positions(), offset // 2, None), (code.co_firstlineno, None, None, None))
        linecache.checkcache(code.co_filename)
        if column == end:
            # Where a function begins is no one place on its line.
            line = last = _line_of_def(code)
            column = end = None
        shown.append(traceback.FrameSummary(code.co_filename, line or code.co_firstlineno, code.co_name,
                                            end_lineno=last, colno=column, end_colno=end))
    return "".join(traceback.format_list(shown)).rstrip("\n")


def is_blamed(error: BaseException) -> bool:
    """Whether an error says already which line it is of."""
    return any(_FILE in note and not note.startswith(_BESIDE) for note in getattr(error, "__notes__", ()))


def blame(error: Raised, what: str, site: Site) -> Raised:
    """Has an error say ``what`` is on the lines of a site, once: the nearest to the mistake says it first."""
    if site and not is_blamed(error):
        error.add_note(f"{what}:\n{lines(site)}")
    return error


def about(error: Raised, *words: str, instead: bool = False) -> Raised:
    """Has an error say which words of a thing it is about, such as ``width``.

    What reads the words says it as an error comes out of the reading, since
    a message may quote anything, a value or a key of the author's own. What
    was said nearer to the mistake stands, or those of it that are among
    ``words``; with ``instead`` these are said in its place, as where the
    words read were those of a dictionary that one word holds.
    """
    said = () if instead else error.__dict__.get(_ABOUT, ())
    error.__dict__[_ABOUT] = tuple(word for word in said if word in words) or said or words
    return error


def blame_made(error: Raised, made: Site, assigned: dict[str, Site] | None) -> Raised:
    """Has an error of a thing say the line that made it, or the one that ``assigned`` the word it is about."""
    if assigned:
        for word in error.__dict__.get(_ABOUT, ()):
            if word in assigned:
                return blame(error, f"'{word}' was assigned here", assigned[word])
    return blame(error, "made here", made)


def restated(error: BaseException, raised: Raised) -> Raised:
    """Has an error ``raised`` in the place of another, which says more of the same, say the lines and the words that one does."""
    for note in getattr(error, "__notes__", ()):
        raised.add_note(note)
    if _ABOUT in error.__dict__:
        raised.__dict__[_ABOUT] = error.__dict__[_ABOUT]
    return raised


def beside(error: Raised, others: Iterable[BaseException]) -> Raised:
    """Has an error say those that were raised along with it, each with its lines."""
    for other in others:
        if other is not error:
            error.add_note("\n".join((f"{_BESIDE}{type(other).__name__}: {other}", *getattr(other, "__notes__", ()))))
    return error


def _own(error: BaseException) -> list[traceback.FrameSummary]:
    """The author's lines among those an error came through."""
    return [frame for frame in traceback.extract_tb(error.__traceback__)
            if not frame.filename.startswith((PACKAGE, "<frozen "))]


def names_a_line(error: BaseException) -> bool:
    """Whether a report of an error has a line of the author's to name."""
    return (is_blamed(error) or isinstance(error, SyntaxError)
            or any(not frame.filename.startswith(_LIBRARY) for frame in _own(error))
            or error.__cause__ is not None and names_a_line(error.__cause__))


def told(error: BaseException) -> str:
    """An error as someone writing a sketch is told it: the lines of theirs it came through, and what it says.

    Where the package says of an error what it is of, the two are told as
    one: the lines are those the first came through.
    """
    frames, cause, before = _own(error), error.__cause__, ""
    while cause is not None and not frames and str(cause) in str(error):
        frames, cause = _own(cause), cause.__cause__
    if cause is not None:
        before = f"{told(cause)}\n\nThe above exception was the direct cause of the following exception:\n\n"
    said = "".join([*traceback.format_list(frames), *traceback.format_exception_only(error)]).rstrip()
    if isinstance(error, BaseExceptionGroup):
        said += "".join(f"\n\n{told(each)}" for each in error.exceptions)
    return before + said
