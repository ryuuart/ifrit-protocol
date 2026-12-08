"""What a sketch is.

A sketch is a size, a few settings and a handful of hooks, every one of
them optional:

``setup(ctx)``
    Runs once before the first frame, and again after the file is reloaded.
``update(ctx)``
    Runs once a frame before anything is drawn; ``ctx.time`` and
    ``ctx.delta`` are the clock. State that moves lives here.
``draw(pen)``
    Draws the surface named ``canvas`` with a :class:`~sigil.draw.Pen`.
``describe(ctx)``
    Returns the :class:`~sigil.compose.Element` tree of the surface named
    ``page``; it is called every frame and the page changes only where the
    tree does.
``world(ctx)``
    Returns the :class:`~sigil.world.Scene` of the surface named
    ``world``: lit objects in three dimensions, whose materials can wear
    the canvas, the page and any other surface drawn this frame.
``compose(ctx)``
    Returns the :class:`~sigil.compositor.Node` that turns surfaces into
    the frame. Without it the frame is the background, then the world,
    the canvas and the page, leaving out what the world wears.
``pointer(ctx)``, ``key(ctx, name, pressed)``
    Run when the pointer is pressed or let go, and when a key goes down
    or comes up.

The hooks are the methods of a class under :func:`sketch`, or a single
function under :func:`sketch` (its ``draw``) or :func:`page` (its
``describe``), or plain functions of those names in a file that calls
:func:`configure`.
"""

from __future__ import annotations

import inspect
import os
from dataclasses import dataclass, field, fields, replace
from typing import Callable, Sequence

__all__ = ["Settings", "Sketch", "as_sketch", "sketch", "page", "configure", "HOOKS"]

#: The names a sketch's hooks go by.
HOOKS = ("setup", "update", "draw", "describe", "world", "compose", "pointer", "key")


@dataclass(frozen=True)
class Settings:
    """What a sketch declares about itself before any hook runs."""

    #: Width and height of the frame, in units.
    size: tuple[float, float] = (640.0, 360.0)
    #: The colour under everything, or ``None`` for a transparent frame.
    background: object | None = None
    #: The time a still of the sketch is taken at, in seconds.
    capture_at: float = 0.0
    #: How long the sketch runs before it repeats, if it does.
    duration: float | None = None
    #: Frames a second on the sketch's own clock when it is stepped.
    fps: float = 60.0
    #: Pixels a unit when the frame is rasterised.
    scale: float = 1.0
    #: CSS for the page surface.
    stylesheet: str | None = None
    #: Font files to register, as paths beside the sketch file.
    fonts: Sequence[str | os.PathLike] = ()
    #: Whether the machine's own fonts can be used. A sketch that must
    #: look the same on every machine turns this off and names its fonts.
    system_fonts: bool = True
    #: The family text falls back to when a style names none that exists.
    default_font: str | None = None
    name: str | None = None
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        width, height = self.size
        if not (width > 0 and height > 0):
            raise ValueError(f"a sketch of {width} by {height} has no area")
        if not self.fps > 0:
            raise ValueError("a sketch steps at more than zero frames a second")
        if not self.scale > 0:
            raise ValueError("a sketch is rasterised at more than zero pixels a unit")
        object.__setattr__(self, "size", (float(width), float(height)))
        object.__setattr__(self, "tags", tuple(self.tags))


_SETTINGS = {item.name for item in fields(Settings)}


def _settings(given: dict) -> Settings:
    unknown = sorted(set(given) - _SETTINGS)
    if unknown:
        raise TypeError(f"{', '.join(unknown)} is not a sketch setting: use {', '.join(sorted(_SETTINGS))}")
    return Settings(**given)


class _Functions:
    """Hooks that are plain functions, held so they are called like methods."""

    def __init__(self, hooks: dict[str, Callable]):
        for name, hook in hooks.items():
            setattr(self, name, hook)


