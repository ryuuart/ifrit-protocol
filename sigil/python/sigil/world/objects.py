"""What stands in a scene: an object of a mesh, many of one, objects moved as one body, and the shapes with a name."""

from __future__ import annotations

import functools
import inspect
import math
import zlib
from collections.abc import Hashable, Mapping
from dataclasses import dataclass, replace
from types import FunctionType, MethodType
from typing import TYPE_CHECKING, Any, Callable, Iterable, Literal, Never, ParamSpec, Sequence, TypeAlias, Unpack

from sigil import _angle as angles
from sigil import _instances as many
from sigil import _native, solids
from sigil._checked import Vector, _vector, number
from sigil._mesh import Mesh
from sigil._native import Path
from sigil._numpy import numpy as np
from sigil.color import Color
from sigil.elements import following, handlers, naming, style
from sigil.elements.handlers import Handlers, Hears
from sigil.signals import Computed, Readable, computed
from sigil.signals import owner as owners
from .materials import Material, MaterialThing, _is_drawing
from .thing import Amount, Box3, Numbers, SceneThing, Switch, Triple, Vector3, gathered, is_following, seen, unhidden
from .thing import point as a_point
from .values import Quaternion, _after, _numbers, _rotation, _turned, _turns, quaternion

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

    from sigil.elements._declared import Attribute

__all__ = [
    "Body", "Group", "Instances", "Object", "cuboid", "curved_plane", "cylinder", "dodecahedron", "group", "heightfield",
    "instances", "lathe", "model", "parametric", "plane", "polyhedron", "sphere", "torus",
]

Given = ParamSpec("Given")

#: What a body is made of, or a signal or a computed of it.
Worn: TypeAlias = Material | Readable[Any] | None


# -- objects ---------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class Object:
    """One thing in the scene: a shape, what it is made of and where it is."""

    mesh: Mesh
    material: Material
    position: Vector = (0.0, 0.0, 0.0)
    rotation: Quaternion = (0.0, 0.0, 0.0, 1.0)
    scale: Vector = (1.0, 1.0, 1.0)
    key: str | None = None
    #: Where the body is drawn within the object's own placement, when it is drawn at many places.
    instances: "Instances | None" = None
    #: Whether it casts shadows, and whether they fall on it. One that says ``None`` does as the group it is in says, and
    #: does both where none says.
    cast_shadow: bool | None = None
    receive_shadow: bool | None = None

    def replace(self, *, position: Sequence[float] | None = None, rotation: Sequence[float] | None = None,
                scale: float | Sequence[float] | None = None, key: Hashable = None) -> "Object":
        """A copy of this object that stands, is turned, is as large or is keyed as given, and is otherwise as it was."""
        if scale is not None:
            scale = _size("scale", scale)
        return replace(
            self,
            position=self.position if position is None else _vector(position, "where an object is"),
            rotation=self.rotation if rotation is None else _rotation(rotation),
            scale=self.scale if scale is None else scale,
            key=self.key if key is None else str(key),
        )

    def describe(self, key: str) -> str:
        placed = [f"at {_numbers(self.position)}"]
        if self.rotation != (0.0, 0.0, 0.0, 1.0):
            placed.append(f"turned {_numbers(self.rotation)}")
        if self.scale != (1.0, 1.0, 1.0):
            placed.append(f"scaled {_numbers(self.scale)}")
        if self.instances is not None:
            placed.append(self.instances.describe())
        placed += _shading(self.cast_shadow, self.receive_shadow)
        return f"object {key}: {self.mesh.describe()} {' '.join(placed)}\n  {self.material.describe()}"


def _object(mesh: Mesh, *, position: Sequence[float] = (0.0, 0.0, 0.0), rotation: Sequence[float] | None = None,
            scale: float | Sequence[float] = 1.0, key: Hashable = None, material: Material | None = None) -> Object:
    """An object of a mesh, as every shape comes to one."""
    return Object(_shape("mesh", mesh), _made_of("material", material) or Material(),
                  _vector(position, "where an object is"),
                  (0.0, 0.0, 0.0, 1.0) if rotation is None else _rotation(rotation), _size("scale", scale),
                  None if key is None else str(key))


def _shape(_: str, mesh: Any) -> Mesh:
    if not isinstance(mesh, Mesh):
        raise TypeError(f"an object's shape is a Mesh, not {mesh!r}")
    return mesh


def _made_of(_: str, material: Any) -> Material | None:
    if material is not None and not isinstance(material, Material):
        part = "color_texture" if _is_drawing(material) else "color"
        raise TypeError(f"'material' takes a Material, not {material!r}: give material=material({part}=...)")
    return material


