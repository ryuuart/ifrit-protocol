"""A sketch that is a function, being run.

The function under ``@sketch`` is a component: its body runs once, and
returns the one element that fills the frame. A :class:`Component` is one
run of it. It has the methods a session calls of a sketch that is a class,
so either is run by one session: its ``setup`` runs the body, its ``turn``
hands on what the pointer and the keys did, tells the time, calls what the
components gave to be called in a frame,
brings the rows of lists and conditions up to them and has the effects act, its ``draw`` shows what
the body returned, and its ``finish`` ends all that was made. ``wants`` says
whether a picture would show anything new, and ``let_go``, called once that is
settled, ends the rows of which nothing is shown any more.

:func:`use_time` is what a body asks for to have something follow the time, and
:func:`use_bounds` to have something follow where a thing is.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress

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


class Component:
    """One run of the function of a sketch, from its body to its end."""

    #: What the session lends, there before the body runs.
    context: Context
    #: What hands on what the pointer and the keys did, there from when the body runs.
    events: Delivery

    def __init__(self, function: Callable[[], Element]):
        self._function = function
        self._time = Signal(0.0)
        #: What the body made, and what it gave to be called later.
        self.owner = owners.Owner(function.__name__, self._time)
        self.owner.work.stand, self.owner.work.rows = self._stand, self._bring_rows
        self.owner.work.check = check_answer
        #: What hands on the values of a version before, where there was one, once the body has run.
        self.handing: Handing | None = None
        # That again, until what the body returned stands.
        self._before: Handing | None = None
        # What the body returned, once it has.
        self._shown: Element | None = None

    def at_work(self) -> owners.At:
        """What is open while the package works for this sketch, so that its code is known for a function's."""
        return owners.At(None, self.owner)

    def setup(self) -> Element:
        """Runs the body, and the components of the rows its lists have from the start, and answers the element it returned."""
        self._time.set(self.context.clock.time)
        self.events = Delivery(self.context, self.owner)
        self.owner.work.handing = self.handing
        shown = self.owner.run(self._function)
        if not isinstance(shown, Element):
            problem = TypeError(f"{self._function.__name__}() returns the one element that fills the frame, such as "
                            f"box(...), not {shown!r}" + (
                                f": {getattr(shown, '_goes_in', 'put it in one, box(...)')}" if shown is not None else ": is a return missing?"))
            raise blame(problem, "it is written here", begins(self._function))
        self._bring_up_first()
        self._shown = shown
        self.context.tree._follows_drawings = True
        self.context.tree._work, self.owner.work.settle = self.owner.work, self._settle
        return shown

    def stood(self) -> None:
        """Refuses to start without a row that is to be there from the start, but where the version before went on so.

        It is asked once the body has run, and again once what it returned is described.
        """
        failed = [each.error for each in self.failures() if self._before is None or not self._before.went_without(each)]
        if failed:
            raise rows.joined(failed)
        if self._shown is not None:
            self._before = None

    def _bring_up_first(self) -> None:
        """Runs the components of the rows there are from the start, with every value handed on before one is run."""
        work, handing, self.handing = self.owner.work, self.handing, None
        if handing is not None and handing.hands_values:
            handing.body(self.owner, self._function)
            work.begin, self._before = handing.row, handing
        try:
            rows.bring_up(work)
        finally:
            work.begin = work.handing = None
        self.stood()

    def take_lines(self, before: Component) -> None:
        """Has the feeds take over the lines of a version before, now that this one goes on in the place of that."""
        for each in self.owner.work.feeds:
            each.feed._take_line(before.owner.work)

    def turn(self) -> None:
        """Hands on what happened, tells what follows the time what it is, has messages heard, calls what is to be called in a
        frame, has rows come and go, and then the effects act.

        What a transition is moving is told the time too before anything is
        called, so that whatever asks where it is is answered as the picture
        of this frame shows it.
        """
        tries = boundary.begin_frame(self.owner.work)
        # First, so that what was pressed is looked for where it was last seen.
        self.events.hand_on()
        for try_again in tries:
            try_again()
        self._time.set(self.context.clock.time)
        described = self.context._described()
        if described is not None:
            described._advance(self.context.clock.time, before_the_picture=True)
            # What has gone by this time is shown nowhere, so its row is not there to come back.
            rows.let_go(self.owner.work)
        else:
            # Where the tree let go of everything, as when a value was refused, it is described again. What refuses it
            # still may be what is changed now, and is raised as the picture is drawn if it is not.
            with suppress(Exception):
                self.context.tree.render(self._shown)
        # Before what is called in a frame, for that to act on what arrived.
        for each in [*self.owner.work.feeds]:
            self.events.add(each.hear())
        frame.run(self.owner.work, self.context)
        self._bring_rows()
        self._act()

    def _act(self) -> None:
        """Has the effects act whose sources are others, once all stands as this frame shows it, until none is left to.

        What they write is brought up after each round: rows come and go,
        and the page is laid out again before the next.
        """
        work = self.owner.work
        # A row that is left out may be shown now, and what it gave is then to be called as that of a new one is.
        if (work.has_effects or work.has_boundaries or work.failing or work.has_returned) and self.context._described() is not None:
            effects.act(work, self._stand_before, self._bring_rows)

    def _stand_before(self) -> None:
        """Has all stand as the picture of this frame will show it, for what is called before that.

        A part that failed as it was brought to stand gives way to its fallback, which is to stand too, and so is what a
        row holds that was left out until now.
        """
        work = self.owner.work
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
        rows.bring_up(self.owner.work, self._begin)

    def _begin(self) -> None:
        """Has the rows just made stand in the tree, where they may be asked where they are, and calls what they gave to be called."""
        self._stand()
        frame.call(self.owner.work, self.context)

    def failures(self) -> list[rows.Failure]:
        """What keeps rows out that are listed now, while all the others go on, or a list from being shown as it is now."""
        return rows.failures(self.owner.work)

    def _stand(self) -> None:
        """Has every element there is to be stand in its tree, and what is not to be let go, but in the middle of its work."""
        for tree in (self.context._described(), *self.owner.work.trees):
            if tree is not None and tree._busy is None:
                tree._catch_up_children()

    def let_go(self) -> None:
        """Ends each row that has left the picture."""
        for each in [*self.owner.work.shows]:
            each.catch_up()
        rows.let_go(self.owner.work)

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
            self.owner.end()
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
