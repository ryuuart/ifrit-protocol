"""The look's light: where the suns of a world stand."""

from __future__ import annotations

import math

from sigil import world
from sigil.color import Color
from sigil.elements.transform import angle

__all__ = ["three_point"]


def three_point(azimuth: float | str = "-35deg", elevation: float | str = "38deg", *,
                key: float = 9000.0, fill: float = 3500.0, back: float = 4500.0, color: Color = "white",
                shadows: bool = False) -> list[world.Sun]:
    """Three suns for a subject at the origin: a key, a fill across from it and a light from behind.

    ``azimuth`` is where the key stands around the subject, zero in front
    of it and positive to the viewer's right; ``elevation`` is how high,
    each a number of radians or CSS's text. The fill stands lower on the other side and the back light high
    behind. Each strength is in lux.
    """
    azimuth, elevation = angle("azimuth", azimuth), angle("elevation", elevation)

    def toward_subject(around: float, raised: float) -> tuple[float, float, float]:
        level = math.cos(raised)
        return (-math.sin(around) * level, -math.sin(raised), -math.cos(around) * level)

    return [
        world.sun(toward_subject(azimuth, elevation), color=color, illuminance=key, shadows=shadows),
        world.sun(toward_subject(azimuth + math.radians(100.0), elevation * 0.4), color=color, illuminance=fill),
        world.sun(toward_subject(azimuth + math.radians(200.0), elevation * 1.3), color=color, illuminance=back),
    ]
