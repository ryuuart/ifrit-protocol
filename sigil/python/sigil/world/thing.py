"""What a call in the body of a component answers in space: a body, a group, a light or a camera that is there.

A sketch that is a class describes its scene anew in every frame, and what
its calls answer are values. The body of a component runs once: ``ball =
sphere(1)`` makes a thing, and ``ball.position.x = 2`` moves it. Each word a
thing was called with is an attribute of it, and takes a signal or a
computed wherever it takes a value; what is three numbers, such as a place,
is a :class:`Vector3`, each part of which is read, assigned and followed by
itself.

What was written is held here as it was written. What shows it, the stage of
the scene it stands in, is told the name of each word that is another, and
reads it before the next picture.
"""

from __future__ import annotations

import numbers
import operator
import sys
import warnings
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import fields
from difflib import get_close_matches
from functools import partial
from typing import TYPE_CHECKING, Any, ClassVar, NamedTuple, Never, Protocol, Self, TypeAlias, TypeVar

from sigil import _native
from sigil._checked import Vector, _vector
from sigil._length import number
from sigil._reports import Raised, Site, about, blame_made, unfollowed
from sigil.color import Color
from sigil.elements import Element, following, handlers
from sigil.elements.clean import same
from sigil.signals import Readable
from sigil.signals import owner as owners
from sigil.signals import values as reading
from .values import Read

if TYPE_CHECKING:
    from sigil.elements._declared import Attribute

__all__ = ["Amount", "Angle", "Box3", "Numbers", "SceneThing", "Shade", "Shows", "Size", "Switch", "Triple", "Vector3", "gathered",
           "is_following", "made", "point", "seen", "unhidden", "words"]

Made = TypeVar("Made")

#: A number, or what is followed to one.
Amount: TypeAlias = float | Readable[Any]
#: Three numbers, any of which may be followed, or a signal or a computed of them.
Triple: TypeAlias = "Sequence[Amount] | Vector3 | Readable[Any]"
if TYPE_CHECKING:
    # How a word of a thing is annotated: what reading it answers, and what it is assigned.
    Numbers: TypeAlias = "Attribute[Vector3, Triple]"
    Size: TypeAlias = Attribute[float | Any, Amount | None]
    Angle: TypeAlias = Attribute[float | Any, Amount | str | None]
    Shade: TypeAlias = Attribute[Any, Color | Readable[Any] | None]
    Switch: TypeAlias = Attribute[bool | Any, bool | Readable[Any]]
else:
    Numbers = Size = Angle = Shade = Switch = Any

_AXES = ("x", "y", "z")


def is_following(value: object) -> bool:
    """Whether a value is a signal or a computed, or a list with one in it."""
    return following.holds(value)


