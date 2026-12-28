"""Sketches kept by name.

The sketchbook is a folder holding one folder per sketch: ``NAME/NAME.py``
is the sketch, the modules it imports from beside itself sit beside it as
they did where it was written, and ``NAME/NAME.png`` is a still of it when
one could be drawn. A kept sketch is an ordinary file: it is edited in
place, and anything else put in its folder is left alone.

The folder is the one ``SIGIL_SKETCHBOOK`` names, or else ``sigil/sketches``
under ``XDG_DATA_HOME``, which is ``~/.local/share`` when unset.

Keeping a sketch runs its file once, to see that it declares a sketch and
to learn what it imports. It does not need the page engine or a graphics
device: a sketch whose still needs one that is missing is kept without a
still.
"""

from __future__ import annotations

import ast
import datetime
import inspect
import os
import re
import shutil
import string
import sys
from dataclasses import dataclass

from . import loader
from .session import Session
from .sketch import Sketch

__all__ = ["Entry", "directory", "entries", "find", "keep", "load", "name_of", "new", "path", "save"]

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")

_STARTER = '''"""{name}: a circle that moves. Change it, save, and the running sketch follows."""

from math import sin

from sigil import sketch

GROUND = "#14110f"
COLOR = "#efb87e"
SPEED = 1.2


@sketch(size=({width:g}, {height:g}), capture_at=1.0)
class {made}:
    def setup(self):
        self.radius = 30

    def draw(self):
        canvas = self.context.canvas
        canvas.clear(GROUND)
        canvas.no_stroke()
        canvas.fill(COLOR)
        sway = canvas.width / 4 * sin(self.context.clock.time * SPEED)
        canvas.circle(canvas.width / 2 + sway, canvas.height / 2, self.radius)
'''


@dataclass(frozen=True)
class Entry:
    """One kept sketch."""

    name: str
    #: The sketch's file.
    path: str
    #: Its still, or ``None`` when none was drawn.
    still: str | None
    #: When its file last changed, in seconds since the epoch.
    modified: float
    #: The first line of its file's docstring, or nothing when it has none that can be read.
    summary: str = ""


def directory() -> str:
    """The sketchbook's folder, which need not exist yet."""
    named = os.environ.get("SIGIL_SKETCHBOOK")
    if named:
        return os.path.abspath(os.path.expanduser(named))
    data = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(os.path.abspath(data), "sigil", "sketches")


def path(name: str) -> str:
    """Where the sketch of a name is kept, whether or not one is."""
    if not _NAME.match(name):
        raise ValueError(f"'{name}' cannot name a sketch: use letters, digits, - and _, not starting with - or _")
    return os.path.join(directory(), name, name + ".py")


def name_of(file: str | os.PathLike | None) -> str | None:
    """The name a file is kept under, or ``None`` when it is not a kept sketch's file."""
    if file is None:
        return None
    name = os.path.splitext(os.path.basename(os.fspath(file)))[0]
    if not _NAME.match(name) or not os.path.isfile(path(name)) or not os.path.isfile(file):
        return None
    return name if os.path.samefile(file, path(name)) else None


def entries() -> list[Entry]:
    """The kept sketches, by name. No sketch is run to list it: its summary is read from its text."""
    book = directory()
    found = []
    for name in sorted(os.listdir(book)) if os.path.isdir(book) else ():
        file = os.path.join(book, name, name + ".py")
        if not (_NAME.match(name) and os.path.isfile(file)):
            continue
        still = os.path.join(book, name, name + ".png")
        found.append(Entry(name, file, still if os.path.isfile(still) else None, os.stat(file).st_mtime,
                           _summary(file)))
    return found


def find(target: str | os.PathLike) -> str:
    """The file of a sketch given as a file, as a folder holding a file of its own name, or as a kept name."""
    target = os.fspath(target)
    if os.path.isfile(target):
        return os.path.abspath(target)
    if os.path.isdir(target):
        folder = os.path.abspath(target)
        inside = os.path.join(folder, os.path.basename(folder) + ".py")
        if os.path.isfile(inside):
            return inside
        raise FileNotFoundError(f"{target} is a folder with no {os.path.basename(inside)} in it")
    if _NAME.match(target) and os.path.isfile(path(target)):
        return path(target)
    kept = ", ".join(entry.name for entry in entries()) or "none"
    raise FileNotFoundError(f"{target} is neither a file nor a sketch kept in {directory()} (kept: {kept})")


