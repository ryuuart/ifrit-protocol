"""Placement in the plane.

A :class:`Transform` is a 2D affine map held as its six coefficients
``(a, b, c, d, e, f)``, which send a point ``(x, y)`` to
``(a*x + c*y + e, b*x + d*y + f)``. Transforms are values: every method
returns a new one.
"""

from __future__ import annotations

import math
from typing import Iterable

__all__ = ["Transform"]


class Transform:
    __slots__ = ("coefficients",)

    def __init__(self, coefficients: Iterable[float] = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)):
        coefficients = tuple(float(value) for value in coefficients)
        if len(coefficients) != 6:
            raise ValueError(f"a transform has six coefficients, not {len(coefficients)}")
        self.coefficients = coefficients

    @staticmethod
    def _made(coefficients: tuple[float, float, float, float, float, float]) -> "Transform":
        """A transform of six coefficients that are floats already, taken as they are."""
        made = object.__new__(Transform)
        made.coefficients = coefficients
        return made

    @staticmethod
    def translate(x: float, y: float) -> "Transform":
        return Transform._made((1.0, 0.0, 0.0, 1.0, float(x), float(y)))

    @staticmethod
    def scale(x: float, y: float | None = None, origin: tuple[float, float] = (0.0, 0.0)) -> "Transform":
        y = x if y is None else y
        return Transform._about(Transform((x, 0.0, 0.0, y, 0.0, 0.0)), origin)

    @staticmethod
    def rotate(angle: float, origin: tuple[float, float] = (0.0, 0.0)) -> "Transform":
        """A turn by ``angle`` radians, clockwise on a surface whose y runs down."""
        sine, cosine = math.sin(angle), math.cos(angle)
        return Transform._about(Transform((cosine, sine, -sine, cosine, 0.0, 0.0)), origin)

    @staticmethod
    def skew(x: float, y: float = 0.0) -> "Transform":
        """A shear by the angles ``x`` and ``y``, in radians."""
        return Transform((1.0, math.tan(y), math.tan(x), 1.0, 0.0, 0.0))

    @staticmethod
    def _about(transform: "Transform", origin: tuple[float, float]) -> "Transform":
        if origin == (0.0, 0.0):
            return transform
        return Transform.translate(*origin) @ transform @ Transform.translate(-origin[0], -origin[1])

    def __matmul__(self, other: "Transform") -> "Transform":
        """``(first @ second)`` applies ``second`` to a point, then ``first``."""
        a, b, c, d, e, f = self.coefficients
        g, h, i, j, k, l = other.coefficients
        return Transform._made((
            a * g + c * h,
            b * g + d * h,
            a * i + c * j,
            b * i + d * j,
            a * k + c * l + e,
            b * k + d * l + f,
        ))

    def then(self, later: "Transform") -> "Transform":
        """This transform followed by ``later``."""
        return later @ self

    def apply(self, x: float, y: float) -> tuple[float, float]:
        a, b, c, d, e, f = self.coefficients
        return (a * x + c * y + e, b * x + d * y + f)

    def inverse(self) -> "Transform":
        a, b, c, d, e, f = self.coefficients
        determinant = a * d - b * c
        if abs(determinant) < 1e-12:
            raise ValueError("a transform that flattens the plane has no inverse")
        return Transform((
            d / determinant,
            -b / determinant,
            -c / determinant,
            a / determinant,
            (c * f - d * e) / determinant,
            (b * e - a * f) / determinant,
        ))

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Transform) and self.coefficients == other.coefficients

    def __hash__(self) -> int:
        return hash(self.coefficients)

    def __repr__(self) -> str:
        return f"Transform({self.coefficients})"


IDENTITY = Transform()


def coefficients(transform: "Transform | Iterable[float] | None") -> tuple[float, ...] | None:
    """What the native layer takes for a transform: six numbers, or ``None``."""
    if transform is None:
        return None
    if isinstance(transform, Transform):
        return transform.coefficients
    return Transform(transform).coefficients