class Vector3:
    """Three numbers of a thing, such as where it is, each of which is assigned by itself: ``ball.position.x = 2``.

    It is the thing's own, so what is written to it moves the thing. A part
    that follows a signal is answered as that signal, and any other as its
    number. A plain number assigned over a part that is followed ends that,
    and says so once. Where the three follow one signal together, assigning
    to one part ends that too and leaves the others where they are now.

    ``ball.position += (1, 0, 0)`` and ``ball.scale *= 1.1`` change all three
    in one statement. ``x, y, z = ball.position`` takes it apart. It is equal
    to three numbers that are the same.
    """

    __slots__ = ("_thing", "_name")

    def __init__(self, thing: SceneThing, name: str) -> None:
        self._thing, self._name = thing, name

    if TYPE_CHECKING:
        x: Attribute[Any, Amount]
        y: Attribute[Any, Amount]
        z: Attribute[Any, Amount]
    else:
        x = property(lambda self: self._thing._part(self._name, 0), lambda self, value: self._assign(0, value))
        y = property(lambda self: self._thing._part(self._name, 1), lambda self, value: self._assign(1, value))
        z = property(lambda self: self._thing._part(self._name, 2), lambda self, value: self._assign(2, value))

    def _assign(self, axis: int, value: Any) -> None:
        self._thing._assign_part(self._name, axis, value)

    def __iter__(self) -> Iterator[Any]:
        return iter((self.x, self.y, self.z))

    def __len__(self) -> int:
        return 3

    def __getitem__(self, axis: int) -> Any:
        return (self.x, self.y, self.z)[axis]

    def __setitem__(self, axis: int, value: Amount) -> None:
        self._assign(range(3)[operator.index(axis)], value)

    def __iadd__(self, by: Iterable[float]) -> Self:
        return self._changed("+=", operator.add, by)

    def __isub__(self, by: Iterable[float]) -> Self:
        return self._changed("-=", operator.sub, by)

    def __imul__(self, by: float | Iterable[float]) -> Self:
        return self._changed("*=", operator.mul, by)

    def __itruediv__(self, by: float | Iterable[float]) -> Self:
        return self._changed("/=", operator.truediv, by)

    def _changed(self, sign: str, change: Callable[[float, float], float], by: Any) -> Self:
        """Has each part be what ``change`` makes of it with ``by``, which is three numbers or, to be larger or smaller by, one."""
        said = f"'{self._name}' of {self._thing!r}"
        parts = tuple(self)
        for axis, part in zip(_AXES, parts):
            if is_following(part):
                raise TypeError(f"{said} takes no {sign} while its {axis} follows a signal, {following.brief(part)}: "
                                "assign the other parts by themselves, or have a computed work this one out")
        if sign in ("*=", "/=") and isinstance(by, numbers.Number):
            by = (by,) * 3
        try:
            x, y, z = (number(self._name, each) for each in by)
        except (TypeError, ValueError):
            raise TypeError(f"{said} {sign} takes three numbers{', or one for all three' if sign in ('*=', '/=') else ''}, "
                            f"not {by!r}") from None
        self._thing._assign(self._name, tuple(map(change, parts, (x, y, z))))
        return self

    if not TYPE_CHECKING:
        # Hidden from an editor, which would take a name it does not know for one of these.
        def __getattr__(self, name: str) -> Any:
            raise AttributeError(f"'{self._name}' of {self._thing!r} has no '{name}', only x, y and z: assign it three "
                                 f"numbers, .{self._name} = (1, 2, 3), or one part, .{self._name}.x = 1")

    def __eq__(self, other: object) -> bool:
        return tuple(self) == (tuple(other) if isinstance(other, (Vector3, list)) else other)

    # What it says changes with the thing.
    __hash__ = None  # type: ignore[assignment]

    def __repr__(self) -> str:
        return f"({', '.join(following.brief(part) if is_following(part) else f'{part:g}' for part in self)})"


class Box3(NamedTuple):
    """An upright box in a scene, as ``body.bounds`` answers it: its least corner and its greatest."""

    min: Vector
    max: Vector

    @property
    def center(self) -> Vector:
        """The point in the middle of it."""
        return tuple((least + most) / 2 for least, most in zip(self.min, self.max))

    @property
    def size(self) -> Vector:
        """How long it is along x, y and z."""
        return tuple(most - least for least, most in zip(self.min, self.max))


class Shows(Protocol):
    """What shows a thing, and is to be told which of its words are others."""

    def tell(self, word: str) -> None: ...


class Stands(Shows, Protocol):
    """The place of a thing in what holds it, which is asked where that is."""

    def asked(self, whole: bool) -> tuple[_native.KeptScene, int]: ...

    def component(self) -> owners.Owner | None: ...


class Awaits(Protocol):
    """What is to hold a thing once that has left its place, and is to be told then."""

    def tell(self) -> None: ...


class _Word:
    """One word of a thing, read and assigned as an attribute."""

    __slots__ = ("name",)

    def __init__(self, name: str) -> None:
        self.name = name

    def __get__(self, thing: SceneThing | None, kind: type | None = None) -> Any:
        return self if thing is None else thing._read(self.name)

    def __set__(self, thing: SceneThing, value: Any) -> None:
        thing._assign(self.name, value)


