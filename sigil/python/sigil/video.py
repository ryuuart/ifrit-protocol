"""A video file, as something a sketch draws with, and frames written out as one.

A :class:`Video` is an open file and a maker like any other, whose picture
is the frame of the sketch's present time. It is made in ``setup`` and
kept::

    self.clouds = Video("clouds.mp4", loop=True, playback_rate=0.8)

    image(self.clouds, object_fit="cover")              # an element
    canvas.image(self.clouds.frame(1.5), 0, 0)          # the frame of a stated time
    material(color_texture=self.clouds)                 # a surface of a scene

The frames stay on the graphics device from the decoder to the frame they
are shown in, so whatever shows a video needs a device.

**A still shows exactly the frame of its time**, on every run, and waits
until it has been decoded, as a frame of a sketch in a test does.
**A frame shown live waits for nothing**: it shows the newest frame decoded by then. Which of the two it is, whoever
draws the sketch's frames says and the sketch does not.

On a Mac the system reads ``.mp4``, ``.mov`` and ``.m4v`` files. Every other
file, a WebM and an animated GIF among them, is read by the program
``ffmpeg``, and where that is not installed the file is refused with what
to install.

:func:`save` writes frames as a video file.
"""

from __future__ import annotations

import os
import weakref
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from typing import Protocol

from . import _files, _native
from ._bound import bind
from ._checked import number
from ._device import device
from .painter import Deferred, waits_to_know

__all__ = ["Video", "VideoFrame", "save"]

# What a video is before any frame of it has been decoded.
_NOTHING = _native.Image.from_rgba8(1, 1, bytes(4))