def _size(_: str, scale: Any) -> Vector:
    if not isinstance(scale, (int, float)):
        return _vector(scale, "a scale")
    if not math.isfinite(scale):
        raise ValueError(f"a scale is one finite number, or three, not {scale!r}")
    return (float(scale),) * 3


def _shades(name: str, shades: Any) -> bool | None:
    """What a thing says of its part in the shadows, where it says anything."""
    return None if shades is None else seen(name, shades)


def _shading(casts: bool | None, receives: bool | None) -> list[str]:
    """What a thing says of its part in the shadows, as text."""
    said = [] if casts is None else ["casting a shadow" if casts else "casting no shadow"]
    return said if receives is None else [*said, "taking shadows" if receives else "taking no shadows"]


def _named(_: str, key: Any) -> Hashable:
    """A key as it was given, which is what a thing is found by."""
    try:
        hash(key)
    except TypeError:
        raise TypeError(f"'key' takes a value a dict can hold as a key, such as a number or text, not {key!r}") from None
    return key


# -- what stands -----------------------------------------------------------

_AT_REST: Mapping[str, Any] = {
    "position": (0.0, 0.0, 0.0), "rotation": (0.0, 0.0, 0.0), "scale": (1.0, 1.0, 1.0), "key": None,
    "visible": True, "cast_shadow": None, "receive_shadow": None}
#: The words by which a thing has a part in the shadows, which a value takes too.
_SHADES = ("cast_shadow", "receive_shadow")


class ThingKeywords(Handlers, total=False):
    """What a body and a group take as keywords in the body of a component beside what a value of either does."""

    #: Whether it is there to see, with all it holds.
    visible: bool | Readable[Any]
    #: Whether it casts shadows, and whether they fall on it. What a group says is so for each it holds that says nothing.
    cast_shadow: bool | Readable[Any] | None
    receive_shadow: bool | Readable[Any] | None
    pointer_events: Literal["auto", "none"] | Readable[Any] | None


#: The words of what the pointer and the keys do to it. They change nothing that is seen, so they are held beside what the
#: scene is told.
_HEARD = handlers.NAMES | {"pointer_events"}


