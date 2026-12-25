"""Stylesheets: rules that state declarations for every element their selectors match.

A :class:`Rule` is a selector and the declarations an element takes, as
the same flat keywords::

    rule(".title", font_size=32, font_weight=700)
    rule("text.title", color="#ff5a4e")
    rule(":root", font_family="Inter", font_size="16pt")

A :class:`Stylesheet` is rules in order. One is given to a tree, or to any
element, and applies to that element and everything in it; ``:root`` is
the element it was given to. Among what an element is given may be a signal
or a computed that answers rules: the element is described with them where
they stand, and a tree mounts it with the ones there are now.

A matching rule is as if its declarations were written on the element,
beneath the element's own keywords: sorted by the element's kind as the
element's are, and read by the same readers. Among matching rules the
more specific wins, then the rule of the stylesheet given nearer the element,
then the later rule. ``None`` takes a name back from the rules weaker
than the one that states it; on the element it says nothing, and what the
rules state shows. What an element reads when it is written, a rule
reads when it is written, so a wrong one is refused there, naming the
selector; a value an element reads only when painted, such as an image's
``object_fit``, is refused when painted, as the element's is. What an element
is given beside its declarations, such as its ``key``, is refused by a
rule, saying what it is. So is how a text is broken, by a rule that names
``text``; one that names no kind may match an element that declares such a
name, and is refused where it matches a text.

``:hover`` and ``:active`` match a thing of a sketch that is a function, while
the pointer is over it or pressed on it: the tree is told by what hands events
on, and states the thing anew where that matches other rules.

Matching costs a lookup, never a scan: a stylesheet is indexed once by the
classes, kinds and ``:root`` its selectors name, and what an element's
kind, classes and rootness match is kept while the same stylesheets are in
force, up to a bound. A stylesheet built anew but equal to the one in force is
not indexed again.
"""

from __future__ import annotations

from itertools import groupby
from types import MappingProxyType
from typing import Iterable, Iterator, Mapping, Unpack

from sigil._reports import first_of, warn
from sigil.signals import owner as owners
from . import border, covering, following, handlers, naming, shorthand, style, transition
from ._declared import RuleDeclarations
from .asked import changeable, live
from .clean import same
from .held import held
from .kept import Kept
from .selector import Compound, parsed
from .variable import UNSET, holds

__all__ = ["Matched", "Rule", "Scope", "Stylesheet", "given", "present", "rule", "within"]

class Rule:
    """A selector and the declarations it states for every element it matches.

    ``selector`` is the text as written; ``declared`` the declarations,
    each held and read as an element holds and reads it when it is
    written. A name stated as ``None`` is taken back from the rules weaker
    than this one, and is not among them. A rule is a value: two written
    alike are equal, and neither changes.
    """

    __slots__ = ("selector", "declared", "_taken", "_compounds", "_changeable", "_site")

    def __init__(self, selector: str, /, **declared: Unpack[RuleDeclarations]):
        compounds = parsed(selector)
        read = {}
        try:
            declared = shorthand.expanded(declared)
        except (TypeError, ValueError) as problem:
            raise type(problem)(f"in the rule '{selector}': {problem}") from None
        for name, value in declared.items():
            if name in style._GIVEN:
                raise TypeError(f"in the rule '{selector}': '{name}' is given to an element itself, "
                                f"not a declaration a rule states: {style._GIVEN[name]}")
            if callable(value) and (word := handlers.meant(name) or handlers.way(name)) is not None:
                raise TypeError(f"in the rule '{selector}': '{name}' is no declaration, and a rule states no handler: "
                                + (f"give an element itself '{word}'" if word in handlers.NAMES else word))
            if value is None:
                continue
            if following.holds(value):
                raise TypeError(f"in the rule '{selector}': '{name}' takes a value that stays as it is, not {value!r}: "
                                f"have the rule take a variable, var('...'), and give the variable the signal where an "
                                f"element states its 'variables'")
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
        # Where it was written, for a report of what only a layout refuses of it.
        object.__setattr__(self, "_site", owners.nearest())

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