class Video:
    """A video file, whose picture is the frame of the time it is shown at.

    Nothing more said, it runs from its start at the sketch's time zero,
    once, and holds its last frame. The words that change that are those of
    a web page's ``<video>``: with ``loop`` it comes round at its end,
    ``playback_rate`` is how many of its seconds pass in one of the
    sketch's, ``current_time`` is where it stands at the sketch's time zero,
    in its own seconds, and ``paused`` is that it stands there until
    :meth:`play` is called. A rate below 0 runs it backward.

    ``loop``, ``playback_rate`` and ``current_time`` may be given another
    value later, and :meth:`play` and :meth:`pause` be called: the change
    takes hold in the next frame that shows the video, and it goes on from
    where it stands there.

    A relative path is looked for beside the sketch's own file first, and
    then from the working folder. The file is opened here, once, and refused here where there is none
    (``FileNotFoundError``) or it is no video that can be read
    (``ValueError``), and it is closed when nothing holds the video. A
    machine with no graphics device raises ``RuntimeError``.
    """

    def __init__(self, path: str | os.PathLike[str], *, loop: bool = False, playback_rate: float = 1.0,
                 current_time: float = 0.0, paused: bool = False):
        #: The file.
        self.path = _files.find(path)
        self._native = _native.Video(device(), self.path)
        bind(self, self._native)
        self._playback = _native.Playback(self._native.duration)
        # What was said since a frame last showed the video and still matters, each as the name of the playback's
        # method and what it is given, and the sketch's time in that frame.
        self._said: list[tuple] = []
        self._shown = 0.0
        # The painter that last asked for a frame, and how many have.
        self._painter: weakref.ref | None = None
        self._turn = 0
        # What the frames of the last painter found, by the time asked for, each with whether it stood in for one still
        # on its way, and the time last looked at apart from one.
        self._found: dict[float | None, tuple[object, bool]] = {}
        self._looked: float | None = None
        self._paused = False
        self.loop = loop
        self.playback_rate = playback_rate
        self.current_time = current_time
        if paused:
            self.pause()
        self._stand(0.0)

    # -- what the file is ---------------------------------------------

    @property
    def width(self) -> int:
        """How many pixels across the picture is."""
        return self._native.width

    @property
    def height(self) -> int:
        """How many pixels down the picture is."""
        return self._native.height

    @property
    def duration(self) -> float:
        """How long the video is, in seconds."""
        return self._native.duration

    @property
    def fps(self) -> float:
        """How many frames the video has a second; their mean where they are not evenly spaced."""
        return self._native.frame_rate

    # -- how it plays --------------------------------------------------

    @property
    def loop(self) -> bool:
        """Whether the video comes round at its end."""
        return self._loop

    @loop.setter
    def loop(self, loop: bool) -> None:
        self._loop = bool(loop)
        self._say("set_looping", self._loop)

    @property
    def playback_rate(self) -> float:
        """How many of the video's seconds pass in one of the sketch's."""
        return self._playback_rate

    @playback_rate.setter
    def playback_rate(self, playback_rate: float) -> None:
        self._playback_rate = number("playback_rate", playback_rate)
        self._say("set_playback_rate", self._playback_rate)

    @property
    def current_time(self) -> float:
        """Where in the video, in seconds, the last frame that showed it found it, or where it was sent to since."""
        sent = [given[0] for said, *given in self._said if said == "set_current_time"]
        return min(max(sent[-1], 0.0), self.duration) if sent else self._playback.current_time(self._shown)

    @current_time.setter
    def current_time(self, current_time: float) -> None:
        self._say("set_current_time", number("current_time", current_time))

    @property
    def paused(self) -> bool:
        """Whether the video stands still because it was told to."""
        return self._paused

    @property
    def ended(self) -> bool:
        """Whether the last frame that showed the video found it run to its end, which one that loops never does."""
        return self._playback.ended(self._shown)

    def play(self) -> None:
        """Runs the video on from where it stands, or over again where it has ended."""
        self._paused = False
        self._say("play")

    def pause(self) -> None:
        """Has the video stand where it is."""
        self._paused = True
        self._say("pause")

    def frame(self, time: float) -> VideoFrame:
        """The frame at ``time``, in seconds of the video, whatever time the video itself is at.

        A time past an end is the first or the last frame, or comes round
        where the video loops. Several times may be shown at once.
        """
        return VideoFrame(self, time)

    # -- how it is shown -----------------------------------------------

    def _say(self, change: str, *given) -> None:
        """Has a change take hold in the next frame that shows the video, in place of what it overrides.

        All that is said before that frame takes hold at one moment, so the
        last of each kind is all that counts. ``play`` alone goes by what
        was said before it, for a video that has ended runs over again: the
        last of each kind before the last ``play`` is kept too.
        """
        said, play = self._said, ("play",)
        if change == "play":
            last = {name: values for name, *values in said if name not in ("play", "pause")}
            self._said = [*((name, *values) for name, values in last.items()), play]
            return
        since = said.index(play) + 1 if play in said else 0
        if change == "set_looping" and (change, *given) in said[since:]:
            # It has held since it was first said, for a time given after it too.
            return
        self._said = [*said[:since], *(one for one in said[since:] if one[0] != change), (change, *given)]

    def _stand(self, time: float) -> None:
        """Takes what was said since the last frame to hold at ``time``, the sketch's time in the next."""
        said, self._said = self._said, []
        for change, *given in said:
            getattr(self._playback, change)(time, *given)
        self._native.set_looping(self._loop)
        self._shown = time

    def _seen(self, painter, time: float | None = None) -> Deferred:
        """The frame at the painter's time, or at ``time`` in the video, asked for once what is painted is drawn."""
        if self._painter is None or self._painter() is not painter:
            self._painter, self._turn, self._found = weakref.ref(painter), self._turn + 1, {}
        self._stand(painter.time if painter.told else self._shown)
        at = self._playback.current_time(self._shown) if time is None else self._playback.within(time)
        turn, wait, given = self._turn, painter.waits, self._found

        def texture() -> tuple[_native.Texture | _native.Image, bool]:
            given[time] = found, behind = self._native.frame(turn, at, wait)
            return _NOTHING if found is None else found, behind

        return Deferred(self.width, self.height, texture)

    def _differs(self, clock: float, time: float | None = None) -> bool:
        """Whether the frame there is at a time of the sketch, or at ``time`` in the video, is not the one last shown."""
        if self._said or time not in self._found:
            return True
        if self._looked != clock:
            # All that is looked at for one moment is shown together.
            self._looked, self._turn = clock, self._turn + 1
        at = self._playback.current_time(clock) if time is None else self._playback.within(time)
        found, behind = self._native.frame(self._turn, at, waits_to_know.get())
        shown, stood_in = self._found[time]
        return found is not shown or stood_in and not behind

    def _wants(self, time: float) -> bool:
        return self._differs(time)

    def _paint(self, painter) -> Deferred:
        """What a frame shows of the video: the texture its frame at the time shown is."""
        return self._seen(painter)

    def __repr__(self) -> str:
        return f"Video({self.path!r})"