class _Placing(SceneThing, Hears):
    """A thing that is somewhere, is turned and is as large as it says, in what holds it, and that the pointer may meet.

    What is to be done when it does is a function given by a word of its
    own, ``on_click`` and those beside it, with the call or assigned later.
    """

    _reads = {"position": lambda _, point: _vector(point, "where an object is"), "rotation": _turns, "scale": _size,
              "key": _named, "visible": seen, "cast_shadow": _shades, "receive_shadow": _shades}
    _unsaid = _AT_REST
    _triples = frozenset({"position", "rotation", "scale"})
    _fixed = {"key": ""}

    if TYPE_CHECKING:
        position: Numbers
        rotation: Numbers
        scale: Attribute[Vector3, Triple | Amount]
        key: Hashable
        visible: Switch
        cast_shadow: Attribute[bool | None, bool | Readable[Any] | None]
        receive_shadow: Attribute[bool | None, bool | Readable[Any] | None]

    def __init__(self, **given: Any) -> None:
        hears, passed = handlers.given(given, self._called), given.pop("pointer_events", None)
        super().__init__(**given)
        self._hears = hears
        self.pointer_events = passed

    @property
    def pointer_events(self) -> Any:
        """``"none"`` for the pointer to pass over it, as if it were not there, so that what is behind it hears.

        A body that says neither ``"none"`` nor ``"auto"`` does as the group
        it is in, and a group as the scene. CSS has it so, of elements.
        """
        return self._passed

    @pointer_events.setter
    def pointer_events(self, value: Literal["auto", "none"] | Readable[Any] | None) -> None:
        self._may_change("pointer_events")
        if value is not None and value.__class__ not in following.FOLLOWED:
            style.read("pointer_events", value)
        self._passed = value

    def _passed_over(self) -> str | None:
        """What it says of whether the pointer passes over it now, if anything."""
        value = self._passed.peek() if self._passed.__class__ in following.FOLLOWED else self._passed
        try:
            return None if value is None else style.read("pointer_events", value)
        except ValueError as problem:
            raise ValueError(f"in {self!r}, {problem}") from None

    def _hear(self, name: str, function: Any) -> None:
        """Holds what is called from now on when something happens to it, or has nothing be, of which no scene is told."""
        self._may_change(name)
        if owners._place is owners.BODY:
            handlers.noted(function)
        self._hears = {**(self._hears or {}), name: handlers.checked(name, function, self)}
        self._assigned = {**(self._assigned or {}), name: owners.nearest()}

    def _as_three(self, name: str, value: Any) -> Any:
        # A rotation written as a quaternion is held as one, and read as the three turns that come to it.
        return _three_turns(value) if name == "rotation" and value.__class__ is tuple and len(value) == 4 else value

    def _taken(self, name: str, value: Any) -> Any:
        if name == "rotation" and isinstance(value, (tuple, list)) and len(value) == 4 and is_following(value):
            four = tuple(part if part.__class__ in following.FOLLOWED else number("quaternion", part) for part in value)
            # The four are one turn, so what follows any of them is followed for all of it.
            return Computed(lambda: _bound(four))
        return super()._taken(name, value)

    @property
    def quaternion(self) -> Quaternion:
        """How it is turned as four numbers. Assigned them, it is turned so whatever ``rotation`` said, and the other way round."""
        turned = self._now("rotation")
        return turned if len(turned) == 4 else quaternion(*turned)

    @quaternion.setter
    def quaternion(self, value: Sequence[Amount] | Readable[Any]) -> None:
        if value.__class__ not in following.FOLLOWED and len(tuple(value)) != 4:  # type: ignore[arg-type]
            raise TypeError(f"'quaternion' of {self!r} is four numbers, as quaternion(...) makes them, not {value!r}")
        self._assign("rotation", value)

    @property
    def bounds(self) -> Box3:
        """The upright box in the scene round all of it: round a body, or round everything a group holds, however deep.

        It is true of all that was written before that line, as
        :meth:`to_global` is. Where nothing in it takes up room it is a point,
        where the thing itself is. three.js has it as ``Box3.setFromObject``.
        """
        kept, number = self._standing("bounds", whole=True)
        least, most = kept.bounds(number)
        return Box3(tuple(least), tuple(most))

    @bounds.setter
    def bounds(self, value: Never) -> None:
        raise AttributeError(f"'bounds' of {self!r} is what it takes up in the scene, and is not assigned: assign position, "
                             "rotation and scale")

    def to_global(self, point: Sequence[float] | Vector3 = (0.0, 0.0, 0.0)) -> Vector:
        """Where a point of its own space is in the scene, through every group it is in: where it is itself, with none given.

        It is true of all that was written before that line, and is asked in
        a function under ``@use_frame``, since a thing stands in a scene only
        once the body has returned. three.js calls it ``localToWorld``, and of
        the thing itself ``getWorldPosition``.
        """
        kept, number = self._standing("to_global")
        return tuple(kept.to_global(number, a_point(point)))

    def to_local(self, point: Sequence[float] | Vector3) -> Vector:
        """Where a point of the scene is in its own space, the way back from :meth:`to_global`.

        One that a scale of 0 flattens has no one point there, and refuses.
        three.js calls it ``worldToLocal``.
        """
        kept, number = self._standing("to_local")
        try:
            return tuple(kept.to_local(number, a_point(point)))
        except ValueError:
            raise ValueError(f"'to_local' is asked of {self!r}, which a scale of 0 flattens, its own or that of a group it is "
                             "in, so no one point of it is there: ask while its scale is another") from None

    def replace(self, **given: Any) -> Any:
        raise TypeError(f"replace() makes another of what is a value, and {self!r} is a thing, which changes: assign to "
                        "it, as in ball.position.x = 2, or call its component again for another")


if not TYPE_CHECKING:
    for _handler in handlers.NAMES:
        setattr(_Placing, _handler, property(lambda self, name=_handler: (self._hears or {}).get(name),
                                             lambda self, function, name=_handler: self._hear(name, function)))


class Body(_Placing, Object):
    """A body made in the body of a component: a shape, what it is made of, and where it is.

    ``position``, ``rotation`` and ``scale`` are each three numbers, whose
    parts ``x``, ``y`` and ``z`` are assigned by themselves; a ``scale``
    of one number is of all three. ``rotation`` is turns in radians about
    x, then y, then z as they stand in what holds the body, which three.js
    calls the order ``"ZYX"``, and ``quaternion`` the same as four numbers.
    One that is not ``visible`` stays all it is, and is not drawn, casts no
    shadow and is met by no pointer and no ray.
    With ``cast_shadow`` ``False`` it is seen and casts none, and with
    ``receive_shadow`` ``False`` none fall on it, its own neither. One that
    says ``None`` of either does as the group it is in.
    ``mesh`` is its shape, a geometry there. ``material`` is what it is made of: one read of a body that was
    given none, or one made at the top of the file, is from then on this
    body's own.
    """

    _reads = {**_Placing._reads, "mesh": _shape, "material": _made_of, "instances": lambda _, value: value}
    _unsaid = {"mesh": None, "material": None, **_AT_REST, "instances": None}
    _fixed = {**_Placing._fixed, "instances": ": give instances() a computed of the places for them to change"}

    #: Whether :func:`instances` took its shape and what it is made of, to draw at many places.
    _drawn_at_many: bool = False

    if TYPE_CHECKING:
        mesh: Attribute[Mesh, Mesh | Readable[Any]]
        material: Attribute[MaterialThing, Worn]

    def __init__(self, called: str, **given: Any) -> None:
        # First, since what refuses one of the rest names it.
        self._called = called
        super().__init__(**given)

    def _standing(self, name: str, whole: bool = False) -> tuple[_native.KeptScene, int]:
        if self._drawn_at_many:
            raise ValueError(f"'{name}' is asked of {self!r}, which was given to instances() and is seen nowhere itself: ask "
                             f"what that answered, as in many.{name}")
        return super()._standing(name, whole)

    def _may_change(self, name: str) -> None:
        super()._may_change(name)
        if self._drawn_at_many:
            raise AttributeError(f"'{name}' of {self!r} is not assigned: it was given to instances(), and is seen nowhere "
                                 f"itself. Assign it to what that answered, as in many.{name} = ...")

    def _read(self, name: str) -> Any:
        given = self._given[name] if name == "material" else self
        if given is None or given.__class__ is Material:
            self._put(name, MaterialThing(**vars(given or Material())))
        return super()._read(name)

    def _value(self, *, material: Material | None, rotation: Sequence[float], key: Hashable, **given: Any) -> Object:
        made = Material() if material is None else material
        return Object(material=made._at_present() if isinstance(made, MaterialThing) else made,
                      rotation=_rotation(rotation), key=None if key is None else str(key), **given)

    def _described(self, values: Mapping[str, Any]) -> str:
        return self._present(values).describe(self._called if self.key is None else str(self.key))

    describe = SceneThing.describe