def rule(selector: str, /, **declared: Unpack[RuleDeclarations]) -> Rule:
    """A :class:`Rule`: CSS selector text and the declarations an element takes, as flat keywords."""
    return Rule(selector, **declared)


class Stylesheet:
    """Rules in order, read as one list however they were given.

    ``Stylesheet(*rules)`` takes rules, stylesheets and lists of either,
    flattened in the order given; ``None`` among them is none. A stylesheet
    is a value: two holding equal rules in the same order are equal, and
    neither changes, so one that follows a signal is given to an element as
    a list with the signal in it.
    """

    __slots__ = ("rules", "states", "_index", "_changeable")

    def __init__(self, *rules):
        rules = tuple(_flattened(rules))
        for each in rules:
            if each.__class__ in following.FOLLOWED:
                raise TypeError(f"a Stylesheet is a value that stays as it is, and does not follow "
                                f"{following.brief(each)}: give the element a list, stylesheet=[..., computed(...)]")
        self._hold(rules)

    def _hold(self, rules: tuple[Rule, ...]) -> "Stylesheet":
        object.__setattr__(self, "rules", rules)
        # The states of a thing its selectors name, such as "hover".
        object.__setattr__(self, "states", frozenset(
            state for each in rules for compound in each._compounds for state in compound.states))
        object.__setattr__(self, "_index", None)
        # The rules that state a maker or a function that may answer otherwise than one equal to it.
        object.__setattr__(self, "_changeable", tuple(each for each in rules if each._changeable))
        return self

    def __setattr__(self, name, value):
        raise AttributeError("a stylesheet is a value and does not change: make another")

    def __delattr__(self, name):
        raise AttributeError("a stylesheet is a value and does not change: make another")

    def __eq__(self, other) -> bool:
        return isinstance(other, Stylesheet) and (self is other or self.rules == other.rules)

    __hash__ = None

    def __iter__(self) -> Iterator[Rule]:
        return iter(self.rules)

    def __len__(self) -> int:
        return len(self.rules)

    def __repr__(self) -> str:
        return f"Stylesheet({', '.join(repr(each) for each in self.rules)})"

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
            _warn_of_misspelt(each)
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


def _warn_of_misspelt(rule: Rule) -> None:
    """Warns of a name in a rule that is like one that some element or layout declares, where none declares that itself.

    It is asked as the rules come into force, so that a rule that matches
    nothing yet is told of too. It is no refusal, since a kind that
    declares such a name may be made later; an element that is matched and
    does not declare it refuses it.
    """
    found = [f"{where}'{name}' is not something an element declares: did you mean '{near}'?"
             for where, stated in (("", rule.declared), *((f"'{moment}': ", rule.declared.get(moment, {}))
                                                          for moment in ("starting_style", "ending_style")))
             for name, near in naming.misspelt(stated).items()]
    if found and first_of(rule._site):
        warn(f"in the rule '{rule.selector}': {' '.join(found)}", rule._site, "the rule is written here")


def _flattened(given: Iterable) -> Iterator:
    """The rules in what a stylesheet is given, and each signal and computed as it is, in order."""
    for each in given:
        if isinstance(each, Rule) or each.__class__ in following.FOLLOWED:
            yield each
        elif isinstance(each, Stylesheet):
            yield from each.rules
        elif isinstance(each, Iterable) and not isinstance(each, (str, bytes)):
            yield from _flattened(each)
        elif each is not None:
            wrap = (": to have what a function answers followed wrap it, computed(...)" if callable(each)
                    else ": None stands for no rules" if each is False else "")
            raise TypeError(f"a stylesheet holds rules and stylesheets, such as rule('.title', font_size=32), "
                            f"not {each!r}{wrap}")


