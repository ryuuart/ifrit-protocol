"""The tree: where descriptions are mounted, and from where they are painted.

A :class:`Tree` is a reconciler. It keeps one :class:`Placed` for
every element of the last description, and describing again changes only
what differs: a child with a key is the same child wherever it moves, one
without is the next of its kind, and what is no longer described is let
go, at once or when it has changed to what it states for its leaving. An
element is a value, so one equal to the element mounted, under what the
element it is in passed down before, is passed over with everything in
it, and one equal in all but what it holds is not stated again. A child
that is a signal or a computed is a stretch of children of its own, and is
the only thing looked at when its value changes. What
an element states takes time to change, the tree changes as it is told the
time, which is the time of each frame it is painted in. It decides nothing
else. Where each element stands it asks of its
:class:`~sigil.elements.Layout`, and only when something the layout reads
changed; what an element is, it asks of the element's
:class:`~sigil.elements.Kind`; and what is to be painted of it, and all that
is as it was when last painted, is :mod:`~sigil.elements.drawing`'s.
"""

from __future__ import annotations

import dataclasses
import math
from contextlib import suppress
from functools import partial
from typing import Iterable, Iterator
from weakref import ref

from sigil import _native
from sigil import text as typesetting
from sigil import _length as lengths
from sigil._reports import Raised, about, begins, beside, blame, blame_made, is_blamed, unfollowed
from sigil.arrange import Rectangle
from sigil.draw import Graphics
from sigil.painter import Painter
from sigil.reconcile import pair
from sigil.signals import Watcher, signal
from sigil.signals import owner as owners
from . import clean, decorating, measuring, observed
from . import outline as outlines
from . import paint as painting
from . import slots
from . import stylesheet as stylesheets
from . import span as spans
from . import style
from . import textures
from . import transform as transforming
from . import transition as transitions
from .asked import changeable
from .border import JOINED, SIDES
from .change import Change, LeftOut, Opening, Refused
from .changing import Changing, Values
from .containing import depth
from .counts import Counts
from .drawing import Drawing
from .element import Element, _box, _Following as _Followed, opened
from .following import FOLLOWED, Following, brief, failed, refusal, refused
from .ink import CURRENT
from .keyed import Keyed
from .kind import TEXT
from .layout import BoxLayout, Layout
from .placed import Place, Placed
from .slots import Stretch
from .style import INHERITED, ROOT
from .thing import Thing

__all__ = ["Tree"]


