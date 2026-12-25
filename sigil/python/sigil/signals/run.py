"""One run of a function that is done for what it does, such as a drawing, and whether it is to be run again.

A computed is run again whenever it is read after something it read has
changed. A drawing is run where it is painted, which its reader decides:
something it reads may have changed while nothing is painted, and it is
painted anew for other reasons, such as another size. So a :class:`Run` is
of one run alone. It says when what that read may be another, and answers,
when it is asked, whether it is.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .values import Computed, Watcher

__all__ = ["Run"]

# What the function of a run answers where it would have to be run again.
_AGAIN = object()


class Run:
    """The run of a function, made with the function and with what is told of it.

    :meth:`first` runs the function and answers what it does. From then on
    ``notify`` is called, inside the write, where a signal the function
    read may have changed, once until :meth:`is_over` is asked. That brings
    up to date what the function read and answers whether any of it is
    another, running the function in no case.

    ``notify`` is held to what a :class:`~sigil.signals.Watcher` tells.
    Whoever makes a run closes it when it makes the next.
    """

    __slots__ = ("_watcher",)

    def __init__(self, function: Callable[[], Any], notify: Callable[[], object]) -> None:
        waiting = [function]
        self._watcher = Watcher(Computed(lambda: waiting.pop()() if waiting else _AGAIN), notify)

    def first(self) -> Any:
        """Runs the function and answers what it does, or raises what it does."""
        return self._watcher.read()

    def is_over(self) -> bool:
        """Whether something the function read is another than it was, so that it is to be run again."""
        return self._watcher.read() is _AGAIN

    def close(self) -> None:
        """Follows nothing any more."""
        self._watcher.close()