def given(stylesheet) -> Stylesheet | tuple | None:
    """What an element's ``stylesheet=`` was given, as one: a stylesheet, a rule, or an iterable of these, of ``None``
    and of signals and computeds.

    With a signal or a computed among it, it is a tuple of those and of
    stylesheets that hold the rules between them, in order.
    """
    if stylesheet is None or isinstance(stylesheet, Stylesheet):
        return stylesheet
    parts = tuple(_flattened((stylesheet,)))
    if following.FOLLOWED.isdisjoint(map(type, parts)):
        return object.__new__(Stylesheet)._hold(parts)
    return tuple(each for live, run in groupby(parts, lambda part: part.__class__ in following.FOLLOWED)
                 for each in (run if live else (Stylesheet(run),)))


def present(parts: tuple, values: Mapping) -> Stylesheet | None:
    """The stylesheet that ``parts``, as :func:`given` answers them, come to with ``values`` for the signals; ``None`` for no rule."""
    stylesheets = []
    for part in parts:
        if part.__class__ in following.FOLLOWED:
            _refuse_iterators(values[part])
            part = given(values[part])
        if part:
            stylesheets.append(part)
    # The very one where it is alone, so that it is indexed once however often it comes and goes.
    return None if not stylesheets else stylesheets[0] if len(stylesheets) == 1 else Stylesheet(*stylesheets)


def _refuse_iterators(value) -> None:
    """Refuses an iterator in what a signal holds, whose rules would be there once and gone when they are next read."""
    if isinstance(value, Iterator):
        raise TypeError(f"a signal or a computed that is a stylesheet holds rules that can be read again, not {value!r}: "
                        f"answer a list, such as [*rules]")
    if isinstance(value, (list, tuple)):
        for each in value:
            _refuse_iterators(each)


