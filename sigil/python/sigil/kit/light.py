"""The look's light: where the suns of a world stand."""

from __future__ import annotations

import math

from .. import world

__all__ = ["three_point"]


def three_point(bearing: float = math.radians(-35.0), elevation: float = math.radians(38.0), *,
                key: float = 9000.0, fill: float = 3500.0, back: float = 4500.0, color="white",
                shadows: bool = False) -> list[world.Sun]:
    """Three suns for a subject at the origin: a key, a fill across from it and a light from behind.

    ``bearing`` is where the key stands around the subject, zero in front
    of it and positive to the viewer's right; ``elevation`` is how high.
    The fill stands lower on the other side and the back light high
    behind. Each strength is in lux.
    """
    def toward_subject(around: float, raised: float) -> tuple[float, float, float]:
        level = math.cos(raised)
        return (-math.sin(around) * level, -math.sin(raised), -math.cos(around) * level)

    return [
        world.sun(toward_subject(bearing, elevation), color=color, illuminance=key, shadows=shadows),
        world.sun(toward_subject(bearing + math.radians(100.0), elevation * 0.4), color=color, illuminance=fill),
        world.sun(toward_subject(bearing + math.radians(200.0), elevation * 1.3), color=color, illuminance=back),
    ]