class Tree:
    """A surface ``width`` by ``height`` that a description is mounted on, laid out in and painted from.

    ``layout`` is what places the elements, a
    :class:`~sigil.elements.Layout`; with none it is a
    :class:`~sigil.elements.BoxLayout`, CSS's boxes. ``declared`` are
    declarations of the surface itself, which is a box holding the
    described elements: its ``background``, the ``color`` and type
    everything is set in unless it says otherwise, and whatever settings the
    layout takes, such as a box layout's ``padding``. Its size is the tree's,
    and the ``font_size`` of its type is what a length in rems is times.
    ``stylesheet`` among them is a :class:`~sigil.elements.Stylesheet`, or
    rules and stylesheets, that applies to everything described; ``:root``
    in it is the surface, whose own declarations are these, so they win over
    it.
    """

    def __init__(self, width: float, height: float, *, layout: Layout | None = None, **declared):
        self.width = float(width)
        self.height = float(height)
        self.layout = BoxLayout() if layout is None else layout
        taken = sorted(style.TAKEN & self.layout.settings().keys())
        if taken:
            raise TypeError(f"{type(self.layout).__name__} names a setting {', '.join(taken)}, which every element "
                            f"already declares for its painting or its text or is given itself, so nothing stated by "
                            f"that name would reach the layout: the setting needs another name")
        # Whether what an element does not state for the layout holds an em or a rem.
        self._relative = any(map(lengths.unresolved, self.layout._unstated().values()))
        # Refused here, where they were written, if the layout does not take them.
        surface = _box(**declared)
        if surface.__class__ is _Followed:
            source, names = next(iter(surface._followed().items()))
            raise TypeError(f"'{next(iter(names))}' is stated of a tree's surface, which stays as it was made, and does "
                            f"not follow {brief(source)}: give the signal to the outermost element described")
        matched = (stylesheets.UNMATCHED if surface.stylesheet is None
                   else stylesheets.Scope(None, surface.stylesheet, None).matched(surface.kind, surface.classes, True))
        styled = matched.styled(surface)._bound(ROOT["variables"])
        *_, self._size, _ = _resolved(styled, ROOT, None)
        _read(self.layout, surface, styled, matched, (self._size, self._size))
        # The stylesheet as read, so every description is given the same one.
        self._declared = declared if surface.stylesheet is None else {**declared, "stylesheet": surface.stylesheet}
        # The size of the root's type: what a rem is times. The root is
        # described with the same declarations every time, so a render
        # starts from this, and only restating the root changes it.
        self._rem = self._size
        self._root: Placed | None = None
        self._mounted: dict[int, Placed] = {}
        # The mounted elements by their keys, those leaving left out.
        self._keyed = Keyed()
        # The time last told, in seconds, or ``None`` before the first.
        self._time: float | None = None
        # The elements with something held or changing, or leaving; and
        # whether one of them waits for the time to begin.
        self._moving: dict[Placed, None] = {}
        self._waiting = False
        # Whether an element's change is being passed down to what is in it.
        self._following = False
        # The elements whose offset was set since the last render.
        self._offsets: set[Placed] = set()
        # The elements mounted since the layout last arranged, which are
        # worked out on the surface whatever it answers.
        self._unlocated: dict[Placed, None] = {}
        # The elements of a measured kind that says they are volatile, whose
        # content may be another size with nothing about them changed.
        self._watched: set[Placed] = set()
        # Whether an element was stated whose ``ending_style`` takes it out of
        # the flow, which stands then where it was last laid out.
        self._pins = False
        # The signals told of since what follows them, an element or a
        # stretch of one's children, was last brought up to them, by that.
        self._heard: dict[Placed | Stretch, dict] = {}
        # What was refused when it was last brought up, and shows what it did
        # before. Anything else that changes may mend it, so it is read again
        # with whatever is.
        self._refused: dict[Placed | Stretch, Refused] = {}
        # The change being taken, until it is accepted or refused.
        self._change: Change | None = None
        # The elements that hold others, or in another order, and were not
        # put in it yet, each with what it holds, or with ``None`` where that
        # falls into stretches.
        self._unordered: dict[Placed, list[Placed] | None] = {}
        # The elements asked to be measured anew where that is still to be done.
        self._marked: dict[Placed, None] = {}
        # The things that were assigned to since each was last stated.
        self._written: dict[Thing, None] = {}
        # The things that were given another place than they had, each with
        # that one, which nothing may stand in once the change is done.
        self._moved: list[tuple[Thing, Placed]] = []
        # The elements mounted since the time was last told, where drawings are followed: no picture has shown them, so
        # what is stated of them otherwise is no change from anything, and takes no time.
        self._unshown: set[Placed] = set()
        # Whether something the layout reads changed since it last arranged:
        # ``True``, or ``_HEARD`` where nothing but a live value may have.
        self._stale: bool | object = True
        # The fonts there were when text was last known to be set in those there are.
        self._fonts = typesetting._revision()
        # Whether the layout answers a statement as this package's own do,
        # which read nothing of what an element shows: worked out in a render
        # when it is first asked, and ``None`` from one render to the next.
        self._wordless: bool | None = None
        self._counts = Counts()
        # What was painted of each element, and what is another since.
        self._drawing = Drawing(self)
        # What one live paint leaves the next; and what the last came to: the
        # picture it showed, that with parts of it shown from textures, and
        # those parts by name.
        self._run = textures.Run()
        self._live: tuple[_native.Picture, _native.Picture, dict] | None = None
        # The tree of its own an element is measured on, once one was asked for.
        self._measuring: Tree | None = None
        # Whether what is volatile is being asked what its size depends on.
        self._watching = False
        # Whether a thing is mounted here as the value it is now, and goes on standing where it does, as in a tree that
        # only measures.
        self._borrows = False
        # What the one box an element is measured in hands down to it, where that is what a standing element does.
        self._handed: tuple | None = None
        # Whether a function that draws what an element shows is asked again only once something it read has changed,
        # as in the tree of a sketch that is a function, and not in every paint.
        self._follows_drawings = False
        # What is kept for the sketch that is a function whose tree this is, where the bounds it follows are.
        self._work: owners.Work | None = None
        # The component whose body made the tree, where one did.
        self._made_by: ref[owners.Owner] | None = None
        if owners._place is owners.BODY and owners._owner is not None:
            owners._owner.work.trees.add(self)
            self._made_by = ref(owners._owner)
        # What the tree is in the middle of, a key of ``_INSIDE``, while it
        # renders, lays out or paints; else ``None``.
        self._busy: str | None = None
        self.layout._serve(self)

    @property
    def counts(self) -> Counts:
        """The work the tree did since it was made, as a :class:`~sigil.elements.Counts`.

        Each count only goes up: read them before and after, and the
        difference is the work done in between.
        """
        counts, drawing = self._counts, self._drawing
        return dataclasses.replace(counts, recorded=counts.recorded + drawing.recorded, kept=counts.kept + drawing.kept)

    def resize(self, width: float, height: float) -> None:
        width, height = float(width), float(height)
        if (width, height) != (self.width, self.height):
            self.width, self.height = width, height
            self._stale = True
            self._drawing.resized()

    # -- description to what is mounted ------------------------------------------

    def render(self, description) -> None:
        """Makes what is mounted match a description, changing only what differs.

        An element equal to the one mounted where it falls, under the same
        type, colour, stylesheets and rem as before, is passed over with
        everything in it, and one equal in all but what it holds is not
        stated again. Every offset set since the last render is set back.

        An element of a measured kind that says it is volatile, such as an
        image of a maker, is asked what the size of its content depends on
        at every render, stated or not, and at every paint.

        One given a signal or a computed is mounted with its present value.
        A write to it states that element again, and nothing else, before the
        tree next lays out or paints or is told the time. One that is a
        child, or the description itself, is the elements its value is, and
        a write brings those up to what it is then, and nothing beside them.

        A render that raises, whatever raised (the description, the
        layout, a kind), leaves nothing mounted: the next description
        starts the tree afresh. A render asked for from inside the tree's
        own render, layout or painting is refused and changes nothing.
        """
        self._refuse_while_busy("Tree.render")
        if self._pins and self._stale:
            # What this description leaves out may be left standing where it is now.
            with suppress(Exception):
                self._lay_out()
        self._busy = "rendering"
        try:
            self._wordless = None
            surface = _box(description, **self._declared)
            self._rem = self._size
            # What was refused is not what its signal holds, so it is read again wherever this description comes to it.
            self._try_again()
            change = Change(False)
            while True:
                self._change = change
                root = self._reconcile(None, [] if self._root is None else [self._root], [surface], (ROOT, None, self._rem), 0)[0]
                if not change.left_out:
                    break
                # What was mounted is let go of, and all of it described once more without the rows that were refused.
                self._let_go(RuntimeError("it is described again"))
                self._rem = self._size
                change = Change(False, {**change.without, **change.left_out})
            self._root = root
            self._accept(change, self._decided(change))
            for thing, _ in self._standing_twice():
                raise thing._blamed(_twice(thing))
            for each, refused in self._refused.items():
                # Described as it is, so passed over: it is raised again, as a new tree would raise it.
                self._hear_again(each, refused.said)
                refused.said.clear()
            self._watch()
            for placed in self._offsets:
                if not clean.same(placed._offset, (0.0, 0.0)):
                    self._drawing.moved(placed)
                    placed._offset = (0.0, 0.0)
            self._offsets.clear()
        except BaseException as error:
            # Part of the description may be mounted and part not, and no
            # description stands for that, so everything is let go.
            self._let_go(error)
            raise
        finally:
            self._busy = self._change = None

    def _let_go(self, error: BaseException) -> None:
        """Lets go of everything mounted and everything the tree keeps of it, telling the layout of each.

        Each element is let go after everything in it. What the layout
        raises as it lets one go does not stop the rest, and is noted on
        ``error``, the reason they are let go.
        """
        # What stands on another tree too goes on standing there.
        self._standing_twice()
        if self._change is not None:
            # What was followed before the change and what it began to follow are held by no element now.
            for watcher in self._change.watching:
                watcher.close()
            for before, _ in self._change.followed:
                if before is not None:
                    before.close()
        mounted = self._mounted
        self._mounted, self._root, self._keyed, self._offsets, self._stale = {}, None, Keyed(), set(), True
        self._unlocated, self._watched, self._live, self._moving = {}, set(), None, {}
        self._counts = self.counts
        self._drawing.close()
        self._drawing = Drawing(self)
        for each in [*self._refused]:
            self._taken(each)
        self._heard, self._marked, self._unordered = {}, {}, {}
        self._written, self._moved, self._unshown = {}, [], set()
        # An element is mounted after the element it is in, so the latest mounted is let go first.
        for placed in reversed(mounted.values()):
            placed._released, placed._part, placed._past = True, None, None
            self._stood(placed, None)
            self._unfollow(placed, True)
            try:
                self.layout.released(placed)
            except BaseException as problem:
                error.add_note(f"letting go of {placed!r}, the layout raised {problem!r}")
            placed.parent = None

    def _blamed(self, error: Raised, placed: Placed | None) -> Raised:
        """An error of what an element states, with the line of the sketch that wrote it, or what it is in where it has none."""
        # One that comes with a change is not known by its thing before that stands.
        coming = {} if self._change is None else dict(self._change.standing)
        while placed is not None:
            thing = coming.get(placed) or placed._thing or placed._left
            if thing is not None:
                return thing._blamed(error)
            if is_blamed(blame_made(error, placed.element._site)):
                return error
            placed = placed.parent
        return error

    def _refuse_while_busy(self, called: str) -> None:
        """Refuses a call that changes what is mounted while the tree renders, lays out or paints."""
        if self._busy is not None:
            raise RuntimeError(f"'{called}' is called from inside {_INSIDE[self._busy]}: a tree is described "
                               f"between its renders, lay-outs and paints, never inside one")

    def _reconcile(self, parent: Placed | None, old: list, new, context: tuple, level: int, opens: bool = False,
                   row_key=None, returning: bool = False) -> list:
        """Pairs a list of described children with what is mounted, under what ``parent`` passes down.

        ``context`` is what it passes down: the type and colour in force in
        ``parent``, the stylesheets in force there, and the size a rem is
        times. Only what changed is stated. Each child is brought up to its
        description here and what it holds by :meth:`_describe_children`,
        two calls a level, so that a tree is described as deep as the
        interpreter's recursion allows. ``level`` is how many elements the
        children are in. ``opens`` says that some of either may be live, each
        of which :meth:`_opened` brings up to its value. ``row_key`` is what
        the one element described is known by where it states no key.

        Answered is what each child described is now. What else is to be
        done, letting go of what is no longer described among it, is noted
        in the change being taken, and is done by :meth:`_accept`. Until
        then what is mounted stands in the lists it stood in.

        An element no longer described that states an ``ending_style``
        stays among its siblings until it has changed to it. One with a
        key that is described again before then is the same element, and
        turns back from where it is; one without is looked for only with
        ``returning``, where the whole row it is in was on its way out.
        """
        change = self._change
        # Comparing an element with all it holds goes through what is in it,
        # and where it differs each of those is compared in turn. Below the
        # first levels only those at a level that is a power of two are
        # compared so, and the ones between are gone into, so what lies deep
        # is not compared once for every element it is in.
        whole = level < 5 or not level & (level - 1)
        if self._moving and any(placed._leaving for placed in old):
            old = ([placed for placed in old if not placed._leaving]
                   + [placed for placed in old if placed._leaving
                      and (returning or placed.__class__ is Stretch or placed.key is not None)])
        known_as = (old, new, lambda placed: _identity(placed.element), _identity)
        was, left = slots.paired(*known_as, returning) if opens else pair(*known_as)
        if left:
            change.gone += [placed for placed in left if not placed._leaving]
        result = []
        for element, placed in zip(new, was):
            first = placed is None
            if opens and element.__class__ in FOLLOWED:
                result.append(self._opened(parent, placed, element, context, level, returning=returning))
                continue
            thing = None
            if element.__class__ is Thing and self._borrows:
                element = element._settled()
            elif element.__class__ is Thing:
                thing = element
                if first or placed._thing is not thing:
                    element = thing._settled()
                else:
                    # What was assigned to it is stated by itself.
                    element = thing._element
                    if (not placed._leaving and placed not in self._refused
                            and _unchanged(placed._context, context)):
                        result.append(placed)
                        continue
            if first:
                placed = Placed(self, element, parent)
                if thing is not None:
                    change.standing.append((placed, thing))
                placed._row_key = row_key
                if element.__class__ is _Followed:
                    element = self._follow(placed, element)
                    placed.element, placed.own, placed.shows = element, element._own, element.content
                self._mounted[id(placed)] = placed
                self._keyed.add(placed)
                self._unlocated[placed] = None
                if self._follows_drawings:
                    self._unshown.add(placed)
                self._drawing.mount(placed)
                change.mounted.append(placed)
                self.layout.mounted(placed)
                self._state(placed, None, element, context)
            else:
                if thing is not placed._thing:
                    change.standing.append((placed, thing))
                before = placed.element
                reached = not _unchanged(placed._context, context)
                if (not placed._leaving and not reached and not placed._altered and placed not in self._refused
                        and _described_as(placed, element, whole or not element.children)):
                    result.append(placed)
                    continue
                if change.returning:
                    self._note(placed, change)
                if placed._leaving:
                    if element.__class__ is _Followed:
                        element = self._follow(placed, element)
                    placed._leaving, placed._pinned, placed.element = False, {}, element
                    for each in self._walk(placed):
                        self._keyed.add(each)
                        self._drawing.wake(each)
                    self._keyed.reordered()
                    self._state(placed, before, element, context)
                elif reached:
                    if element.__class__ is _Followed or placed._following is not None:
                        element = self._follow(placed, element)
                    placed.element = element
                    self._state(placed, before, element, context)
                elif element.kind is TEXT and self._reworded(placed, before, element):
                    pass
                elif before._alike(element):
                    # Nothing it states changed and nothing that reaches it
                    # did, so it is not stated. The equal element is its
                    # description now, and what it held of the one before as
                    # that one wrote it, it holds of this one.
                    placed.element = element
                    if placed.own is before._own:
                        placed.own = element._own
                    if placed.shows is before.content:
                        placed.shows = element.content
                    if placed._styled is before:
                        placed._styled = element
                elif (placed._following is not None and placed not in self._heard
                        and (still := placed._following.redescribed(element)) is not None):
                    # It follows what it did, whose values are stated as they change.
                    placed.element = still
                else:
                    if element.__class__ is _Followed or placed._following is not None:
                        element = self._follow(placed, element)
                    placed.element = element
                    self._state(placed, before, element, context)
            self._describe_children(placed, element, level, first)
            result.append(placed)
        return result

    def _opened(self, owner: Placed, stretch: Stretch | None, source, context: tuple, level: int,
                trimming: bool = False, returning: bool = False) -> Stretch:
        """Brings the children of ``owner`` that a live child stands for up to its value, and answers their stretch.

        ``stretch`` is what the live child was, or ``None`` for one that is
        new. It is read where it was told of since or follows another
        source. With ``trimming`` nothing about the owner is another, so of
        what the value holds only the items that are not the very ones held
        are paired, as :func:`~sigil.elements.slots.alike` tells them. What
        was set on an element of the stretch lasts until it is read again,
        as what is set on any lasts until it is described again. A row that
        was on its way out turns back with all it held then, and with
        ``returning`` so does any live child that was, which is in such a row.

        A row that holds nothing yet, or no more, or that comes back with one
        it is in, and that something in is refused for, is noted as left out,
        for the change to be taken up again without it. The rows after it are gone into all the same, so that all
        such are known by then.
        """
        change = self._change
        first = stretch is None
        if first:
            stretch = Stretch(owner)
        returning = stretch._leaving and (returning or slots.is_row(source))
        watcher, value, heard = stretch.watcher, stretch.value, self._heard.pop(stretch, None)
        around = change.turning
        change.turning = around or returning
        may_be_left_out = not trimming and slots.is_kept_row(source) and (change.turning or value is stretch)
        begun = len(change.awaited)
        if heard is not None:
            change.heard.append((stretch, heard))
        try:
            if watcher is None or stretch.source is not source:
                watcher = Watcher(source, partial(self._hear, stretch, source))
                change.watching.append(watcher)
                change.awaited.append(source)
                heard = {source: None}
            if source in change.without:
                # Its own, so that whatever is read next is another.
                value = stretch
            elif heard is not None:
                try:
                    value = watcher.read()
                except Exception as problem:
                    change.named = self._blamed(failed(_standing_in(owner, source), problem), owner)
                    raise change.named
            items = () if source in change.without else stretch.items if value is stretch.value else opened(value)
            held = stretch.held
            if trimming:
                standing = [each for each in held if not each._leaving]
                start, end, staying = slots.alike(stretch.items, items, standing, owner._altered, self._heard)
                last, stays = len(standing) - end, set(staying)
                between = [each for each in standing[start:last] if each not in stays] + [
                    each for each in held if each._leaving]
                coming = [item for item, stands in zip(items[start:len(items) - end], staying) if stands is None]
                self._counts.paired += max(len(between), len(coming))
                paired = iter(self._reconcile(owner, between, coming, context, level, True, slots.row_key(source, items)))
                result = [*standing[:start], *(next(paired) if stands is None else stands for stands in staying),
                          *standing[last:]]
            else:
                if not first:
                    self._counts.paired += max(len(held), len(items))
                result = self._reconcile(owner, held, items, context, level, True, slots.row_key(source, items), returning)
        except (RecursionError, MemoryError):
            raise
        except Exception as problem:
            named = problem
            if problem is not change.named:
                # An error that comes from further in says already which live child it is of.
                named = change.named = self._blamed(_in_a_child(owner, source, problem), owner)
                named.__cause__ = problem
            if may_be_left_out:
                change.left_out[source] = LeftOut(named, tuple(change.awaited[begun:]))
                return stretch
            if named is problem:
                raise
            raise named from problem
        finally:
            change.turning = around
        if result != held:
            change.levels.append((stretch, held, result))
        change.openings.append(Opening(stretch, source, watcher, value, items))
        return stretch

    def _reworded(self, placed: Placed, before: Element, element: Element) -> bool:
        """States an element again of which only the words are others, or answers ``False`` and does nothing.

        Such an element is a plain text, under what reached it before, that
        shows one string and is described with another. The rules that match
        it, its type, its paint and its settings are read from neither, so
        each stays as it is, and what stating it in full would do is done
        here at once: it shows the string, and is measured and painted anew.
        Not one that is live, that has been in a transition, that states a
        stylesheet, a function or a maker, or that sends its text into a
        flow or shows one; and none under a layout with a ``stated`` of its
        own.
        """
        if self._wordless is None:
            self._wordless = getattr(self.layout.stated, "__func__", None) in (Layout.stated, BoxLayout.stated)
        words = element.content
        if (words.__class__ is not str or before.content.__class__ is not str or words == before.content
                or not self._wordless or placed._changing is not None
                # What an element is asked, or follows, is named here.
                or element._asked is not None or before._asked is not None
                or element.stylesheet is not None or before.stylesheet is not None
                or element.painters is not before.painters
                or getattr(placed.settings, "flow_into", None) is not None
                or getattr(placed.settings, "flow_from", None) is not None):
            return False
        try:
            if not ((element.classes is before.classes or element.classes == before.classes)
                    and (element.options is before.options or element.options == before.options)
                    and (element._declared is before._declared or element._declared == before._declared)
                    and (element._typed is before._typed or element._typed == before._typed)):
                return False
        except Exception:
            return False
        self._counts.stated += 1
        styled = placed._styled
        placed.element, placed.shows = element, words
        if placed.own is before._own:
            placed.own = element._own
        placed._styled = element if styled is before else element._stated(
            styled._settings, styled._own, styled._inherited, styled._unresolved, styled._varies, styled._asked)
        placed.depends, placed.state = (words, *placed.depends[1:]), {}
        self.layout.remeasure(placed)
        self._stale = True
        self._drawing.mark(placed, _native.Tree.CONTENT)
        return True

    # -- the end of a change -------------------------------------------------------

    def _note(self, placed: Placed, change: Change) -> None:
        change.note(placed, placed in self._watched, placed in self._moving)

    def _decided(self, change: Change) -> tuple[list[Placed], list[Placed]]:
        """States what a change has leave, and answers those elements and the ones to let go at once.

        It is the last of a change that may be refused. What leaves already
        is stated again too where what reaches it is another. It keeps
        nothing that is described from showing: where it cannot be stated so
        it goes at once.
        """
        leaving, gone = [], []
        for each in change.gone:
            # Of a component that has ended already nothing is left to be seen.
            ended = each.__class__ is Stretch and slots.is_kept_row(each.source) and each.source._made.owner.has_ended
            for placed in slots.flat((each,)):
                if ended or not placed._leaving:
                    if change.returning:
                        self._note(placed, change)
                    (gone if ended or not self._leave(placed, change) else leaving).append(placed)
        if self._moving:
            dropped, at_once = {each for each in change.gone if each.__class__ is Stretch}, set(gone)
            for holder, before, _ in change.levels:
                context = self._context_of(holder.owner if holder.__class__ is Stretch else holder)
                for placed in slots.leaving(before, dropped):
                    if placed not in at_once and not _unchanged(placed._context, context):
                        noted = change if change.returning else None
                        if noted is not None:
                            self._note(placed, noted)
                        try:
                            self._state(placed, placed.element, placed.element, context)
                            self._state_inside(placed, noted)
                        except (RecursionError, MemoryError):
                            raise
                        except Exception:
                            change.unfit.append(placed)
        return [placed for placed in leaving if placed not in change.unfit], gone

    def _accept(self, change: Change, decided: tuple[list[Placed], list[Placed]], waiting: Placed | None = None) -> None:
        """Has a change stand, nothing of which was refused: lets go of what is gone and puts the rest in order.

        The order of ``waiting`` is left to be sent, where more of what it
        holds is about to change.
        """
        leaving, gone = decided
        for each, _ in change.heard:
            self._taken(each)
        for before, following in change.followed:
            if before is not None:
                before.close(following)
        for stretch, source, watcher, value, items in change.openings:
            if stretch.watcher is not None and stretch.watcher is not watcher:
                stretch.watcher.close()
            stretch.show(source)
            stretch.watcher, stretch.value, stretch.items = watcher, value, items
            stretch._leaving = False
        for placed in leaving:
            # What it follows is no longer the sketch's to keep, so it leaves as it is. Each is to be looked at should
            # it be described again, when it follows what it is given then.
            for each in self._walk(placed):
                thing = each._thing
                self._stood(each, None)
                if thing is not None:
                    each._left, thing._last = thing, each
                self._unfollow(each)
                self._drawing.rest(each)
                each._altered, each._given = True, None
                self._keyed.remove(each)
        if gone:
            self._release(gone)
        for placed, thing in change.standing:
            self._stood(placed, None)
        for placed, thing in change.standing:
            self._stood(placed, thing)
        if change.unfit:
            self._unordered.update(self._parted([placed for placed in change.unfit if not placed._released]))
        dropped = [each for each in change.gone if each.__class__ is Stretch]
        if dropped:
            for stretch in slots.stretches(dropped):
                self._shut(stretch)
                stretch._leaving = True
            # Those that hold nothing on its way out are gone with this.
            staying = set(slots.without(dropped, set(gone)))
            for stretch in dropped:
                stretch._leaving = stretch in staying
        for holder, before, result in change.levels:
            held = slots.woven(before, result) if any(each._leaving for each in before) else result
            if holder.__class__ is Stretch:
                holder.held, owner, children = held, holder.owner, None
            else:
                owner, children = holder, held
                holder._held = None
                if any(each.__class__ is Stretch for each in held):
                    holder._held, children = held, None
            self._unordered[owner] = children
        for stretch, source, *_, items in change.openings:
            if slots.is_row(source):
                self._know(stretch, slots.row_key(source, items))
        if change.levels or leaving:
            self._keyed.reordered()
        self._put_in_order(waiting)
        for stretch, source, *_ in change.openings if change.without else ():
            if source in change.without:
                problem, awaited = change.without[source]
                self._refuse(stretch, {source: problem}, awaited)

    def _stood(self, placed: Placed, thing: Thing | None) -> None:
        """Has ``thing`` stand in a mounted element, or none, in place of the one that did or that was on its way out there."""
        left, before = placed._left, placed._thing
        if left is not None:
            placed._left = None
            if left._last is placed:
                left._last = None
        if before is not None and before._placed is placed:
            before._placed = None
            self._written.pop(before, None)
        placed._thing = thing
        if thing is not None:
            if thing._placed is not None:
                self._moved.append((thing, thing._placed))
            thing._placed = placed
            if thing._written:
                self._write(thing)

    def _standing_twice(self) -> list[tuple[Thing, list[Placed]]]:
        """Each thing that was given another place and stands in the one before still, with those it is not to stand in.

        It is of its first place again, so what is assigned to it goes there.
        """
        moved, self._moved = self._moved, []
        places: dict[Thing, dict[Placed, None]] = {}
        for thing, before in moved:
            places.setdefault(thing, {})[before] = None
        twice = []
        for thing, stood in places.items():
            if thing._placed is not None:
                stood[thing._placed] = None
            standing = [placed for placed in stood if placed._thing is thing and not placed._released]
            if standing and thing._placed is not standing[0]:
                thing._placed = standing[0]
                if thing._written:
                    standing[0]._tree._write(thing)
            if len(standing) > 1:
                twice.append((thing, standing[1:]))
        return twice

    def _refuse_second_places(self, said: dict) -> list[ValueError]:
        """Takes each thing that was given a second place out of that, and answers what was not ``said`` of it before.

        The live child that brought it shows the rest of its value, and is
        read again once anything has changed, since the thing may stand
        there when it has left the first place.
        """
        found: dict[Stretch, list[ValueError]] = {}
        for thing, seconds in self._standing_twice():
            for second in seconds:
                if second._released:
                    # Gone with another that was in the same element.
                    continue
                stretch, brought = _brought(second)
                place = [each for each in stretch.held if not each._leaving].index(brought)
                stretch.items = (*stretch.items[:place], *stretch.items[place + 1:])
                # Its own, so that whatever is read next is another.
                stretch.value = stretch
                self._take_out([brought])
                found.setdefault(stretch, []).append(thing._blamed(_twice(thing)))
        problems = []
        for stretch, (first, *others) in found.items():
            self._refuse(stretch, {stretch.source: first}, ())
            if str(first) not in said.get(stretch, {}).values():
                problems += self._unhanded(stretch, beside(first, others))
        return problems

    def _write(self, thing: Thing) -> None:
        """Notes that a thing is to be stated with what was assigned to it, before the tree next lays out or paints."""
        self._written[thing] = None
        if not self._stale:
            self._stale = _HEARD

    def _state_written(self) -> list[Exception]:
        """States each thing that was assigned to, and answers what was refused, which is let go of while the rest stands."""
        problems: list[Exception] = []
        for thing in list(self._written):
            self._written.pop(thing, None)
            placed = thing._placed
            if placed is None:
                continue
            standing, wanted = placed._described, thing._settled()
            refused = self._refused_of(placed, wanted)
            if refused is None:
                continue
            changes = _changes(standing, wanted)
            if len(changes) < 2:
                problems += self._unhanded(placed, refused)
            else:
                for change in changes:
                    changed = standing.replace(**change)
                    refused = self._refused_of(placed, changed)
                    if refused is None:
                        standing = changed
                    else:
                        problems += self._unhanded(placed, refused)
            thing._element = standing
        return problems

    def _component_of(self, each: Placed | Stretch) -> owners.Owner | None:
        """The component that an element or a live child stands in: that of the row it is in, else the one that made the tree."""
        holder = each.owner if each.__class__ is Stretch else each.parent
        while holder is not None:
            row = None if holder._held is None else slots.row_round(holder._held, each)
            if row is not None:
                return row._made.owner
            each, holder = holder, holder.parent
        return None if self._made_by is None else self._made_by()

    def _hand(self, each: Placed | Stretch, problem: Exception) -> bool:
        """Hands what is wrong with an element or a live child to the nearest error boundary round it, if there is one."""
        component = self._component_of(each)
        return component is not None and component.handed(problem)

    def _unhanded(self, each: Placed | Stretch, problem: Exception) -> list[Exception]:
        """What is wrong with an element or a live child in a list, to be raised, unless a boundary round it takes it."""
        return [] if self._hand(each, problem) else [problem]

    def _refused_of(self, placed: Placed, element: Element) -> Exception | None:
        """States a mounted element as ``element``, or answers why it is left as it was."""
        try:
            self._restate(placed, element)
        except Exception as problem:
            if self._root is None or isinstance(problem, (RecursionError, MemoryError)):
                raise
            return self._blamed(problem, placed)
        return None

    def _know(self, row: Stretch, key) -> None:
        """Has the elements of a row be known by its key, or by none where ``key`` is ``None``, as each states no other."""
        for placed in row.held:
            if placed.__class__ is Placed and not placed._leaving and placed._row_key is not key:
                self._keyed.remove(placed)
                placed._row_key = key
                self._keyed.add(placed)

    def _put_in_order(self, waiting: Placed | None = None) -> None:
        """Has each element that holds others now, or in another order, hold them, and tells whatever keeps an order."""
        try:
            for placed in [placed for placed in self._unordered if placed is not waiting]:
                children = self._unordered.pop(placed)
                if children is None:
                    children = slots.flat(placed._held)
                # Placed elements compare by identity, so this says whether any child is another or in another place.
                if children != placed.children:
                    placed.children = children
                    self._drawing.order(placed)
                    # Whatever is mounted or let go changes the children of the
                    # element it is in, so this is where the layout learns of it.
                    self.layout.ordered(placed)
                    self._keyed.reordered()
                    self._stale = True
        except BaseException as error:
            # The layout has part of the order and part not.
            self._let_go(error)
            raise

    def _put_back(self, change: Change, error: BaseException) -> None:
        """Has everything a refused change touched stand as it did, and lets go of what was mounted for it.

        Should the layout refuse to have that back too, everything is let go.
        """
        try:
            for watcher in change.watching:
                watcher.close()
            for before, following in change.followed:
                if following is not None:
                    following.close(before)
            mounted = set(change.mounted)
            self._drawing.release([placed for placed in change.mounted if placed.parent not in mounted])
            for placed in reversed(change.mounted):
                self._forgotten(placed)
            for placed, refused, remeasured, leaves, watched, moving in change.returned():
                if leaves:
                    for each in self._walk(placed):
                        self._keyed.remove(each)
                (self._watched.add if watched else self._watched.discard)(placed)
                if moving:
                    self._moving[placed] = None
                else:
                    self._moving.pop(placed, None)
                self.layout.stated(placed, refused)
                if remeasured:
                    self.layout.remeasure(placed)
                self._drawing.mark(placed, clean.EVERY)
                self._drawing.stated(placed)
                self._drawing.moved(placed)
            self._stale = True
        except BaseException as problem:
            error.add_note(f"having the tree back as it was, the layout raised {problem!r}, so everything is let go")
            self._let_go(error)

    def _leave(self, placed: Placed, change: Change) -> bool:
        """Has an element no longer described change to its ``ending_style``; ``False`` when nothing of it would.

        What it holds is stated under what of that shows at once. Nothing
        of it changes either where it cannot be stated so, as when a variable
        it takes is of another sort now, along with what stands in its place.
        """
        ending = placed._styled._own.get("ending_style")
        if ending is None:
            return False
        placed._leaving = True
        if ending.get("position") in ("absolute", "fixed"):
            placed._pinned = _pinned(placed, ending, self.layout.settings())
        try:
            self._state(placed, placed.element, placed.element, placed._context)
            if placed._changing is None or not placed._changing.under_way:
                return False
            self._state_inside(placed, change if change.returning else None)
        except (RecursionError, MemoryError):
            raise
        except Exception:
            placed._leaving = False
            return False
        return True

    # -- what follows a signal -----------------------------------------------------

    def _hear(self, follows: Placed | Stretch, source) -> None:
        """Notes, inside the write that did it, that a signal an element or a stretch follows may have changed."""
        refused = self._refused.get(follows)
        if refused is not None:
            refused.said.pop(source, None)
        self._heard.setdefault(follows, {})[source] = None
        if not self._stale:
            self._stale = _HEARD

    def _hear_again(self, follows: Placed | Stretch, heard) -> None:
        """Notes as told of what was read, or taken to be, and is to be read once more."""
        if not heard:
            return
        self._heard.setdefault(follows, {}).update(dict.fromkeys(heard))
        if not self._stale:
            self._stale = _HEARD

    def _try_again(self) -> None:
        """Has all that was refused be read with what the tree next brings up, since something is not as it was then."""
        for each, refused in self._refused.items():
            self._hear_again(each, refused.said)

    def _refuse(self, each: Placed | Stretch, problems: dict, awaited) -> None:
        """Notes what an element or a stretch was refused, by the signal, to be tried again once anything has changed.

        ``awaited`` are signals that the refused change had begun to follow.
        Nothing mounted follows those, so nobody else would tell of them.
        A list and a row are told too, for that to be known for as long as it
        is so.
        """
        self._taken(each)
        if each.__class__ is Stretch and each.source._made is not None and each.source._made.refuse is not None:
            each.source._made.refuse(each.number, next(iter(problems.values())))
        self._refused[each] = refused = Refused({source: str(problem) for source, problem in problems.items()}, [])
        for source in dict.fromkeys(awaited):
            watcher = Watcher(source, partial(self._hear_again, each, tuple(problems)))
            refused.awaited.append(watcher)
            with suppress(Exception):
                watcher.read()

    def _taken(self, each: Placed | Stretch) -> None:
        """Notes that nothing of an element or a stretch is refused any more."""
        refused = self._refused.pop(each, None)
        if refused is not None:
            refused.close()
            if each.__class__ is Stretch and each.source._made is not None and each.source._made.refuse is not None:
                each.source._made.refuse(each.number, None)

    def _follow(self, placed: Placed, element: Element) -> Element:
        """Has an element follow, once the change is accepted, the signals of ``element`` in place of its own, and
        answers the one to mount.

        That is ``element`` itself where it is given none. What
        both follow is read again only where it was told of since, and is
        then: the element is stated here, with values that belong together,
        and what it holds is described under them.
        """
        before, follows = placed._following, element.__class__ is _Followed
        if before is not None and follows and placed not in self._heard:
            still = before.redescribed(element)
            if still is not None:
                return still
        heard, following = self._heard.pop(placed, ()), None
        if heard:
            self._change.heard.append((placed, heard))
        if follows:
            if self._change.returning:
                self._change.awaited += element._followed()
            try:
                following = Following(element, before, partial(self._hear, placed), heard)
            except Exception as problem:
                raise self._blamed(problem, placed)
        if before is not None or follows:
            placed._following = following
            self._change.followed.append((before, following))
        return following.present if follows else element

    def _follows_now(self, placed: Placed, following: Following | None) -> None:
        """Has a mounted element follow what ``following`` does and nothing else, not even what it was told of before."""
        before, placed._following = placed._following, following
        if before is not None:
            before.close(following)
            if following is None:
                self._heard.pop(placed, None)
                self._taken(placed)

    def _unfollow(self, placed: Placed, gone: bool = False) -> None:
        """Has an element follow nothing any more, and nor its live children, of which nothing is shown where it is ``gone``."""
        if placed._following is not None:
            self._follows_now(placed, None)
        if placed._held is not None:
            for stretch in slots.stretches(placed._held):
                self._shut(stretch)
                if gone:
                    stretch.let_go()

    def _shut(self, stretch: Stretch) -> None:
        self._taken(stretch)
        if stretch.watcher is not None:
            stretch.watcher.close()
            stretch.watcher = None
        self._heard.pop(stretch, None)

    def _catch_up(self, elements: bool = True) -> None:
        """Brings each element and each live child told that what it follows may have changed up to it, once.

        Those nearest the root come first, so one in what is let go on the
        way is never read. What was refused before is among them. Then the
        elements marked are measured anew. With ``elements`` false only the
        live children are brought up, which say what elements there are, and
        the elements each of those is in, whose values reach what comes.

        One that is refused what it follows keeps what it had, and does not
        keep the others from showing what they follow. That is raised at the
        end, but for what was tried again only since something else changed,
        and is refused as it was.

        Asked for inside a write, by a watcher that is told of it, it is
        refused as any read is there, and everything is still to be read.
        """
        _WRITTEN.peek()
        if self._pins and any(each.__class__ is Stretch for each in self._heard):
            # What is no longer described may be left standing where it is now.
            with suppress(Exception):
                self._lay_out()
        busy, self._busy = self._busy, "following"
        problems: list[Exception] = []
        try:
            if self._written and elements:
                problems += self._state_written()
            if self._heard:
                self._try_again()
            said = {each: refused.said for each, refused in self._refused.items()}
            around = None if elements else _around(each.owner for each in self._heard if each.__class__ is Stretch)
            for each in self._nearest_first():
                if each.__class__ is Placed and around is not None and each not in around:
                    continue
                holding = each.owner if each.__class__ is Stretch else None
                if self._unordered and holding not in self._unordered:
                    self._put_in_order()
                if each in self._heard:
                    try:
                        if holding is None:
                            self._caught_up(each, self._heard.pop(each))
                        elif each.watcher is not None:
                            self._reopened(each)
                        else:
                            # One whose first change was refused.
                            del self._heard[each]
                    except (RecursionError, MemoryError):
                        raise
                    except Exception as problem:
                        if self._root is None:
                            raise
                        # A row that is left out was told so, and that is told for as long as it is.
                        if str(problem) not in said.get(each, {}).values() and not (
                                holding is not None and slots.is_kept_row(each.source)):
                            problems += self._unhanded(each, problem)
            self._put_in_order()
            if self._moved:
                problems += self._refuse_second_places(said)
            for placed in list(self._marked) if elements else ():
                del self._marked[placed]
                try:
                    self._remade(placed)
                except Exception as problem:
                    if not self._hand(placed, problem):
                        raise
                    self._marked.pop(placed, None)
        except BaseException as error:
            beside(error, problems)
            raise
        finally:
            if self._unordered:
                self._put_in_order()
            self._busy = busy
        if self._stale is _HEARD and not self._told():
            self._stale = False
        if problems:
            raise beside(problems[0], problems[1:])

    def _catch_up_children(self) -> None:
        """Has every element there is to be be mounted, and what is not to be let go, where a live child was told of."""
        if any(each.__class__ is Stretch for each in self._heard):
            self._catch_up(elements=False)

    def _told(self) -> bool:
        """Whether something is to be brought up: a signal was told of, a thing assigned to, or an element marked."""
        return bool(self._heard or self._marked or self._written)

    def _nearest_first(self) -> list[Placed | Stretch]:
        """What was told of, each after what it is in, the live children of one element one after the other."""
        owners: dict[Placed, int] = {}

        def nearness(each: Placed | Stretch) -> tuple[int, int, int]:
            if each.__class__ is Stretch:
                return (depth(each.owner), owners.setdefault(each.owner, len(owners) + 1), each.number)
            return (depth(each), 0, 0)
        return sorted(self._heard, key=nearness)

    def _reopened(self, stretch: Stretch) -> None:
        """Brings the children one live child stands for up to its value, or leaves everything as it was and raises."""
        owner, rem = stretch.owner, self._rem
        change = Change(True)
        try:
            while True:
                self._change = change
                self._opened(owner, stretch, stretch.source, self._context_of(owner), depth(owner) + 1, True)
                if not change.left_out:
                    break
                change = self._without_left_out(change, rem)
            decided = self._decided(change)
        except BaseException as problem:
            self._take_back(change, rem, problem)
            # What only cut the change short says nothing of the value, which is still to be read.
            if (not isinstance(problem, Exception) or isinstance(problem, (RecursionError, MemoryError))
                    or self._root is None):
                raise
            self._heard.pop(stretch, None)
            named = problem if problem is change.named else self._blamed(
                _in_a_child(owner, stretch.source, problem), owner)
            if named is not problem:
                named.__cause__ = problem
            self._refuse(stretch, {stretch.source: named}, change.awaited)
            if named is problem:
                raise
            raise named from problem
        finally:
            self._change = None
        self._settle(change, decided, owner)

    def _without_left_out(self, change: Change, rem: float) -> Change:
        """Takes back a change in which rows were refused, and answers the one to be taken up in its place."""
        problem = next(iter(change.left_out.values())).problem
        self._take_back(change, rem, problem)
        if self._root is None:
            raise problem
        return Change(True, {**change.without, **change.left_out})

    def _take_back(self, change: Change, rem: float, error: BaseException) -> None:
        """Leaves everything as it was before a refused change; what that had taken up to read is still to be read."""
        self._rem = rem
        self._put_back(change, error)
        if self._root is not None:
            for follows, heard in change.heard:
                self._hear_again(follows, heard)

    def _settle(self, change: Change, decided: tuple[list[Placed], list[Placed]], waiting: Placed | None = None) -> None:
        """Has a change stand as :meth:`_accept` does, or lets go of everything and raises."""
        try:
            self._accept(change, decided, waiting)
        except BaseException as error:
            self._let_go(error)
            raise

    def _refont(self) -> None:
        """Marks every element, a font having been registered since any was measured: its text may be set in another face."""
        self._fonts = typesetting._revision()
        for placed in self._mounted.values():
            self._remeasure(placed)

    def _remade(self, placed: Placed) -> None:
        """Has a marked element's content measured anew, and it painted anew."""
        if placed.element.kind.measured:
            try:
                self._measured(placed, True)
            except BaseException:
                self._marked[placed] = None
                raise
        placed.repaint()

    def _renew(self) -> None:
        """Has every element placed and drawn anew, since code of a sketch that does either may be another."""
        self._drawing.renew()
        self._stale = True

    def _remeasure(self, placed: Placed) -> None:
        """Marks an element whose content is to be measured anew before the tree next lays out, and runs nothing."""
        self._marked[placed] = None
        if not self._stale:
            self._stale = _HEARD

    def _caught_up(self, placed: Placed, heard: dict) -> None:
        """States an element again with what it follows as it is now, where that is not as it was."""
        following, changed, problems, awaited = placed._following, {}, {}, []
        try:
            for source in heard:
                if source in following.watchers:
                    try:
                        value = following.read(source)
                    except (TypeError, RuntimeError) as raised:
                        problems[source] = self._blamed(raised, placed)
                    else:
                        if value is not following.values[source]:
                            changed[source] = value
            if changed:
                raised = self._show(placed, changed, awaited)
                if raised is not None:
                    if self._root is None:
                        raise raised
                    # One it is refused does not keep the others from showing.
                    for source, value in changed.items():
                        alone = raised if len(changed) == 1 else self._show(placed, {source: value}, awaited)
                        if alone is not None:
                            problems[source] = alone
        except BaseException:
            # Cut short, so what was told of is still to be read.
            self._hear_again(placed, heard)
            raise
        if not problems:
            if self._refused:
                self._taken(placed)
            return
        said = self._refused[placed].said.values() if placed in self._refused else ()
        news = [problem for problem in problems.values() if str(problem) not in said]
        self._refuse(placed, problems, awaited)
        first, *others = news or problems.values()
        raise beside(first, others)

    def _show(self, placed: Placed, changed: dict, awaited: list) -> Exception | None:
        """States a mounted element with other values of some signals it follows, or answers why it is left as it was.

        What a refused change had begun to follow is added to ``awaited``.
        """
        following = placed._following
        values = {**following.values, **changed}
        try:
            present = following.shown(values)
        except (TypeError, ValueError, RuntimeError) as problem:
            return self._blamed(problem, placed)
        shown, described = following.present, following.described
        if ((described.classes.__class__ is tuple or described.stylesheet.__class__ is tuple)
                and present.content is shown.content and present._alike(shown)):
            # A condition that goes on holding, or rules equal to those in force, state nothing new.
            following.take(values, shown)
            return None
        try:
            self._state_anew(placed, present, awaited)
        except Exception as problem:
            return self._blamed(refused(following.described, changed, problem), placed)
        following.take(values, present)
        return None

    # -- stating one mounted element ----------------------------------------------

    def _restate(self, placed: Placed, element: Element) -> None:
        """States one mounted element as ``element``, whose signals it follows from then on.

        Of a value it was refused before, and that was raised, it goes on showing what it had.
        """
        # What it holds may be brought up along with it, and what of that was refused is read again there too.
        self._try_again()
        before, following, heard = placed._following, None, self._heard.pop(placed, ())
        refused = self._refused[placed].said if placed in self._refused else ()
        try:
            if element.__class__ is _Followed:
                following = Following(element, before, partial(self._hear, placed),
                                      [source for source in heard if source not in refused])
            self._state_anew(placed, element if following is None else following.present, [])
        except BaseException:
            if following is not None:
                following.close(before)
            # What it followed it follows still, with the values it had.
            self._hear_again(placed, heard)
            raise
        self._follows_now(placed, following)
        # What is mounted in the elements it is in is no longer what their descriptions say.
        placed._given = None
        above = placed.parent
        while above is not None and not above._altered:
            above._altered, above._given = True, None
            above = above.parent

    def _state_anew(self, placed: Placed, element: Element, awaited: list) -> None:
        """States one mounted element anew, leaving what it holds mounted as it is.

        What is in it is not described again, so a change made to one of
        them earlier stands; each is stated again only where the type,
        colour, stylesheets or rem that reach it changed.

        What it holds may be about to be another, which was told of since
        too, and refuse for that alone what is stated here. So where it is
        refused, the element is stated once more with whatever in it was told
        of brought up in the same change. What that began to follow, where it
        is refused as well, is added to ``awaited``.
        """
        try:
            self._stated_anew(placed, element, Change(True), False)
            return
        except Exception:
            if self._root is None or placed not in _around(each.owner if each.__class__ is Stretch else each.parent
                                                           for each in self._heard):
                raise
        change = Change(True)
        rem = self._rem
        while change is not None:
            try:
                self._stated_anew(placed, element, change, True)
            except Exception:
                awaited += change.awaited
                raise
            change = self._without_left_out(change, rem) if change.left_out else None

    def _stated_anew(self, placed: Placed, element: Element, change: Change, told: bool) -> None:
        """States one mounted element and what it reaches as one ``change``, with ``told`` as what was told of is now.

        One in which rows are to be left out is not taken, and is to be taken back.
        """
        context = self._context_of(placed.parent)
        # Styled, resolved and read before anything changes, so a refusal leaves the element as it was.
        styling = self._styling(placed, element)
        resolution = self._resolution(placed, styling[2], context[0])
        settings = self._settings(placed, element, styling[2], styling[1], resolution[3:])
        # A rule of the element's new stylesheet may be refused by an element
        # in it, found only when that one is stated. Each is given back then
        # what it held, a change it was in the middle of too.
        self._change, rem, decided = change, self._rem, None
        try:
            self._note(placed, change)
            passed = self._context_of(placed) if told else None
            before, placed.element = placed.element, element
            self._state(placed, before, element, context, styling, resolution, settings)
            if placed.parent is None:
                self._rem = placed.inherited["font_size"]
            self._state_inside(placed, change, told and not _unchanged(passed, self._context_of(placed)))
            if change.left_out:
                return
            if change.heard or change.unfit:
                # Something else is to be done than state what stands there.
                decided = self._decided(change)
        except BaseException as problem:
            self._take_back(change, rem, problem)
            raise
        finally:
            self._change = None
        if decided is not None:
            self._settle(change, decided)

    def _state_inside(self, placed: Placed, change: Change | None = None, told: bool = False, held=None) -> None:
        """States again, as each is described, what an element holds where what reaches it changed, and nothing else.

        Each is noted first in the ``change`` that may be refused, where
        there is one. With ``told``, which says that what reaches them all
        changed, what was told of a signal is brought up to it as it is
        stated, and the live children among them are opened again. ``held``
        is what is gone through, with none all that the element holds.
        """
        context = self._context_of(placed)
        if held is None:
            held = placed.children if not told or placed._held is None else placed._held
        for inside in held:
            if inside.__class__ is Stretch:
                if inside in self._heard and inside.watcher is not None:
                    self._opened(placed, inside, inside.source, context, depth(placed) + 1)
                else:
                    self._state_inside(placed, change, told, inside.held)
            elif not _unchanged(inside._context, context):
                if change is not None:
                    self._note(inside, change)
                passed, before = self._context_of(inside), inside.element
                if told and inside in self._heard:
                    inside.element = self._follow(inside, inside._following.described)
                try:
                    self._state(inside, before, inside.element, context)
                    self._state_inside(inside, change, told and not _unchanged(passed, self._context_of(inside)))
                except (RecursionError, MemoryError):
                    raise
                except Exception:
                    if change is None or not inside._leaving:
                        raise
                    change.unfit.append(inside)

    def _context_of(self, placed: Placed | None) -> tuple:
        """What an element passes down to the elements in it; for ``None``, what the root is stated under."""
        if placed is None:
            return (ROOT, None, self._rem)
        if self._handed is not None and self._measures_in(placed):
            return self._handed
        return (placed.inherited, placed._scope, self._rem)

    def _describe_children(self, placed: Placed, element: Element, level: int, first: bool) -> None:
        """Brings what a placed element holds up to its description, under what the element passes down.

        ``first`` says that the element was just mounted, and held nothing.
        """
        placed._altered = False
        given, placed._given = placed._given, None
        held = placed.children if placed._held is None else placed._held
        if given is not None:
            # What was last given equals what is mounted, so what it held was given to each of those in it.
            for inside, each in zip((inside for inside in held if not inside._leaving), given.children):
                if inside.__class__ is Placed and inside._thing is None:
                    inside._given = each
        if not element.children and not held:
            return
        if not first:
            self._counts.paired += max(len(held), len(element.children))
        children = self._reconcile(placed, held, element.children, self._context_of(placed), level + 1,
                                   element._opens or placed._held is not None)
        if children != held:
            self._change.levels.append((placed, held, children))

    def _styling(self, placed: Placed, element: Element) -> tuple:
        """The stylesheets in force at an element, the rules that match it, and it as they and it state it, every variable bound.

        Where no stylesheet is in force the element is answered as it is. What
        the element matched when it was last stated it matches again while
        the stylesheets in force, its kind, its classes and whether it holds a
        stylesheet are the same, so it is not looked up again.
        """
        if self._handed is not None and self._measures_in(placed):
            return self._handed[1], stylesheets.UNMATCHED, self._ending(placed, element)
        outer = None if placed.parent is None else placed.parent._scope
        if element.stylesheet is None:
            if outer is None:
                return None, stylesheets.UNMATCHED, self._ending(placed, element)
            scope = outer
        else:
            scope = stylesheets.within(outer, element.stylesheet, placed, placed._scope)
        matched, styled, states = placed._matched, placed._styled, self._states_in(placed, scope)
        if not (matched is not None and matched.states == states and placed._scope is scope and styled.kind is element.kind
                and (styled.stylesheet is None) is (element.stylesheet is None)
                and (styled.classes is element.classes or styled.classes == element.classes)):
            matched = scope.matched(element.kind, element.classes, element.stylesheet is not None, states)
        return scope, matched, self._ending(placed, matched.styled(element))

    @staticmethod
    def _states_in(placed: Placed, scope: stylesheets.Scope) -> frozenset[str]:
        """The states of what stands in an element, of those a rule in force there names."""
        return _NO_STATES if placed._thing is None or not placed._thing._states else placed._thing._states & scope.states

    def _put_in_state(self, thing: Thing, states: frozenset[str]) -> None:
        """Has a thing be in some states, and be stated anew before the next picture where that matches other rules."""
        thing._states = states
        placed = thing._placed
        if placed is None or placed._scope is None or placed._matched is None:
            return
        named = self._states_in(placed, placed._scope)
        if named != placed._matched.states:
            element = placed.element
            if placed._scope.matched(element.kind, element.classes, element.stylesheet is not None, named).rules != placed.rules:
                self._write(thing)

    def _ending(self, placed: Placed, styled: Element) -> Element:
        """An element as it states itself, with its ``ending_style`` over that while it is leaving, each variable bound."""
        if placed._leaving:
            styled = styled._overlaid({**placed._pinned, **styled._own.get("ending_style", {})})
        return styled._bound(self._context_of(placed.parent)[0]["variables"]) if styled._varies else styled

    def _resolution(self, placed: Placed, element: Element, inherited: dict) -> tuple:
        """An element's type, own paint and content as the tree places them, every length in units, and its sizes.

        ``element`` is the element as the rules that match it and its own
        keywords state it. ``inherited`` is the type of the element it is in. An element that
        states no em or rem is answered with its own declarations, and only
        the type it states is merged. The last two answered are the size
        of its own type and of the root's, which an em and a rem in its
        layout settings are times.
        """
        if not element._unresolved:
            typed = _typed(inherited, element._inherited)
            size = typed["font_size"]
            return (typed, element._own, element.content, size, size if placed.parent is None else self._rem)
        return _resolved(element, inherited, None if placed.parent is None else self._rem)

    def _state(self, placed: Placed, before: Element | None, element: Element, context: tuple,
               styling: tuple | None = None, resolution: tuple | None = None, settings=None) -> None:
        """Brings a placed element's own layout, type, paint and measured content up to a description.

        ``context`` is what the element it is in passes down. The rules
        that match the element come first, then type, so the element's
        layout settings and its own paint are read with its em and rem in
        units. The layout reads the settings again when they, with the
        rules', or the kind change, or when an em or a rem in them is
        times a size that changed. Type equal to what the element passed
        down before is passed down as the same dict, so what is in it
        finds what reaches it unchanged.
        """
        self._counts.stated += 1
        try:
            self._state_it(placed, before, element, context, styling, resolution, settings)
        except Exception as problem:
            raise self._blamed(problem, placed)

    def _state_it(self, placed: Placed, before: Element | None, element: Element, context: tuple,
                  styling: tuple | None, resolution: tuple | None, settings) -> None:
        held = (placed.own, placed.inherited, placed.shows, placed.settings, placed._styled)
        inherited = context[0]
        scope, matched, styled = self._styling(placed, element) if styling is None else styling
        typed, own, content, *sizes = self._resolution(placed, styled, inherited) if resolution is None else resolution
        sizes = tuple(sizes)
        if settings is None:
            settings = self._settings(placed, element, styled, matched, sizes)
        if placed._changing is not None or not transitions.NAMES.isdisjoint(own):
            typed, own, settings = self._changed(placed, before, element, styled, matched, inherited, sizes,
                                                 Values(typed, own, settings))
            if typed["font_size"] != sizes[0]:
                sizes = (typed["font_size"], sizes[1])
                content = spans.resolved(styled.content, *sizes)
        placed.settings = settings
        placed._sizes = sizes
        placed._scope, placed._matched, placed._styled, placed.rules = scope, matched, styled, matched.rules
        placed._context = context
        self._take(placed, before, typed, own, content, held)

    def _settings(self, placed: Placed, element: Element, styled: Element, matched: stylesheets.Matched, sizes: tuple):
        """An element's settings as the layout reads them: those it was last read as where nothing in them is another.

        They are as they were while the settings stated, the kind and the
        functions among what is stated are, and the sizes an em and a rem
        are times where one of them holds either.
        """
        previous, changing = placed._styled, placed._changing
        # What an em and a rem were times when the settings kept were read: on the way to another
        # size, those kept are read at the one it is going to.
        read_at = placed._sizes if changing is None else (changing.target.inherited["font_size"], placed._sizes[1])
        if (previous is None or previous.kind is not element.kind
                or not clean.same(previous._settings, styled._settings)
                or (previous._asked is not styled._asked and not _asks_as(previous, styled))
                or (sizes != read_at and self._sized(styled))):
            return _read(self.layout, element, styled, matched, sizes)
        return placed.settings if changing is None else changing.target.settings

    def _take(self, placed: Placed, before: Element | None, typed: dict, own: dict, content, held: tuple) -> None:
        """Has a placed element show these, its settings being set, and tells the layout and what is kept of it.

        ``held`` is what it held before: its own paint, its type, what it
        shows, its settings, and the element as it was then stated. The layout is told once the element holds
        all it was stated with, so what it reads of it then is what is in
        force.
        """
        if (typed is not placed.inherited and typed is not placed._context[0] and _equal(typed, placed.inherited)
                and not _answers_otherwise(typed, placed.inherited)):
            typed = placed.inherited
        placed.inherited, placed.own, placed.shows = typed, own, content
        if self.layout.stated(placed, before) is not False:
            self._stale = True
        elif (self._stale is not True and (own is not held[0] or placed.settings is not held[3])
                and getattr(placed.settings, "shape_outside", None) is not None
                and _reshaped(placed, held[0], held[4])):
            self._stale = True
        kind = placed.element.kind
        if kind.measured:
            self._measured(placed, before is None)
            if kind.volatile(placed):
                self._watched.add(placed)
            else:
                self._watched.discard(placed)
        if before is not None:
            clean.restated(placed, before, *held)

    # -- what changes over time ----------------------------------------------------

    def _changed(self, placed: Placed, before: Element | None, element: Element, styled: Element,
                 matched: stylesheets.Matched, inherited: dict, sizes: tuple, target: Values) -> Values:
        """What an element that states ``target``, and how it changes, shows until the tree is next told the time."""
        plan = self._checked(target.own, element.kind)
        self._pins = self._pins or styled._own.get("ending_style", {}).get("position") in ("absolute", "fixed")
        changing = placed._changing
        if placed in self._unshown:
            before = changing = None
        if changing is None:
            changing = placed._changing = Changing()
        shown = None
        if before is not None:
            shown = Values(placed.inherited, placed.own, placed.settings)
        else:
            for name in ("ending_style", "starting_style"):
                # Read as it is mounted, so one that cannot be is refused where it was written.
                if name in styled._own:
                    try:
                        over = styled._overlaid(styled._own[name])
                        self._checked(over._own, element.kind)
                        typed, own, _, *_ = self._resolution(placed, over, inherited)
                        settings = (target.settings if over._settings == styled._settings
                                    else _read(self.layout, element, over, matched, sizes))
                    except Exception as problem:
                        raise about(problem, name, instead=True)
                    shown = Values(typed, own, settings) if name == "starting_style" else None
        shown = self._at_size(changing.state(plan, target, shown, self._following, placed._pinned), target, styled)
        if changing.under_way:
            self._moving[placed] = None
            self._waiting = self._waiting or not self._following
        elif not placed._leaving:
            self._moving.pop(placed, None)
        return shown

    def _checked(self, own: dict, kind) -> transitions.Plan | None:
        """How the declarations beside ``own`` change, naming only what an element of ``kind`` may declare."""
        plan = transitions.plan(own)
        if plan is not None:
            try:
                transitions.check(plan.properties, kind.declares | INHERITED | self.layout.settings().keys(), kind.name)
            except ValueError as problem:
                raise about(problem, "transition_property")
        return plan

    def _at_size(self, shown: Values, target: Values, styled: Element) -> Values:
        """What an element shows, with the ems it states times the size its type has come to on the way to ``target``'s."""
        size = shown.inherited["font_size"]
        if size == target.inherited["font_size"] or not (styled._unresolved or self._sized(styled)):
            return shown
        # What it comes to under the type in force has every one it states but those times its size.
        stated = style.resolved({name: value for name, value in decorating.asked(styled._inherited).items()
                                 if name not in ("font_size", "color")},
                                size, self._rem)
        resized = Values({**target.inherited, **stated}, style.resolved(styled._own, size, self._rem),
                         self.layout.read(styled, size, self._rem))
        return resized.replaced({name: shown.get(name) for name in shown.differing(target)})

    def _sized(self, element: Element) -> bool:
        """Whether an element's layout settings, those its kind starts it from or those unstated, hold an em or a rem."""
        return (self._relative or any(lengths.unresolved(value) for value in element._settings.values())
                or any(lengths.unresolved(value) for value in element.kind.layout.values()))

    def update(self, time: float) -> None:
        """Shows the transitions under way as they are at ``time``, in seconds, and begins those stated since.

        A sketch's frame does this with its own time as it paints the
        tree, so a sketch calls it only to ask where something stands
        before then, or to paint a tree itself. What a description changes
        begins to change at the next time told, and shows what it changes
        from until then. The time need not move forward evenly.
        """
        self._refuse_while_busy("Tree.update")
        if self._heard or self._written:
            self._catch_up()
        self._advance(float(time))

    def _advance(self, now: float | None, before_the_picture: bool = False) -> None:
        """Has everything under way show what it does ``now``, each element after those it is in.

        ``before_the_picture`` is while what the picture of that time shows
        may still be stated otherwise. What no picture has shown yet is still
        known for that then, so that nothing it is stated to show meanwhile is
        a change that takes time.
        """
        if not before_the_picture:
            self._unshown.clear()
        if self._moving and (self._waiting or now != self._time):
            self._waiting = False
            left = []
            try:
                for placed in sorted(self._moving, key=depth):
                    if placed in self._moving and self._advanced(placed, now):
                        left.append(placed)
            finally:
                if left:
                    self._take_out(left)
        self._time = now

    def _advanced(self, placed: Placed, now: float | None) -> bool:
        """Has one element show what it does ``now``, and says whether it has left."""
        changing = placed._changing
        held = (placed.own, placed.inherited, placed.shows, placed.settings, placed._styled)
        typed, own, placed.settings = self._at_size(changing.at(now), changing.target, placed._styled)
        content = placed.shows
        if placed._styled._unresolved and typed["font_size"] != placed._sizes[0]:
            content = spans.resolved(placed._styled.content, typed["font_size"], self._rem)
        placed._sizes = (typed["font_size"], placed._sizes[1])
        self._take(placed, placed.element, typed, own, content, held)
        if placed.inherited is not held[1]:
            self._following = True
            try:
                self._state_inside(placed)
            finally:
                self._following = False
        if changing.under_way:
            return False
        del self._moving[placed]
        return placed._leaving

    def _take_out(self, left: list[Placed]) -> None:
        """Lets go of elements that have left, those in an element that has left too along with it."""
        for parent, children in self._parted(left).items():
            parent.children = children
            self._drawing.order(parent)
            self.layout.ordered(parent)
        self._keyed.reordered()
        self._stale = True

    def _parted(self, left: list[Placed]) -> dict[Placed, list[Placed]]:
        """Lets go of elements as :meth:`_take_out` does, and answers what each that held one has left, to be put in order."""
        gone = dict.fromkeys(left)
        outermost = [placed for placed in gone if not _in_one_of(placed, gone)]
        holding = dict.fromkeys(placed.parent for placed in outermost)
        for parent in holding:
            if parent._held is not None:
                held = slots.without(parent._held, gone)
                parent._held = held if any(each.__class__ is Stretch for each in held) else None
            holding[parent] = [child for child in parent.children if child not in gone]
        self._release(outermost)
        return holding

    def _watch(self) -> None:
        """Asks again what the content of each element whose kind says it is volatile depends on."""
        if self._watching:
            # A kind asks where something is to answer this very question.
            return
        self._watching = True
        try:
            for placed in self._watched:
                self._measured(placed, False)
        finally:
            self._watching = False

    def _stand_as_shown(self) -> None:
        """Has every element stand where the next picture would show it, for a question that is asked before that."""
        if self._busy is None:
            self._watch()
        self.lay_out()

    def _stand_at(self, time: float | None) -> None:
        """Has every element stand where a picture of ``time`` that shows this tree would have it, for a question asked before that."""
        # A tree no picture has told the time of keeps none.
        if self._busy is None and self._time is not None:
            self._advance(time, before_the_picture=True)
        self._stand_as_shown()

    def _measured(self, placed: Placed, mounted: bool) -> None:
        """Asks a measured element's kind what its content's size depends on, and has it measured anew if that changed."""
        try:
            depends = placed.element.kind.depends(placed)
        except Exception as problem:
            raise self._blamed(problem, placed)
        if mounted or not (depends is placed.depends or clean.same(depends, placed.depends)):
            placed.depends, placed.state = depends, {}
            self.layout.remeasure(placed)
            self._stale = True

    def _release(self, roots: list[Placed]) -> None:
        """Lets go of elements, each with all it holds."""
        self._drawing.release(roots)
        for placed in roots:
            self._forget(placed)

    def _forget(self, placed: Placed) -> None:
        for child in placed.children:
            self._forget(child)
        self._forgotten(placed)

    def _forgotten(self, placed: Placed) -> None:
        """Lets go of what is kept of one element, everything in it being let go."""
        self._mounted.pop(id(placed), None)
        self._keyed.remove(placed)
        self._watched.discard(placed)
        self._moving.pop(placed, None)
        self._unlocated.pop(placed, None)
        self._marked.pop(placed, None)
        self._unshown.discard(placed)
        self._offsets.discard(placed)
        self._drawing.forget(placed)
        placed._released, placed._leaving, placed._part, placed._past = True, False, None, None
        self._stood(placed, None)
        self._unfollow(placed, True)
        self.layout.released(placed)
        placed.parent = None

    def _walk(self, placed: Placed) -> Iterator[Placed]:
        """An element and everything described in it, those leaving passed over."""
        yield placed
        for child in placed.children:
            if not child._leaving:
                yield from self._walk(child)

    # -- what is mounted to places -------------------------------------------

    def lay_out(self) -> None:
        """Gives every element its rectangle, if something the layout reads changed since they were last given.

        That is an element mounted, let go or stated anew in a way its
        layout says may move something, children reordered, content to be
        measured anew, or the surface resized. Where elements stand on the
        surface is worked out again for those the layout answers it placed
        otherwise, for those mounted since it last arranged, and for what
        is in them; or for every element when the layout does not say. An
        arrange that raises, or that gives or answers what is no place and
        no placed element, is asked again by the next question.
        """
        if self._fonts != typesetting._revision():
            self._refont()
        if not self._stale:
            return
        if self._told():
            if self._busy is None:
                self._catch_up()
        elif self._stale is _HEARD:
            # What was told is no longer mounted.
            self._stale = False
        self._lay_out()

    def _lay_out(self) -> None:
        """Lays out what is mounted as it was last stated, whatever signals were heard of since."""
        if self._stale is not True or self._root is None:
            return
        self._counts.arranged += 1
        # Done while it arranges, so a question asked from inside the layout is not an arrange of its own.
        self._stale = _HEARD if self._told() else False
        busy, self._busy = self._busy, "laying out"
        try:
            changed = self.layout.arrange(self._root, self.width, self.height)
            if type(self.layout) is not BoxLayout:
                # The boxes are laid out in finite numbers, and are not looked through for others.
                changed = self._placings(changed)
            if changed is None:
                self._locate(self._root, 0.0, 0.0)
            else:
                # An element mounted since is worked out whether answered or not: it had no place to differ from.
                self._relocate([*changed, *self._unlocated])
        except BaseException:
            # Some may have been given their places and never been worked out there. The layout need not answer
            # those again, so every element is worked out once it has arranged them.
            self._stale, self._unlocated = True, dict.fromkeys(self._mounted.values())
            raise
        finally:
            self._busy = busy
        self._unlocated = {}

    def _placings(self, changed) -> list | None:
        """What an arrange answered, refused where it holds what is no placed element or one whose place is none."""
        if changed is None:
            placings = answered = None
        else:
            try:
                answered = list(changed)
            except TypeError:
                answered = [changed]
            for placed in answered:
                if placed.__class__ is not Placed:
                    raise _arranged(self.layout, TypeError(
                        f"{type(self.layout).__name__}.arrange answers the placed elements it gave another place, or None "
                        f"where any may have one, and {placed!r} is not a placed element"))
            placings = [*answered, *self._unlocated]
        for placed in self._mounted.values() if placings is None else placings:
            # One worked out where it stands was looked at then.
            if placed._place is None or placed._place is not placed._located:
                _refuse_no_place(self.layout, placed)
        return answered

    def _locate(self, placed: Placed, left: float, top: float) -> None:
        """Works out where each place is on the surface, from where it is in the box it is in."""
        place = placed._place
        before = placed._located
        if before is not place:
            placed._located = place
            clean.located(placed, before)
        placed._origin = (left + place.x, top + place.y)
        for child in placed.children:
            self._locate(child, *placed._origin)

    def _relocate(self, changed) -> None:
        """Works out where the elements a layout placed otherwise stand on the surface, and what is in them.

        An element is worked out after the elements it is in, so each
        starts from where the one it is in stands now; what an element
        holds moves with it only when it stands elsewhere on the surface.
        """
        for placed in sorted({id(placed): placed for placed in changed}.values(), key=depth):
            if id(placed) not in self._mounted:
                continue
            place, before = placed._place, placed._located
            if before is not place:
                placed._located = place
                clean.located(placed, before)
            left, top = (0.0, 0.0) if placed.parent is None else placed.parent._origin
            origin = (left + place.x, top + place.y)
            if origin != placed._origin:
                placed._origin = origin
                for child in placed.children:
                    self._shift(child, *origin)

    def _shift(self, placed: Placed, left: float, top: float) -> None:
        """Works out where an element and what is in it stand on the surface, the one it is in standing at ``left``, ``top``."""
        place = placed._place
        placed._origin = (left + place.x, top + place.y)
        for child in placed.children:
            self._shift(child, *placed._origin)

    # -- places to a picture ---------------------------------------

    def _paint(self, painter) -> _native.Picture:
        return self._painting(painter, False)[0]

    def _paint_apart(self, painter) -> tuple[_native.Picture, dict]:
        """What is mounted as the surface of its own a painter shows in a frame painted live, and its parts.

        The parts the tree kept are shown from textures the device keeps,
        where :mod:`~sigil.elements.textures` says they may be: the
        picture shows each as a surface, by the name it has among the
        parts answered beside the picture.
        """
        return self._painting(painter, True)

    def _painting(self, painter, live: bool) -> tuple[_native.Picture, dict]:
        if self._busy == "painting":
            raise ValueError("a tree is shown inside itself, through the makers that show it: "
                             "a maker cannot be its own input")
        if self._fonts != typesetting._revision():
            self._refont()
        if self._busy is None and self._told():
            self._catch_up()
        busy, self._busy = self._busy, "painting"
        try:
            return self._painted_now(painter, live)
        finally:
            self._busy = busy

    def _wants(self, time: float) -> bool:
        """Whether what is mounted may be painted otherwise at ``time`` than it last was.

        Everything told of is brought up first, and what is changing over
        time shows what it does then, as it is before a paint.
        """
        if self._told():
            self._catch_up()
        if self._root is None:
            return True
        self._bring_to(time)
        return bool(self._moving) or self._drawing.wants(time)

    def _stand_before(self, time: float) -> None:
        """Has all that is mounted stand as the picture of a time will show it, for what is called then and may state it otherwise."""
        if self._told():
            self._catch_up()
        self._bring_to(time, before_the_picture=True)

    def _bring_to(self, now: float | None, before_the_picture: bool = False) -> None:
        """Has all that is mounted stand as the picture of a time shows it, and what follows where things are seen with it.

        ``before_the_picture`` is as for :meth:`_advance`.
        """
        work = self._work
        if work is None or not work.observed or self._busy not in (None, "painting"):
            self._advance(now, before_the_picture)
            self._watch()
            self.lay_out()
            return

        def lay_out() -> None:
            self._advance(now, before_the_picture=True)
            self._watch()
            self.lay_out()

        # What was written in between is brought up as it is laid out again, as before a paint.
        busy, self._busy = self._busy, None
        try:
            observed.settle(self, work, now, lay_out)
        finally:
            self._busy = busy
            if not before_the_picture:
                self._unshown.clear()

    def _painted_now(self, painter, live: bool) -> tuple[_native.Picture, dict]:
        work = self._work
        if work is None or work.settle is None or not work.has_boundaries:
            # One that is shown in the tree of a sketch is painted again with that.
            return self._painted_once(painter, live)
        while True:
            work.is_painting = True
            try:
                return self._painted_once(painter, live)
            except owners.BrokenOff:
                pass
            finally:
                work.is_painting = False
            busy, self._busy = self._busy, None
            try:
                work.settle()
            finally:
                self._busy = busy

    def _painted_once(self, painter, live: bool) -> tuple[_native.Picture, dict]:
        if self._root is None:
            return _native.Picture(), {}
        self._bring_to(painter.time if painter is not None and painter.told else self._time)
        drawing, before = self._drawing, self._drawing.picture
        picture, parts = drawing.whole(), {}
        self._counts.kept += picture is before
        if live:
            shown = self._live
            # A picture that shows no part from a texture serves however it is
            # painted, and one that does while the device keeps them.
            if shown is not None and shown[0] is picture and (not shown[2] or self._run.follows(painter)):
                self._run.shown(painter)
            else:
                showing = self._run.paint(painter, drawing.engine, self.width, self.height)
                self._live = shown = (picture, showing.whole(self._root, picture), showing.parts)
            _, picture, parts = shown
            self._counts.textured += len(parts)
        return drawing.named(picture, painter), parts

    def paint(self) -> _native.Picture:
        """What is mounted as a picture, every element painted where it stands.

        While nothing the picture shows changed since the last, and the
        surface is the same size, it is the very picture answered before;
        otherwise what did not change is painted as it was kept. So the
        picture is the tree's own and may be answered again: a sketch that
        draws onto it draws onto ``picture.copy()``. A
        composition an element shows is composed by the painter at work,
        which is the frame's while a frame is painted. With none at work
        the picture names it and nothing makes it: show the tree itself,
        in what ``draw`` returns or in another maker.
        """
        return self._paint(Painter.at_work())

    def picture(self, description=None) -> _native.Picture:
        """Renders a description if one is given, and paints what is mounted."""
        if description is not None:
            self.render(description)
        return self.paint()

    # -- asking where things are ---------------------------------------

    @property
    def root(self) -> Placed | None:
        """The surface itself as a placed element, whose children are what was described."""
        return self._root

    def find(self, key) -> Placed | None:
        """The element with a key, the first in the tree's order when several have it.

        Those a live child has come to since are among them.
        """
        if self._busy is None:
            self._catch_up_children()
        return self._keyed.find(key, lambda: self._walk(self._root))

    def bounds(self, key) -> Rectangle | None:
        """Where the element with a key is seen: the upright rectangle of the surface round its box, border included.

        Every transform of it and of what it is in is in that. Where the
        layout put it is the ``place`` and the ``origin`` of what :meth:`find`
        answers.
        """
        placed = self.find(key)
        if placed is None:
            return None
        self._stand_as_shown()
        return measuring.bounds(placed)

    def measure(self, element: Element, width: float | None = None) -> tuple[float, float]:
        """``(width, height)`` of the box an element would have on this surface, before it is described there.

        It is laid out by itself, in the type, colour and stylesheets the tree
        was made with, as the only child of a box ``width`` wide, or with none
        of one as wide as the element wants and no wider than the
        surface. What it changes to over time, it is measured as having
        come to. Nothing mounted is touched. Only a tree laid out in boxes
        measures: another layout places its elements by one another.
        """
        alone = self._beside()
        # Out of the flow, so that what the surface states of its padding and its children says nothing of it, and
        # with everything a rule for every box may state taken back.
        alone.render(_box(element, stylesheet=_BARE, position="absolute", left=0, top=0, width=width))
        # With no time told, what changes is what it changes to.
        alone._advance(None)
        measured = alone._root.children[0].children
        if len(measured) != 1:
            raise TypeError(f"a tree measures one element, not {element!r}")
        size = measured[0].place[2:4]
        if alone._handed is not None or element.__class__ is Thing or any(placed._following is not None or placed._held is not None for placed in alone._walk(alone._root)):
            # Its size was asked for once, so nothing it follows is watched from here on; and a thing is another when it
            # is next measured, though it is the same one.
            alone.render(None)
        return size

    def _measure_standing(self, placed: Placed, element: Element, width: float | None) -> tuple[float, float]:
        """What :meth:`measure` answers of what stands at ``placed``, in what that is handed down where it stands."""
        alone = self._beside()
        if placed.settings.position in ("absolute", "fixed"):
            # It keeps what is placed against it, and gives none of the room to where it stands.
            element = element.replace(position="relative")
        size, alone._size, alone._handed = alone._size, self._rem, self._context_of(placed.parent)
        try:
            return self.measure(element, width)
        finally:
            alone._size, alone._handed = size, None

    def _beside(self) -> Tree:
        """The tree an element is measured in, as large as this one, or a refusal where the layout is another than boxes."""
        if type(self.layout) is not BoxLayout:
            raise TypeError(f"a tree measures an element under BoxLayout, not under {type(self.layout).__name__}, "
                            f"which gives an element its size where it places it")
        if self._measuring is None:
            self._measuring = Tree(self.width, self.height, **self._declared)
            self._measuring._borrows = True
        self._measuring.resize(self.width, self.height)
        return self._measuring

    @staticmethod
    def _measures_in(placed: Placed) -> bool:
        """Whether an element is the box another is measured in: the one in the root."""
        return placed.parent is not None and placed.parent.parent is None

    def hit_test(self, x: float, y: float) -> Placed | None:
        """The topmost element with a key whose box holds a point, as the elements are painted.

        An element is hit where its offset and its transform paint it, and
        what it holds is not hit outside the room inside the border of a box
        that cuts it off.
        """
        if self._root is None:
            return None
        self._stand_as_shown()
        return self._hit(self._root, x, y)

    @staticmethod
    def _text_of(placed: Placed) -> typesetting.TextLayout | None:
        """What :attr:`Placed.text` answers: a text element's text as it is set, and ``None`` for any other element."""
        return TEXT.placed(placed)[0] if placed.element.kind is TEXT else None

    @staticmethod
    def _paint_own(placed: Placed, graphics: Graphics) -> None:
        """Paints what :meth:`Placed.paint_own` does, each usual step with the graphics as it was given."""
        for step in painting.USUAL:
            with graphics.state():
                step(graphics, placed)

    def _hit(self, placed: Placed, x: float, y: float) -> Placed | None:
        if placed._leaving or not painting.shown(placed):
            return None
        x, y = x - placed.offset[0], y - placed.offset[1]
        left, top = placed._origin
        moved = transforming.matrix(placed.own, placed._place.width, placed._place.height, placed._place.x, placed._place.y)
        if moved is not None:
            # The point is taken back through the transform, to where it
            # falls on the element as layout placed it.
            try:
                x, y = moved.inverse().apply(x - left, y - top)
            except ValueError:
                # A transform that flattens the element paints nothing of it.
                return None
            x, y = x + left, y + top
        width, height = placed._place.width, placed._place.height
        inside = left <= x < left + width and top <= y < top + height
        # What the element holds is hit only in the room inside its border,
        # in each direction it is cut off in.
        across, down = painting.clips(placed)
        if across or down:
            border_top, border_right, border_bottom, border_left = placed._place.border
            held = ((not across or left + border_left <= x < left + width - border_right)
                    and (not down or top + border_top <= y < top + height - border_bottom))
        else:
            held = True
        if held:
            children = placed.children
            if any(child._place.z_index for child in children):
                children = sorted(children, key=lambda child: child._place.z_index)
            for child in reversed(children):
                found = self._hit(child, x, y)
                if found is not None:
                    return found
        return placed if inside and placed.key is not None else None

    def __len__(self) -> int:
        """How many elements are mounted, the surface among them."""
        return len(self._mounted)


