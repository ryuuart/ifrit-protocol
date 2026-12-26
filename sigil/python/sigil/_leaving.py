"""Ending with the program that started this one, which holds the other end of standard input.

The input ending means that program is gone, however it went, so nothing
need be sent for it: not where it was killed either.
"""

from __future__ import annotations

import os
import select
import signal
import sys
import threading
import time

if sys.platform == "win32":
    import _winapi
    import msvcrt

__all__ = ["LEAVING", "with_input"]

#: How many seconds this process has to end by itself once its input ended.
LEAVING = 1.0


def with_input() -> threading.Event:
    """An event set when standard input ends, for a loop that can leave by itself; this process is ended soon after if it has not.

    Called before anything that takes long, and before any thread is started.
    """
    ended = threading.Event()
    try:
        read = sys.stdin.fileno()
    except (AttributeError, OSError, ValueError):
        # With no input to begin with, there is nobody at its other end.
        ended.set()
        return ended
    if hasattr(os, "fork"):
        _keep_watch(read)

    def wait() -> None:
        _drain(read)
        ended.set()

    threading.Thread(target=wait, name="sigil input end", daemon=True).start()
    return ended


def _drain(read: int) -> None:
    try:
        if sys.platform == "win32":
            handle = msvcrt.get_osfhandle(read)
            if _winapi.GetFileType(handle) == _winapi.FILE_TYPE_PIPE:
                # A pending synchronous read can block a native module
                # inspecting stdin during import. PeekNamedPipe reports
                # a broken pipe when the window closes its end.
                while True:
                    available, _ = _winapi.PeekNamedPipe(handle, 0)
                    if available:
                        os.read(read, min(available, 4096))
                    else:
                        time.sleep(0.05)
        while os.read(read, 4096):
            pass
    except OSError:
        pass


def _keep_watch(read: int) -> None:
    """Starts a process that ends this one where it does not leave.

    It is a process and not a thread, because one frame may hold the
    interpreter for seconds, in which no other thread of it runs, and because
    the interpreter waits, as it closes, for all that the graphics device was
    handed.
    """
    watched = os.getpid()
    # Its other end is held by this process alone, and closes with it.
    running, held = os.pipe()
    if os.fork():
        os.close(running)
        return
    try:
        # What interrupts everything at the terminal is for the one that is watched.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        os.close(held)
        while running not in (ready := select.select([read, running], [], [])[0]):
            if ready and not os.read(read, 4096):
                gone = select.select([running], [], [], LEAVING)[0]
                # Where it has gone, its number may be another's.
                if not gone and os.getppid() == watched:
                    os.kill(watched, signal.SIGKILL)
                break
    finally:
        os._exit(0)
