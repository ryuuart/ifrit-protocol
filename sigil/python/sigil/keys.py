"""The keyboard as a sketch sees it.

Keys are named as the host names them (``"a"``, ``"Enter"``,
``"ArrowLeft"``, ``" "``). As with the pointer, a key that goes down is
kept until the next step of the clock takes it, and is
:meth:`Keys.just_pressed` in exactly that step.
"""

from __future__ import annotations

__all__ = ["Keys"]


class Keys:
    """Which keys are held down, and which went down or came up since the step before."""

    def __init__(self) -> None:
        self._held: set[str] = set()
        self._pressed_since: set[str] = set()
        self._released_since: set[str] = set()
        self._just_pressed: frozenset[str] = frozenset()
        self._just_released: frozenset[str] = frozenset()

    def pressed(self, name: str) -> bool:
        """Whether the key is held down."""
        return name in self._held

    def just_pressed(self, name: str) -> bool:
        """Whether the key went down since the step before this one."""
        return name in self._just_pressed

    def just_released(self, name: str) -> bool:
        """Whether the key came up since the step before this one."""
        return name in self._just_released

    @property
    def held(self) -> frozenset[str]:
        """Every key held down."""
        return frozenset(self._held)

    def press(self, name: str) -> None:
        """What a host reports: a key went down."""
        if name not in self._held:
            self._held.add(name)
            self._pressed_since.add(name)

    def release(self, name: str) -> None:
        """What a host reports: a key came up."""
        if name in self._held:
            self._held.discard(name)
            self._released_since.add(name)

    def latch(self) -> None:
        """Makes the keys that went down or came up since the last step this step's."""
        self._just_pressed, self._just_released = frozenset(self._pressed_since), frozenset(self._released_since)
        self._pressed_since.clear()
        self._released_since.clear()

    def settle(self) -> None:
        """Ends the step: no key is new any more."""
        self._just_pressed = self._just_released = frozenset()
