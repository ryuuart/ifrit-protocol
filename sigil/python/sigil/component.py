"""A sketch that is a function, being run.

The function under ``@sketch`` is a component: its body runs once, and
returns the one element that fills the frame. A :class:`Component` is what
goes on of it, however often a save has the body run again: the live value
of the time, the tree that shows it, and the count of its frames. It has
the methods a session calls of a sketch that is a class,
so either is run by one session: its ``setup`` runs the body, its ``turn``
hands on what the pointer and the keys did, tells the time, calls what the
components gave to be called in a frame,
brings the rows of lists and conditions up to them and has the effects act, its ``draw`` shows what
the body returned, and its ``finish`` ends all that was made. ``wants`` says
whether a picture would show anything new, and ``let_go``, called once that is
settled, ends the rows of which nothing is shown any more.

A body that is to run again does so beside the run before, which is set
aside and rests: :meth:`Component.begin_again`. That one is ended once the new
one has drawn, by :meth:`Component.end_before`, or goes on where the new one
fails, by :meth:`Component.go_back`. Both are shown by the one tree, each
in the place of the other.

:func:`use_time` is what a body asks for to have something follow the time, and
:func:`use_bounds` to have something follow where a thing is.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from typing import Any, NamedTuple

from sigil.arrange import Rectangle
from sigil.elements.element import Element, check_answer
from sigil.elements.handlers import Hears
from sigil.elements.observed import observe
from sigil.elements.thing import Thing
from sigil.elements.tree import Tree
from sigil.signals import Readable, Signal, boundary, effects, rows
from sigil.signals import owner as owners
from . import frame
from ._delivering import Delivery
from ._handing import Handing
from ._reports import begins, blame
from .context import Context

__all__ = ["Component", "use_bounds", "use_time"]


class _Run(NamedTuple):
    """One run of the body, as it is set aside: what it was made by, holds and answered, and what was kept of it."""

    function: Callable[[], Element]
    owner: owners.Owner
    events: Delivery
    shown: Element | None
    work: dict[str, Any]


class Component:
    """The function of a sketch, being run, from the first run of its body to the end of the last."""

    #: What the session lends, there before the body runs.
    context: Context
    #: What hands on what the pointer and the keys did, there from when the body runs.
    events: Delivery

    def __init__(self, function: Callable[[], Element]):
        self._function = function
        self._time = Signal(0.0)
        # What goes on over every run of the body, each of which is within it.
        self._outermost = owners.Owner(function.__name__, self._time)
        #: What the body made, and what it gave to be called later.
        self.owner = self._owner()
        self._work = work = self._outermost.work
        work.stand, work.rows, work.check = self._stand, self._bring_rows, check_answer
        #: What hands on the values of a version before, where there was one, once the body has run.
        self.handing: Handing | None = None
        # That again, until what the body returned stands.
        self._before: Handing | None = None
        # What the body returned, once it has.
        self._shown: Element | None = None
        # The runs that were set aside, the one that last drew first, and whether what the body returned is still to be
        # put in the place of what another run showed since.
        self._aside: list[_Run] = []
        self._is_to_show_again = False

    def _owner(self) -> owners.Owner:
        return owners.Owner(self._function.__name__, self._time, self._outermost)

    def at_work(self) -> owners.At:
        """What is open while the package works for this sketch, so that its code is known for a function's."""
        return owners.At(None, self._outermost)

    # -- running the body again ---------------------------------------------------

    def begin_again(self, function: Callable[[], Element], handing: Handing) -> None:
        """Sets the run there is aside, for ``setup`` to run the body of another version, which ``handing`` hands values on to."""
        self.owner.is_aside = True
        self._aside.append(_Run(self._function, self.owner, self.events, self._shown, self._work.set_aside()))
        self._function, self.handing, self._shown = function, handing, None
        self.owner = self._owner()

    def go_back(self) -> None:
        """Ends the run there is, and has the one that was set aside for it go on."""
        try:
            self.owner.end()
        finally:
            # Until it was answered what the body made was shown nowhere.
            self._is_to_show_again = self._is_to_show_again or self._shown is not None
            before = self._aside.pop()
            self._function, self.owner, self.events, self._shown, work = before
            self._work.take_back(work)
            self.owner.is_aside = False
            self.handing = self._before = self._work.handing = None

    def end_before(self, which: int) -> None:
        """Ends a run that was set aside, now that this one goes on in its place, whose feeds take over its lines first."""
        before = self._aside.pop(which)
        self.take_lines(before.owner)
        before.owner.end()

    def show_again(self) -> None:
        """Has what the body returned stand once more where another run that failed was shown in its place.

        It is there at once as it is to be, with nothing on its way there,
        so what was on its way as that began has arrived.
        """
        if not self._is_to_show_again:
            return
        self._is_to_show_again = False
        tree = self.context.tree
        tree.render(self._shown)
        tree._begin_version(lambda value: True)
        if not self._aside:
            # What something is still refused was told of as it was refused first.
            with suppress(Exception):
                tree._catch_up()
            tree._advance(None)

    def listening(self) -> list[Delivery]:
        """What notes what a host says, of the run there is and of each that was set aside, which hands it on should it go on."""
        return [self.events, *(run.events for run in self._aside)]

    # -- one run --------------------------------------------------------------------

    def setup(self) -> Element:
        """Runs the body, and the components of the rows its lists have from the start, and answers the element it returned."""
        self._time.set(self.context.clock.time)
        self.events = Delivery(self.context, self.owner)
        self._work.handing = self.handing
        shown = self.owner.run(self._function)
        if not isinstance(shown, Element):
            problem = TypeError(f"{self._function.__name__}() returns the one element that fills the frame, such as "
                            f"box(...), not {shown!r}" + (
                                f": {getattr(shown, '_goes_in', 'put it in one, box(...)')}" if shown is not None else ": is a return missing?"))
            raise blame(problem, "it is written here", begins(self._function))
        self._bring_up_first()
        self._shown = shown
        self.context.tree._follows_drawings = True
        self.context.tree._work, self._work.settle = self._work, self._settle
        return shown

    def stood(self) -> None:
        """Refuses to start without a row that is to be there from the start, but where the version before went on so.

        It is asked once the body has run, and again once what it returned is described.
        """
        failed = [each.error for each in self.failures() if self._before is None or not self._before.went_without(each)]
        if failed:
            raise rows.joined(failed)
        if self._shown is not None:
            self._before, self._is_to_show_again = None, False

    def _bring_up_first(self) -> None:
        """Runs the components of the rows there are from the start, with every value handed on before one is run."""
        work, handing, self.handing = self._work, self.handing, None
        if handing is not None and handing.hands_values:
            handing.body(self.owner, self._function)
            work.begin, self._before = handing.row, handing
        try:
            rows.bring_up(work)
        finally:
            work.begin = work.handing = None
        self.stood()

    def take_lines(self, before: owners.Owner) -> None:
        """Has the feeds take over the lines of the run of a body ``before``, now that this one goes on in the place of that."""
        for each in self._work.feeds:
            each.feed._take_line(before)

    def turn(self) -> None:
        """Hands on what happened, tells what follows the time what it is, has messages heard, calls what is to be called in a
        frame, has rows come and go, and then the effects act.

        What a transition is moving is told the time too before anything is
        called, so that whatever asks where it is is answered as the picture
        of this frame shows it.
        """
        self.show_again()
        tries = boundary.begin_frame(self._work)
        # First, so that what was pressed is looked for where it was last seen.
        self.events.hand_on()
        for try_again in tries:
            try_again()
        self._time.set(self.context.clock.time)
        described = self.context._described()
        if described is not None:
            described._advance(self.context.clock.time, before_the_picture=True)
            # What has gone by this time is shown nowhere, so its row is not there to come back.
            rows.let_go(self._work)
        else:
            # Where the tree let go of everything, as when a value was refused, it is described again. What refuses it
            # still may be what is changed now, and is raised as the picture is drawn if it is not.
            with suppress(Exception):
                self.context.tree.render(self._shown)
        # Before what is called in a frame, for that to act on what arrived.
        for each in [*self._work.feeds]:
            self.events.add(each.hear())
        frame.run(self._work, self.context)
        self._bring_rows()
        self._act()

    def _act(self) -> None:
        """Has the effects act whose sources are others, once all stands as this frame shows it, until none is left to.

        What they write is brought up after each round: rows come and go,
        and the page is laid out again before the next.
        """
        work = self._work
        # A row that is left out may be shown now, and what it gave is then to be called as that of a new one is.
        if (work.has_effects or work.has_boundaries or work.failing or work.has_returned) and self.context._described() is not None:
            effects.act(work, self._stand_before, self._bring_rows)

    def _stand_before(self) -> None:
        """Has all stand as the picture of this frame will show it, for what is called before that.

        A part that failed as it was brought to stand gives way to its fallback, which is to stand too, and so is what a
        row holds that was left out until now.
        """
        work = self._work
        for _ in range(rows.MOST):
            described = self.context._described()
            assert described is not None, "what is described stays so until something of it is refused, which is raised"
            described._stand_before(self.context.clock.time)
            if rows.are_told(work):
                self._bring_rows()
            elif work.has_returned:
                work.has_returned = False
                frame.call(work, self.context)
            else:
                return

    def _settle(self) -> None:
        """Has a part give way that failed as it was painted, for the picture to be painted anew."""
        self._bring_rows()
        self._act()

    def _bring_rows(self) -> None:
        """Has rows come and go as what their lists and conditions follow was written, and calls what the new ones gave to be called."""
        rows.bring_up(self._work, self._begin)

    def _begin(self) -> None:
        """Has the rows just made stand in the tree, where they may be asked where they are, and calls what they gave to be called."""
        self._stand()
        frame.call(self._work, self.context)

    def failures(self) -> list[rows.Failure]:
        """What keeps rows out that are listed now, while all the others go on, or a list from being shown as it is now."""
        return rows.failures(self._work)

    def _stand(self) -> None:
        """Has every element there is to be stand in its tree, and what is not to be let go, but in the middle of its work."""
        for tree in (self.context._described(), *self._work.trees):
            if tree is not None and tree._busy is None:
                tree._catch_up_children()

    def let_go(self) -> None:
        """Ends each row that has left the picture."""
        for each in [*self._work.shows]:
            each.catch_up()
        rows.let_go(self._work)

    def wants(self) -> bool:
        """Whether a picture of the present time may show anything that the last one did not."""
        described = self.context._described()
        return described is None or described._wants(self.context.clock.time)

    def draw(self) -> Element | Tree | None:
        """The tree that shows what the body returned, or that itself, to be described again."""
        self.events.seen()
        described = self.context._described()
        return self._shown if described is None else described

    def finish(self) -> None:
        """Ends all that the body made: runs its cleanups, and lets go of its elements and of what they follow."""
        try:
            errors = self.owner.ended()
            while self._aside:
                errors += self._aside.pop().owner.ended()
            owners.raise_all(errors, f"several cleanups of {self.owner.name} raised as it ended")
        finally:
            self._shown = None
            if self.context._described() is not None:
                self.context.tree.render(None)


