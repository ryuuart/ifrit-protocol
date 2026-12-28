"""What a sketch is.

A sketch is a function or a class under :func:`sketch`, whose keywords are
its settings.

The function takes no argument. It is a component: its body runs once, makes
everything the sketch shows, and returns the one element that fills the
frame. What it gave to be called later (the function of a drawing, of a
computed) is all that runs from then on.

The class is asked again for every frame. Its methods, every one optional
and none taking an argument, are its lifecycle:

``setup(self)``
    Makes the sketch's data and the makers it draws with. Runs once, after
    ``self.context`` is in place and before the first frame. It may return
    a description, one element, which is shown from then on by a sketch
    with no ``draw``.
``update(self)``
    Changes the data. Runs once for every step of the clock.
``draw(self)``
    Views the data and changes none of it. Runs once for every frame
    shown. It returns what is shown: a description, one element, which is
    rendered into the tree lent in ``self.context.tree``; nothing, for the
    canvas lent in ``self.context.canvas``; or a maker, or a composition
    of makers.
``finish(self)``
    Closes what ``setup`` opened. Runs when the sketch is restarted or
    closed.

``context: Context`` in the body of the class, with
:class:`sigil.context.Context`, tells an editor and a type checker what
``self.context`` is. A sketch without the line runs just the same.
"""

from __future__ import annotations

import inspect
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass, field, fields, replace
from difflib import get_close_matches
from types import CodeType, ModuleType
from typing import TYPE_CHECKING, Any, TypeVar, overload

if TYPE_CHECKING:
    from .elements.element import Element

__all__ = ["Settings", "Sketch", "as_sketch", "declared", "sketch", "LIFECYCLE"]

#: The methods a sketch's lifecycle calls, in the order they first run.
LIFECYCLE = ("setup", "update", "draw", "finish")

# Methods a sketch may not define, and what to write instead.
_REFUSED = {
    "describe": "return the description from draw(), one element of sigil.elements; for a page, make a "
                "sigil.page.Page in setup(), hand it the tree with page.render(tree) in draw(), and return the page",
    "world": "make a sigil.world.World in setup(), hand it the scene with world.render(scene) in draw(), "
             "and return the world from draw()",
    "compose": "return the composition from draw(): stack(...) or layer(...) of the makers it shows",
    "pointer": "read self.context.pointer in update(): x, y, pressed, just_pressed, just_released",
    "key": "read self.context.keys in update(): pressed(name), just_pressed(name), just_released(name)",
}


@dataclass(frozen=True)
class Settings:
    """What a sketch declares about itself before any method runs."""

    #: Width and height of the frame, in units.
    size: tuple[float, float] = (640.0, 360.0)
    #: The time a still of the sketch is taken at, in seconds.
    capture_at: float = 0.0
    #: How long the sketch runs before it repeats, if it does.
    duration: float | None = None
    #: Frames a second when the sketch is stepped offline.
    fps: float = 60.0
    #: Pixels a unit when the frame is rasterised.
    pixel_ratio: float = 1.0
    #: Seconds between two runs of ``update``; one frame at ``fps`` when left out.
    time_step: float | None = None
    name: str | None = None
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        try:
            width, height = self.size
        except (TypeError, ValueError):
            raise TypeError(f"'size' takes a width and a height, size=(640, 360), not {self.size!r}") from None
        if not (width > 0 and height > 0):
            raise ValueError(f"a sketch of {width} by {height} has no area")
        if not self.fps > 0:
            raise ValueError("a sketch steps at more than zero frames a second")
        if not self.pixel_ratio > 0:
            raise ValueError("a sketch is rasterised at more than zero pixels a unit")
        if self.time_step is not None and not self.time_step > 0:
            raise ValueError("a sketch's time_step is more than zero seconds")
        object.__setattr__(self, "size", (float(width), float(height)))
        object.__setattr__(self, "tags", tuple(self.tags))

    @property
    def update_time_step(self) -> float:
        """Seconds between two runs of ``update``."""
        return 1.0 / self.fps if self.time_step is None else float(self.time_step)


_SETTINGS = {item.name for item in fields(Settings)}


def _settings(given: dict) -> Settings:
    unknown = sorted(set(given) - _SETTINGS)
    if unknown:
        near = {name: found for name in unknown for found in get_close_matches(name, sorted(_SETTINGS), 1)}
        raise TypeError(f"{', '.join(unknown)} {'is not a sketch setting' if len(unknown) == 1 else 'are not sketch settings'}: "
                        + (f"did you mean {' and '.join(near.values())}?" if len(near) == len(unknown)
                           else f"use {', '.join(sorted(_SETTINGS))}"))
    return Settings(**given)


@dataclass(frozen=True)
class _Read:
    """What a sketch was read from: the text of its file and of those it imported from beside itself, by their paths."""

    texts: dict[str, str]
    #: What its own file was compiled to.
    code: CodeType
    #: The modules those beside it are, by the names they are imported under.
    modules: dict[str, ModuleType]
    #: Every answer that a function of those had kept, by the table it has them in, as a later reading of the file let go of some.
    answers: list[tuple[dict, dict]] = field(default_factory=list)

    def bring_back(self) -> None:
        """Has the modules answer an import again, with what they had, where a later reading of the file put others in their place."""
        sys.modules.update(self.modules)
        for name, module in self.modules.items():
            package, _, part = name.rpartition(".")
            holder = vars(sys.modules[package]) if package in sys.modules else {}
            # A package may give the name of a part of it to something else.
            if package and isinstance(holder.get(part, module), ModuleType):
                setattr(sys.modules[package], part, module)
        for table, before in self.answers:
            table.clear()
            table.update(before)
        self.answers.clear()


