"""A sketch kept running while its file is edited.

:class:`Live` reads a sketch file, runs it, and reads it again whenever it
or anything it imported from beside itself changes. A version that fails
to load or to draw never replaces one that worked: the last good frame
stays up and the failure is reported once.

:func:`run` is the loop a host drives: it reloads, runs what a prompt
queued, feeds input, draws a frame and hands it to the host, all on the
thread that called it.
"""

from __future__ import annotations

import os
import sys
import time
import traceback

from . import loader
from ._native import Image
from .session import Session
from .sketch import Sketch

__all__ = ["Clock", "Live", "run"]


class Clock:
    """The sketch's time as a live host keeps it: it can be paused, sped up and set."""

    def __init__(self) -> None:
        self.time = 0.0
        self.playing = True
        self.rate = 1.0

    def tick(self, elapsed: float) -> bool:
        """Moves the clock by wall time that passed; says whether it moved."""
        if not self.playing or self.rate == 0.0:
            return False
        self.time = max(0.0, self.time + elapsed * self.rate)
        return True


class Live:
    """A sketch file, or a sketch made at a prompt, running."""

    def __init__(self, path: str | os.PathLike | None = None, *, sketch: Sketch | None = None,
                 target: str = "live", scale: float | None = None, report=None):
        self.path = None if path is None else os.path.abspath(os.fspath(path))
        self.target = target
        self.scale = scale
        self.clock = Clock()
        #: What went wrong last, as text, or ``None`` while all is well.
        self.error: str | None = None
        #: How many times a version of the sketch was taken up.
        self.generation = 0
        self.image: Image | None = None
        self.session: Session | None = None
        self._report = report or (lambda message: print(message, file=sys.stderr))
        self._stamps: dict[str, float] = {}
        self._dirty = True
        if self.path is not None:
            self._load()
            if self.session is None:
                # Nothing to fall back on yet, so the first failure is the caller's.
                raise RuntimeError(self.error or f"{self.path} could not be read")
        else:
            self._take(sketch or loader.empty())

    # -- versions ---------------------------------------------------------

    def _take(self, sketch: Sketch) -> None:
        session = Session(sketch)
        if self.session is not None:
            session.context.time = self.clock.time
            session.context.pointer = self.session.context.pointer
        session.start()
        self.session = session
        self.generation += 1
        self.error = None
        self._dirty = True

    def _load(self) -> None:
        try:
            self._take(loader.load(self.path))
        except Exception:
            self._fail("reading " + os.path.basename(self.path))
        watched = loader.files(self.session.sketch) if self.session else {self.path}
        watched.add(self.path)
        if self.session:
            watched.update(str(asset) for asset in self.session.context.assets)
        self._stamps = {file: _stamp(file) for file in watched}

    def _fail(self, doing: str) -> None:
        kind, problem, trace = sys.exc_info()
        # The frames of this package are of no use to someone fixing a sketch.
        frames = [frame for frame in traceback.extract_tb(trace)
                  if os.path.dirname(frame.filename) != os.path.dirname(__file__)]
        lines = traceback.format_list(frames) + traceback.format_exception_only(kind, problem)
        message = f"{doing} failed:\n" + "".join(lines).rstrip()
        if message != self.error:
            self._report(message)
        self.error = message

    def poll(self) -> bool:
        """Reads the sketch again if a file it is made of changed; says whether it did."""
        if self.path is None:
            return False
        if all(_stamp(file) == stamp for file, stamp in self._stamps.items()):
            return False
        self._load()
        return True

    def restart(self) -> None:
        """Starts the sketch again from time zero."""
        self.clock.time = 0.0
        sketch = self.session.sketch
        self.session = None
        self._take(sketch)

    def touch(self) -> None:
        """Says something changed that the next frame should show, though the clock did not move."""
        self._dirty = True

    @property
    def namespace(self) -> dict:
        """The namespace the running sketch's code lives in."""
        return self.session.sketch.namespace

    # -- frames -----------------------------------------------------------

    def step(self, elapsed: float) -> Image | None:
        """Moves the clock by ``elapsed`` seconds of wall time and draws.

        Returns the new image, or ``None`` when there is nothing new to
        show: the clock is paused and nothing changed, or drawing failed
        and the last good image stands.
        """
        moved = self.clock.tick(elapsed)
        if not (moved or self._dirty):
            return None
        self._dirty = False
        try:
            frame = self.session.frame(self.clock.time)
            self.image = frame.render(self.target, self.scale)
        except Exception:
            self._fail("drawing a frame")
            return None
        if self.error is not None and not self.error.startswith("reading"):
            self.error = None
        return self.image

    def status(self) -> dict:
        width, height = self.session.settings.size
        return {
            "name": self.session.sketch.name,
            "width": width,
            "height": height,
            "time": round(self.clock.time, 3),
            "playing": self.clock.playing,
            "generation": self.generation,
            "error": self.error,
        }


def _stamp(file: str) -> float:
    try:
        return os.stat(file).st_mtime_ns
    except OSError:
        return -1.0


def run(live: Live, host, *, fps: float | None = None, prompt=None, until=None) -> None:
    """Runs a live sketch on a host until the host closes or ``until()`` says so.

    A host has ``show(image, status)``, ``events()`` returning what input
    arrived since it was last asked, and ``closed``.
    """
    last = time.perf_counter()
    while not host.closed and not (until and until()):
        period = 1.0 / (fps or live.session.settings.fps)
        live.poll()
        if prompt is not None and prompt.drain():
            live.touch()
        for event in host.events():
            _deliver(live, event)
        now = time.perf_counter()
        image = live.step(now - last)
        last = now
        if image is not None:
            host.show(image, live.status())
        elif live.error is not None:
            host.show(None, live.status())
        spare = period - (time.perf_counter() - now)
        if spare > 0:
            time.sleep(spare)


def _deliver(live: Live, event: dict) -> None:
    kind = event.get("type")
    try:
        if kind == "pointer":
            live.session.pointer(event.get("x", 0.0), event.get("y", 0.0), event.get("pressed"),
                                 event.get("inside", True))
            live.touch()
        elif kind == "key":
            name = str(event.get("key", ""))
            live.session.key(name, bool(event.get("pressed", True)))
            live.touch()
        elif kind == "command":
            command = event.get("name")
            if command == "restart":
                live.restart()
            elif command == "toggle":
                live.clock.playing = not live.clock.playing
                live.touch()
    except Exception:
        live._fail("handling input")