def use_bounds(thing: Element, /) -> Readable[Rectangle]:
    """Where a thing is seen, its :attr:`~sigil.elements.Thing.bounds`, as a live value: another whenever that is.

    It is asked for once, in the body of a component, and what it answers is
    given to whatever is to follow the thing, or read in a drawing or a
    computed::

        at, to = use_bounds(card), use_bounds(other)

        def wire(pen: Graphics):
            if at().width and to().width:
                pen.no_fill()
                pen.stroke("#8bd0bd")
                pen.path(route.wire(at(), to(), gap=4))

        size = text(computed(lambda: f"{at().width:.0f} wide"))

    A frame tells it once that is laid out and before its picture is made,
    and what follows it is brought up in that very picture, laid out again
    where the layout reads it. So in a function under
    :func:`~sigil.use_frame` it says what the last picture showed, and what
    follows it stands there as that had it: ask the thing itself,
    ``card.bounds``, for where it is by then. While the thing is not there it is a rectangle
    of zeros, and so it is for good once the component that asked has ended.
    What follows it is worked out with zeros before the first layout too, so
    a drawing asks ``if at().width:`` first, and what divides says what it is
    until then, as ``100 / (at().width or 100)`` does.

    It is counted from the corner of the page. What is put by it is in a box
    that begins there, or takes ``use_bounds(holder)`` of its own holder off.

    Two that go on moving each other are shown as they are after 100 rounds,
    or one more than there are of these values where that is more. They go on
    from there in the next frame, and are warned of once.
    """
    owner = owners.running("use_bounds()", "A sketch that is a class asks self.context.tree.bounds(key) in each frame")
    if isinstance(thing, Hears) and not isinstance(thing, Element):
        raise TypeError(f"use_bounds() takes a thing of the page, and {thing!r} stands in a scene: ask for its bounds, or for "
                        "scene.project(...) of a point of it, in a function under @use_frame, and hand the answer on by a signal")
    if not isinstance(thing, Thing):
        raise TypeError(f"use_bounds() takes a thing that the body made, not {thing!r}: write card = box(...) in the body, "
                        "and use_bounds(card)")
    return observe(thing, owner, owners.nearest()).value


def use_time() -> Readable[float]:
    """The time on the sketch's clock, in seconds, as a live value: another in every frame.

    It is called in the body of a component, and what it answers is given to
    whatever is to move, or read in a drawing or a computed::

        time = use_time()

        def swing(pen: Graphics):
            pen.circle(pen.width / 2 + 140 * sin(time()), 60, 30)

    Whatever follows it is worked out in every frame.
    """
    return owners.running("use_time()", "A sketch that is a class reads self.context.clock.time").time
