"""The words a thing is given a function by, which is called when something happens to it: ``on_click`` and those beside it.

A handler is no declaration: it changes nothing that is seen, so it is held
beside what a thing states, is looked for only when something happens, and
another may be assigned at any time without anything being stated or painted
again. What happened, and which things hear of it, is worked out where events
are handed on; here is what may be given.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from difflib import get_close_matches
from functools import partial
from types import AsyncGeneratorType, CoroutineType, FunctionType, GeneratorType, MethodType
from typing import TYPE_CHECKING, Any, TypeAlias, TypedDict

from sigil.events import KeyboardEvent, PointerEvent, WheelEvent
from sigil.signals import owner as owners
from . import following
from ._declared import Attribute

__all__ = ["HANDLER", "Handlers", "Hears", "NAMES", "call", "checked", "given", "heard", "meant", "noted", "refused", "way"]

#: A function that hears of the pointer: it takes the event, or nothing.
OnPointer: TypeAlias = Callable[[PointerEvent], object] | Callable[[], object] | None
#: One that hears of the wheel.
OnWheel: TypeAlias = Callable[[WheelEvent], object] | Callable[[], object] | None
#: One that hears of a key.
OnKey: TypeAlias = Callable[[KeyboardEvent], object] | Callable[[], object] | None


class Handlers(TypedDict, total=False):
    """The handlers as keywords of the calls that make things.

    Each takes any value for an editor, as a declaration does, so that what
    unpacks keywords of its own, ``box(**given)``, is not marked, and what
    the function is called with is known to it all the same.
    """

    on_click: OnPointer | object
    on_double_click: OnPointer | object
    on_pointer_down: OnPointer | object
    on_pointer_up: OnPointer | object
    on_pointer_move: OnPointer | object
    on_pointer_enter: OnPointer | object
    on_pointer_leave: OnPointer | object
    on_wheel: OnWheel | object
    on_key_down: OnKey | object
    on_key_up: OnKey | object


class Hears:
    """What hears of events, for an editor: each handler as an attribute, which is read as what was given or ``None``."""

    __slots__ = ()

    if TYPE_CHECKING:
        on_click: Attribute[OnPointer, OnPointer]
        on_double_click: Attribute[OnPointer, OnPointer]
        on_pointer_down: Attribute[OnPointer, OnPointer]
        on_pointer_up: Attribute[OnPointer, OnPointer]
        on_pointer_move: Attribute[OnPointer, OnPointer]
        on_pointer_enter: Attribute[OnPointer, OnPointer]
        on_pointer_leave: Attribute[OnPointer, OnPointer]
        on_wheel: Attribute[OnWheel, OnWheel]
        on_key_down: Attribute[OnKey, OnKey]
        on_key_up: Attribute[OnKey, OnKey]


#: Every word a handler is given by.
NAMES: frozenset[str] = frozenset(Handlers.__annotations__)

#: A handler while it is called.
HANDLER = owners.Place("inside a handler, such as the function given to on_click, which runs when something happens",
                       "call it in the body of the component, and have the handler write a signal: what is there only "
                       "while a condition holds is given by when(condition, component), and what is there for every "
                       "item of a list by each(items, component)")

# The words a handler was given by where no sketch was running, as a test gives one, which may be to a thing of any. Those
# of a running sketch are kept with it.
_heard: set[str] = set()

_NEVER_RUNS = ("which is an async def or has a yield in it, and nothing waits for one, so it would never run: write a plain def, and "
               "have what is to go on over time be done by a function under @use_frame")

# Each word without its strokes, and what others call the same.
_PLAIN = {name.replace("_", ""): name for name in NAMES}
_OTHERS = {"ondblclick": "on_double_click", "ontap": "on_click", "onpress": "on_pointer_down", "onhover": "on_pointer_enter",
           "onpointerover": "on_pointer_enter", "onpointerout": "on_pointer_leave", "onmouseover": "on_pointer_enter",
           "onmouseout": "on_pointer_leave", "onkeypress": "on_key_down", "onscroll": "on_wheel",
           "onmousewheel": "on_wheel", **{f"onmouse{what}": f"on_pointer_{what}" for what in ("down", "up", "move", "enter", "leave")}}
# What others have a word for, and is written with several here.
_DRAG = ("have the handler of on_pointer_down call event.set_pointer_capture(), and that of on_pointer_move do the dragging "
         "while event.has_pointer_capture()")
_KEPT = "the pointer is kept from event.set_pointer_capture() until no button is held, and on_pointer_up is told then"
_KEYS = "nothing has the keyboard to itself, so on_key_down hears every key: have a signal say which thing they are for"
_WAYS = {"oncontextmenu": "it is on_pointer_down, whose handler asks for event.button == 2",
         "onpointermissed": "it is the on_click of what holds the thing, a scene or the page, whose handler asks whether "
                            "event.target is what was to be clicked: a click beside everything has the holder itself for that",
         "onpointercancel": _KEPT, "ongotpointercapture": _KEPT, "onlostpointercapture": _KEPT,
         "ondrag": _DRAG, "ondragstart": _DRAG, "ondragend": _DRAG, "onfocus": _KEYS, "onblur": _KEYS}


def meant(name: str) -> str | None:
    """The handler a name that is none was most likely to be, or ``None``."""
    plain = name.replace("_", "").lower()
    if name in NAMES or plain[:2] != "on" or plain in _WAYS:
        return None
    if plain in _OTHERS:
        return _OTHERS[plain]
    near = get_close_matches(plain, _PLAIN, 1, 0.8)
    return _PLAIN[near[0]] if near else None


def way(name: str) -> str | None:
    """How what others hear by a word is heard here, where no one word does, or ``None``."""
    return _WAYS.get(name.replace("_", "").lower())


def refused(names: Any, called: str) -> None:
    """Refuses a name among those given to the call of ``called`` that was to be a handler and is none."""
    for name in names:
        said, word = way(name), meant(name)
        if said is not None:
            raise TypeError(f"{called}(...) takes no '{name}': {said}")
        if word is not None:
            raise TypeError(f"{called}(...) takes no '{name}': did you mean '{word}'?")


def checked(name: str, function: Any, of: object) -> Any:
    """A handler as it is held, refused where it was written if it cannot be called when that happens."""
    if function is None:
        return None
    if function.__class__ in following.FOLLOWED:
        raise TypeError(f"'{name}' of {of!r} takes a function to call when that happens, and {following.brief(function)} "
                        f"is a value: give what is to be done with it, as in {name}=lambda: count.set(count() + 1)")
    if not callable(function):
        raise TypeError(f"'{name}' of {of!r} takes a function to call when that happens, not {function!r}: give it without "
                        f"calling it, as in {name}=grow, or {name}=lambda: choose(row)")
    # Of an object that is called, what it is called by.
    runs = function if inspect.isroutine(function) or isinstance(function, partial) else type(function).__call__
    if inspect.iscoroutinefunction(runs) or inspect.isgeneratorfunction(runs) or inspect.isasyncgenfunction(runs):
        raise TypeError(f"'{name}' of {of!r} is given {function!r}, {_NEVER_RUNS}")
    if _takes(function) is None:
        named = getattr(function, "__name__", "it").replace("<lambda>", "it")
        raise TypeError(f"'{name}' of {of!r} calls its function with the event, or with nothing where that takes nothing, and "
                        f"{function!r} asks for more: give what is missing, as in {name}=lambda event: {named}(event, row)")
    (_heard if owners._owner is None else owners._owner.work.heard).add(name)
    return function


def given(stated: dict[str, Any], called: str, declares: Any = ()) -> dict[str, Any] | None:
    """Takes the handlers out of what the call of ``called`` was given, and answers them, or ``None`` where there are none.

    They are of a thing, which is there to hear, and are refused of what is a value.
    """
    names = [name for name in stated if name in NAMES]
    for name in names:
        if name in declares:
            raise TypeError(f"the kind '{called}' declares '{name}', which every thing is given a handler by: the "
                            "declaration needs another name")
        if stated[name] is not None and owners._place is not owners.BODY:
            raise TypeError(f"'{name}' is given to {called}(...) {_outside()}, where it makes a value and no thing that is "
                            "there to hear: write the sketch as a function under @sketch, in whose body things are made; "
                            "a sketch that is a class asks self.context.pointer and self.context.keys in update(self)")
    handlers = {name: checked(name, function, _Called(called)) for name in names if (function := stated.pop(name)) is not None}
    noted(*handlers.values())
    return handlers or None


def noted(*functions: Any) -> None:
    """Notes handlers that a body gives, so that a save gives them their new code."""
    owners.give(*(function for function in functions if function.__class__ in (FunctionType, MethodType, partial)))


def heard(work: owners.Work, *names: str) -> bool:
    """Whether a handler may have been given by any of some words to a thing of the sketch that ``work`` is of.

    What is asked only for the sake of one is not asked while nobody has
    given it. A word that nothing listens by any more is still answered: it
    costs a question and changes nothing.
    """
    return not (work.heard.isdisjoint(names) and _heard.isdisjoint(names))


def call(function: Any, event: object) -> None:
    """Calls a handler with what happened, or with nothing where it asks for nothing."""
    # Asked each time, since a save may have given the very function other code.
    answered = function(event) if _takes(function) else function()
    if isinstance(answered, (CoroutineType, GeneratorType, AsyncGeneratorType)):
        # It is of a function that this one called, and is ended so that nothing else tells of it.
        if not isinstance(answered, AsyncGeneratorType):
            answered.close()
        raise TypeError(f"the handler answers what {answered.__name__}() made, {_NEVER_RUNS}")


def _takes(function: Any) -> int | None:
    """How many of nothing and an event a function asks for: 0 or 1, or ``None`` where it asks for more.

    One whose every parameter has a value already asks for nothing, so
    ``lambda row=row: choose(row)`` in a loop is called as it reads.
    """
    try:
        signature = inspect.signature(function)
    except (TypeError, ValueError):
        # Of a function that is not Python's own what it takes is not always known.
        return 1
    for count in (0, 1):
        try:
            signature.bind(*[None] * count)
        except TypeError:
            continue
        return count
    return None


def _outside() -> str:
    place = owners._place
    return "in a sketch that is a class or in none" if place is None else place.where


class _Called:
    """What is being made, as an error names it before it is there."""

    def __init__(self, called: str) -> None:
        self.called = called

    def __repr__(self) -> str:
        return f"{self.called}(...)"
