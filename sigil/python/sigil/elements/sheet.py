"""Sheets: rules that state declarations for every element their selectors match.

A :class:`Rule` is a selector and the declarations an element takes, as
the same flat keywords::

    rule(".title", size=32, weight=700)
    rule("text.title", ink="#ff5a4e")
    rule(":root", family="Inter", size="16pt")

A :class:`Sheet` is rules in order. One is given to a tree, or to any
element, and applies to that element and everything in it; ``:root`` is
the element it was given to.

A matching rule is as if its declarations were written on the element,
beneath the element's own keywords: sorted by the element's kind as the
element's are, and read by the same readers. Among matching rules the
more specific wins, then the rule of the sheet given nearer the element,
then the later rule. ``None`` takes a name back from the rules weaker
than the one that states it, as ``None`` on the element takes it back from
every rule. What an element reads when it is written, a rule
reads when it is written, so a wrong one is refused there, naming the
selector; a value an element reads only when painted, such as an image's
``fit``, is refused when painted, as the element's is. What an element
is given beside its declarations, such as its ``key``, is refused by a
rule, saying what it is. So is how a text is broken, by a rule that names
``text``; one that names no kind may match an element that declares such a
name, and is refused where it matches a text.

Matching costs a lookup, never a scan: a sheet is indexed once by the
classes, kinds and ``:root`` its selectors name, and what an element's
kind, classes and rootness match is kept while the same sheets are in
force, up to a bound. A sheet built anew but equal to the one in force is
not indexed again.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Iterable, Iterator

from . import border, covering, style, transition
from .asked import changeable, live
from .clean import same
from .held import held
from .kept import Kept
from .selector import Compound, parsed
from .variable import UNSET, holds

__all__ = ["Matched", "Rule", "Scope", "Sheet", "rule", "within"]

class Rule:
    """A selector and the declarations it states for every element it matches.

    ``selector`` is the text as written; ``declared`` the declarations,
    each held and read as an element holds and reads it when it is
    written. A name stated as ``None`` is taken back from the rules weaker
    than this one, and is not among them. A rule is a value: two written
    alike are equal, and neither changes.
    """

    __slots__ = ("selector", "declared", "_taken", "_compounds", "_changeable")

    def __init__(self, selector: str, /, **declared):
        compounds = parsed(selector)
        read = {}
        try:
            declared = transition.expanded(border.expanded(declared))
        except (TypeError, ValueError) as problem:
            raise type(problem)(f"in the rule '{selector}': {problem}") from None
        for name, value in declared.items():
            if name in style._GIVEN:
                raise TypeError(f"in the rule '{selector}': '{name}' is given to an element itself, "
                                f"not a declaration a rule states: {style._GIVEN[name]}")
            if value is None:
                continue
            try:
                read[name] = style.read(name, held(value))
            except (TypeError, ValueError) as problem:
                raise type(problem)(f"in the rule '{selector}': {problem}") from None
        if any(compound.kind == "text" for compound in compounds):
            for stated in (declared, read.get("starting_style", ()), read.get("ending_style", ())):
                style.refuse_options(stated, style.TEXT_OPTIONS, f"in the rule '{selector}'")
        object.__setattr__(self, "selector", selector)
        object.__setattr__(self, "declared", MappingProxyType(read))
        object.__setattr__(self, "_taken", frozenset(name for name, value in declared.items() if value is None))
        object.__setattr__(self, "_compounds", compounds)
        # Whether it states a maker or a function that may answer otherwise than one equal to it.
        object.__setattr__(self, "_changeable", any(map(changeable, read.values())))

    def __setattr__(self, name, value):
        raise AttributeError("a rule is a value and does not change: write another")

    def __delattr__(self, name):
        raise AttributeError("a rule is a value and does not change: write another")

    def __eq__(self, other) -> bool:
        return (isinstance(other, Rule) and self.selector == other.selector and self.declared == other.declared
                and self._taken == other._taken)

    __hash__ = None

    def __repr__(self) -> str:
        stated = "".join(f", {name}={value!r}" for name, value in self.declared.items())
        stated += "".join(f", {name}=None" for name in sorted(self._taken))
        return f"rule({self.selector!r}{stated})"


def rule(selector: str, /, **declared) -> Rule:
    """A :class:`Rule`: CSS selector text and the declarations an element takes, as flat keywords."""
    return Rule(selector, **declared)


class Sheet:
    """Rules in order, read as one list however they were given.

    ``Sheet(*rules)`` takes rules, sheets and lists of either, flattened in
    the order given. A sheet is a value: two holding equal rules in the
    same order are equal, and neither changes.
    """

    __slots__ = ("rules", "_index", "_changeable")

    def __init__(self, *rules):
        object.__setattr__(self, "rules", tuple(_flattened(rules)))
        object.__setattr__(self, "_index", None)
        # The rules that state a maker or a function that may answer otherwise than one equal to it.
        object.__setattr__(self, "_changeable", tuple(each for each in self.rules if each._changeable))

    @classmethod
    def of(cls, given) -> "Sheet | None":
        """What ``sheet=`` was given, as a sheet: a sheet, a rule, or an iterable of rules and sheets."""
        if given is None or isinstance(given, Sheet):
            return given
        return cls(given)

    def __setattr__(self, name, value):
        raise AttributeError("a sheet is a value and does not change: make another")

    def __delattr__(self, name):
        raise AttributeError("a sheet is a value and does not change: make another")

    def __eq__(self, other) -> bool:
        return isinstance(other, Sheet) and (self is other or self.rules == other.rules)

    __hash__ = None

    def __iter__(self) -> Iterator[Rule]:
        return iter(self.rules)

    def __len__(self) -> int:
        return len(self.rules)

    def __repr__(self) -> str:
        return f"Sheet({', '.join(repr(each) for each in self.rules)})"

    def _live(self) -> list:
        """What tells apart, now, the makers and functions its rules state that may answer otherwise than equal ones."""
        return [told for each in self._changeable for told in live(each.declared)]

    def _candidates(self, kind: str, classes: frozenset[str], root: bool) -> Iterator[tuple[int, Rule, Compound]]:
        """The alternatives that may match an element, looked up by its classes, its kind and whether it is root.

        Each alternative is indexed under one thing it names, a class
        before a kind before ``:root``, so the lookup finds every one
        that could match and the caller checks the rest of it.
        """
        index = self._index
        if index is None:
            index = self._indexed()
        by_class, by_kind, by_root, universal = index
        for name in classes:
            yield from by_class.get(name, ())
        yield from by_kind.get(kind, ())
        if root:
            yield from by_root
        yield from universal

    def _indexed(self) -> tuple:
        by_class: dict[str, list] = {}
        by_kind: dict[str, list] = {}
        by_root: list = []
        universal: list = []
        for order, each in enumerate(self.rules):
            for compound in each._compounds:
                entry = (order, each, compound)
                if compound.classes:
                    by_class.setdefault(min(compound.classes), []).append(entry)
                elif compound.kind is not None:
                    by_kind.setdefault(compound.kind, []).append(entry)
                elif compound.root:
                    by_root.append(entry)
                else:
                    universal.append(entry)
        index = (by_class, by_kind, by_root, universal)
        object.__setattr__(self, "_index", index)
        return index


def _flattened(given: Iterable) -> Iterator[Rule]:
    for each in given:
        if isinstance(each, Rule):
            yield each
        elif isinstance(each, Sheet):
            yield from each.rules
        elif isinstance(each, Iterable) and not isinstance(each, (str, bytes)):
            yield from _flattened(each)
        else:
            raise TypeError(f"a sheet holds rules and sheets, such as rule('.title', size=32), not {each!r}")


class Matched:
    """The rules that match one kind of element carrying some classes, and what they state for it.

    ``rules`` are weakest first. ``settings``, ``own`` and ``inherited``
    are their declarations merged in that order and sorted by the kind as
    an element's are; ``relative`` is whether one of the own or inherited
    holds an em or a rem, and ``varies`` whether one of any states or
    takes a variable. ``asked`` tells apart the makers and functions among
    them, where one may answer otherwise than one equal to it.
    """

    __slots__ = ("rules", "settings", "own", "inherited", "relative", "varies", "asked")

    def __init__(self, rules: tuple[Rule, ...], kind):
        self.rules, self.asked = rules, None
        if not rules:
            self.settings, self.own, self.inherited, self.relative, self.varies = {}, {}, {}, False, False
            return
        merged: dict = {}
        for each in rules:
            merged = style.overlaid(covering.without(merged, each._taken), each.declared)
        self.settings, self.own, self.inherited, self.relative, _, self.varies = style.declarations(
            kind, merged, reading=False)
        if any(each._changeable for each in rules):
            self.asked = live(merged)

    def styled(self, element):
        """``element`` as if the rules' declarations were written on it beneath its own keywords.

        ``None`` on the element takes a name back from the rules too. The
        element itself when no rule matches.
        """
        if not self.rules:
            return element
        settings, own, inherited = self.settings, self.own, self.inherited
        taken = [name for name, value in element._declared.items() if value is None]
        if taken:
            settings, own, inherited = (covering.without(each, taken) for each in (settings, own, inherited))
        settings = covering.overlaid(settings, element._settings)
        own = style.overlaid(own, element._own)
        inherited = style.overlaid(inherited, element._inherited)
        return element._stated(border.settled(settings, own), own, inherited, self.relative,
                               self.varies or element._varies, self.asked)

    def deciding(self, element) -> Iterator[tuple[str, dict]]:
        """Where each rule, strongest first, states the layout settings it decides for ``element``, with those settings.

        Those are the ones nothing over it states: what the element is
        stated with, and then what it starts from and what it ends as.
        """
        gone = [name for name, value in element._declared.items() if value is None]
        yield from self._decided([*element._settings, *gone], [(f"in the rule '{each.selector}'", each.declared)
                                                               for each in reversed(self.rules)], element.kind)
        for moment in ("starting_style", "ending_style"):
            if moment not in gone:
                yield from self._decided(element._own.get(moment, ()), [
                    (f"in the rule '{each.selector}': '{moment}'", each.declared[moment])
                    for each in reversed(self.rules) if moment in each.declared], element.kind)

    @staticmethod
    def _decided(over, levels: list[tuple[str, dict]], kind) -> Iterator[tuple[str, dict]]:
        """The layout settings each of ``levels``, strongest first, decides under what states the names ``over`` them."""
        taken = {each for name in over for each in covering.covered(name)}
        for where, stated in levels:
            decided = {name: value for name, value in stated.items() if name not in taken}
            taken.update(each for name in decided for each in covering.covered(name))
            # What takes a variable is no setting until it is bound, and what is taken back is none.
            decided = style.declarations(kind, {name: value for name, value in decided.items()
                                                if value is not UNSET and not holds(value)}, reading=False)[0]
            if decided:
                yield where, decided


#: What an element is matched by where no sheet is in force.
UNMATCHED = Matched((), None)

# How many kinds of element, each carrying its classes, a scope keeps
# what they match for, so classes made from data, new each frame, do not
# grow a scope without end.
_KEPT = 1024


class Scope:
    """The sheets in force at an element: the one given to ``holder``, within those in force where it is.

    ``depth`` counts the sheets outside this one, so a sheet given nearer
    an element is deeper. What each kind of element, carrying each set of
    classes, as the holder or not, matches here is kept for as long as
    the scope is in force, up to a bound. ``asked`` tells apart the makers
    and functions the sheet's rules state, as they were when it came into force.
    """

    __slots__ = ("outer", "sheet", "holder", "depth", "asked", "_matched")

    def __init__(self, outer: "Scope | None", sheet: Sheet, holder):
        self.outer = outer
        self.sheet = sheet
        self.holder = holder
        self.depth = 0 if outer is None else outer.depth + 1
        self.asked = sheet._live() if sheet._changeable else None
        self._matched = Kept(_KEPT)

    def matched(self, kind, classes: frozenset[str], root: bool) -> Matched:
        """What an element of ``kind`` carrying ``classes`` matches; ``root`` if it is the holder of this scope's sheet."""
        key = (kind, classes, root)
        found = self._matched[key]
        if found is None:
            found = Matched(self._rules(kind.name, classes, root), kind)
            self._matched.put(key, found)
        return found

    def _rules(self, kind: str, classes: frozenset[str], root: bool) -> tuple[Rule, ...]:
        # Each matching rule by where it is, with the weight of the most specific alternative that matched.
        weighed: dict[tuple[int, int], tuple[tuple[int, int], Rule]] = {}
        scope = self
        while scope is not None:
            here = root and scope is self
            for order, each, compound in scope.sheet._candidates(kind, classes, here):
                if compound.matches(kind, classes, here):
                    place = (scope.depth, order)
                    if place not in weighed or weighed[place][0] < compound.weight:
                        weighed[place] = (compound.weight, each)
            scope = scope.outer
        ordered = sorted(weighed.items(), key=lambda item: (item[1][0], item[0]))
        return tuple(each for _, (_, each) in ordered)


def within(outer: Scope | None, sheet: Sheet, holder, previous: Scope | None) -> Scope:
    """The scope ``sheet`` given to ``holder`` makes inside ``outer``, kept from ``previous`` where nothing changed.

    ``previous`` is what was in force at the holder before. When it is the
    holder's own and its sheet is the same or equal, it is kept, with
    what it matched if ``outer`` is the same too, so a sheet built anew
    each frame is not indexed again. A sheet with a rule whose function may
    answer otherwise than it did is another, though the two are equal.
    """
    if (previous is None or previous.holder is not holder or not (previous.sheet is sheet or previous.sheet == sheet)
            or sheet._changeable and not same(previous.asked, sheet._live())):
        return Scope(outer, sheet, holder)
    if previous.outer is outer:
        return previous
    return Scope(outer, previous.sheet, holder)
