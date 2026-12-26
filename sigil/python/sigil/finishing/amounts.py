"""Amounts as paints: how much of something a finish has, as what the drawing of it is filled with."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin
from typing import TypeAlias

from sigil import color as colors
from sigil import fills
from sigil._native import Gradient
from sigil.color import Color
from sigil.compositor import Shader
from .finish import OWN, Finish

__all__ = ["Bounds", "Over", "along", "covering", "faced", "grey", "leaning", "wedge"]

#: ``(left, top, width, height)`` of what is filled.
Bounds: TypeAlias = tuple[float, float, float, float]


@dataclass(frozen=True)
class Over:
    """A grey that runs from one side of what it fills to the other, and is told where that is."""

    first: float
    last: float
    #: Which sides: 1 for as far as that goes across and down, and 0 for not at all.
    across: int
    down: int

    def over(self, bounds: Bounds) -> Gradient:
        left, top, wide, high = bounds
        return Gradient.linear(left, top, left + self.across * wide, top + self.down * high,
                               [(grey(self.first), 0), (grey(self.last), 1)])


def leaning(bowed: float, across: int, down: int, steepest: float) -> Over:
    """How far a face leans, ``across`` or ``down``, from one side of what it is to the other, half grey being level."""
    share = 0.5 * bowed / steepest
    return Over(0.5 - share, 0.5 + share, across, down)


def wedge(film: tuple[float, float], most: float) -> Over:
    """A film laid thinner at the upper left of what it covers than at the lower right, white being ``most``."""
    return Over(film[0] / most, film[1] / most, 1, 1)


# How far from level a stone is drawn to and fro, in degrees.
_STROKES = 24


def grey(share: float, alpha: float = 1.0) -> str:
    """The grey that stands for a share from 0 to 1 of whatever is drawn, laid as densely as ``alpha`` says."""
    light = 255 * min(max(share, 0), 1)
    return f"rgb({light:.2f} {light:.2f} {light:.2f})" if alpha >= 1 else f"rgb({light:.2f} {light:.2f} {light:.2f} / {alpha:.4f})"


def covering(color: Color) -> float:
    """How much of what is under it a colour covers."""
    return 1.0 if color == OWN else colors.rgba(color)[3]


def _noise(low: float, high: float, **how) -> Shader:
    return fills.turbulence((grey(low), 0.3), (grey(high), 0.7), type="fractalNoise", **how)


# What the face of a film is shaped as, about its middle height.
_SKINS: dict[str, Shader] = {
    "flakes": _noise(0.32, 0.68, base_frequency=0.9, num_octaves=2, seed=5),
    "pull": _noise(0.44, 0.56, base_frequency=(0.09, 0.002), seed=3),
    "creases": fills.turbulence((grey(0.15), 0), (grey(0.95), 0.5), base_frequency=0.03, num_octaves=4, seed=8),
    "strokes": _noise(0.485, 0.515, base_frequency=(0.006, 0.14), angle=f"{-_STROKES}deg", seed=9),
}


def faced(finish: Finish) -> Shader | str | None:
    """What the face of a finish is shaped as. What was pressed with no shape of its own is level."""
    if finish.skin is None:
        return grey(0.5) if finish.pressed else None
    return _SKINS[finish.skin] if isinstance(finish.skin, str) else finish.skin


def along(anisotropy: float) -> str:
    """The way a shine is drawn out, in red and green, and in blue how far: it runs across the strokes of the stone."""
    way = radians(_STROKES + 90)
    return f"rgb({127.5 + 127.5 * cos(way):.1f} {127.5 + 127.5 * sin(way):.1f} {255 * anisotropy:.1f})"
