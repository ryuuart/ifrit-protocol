"""A sketch's new code given to the objects that are already running.

When a sketch's file is read again, every class it defines that the
running version defined too is changed in place to the new one: the old
class object takes the new one's methods and attributes, and the new
namespace's name is pointed back at the old object. Instances already
made, the sketch's own and those of its helper classes, keep their data,
take the new methods, and stay instances of the class their file names.
A member of an enumeration is known by being the very one, so one that names
the same members with the same values stays as it is, and one that names others
is the new one, which no member held from before is of.
"""

from __future__ import annotations

import gc
import inspect
import types
from collections.abc import Callable, Iterable
from enum import Enum

__all__ = ["adopt", "patch", "renew"]

# What a class keeps of its own that another class's value cannot stand for.
_OWN = frozenset({"__dict__", "__weakref__", "__slots__"})


def _classes(namespace: dict) -> dict[str, type]:
    home = namespace.get("__name__")
    return {value.__qualname__: value for value in namespace.values()
            if inspect.isclass(value) and value.__module__ == home}


def _point_at(value, old: type, new: type) -> None:
    """Makes a function from the new class's body see the old class where it saw the new one."""
    function = value.__func__ if isinstance(value, (classmethod, staticmethod)) else value
    if isinstance(value, property):
        for accessor in (value.fget, value.fset, value.fdel):
            if accessor is not None:
                _point_at(accessor, old, new)
        return
    if not isinstance(function, types.FunctionType) or function.__closure__ is None:
        return
    for name, cell in zip(function.__code__.co_freevars, function.__closure__):
        if name == "__class__" and cell.cell_contents is new:
            cell.cell_contents = old


def renew(old: type, new: type) -> Callable[[], None]:
    """Gives a class the methods and attributes of another in place of its own, and answers what undoes it."""
    before = {name: value for name, value in vars(old).items() if name not in _OWN}

    def undo() -> None:
        for name in [name for name in vars(old) if name not in before and name not in _OWN]:
            delattr(old, name)
        for name, value in before.items():
            setattr(old, name, value)

    for name in [name for name in vars(old) if name not in vars(new) and name not in _OWN]:
        delattr(old, name)
    for name, value in vars(new).items():
        if name in _OWN or isinstance(value, types.MemberDescriptorType):
            continue
        _point_at(value, old, new)
        setattr(old, name, value)
    return undo


def adopt(classes: Iterable[tuple[type, type]]) -> None:
    """Has what was made of the second of two classes, as its file was read, be of the first, which has its code."""
    for old, new in classes:
        for made in gc.get_referrers(new):
            if type(made) is new:
                try:
                    # Said through `object`, since a class may refuse every
                    # assignment to what is made of it, as a frozen dataclass does.
                    object.__setattr__(made, "__class__", old)
                except TypeError:
                    # The two are laid out otherwise in memory, and it stays what it is.
                    pass


def _members(kind: type) -> list[tuple[str, object]] | None:
    """What an enumeration names and the value of each, ``None`` for a class that is none."""
    if not issubclass(kind, Enum):
        return None
    return [(name, member.value) for name, member in kind.__members__.items()]


def patch(old_namespace: dict, new_namespace: dict) -> Callable[[], None]:
    """Gives the classes of ``old_namespace`` the code of their namesakes in ``new_namespace``.

    Returns what undoes it: the old classes as they were, and the new
    namespace's names pointed back at the new classes.
    """
    old_classes = _classes(old_namespace)
    renewed: list[Callable[[], None]] = []
    pointed: list[tuple[str, type]] = []
    for name, new in list(new_namespace.items()):
        if not (inspect.isclass(new) and new.__module__ == new_namespace.get("__name__")):
            continue
        old = old_classes.get(new.__qualname__)
        if old is None or old is new:
            continue
        if issubclass(new, Enum) or issubclass(old, Enum):
            if _members(old) == _members(new):
                new_namespace[name] = old
                pointed.append((name, new))
            continue
        renewed.append(renew(old, new))
        new_namespace[name] = old
        pointed.append((name, new))

    def undo() -> None:
        for revert in renewed:
            revert()
        for name, new in pointed:
            new_namespace[name] = new

    return undo
