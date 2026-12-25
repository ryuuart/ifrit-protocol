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
import re
import traceback
import warnings
from collections.abc import Iterable
from functools import partial
from itertools import islice
from types import BuiltinFunctionType, CodeType, FunctionType, MethodType
from typing import TypeAlias, TypeVar
from weakref import ref

__all__ = ["PACKAGE", "Restated", "Site", "about", "authored", "begins", "beside", "blame", "blame_made", "first_of", "is_blamed",
           "is_told_by", "line_of", "lines", "names_a_line", "noted", "raised_at", "ran", "renewed", "restated", "shown",
           "stated_anew", "told", "unfollowed", "unraised", "warn", "worded", "written"]

#: The directory of the package, whose own lines are of no use to someone fixing a sketch.
PACKAGE = os.path.dirname(os.path.abspath(__file__)) + os.sep
# What is a function and nothing more, unlike what draws, which may be called too.
_FUNCTIONS = (FunctionType, MethodType, BuiltinFunctionType, partial)
# What a function is wrapped in for what it answers to be followed.
_WRAP = "computed(...)"
# That of Python's own library, which a sketch may call and is no sketch itself.
_LIBRARY = os.path.dirname(os.path.abspath(os.__file__)) + os.sep

#: Calls of an author's that were under way, the outermost first: the code each is written in, and the offset of the
#: instruction there. It holds no frame, and so nothing of what the functions held.
Site: TypeAlias = tuple[tuple[CodeType, int], ...]


class Restated(tuple[tuple[CodeType, int], ...]):
    """The site of what was made in one place and had words stated anew in others: ``words`` has the site of each of those."""

    words: dict[str, Site]


Raised = TypeVar("Raised", bound=BaseException)

# How many lines the decorators over a function are looked through for the function itself.
_DECORATED = 40
# What an error holds the words under that it is about.
_ABOUT = "_sigil_about"
# What an error holds its notes of lines under, each with what it says is there, the site, and what it is of is called where
# it only says which of many that is.
_NOTED = "_sigil_noted"
# How a note of these begins its lines, and one of another error that was raised along with the one it is on.
_FILE = ':\n  File "'
_BESIDE = "and "
# What an error says of the lines it was raised on, where whoever shows it knows nothing of these.
_RAISED = "raised here"
# How an error of the package says a name that is meant, and how Python adds another to one of a missing attribute.
_MENDED = "did you mean '"
_GUESSED = re.compile(r"\. Did you mean: '[^'\n]*'\?(?=\n?$)")
# Where a value lies, as Python shows one that says nothing else of itself: another each time it is made anew.
_ADDRESS = re.compile(r" at 0x[0-9a-fA-F]+")
# How many that say something else are said beside an error, and how many of those that say the same are named.
_SHOWN = 4

# The code that took the place of one that a site may still hold, as a save gives it to what is running, by the identity of
# that one: the code of another file is equal where it says the same on the same lines. What ran does in either the same at
# the same offsets, on other lines.
_RENEWED: dict[int, tuple[ref[CodeType], CodeType]] = {}
# The lines each code of a sketch was compiled from, by its identity. What runs is shown by those and not by what was
# saved since, which may be another version or none that runs.
_FROM: dict[int, tuple[ref[CodeType], list[str]]] = {}
# The offsets of the lines that were asked of once, by the identity of the code they are in.
_ASKED: dict[int, tuple[ref[CodeType], set[int]]] = {}


def ran(text: str, codes: Iterable[CodeType]) -> None:
    """Notes the text that some codes, and every code in them, were compiled from."""
    found, waiting = text.splitlines(keepends=True), [*codes]
    for code in waiting:
        key = id(code)
        _FROM[key] = ref(code, lambda gone, key=key: _FROM.pop(key, None)), found
        waiting += [held for held in code.co_consts if isinstance(held, CodeType)]


def written(code: CodeType) -> list[str]:
    """The lines of the file a code is in, as they were when it was run where that is known."""
    kept = _FROM.get(id(code))
    if kept is not None:
        return kept[1]
    linecache.checkcache(code.co_filename)
    return linecache.getlines(code.co_filename)