@dataclass
class Sketch:
    """A sketch as declared: its settings, and its function or its class."""

    settings: Settings
    #: The function or the class under ``@sketch``.
    make: Callable[[], Any]
    #: The file the sketch was read from, when it was read from one.
    path: str | None = None
    #: The module namespace the sketch lives in, when it has one.
    namespace: dict | None = field(default=None, repr=False)
    # What it was read from, for a save to be told from what ran before.
    _read: _Read | None = field(default=None, repr=False)

    @property
    def name(self) -> str:
        if self.settings.name:
            return self.settings.name
        if self.path:
            return os.path.splitext(os.path.basename(self.path))[0]
        return "sketch"

    @property
    def _is_function(self) -> bool:
        return not inspect.isclass(self.make)

    def replace(self, **changes) -> "Sketch":
        return replace(self, settings=replace(self.settings, **changes))


# The attribute a declaration leaves on what it was put over: its
# settings. That itself is left as it was, so a class can still be
# subclassed and made, and a function called.
_MARK = "__sigil__"


def _parameters(target: Callable) -> list[inspect.Parameter]:
    return list(inspect.signature(target).parameters.values())


def _asks(parameters: list[inspect.Parameter]) -> bool:
    """Whether a call that gives none of some parameters is refused."""
    return any(parameter.default is parameter.empty and parameter.kind in (parameter.POSITIONAL_ONLY,
               parameter.POSITIONAL_OR_KEYWORD, parameter.KEYWORD_ONLY) for parameter in parameters)


def _check_function(target: Callable, settings: Settings) -> None:
    """Refuses a function that is no sketch, or a setting that says nothing of one."""
    if _asks(_parameters(target)):
        raise TypeError(f"{target.__name__}() takes no argument, as the function of a sketch: what it needs it asks "
                        "for in its body, as in time = use_time()")
    if settings.time_step is not None:
        raise TypeError(f"time_step is how often update() runs, and {target.__name__}() has none, as the "
                        "function of a sketch: leave it out, and give the step to what is stepped, "
                        "@use_frame(time_step=1 / 240)")


def _check(target: type) -> None:
    for name, instead in _REFUSED.items():
        if callable(getattr(target, name, None)):
            raise TypeError(f"{target.__name__} defines {name}(), which a sketch does not have: {instead}")
    for name in LIFECYCLE:
        method = getattr(target, name, None)
        if method is None:
            continue
        if not callable(method):
            raise TypeError(f"{target.__name__}.{name} is a method of the sketch, not {method!r}")
        if _asks(_parameters(method)[1:]):
            raise TypeError(f"{target.__name__}.{name}() takes no argument but self: "
                            "the clock, the input, the size, the canvas and the tree are in self.context")


_Declared = TypeVar("_Declared", bound="type | Callable[[], Element]")


@overload
def sketch(target: _Declared, /) -> _Declared: ...


@overload
def sketch(
    *,
    size: tuple[float, float] = ...,
    capture_at: float = ...,
    duration: float | None = ...,
    fps: float = ...,
    pixel_ratio: float = ...,
    time_step: float | None = ...,
    name: str | None = ...,
    tags: tuple[str, ...] = ...,
) -> Callable[[_Declared], _Declared]: ...


def sketch(target: Any = None, /, **settings: Any) -> Any:
    """Declares a sketch: the function or the class under it, with its settings as keywords.

    The settings are ``size``, ``capture_at``, ``duration``, ``fps``,
    ``pixel_ratio``, ``time_step``, ``name`` and ``tags``, each a field of
    :class:`Settings`; any other is refused. What it goes over is handed back
    as it is, declared.
    """
    # Taken as they come, so that one that is no setting is refused with those there are.
    read = _settings(settings)

    def declare(target: Any) -> Any:
        if inspect.isclass(target):
            _check(target)
        elif inspect.isfunction(target):
            _check_function(target, read)
        else:
            raise TypeError(f"sketch() goes over a function that returns what is shown, or over a class whose methods "
                            f"are setup, update, draw and finish, not {target!r}")
        setattr(target, _MARK, replace(read, name=read.name or target.__name__))
        return target

    return declare if target is None else declare(target)


def declared(target) -> bool:
    """Whether something was declared a sketch."""
    return isinstance(target, Sketch) or ((inspect.isclass(target) or inspect.isfunction(target))
                                          and _MARK in vars(target))


def as_sketch(target) -> Sketch:
    """The sketch a declared function or class stands for."""
    if isinstance(target, Sketch):
        return target
    if not declared(target):
        raise TypeError(f"{target!r} is not a sketch: put @sketch over a function")
    return Sketch(vars(target)[_MARK], target)


def _from_namespace(namespace: dict, path: str | None = None) -> Sketch:
    """The sketch a module's namespace declares.

    When it declares several, the one named ``SKETCH`` or else the last
    one wins.
    """
    home = namespace.get("__name__")
    found = [value for value in namespace.values()
             if declared(value) and getattr(value, "__module__", home) == home]
    if declared(namespace.get("SKETCH")):
        found = [namespace["SKETCH"]]
    if not found:
        raise LookupError(f"{path or 'the namespace'} declares no sketch: put @sketch(size=...) over a function")
    return replace(as_sketch(found[-1]), path=path, namespace=namespace)
