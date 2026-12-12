"""Selectors: which elements a rule is for, and the class names an element carries.

A selector is CSS's, cut to what an element alone answers: a comma list
of compounds, each an optional kind name (``text``, ``box``, ``row``, a
kind of a sketch's own by its ``name``) or ``*``, any number of
``.name``, and optionally ``:root``, which is the element a sheet was
given to. ``text.title``, ``.card.lit`` and ``.title, :root`` are
selectors. Every other form (a combinator, another pseudo-class, an id,
an attribute) is not matched, and is refused when the rule is written,
saying which form it is.

The parser is written here, small: Servo's ``selectors`` is a Rust
library that would need the tree mirrored to it and a native call a
frame for a grammar of three tokens, and ``cssselect`` parses selectors
to translate them to XPath and matches nothing.

A selector's text is parsed once, and a text of class names checked once,
while it is kept: each keeps a bounded number of the texts it was given,
letting the earliest go past the bound, so text made anew each frame
does not grow what it keeps.
"""

from __future__ import annotations

import re
from typing import NamedTuple

__all__ = ["Compound", "classes", "parsed"]

# A CSS identifier: not starting with a digit, nor with a hyphen and a digit.
_NAME = r"-?[^\W\d][\w-]*"
_NAMED = re.compile(_NAME)
_COMPOUND = re.compile(rf"(\*|{_NAME})?((?:\.{_NAME}|:root)*)")
_PART = re.compile(rf"\.({_NAME})|:root")

_FORMS = "kind names, '*', classes and ':root', such as 'text.title' or '.card, :root'"

# What an element carries when it names no class.
_NONE: frozenset[str] = frozenset()

# How many selectors, and how many texts of class names, are kept as
# they were read. Past it the earliest kept is let go.
_KEPT = 1024
_PARSED: dict[str, tuple] = {}
_CLASSES: dict = {}


class Compound(NamedTuple):
    """One alternative of a selector: the kind it names, its classes and whether it names ``:root``.

    ``kind`` is a kind's name, or ``None`` for ``*`` or no kind at all.
    ``weight`` is its specificity as CSS counts it here: its classes and
    ``:root`` first, then its kind name; ``*`` weighs nothing.
    """

    kind: str | None
    classes: frozenset[str]
    root: bool
    weight: tuple[int, int]

    def matches(self, kind: str, classes: frozenset[str], root: bool) -> bool:
        """Whether an element of the kind called ``kind``, carrying ``classes``, is matched; ``root`` if a sheet's root."""
        return ((self.kind is None or self.kind == kind) and self.classes <= classes
                and (root or not self.root))


def parsed(selector: str) -> tuple[Compound, ...]:
    """A selector's alternatives, in the order written, or a refusal naming the form that is not matched."""
    found = _PARSED.get(selector) if selector.__class__ is str else None
    if found is not None:
        return found
    if not isinstance(selector, str):
        raise TypeError(f"a rule's selector is text, such as '.title' or 'text.title', not {selector!r}")
    compounds = _compounds(selector)
    if len(_PARSED) >= _KEPT:
        del _PARSED[next(iter(_PARSED))]
    _PARSED[selector] = compounds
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
        parts = [part[1] for part in _PART.finditer(found[2])]
        names = [name for name in parts if name is not None]
        # Each class and each ':root' counts, however often it is repeated, as CSS counts them.
        compounds.append(Compound(None if kind in (None, "*") else kind, frozenset(names), len(names) < len(parts),
                                  (len(parts), int(kind not in (None, "*")))))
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
    # The first pseudo-class but ':root', which is matched.
    pseudo = re.search(r":(?!root(?![\w(-]))[\w-]+(\(.*?\))?", alternative)
    if pseudo is not None:
        return f"the pseudo-class '{pseudo[0]}', which is not matched"
    return f"'{alternative}', which is written in none of the forms matched"


def classes(given) -> frozenset[str]:
    """The class names an element carries: one text of names separated by spaces, or an iterable of names.

    ``None`` is no class. Each name is a CSS identifier, as a selector
    spells it after a dot; anything else is refused.
    """
    if given is None:
        return _NONE
    # A text, or names already gathered in a frozenset or a tuple, is
    # checked once while it is kept.
    kept = given.__class__ is str or given.__class__ is frozenset or given.__class__ is tuple
    if kept:
        try:
            found = _CLASSES.get(given)
        except TypeError:
            found, kept = None, False
        if found is not None:
            return found
    names = given.split() if isinstance(given, str) else given
    try:
        names = frozenset(names)
    except TypeError:
        raise TypeError(f"'classes' takes names in one text separated by spaces, or a list of names, "
                        f"not {given!r}") from None
    for name in names:
        if not isinstance(name, str) or _NAMED.fullmatch(name) is None:
            raise ValueError(f"{name!r} is not a class name: a class is a name such as 'title' or 'card-header', "
                             f"which a selector spells as '.title'")
    if kept:
        if len(_CLASSES) >= _KEPT:
            del _CLASSES[next(iter(_CLASSES))]
        _CLASSES[given] = names
    return names
