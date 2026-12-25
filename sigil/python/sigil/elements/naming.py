"""What is said of a keyword that an element does not declare, such as one that is misspelt.

A name that is no declaration of paint or type is a setting of the layout an
element is mounted under, which nobody knows where the element is written. One
that no layout there is takes is a mistake whatever the layout, though, and is
refused where it stands.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from difflib import get_close_matches

from sigil import text as typesetting
from sigil.signals import owner as owners
from . import handlers, shorthand, style, transition

__all__ = ["DECLARED", "SETTINGS", "misspelt", "near", "nearest", "refuse", "refuse_unknown"]

#: Every setting that a layout takes, of the layouts there are: each names its own as its class is made.
SETTINGS: set[str] = set()
#: Every declaration that an element of some kind takes: each kind names its own as its class is made.
DECLARED: set[str] = set()

# How alike two names are to be, of 1, for one to be taken for the other: below it a name of another meaning is offered.
_LIKE = 0.7
# What a refusal of a layout's settings lists at the most, and says how many there are beyond.
_LISTED = 12


def near(kind, name: str, settings: Collection[str]) -> str | None:
    """The name an element of ``kind`` takes that is most like one it does not, or what others call the same, or ``None``."""
    return handlers.meant(name) or nearest(name, _known(kind.declares, settings, kind._given))


def nearest(name: str, known: Iterable[str]) -> str | None:
    """The one of the names there are that is most like one that is not among them, or ``None`` where none is."""
    # In order, so that of two as near the same one is always answered.
    found = get_close_matches(name, sorted(known), 1, _LIKE)
    return found[0] if found else None


def _known(*names: Iterable[str]) -> set[str]:
    """What any element may state beside these: type, what is said to a change, and what several are stated by at once."""
    return set().union(*names, style.INHERITED, transition.NAMES, shorthand.NAMES, style._GIVEN)


def misspelt(names: Iterable[str]) -> dict[str, str]:
    """Those of some names that nothing there is declares and that are like one that something does, each with that."""
    unknown = [name for name in names if name not in SETTINGS and name not in DECLARED]
    if not unknown:
        return {}
    # What a span alone states is spelt right, and is refused where it is matched, saying so.
    known = _known(DECLARED, SETTINGS, typesetting.SPAN_STYLE)
    return {name: near for name in unknown if name not in known and (near := nearest(name, known)) is not None}


def refuse_unknown(kind, names: Iterable[str]) -> None:
    """Refuses, where an element is written, a setting among ``names`` that no layout takes.

    At the top of a file it is let be, since a layout that takes it may be
    written further down: it is refused as the element is mounted then.
    """
    unknown = [name for name in names if name not in SETTINGS]
    if unknown and not any(code.co_name == "<module>" for code, _ in owners.nearest()[-1:]):
        refuse(kind, unknown, SETTINGS)


def refuse(kind, unknown: Iterable[str], settings: Collection[str], layout: str | None = None) -> None:
    """Refuses what an element of ``kind`` states and nothing takes, with the nearest name that is taken.

    ``settings`` are what the layout takes, which is called ``layout`` where
    it is one of a sketch's own.
    """
    unknown = sorted(unknown)
    under = "" if layout is None else f" under {layout}"
    for name in unknown:
        if name in typesetting.SPAN_STYLE:
            raise TypeError(f"'{name}' is of a span and the text it is in, and a {kind.name} does not state it{under}: a span "
                            f"among the parts of a text does, such as text(span('a', {name}=...), 'b')")
        if (said := handlers.way(name)) is not None:
            raise TypeError(f"'{name}' is not something a {kind.name} declares{under}: {said}")
    # One that another layout takes is no other's misspelling.
    nearest = {name: None if name in SETTINGS else near(kind, name, settings) for name in unknown}
    said = " and ".join(f"'{name}'" for name in unknown)
    mends = [f"'{one}'" + (f" for '{name}'" if len(unknown) > 1 else "") for name, one in nearest.items() if one is not None]
    if mends:
        mend = f"did you mean {' and '.join(mends)}?"
    elif layout is not None:
        listed = sorted(settings)
        more = f" and {len(listed) - _LISTED} more" if len(listed) > _LISTED else ""
        mend = f"{layout} takes {', '.join(listed[:_LISTED]) or 'no settings'}{more}"
    else:
        mend = "each declaration has the name CSS has for it, in snake_case, as border_radius has"
    raise TypeError(f"{said} {'is' if len(unknown) == 1 else 'are'} not something a {kind.name} declares{under}: {mend}")
