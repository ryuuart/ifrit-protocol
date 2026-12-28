"""The error boundary: a part of a sketch that may fail by itself, and what stands in its place then.

A :class:`Boundary` is a list of one row, as a condition is: the part, or
the fallback that is there once something in that raised. The owner of the
part's row leads to it, so whatever of the part raises, its body, a value it
shows, a drawing, a function of a frame or an effect, is handed to it by
:meth:`~sigil.signals.owner.Owner.handed`, which goes from the component it
was raised in outwards. The fallback's own owner does not, so what is
raised in one goes on to the next boundary out.

It only notes the error as that is handed to it, wherever the package is at
work then. The part ends, whole and at once, when rows are next brought
up, and before the fallback is made. What was being painted meanwhile is
broken off with :class:`~sigil.signals.owner.BrokenOff`, and painted again
once the fallback is there.

The part is tried again once in a frame at the most, so that one which goes
on failing ends in every frame with its fallback there. What asks for it in
the frame the part failed in, as a function of the new fallback does that is
called at once, is answered in the next: :func:`begin_frame` says which those
are.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable
from functools import partial
from typing import Any

from sigil._called import takes
from sigil._reports import beside, is_told_by, raised_at, told, unraised
from . import owner as owners
from .components import _check_component, _computed
from .rows import Failure, Known, Made, Row, Rows
from .values import Computed, Signal, _again

__all__ = ["begin_frame", "error_boundary"]

# Given the error and what tries again, the error alone, or nothing.
_Fallback = Callable[[Exception, Callable[[], None]], object] | Callable[[Exception], object] | Callable[[], object]


class _Part:
    """What the part is known by, in every version of a sketch."""

    def __repr__(self) -> str:
        return "the part"


_PART = _Part()


class _Caught:
    """One time that the part failed, which the fallback made for it is known by: the ``error``, and what else was raised.

    ``is_new`` says that the frame it failed in still goes on, and
    ``is_asked`` that the part was asked for again in that.
    """

    __slots__ = ("error", "others", "is_new", "is_asked", "_boundary")

    def __init__(self, error: Exception, boundary: Boundary) -> None:
        self.error, self.others, self._boundary = error, [error], boundary
        self.is_new, self.is_asked = True, False

    def try_again(self) -> None:
        """Has the part made once more, in this frame or, where it failed in this very one, in the next."""
        if owners._place is not None and owners._place.makes:
            raise RuntimeError("the function that tries again is called in the body of a component, where the part would fail "
                               "and be tried without end: give it to what is to call it, as in on_click=try_again")
        state = self._boundary._state
        if state.peek() is self:
            # What only reads is refused here too where the part is to wait.
            state.set(self if self.is_new else None)
            self.is_asked = True


class Boundary(Rows):
    """The part that ``component`` makes, or once that failed what ``fallback`` does with the first ``taking`` of what it is given."""

    __slots__ = ("_state", "_said")

    def __init__(self, component: Callable[[], object], fallback: Callable[..., object], taking: int) -> None:
        self._state: Signal[_Caught | None] = Signal(None)
        # Warns of what was caught, once.
        self._said: Callable[[], None] | None = None
        part = Made("error_boundary", None, component, (None,))

        def known(_: object) -> Known:
            caught = self._state()
            return Known((_PART if caught is None else caught,), None, caught, False)

        def row(key: Any, place: int) -> tuple[Made, Callable[[], object], None]:
            if key is _PART:
                return part, component, None
            given = key.error, key.try_again
            return part._replace(component=fallback, fallback=True), partial(fallback, *given[:taking]), None

        super().__init__(part._replace(row=None), known, row, (component, fallback))
        self.owner.work.has_boundaries = True

    @property
    def _part(self) -> list[Row]:
        """The row of the part, while that goes on."""
        return [row for row in self._listed if row.key is _PART]

    def rests(self) -> bool:
        # On its way out too a part that failed gives way, since it is drawn until it has gone.
        return super().rests() and not (self._part and self._state.peek() is not None)

    def guards(self, key: Hashable) -> bool:
        return key is _PART

    def take(self, error: Exception) -> bool:
        caught = self._state.peek()
        if caught is not None:
            if not self._part:
                # It has ended, and something that it made is shown outside of it all the same.
                return False
            # The part goes on until rows are brought up, so more of it may fail.
            if not any(is_told_by(error, other) for other in caught.others):
                caught.others.append(error)
                beside(caught.error, [error])
            return True
        if self.owner.has_ended:
            return False
        work = self.owner.work
        caught = _Caught(_as_raised(error), self)
        work.caught.append(caught)
        self._state._hold(caught)
        # What is said is said once the fallback is there, since whoever runs the sketch may have a warning be an error.
        self._said = partial(owners.warn_once, work, partial("{!r} shows its fallback, since the part failed:\n{}".format,
                             self.made, told(error)), raised_at(error) or self.site, "raised here")
        return True

    def bring_up(self) -> None:
        caught = self._state.peek()
        for row in self._part if caught is not None else ():
            self._listed = [each for each in self._listed if each is not row]
            row.leaving = True
            beside(caught.error, row.owner.ended())
        super().bring_up()
        said, self._said = self._said, None
        if said is not None:
            said()

    def _fail(self, failed: list[Failure]) -> None:
        super()._fail([each for each in failed if not (
            each.row == (_PART,) and self.take(each.error) or self.owner.handed(each.error))])

    def refuse(self, place: Hashable, error: Exception | None, row: Row | None = None) -> None:
        if error is None or row is None or not row.owner.handed(error):
            super().refuse(place, error, row)


def begin_frame(work: owners.Work) -> list[Callable[[], None]]:
    """Begins another frame for the parts that failed in the last, and answers what tries those again that were asked for in it.

    A part that failed as the body ran did so in the first frame of that run.
    """
    if not work.caught or work.turn == work.began:
        return []
    earlier, work.caught = work.caught, []
    for each in earlier:
        each.is_new = False
    return [each.try_again for each in earlier if each.is_asked]


def _as_raised(error: Exception) -> Exception:
    """An error to keep and to give to the fallback: as the author's own code raised it, though it is told as what follows that."""
    cause = error.__cause__
    while type(error) is RuntimeError and isinstance(cause, Exception) and str(error).endswith(
            f"{type(cause).__name__}: {cause}"):
        error, cause = cause, cause.__cause__
    # What was being shown is held by the frames of the error itself.
    return unraised(error, _again(error))


