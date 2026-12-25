"""Another program's picture, as something a sketch draws with.

A program on this machine offers its frames under a name: a second
sketch, a VJ program, a projection mapper, anything that publishes
through Syphon. A :class:`Guest` holds that name and is a maker like any
other, whose picture is the newest frame offered::

    self.camera = Guest("Composition", application="TouchDesigner")

    canvas.image(self.camera, 0, 0, 640, 360)      # in a drawing
    return stack(self.camera, self.titles)          # under a page, over the frame

A composition stretches it over whatever the composition is made at, as
it stretches a world; a page and a tree show it with their ``image``, a
world wears it as a ``color_texture``, and a shader reads it as an input. The
frame stays on the graphics device from the program that drew it to the
frame it is shown in: it is copied there once for each frame that
arrives, the right way up, and never read back.

**Nothing arrives in a run that is not live.** What another program
happens to be publishing is not a function of a sketch's clock, and a
still that is compared with a plate has to be. So a guest receives only
inside :func:`receiving`, which the live loop holds open, and a sketch
says what it draws while :attr:`Guest.publishing` is false. That is also
what a still of it shows.

While nothing arrives a guest is one clear pixel, so whatever shows it
shows nothing and no arithmetic on its size divides by zero.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Iterator, NamedTuple

from . import _native
from ._bound import bind
from ._device import device

__all__ = ["Guest", "Publication", "publications", "receiving"]

# What a guest is while nothing arrives.
_NOTHING = _native.Image.from_rgba8(1, 1, bytes(4))

# How many blocks of receiving() are open.
_open = 0


@contextmanager
def receiving() -> Iterator[None]:
    """Lets guests receive for as long as the block runs.

    The live loop runs inside one. Outside it a guest shows nothing, so
    that a still, a plate and a test draw the same on any machine,
    whatever is being published there.
    """
    global _open
    _open += 1
    try:
        yield
    finally:
        _open -= 1


class Publication(NamedTuple):
    """A program's frames on offer: what they are offered as, and by which program."""

    #: The name the frames are offered under. A program that offers one
    #: picture often leaves it empty.
    name: str
    #: The name of the program that offers them.
    application: str


def publications(wait: float = 0.0) -> list[Publication]:
    """The publications this program has heard of on this machine.

    A program hears of them a moment after it first asks, so one that
    has only just started is told of none: ``wait`` keeps asking for up
    to that many seconds, until there is something to tell. It is asked
    on the main thread. Where there is no Syphon there are none.
    """
    until = time.monotonic() + wait
    while True:
        _native.Syphon.turn()
        found = [Publication(*offered) for offered in _native.SyphonReader.publications()]
        if found or time.monotonic() >= until:
            return found
        time.sleep(0.02)


class Guest:
    """The newest frame of a publication on this machine, as a maker.

    ``name`` is what the frames are offered under and ``application``
    the program that offers them; either left empty is any, so
    ``Guest()`` is whatever is being published, and of several that are
    what was asked for it is the first that has a frame. The publication
    need not be there yet, and may come and go: a guest that is asked
    every frame finds it when it comes, shows nothing once it has left,
    and finds it again when its program is started again. A program that
    quits is gone at once; one that was killed is let go of some seconds
    after its last frame.

    A guest is made in ``setup`` and kept. On a machine that cannot
    receive (one that is not a Mac, one with no Syphon or no graphics
    device) it is made all the same and nothing ever arrives.
    """

    def __init__(self, name: str = "", application: str = ""):
        #: The name asked for; empty is any.
        self.name = name
        #: The program asked for; empty is any.
        self.application = application
        # The reader, once one was needed; False where this machine cannot receive.
        self._reader = None
        # What a frame last showed of it.
        self._shown = None

    def _look(self):
        """The newest frame, a texture on the graphics device, or the clear pixel while nothing arrives."""
        if not _open or self._reader is False:
            return _NOTHING
        if self._reader is None:
            try:
                self._reader = _native.SyphonReader(device(), self.name, self.application)
                bind(self, self._reader)
            except RuntimeError:
                self._reader = False
                return _NOTHING
        frame = self._reader.read()
        return _NOTHING if frame is None else frame

    @property
    def publishing(self) -> bool:
        """Whether another program's picture is arriving."""
        return self._look() is not _NOTHING

    @property
    def publication(self) -> Publication | None:
        """The publication the picture arrives from, or ``None`` while none does."""
        if self._look() is _NOTHING:
            return None
        found = self._reader.publication
        return None if found is None else Publication(*found)

    @property
    def width(self) -> int:
        """How many pixels across the picture is; one while nothing arrives."""
        return self._look().width

    @property
    def height(self) -> int:
        """How many pixels down the picture is; one while nothing arrives."""
        return self._look().height

    def _paint(self, painter):
        """What a frame shows of the guest: the texture its newest frame is, or the clear pixel."""
        self._shown = self._look()
        return self._shown

    def _wants(self, time: float) -> bool:
        return self._look() is not self._shown

    def __repr__(self) -> str:
        asked = ", ".join(repr(part) for part in (self.name, self.application) if part)
        return f"Guest({asked})"
