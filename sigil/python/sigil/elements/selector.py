"""Selectors: which elements a rule is for, and the class names an element carries.

A selector is CSS's, cut to what an element alone answers: a comma list
of compounds, each an optional kind name (``text``, ``box``, ``row``, a
kind of a sketch's own by its ``name``) or ``*``, any number of
``.name``, and optionally ``:root``, which is the element a stylesheet was
given to, ``:hover``, which the pointer is over, and ``:active``, which it is
pressed on. ``text.title``, ``.card.lit``, ``.card:hover`` and ``.title, :root`` are
selectors. Every other form (a combinator, another pseudo-class, an id,
an attribute) is not matched, and is refused when the rule is written,
saying which form it is.

The parser is written here, small: Servo's ``selectors`` is a Rust
library that would need the tree mirrored to it and a native call a
frame for a grammar of three tokens, and ``cssselect`` parses selectors
to translate them to XPath and matches nothing.

A selector's text is parsed once, and a text of class names checked once,
while it is kept: each keeps a bounded number of the texts it was given,
in a :class:`~sigil.elements.kept.Kept`, so text made anew each frame
does not grow what it keeps.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from typing import NamedTuple

from sigil._reports import unfollowed
from .kept import Kept

__all__ = ["Compound", "classes", "named", "parsed"]

# A CSS identifier: not starting with a digit, nor with a hyphen and a digit.
_NAME = r"-?[^\W\d][\w-]*"
_NAMED = re.compile(_NAME)
_COMPOUND = re.compile(rf"(\*|{_NAME})?((?:\.{_NAME}|:(?:root|hover|active)(?![\w-]))*)")
_PART = re.compile(rf"\.({_NAME})|:(root|hover|active)")

_FORMS = "kind names, '*', classes, ':root', ':hover' and ':active', such as 'text.title' or '.card:hover, :root'"

# What an element carries when it names no class.
_NONE: frozenset[str] = frozenset()

# The selectors, and the texts of class names, kept as they were read.
_PARSED = Kept(16384)
_CLASSES = Kept(16384)

# The states of a thing any selector ever named. What is asked only for the sake of one is not asked before, and one that
# no rule names any more costs a question and changes no answer.
_named: set[str] = set()


class Compound(NamedTuple):
    """One alternative of a selector: the kind it names, its classes, whether it names ``:root``, and the states it does.

    ``kind`` is a kind's name, or ``None`` for ``*`` or no kind at all.
    ``weight`` is its specificity as CSS counts it here: its classes,
    ``:root`` and its states first, then its kind name; ``*`` weighs nothing.
    """

    kind: str | None
    classes: frozenset[str]
    root: bool
    weight: tuple[int, int]
    #: Of ``"hover"`` and ``"active"``.
    states: frozenset[str] = _NONE

    def matches(self, kind: str, classes: frozenset[str], root: bool, states: frozenset[str] = _NONE) -> bool:
        """Whether an element of the kind called ``kind``, carrying ``classes`` and in ``states``, is matched; ``root`` if a
        stylesheet's root."""
        return ((self.kind is None or self.kind == kind) and self.classes <= classes
                and (root or not self.root) and self.states <= states)


def named(*states: str) -> bool:
    """Whether a selector ever named any of some states."""
    return not _named.isdisjoint(states)


def parsed(selector: str) -> tuple[Compound, ...]:
    """A selector's alternatives, in the order written, or a refusal naming the form that is not matched."""
    found = _PARSED[selector] if selector.__class__ is str else None
    if found is not None:
        return found
    if not isinstance(selector, str):
        raise TypeError(f"a rule's selector is text, such as '.title' or 'text.title', not {selector!r}")
    compounds = _compounds(selector)
    _PARSED.put(selector, compounds)
    return compounds