class SceneThing:
    """What stands in a scene, made in the body of a component: there from then on, and changed by assigning to it.

    Each word is what its call takes. Reading one gives what was written,
    or what it is where nothing was: the signal where it follows one, and a
    place or another three numbers as a :class:`Vector3`. A signal or a
    computed assigned is followed from then on, and a plain value assigned
    over one ends that and says so once.

    A thing stands in one place at a time: a scene, or a group that does,
    and another once the component that gave it to the first has ended. It
    goes with the component whose body made it.
    """

    #: How each word it takes is read, by its name.
    _reads: ClassVar[Mapping[str, Read]] = {}
    #: What each word is where nothing is said of it.
    _unsaid: ClassVar[Mapping[str, Any]] = {}
    #: The words that are three numbers.
    _triples: ClassVar[frozenset[str]] = frozenset()
    #: The words that are refused together, as an angle within another is, which no assignment of one can tell of.
    _together: ClassVar[frozenset[str]] = frozenset()
    #: The words that are not assigned, each with what to write in place of that.
    _fixed: ClassVar[Mapping[str, str]] = {}
    #: Where it goes, for a refusal of it elsewhere.
    _goes_in: ClassVar[str] = "bodies, groups, lights and cameras stand in a scene, scene(...), which is an element"
    #: Whether it is held by a scene or a group, and not by a body.
    _stands: ClassVar[bool] = True
    #: The name of the function that makes it.
    _called: str = "thing"

    #: What was written, by its word, with what is followed as it was given.
    _given: dict[str, Any]
    #: What shows it, each of which is told of what is written.
    _shown: tuple[Shows, ...]
    #: Which of those is its place in what holds it, if anything does. A scene may look through a camera it does not hold.
    _place: Stands | None = None
    #: Whether it stood somewhere before.
    _left: bool = False
    #: What was refused it because it has a place already, each of which is told once it has left that.
    _awaited: tuple[Awaits, ...] = ()
    #: The components whose bodies gave it to something to hold.
    _holders: owners.Holders
    #: What it holds itself, which only a group does.
    _holds: tuple[Any, ...] = ()
    #: Where it was made, and where each word was assigned whose value could not be told right or wrong there, and each handler.
    _site: Site = ()
    _assigned: dict[str, Site] | None = None
    #: Each handler it was given, by its word, which only what is met by the pointer is.
    _hears: dict[str, Any] | None = None

    def __init__(self, **given: Any) -> None:
        own = self.__dict__
        own["_site"] = owners.nearest()
        own["_given"], own["_shown"], own["_holders"] = dict(self._unsaid), (), ()
        for name, value in given.items():
            self._given[name] = self._taken(name, value)

    def __init_subclass__(cls, **settings: Any) -> None:
        super().__init_subclass__(**settings)
        for name in cls._unsaid:
            # One that a class says otherwise of is read as that says.
            if name not in cls.__dict__:
                setattr(cls, name, _Word(name))

    # -- reading ----------------------------------------------------------------

    def _read(self, name: str) -> Any:
        return Vector3(self, name) if name in self._triples else self._given[name]

    def _part(self, name: str, axis: int) -> Any:
        """One of three numbers, or the signal that part follows."""
        whole = self._three(name)
        return (whole if whole.__class__ is tuple else self._as_three(name, self._now(name)))[axis]

    def _three(self, name: str) -> Any:
        """Three numbers as they were written: a tuple, or what the three follow together."""
        return self._as_three(name, self._given[name])

    def _as_three(self, name: str, value: Any) -> Any:
        """What is held for three numbers as those three, where it may be held otherwise."""
        return value

    def _now(self, name: str) -> Any:
        """What a word comes to at this moment, with nothing in it that is followed."""
        value = self._given[name]
        if not is_following(value):
            return value
        return self._reads[name](name, following.bound(value, {each: each.peek() for each in following.sources(value)}))

    # -- changing ---------------------------------------------------------------

    if not TYPE_CHECKING:
        # Hidden from an editor, which would take a word it does not know for one of the thing's.
        def __setattr__(self, name: str, value: Any) -> None:
            if name[0] == "_" or isinstance(getattr(type(self), name, None), (_Word, property)):
                object.__setattr__(self, name, value)
                return
            if (said := handlers.way(name)) is not None:
                raise AttributeError(f"{self!r} takes no '{name}': {said}")
            near = handlers.meant(name) or next(iter(get_close_matches(name, [*self._unsaid], 1)), None)
            raise AttributeError(f"{self!r} takes no '{name}'" + (f": did you mean '{near}'?" if near else
                                 f": what is assigned to it is {', '.join(self._unsaid)}"))

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"'{name}' is not deleted from {self!r}: assign it another value")

    def _may_change(self, name: str) -> None:
        """Refuses an assignment where what makes a value is running, which is run again for its own reasons."""
        place = owners._place
        if place is owners.DRAWING or place is owners.COMPUTED:
            raise RuntimeError(f"'{name}' of {self!r} is assigned {place.where}: assign it in a function under "
                               "@use_frame, or give it a signal or a computed to follow")

    def _assign(self, name: str, value: Any) -> None:
        self._may_change(name)
        if name in self._fixed:
            raise AttributeError(f"'{name}' of {self!r} is given where it is called, and is not assigned afterwards"
                                 + self._fixed[name])
        taken = self._taken(name, value)
        self._lead(name, taken)
        self._note(name, taken)

    def _assign_part(self, name: str, axis: int, value: Any) -> None:
        """Has one of three numbers be another and leaves the other two as they are written."""
        said = f"{name}.{_AXES[axis]}"
        self._may_change(said)
        if value.__class__ not in following.FOLLOWED:
            value = number(said, value)
        self._lead(name, value)
        whole = self._three(name)
        if whole.__class__ is not tuple:
            self._ends(name)
            whole = self._as_three(name, self._now(name))
        elif is_following(whole[axis]) and not is_following(value):
            self._ends(said)
        self._put(name, (*whole[:axis], value, *whole[axis + 1:]))

    def _lead(self, name: str, value: Any) -> None:
        """Notes the line that assigns what may turn out wrong later: what is followed, and what has to go with another word."""
        assigned = self._assigned
        if name in self._together or is_following(value):
            # The one assigned last comes last.
            self._assigned = {**{word: site for word, site in (assigned or {}).items() if word != name}, name: owners.nearest()}
        elif assigned and name in assigned:
            # A part of three may follow a signal still.
            if name not in self._triples:
                del assigned[name]

    def _taken(self, name: str, value: Any) -> Any:
        """A value as it is held, refused where it was written if it cannot be one of the word."""
        if value.__class__ in following.FOLLOWED:
            return value
        if value.__class__ is Vector3:
            value = value._thing._three(value._name)
        if isinstance(value, (list, tuple)) and is_following(value):
            if name in self._triples:
                if len(value) != 3:
                    four = ", or the four of a quaternion" if name == "rotation" else ""
                    raise TypeError(f"'{name}' of {self!r} is three numbers{four}, not {value!r}")
                return tuple(part if part.__class__ in following.FOLLOWED else number(f"{name}.{axis}", part)
                             for axis, part in zip(_AXES, value))
            return tuple(value)
        try:
            return self._reads[name](name, value)
        except (TypeError, ValueError) as problem:
            raise unfollowed(problem, value)

    def _note(self, name: str, value: Any) -> None:
        """Holds what was written for a word, and says so where that ends what was followed."""
        if is_following(self._given[name]) and not is_following(value):
            self._ends(name)
        self._put(name, value)

    def _put(self, name: str, value: Any) -> None:
        """Holds what a word is now, and tells what shows it where that is another."""
        present = self._given[name]
        if present.__class__ is value.__class__ and same(present, value):
            return
        self._given[name] = value
        for each in self._shown:
            each.tell(name)

    def _ends(self, name: str) -> None:
        warnings.warn(f"'{name}' of {self!r} followed a signal, and the plain value assigned here ends that: "
                      "write the signal itself, or assign a computed, for it to go on", UserWarning,
                      stacklevel=_outside())

    # -- what shows it ----------------------------------------------------------

    #: What it is as a value, which a sketch that is a class has in its place.
    _value: ClassVar[Callable[..., Any]]

    def _present(self, values: Mapping[str, Any]) -> Any:
        """The value it is with ``values`` for its words, or a refusal of those that do not go together."""
        return self._value(**{name: value for name, value in values.items() if name != "visible"})

    def _words_now(self) -> dict[str, Any]:
        """What each of its words comes to at this moment."""
        return {name: self._now(name) for name in self._unsaid}

    def _at_present(self) -> Any:
        """The value it is at this moment."""
        return self._present(self._words_now())

    def _described(self, values: Mapping[str, Any]) -> str:
        """What it is with ``values`` for its words, as text."""
        return self._present(values).describe()

    def _said(self, values: Mapping[str, Any]) -> str:
        """That text, which says so of a thing that is hidden."""
        return ("" if values.get("visible", True) else "hidden ") + self._described(values)

    def describe(self) -> str:
        """What it is at this moment as text, for reading and for comparing."""
        return self._said(self._words_now())

    def _standing(self, name: str, whole: bool = False) -> tuple[_native.KeptScene, int]:
        """The scene it stands in as the engine keeps it, with all that was written until now, and what it is there.

        That is for ``name`` to be asked of it, which is refused where it
        stands nowhere, or where something written was that says where it is
        or, with ``whole``, how large.
        """
        reading._warn_of_passing(partial(reading._asked_once, name, self))
        if self._place is None and owners._place is not None and owners._place.later:
            # A signal written in this function may be what brings it.
            for shows in [*owners._owner.work.shows][:1]:
                shows.find()
        while (place := self._place) is not None:
            found = place.asked(whole)
            # What it is brought up to may have taken it away, or have put it elsewhere.
            if self._place is place:
                return found
        if self._left:
            raise ValueError(f"'{name}' is asked of {self!r}, which stands in no scene any more: its component has ended, or "
                             "a condition or a list has let go of it. Ask while it is there, in the component that made it")
        raise ValueError(f"'{name}' is asked of {self!r}, which stands in no scene: it does once the body has returned "
                         "what holds it, and while no condition leaves it out, so ask in a function under @use_frame, or once "
                         "in one given to on_mount")

    def _component(self) -> owners.Owner | None:
        """The component it stands in, or ``None`` while it stands nowhere."""
        return None if self._place is None else self._place.component()

    def _held_by(self, holder: str) -> None:
        """Notes that a body gave it to what holds it, which one thing alone does at a time."""
        holders = owners.held_by_one_more(self._holders)
        if holders is None:
            raise ValueError(f"{self!r} is given to {holder}, and stands in another already: a thing stands in one "
                             "place, so call its component again for another")
        self._holders = holders

    def _blamed(self, error: Raised) -> Raised:
        """An error of the thing, with the line of the sketch that it is of."""
        return blame_made(error, self._site, self._assigned)

    def _at_odds(self, error: Raised, changed: Collection[str]) -> Raised:
        """An error of words that do not go together, with the line of the last one that was assigned, of those that ``changed``."""
        words = [word for word in self._together if word in changed] or [*self._together]
        return self._blamed(about(error, *[word for word in reversed(self._assigned or {}) if word in words], *words))

    def _noted(self) -> tuple[partial[None], tuple[Any, ...]]:
        """What gives back all that is written of it now, and what is written there and held in it."""
        return partial(self._put_back, dict(self._given)), (*self._given.values(), *self._holds)

    def _put_back(self, given: Mapping[str, Any]) -> None:
        for name, value in given.items():
            self._put(name, value)

    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = object.__hash__

    def __copy__(self) -> SceneThing:
        return self

    def __deepcopy__(self, memo: dict[int, Any]) -> SceneThing:
        return self

    def __repr__(self) -> str:
        key = self._given.get("key")
        return f"{self._called}({'' if key is None else f'key={key!r}'})"


