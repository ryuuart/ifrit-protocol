"""What a function may be that an author gives to be called when something comes about: how much it takes, and that calling it does it.

A function is called with as much of what there is to say as it asks for, so
``lambda: count.set(0)`` serves where another takes what happened. One that
is an ``async def``, or that has a ``yield`` in it, does nothing when it is
called and is waited for by nobody, so it is refused.
"""

from __future__ import annotations

import inspect
from functools import partial
from types import AsyncGeneratorType, CoroutineType, GeneratorType
from typing import Any

__all__ = ["NEVER_RUNS", "check_ran", "only_begins", "takes"]

#: What is said of a function that only begins to run where it is called.
NEVER_RUNS = ("which is an async def or has a yield in it, and nothing waits for one, so it would never run: write a plain def, and "
              "have what is to go on over time be done by a function under @use_frame")


def takes(function: Any, most: int) -> int | None:
    """How many arguments a function asks for, of which there are at ``most`` so many to give, or ``None`` where it asks for more.

    One whose every parameter has a value already asks for nothing, so
    ``lambda row=row: choose(row)`` in a loop is called as it reads. One that
    takes any number, as ``print`` does, is given all there is.
    """
    try:
        signature = inspect.signature(function)
    except (TypeError, ValueError):
        # Of a function that is not Python's own what it takes is not always known.
        return most
    if any(each.kind is inspect.Parameter.VAR_POSITIONAL for each in signature.parameters.values()) and _binds(signature, most):
        return most
    return next((count for count in range(most + 1) if _binds(signature, count)), None)


def _binds(signature: inspect.Signature, count: int) -> bool:
    try:
        signature.bind(*[None] * count)
    except TypeError:
        return False
    return True


def only_begins(function: Any) -> bool:
    """Whether calling a function only makes what is to be waited for or gone through, and does nothing."""
    # Of an object that is called, what it is called by.
    runs = function if inspect.isroutine(function) or isinstance(function, partial) else type(function).__call__
    return inspect.iscoroutinefunction(runs) or inspect.isgeneratorfunction(runs) or inspect.isasyncgenfunction(runs)


def check_ran(answered: object, called: str) -> None:
    """Refuses what a function answered that was made by one it called in turn, and which nothing would ever run."""
    if isinstance(answered, (CoroutineType, GeneratorType, AsyncGeneratorType)):
        # It is ended, so that nothing else tells of it.
        if not isinstance(answered, AsyncGeneratorType):
            answered.close()
        raise TypeError(f"{called} answers what {answered.__name__}() made, {NEVER_RUNS}")
