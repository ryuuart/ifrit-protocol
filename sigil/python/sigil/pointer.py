"""The pointer as a sketch sees it.

A host says where the pointer is and whether it is held down, whenever it
learns so. A sketch reads it while its data changes, in steps of the
clock, so a press is kept until the next step takes it: it is
:attr:`Pointer.just_pressed` in exactly that step, however many frames or
steps come between, and is still seen if the pointer was let go before
the step came.
"""

from __future__ import annotations

__all__ = ["Pointer"]


class Pointer:
    """Where the pointer is on the frame, in units, whether it is held down, and what changed."""

    def __init__(self) -> None:
        self.x = 0.0
        self.y = 0.0
        self.pressed = False
        #: Whether the pointer is over the frame.
        self.inside = False
        #: Whether it was pressed since the step before this one.
        self.just_pressed = False
        #: Whether it was let go since the step before this one.
        self.just_released = False
        self._pressed_since = False
        self._released_since = False

    def move(self, x: float, y: float, pressed: bool | None = None, inside: bool = True) -> None:
        """What a host reports: the pointer at ``(x, y)``, held down or not."""
        self.x, self.y, self.inside = float(x), float(y), bool(inside)
        if pressed is None or bool(pressed) == self.pressed:
            return
        self.pressed = bool(pressed)
        if self.pressed:
            self._pressed_since = True
        else:
            self._released_since = True

    def latch(self) -> None:
        """Makes the presses and releases since the last step this step's."""
        self.just_pressed, self.just_released = self._pressed_since, self._released_since
        self._pressed_since = self._released_since = False

    def settle(self) -> None:
        """Ends the step: what was just pressed or released is no longer new."""
        self.just_pressed = self.just_released = False