def point(given: Sequence[float] | Vector3) -> Vector:
    """A point of space as three numbers, each part of a thing's own that follows a signal at what that holds now."""
    if given.__class__ is Vector3:
        given = given._thing._as_three(given._name, given._thing._now(given._name))
    return _vector(given, "a point")


def words(value: type) -> dict[str, Any]:
    """The words of a thing that is a dataclass as a value: each field with what it is where nothing is said of it."""
    return {field.name: field.default for field in fields(value)}


def seen(name: str, visible: Any) -> bool:
    """Whether a thing is there to see. Text is refused: CSS hides an element by that, and here any would show the thing."""
    if isinstance(visible, str):
        raise TypeError(f"'{name}' of a thing in a scene takes True or False, or a signal or a computed of that, not {visible!r}")
    return bool(visible)


def unhidden(called: str) -> Never:
    """Refuses to hide a value, which stands nowhere to be shown again."""
    raise TypeError(f"'visible' is given to {called}(...) in a sketch that is a class or in none, whose scene is described "
                    "anew in every frame: leave the thing out of a frame that does not show it, or write the sketch as a "
                    "function under @sketch")


def made(called: str, value: Callable[..., Made], thing: Callable[..., Made], **given: Any) -> Made:
    """What a call answers: the ``thing`` in the body of a component, and the ``value`` in a sketch that is a class."""
    place = owners._place
    if place is not None:
        place.making(called)
    if place is owners.BODY:
        return thing(**given)
    if given.pop("visible", True) is not True:
        unhidden(called)
    return value(**given)