@dataclass(frozen=True)
class VideoFrame:
    """One frame of a :class:`Video`, the one at ``time`` in it, as a maker. :meth:`Video.frame` makes one."""

    video: Video
    #: In seconds of the video.
    time: float

    def __post_init__(self) -> None:
        number("time", self.time)

    @property
    def width(self) -> int:
        """How many pixels across the picture is."""
        return self.video.width

    @property
    def height(self) -> int:
        """How many pixels down the picture is."""
        return self.video.height

    def _wants(self, time: float) -> bool:
        return self.video._differs(time, self.time)

    def _paint(self, painter) -> Deferred:
        return self.video._seen(painter, self.time)


class _Drawn(Protocol):
    """A frame of a sketch as it was drawn, which :class:`sigil.session.Drawn` is."""

    texture: _native.Texture | None

    def image(self) -> _native.Image: ...


def save(frames: Iterable[_native.Image | _native.Texture | _Drawn], path: str | os.PathLike[str], *,
         fps: float = 60.0, size: tuple[int, int] | None = None) -> None:
    """Writes frames, one after another, as the video file ``path``, ``fps`` of them a second.

    Each is an image or a frame of a sketch as it was drawn, and all are
    the size of the first. A generator is taken a frame at a time, so a
    long video is never held whole::

        session = Session(Hello)
        save((frame.draw("device") for frame in session.frames(90)), "hello.mp4", fps=60)

    :func:`sigil.render_video` does that for a sketch. ``size``, in pixels,
    says ahead how large the frames are, so that what cannot be written is
    refused before the first is asked for.

    What the name ends in says the kind of file: ``.mp4`` (H.264, which
    keeps no alpha and takes a width and a height that are even), ``.mov``
    (ProRes 4444, with alpha), ``.webm`` (VP9, with alpha) or ``.gif``. The
    last two are written by the program ``ffmpeg``, as all four are on a
    system that is not a Mac. The file is at its path once every frame is
    in it: what fails on the way leaves what was there before.
    """
    fps = number("fps", fps, "more than 0 frames a second", least=0.0)
    # The rates of television are fractions over 1001, which a file keeps exactly.
    rate = Fraction(fps).limit_denominator(1001)
    if not rate:
        raise ValueError(f"'fps' takes more than 0 frames a second, not {fps:g}")
    path = os.fspath(path)

    def begun(width: int, height: int) -> _native.VideoWriter:
        return _native.VideoWriter(path, width, height, rate.numerator, rate.denominator)

    writer = None if size is None else begun(*size)
    given = False
    for frame in frames:
        held = getattr(frame, "texture", frame)
        if held is None and frame is not None:
            # A frame of a sketch drawn without a device has no texture.
            held = frame.image()
        if not isinstance(held, (_native.Image, _native.Texture)):
            raise TypeError(f"a video is saved from images, or from frames as frame.draw() draws them, not {frame!r}")
        if writer is None:
            writer = begun(held.width, held.height)
        if isinstance(held, _native.Image):
            writer.write_image(held)
        else:
            writer.write_texture(held)
        given = True
    if writer is None or not given:
        raise ValueError(f"the video '{path}' was given no frame to save")
    writer.finish()