class Group(_Placing):
    """Things moved as one: each keeps its own place within the group, and the group is placed."""

    _called = "group"

    def __init__(self, *things: Any, **given: Any) -> None:
        super().__init__(**given)
        self._holds = gathered(things, repr(self))

    def _described(self, values: Mapping[str, Any]) -> str:
        return (f"group{'' if self.key is None else f' {self.key}'} at {_numbers(values['position'])} turned "
                f"{_numbers(_rotation(values['rotation']))} scaled {_numbers(values['scale'])}"
                + "".join(f" {said}" for said in _shading(values["cast_shadow"], values["receive_shadow"])))


def _three_turns(turned: Sequence[float]) -> Vector:
    """The turns about x, then y, then z that a quaternion comes to, each within half a turn."""
    x, y, z, w = turned
    return (math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)),
            math.asin(min(max(2 * (w * y - z * x), -1.0), 1.0)),
            math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))


def _bound(given: Any) -> Any:
    """What was given with what every signal and computed in it holds now, read as a computed reads."""
    return following.bound(given, {each: each() for each in following.sources(given)})


def _shaped(make: Callable[Given, Object]) -> Callable[Given, Body]:
    """A function that makes an object of a shape as authors call it: in the body of a component it answers a :class:`Body`.

    There a shape that follows something is made anew each time that changes.
    """
    called = make.__name__
    takes = _takes(make)

    @functools.wraps(make)
    def shaped(*given: Given.args, **named: Given.kwargs) -> Any:
        place = owners._place
        if place is not None:
            place.making(called)
        if not takes >= named.keys():
            # Beside its own, a shape is given what the body it is to be hears, whether that is seen, and its shadows.
            said = {name: named.pop(name) for name in [*named] if name not in takes}
            _check_said(make, said)
            if place is not owners.BODY:
                return replace(make(*given, **named), **_shaded(said))
            named.update(said)
        if place is not owners.BODY:
            return make(*given, **named)
        placing = {name: named.pop(name) for name in (*_AT_REST, "material", *_HEARD) if name in named}
        if placing.get("rotation", ...) is None:
            del placing["rotation"]
        shape = [*given], dict(named)
        if not is_following((*shape[0], *shape[1].values())):
            return Body(called, mesh=make(*given, **named).mesh, **placing)
        owners.give(*(each for each in (*given, *named.values()) if isinstance(each, (FunctionType, MethodType))))

        def mesh() -> Mesh:
            present, others = _bound(shape)
            return make(*present, **others).mesh

        return Body(called, mesh=computed(mesh), **placing)

    return shaped


def _takes(make: Callable[..., Any]) -> frozenset[str]:
    """The words a function names as its own."""
    return frozenset(name for name, word in inspect.signature(make).parameters.items()
                     if word.kind not in (word.VAR_POSITIONAL, word.VAR_KEYWORD))


def _shaded(said: Mapping[str, Any]) -> dict[str, bool | None]:
    """What a value is given of its part in the shadows."""
    return {name: _shades(name, said[name]) for name in _SHADES if name in said}