def _compounds(selector: str) -> tuple[Compound, ...]:
    compounds = []
    for alternative in selector.split(","):
        alternative = alternative.strip()
        found = _COMPOUND.fullmatch(alternative)
        if not alternative or found is None:
            raise ValueError(f"the selector '{selector}' has {_form(alternative)}: "
                             f"a selector here is {_FORMS}, with commas between alternatives")
        kind = found[1]
        parts = _PART.findall(found[2])
        pseudos = {pseudo for _, pseudo in parts if pseudo}
        states = frozenset(pseudos - {"root"})
        _named.update(states)
        # Each class and each pseudo-class counts, however often it is repeated, as CSS counts them.
        compounds.append(Compound(None if kind in (None, "*") else kind, frozenset(name for name, _ in parts if name),
                                  "root" in pseudos, (len(parts), int(kind not in (None, "*"))), states or _NONE))
    return tuple(compounds)


def _form(alternative: str) -> str:
    """What in an alternative is outside the selectors matched, and that it is not matched, as a refusal says it."""
    if not alternative:
        return "an empty alternative, which is not matched"
    if re.search(r"[\s>+~]", alternative):
        return f"a combinator in '{alternative}' (a space, '>', '+' or '~'), which is not matched"
    if "::" in alternative:
        return f"a pseudo-element in '{alternative}', which is not matched"
    if "#" in alternative:
        return f"an id in '{alternative}', which is not matched"
    if "[" in alternative:
        return f"an attribute in '{alternative}', which is not matched"
    # The first pseudo-class but those that are matched.
    pseudo = re.search(r":(?!(?:root|hover|active)(?![\w(-]))[\w-]+(\(.*?\))?", alternative)
    if pseudo is not None:
        return f"the pseudo-class '{pseudo[0]}', which is not matched"
    return f"'{alternative}', which is written in none of the forms matched"


def classes(given) -> frozenset[str]:
    """The class names an element carries: one text of names separated by spaces, or an iterable of names.

    A dictionary, given alone or among the names, has a condition for each
    name, which is carried where that is true. ``None`` is no class. Each
    name is a CSS identifier, as a selector spells it after a dot; anything
    else is refused.
    """
    if given is None:
        return _NONE
    # A text, or names already gathered in a frozenset or a tuple, is
    # checked once while it is kept.
    kept = given.__class__ is str or given.__class__ is frozenset or given.__class__ is tuple
    if kept:
        try:
            found = _CLASSES[given]
        except TypeError:
            found, kept = None, False
        if found is not None:
            return found
    names = given.split() if isinstance(given, str) else (given,) if isinstance(given, Mapping) else given
    try:
        names = tuple(names)
    except TypeError:
        raise unfollowed(TypeError(
            f"'classes' takes names in one text separated by spaces, a list of names, or a dictionary with a condition "
            f"for each name, not {given!r}{_none_for(given)}"), given) from None
    if any(name.__class__ is not str and isinstance(name, Mapping) for name in names):
        names = tuple(name for each in names for name in (_carried(each) if isinstance(each, Mapping) else (each,)))
    for name in names:
        _check(name)
    carried = frozenset(names)
    if kept:
        _CLASSES.put(given, carried)
    return carried


def _carried(conditions: Mapping) -> Iterator:
    """The names whose condition is true, every one of them checked."""
    for name, condition in conditions.items():
        _check(name)
        if callable(condition):
            raise TypeError(f"the class {name!r} is carried while its condition is true, which {condition!r} always is: "
                             f"to have what a function answers followed wrap it, computed(...)")
        if condition:
            yield name


def _check(name) -> None:
    if not isinstance(name, str) or _NAMED.fullmatch(name) is None:
        apart = "; this one holds a space: give each name an entry of its own" if isinstance(name, str) and " " in name else ""
        raise ValueError(f"{name!r} is not a class name: a class is a name such as 'title' or 'card-header', "
                         f"which a selector spells as '.title'{apart}{_none_for(name)}")


def _none_for(given) -> str:
    """What a refusal of a class ends in where a condition was written as for a child, ``lit() and "lit"``."""
    return ": None stands for no class" if given is False else ""
