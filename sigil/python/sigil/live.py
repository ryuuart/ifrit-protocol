"""A sketch kept running while its file is edited.

:class:`Live` reads a sketch file, runs it, and reads it again whenever it
or anything it imported from beside itself changes. Reading it again does
not start it again: the running instance keeps its data and its clock and
takes the new code, and ``setup`` does not run; only :meth:`Live.restart`
finishes the instance and starts a new one. A sketch that is a function goes
on in the same way where only code that runs later was edited. Where
something its body ran was, the body runs again in the same session, on the
same clock and page and with the values that the variables had, and once that
has drawn the version before it ends. A version that fails to load
or to draw never replaces one that worked: the last good code runs on,
the last good frame stays up, and the failure is reported once.

A frame is drawn at the size it is shown, where whoever shows it says what
that is by :meth:`Live.look`: a tall sheet fitted in a window has a few of its
pixels on the screen, and no others are made. Nobody having said, it has the
sketch's own ``pixel_ratio``.

:func:`run` is the loop a host drives: it reloads, runs what a prompt
queued, feeds input, draws a frame and hands it to the host, all on the
thread that called it.
"""

from __future__ import annotations

import gc
import math
import os
import sys
import time
from collections.abc import Callable
from dataclasses import replace

from . import guest, loader, reload
from ._device import forget
from ._handing import Handing
from ._keeping import Kept
from ._native import Image
from ._reports import told
from ._saving import Save, goes_on, keeping
from .session import Drawn, Session
from .signals.rows import Failure, joined, newly
from .sketch import Sketch, _from_namespace

__all__ = ["CATCH_UP", "Live", "Playback", "run"]

#: The most seconds the clock moves for one shown frame, so that a stall
#: (a slow frame, a sleep, a breakpoint) is not followed by every step it
#: missed. One whole frame of a sketch that shows fewer than four a second
#: is longer, and is not cut short.
CATCH_UP = 0.25

# The fewest pixels the longer side of a sketch is drawn with for a viewer that shows it smaller still, as a window
# drawn together to nearly nothing does.
_FEWEST_PIXELS = 256.0

# What asks the program to stop, which passes through. Anything else a
# version of a sketch raises is that version's failure, which the host
# shows and outlives: a panic in native code among them, which reaches
# Python as an exception that does not derive from Exception.
_STOPPING = (KeyboardInterrupt, SystemExit, GeneratorExit)


class Playback:
    """The sketch's time as a live host keeps it: it can be paused, sped up and set."""

    def __init__(self) -> None:
        self.time = 0.0
        self.playing = True
        self.playback_rate = 1.0

    def tick(self, delta: float) -> bool:
        """Moves the clock by wall time that passed; says whether it moved."""
        if not self.playing or self.playback_rate == 0.0:
            return False
        self.time = max(0.0, self.time + delta * self.playback_rate)
        return True