def _check_said(make: Callable[..., Any], said: Mapping[str, Any]) -> None:
    """Refuses what a call of ``make`` was given beside its own if it is no word of a thing, or a value is asked for."""
    called = make.__name__
    others = [name for name in said if name not in _HEARD and name not in _AT_REST]
    handlers.refused(others, called)
    if others:
        near = naming.nearest(others[0], {*_takes(make), *_HEARD, *_AT_REST})
        raise TypeError(f"{called}() got an unexpected keyword argument '{others[0]}'" + (f". Did you mean '{near}'?" if near else ""))
    if owners._place is not owners.BODY:
        handlers.given({**said}, called)
        if said.get("pointer_events") is not None:
            raise TypeError(f"'pointer_events' is given to {called}(...) in a sketch that is a class or in none, where nothing "
                            "hears the pointer: write the sketch as a function under @sketch")
        if said.get("visible", True) is not True:
            unhidden(called)


@_shaped
def model(mesh: Mesh | Readable[Any], *, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
          scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """An object of any mesh.

    ``rotation`` is three turns about x, y and z, or a quaternion as
    :func:`quaternion` makes one; ``scale`` is one number or one an axis.
    ``material`` is what it is made of, as :func:`material` makes one, and
    the plain material where it is left out.
    """
    return _object(mesh, position=position, rotation=rotation, scale=scale, key=key, material=material)


def group(*things: Any, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
          scale: Amount | Triple = 1.0, key: Hashable = None, **said: Unpack[ThingKeywords]) -> Group:
    """Objects moved as one body: each keeps its own place within the group, and the group is placed.

    The group is scaled, then turned about its own origin, then moved
    to ``position``. With a ``key`` each object's key is that of the group, a
    stroke, and its own.

    In a sketch that is a class it answers the list of those objects, and
    is as large each way. In the body of a component it answers a
    :class:`Group`, which is moved as a body is, holds lights, cameras and
    other groups too, and whatever :func:`~sigil.signals.each` and
    :func:`~sigil.signals.when` answer. One that is not ``visible`` hides
    all it holds, and lights nothing by it. Its ``cast_shadow`` and its
    ``receive_shadow`` are those of everything it holds that says nothing of
    its own, however deep.
    """
    place = owners._place
    if place is not None:
        place.making("group")
    _check_said(group, said)
    if place is owners.BODY:
        return Group(*things, position=position, scale=scale, key=key, **said,
                     **({} if rotation is None else {"rotation": rotation}))

    position = _vector(position, "where a group is")
    turned = (0.0, 0.0, 0.0, 1.0) if rotation is None else _rotation(rotation)
    scale = float(scale)
    placed: list[Object] = []
    shaded = _shaded(said)

    def take(thing) -> None:
        if thing is None:
            return
        if isinstance(thing, Object):
            x, y, z = _turned(tuple(part * scale for part in thing.position), turned)
            own = thing.key if thing.key is not None else f"#{len(placed)}"
            placed.append(replace(
                thing, position=(x + position[0], y + position[1], z + position[2]),
                rotation=_after(thing.rotation, turned), scale=tuple(part * scale for part in thing.scale),
                key=thing.key if key is None else f"{key}/{own}",
                **{name: value for name, value in shaded.items() if getattr(thing, name) is None}))
        elif isinstance(thing, (list, tuple)) or hasattr(thing, "__next__"):
            for inner in thing:
                take(inner)
        else:
            raise TypeError(f"a group is made of objects, not {thing!r}")

    take(things)
    return placed  # type: ignore[return-value]


class Instances:
    """The places one body is drawn at, and its colour at each, as :func:`instances` reads them."""

    __slots__ = ("_places", "_colors", "_native")

    def __init__(self, places: "NDArray", colors: "NDArray | None"):
        self._places, self._colors = places, colors
        self._native = _native.Instances(places, colors)

    def __len__(self) -> int:
        return len(self._native)

    def describe(self) -> str:
        held = self._places.tobytes() + (b"" if self._colors is None else self._colors.tobytes())
        colored = "" if self._colors is None else " each in its colour"
        return f"at {len(self)} places{colored} {zlib.crc32(held):08x}"


def instances(body: Object | Mesh, position: "ArrayLike | Readable[Any]", *, rotation: "ArrayLike | Readable[Any]" = (0.0, 0.0, 0.0),
              scale: "ArrayLike | Readable[Any]" = 1.0,
              color: "ArrayLike | Sequence[Color] | Readable[Any] | None" = None,
              key: Hashable = None, **said: Unpack[ThingKeywords]) -> Body:
    """One body at many places, given as arrays, as one object of the scene.

    ``body`` is a shape and what it is made of, such as ``sphere(0.1,
    material=material(roughness=0.3))``. ``position`` is an array of rows
    ``(x, y, z)``, one for each place. ``rotation`` is three turns about x,
    y and z, or a quaternion, and ``scale`` a number, one for all or a row
    for each; ``scale`` may be three a place, one an axis, too. ``color``
    is a colour for each place in place of the material's: an array of
    three or four numbers from 0 to 1 a row, or a list of colours.

    The renderer draws bodies of one mesh together, however many there
    are, and however many colours those have, which are told apart as a
    screen shows them, a byte a channel. An object made once and shown
    every frame has its arrays read once.

    What comes back is an object: ``replace()`` and :func:`group` move all
    of them as one. In the body of a component it is a :class:`Body`, which
    is moved as one too, and the arrays are followed where a signal or a
    computed holds them. The ``body`` made there for it is seen nowhere
    itself: its material is that of what comes back, and nothing else is
    assigned to it afterwards. ``visible``, ``cast_shadow``,
    ``receive_shadow`` and a handler are given to this call and not to that
    body, and a handler is told by ``event.instance`` which of the places it was.
    """
    place = owners._place
    if place is not None:
        place.making("instances")
    _check_said(instances, said)
    if isinstance(body, Mesh):
        body = _object(body)
    if not isinstance(body, Object):
        raise TypeError(f"instances() draws an object or a Mesh, not {body!r}")
    if body.instances is not None or (body.position, body.rotation, body.scale) not in (
            ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0)), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))):
        raise ValueError("instances() says where each body is: "
                         "give it one with no position, rotation or scale of its own")
    for name in _SHADES:
        if (body._given[name] if isinstance(body, Body) else getattr(body, name)) is not None:
            raise ValueError(f"'{name}' is given to the body that instances() draws at many places, all of which it is said "
                             f"of together: write instances(..., {name}=...)")
    arrays = (position, rotation, scale, color)
    key = body.key if key is None else key
    if place is not owners.BODY:
        return replace(body, instances=_places(*arrays), key=None if key is None else str(key),  # type: ignore[return-value]
                       **_shaded(said))
    places = computed(lambda: _places(*_bound(arrays))) if is_following(arrays) else _places(*arrays)
    if isinstance(body, Body):
        if body._hears:
            raise ValueError(f"'{next(iter(body._hears))}' is given to {body!r}, which instances() draws at many places and is "
                             "met nowhere itself: give it to instances(...), whose handlers are told which place it was")
        if body._given["visible"] is not True:
            raise ValueError(f"'visible' is given to {body!r}, which instances() draws at many places and is seen nowhere "
                             "itself: give it to instances(...)")
        body._held_by("instances(...)")
        body._drawn_at_many = True
    # The material is read of a body, so that the two have the one from here on.
    return Body("instances", mesh=body.mesh, material=body.material, instances=places, key=key, **said)