# Every setting of the box layout, taken back for the box that holds it from the rules in force there.
_BARE = stylesheets.Stylesheet(stylesheets.rule(":root", **dict.fromkeys(BoxLayout.settings())))

# What stands for a tree whose layout is to be asked again only if what an element follows turns out to have changed.
_HEARD = object()
_NO_STATES: frozenset[str] = frozenset()

# Stands for any signal: none is read, not even this one, while watchers are told of a write.
_WRITTEN = signal(None)

# What a tree is in the middle of, and from where a call made there comes.
_INSIDE = {
    "rendering": "the tree's render (its layout's or a kind's methods, or the function of a computed)",
    "following": "the tree's stating of what follows a signal (the function of a computed, or a kind's methods)",
    "laying out": "the tree's layout (its layout's arrange or a kind's measure)",
    "painting": "the tree's painting (a paint step, a canvas's function or a kind's paint)",
}


def _pinned(placed: Placed, ending, taken) -> dict:
    """The settings that keep an element an ``ending_style`` takes out of the flow where it stands, as large as it is.

    They are those of the box layout that are among ``taken``, the names
    of the settings its own layout takes. Where a layout with other words
    puts an element on its way out is that layout's to say.
    """
    within = placed.parent
    if ending["position"] == "fixed":
        while within.parent is not None:
            within = within.parent
    while within.parent is not None and getattr(within.settings, "position", None) in (None, "static"):
        within = within.parent
    left, top = (one - other for one, other in zip(placed._origin, within._origin))
    top_edge, _, _, left_edge = within._place.border
    stands = {"left": left - left_edge, "top": top - top_edge, "width": placed._place.width,
              "height": placed._place.height, "box_sizing": "border-box",
              **{f"margin_{side}": 0.0 for side in SIDES}}
    return {name: value for name, value in stands.items() if name not in ending and name in taken}


