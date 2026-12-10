"""A folder of sketches and the one that is open, as a window drives them.

A :class:`Sketchbook` is what a host with a window and a loop of its own
holds. The host calls :meth:`Sketchbook.turn` once for every frame it
shows and puts the image that comes back on screen; it opens another
sketch of the folder with :meth:`Sketchbook.open` and starts one from the
starter with :meth:`Sketchbook.new`. Everything a sketch is stays here:
the host knows pixels, input and a status to show.

A file that cannot be read is not the end of the sketchbook. Its error
becomes the status, and the file is read again whenever it is saved,
until it declares a sketch that starts.
"""

from __future__ import annotations

import os
import re

from . import io
from ._native import Image
from .live import Live, _stamp

__all__ = ["STARTER", "Sketchbook", "class_name", "create", "declares_sketch", "starter"]

#: The frame's size while no sketch is open.
_EMPTY_SIZE = (640.0, 360.0)

#: What a new sketch starts as. ``{name}`` is its class and ``{title}`` its file's stem.
STARTER = '''"""{title}: a circle that follows the pointer.

Save this file while it runs and the window takes the new code and keeps
what setup() made. Only a restart runs setup() again.
"""

from sigil import sketch

EASE = 0.12


@sketch(size=(640, 360))
class {name}:
    def setup(self):
        self.x = self.context.size.width / 2
        self.y = self.context.size.height / 2

    def update(self):
        pointer = self.context.pointer
        if pointer.inside:
            self.x += (pointer.x - self.x) * EASE
            self.y += (pointer.y - self.y) * EASE

    def draw(self):
        canvas = self.context.canvas
        canvas.clear("#14171c")
        canvas.no_stroke()
        canvas.fill("#efb87e")
        canvas.circle(self.x, self.y, 56)
'''

# A decorator line that declares a sketch: ``@sketch``, ``@sketch(...)`` or
# either reached through the package's name.
_DECLARATION = re.compile(r"^[ \t]*@(?:sigil\.)?sketch\b", re.MULTILINE)


def declares_sketch(source: str) -> bool:
    """Whether a file's text puts ``@sketch`` over something, judged without running it."""
    return _DECLARATION.search(source) is not None


def class_name(stem: str) -> str:
    """The class a file's stem names: its words run together, each capitalised."""
    words = [word for word in re.split(r"[^0-9A-Za-z]+", stem) if word]
    name = "".join(word[:1].upper() + word[1:] for word in words) or "Sketch"
    return name if not name[0].isdigit() else "Sketch" + name


def starter(stem: str) -> str:
    """The text of a new sketch whose file is called ``stem``."""
    return STARTER.format(name=class_name(stem), title=stem)


def create(path: str | os.PathLike) -> str:
    """Writes the starter sketch at ``path``, adding ``.py`` when it is left out; returns the file's path.

    A file already there is refused, never written over.
    """
    path = os.path.abspath(os.fspath(path))
    if not path.endswith(".py"):
        path += ".py"
    stem = os.path.splitext(os.path.basename(path))[0]
    if not stem:
        raise ValueError("a sketch's file needs a name")
    with open(path, "x", encoding="utf-8") as file:
        file.write(starter(stem))
    return path