def gathered(things: Iterable[Any], holder: str, read: bool = False) -> tuple[Any, ...]:
    """What a scene or a group was given to hold: lists and generators opened, ``None`` and truth values passed over.

    A signal or a computed is left as it is, and is opened where it is read:
    then with ``read``, since a generator there would run too late.
    """
    found: list[Any] = []

    def take(each: Any) -> None:
        if isinstance(each, SceneThing) and each._stands or each.__class__ in following.FOLLOWED:
            found.append(each)
        elif isinstance(each, SceneThing):
            raise TypeError(f"{holder} holds bodies, groups, lights and cameras, not {each!r}: {each._goes_in}")
        elif each is None or each is True or each is False:
            pass
        elif isinstance(each, Iterable) and not isinstance(each, (str, Element)) and not (
                read and isinstance(each, Iterator)):
            for inner in each:
                take(inner)
        elif isinstance(each, Iterator):
            raise TypeError(f"{holder} was answered {each!r}, whose code runs only as it is gone through, after the "
                            "component or the function it is of: return a list of the things, and do not yield them")
        else:
            raise TypeError(f"{holder} holds bodies, groups, lights and cameras, not {each!r}" + (
                ": an element is beside a scene and not in it, as in box(scene(...), text(...))"
                if isinstance(each, (str, Element)) else ": call it" if callable(each) else ""))

    take(list(things))
    if not read:
        for each in found:
            if isinstance(each, SceneThing):
                each._held_by(holder)
    return tuple(found)


def _outside() -> int:
    """How many calls up the code is that wrote a word, which is none of this module's."""
    depth, frame = 1, sys._getframe(1)
    while frame.f_back is not None and frame.f_code.co_filename == __file__:
        depth, frame = depth + 1, frame.f_back
    return depth