def _reshaped(placed: Placed, own: dict, styled: Element | None) -> bool:
    """Whether the outline text runs round an element by is another than it was, by its own paint before and all it stated.

    It is the one way what an element paints says where others stand, and is
    asked only of an element that states a ``shape_outside``.
    """
    return (not all(clean.same(own.get(name), placed.own.get(name)) for name in outlines.DECLARED)
            or (changeable(placed.settings.shape_outside) or changeable(placed.own.get("border_shape")))
            and not _asks_as(styled, placed._styled))


def _asks_as(before: Element | None, styled: Element) -> bool:
    """Whether the makers and functions an element states answer as those it stated before."""
    return before is not None and (before._asked is styled._asked or clean.same(before._asked, styled._asked))


def _answers_otherwise(typed: dict, before: dict) -> bool:
    """Whether type equal to that ``before`` holds another maker or function in place of one, which may answer otherwise."""
    for name, value in typed.items():
        if value is not before[name] and changeable(value):
            return True
    return False


def _refuse_no_place(layout: Layout, placed: Placed) -> None:
    """Refuses what ``layout`` gave an element for its place where that is not a :class:`Place` of finite numbers."""
    place, wrong = placed._place, TypeError
    if isinstance(place, Place):
        x, y, width, height, padding, border, z = place
        with suppress(TypeError):
            if len(padding) == len(border) == 4 and all(map(math.isfinite, (x, y, width, height, z, *padding, *border))):
                return
            wrong = ValueError
    raise _arranged(layout, wrong(f"{type(layout).__name__} gives {placed.element!r} the place {place!r}: a place is a "
                                  "Place of finite numbers, such as Place(x, y, width, height)"))