class Live:
    """A sketch file, or a sketch made at a prompt, running."""

    def __init__(self, path: str | os.PathLike | None = None, *, sketch: Sketch | None = None,
                 target: str = "live", pixel_ratio: float | None = None, report=None):
        self.path = None if path is None else os.path.abspath(os.fspath(path))
        self.target = target
        #: The pixels a unit every frame is drawn at, whatever size it is shown at; ``None`` leaves that to the
        #: sketch's own and to :meth:`look`.
        self.pixel_ratio = pixel_ratio
        # How many of the screen's pixels a unit takes, as was said last; how many the last frame was drawn with; and
        # how many it was last tried with, which is another where that was refused.
        self._looked: float | None = None
        self._drawn_at: float | None = None
        self._tried_at: float | None = None
        # Whether the sketch reads the frame before, as its frames have shown; and whether that is of a version before
        # the one that runs, whose next frame says it anew.
        self._reads_past = False
        self._reads_unknown = True
        self.playback = Playback()
        #: What went wrong last, as text, or ``None`` while all is well.
        self.error: str | None = None
        #: How many times a version of the sketch was taken up.
        self.generation = 0
        #: The last frame that drew, as it was drawn.
        self.drawn: Drawn | None = None
        self.session: Session | None = None
        self._report = report or (lambda message: print(message, file=sys.stderr))
        self._stamps: dict[str, float] = {}
        # Whether a frame is due though the clock did not move, and whether that is to have a picture whatever it shows.
        self._dirty = self._owed = True
        # What puts the code that last drew back, while a new version has not drawn yet; and what puts back each piece
        # of code that versions since then gave to what goes on running.
        self._undo = None
        self._patches: list[Callable[[], None]] = []
        # What the running sketch held as it was first saved since the last picture, which goes back with its code.
        self._kept: Kept | None = None
        # The session that last drew, while another that takes its place has not.
        self._outgoing: Session | None = None
        # The version that took up the values of the one before and has not drawn yet, to begin anew where it cannot.
        self._took: Sketch | None = None
        # What keeps rows of the running function out, and the same as an error says it.
        self._failures: list[Failure] = []
        self._without: str | None = None
        # Whether the lines that says may have moved since it was made, as another version was taken or put back.
        self._moved = False
        # What handlers raised in the last frame in which any did, as an error says it, until a picture is made without.
        self._raised: str | None = None
        # Whether the error is of a version that was put back: it stands
        # while the code before it draws, until another version is taken.
        self._rejected = False
        if self.path is not None:
            # Nothing to fall back on yet, so the first failure is the caller's, who is told of it once.
            tell, self._report = self._report, lambda message: None
            self._load()
            self._report = tell
            if self.session is None:
                raise RuntimeError(self.error or f"{self.path} could not be read")
        else:
            self._start(sketch or loader.empty())

    # -- versions ---------------------------------------------------------

    def _start(self, sketch: Sketch, handing: Handing | None = None) -> None:
        """Runs a sketch from its ``setup``, on a clock that starts where the live clock is.

        One that takes the place of another ends that first. Where either is
        a function, the other goes on until the new one has drawn, and stays
        where that fails. ``handing`` gives a function the values of another,
        and has its feeds go on with the lines of that.
        """
        session = Session(sketch)
        session._handing = handing
        session.context.clock.jump(self.playback.time)
        if self.session is not None:
            session.context.pointer = self.session.context.pointer
            session.context.keys = self.session.context.keys
            if sketch._is_function or self.session.sketch._is_function:
                session.start()
                self._replace(session)
                return
            self._settle()
            self.session.finish()
        session.start()
        self.session = session
        # What the sketch before held, such as an open video, goes with it: its context may be in a cycle with it,
        # and the collector seldom comes by itself while a session runs.
        gc.collect()
        self._taken()

    def _replace(self, session: Session) -> None:
        """Has a session that started draw from now on, and ends the one before it once it has."""
        undrawn, self.session = self.session, session
        if self._outgoing is None:
            if undrawn._aside:
                # What runs there has not drawn either, and the version that did goes on for as long as this has not.
                session._take_lines(undrawn)
                self._end(undrawn._go_back)
            self._outgoing = undrawn
        else:
            session._take_lines(undrawn)
            self._end(undrawn.finish)

        session._replaced = self._outgoing

        def revert() -> None:
            self.session, self._outgoing = self._outgoing, None
            self._end(session.finish)

        self._undo = revert
        self._taken()
        # What it started without, the one before was without as well, and it was told of there.
        self._take_failures()

    def _settle(self) -> None:
        """Holds on to the version that runs: nothing of the one before it is needed any more.

        What that held, such as an open video, is let go: it is in cycles
        with its drawings, and the collector seldom comes by itself while a
        session runs.
        """
        self._undo = self._took = self._kept = None
        self._patches.clear()
        self.session._is_first = False
        if self.session._aside:
            self._end(self.session._end_before)
            gc.collect()
        if self._outgoing is not None:
            outgoing, self._outgoing, self.session._replaced = self._outgoing, None, None
            self.session._take_lines(outgoing)
            self._end(outgoing.finish)
            del outgoing
            gc.collect()

    def _end(self, ending: Callable[[], None]) -> None:
        """Calls what ends a session, or begins to. What that raises is reported, and stops nothing."""
        try:
            ending()
        except _STOPPING:
            raise
        except BaseException:
            self._report(self._problem("ending the version before"))

    def _taken(self) -> None:
        self.session._forget()
        self.generation += 1
        self.error = self._raised = None
        self._rejected = False
        self._dirty = self._owed = self._moved = self._reads_unknown = True

    def _reload(self, sketch: Sketch, kept: Kept | None) -> None:
        """Gives the running instance a new version's code, keeping its data and its clock. ``kept`` is what it held before that was read."""
        if goes_on(self.session.sketch, sketch):
            self._save(sketch, kept)
            return
        if sketch._is_function or self.session.sketch._is_function:
            self._start(sketch)
            return
        undo = reload.patch(self.session.sketch.namespace, sketch.namespace)
        # The declared class is now the running one where the two share a name.
        sketch = replace(_from_namespace(sketch.namespace, sketch.path), _read=sketch._read)
        if not isinstance(self.session.instance, sketch.make):
            # The file now declares a different class: there is nothing to give the new code to. The session is
            # held by no name here, so that starting the other lets it go.
            self._start(sketch)
            return
        session = self.session
        previous = session.sketch
        session.take_settings(sketch)

        def revert() -> None:
            undo()
            session.take_settings(previous)

        self._undo = revert
        self._taken()

    def _run_again(self, sketch: Sketch, handing: Handing) -> None:
        """Has the body of the running function, edited, run again in its session, and the version before end once it has drawn.

        Where its settings were edited, and where the version before it is
        of another session, it is started in one of its own.
        """
        session = self.session
        if self._outgoing is not None or sketch.settings != session.settings:
            self._start(sketch, handing)
            return
        session._begin_again(sketch, handing, self.playback.time, self._reads_past)
        if len(session._aside) > 1:
            self._end(lambda: session._end_before(1))
        self._undo = lambda: self._end(session._go_back)
        self._taken()
        # What it started without, the one before was without as well, and it was told of there.
        self._take_failures()

    def _save(self, sketch: Sketch, kept: Kept) -> None:
        """Puts what was edited of a running function in its place, or has its body run again with the values it had."""
        save = Save(self.session, sketch)
        undo = save.in_place()
        if undo is not None:
            self._patches.append(undo)
            self._taken()
            return
        self._end(self.session._leave)
        undo = save.patch()
        handing = save.handing()
        try:
            self._run_again(sketch, handing)
        except _STOPPING:
            raise
        except BaseException:
            undo()
            if not handing.handed:
                raise
            # Its body may have altered what it shares with the one that goes on.
            kept.put_back()
            self._begin_anew(sketch)
        else:
            self._patches.append(undo)
            self._took = sketch if handing.handed else None

    def _begin_anew(self, sketch: Sketch) -> None:
        """Starts a version that failed with the values it was given once more, without them."""
        problem = sys.exception()
        # Read once more, since the values were given to the names at the top of its file too.
        sketch = loader.load(sketch.path, sketch._read.texts[sketch.path])
        save = Save(self.session, sketch)
        undo = save.patch()
        try:
            self._run_again(sketch, save.handing(values=False))
        except BaseException:
            undo()
            raise
        self._patches.append(undo)
        assert problem is not None, "it is called while what the version raised is handled"
        self._report(f"{sketch.name} began anew, since its new version could not go on from the values it had:\n"
                     f"{told(problem)}")

    def _put_back(self) -> bool:
        """Puts back the version that last drew, where another took its place and has not drawn; says whether one had."""
        if self._undo is None and not self._patches:
            return False
        while self._patches:
            self._patches.pop()()
        if self._undo is not None:
            self._undo()
        if self._kept is not None:
            self._kept.put_back()
        self._answer_imports()
        self._undo = self._took = self._kept = None
        self._moved = self._reads_unknown = True
        return True

    def _answer_imports(self) -> None:
        """Has the files beside the sketch be those of the version that goes on, where another was read since."""
        if self.session.sketch._read is not None:
            self.session.sketch._read.bring_back()

    def _load(self) -> None:
        kept = None if self.session is None else keeping(self.session)
        try:
            sketch = loader.load(self.path, after=None if self.session is None else self.session.sketch)
            if self.session is None:
                self._start(sketch)
            else:
                self._reload(sketch, kept)
                if self._undo is not None or self._patches:
                    self._kept = self._kept or kept
        except _STOPPING:
            raise
        except BaseException:
            self._fail("reading " + os.path.basename(self.path))
            if kept is not None:
                kept.put_back()
            if self.session is not None:
                self._answer_imports()
        watched = loader.files(self.session.sketch) if self.session else {self.path}
        watched.add(self.path)
        self._stamps = {file: _stamp(file) for file in watched}

    def adopt(self) -> bool:
        """Runs a sketch declared at the prompt in place of the one running; says whether it did.

        A function whose body raises is reported, and what was running runs on.
        """
        try:
            declared = _from_namespace(self.namespace)
        except LookupError:
            return False
        if declared.make is self.session.sketch.make:
            return False
        try:
            self._start(declared)
        except _STOPPING:
            raise
        except BaseException:
            if not declared._is_function:
                raise
            self._fail("starting " + declared.name)
            self._rejected = True
            return False
        return True

    def _fail(self, doing: str) -> None:
        message = self._problem(doing)
        if message != self.error:
            self._report(message)
        self.error = message

    @staticmethod
    def _problem(doing: str) -> str:
        """What the exception being handled says to someone writing a sketch."""
        problem = sys.exception()
        assert problem is not None, "an exception is being handled"
        return f"{doing} failed:\n{told(problem)}"

    def poll(self) -> bool:
        """Reads the sketch again if a file it is made of changed; says whether it did."""
        if self.path is None:
            return False
        if all(_stamp(file) == stamp for file, stamp in self._stamps.items()):
            return False
        self._load()
        return True

    def open(self, path: str | os.PathLike) -> None:
        """Runs another sketch file in place of the one running, from its ``setup`` at time zero.

        Raises whatever reading the file raises, and the sketch that was
        running runs on.
        """
        path = os.path.abspath(os.fspath(path))
        sketch = loader.load(path)
        before = self.path, self.playback.time
        self.path = path
        self.playback.time = 0.0
        try:
            self._start(sketch)
        except BaseException:
            if sketch._is_function:
                self.path, self.playback.time = before
            raise
        watched = loader.files(sketch) | {path}
        self._stamps = {file: _stamp(file) for file in watched}

    def restart(self) -> None:
        """Finishes the running instance and starts a new one from ``setup``, at time zero."""
        # Read before anything is let go, so that what runs runs on where the file cannot be.
        sketch = self._read_again()
        self.playback.time = 0.0
        self._settle()
        self.session.restart(sketch)
        self._taken()

    def _read_again(self) -> Sketch | None:
        """The running function as its file was read first, with nothing at the top of it changed since, or ``None``."""
        sketch = self.session.sketch
        return None if sketch._read is None or not sketch._is_function else loader.load(sketch.path, sketch._read.texts[sketch.path])

    def touch(self) -> None:
        """Says something changed that the next frame should show, though the clock did not move."""
        self._dirty = self._owed = True

    @property
    def namespace(self) -> dict:
        """The namespace the running sketch's code lives in."""
        return self.session.sketch.namespace

    # -- how large it is shown --------------------------------------------

    @property
    def finest_pixel_ratio(self) -> float:
        """The most pixels a unit a frame is drawn with: the ones asked for as this was made, or else the sketch's own."""
        return self.session.settings.pixel_ratio if self.pixel_ratio is None else self.pixel_ratio

    def look(self, pixel_ratio: float | None) -> None:
        """Says how many of the screen's pixels a unit of the sketch is shown with, which the next frames are drawn with.

        They are never more than :attr:`finest_pixel_ratio`, past which a
        viewer enlarges what it has, nor so few that nothing could be made
        out. ``None`` says that nobody shows it at a size any more.

        This runs none of the sketch's body again, and where it comes to the
        pixels the last frame has already, nothing is drawn. What is drawn is
        a frame like every other, in which the functions under
        :func:`~sigil.use_frame` are called. It changes
        nothing for a ``pixel_ratio`` that was asked for by name, nor for a
        sketch that reads the frame before with
        :func:`~sigil.compositor.previous`: at another size that is gone.
        """
        if pixel_ratio is not None and not (math.isfinite(pixel_ratio) and pixel_ratio > 0.0):
            raise ValueError(f"a unit is shown with a number of pixels above 0, not {pixel_ratio!r}")
        self._looked = pixel_ratio
        if self._tried_at != self._shown_ratio():
            self.touch()

    def _shown_ratio(self) -> float:
        """The pixels a unit the next frame is to be drawn with."""
        return self._ratio_for(self._looked)

    def _ratio_for(self, looked: float | None) -> float:
        """The pixels a unit a frame is drawn with where the sketch is shown with so many of the screen's."""
        finest = self.finest_pixel_ratio
        if self.pixel_ratio is not None or looked is None or self._reads_past:
            return finest
        return min(finest, max(looked, _FEWEST_PIXELS / max(self.session.settings.size)))

    def whole(self) -> Image | None:
        """The pixels of the frame on show at :attr:`finest_pixel_ratio`, drawn anew where it is shown with fewer.

        ``None`` where there is no frame, or it could not be drawn so,
        which :attr:`error` then tells of.
        """
        if self.drawn is None or self._drawn_at == self.finest_pixel_ratio:
            return self.image
        looked, self._looked = self._looked, None
        try:
            self.touch()
            drawn = self.step(0.0)
        finally:
            self._looked = looked
            self.touch()
        return None if drawn is None or self._drawn_at != self.finest_pixel_ratio else drawn.image()

    # -- frames -----------------------------------------------------------

    @property
    def image(self) -> Image | None:
        """The pixels of the last frame that drew, read back from the device when it was drawn there."""
        return None if self.drawn is None else self.drawn.image()

    def step(self, delta: float) -> Drawn | None:
        """Moves the clock by ``delta`` seconds of wall time, at most :data:`CATCH_UP` or one frame of the sketch, and draws.

        Returns the new frame as it was drawn, or ``None`` when there is
        nothing new to show: the clock is paused and nothing changed, a
        sketch that is a function had its frame and nothing it shows is
        another, or drawing failed and the last good frame stands. A frame
        in which something stands in for a picture still on its way, as a
        video's that was just sought does, is drawn again until that has
        come.
        """
        moved = self.playback.tick(min(delta, max(CATCH_UP, 1.0 / self.session.settings.fps)))
        if not (moved or self._dirty):
            return None
        self._dirty = False
        ratio = self._shown_ratio()
        if ratio != self._tried_at:
            # What the device keeps for this run of frames is of the size before, and would go only frames later: a sketch
            # that stands still draws none.
            forget(self.session._stream)
        if self.session._live is not None:
            # A frame is painted for the pixels it is to have, not for those of the one before.
            self.session._live = ratio
        self._tried_at = ratio
        without = self._failures
        try:
            frame = self.session._next(self.playback.time, ratio, self._owed)
            added = self._take_failures()
            if added:
                self._tell(added)
            if frame is None:
                self._is_well(drew=False)
                # The last frame stands, and where something in that stands in for a picture on its way, it is looked for.
                self._dirty = self.drawn is not None and self.drawn._behind
                return None
            self._reads_past = frame.feeds_back or self._reads_past and not self._reads_unknown
            self._reads_unknown = False
            painted, ratio = ratio, self._shown_ratio()
            self._tried_at = ratio
            self.drawn = frame.draw(self.target, ratio)
            self._drawn_at = ratio
        except _STOPPING:
            raise
        except BaseException as problem:
            self._take_raised(drew=False, known=problem)
            if (self._undo is not None or self._patches) and self._ratio_for(self._drawn_at) < ratio:
                # It may be the size that is refused and not the version, which that of the last picture tells.
                drawn = self._draw_smaller(without)
                if drawn is not None:
                    self._tried_at = ratio
                    self._fail("drawing a frame")
                return drawn
            took = self._took
            if took is not None:
                self._put_back()
                try:
                    self._begin_anew(took)
                except _STOPPING:
                    raise
                except BaseException:
                    self._fail("starting " + took.name)
                    self._answer_imports()
                    self._rejected = True
                self._dirty = self._owed = True
                return self.step(0.0)
            self._fail("drawing a frame")
            if self._put_back():
                self._rejected = True
                self._dirty = True
            # What the error is of may have said them too, and they are told once.
            self._take_failures()
            self._owed = True
            return None
        finally:
            # What is raised in this call holds the call, and with it every name here, for as long as it is held
            # itself: left standing, each failure would keep all those before it.
            without = None
        self._owed = False
        self._settle()
        # From its first frame on the sketch runs, and nothing in it is waited for.
        self.session._running = True
        if self.drawn._behind:
            self._dirty = True
        if painted != ratio:
            # It was painted for another size than it turned out to need, as the first that reads the frame before is.
            self.touch()
        self._is_well(drew=True)
        return self.drawn

    def _draw_smaller(self, without: list[Failure]) -> Drawn | None:
        """Draws a version that has not drawn yet with the pixels of the last picture, which are fewer than it was tried with.

        One that fails then too has failed by itself, and is put back.
        ``without`` is what kept rows out before it was tried, so that what
        it adds to that is found again.
        """
        looked, self._looked = self._looked, self._drawn_at
        self._failures = without
        self.touch()
        try:
            return self.step(0.0)
        finally:
            self._looked = looked

    def _is_well(self, drew: bool) -> None:
        """Has the error be what still stands after a frame that went well, and lets go of that of a frame before.

        That is what handlers raised, which nothing else of the frame was
        kept from by, and what keeps rows out, for as long as it does.
        """
        self._take_raised(drew)
        if not self._rejected and (self.error is None or not self.error.startswith("reading")):
            self.error = "\n\n".join(said for said in (self._raised, self._without) if said) or None

    def _take_failures(self) -> list[Failure]:
        """Takes what keeps rows of the running function out now, and answers what of it is new."""
        before, self._failures = self._failures, self.session._failures()
        said = [each.said for each in before]
        if self._moved or said != [each.said for each in self._failures]:
            self._moved = False
            self._without = (f"making a row failed:\n{told(joined([each.error for each in self._failures]))}"
                             if self._failures else None)
        return newly(self._failures, {*said})

    def _tell(self, added: list[Failure]) -> None:
        """Reports what has come to keep rows out, or raises it where a version has not drawn yet, which then is not taken."""
        problem = joined([each.error for each in added])
        if self._undo is not None or self._patches:
            raise problem
        stands = self.error
        try:
            raise problem
        except Exception:
            self._fail("making a row")
        self.error = stands

    def _take_raised(self, drew: bool, known: BaseException | None = None) -> None:
        """Reports what handlers raised in this frame, once while they go on raising it, and lets go of it at a picture without.

        What the frame itself failed by, which is ``known``, is told as that and not twice.
        """
        stands, self.error = self.error, self._raised
        try:
            self.session._tell(known)
        except Exception:
            self._fail("calling a handler")
            self._raised = self.error
        else:
            if drew:
                self._raised = None
        self.error = stands

    def status(self) -> dict:
        width, height = self.session.settings.size
        return {
            "name": self.session.sketch.name,
            "width": width,
            "height": height,
            "time": round(self.playback.time, 3),
            "playing": self.playback.playing,
            "generation": self.generation,
            "pixel_ratio": self._shown_ratio() if self._drawn_at is None else self._drawn_at,
            "finest_pixel_ratio": self.finest_pixel_ratio,
            "error": self.error,
        }