@dataclass
class Sketch:
    """A sketch as declared: its settings and how to make its hooks."""

    settings: Settings
    make: Callable[[], object]
    #: The file the sketch was read from, when it was read from one.
    path: str | None = None
    #: The module namespace the sketch lives in, when it has one.
    namespace: dict | None = field(default=None, repr=False)

    @property
    def name(self) -> str:
        if self.settings.name:
            return self.settings.name
        if self.path:
            return os.path.splitext(os.path.basename(self.path))[0]
        return "sketch"

    def with_settings(self, **changes) -> "Sketch":
        return replace(self, settings=replace(self.settings, **changes))


# The attribute a declaration leaves on what it was put over: which hook
# the object is, and its settings. The object itself is left as it was, so
# a declared class can still be subclassed and a declared function called.
_MARK = "__sigil__"


def _declare(kind: str, settings: dict):
    def declare(target):
        if kind == "sketch" and not (inspect.isclass(target) or callable(target)):
            raise TypeError("sketch() goes over a class or a function")
        if kind == "page" and (inspect.isclass(target) or not callable(target)):
            raise TypeError("page() goes over a function that returns an element")
        hook = "class" if inspect.isclass(target) else ("describe" if kind == "page" else "draw")
        read = _settings({"name": getattr(target, "__name__", None), **settings})
        setattr(target, _MARK, (hook, read))
        return target

    return declare


def sketch(target=None, /, **settings):
    """Declares a sketch: over a class its methods are the hooks, over a function it is ``draw``."""
    declare = _declare("sketch", settings)
    return declare if target is None else declare(target)


def page(target=None, /, **settings):
    """Declares a sketch that is one page: the function under it is ``describe``."""
    declare = _declare("page", settings)
    return declare if target is None else declare(target)


def declared(target) -> bool:
    """Whether something was declared a sketch."""
    return isinstance(target, Sketch) or hasattr(target, _MARK)


def as_sketch(target) -> Sketch:
    """The sketch a declared class or function stands for."""
    if isinstance(target, Sketch):
        return target
    mark = getattr(target, _MARK, None)
    if mark is None:
        raise TypeError(f"{target!r} is not a sketch: declare one with @sketch or @page")
    hook, settings = mark
    if hook == "class":
        if settings.name != target.__name__ and _MARK not in vars(target):
            settings = replace(settings, name=target.__name__)
        return Sketch(settings, target)
    return Sketch(settings, lambda: _Functions({hook: target}))


# What `configure` was last called with while a sketch file was being read.
_configured: list[dict] = []


def configure(**settings) -> None:
    """Sets a sketch's settings from a file whose hooks are plain functions."""
    _settings(settings)
    _configured.append(settings)


def from_namespace(namespace: dict, path: str | None = None, configured: dict | None = None,
                   allow_empty: bool = False) -> Sketch:
    """The sketch a module's namespace declares.

    What a decorator declared in this namespace is the sketch; when there
    are several, the one named ``SKETCH`` or else the last one wins.
    Otherwise the functions named like hooks are the sketch, looked up
    each time they are called so that redefining one takes effect.
    """
    home = namespace.get("__name__")
    found = [value for value in namespace.values()
             if declared(value) and getattr(value, "__module__", home) == home]
    if declared(namespace.get("SKETCH")):
        found = [namespace["SKETCH"]]
    if found:
        return replace(as_sketch(found[-1]), path=path, namespace=namespace)
    if not allow_empty and not any(callable(namespace.get(name)) for name in ("draw", "describe", "world", "compose")):
        where = path or "the namespace"
        raise LookupError(
            f"{where} declares no sketch: put @sketch over a class or a function, "
            "or define draw(pen), describe(ctx), world(ctx) or compose(ctx)")

    class _Module:
        def __getattr__(self, name: str):
            if name in HOOKS and callable(namespace.get(name)):
                return namespace[name]
            raise AttributeError(name)

    return Sketch(_settings(configured or {}), _Module, path, namespace)