def _arranged(layout: Layout, error: Raised) -> Raised:
    """An error of what a layout's ``arrange`` answered or gave, with the line that begins."""
    return blame(error, "it arranges here", begins(type(layout).arrange))


def _read(layout: Layout, element: Element, styled: Element, matched: stylesheets.Matched, sizes: tuple):
    """An element's settings as ``layout`` reads them, with a refusal of what a rule states naming the rule.

    ``styled`` is ``element`` as the rules that match it and its own
    keywords state it, and is what the layout reads. When the layout
    refuses it, each rule's settings that nothing over it states are read
    alone, the strongest rule first, and the first refused is refused
    again naming the rule's selector, and what the element starts from or
    ends as where the rule states it there. Where no rule is to blame, each
    setting of the element's own is read alone, for the refusal to say which
    it is about.
    """
    try:
        return layout.read(styled, *sizes)
    except (TypeError, ValueError) as problem:
        for rule, where, decided in matched.deciding(element):
            try:
                style.refuse_options(decided.keys() - layout.settings().keys(), element.kind._given, where)
            except TypeError as refused:
                raise blame(refused, "the rule is written here", rule._site)
            try:
                layout.read(element._stated(decided, {}, {}, False), *sizes)
            except (TypeError, ValueError) as refused:
                raise blame(type(refused)(f"{where}: {refused}"), "the rule is written here", rule._site) from None
        for name in [name for name in element._settings if name in styled._settings]:
            try:
                layout.read(element._stated({name: styled._settings[name]}, {}, {}, False), *sizes)
            except (TypeError, ValueError) as alone:
                if str(alone) == str(problem):
                    raise about(unfollowed(problem, styled._settings[name]), name)
        raise