def _places(position: Any, rotation: Any, scale: Any, color: Any) -> Instances:
    """The places a body is drawn at, from an array of each."""
    placed = many.places(position, 3)
    count = len(placed)
    rows = np.empty((count, 10), np.float32)
    rows[:, :3] = placed
    rows[:, 3:7] = many.rotations(rotation, count)
    rows[:, 7:] = many.scales(scale, count, 3)
    colors = None if color is None else many.colors("color", color, count)
    return Instances(rows, colors)


@_shaped
def plane(width: Amount, height: Amount, *, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
          scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A flat rectangle facing the viewer, textured edge to edge with the texture's top up."""
    return _object(Mesh("rectangle", (float(width), float(height))),
                   position=position, rotation=rotation, scale=scale, key=key, material=material)


@_shaped
def cuboid(width: Amount, height: Amount, depth: Amount, *, radius: Amount = 0.0,
           position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None, scale: Amount | Triple = 1.0,
           key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A box in space: a solid of six faces at right angles, whose edges and corners are rounded to ``radius``.

    They are sharp unless a radius is given. One is no more than half of the
    least side, however much is asked for, by which a cube is a ball. The box
    is as large with it as without, and a texture lies on each face as on a
    sharp one's, from edge to edge.
    """
    radius = number("radius", radius, "how round the edges of a cuboid are, 0 or more, 0 for sharp ones", least=0.0)
    rounded = (radius,) if radius else ()
    return _object(Mesh("box", (float(width), float(height), float(depth), *rounded)),
                   position=position, rotation=rotation, scale=scale, key=key, material=material)


@_shaped
def sphere(radius: Amount, *, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
           scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A ball."""
    return _object(Mesh("sphere", (float(radius),)), position=position, rotation=rotation, scale=scale, key=key,
                   material=material)


@_shaped
def cylinder(radius: Amount, height: Amount, *, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
             scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A cylinder standing along y."""
    return _object(Mesh("cylinder", (float(radius), float(height))),
                   position=position, rotation=rotation, scale=scale, key=key, material=material)


@_shaped
def torus(radius: Amount, tube: Amount, *, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
          scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A ring lying flat, ``radius`` from its centre to the middle of a tube ``tube`` thick."""
    return _object(Mesh("torus", (float(tube), float(radius))),
                   position=position, rotation=rotation, scale=scale, key=key, material=material)


@_shaped
def curved_plane(width: Amount, height: Amount, angle: Amount | str, *, width_segments: int = 48,
                 position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None, scale: Amount | Triple = 1.0,
                 key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A plane rolled about a vertical axis through ``angle``, as wide along its curve as a flat one.

    The angle is in radians or text such as ``"90deg"``.
    A positive angle carries its edges away from the viewer, as a page
    wrapped on a column; a negative one brings them toward the viewer, as
    a screen that surrounds. It is drawn in ``width_segments`` flat strips.
    """
    angle = angles.read("angle", angle)
    if abs(angle) < 1e-6:
        return _object(Mesh("rectangle", (float(width), float(height))), position=position, rotation=rotation, scale=scale, key=key, material=material)
    radius = width / angle
    top, bottom = height / 2.0, -height / 2.0
    points: list[list[Vector]] = [[], []]
    normals: list[list[Vector]] = [[], []]
    for column in range(width_segments + 1):
        swept = (column / width_segments - 0.5) * angle
        x, z = radius * math.sin(swept), radius * (math.cos(swept) - 1.0)
        normal = (math.sin(swept), 0.0, math.cos(swept))
        points[0].append((x, top, z))
        points[1].append((x, bottom, z))
        normals[0].append(normal)
        normals[1].append(normal)
    return _object(Mesh.grid(points, normals), position=position, rotation=rotation, scale=scale, key=key,
                   material=material)


@_shaped
def heightfield(width: Amount, height: Amount, depth: Callable[[float, float], float], *, width_segments: int = 32,
                height_segments: int = 32, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
                scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A plane whose points are pushed toward the viewer by ``depth(u, v)``.

    ``u`` runs from 0 at the left to 1 at the right and ``v`` from 0 at
    the top to 1 at the bottom, as the texture does.
    """
    columns, rows = width_segments, height_segments
    points = [[(width * (column / columns - 0.5), height * (0.5 - row / rows),
                float(depth(column / columns, row / rows)))
               for column in range(columns + 1)] for row in range(rows + 1)]
    normals = []
    for row in range(rows + 1):
        line = []
        for column in range(columns + 1):
            left, right = points[row][max(column - 1, 0)], points[row][min(column + 1, columns)]
            above, under = points[max(row - 1, 0)][column], points[min(row + 1, rows)][column]
            along = (right[0] - left[0], right[1] - left[1], right[2] - left[2])
            up = (above[0] - under[0], above[1] - under[1], above[2] - under[2])
            x = along[1] * up[2] - along[2] * up[1]
            y = along[2] * up[0] - along[0] * up[2]
            z = along[0] * up[1] - along[1] * up[0]
            length = math.sqrt(x * x + y * y + z * z) or 1.0
            line.append((x / length, y / length, z / length))
        normals.append(line)
    return _object(Mesh.grid(points, normals), position=position, rotation=rotation, scale=scale, key=key,
                   material=material)


def _unit(x: float, y: float, z: float) -> Vector:
    length = math.sqrt(x * x + y * y + z * z)
    return (x / length, y / length, z / length) if length > 1e-12 else (0.0, 0.0, 1.0)


def _cross(a: Vector, b: Vector) -> Vector:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


@_shaped
def lathe(profile: Path | Iterable[Sequence[float]] | Readable[Any], *, segments: int = 64,
          position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None, scale: Amount | Triple = 1.0,
          key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A shape turned on a lathe: pairs of a radius and a height, or a path drawn to the right of the axis, turned about y.

    Its mesh is the one :func:`sigil.solids.lathe` makes, which needs
    NumPy. The outside is the side away from the axis, whichever end the
    profile begins at, and there is an edge where the profile turns by
    more than 30 degrees. The texture wraps once around, its middle toward
    the viewer and its top at the top of the profile. An edge elsewhere or
    a part of a turn is asked of :func:`sigil.solids.lathe` itself, and
    :func:`model` places what it answers.
    """
    return _object(solids.lathe(profile, segments=segments), position=position, rotation=rotation, scale=scale, key=key,
                   material=material)


@_shaped
def parametric(point: Callable[[float, float], Sequence[float]], *, width_segments: int = 64,
               height_segments: int = 24, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
               scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A surface through ``point(u, v)`` for u and v from 0 to 1, textured edge to edge.

    Its front is the side from which u runs to the right while v runs
    down. Each point faces the way the surface does there, so a surface
    that closes on itself shows no seam.
    """
    step = 1e-4

    def across(u: float, v: float) -> Vector | None:
        """The way the surface faces, or ``None`` where u or v moves along it no distance."""
        right, left = point(u + step, v), point(u - step, v)
        under, above = point(u, v + step), point(u, v - step)
        along = (right[0] - left[0], right[1] - left[1], right[2] - left[2])
        down = (under[0] - above[0], under[1] - above[1], under[2] - above[2])
        facing = _cross(down, along)
        length = math.hypot(*facing)
        if length <= 1e-9 * (math.hypot(*along) ** 2 + math.hypot(*down) ** 2):
            return None
        return (facing[0] / length, facing[1] / length, facing[2] / length)

    columns, rows = width_segments, height_segments
    points, normals = [], []
    for row in range(rows + 1):
        line, facing_line = [], []
        for column in range(columns + 1):
            u, v = column / columns, row / rows
            line.append(_vector(point(u, v), "a point of a surface"))
            # A side drawn together to a point, as a ball's pole is, faces as the surface does just inside it.
            faces = across(u, v) or across(u + (0.5 - u) * 1e-3, v + (0.5 - v) * 1e-3)
            facing_line.append(faces or (0.0, 0.0, 1.0))
        points.append(line)
        normals.append(facing_line)
    return _object(Mesh.grid(points, normals), position=position, rotation=rotation, scale=scale, key=key,
                   material=material)


@_shaped
def polyhedron(points: Sequence[Sequence[float]] | Readable[Any], faces: Sequence[Sequence[int]], *,
               position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None, scale: Amount | Triple = 1.0,
               key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """A solid with flat faces; each face lists its corners anticlockwise seen from outside."""
    return _object(_solid(points, faces), position=position, rotation=rotation, scale=scale, key=key, material=material)


def _solid(points: Sequence[Sequence[float]], faces: Sequence[Sequence[int]]) -> Mesh:
    points = [_vector(point, "a corner") for point in points]
    positions, normals, uvs, indices = [], [], [], []
    for face in faces:
        if len(face) < 3:
            raise ValueError("a face has at least three corners")
        corners = [points[index] for index in face]
        a, b, c = corners[0], corners[1], corners[2]
        normal = _unit(*_cross((b[0] - a[0], b[1] - a[1], b[2] - a[2]), (c[0] - a[0], c[1] - a[1], c[2] - a[2])))
        first = len(positions)
        for turn_, corner in enumerate(corners):
            swept = turn_ / len(corners) * 2.0 * math.pi
            positions.append(corner)
            normals.append(normal)
            uvs.append((0.5 + 0.5 * math.cos(swept), 0.5 - 0.5 * math.sin(swept)))
        for fan in range(1, len(corners) - 1):
            indices += [first, first + fan, first + fan + 1]
    return Mesh.triangles(positions, indices, normals, uvs)


@_shaped
def dodecahedron(radius: Amount, *, position: Triple = (0.0, 0.0, 0.0), rotation: Triple | None = None,
                 scale: Amount | Triple = 1.0, key: Hashable = None, material: Worn = None, **said: Unpack[ThingKeywords]) -> Object:
    """The regular solid of twelve pentagons, its corners ``radius`` from its centre."""
    golden = (1.0 + math.sqrt(5.0)) / 2.0
    small = 1.0 / golden
    signs = (-1.0, 1.0)
    corners = [(x, y, z) for x in signs for y in signs for z in signs]
    corners += [(0.0, y * small, z * golden) for y in signs for z in signs]
    corners += [(x * small, y * golden, 0.0) for x in signs for y in signs]
    corners += [(x * golden, 0.0, z * small) for x in signs for z in signs]
    reach = radius / math.sqrt(3.0)
    corners = [(x * reach, y * reach, z * reach) for x, y, z in corners]
    # Each face looks along one corner of the twenty-sided solid this one
    # is the dual of, and is the five corners furthest that way.
    outward = [(x, 0.0, z * golden) for x in signs for z in signs]
    outward += [(x * golden, y, 0.0) for x in signs for y in signs]
    outward += [(0.0, y * golden, z) for y in signs for z in signs]
    faces = []
    for normal in outward:
        normal = _unit(*normal)
        reaching = sorted(range(len(corners)), key=lambda index: -sum(a * b for a, b in zip(corners[index], normal)))[:5]
        across = _unit(*_cross(normal, (0.0, 0.0, 1.0) if abs(normal[2]) < 0.9 else (1.0, 0.0, 0.0)))
        upward = _cross(normal, across)
        centre = [sum(corners[index][axis] for index in reaching) / 5.0 for axis in range(3)]

        def around(index: int) -> float:
            offset = [corners[index][axis] - centre[axis] for axis in range(3)]
            return math.atan2(sum(a * b for a, b in zip(offset, upward)), sum(a * b for a, b in zip(offset, across)))

        faces.append(sorted(reaching, key=around))
    return _object(_solid(corners, faces), position=position, rotation=rotation, scale=scale, key=key, material=material)