def renewed(codes: dict[CodeType, CodeType]) -> None:
    """Notes that each code is now written as another, whose lines are the ones to say."""
    for before, now in codes.items():
        # One that is put back is itself again.
        _RENEWED.pop(id(now), None)
        if now is not before:
            _RENEWED[id(before)] = ref(before, lambda gone, key=id(before): _RENEWED.pop(key, None)), now


def begins(function: object) -> Site:
    """Where a function of an author's begins, as a site that an error of what it answered is blamed on."""
    code = getattr(function, "__code__", None)
    return () if code is None or code.co_filename.startswith(PACKAGE) else ((code, 0),)


def _line_of_def(code: CodeType) -> int:
    """The line that says ``def``, below the decorators a function begins with, or that of a ``lambda``."""
    first = code.co_firstlineno
    if code.co_name == "<lambda>":
        return first
    for line, text in enumerate(written(code)[first - 1:first - 1 + _DECORATED], first):
        if text.lstrip().startswith(("def ", "async def ")):
            return line
    return first


def line_of(code: CodeType, offset: int) -> int:
    """The line of an instruction, as the code was compiled."""
    return next(islice(code.co_positions(), offset // 2, None), (None,))[0] or code.co_firstlineno


def shown(code: CodeType, offset: int) -> traceback.FrameSummary:
    """A call as Python shows one of a traceback, on the lines that ran."""
    while id(code) in _RENEWED:
        _, code = _RENEWED[id(code)]
    line, last, column, end = next(islice(code.co_positions(), offset // 2, None), (None, None, None, None))
    if line is None or column == end:
        # Where a function begins is no one place on its line.
        line = last = _line_of_def(code)
        column = end = None
    last = last or line
    text = "".join(f"{each.rstrip()}\n" for each in written(code)[line - 1:last])
    return traceback.FrameSummary(code.co_filename, line, code.co_name, line=text, end_lineno=last, colno=column,
                                  end_colno=end)


def lines(site: Site) -> str:
    """The calls of a site as Python shows those of a traceback."""
    return "".join(traceback.format_list([shown(code, offset) for code, offset in site])).rstrip("\n")


def first_of(site: Site) -> bool:
    """Whether it is the first time this is asked of a line of a sketch, as before a warning that is given of it once.

    Another version of the sketch is asked of anew.
    """
    if not site:
        return False
    code, offset = site[-1]
    asked = _ASKED.setdefault(id(code), (ref(code, lambda gone, key=id(code): _ASKED.pop(key, None)), set()))[1]
    if offset in asked:
        return False
    asked.add(offset)
    return True


def warn(said: str | Warning, site: Site, what: str | None = None, place: traceback.FrameSummary | None = None) -> None:
    """Warns of the line a site leads to, or of another ``place``, with the line.

    Where whoever runs the sketch has such a warning be an error, that says
    ``what`` is on the lines of the site, which it is given where it is not
    raised on them. It is raised each time then, and not once for the line.
    """
    place = place or shown(*site[-1])
    # The line is shown with the warning, as it was last saved.
    linecache.checkcache(place.filename)
    try:
        warnings.warn_explicit(said, UserWarning, place.filename, place.lineno or 1)
    except Warning as error:
        code, offset = site[-1]
        if id(code) in _ASKED:
            _ASKED[id(code)][1].discard(offset)
        raise error if what is None else blame(error, what, site)


def worded(error: BaseException) -> str:
    """What an error says, without what is another each time though the mistake is the same."""
    return _without_places(str(error))


def _without_places(said: str) -> str:
    return _ADDRESS.sub("", said)


def is_blamed(error: BaseException) -> bool:
    """Whether an error says already which line it is of."""
    return any(_FILE in note and not note.startswith(_BESIDE) for note in getattr(error, "__notes__", ()))


def blame(error: Raised, what: str, site: Site) -> Raised:
    """Has an error say ``what`` is on the lines of a site, once: the nearest to the mistake says it first."""
    if site and not is_blamed(error):
        noted(error, what, site)
    return error


def noted(error: BaseException, what: str, site: Site, called: str | None = None) -> None:
    """Has an error say ``what`` is on the lines of a site, whatever it says already.

    ``called`` is for what only says which of many that are made alike the
    error is of: the short name of that one. Two errors that differ in that
    alone are one mistake, which :func:`beside` says once.
    """
    note = f"{what}:\n{lines(site)}"
    error.add_note(note)
    # Not altered in place, since a copy of the error holds the same one.
    error.__dict__[_NOTED] = {**error.__dict__.get(_NOTED, {}), note: (what, site, called)}


def _renew(error: BaseException) -> None:
    """Has the notes of an error that was kept say the lines as they are now, which a save may have moved."""
    known = error.__dict__.get(_NOTED)
    if not known:
        return
    notes, error.__notes__, error.__dict__[_NOTED] = error.__notes__, [], {}
    for note in notes:
        if note in known:
            noted(error, *known[note])
        else:
            error.add_note(note)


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


def unfollowed(error: Raised, given: object) -> Raised:
    """Has the refusal of a function, given where a value that may follow a signal goes, say how what it answers is followed."""
    if isinstance(given, _FUNCTIONS) and _WRAP not in str(error):
        error.args = (f"{error}: to have what it answers followed wrap it, {_WRAP}",)
    return error


def stated_anew(made: Site, words: Iterable[str], site: Site) -> Site:
    """The site of what is made of another by stating some words anew, whose lines are then those of ``site``."""
    anew = Restated(made)
    anew.words = {**(made.words if isinstance(made, Restated) else {}), **dict.fromkeys(words, site)}
    return anew


def blame_made(error: Raised, made: Site, assigned: dict[str, Site] | None = None) -> Raised:
    """Has an error of a thing say the line that made it, or the one that ``assigned`` or stated anew the word it is about."""
    given = made.words if isinstance(made, Restated) else {}
    for word in error.__dict__.get(_ABOUT, ()):
        if assigned and word in assigned:
            return blame(error, f"'{word}' was assigned here", assigned[word])
        if word in given:
            return blame(error, f"'{word}' was given here", given[word])
    return blame(error, "made here", made)


def restated(error: BaseException, raised: Raised) -> Raised:
    """Has an error ``raised`` in the place of another, which says more of the same, say the lines and the words that one does."""
    for note in getattr(error, "__notes__", ()):
        raised.add_note(note)
    for held in (_ABOUT, _NOTED):
        if held in error.__dict__:
            raised.__dict__[held] = error.__dict__[held]
    return raised


def beside(error: Raised, others: Iterable[BaseException]) -> Raised:
    """Has an error say those that were raised along with it, each with its lines.

    One signal may be followed by every thing of a page, so those that say
    the same are said once with how many there are, and of many that differ
    only the first few. The rows of a list, whose component does the same for
    each, say the same though each says which it is.
    """
    alike: dict[tuple[str, ...], list[BaseException]] = {}
    for each in (error, *(other for other in others if other is not error)):
        alike.setdefault(_mistake(each), []).append(each)
    several = [*alike.values()]
    for same in several[:1 + _SHOWN]:
        if same[0] is not error:
            error.add_note(_BESIDE + "\n".join(_said(same[0])))
        if len(same) > 1:
            error.add_note(f"{_BESIDE}the same of {_others(same)}")
    left = sum(map(len, several[1 + _SHOWN:]))
    if left:
        error.add_note(f"{_BESIDE}{left} other mistake{'s' if left > 1 else ''}")
    return error


def is_told_by(error: BaseException, other: BaseException) -> bool:
    """Whether another error tells all that one does, so that the two are one mistake: its words, by the lines it is of.

    Those are the author's lines that it was raised on, which the other may
    have come to by further ones. Where it was raised on none, as what the
    layout refuses, they are those that it is blamed on.
    """
    if error is other:
        return True
    if type(error) is not type(other) or worded(error) != worded(other):
        return False
    if raised := raised_at(error):
        return raised_at(other)[-len(raised):] == raised
    blamed, others = _blamed_on(error), _blamed_on(other)
    return not blamed.isdisjoint(others) if blamed else not others


def _blamed_on(error: BaseException) -> set[Site]:
    """The lines of an author's that an error says it is of, whatever it says is there."""
    return {tuple(site) for _, site, _ in error.__dict__.get(_NOTED, {}).values()}


def _said(error: BaseException) -> tuple[str, ...]:
    """What an error says beside another: itself, the lines it was raised on where those are an author's, and its notes."""
    site, _ = _raised_on(error)
    raised = (f"{_RAISED}:\n{lines(site)}",) if site else ()
    _renew(error)
    return f"{type(error).__name__}: {error}", *raised, *getattr(error, "__notes__", ())


def _mistake(error: BaseException) -> tuple[str, ...]:
    """What two errors have in common that are of one mistake: what :func:`_said` says, but for which of many each is of."""
    said, *notes = _said(error)
    which = {note for note, (_, _, called) in error.__dict__.get(_NOTED, {}).items() if called is not None}
    return _without_places(said), *(_without_places(note) for note in notes if note not in which)


def _others(same: list[BaseException]) -> str:
    """How many there are of one mistake but for the first, with the first few by name where they have one."""
    first, *others = [[called for _, _, called in error.__dict__.get(_NOTED, {}).values() if called is not None]
                      for error in same]
    named = [*dict.fromkeys(called for names in others for called in names if called not in first)][:_SHOWN]
    left = len(others) - len(named)
    return (f"{len(others)} other{'s' if len(others) > 1 else ''}" + (f": {', '.join(named)}" if named else "")
            + (f" and {left} more" if named and left else ""))


def unraised(error: BaseException, kept: Raised) -> Raised:
    """Has a copy of an error, ``kept`` for longer than that, hold no frame and no cause, and say in its notes the lines of those."""
    site, _ = _raised_on(error)
    kept.__traceback__ = kept.__cause__ = kept.__context__ = None
    if site:
        notes = getattr(kept, "__notes__", [])
        kept.__notes__ = []
        noted(kept, _RAISED, site)
        kept.__notes__ += notes
    return kept


def authored(error: BaseException) -> Site:
    """The author's calls among those an error came through, the one it was raised in last."""
    calls, link = [], error.__traceback__
    while link is not None:
        code = link.tb_frame.f_code
        if not code.co_filename.startswith((PACKAGE, "<frozen ")):
            calls.append((code, link.tb_lasti))
        link = link.tb_next
    return tuple(calls)


def raised_at(error: BaseException) -> Site:
    """The calls of a sketch that an error, or what caused it, came through, with none of what Python's own library did in them."""
    return tuple(call for call in _raised_on(error)[0] if not call[0].co_filename.startswith(_LIBRARY))


def _raised_on(error: BaseException) -> tuple[Site, BaseException | None]:
    """The author's calls that an error came through, and what caused it.

    Where the package says of an error what it is of, the two are one: the
    calls are those the first came through.
    """
    site, cause = authored(error), error.__cause__
    while cause is not None and not site and str(cause) in str(error):
        site, cause = authored(cause), cause.__cause__
    return site, cause


def names_a_line(error: BaseException) -> bool:
    """Whether a report of an error has a line of the author's to name."""
    return (is_blamed(error) or isinstance(error, SyntaxError)
            or any(not code.co_filename.startswith(_LIBRARY) for code, _ in authored(error))
            or error.__cause__ is not None and names_a_line(error.__cause__))


def _itself(error: BaseException) -> list[str]:
    """What an error says, as Python shows it, without the name that Python guesses where the error names the right one."""
    _renew(error)
    said = traceback.format_exception_only(error)
    return [_GUESSED.sub("", line) for line in said] if _MENDED in str(error) else said


def told(error: BaseException) -> str:
    """An error as someone writing a sketch is told it: the lines of theirs it came through, and what it says."""
    (site, cause), before = _raised_on(error), ""
    if cause is not None:
        before = f"{told(cause)}\n\nThe above exception was the direct cause of the following exception:\n\n"
    said = "".join([*((lines(site), "\n") if site else ()), *_itself(error)]).rstrip()
    if isinstance(error, BaseExceptionGroup):
        said += "".join(f"\n\n{told(each)}" for each in error.exceptions)
    return before + said