def _resolved(element: Element, inherited: dict, rem: float | None) -> tuple:
    """An element's declarations with every em and rem in units, and the sizes an em and a rem are times.

    This is where the sizes an em and a rem are times are worked out, and
    where every em and rem but those of the layout settings becomes units.
    ``inherited`` is the type of the element it is in, already in units,
    and ``rem`` the size of the tree's root, or ``None`` for the root
    itself. Type comes first: ``font_size`` in ems is times the size of the
    element it is in, and in rems times the root's, which for the root's
    own ``font_size`` is ``ROOT``'s. Every other em is times the element's own
    size, so a ``letter_spacing``, a ``word_spacing`` or a ``text_shadow``
    in ems becomes units here and is inherited as units. The element's own
    paint and the spans of what it shows follow. The layout settings are
    the layout's to read, and it is handed the two sizes to read them with.

    Answers ``(type, own, content, size, rem)``: the type merged over
    ``inherited``, as ``placed.inherited`` holds it, then the size of the
    element's own type and of the root's.
    """
    stated = element._inherited
    around = inherited["font_size"]
    if "font_size" in stated:
        size = lengths.resolved(stated["font_size"], around, ROOT["font_size"] if rem is None else rem)
        stated = {**stated, "font_size": size}
    else:
        size = around
    if rem is None:
        rem = size
    stated = style.resolved(stated, size, rem)
    return (_typed(inherited, stated),
            style.resolved(element._own, size, rem),
            spans.resolved(element.content, size, rem),
            size, rem)


