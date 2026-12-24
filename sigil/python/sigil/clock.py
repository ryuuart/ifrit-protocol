"""A sketch's clock under a fixed step.

The clock is moved to a time by whoever runs the sketch. Between two
moments it stops at every whole step that passed, so that whatever
changes the sketch's data changes it in steps of one length however far
apart the moments are; then it stands at the moment that is shown, with
:attr:`Clock.overstep_fraction` saying how far that moment is past the last
step. Nothing here reads the time of day.
"""

from __future__ import annotations

from typing import Iterator

__all__ = ["Clock", "TOLERANCE"]

#: How close to a whole step, as a fraction of one, the time passed must
#: come for that step to be taken. A shown frame whose interval is the
#: step give or take this much runs exactly one step, so a display that
#: keeps the step's pace does not beat between none and two.
TOLERANCE = 0.25


class Clock:
    """Seconds on a sketch's clock, moved in fixed steps of ``time_step`` seconds."""

    def __init__(self, time_step: float):
        if not time_step > 0:
            raise ValueError("a clock steps by more than zero seconds")
        #: Seconds on the clock: the step being taken, or the moment shown.
        self.time = 0.0
        #: Seconds the clock moved: the step while a step is taken, and
        #: the time since the moment shown before while one is shown.
        self.delta = 0.0
        #: How many moments were shown before this one.
        self.frame_count = 0
        #: Seconds a step lasts.
        self.time_step = float(time_step)
        #: How far the moment shown is past the last step, as a fraction
        #: of a step: 0 at the step, never a whole one.
        self.overstep_fraction = 0.0
        # Steps are counted from an origin so that adding never drifts.
        self._origin = 0.0
        self._steps = 0
        self._shown = 0.0

    @property
    def stepped(self) -> float:
        """The time of the last step taken."""
        return self._origin + self._steps * self.time_step

    def steps_to(self, time: float) -> Iterator[float]:
        """Moves the clock to ``time``, stopping at each whole step that passed on the way.

        Each stop is yielded with :attr:`time` at that step and
        :attr:`delta` the :attr:`time_step`. Once the steps are taken the
        clock stands at ``time``, with :attr:`overstep_fraction` set. A time
        before the last step sets the clock back there and takes none.
        """
        time = float(time)
        if time < self.stepped - self.time_step * TOLERANCE:
            self._origin, self._steps = time, 0
            self._shown = time
        else:
            passed = (time - self.stepped) / self.time_step
            for _ in range(int(passed + TOLERANCE)):
                self._steps += 1
                self.time = self.stepped
                self.delta = self.time_step
                yield self.time
        self.show(time)

    def show(self, time: float) -> None:
        """Stands the clock at a moment to be shown, after the steps that lead to it."""
        self.time = float(time)
        self.delta = self.time - self._shown
        self._shown = self.time
        self.overstep_fraction = min(max((self.time - self.stepped) / self.time_step, 0.0), 1.0)

    def jump(self, time: float) -> None:
        """Stands the clock at ``time`` with no step taken on the way, as a clock that starts there."""
        self._origin, self._steps = float(time), 0
        self._shown = float(time)
        self.show(time)

    def restep(self, time_step: float) -> None:
        """Takes steps of a new length from the last step on."""
        if not time_step > 0:
            raise ValueError("a clock steps by more than zero seconds")
        self._origin, self._steps = self.stepped, 0
        self.time_step = float(time_step)