def _stamp(file: str) -> float:
    try:
        return os.stat(file).st_mtime_ns
    except OSError:
        return -1.0


def run(live: Live, host, *, fps: float | None = None, prompt=None, until=None) -> None:
    """Runs a live sketch on a host until the host closes or ``until()`` says so.

    A host has ``show(drawn, status)``, ``events()`` returning what input
    arrived since it was last asked, and ``closed``. What it is shown is
    the frame as it was drawn, a :class:`~sigil.session.Drawn`: a host
    that shows textures takes its texture, and one that wants pixels asks
    it for its image, so a frame nobody wants the pixels of is never read
    back from the device.

    The loop is where a sketch is live, so it is also where what other
    programs publish reaches the sketch's guests, and where what was made
    on this thread and dropped on another is let go at last.
    """
    with guest.receiving():
        _run(live, host, fps, prompt, until)


def _run(live: Live, host, fps: float | None, prompt, until) -> None:
    # Frames are due a period apart from the first: a frame that ends late,
    # or a sleep that overshoots, shortens the wait for the next instead of
    # putting every later frame back. A loop that falls a whole period
    # behind starts its count again from where it is, rather than drawing
    # frames back to back to catch up.
    last = due = time.perf_counter()
    while not host.closed and not (until and until()):
        period = 1.0 / (fps or live.session.settings.fps)
        due += period
        live.poll()
        if prompt is not None and prompt.drain():
            live.adopt()
            live.touch()
        for event in host.events():
            _deliver(live, event)
        now = time.perf_counter()
        drawn = live.step(now - last)
        last = now
        if drawn is not None:
            host.show(drawn, live.status())
        elif live.error is not None:
            host.show(None, live.status())
        spare = due - time.perf_counter()
        if spare > 0:
            time.sleep(spare)
        elif spare < -period:
            due = time.perf_counter()


def _deliver(live: Live, event: dict) -> None:
    kind = event.get("type")
    try:
        if kind == "pointer":
            live.session.pointer(event.get("x", 0.0), event.get("y", 0.0), event.get("pressed"),
                                 event.get("inside", True), int(event.get("button", 0)))
            live._dirty = True
        elif kind == "wheel":
            live.session.wheel(event.get("delta_x", 0.0), event.get("delta_y", 0.0))
            live._dirty = True
        elif kind == "key":
            name = str(event.get("key", ""))
            live.session.key(name, bool(event.get("pressed", True)))
            live._dirty = True
        elif kind == "view":
            live.look(event.get("pixel_ratio"))
        elif kind == "command":
            command = event.get("name")
            if command == "restart":
                live.restart()
            elif command == "toggle":
                live.playback.playing = not live.playback.playing
                live.touch()
    except _STOPPING:
        raise
    except BaseException:
        live._fail("handling input")