def _typed(inherited: dict, stated: dict) -> dict:
    """The type and colour in force at an element that states ``stated`` in one where ``inherited`` is: the same dict where it states none."""
    if not stated:
        return inherited
    stated = decorating.asked(stated)
    typed = {**decorating.handed(inherited, stated), **stated}
    if stated.get("color") == CURRENT:
        # As CSS has it, the colour of the element it is in.
        typed["color"] = inherited["color"]
    return typed


def _unchanged(before: tuple | None, context: tuple) -> bool:
    """Whether what reaches an element is what reached it when it was last stated.

    The type and the stylesheets are the same objects, which a stated element
    keeps while they are equal, and the rem is equal.
    """
    return before is not None and before[0] is context[0] and before[1] is context[1] and before[2] == context[2]


def _described_as(placed: Placed, element: Element, whole: bool) -> bool:
    """Whether an element and everything in it is what is mounted here, so that nothing of it need be looked into.

    It is where it is the very element described or last given here, or
    equals it in all it holds, which is asked only when ``whole`` is true.
    One that cannot be compared is not, and is left to be compared a piece
    at a time.
    """
    given = placed._given
    if element is given or element is placed.element:
        return True
    if not whole:
        return False
    try:
        # What was last given shares most with what is given next: whatever a sketch keeps and hands over again.
        if element._whole != (placed.element if given is None else given)._whole:
            return False
    except Exception:
        return False
    placed._given = element
    return True