class Sketchbook:
    """The sketches of one folder, and the one of them that is running."""

    def __init__(self, path: str | os.PathLike | None = None, *, target: str = "live",
                 scale: float | None = None, report=None):
        """Opens ``path``: a sketch's file, which is run, or a folder, of which nothing is run yet.

        With no path the sketchbook is the working directory.
        """
        path = os.path.abspath(os.fspath(path) if path is not None else os.getcwd())
        self.target = target
        #: Pixels a unit the frames are drawn at; the open sketch's own when ``None``.
        self.scale = scale
        #: The running sketch, or ``None`` while none is open or the open file cannot be read.
        self.live: Live | None = None
        #: The file that is open, running or not.
        self.path: str | None = None
        #: What keeps the open file from running, as text.
        self.error: str | None = None
        self._report = report
        self._opened = 0
        self._waiting: float | None = None
        # Whether each file of the folder declares a sketch, with the stamp it was read at.
        self._declaring: dict[str, tuple[float, bool]] = {}
        if os.path.isdir(path):
            self.folder = path
        else:
            self.folder = os.path.dirname(path)
            self.open(path)

    # -- the folder ---------------------------------------------------------

    def sketches(self) -> list[str]:
        """The files of the folder that declare a sketch, in the order of their names."""
        try:
            names = os.listdir(self.folder)
        except OSError:
            return []
        found = []
        seen = {}
        for name in sorted(names, key=str.lower):
            file = os.path.join(self.folder, name)
            if not name.endswith(".py") or name.startswith((".", "_")) or not os.path.isfile(file):
                continue
            stamp = _stamp(file)
            known = self._declaring.get(file)
            if known is None or known[0] != stamp:
                known = (stamp, _declares(file))
            seen[file] = known
            if known[1]:
                found.append(file)
        self._declaring = seen
        return found

    def open(self, path: str | os.PathLike) -> None:
        """Runs the sketch a file declares in place of the one running; its folder becomes the sketchbook's."""
        path = os.path.abspath(os.fspath(path))
        self.close()
        self.path = path
        self.folder = os.path.dirname(path)
        self._opened += 1
        self._start()

    def new(self, name: str | None = None) -> str:
        """Writes the starter sketch into the folder and opens it; returns its path.

        ``name`` is the file's name, with or without ``.py``. A name that
        is taken is refused; with no name the first free one of
        ``sketch``, ``sketch_2``, ``sketch_3`` and so on is used.
        """
        if name is None:
            name, number = "sketch", 1
            while os.path.exists(os.path.join(self.folder, name + ".py")):
                number += 1
                name = f"sketch_{number}"
        path = create(os.path.join(self.folder, os.path.basename(name)))
        self.open(path)
        return path

    def close(self) -> None:
        """Finishes the running sketch and leaves nothing open."""
        live, self.live = self.live, None
        self.path = None
        self.error = None
        self._waiting = None
        if live is not None and live.session is not None:
            try:
                live.session.finish()
            except Exception:
                # A sketch that cannot finish does not keep the next one from opening.
                live._fail("finishing " + live.session.sketch.name)

    def _start(self) -> None:
        """Runs the open file, or keeps its error and waits for the file to be saved again."""
        try:
            # A file that cannot be read or set up has said why by the time this raises.
            self.live = Live(self.path, target=self.target, scale=self.scale, report=self._report)
        except Exception as problem:
            self.live = None
            self._waiting = _stamp(self.path)
            self.error = str(problem) or type(problem).__name__
        else:
            self.error = None
            self._waiting = None

    # -- frames -------------------------------------------------------------

    def show_at(self, scale: float | None) -> None:
        """Draws the frames from now on at ``scale`` pixels a unit; the open sketch's own with ``None``."""
        if scale == self.scale:
            return
        self.scale = scale
        if self.live is not None:
            self.live.scale = scale
            self.live.touch()

    def turn(self, elapsed: float, events=()) -> Image | None:
        """One frame of the host: what :meth:`sigil.live.Live.turn` does, for the open sketch.

        Returns the new image, or ``None`` when the image on screen
        stands: nothing is open, nothing changed, or drawing failed.
        """
        if self.live is None:
            if self.path is not None and _stamp(self.path) != self._waiting:
                self._start()
            if self.live is None:
                return None
        return self.live.turn(elapsed, events)

    @property
    def image(self) -> Image | None:
        """The last image drawn of the open sketch."""
        return None if self.live is None else self.live.image

    def save(self, path: str | os.PathLike | None = None) -> str:
        """Writes the image on screen as a PNG and returns where.

        With no path it goes into the folder under the sketch's name and
        the first number no file there has yet.
        """
        image = self.image
        if image is None:
            raise RuntimeError("there is no frame to save: no sketch has drawn yet")
        if path is None:
            name = self.live.session.sketch.name
            number = 1
            while os.path.exists(path := os.path.join(self.folder, f"{name}_{number:04d}.png")):
                number += 1
        path = os.fspath(path)
        io.save(image, path)
        return path

    def status(self) -> dict:
        """What a host shows beside the frame.

        The running sketch's own status, with ``path``, ``folder`` and
        ``opened``, which counts the sketches opened so far and so tells
        a host when the one on screen is another. While nothing runs the
        size is a stand-in and ``name`` is the open file's stem, or empty.
        """
        if self.live is not None:
            status = self.live.status()
        else:
            width, height = _EMPTY_SIZE
            name = "" if self.path is None else os.path.splitext(os.path.basename(self.path))[0]
            status = {"name": name, "width": width, "height": height, "time": 0.0, "playing": False,
                      "generation": 0, "error": self.error}
        status.update(path=self.path, folder=self.folder, opened=self._opened)
        return status


def _declares(file: str) -> bool:
    try:
        with open(file, encoding="utf-8") as source:
            return declares_sketch(source.read())
    except (OSError, UnicodeDecodeError):
        return False