def error_boundary(component: Callable[[], object], fallback: _Fallback) -> Computed[Computed[Any] | None]:
    """What ``component()`` answers, and once anything of that failed what ``fallback(error, try_again)`` does, as a computed.

    It has one part of a sketch fail by itself, while everything else goes
    on. In a body it is written where the part is to stand::

        def broken(error, try_again):
            return box(text(f"No meter: {error}"), box("Try again", on_click=try_again))

        row(meter("left"), error_boundary(lambda: meter("right"), broken))

    ``component`` is one as :func:`~sigil.signals.when` takes: it runs once,
    and what it makes, the functions it gives to be called later among it, is
    of the part. Its body may raise, or a computed or another value that is
    shown in it, a drawing, a function under :func:`~sigil.use_frame`, one
    given to :func:`~sigil.effect` or :func:`~sigil.on_mount`, or a handler
    of a thing in it. All the part ends then, by its cleanups, and the
    fallback is run once and stands there instead, in the picture of that
    very frame.

    The fallback is a component too. It is given the error and a function of
    no arguments that has the part tried again, or the error alone, or
    nothing, as it asks; a parameter with a default is not given. That runs ``component`` once more, from the
    beginning, and ends the fallback. A handler, an effect or a function of a
    frame calls it, and not the body of the fallback itself. The part is
    tried once in a frame at the most: asked for in the very frame in which
    it failed, as by ``on_mount(try_again)`` in the fallback, it is tried in
    the next, and the fallback stands until then.

    The fallback stays until that is called, also where the value that
    failed is right again. To have the part tried whenever a value is
    another write ``effect(value, try_again, defer=True)`` in the fallback.

    What is raised in the fallback goes to the next boundary out, and with none
    is told as it is anywhere else. A row of ``each`` or ``when`` that fails as
    it is made is left out by itself and does not come here: for each of
    them to have a fallback, have the component of the row answer one of these.

    What was caught is warned of once, with the lines it was raised on.
    """
    place = owners._place
    if place is not None:
        place.making("error_boundary")
    owners.running("error_boundary()", "A sketch that is a class catches what draw(self) raises itself, with try")
    _check_component("error_boundary", component, "nothing")
    _check_component("error_boundary", fallback, "the error and a function that tries again", " for its fallback")
    taking = takes(fallback, 2)
    if taking is None:
        raise TypeError(f"{getattr(fallback, '__name__', 'the fallback')}() is given the error and a function that tries again by "
                        "error_boundary, and asks for more: give what is missing where it is written, as in "
                        "lambda error, try_again: broken(name, error, try_again)")
    rows = Boundary(component, fallback, taking)
    return _computed(lambda: next(iter(rows.children()), None), rows.made._replace(refuse=rows.refuse))
