"""Native objects bound to the thread that made them.

Some of the extension's objects may be let go only on the thread they
were made on: let go on another, the extension reports it and never
frees them. A tree of boxes, a page, a world's renderer and a guest's
reader are such objects. Python lets an object go wherever its last
reference is dropped, and its collector lets go of a cycle on whichever
thread happens to run it. So a maker that holds one of them in a cycle
(an element tree holds itself in cycles, and a sketch whose canvas calls
back into it holds itself through its page) would have it let go on a
thread it was never used on, such as the one a browser preview answers
on.

:func:`bind` ties such an object to the thread making it, through the
maker that holds it. When the maker is let go on another thread, the
object waits for its own, which lets go of everything waiting for it the
next time it binds another or calls :func:`release`. The live loop
releases once a frame.
"""

from __future__ import annotations

import threading
import weakref

__all__ = ["bind", "release"]

# What waits to be let go, by the thread it was made on.
_waiting: dict[int, list] = {}
_lock = threading.Lock()


def bind(holder, native) -> None:
    """Has ``native``, made on this thread and held by ``holder``, let go on this thread once ``holder`` is gone."""
    release()
    weakref.finalize(holder, _let_go, native, threading.get_ident())


def _let_go(native, thread: int) -> None:
    # On its own thread the object is let go as this call returns; on any
    # other it is kept until its own thread releases it.
    if threading.get_ident() != thread:
        with _lock:
            _waiting.setdefault(thread, []).append(native)


def release() -> int:
    """Lets go of everything made on this thread that waits for it; says how many there were."""
    if not _waiting:
        return 0
    with _lock:
        waiting = _waiting.pop(threading.get_ident(), [])
    return len(waiting)