def new(name: str | None = None, size: tuple[float, float] = (640, 420), *, replace: bool = False) -> str:
    """Keeps a starter sketch under a name and gives its file.

    With no name the sketch is named for today and the first letter no
    kept sketch has taken: ``sketch_251231a``, then ``sketch_251231b``.
    """
    if name is None:
        name = _dated()
    made = "".join(part[:1].upper() + part[1:] for part in re.split(r"[-_]+", name) if part)
    if not made.isidentifier():
        made = "Sketch"
    source = _STARTER.format(name=name, made=made, width=size[0], height=size[1])
    return keep(name, source, replace=replace)


def load(name: str | os.PathLike) -> Sketch:
    """The sketch kept under a name, or the one a file or folder declares, read as :func:`sigil.load` reads it."""
    return loader.load(find(name))


def save(script, name: str | None = None, *, replace: bool = False) -> str:
    """Keeps a copy of a sketch file, and of what it imports from beside itself, and gives the copy's file.

    ``script`` is a file, a folder holding a file of its own name, or a
    declared sketch, a function or a class, or its :class:`sigil.Sketch`, whose
    module is a file.
    """
    if isinstance(script, Sketch) and script.path:
        script = script.path
    elif isinstance(script, Sketch) or inspect.isclass(script) or inspect.isfunction(script):
        made = script.make if isinstance(script, Sketch) else script
        script = inspect.getsourcefile(made) if getattr(made, "__module__", None) in sys.modules else None
        if not script or not os.path.isfile(script):
            raise ValueError(f"{made.__name__} was not declared in a file: keep its text with "
                             "sigil.sketchbook.keep(name, source)")
    script = find(script)
    with open(script, encoding="utf-8") as file:
        source = file.read()
    return keep(name or os.path.splitext(os.path.basename(script))[0], source, beside=script, replace=replace)


def keep(name: str, source: str, *, beside: str | os.PathLike | None = None, replace: bool = False) -> str:
    """Keeps ``source`` as the sketch of a name and gives its file.

    ``beside`` is the file the source came from, or would run as: what the
    source imports is looked for in that file's directory, and the modules
    found there are kept with it. The source is run once first, and
    nothing is written when it raises or declares no sketch. A name
    already kept is refused unless ``replace`` is true or ``beside`` is the
    kept file itself; replacing writes over the files of the same names
    and leaves the rest of the folder as it was.
    """
    kept = path(name)
    origin = kept if beside is None else os.path.abspath(os.fspath(beside))
    if os.path.exists(kept) and not (replace or (beside is not None and os.path.samefile(origin, kept))):
        raise FileExistsError(f"a sketch named {name} is already kept at {kept}: replace=True writes over it, "
                              "which is --replace at the command line")
    sketch = loader.load(origin, source)

    folder = os.path.dirname(kept)
    home = os.path.dirname(origin)
    os.makedirs(folder, exist_ok=True)
    if not os.path.samefile(home, folder):
        for neighbour in sorted(loader.files(sketch) - {origin}):
            copy = os.path.join(folder, os.path.relpath(neighbour, home))
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            shutil.copyfile(neighbour, copy + ".partial")
            os.replace(copy + ".partial", copy)
    _write(kept, source.encode("utf-8"))
    still = _still(sketch)
    if still is not None:
        _write(os.path.splitext(kept)[0] + ".png", still)
    return kept


def _dated() -> str:
    day = datetime.date.today().strftime("%y%m%d")
    for letter in string.ascii_lowercase:
        name = f"sketch_{day}{letter}"
        if not os.path.exists(path(name)):
            return name
    raise FileExistsError(f"every name from sketch_{day}a to sketch_{day}z is kept in {directory()}: "
                          "give this sketch a name")


def _summary(file: str) -> str:
    try:
        with open(file, encoding="utf-8") as text:
            docstring = ast.get_docstring(ast.parse(text.read()))
    except (OSError, SyntaxError, ValueError):
        return ""
    return docstring.strip().splitlines()[0] if docstring and docstring.strip() else ""


def _still(sketch: Sketch) -> bytes | None:
    """A PNG of the sketch at its capture time, or ``None`` when this machine or the sketch cannot draw one."""
    session = Session(sketch)
    try:
        return session.render().to_png()
    except Exception:
        return None
    finally:
        try:
            session.finish()
        except Exception:
            pass


def _write(file: str, data: bytes) -> None:
    # Written beside and renamed over, so a running sketch never reads half a file.
    with open(file + ".partial", "wb") as partial:
        partial.write(data)
    os.replace(file + ".partial", file)
