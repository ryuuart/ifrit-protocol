"""A sketch that is a function, being run.

The function under ``@sketch`` is a component: its body runs once, and
returns the one element that fills the frame. A :class:`Component` is one
run of it. It has the methods a session calls of a sketch that is a class,
so either is run by one session: its ``setup`` runs the body, its ``turn``
tells the time and calls what the body gave to be called in a frame, its
``draw`` shows what the body returned, and its ``finish`` ends all the body
made. ``wants`` says whether a picture would show anything new.

:func:`use_time` is what a body asks for to have something follow the time.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress

from sigil.elements.element import Element
from sigil.elements.tree import Tree
from sigil.signals import Readable, Signal
from sigil.signals import owner as owners
from . import frame
from .context import Context

__all__ = ["Component", "use_time"]


class Component:
    """One run of the function of a sketch, from its body to its end."""

    #: What the session lends, there before the body runs.
    context: Context

    def __init__(self, function: Callable[[], Element]):
        self._function = function
        self._time = Signal(0.0)
        self._owner = owners.Owner(function.__name__, self._time)
        # What the body returned, once it has.
        self._shown: Element | None = None
        # Whether no frame has come yet.
        self._new = True

    def at_work(self) -> owners.At:
        """What is open while the package works for this sketch, so that its code is known for a function's."""
        return owners.At(None, self._owner)

    def setup(self) -> Element:
        """Runs the body, and answers the element it returned."""
        self._time.set(self.context.clock.time)
        shown = self._owner.run(self._function)
        if not isinstance(shown, Element):
            raise TypeError(f"{self._function.__name__}() returns the one element that fills the frame, such as "
                            f"box(...), not {shown!r}" + (
                                ": put it in one, box(...)" if shown is not None else ": is a return missing?"))
        self._shown = shown
        self.context.tree._follows_drawings = True
        return shown

    def turn(self) -> None:
        """Tells whatever follows the time what it is now, and calls what the body gave to be called in a frame."""
        self._time.set(self.context.clock.time)
        if self.context._described() is None:
            # Where the tree let go of everything, as when a value was refused, it is described again. What refuses it
            # still may be what is changed now, and is raised as the picture is drawn if it is not.
            with suppress(Exception):
                self.context.tree.render(self._shown)
        first, self._new = self._new, False
        frame.run(self._owner, self.context, first)

    def wants(self) -> bool:
        """Whether a picture of the present time may show anything that the last one did not."""
        described = self.context._described()
        return described is None or described._wants(self.context.clock.time)

    def draw(self) -> Element | Tree | None:
        """The tree that shows what the body returned, or that itself, to be described again."""
        described = self.context._described()
        return self._shown if described is None else described

    def finish(self) -> None:
        """Ends all that the body made: runs its cleanups, and lets go of its elements and of what they follow."""
        try:
            self._owner.end()
        finally:
            self._shown = None
            if self.context._described() is not None:
                self.context.tree.render(None)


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
