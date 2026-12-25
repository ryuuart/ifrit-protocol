"""The camera a scene is seen through."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import ClassVar

from sigil._checked import Vector, _vector
from .values import Read, _numbers, read_fields

__all__ = ["Camera", "camera", "fit_camera"]


def _field(_: str, fov: float) -> float:
    """A field of view as a number of radians that some of a scene is seen in."""
    if not 0.0 < fov < math.pi:
        raise ValueError(f"a camera's fov is more than 0 and less than pi radians, not {fov!r}")
    return float(fov)


@dataclass(frozen=True)
class Camera:
    """Where the scene is seen from."""

    position: Vector = (0.0, 0.0, 5.0)
    #: The point the camera looks at.
    target: Vector = (0.0, 0.0, 0.0)
    up: Vector = (0.0, 1.0, 0.0)
    #: The vertical field of view.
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


def camera(position: Sequence[float] = (0.0, 0.0, 5.0), target: Sequence[float] = (0.0, 0.0, 0.0), *,
           up: Sequence[float] = (0.0, 1.0, 0.0), fov: float = math.radians(45.0), near: float = 0.1,
           far: float = 1000.0, orthographic: float | None = None) -> Camera:
    """A camera at ``position`` looking at ``target``.

    What is nearer than ``near`` is not seen, nor with ``orthographic``
    what is further off than ``far``. With a perspective what lies past
    ``far`` is seen, lit and shaded as the rest is.
    """
    return Camera(position, target, up, fov, near, far, orthographic)


def fit_camera(height: float, *, fov: float = math.radians(35.0),
               target: Sequence[float] = (0.0, 0.0, 0.0), near: float = 0.1, far: float = 1000.0) -> Camera:
    """A camera in front of ``target`` at the distance from which ``height`` units there fill the frame.

    A plane as tall as ``height`` standing at the target is then exactly
    as tall as the frame, so what it wears is seen at the size it was
    drawn until something moves.
    """
    x, y, z = _vector(target, "a camera's target")
    distance = (height / 2.0) / math.tan(_field("fov", fov) / 2.0)
    return Camera((x, y, z + distance), (x, y, z), (0.0, 1.0, 0.0), fov, near, far)
