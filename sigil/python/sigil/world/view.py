"""The camera a scene is seen through."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar

from sigil import _angle as angles
from sigil._checked import Vector, _vector
from sigil.elements import following
from sigil.signals import computed
from sigil.signals import owner as owners
from .thing import Amount, Angle, Numbers, SceneThing, Size, Triple, is_following, made, words
from .values import Read, _numbers, read_fields

__all__ = ["Camera", "CameraThing", "camera", "fit_camera", "worked_out"]


def _field(name: str, angle: float | str) -> float:
    """A field of view that some of a scene is seen in."""
    fov = angles.read(name, angle)
    if not 0.0 < fov < math.pi:
        raise ValueError(f"a camera's {name} is more than 0 and less than 180deg, not {angle!r}")
    return fov


@dataclass(frozen=True)
class Camera:
    """Where the scene is seen from."""

    position: Vector = (0.0, 0.0, 5.0)
    #: The point the camera looks at.
    target: Vector = (0.0, 0.0, 0.0)
    up: Vector = (0.0, 1.0, 0.0)
    #: How far apart the bottom and the top of the frame are seen, as an angle.
    fov: float = math.radians(45.0)
    near: float = 0.1
    far: float = 1000.0
    #: With a height the camera has no perspective and shows that many
    #: units from the bottom of the frame to the top.
    orthographic: float | None = None

    _reads: ClassVar[Mapping[str, Read]] = {
        "position": lambda _, point: _vector(point, "a camera's position"),
        "target": lambda _, point: _vector(point, "a camera's target"),
        "up": lambda _, way: _vector(way, "a camera's up"),
        "fov": _field, "near": lambda _, depth: float(depth), "far": lambda _, depth: float(depth),
        "orthographic": lambda _, height: None if height is None else float(height),
    }

    def __post_init__(self) -> None:
        read_fields(self)
        near, far = self.near, self.far
        if not (math.isfinite(far) and far > 0.0):
            raise ValueError(f"a camera's far is a finite number of more than 0, not {far!r}")
        if not (math.isfinite(near) and (near > 0.0 or self.orthographic is not None)):
            raise ValueError(f"a camera's near is a finite number of more than 0, not {near!r}")
        if near >= far:
            raise ValueError(f"a camera's near is less than its far, and {near!r} is not less than {far!r}")

    def _lower(self) -> dict:
        return {"position": self.position, "target": self.target, "up": self.up, "fov": self.fov,
                "near": self.near, "far": self.far, "orthographic": self.orthographic}

    def describe(self) -> str:
        lens = (f"showing {self.orthographic:g} units with no perspective" if self.orthographic is not None
                else f"fov {math.degrees(self.fov):.6g}deg")
        return f"camera at {_numbers(self.position)} toward {_numbers(self.target)} {lens}"


class CameraThing(SceneThing, Camera):
    """A Camera made in the body of a component, whose words are assigned to."""

    _value, _reads, _unsaid = Camera, Camera._reads, words(Camera)
    _triples = frozenset({"position", "target", "up"})
    # A camera that shows its scene without perspective may see from behind itself on.
    _together = frozenset({"near", "far", "orthographic"})
    _called = "camera"

    if TYPE_CHECKING:
        position: Numbers
        target: Numbers
        up: Numbers
        fov: Angle
        near: Size
        far: Size
        orthographic: Size


def worked_out(called: str, function: Callable[..., Camera], **given: Any) -> CameraThing:
    """The camera that ``function`` answers for what is ``given``: worked out anew, in a body, as what is followed changes."""
    if owners._place is not owners.BODY or not is_following((*given.values(),)):
        return made(called, function, lambda **given: CameraThing(**vars(function(**given))), **given)
    seen = computed(lambda: function(**{name: following.bound(value, {each: each() for each in following.sources(value)})
                                        for name, value in given.items()}))

    def follow(name: str) -> Any:
        return computed(lambda: getattr(seen(), name))

    return CameraThing(**{name: follow(name) for name in words(Camera)})


def camera(position: Triple = (0.0, 0.0, 5.0), target: Triple = (0.0, 0.0, 0.0), *,
           up: Triple = (0.0, 1.0, 0.0), fov: Amount | str = math.radians(45.0), near: Amount = 0.1,
           far: Amount = 1000.0, orthographic: Amount | None = None) -> CameraThing:
    """A camera at ``position`` looking at ``target``.

    ``fov`` is the angle between the bottom of the frame and its top, in
    radians or as text such as ``"40deg"``.
    What is nearer than ``near`` is not seen, nor with ``orthographic``
    what is further off than ``far``. With a perspective what lies past
    ``far`` is seen, lit and shaded as the rest is.
    """
    return made("camera", Camera, CameraThing, position=position, target=target, up=up, fov=fov, near=near, far=far,
                orthographic=orthographic)


def fit_camera(height: Amount, *, fov: Amount | str = math.radians(35.0),
               target: Triple = (0.0, 0.0, 0.0), near: Amount = 0.1, far: Amount = 1000.0) -> CameraThing:
    """A camera in front of ``target`` at the distance from which ``height`` units there fill the frame.

    A plane as tall as ``height`` standing at the target is then exactly
    as tall as the frame, so what it wears is seen at the size it was
    drawn until something moves.
    """
    return worked_out("fit_camera", _fitted, height=height, fov=fov, target=target, near=near, far=far)


def _fitted(height: float, fov: float | str, target: Vector, near: float, far: float) -> Camera:
    x, y, z = _vector(target, "a camera's target")
    fov = _field("fov", fov)
    distance = (height / 2.0) / math.tan(fov / 2.0)
    return Camera((x, y, z + distance), (x, y, z), (0.0, 1.0, 0.0), fov, near, far)