def _changes(before: Element, after: Element) -> list[dict]:
    """What one element states otherwise than another of the same kind, as what to replace, each thing said by itself.

    The declarations that say something of one another, those of a border
    and those of a transition, are together.
    """
    changes: dict[str, dict] = {}
    for name in {**before._declared, **after._declared}:
        value = after._declared.get(name)
        if value is not before._declared.get(name):
            said = "border" if name in JOINED else "transition" if name in transitions.READ else name
            changes.setdefault(said, {})[name] = value
    for name in ("classes", "stylesheet", "content"):
        value = getattr(after, name)
        if value is not getattr(before, name):
            changes[name] = {name: value}
    return [*changes.values()]


def _twice(thing: Thing) -> ValueError:
    """The refusal of a thing that was given a second place."""
    return ValueError(f"{thing!r} is shown in two places: a thing stands in one, so call its component again for another")


def _brought(placed: Placed) -> tuple[Stretch, Placed]:
    """The live child that brought an element, the innermost it is in, and what that holds it by: itself or one round it."""
    while True:
        owner = placed.parent
        for stretch in slots.stretches(owner._held or ()):
            if placed in stretch.held:
                return stretch, placed
        placed = owner


def _standing_in(owner: Placed, source) -> str:
    """Where a live child stands and what it is, for an error to say."""
    return f"in {owner.element!r}, a child follows {brief(source)}"


def _in_a_child(owner: Placed, source, problem: Exception) -> Exception:
    """``problem`` as an error of what a live child stands for, which is about no word of what holds that."""
    return about(refusal(_standing_in(owner, source), problem), "children", instead=True)


def _around(some: Iterable[Placed]) -> set[Placed]:
    """Some elements and every element they are in."""
    found: set[Placed] = set()
    for placed in some:
        while placed is not None and placed not in found:
            found.add(placed)
            placed = placed.parent
    return found


def _in_one_of(placed: Placed, some) -> bool:
    """Whether an element is in one of some others, however deep."""
    above = placed.parent
    while above is not None and above not in some:
        above = above.parent
    return above is not None


def _equal(one: dict, other: dict) -> bool:
    """Whether two dicts of type are equal; one whose values cannot be compared is not."""
    try:
        return bool(one == other)
    except Exception:
        return False


def _identity(element: Element) -> tuple[bool, object]:
    """Who a described child is: its kind and key, or its kind alone."""
    return (False, element.kind) if element.key is None else (True, (element.kind, element.key))
