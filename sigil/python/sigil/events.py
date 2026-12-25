"""What a handler is called with: a press, a move or a turn of the wheel over a thing, or a key.

A thing is given a function for each of these by a word of its own, such as
``on_click`` and ``on_pointer_down``, and the function may take what
happened::

    def take(event: PointerEvent) -> None:
        piece.left, piece.top = event.x, event.y

    piece = box(width=40, height=40, on_pointer_down=take)

One that takes nothing is called with nothing. The names are the DOM's, and
those of the place a body is met at three.js's, spelt as Python spells them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

__all__ = ["KeyboardEvent", "PointerEvent", "WheelEvent"]


class _Sent(Protocol):
    """The way one event goes, which a handler may end, and what keeps the pointer."""

    def stop(self) -> None: ...

    def keep(self, thing: Any) -> None: ...

    def let_go(self, thing: Any) -> None: ...

    def keeps(self, thing: Any) -> bool: ...


class _Alone:
    """The way of an event that was made by hand, as a test of a handler makes one: it goes nowhere."""

    def __init__(self) -> None:
        self._keeper: Any = None

    def stop(self) -> None:
        pass

    def keep(self, thing: Any) -> None:
        self._keeper = thing

    def let_go(self, thing: Any) -> None:
        if self.keeps(thing):
            self._keeper = None

    def keeps(self, thing: Any) -> bool:
        return self._keeper is not None and self._keeper is thing


@dataclass(slots=True, eq=False, kw_only=True)
class _Event:
    #: What happened, as the word it is given by without its ``on_``: ``"click"``, ``"pointer_down"``.
    type: str = ""
    #: The thing whose handler is being called.
    current_target: Any = None
    #: Whether each of these keys was held down.
    shift_key: bool = False
    ctrl_key: bool = False
    alt_key: bool = False
    meta_key: bool = False


@dataclass(slots=True, eq=False, kw_only=True)
class PointerEvent(_Event):
    """Something the pointer did over a thing: a press, a release, a click, or that it moved, came or left.

    ``x`` and ``y`` are where it was on the page, which is what
    ``thing.to_local(x, y)``, ``scene.ray(x, y)`` and every other question of
    where a thing is take. ``point``, ``normal``, ``distance`` and
    ``instance`` say where a body of a scene was met, to what holds it as well
    as to itself, and are ``None`` of what lies on the page.
    """

    x: float = 0.0
    y: float = 0.0
    #: How far it went since the move before.
    movement_x: float = 0.0
    movement_y: float = 0.0
    #: Which button went down or came up: 0 the main one, 1 the middle one, 2 the second.
    button: int = 0
    #: Whether any button was held down.
    pressed: bool = False
    #: The nearest thing under the pointer that the event is on its way out from.
    target: Any = None
    #: Where the body was met, in the scene.
    point: tuple[float, float, float] | None = None
    #: Which way the side that was met faces there, one unit long.
    normal: tuple[float, float, float] | None = None
    #: How far from the camera that was, in units of the scene.
    distance: float | None = None
    #: Which of its places the body was met at, where it is many of one body.
    instance: int | None = None
    _sent: _Sent = field(default_factory=_Alone, repr=False)

    def stop_propagation(self) -> None:
        """Ends the event here: nothing that holds this thing hears it, and nothing further back does.

        In the handler of ``on_pointer_enter`` it does so for as long as the
        pointer is over the thing: what comes after it is not come over, and
        is left where it was, so of several that lie behind each other the
        nearest alone has the pointer. What is left is told so by itself,
        and there it ends nothing.
        """
        self._sent.stop()

    def set_pointer_capture(self) -> None:
        """Has the thing whose handler this is keep the pointer until no button is held.

        While it does, what the pointer does goes to it, wherever on the page
        or off it that is, then to each thing that holds it, outward until a
        handler ends it, and to nothing else. It is for a drag, and is asked
        for while a button is held, as in the handler of
        ``on_pointer_down``.
        """
        self._sent.keep(self.current_target)

    def release_pointer_capture(self) -> None:
        """Has the thing keep the pointer no longer, where it did. The release of the button does so by itself."""
        self._sent.let_go(self.current_target)

    def has_pointer_capture(self) -> bool:
        """Whether the thing keeps the pointer now."""
        return self._sent.keeps(self.current_target)


@dataclass(slots=True, eq=False, kw_only=True)
class WheelEvent(PointerEvent):
    """A turn of the wheel, or two fingers drawn over a pad, over a thing."""

    #: How far, in pixels as a browser counts them: more than 0 is to the right, and down.
    delta_x: float = 0.0
    delta_y: float = 0.0


@dataclass(slots=True, eq=False, kw_only=True)
class KeyboardEvent(_Event):
    """A key that went down or came up. Nothing has the keyboard to itself, so every thing that listens hears every key."""

    #: The key, as :class:`sigil.keys.Keys` names it: ``"a"``, ``"Enter"``, ``"ArrowLeft"``.
    key: str = ""