class Matched:
    """The rules that match one kind of element carrying some classes, and what they state for it.

    ``rules`` are weakest first. ``settings``, ``own`` and ``inherited``
    are their declarations merged in that order and sorted by the kind as
    an element's are; ``relative`` is whether one of the own or inherited
    holds an em or a rem, and ``varies`` whether one of any states or
    takes a variable. ``asked`` tells apart the makers and functions among
    them, where one may answer otherwise than one equal to it. ``states`` are
    those of the element, of the ones the rules in force name.
    """

    __slots__ = ("rules", "settings", "own", "inherited", "relative", "varies", "asked", "states")

    def __init__(self, rules: tuple[Rule, ...], kind, states: frozenset[str] = frozenset()):
        self.rules, self.asked, self.states = rules, None, states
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

        The element itself when no rule matches.
        """
        if not self.rules:
            return element
        settings = covering.overlaid(self.settings, element._settings)
        own = style.overlaid(self.own, element._own)
        inherited = style.overlaid(self.inherited, element._inherited)
        return element._stated(border.settled(settings, own), own, inherited, self.relative,
                               self.varies or element._varies, self.asked)

    def deciding(self, element) -> Iterator[tuple[Rule, str, dict]]:
        """Each rule, strongest first, with where in it the layout settings it decides for ``element`` are, and those settings.

        Those are the ones nothing over it states: what the element is
        stated with, and then what it starts from and what it ends as.
        """
        yield from self._decided(element._settings, [(each, f"in the rule '{each.selector}'", each.declared)
                                                     for each in reversed(self.rules)], element.kind)
        for moment in ("starting_style", "ending_style"):
            yield from self._decided(element._own.get(moment, ()), [
                (each, f"in the rule '{each.selector}': '{moment}'", each.declared[moment])
                for each in reversed(self.rules) if moment in each.declared], element.kind)

    @staticmethod
    def _decided(over, levels: list[tuple[Rule, str, dict]], kind) -> Iterator[tuple[Rule, str, dict]]:
        """The layout settings each of ``levels``, strongest first, decides under what states the names ``over`` them."""
        taken = {each for name in over for each in covering.covered(name)}
        for each, where, stated in levels:
            decided = {name: value for name, value in stated.items() if name not in taken}
            taken.update(side for name in decided for side in covering.covered(name))
            # What takes a variable is no setting until it is bound, and what is taken back is none.
            decided = style.declarations(kind, {name: value for name, value in decided.items()
                                                if value is not UNSET and not holds(value)}, reading=False)[0]
            if decided:
                yield each, where, decided


#: What an element is matched by where no stylesheet is in force.
UNMATCHED = Matched((), None)

# How many kinds of element, each carrying its classes, a scope keeps
# what they match for, so classes made from data, new each frame, do not
# grow a scope without end.
_KEPT = 1024


class Scope:
    """The stylesheets in force at an element: the one given to ``holder``, within those in force where it is.

    ``depth`` counts the stylesheets outside this one, so a stylesheet given
    nearer an element is deeper. What each kind of element, carrying each
    set of classes, as the holder or not, matches here is kept for as long as
    the scope is in force, up to a bound. ``asked`` tells apart the makers
    and functions the stylesheet's rules state, as they were when it came
    into force.
    """

    __slots__ = ("outer", "stylesheet", "holder", "depth", "asked", "states", "_matched")

    def __init__(self, outer: "Scope | None", stylesheet: Stylesheet, holder):
        self.outer = outer
        self.stylesheet = stylesheet
        self.holder = holder
        self.depth = 0 if outer is None else outer.depth + 1
        self.asked = stylesheet._live() if stylesheet._changeable else None
        # The states of a thing that a rule in force here names.
        self.states = stylesheet.states if outer is None else stylesheet.states | outer.states
        self._matched = Kept(_KEPT)

    def matched(self, kind, classes: frozenset[str], root: bool, states: frozenset[str] = frozenset()) -> Matched:
        """What an element of ``kind`` carrying ``classes`` matches; ``root`` if it is the holder of this scope.

        ``states`` are those it is in, of the ones named here.
        """
        key = (kind, classes, root, states)
        found = self._matched[key]
        if found is None:
            found = Matched(self._rules(kind.name, classes, root, states), kind, states)
            self._matched.put(key, found)
        return found

    def _rules(self, kind: str, classes: frozenset[str], root: bool, states: frozenset[str]) -> tuple[Rule, ...]:
        # Each matching rule by where it is, with the weight of the most specific alternative that matched.
        weighed: dict[tuple[int, int], tuple[tuple[int, int], Rule]] = {}
        scope = self
        while scope is not None:
            here = root and scope is self
            for order, each, compound in scope.stylesheet._candidates(kind, classes, here):
                if compound.matches(kind, classes, here, states):
                    place = (scope.depth, order)
                    if place not in weighed or weighed[place][0] < compound.weight:
                        weighed[place] = (compound.weight, each)
            scope = scope.outer
        ordered = sorted(weighed.items(), key=lambda item: (item[1][0], item[0]))
        return tuple(each for _, (_, each) in ordered)


def within(outer: Scope | None, stylesheet: Stylesheet, holder, previous: Scope | None) -> Scope:
    """The scope ``stylesheet`` given to ``holder`` makes inside ``outer``, kept from ``previous`` where nothing changed.

    ``previous`` is what was in force at the holder before. When it is the
    holder's own and its stylesheet is the same or equal, it is kept, with
    what it matched if ``outer`` is the same too, so a stylesheet built anew
    each frame is not indexed again. A stylesheet with a rule whose function
    may answer otherwise than it did is another, though the two are equal.
    """
    if (previous is None or previous.holder is not holder or not (
            previous.stylesheet is stylesheet or previous.stylesheet == stylesheet)
            or stylesheet._changeable and not same(previous.asked, stylesheet._live())):
        return Scope(outer, stylesheet, holder)
    if previous.outer is outer:
        return previous
    return Scope(outer, previous.stylesheet, holder)
