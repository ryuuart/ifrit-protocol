"""How a subject is shown in a world: bare lights, and a camera that goes round it."""

from __future__ import annotations

import math
from collections.abc import Sequence

from sigil.color import Color
from sigil._angle import read as angle
from sigil._checked import _vector
from sigil.world.lights import DirectionalLight, directional_light
from sigil.world.thing import Amount, Triple
from sigil.world.view import Camera, CameraThing, worked_out

__all__ = ["orbit_camera", "three_point"]


def three_point(azimuth: float | str = "-35deg", elevation: float | str = "38deg", *,
                key: float = 9000.0, fill: float = 3500.0, back: float = 4500.0, color: Color = "white",
                shadows: bool = False) -> list[DirectionalLight]:
    """Three directional lights for a subject at the origin: a key, a fill across from it and a light from behind.

    ``azimuth`` is where the key stands around the subject, zero in front
    of it and positive to the viewer's right; ``elevation`` is how high,
    each a number of radians or CSS's text. The fill stands lower on the
    other side and the back light high behind. Each strength is in lux, and
    a shadow has a soft edge. They light a scene of any size and need no
    ground; :func:`studio` is the whole room.
    """
    azimuth, elevation = angle("azimuth", azimuth), angle("elevation", elevation)

    def toward_subject(around: float, raised: float) -> tuple[float, float, float]:
        level = math.cos(raised)
        return (-math.sin(around) * level, -math.sin(raised), -math.cos(around) * level)

    return [
        directional_light(toward_subject(azimuth, elevation), color=color, intensity=key, shadows=shadows,
                          angular_size="5deg"),
        directional_light(toward_subject(azimuth + math.radians(100.0), elevation * 0.4), color=color, intensity=fill),
        directional_light(toward_subject(azimuth + math.radians(200.0), elevation * 1.3), color=color, intensity=back),
    ]


def orbit_camera(time: Amount, radius: Amount = 6.0, height: Amount = 2.0, *, period: Amount = 24.0,
                 target: Triple = (0.0, 0.0, 0.0), azimuth: Amount | str = 0.0,
                 fov: Amount | str = math.radians(45.0), near: Amount = 0.1, far: Amount = 1000.0) -> CameraThing:
    """A camera that goes round ``target`` once every ``period`` seconds, looking at it all the way.

    It stands ``radius`` units off to the side of the target and
    ``height`` above it. At a time of 0 it is at ``azimuth`` around it,
    zero in front and positive to the viewer's right, as a key light's is,
    and it goes on to the right; a negative ``period`` takes it the other
    way. In the body of a component ``orbit_camera(use_time())`` goes round
    by itself. ``fov``, ``near`` and ``far`` are as :func:`sigil.world.camera`
    takes them.
    """
    return worked_out("orbit_camera", _orbiting, time=time, radius=radius, height=height, period=period, target=target,
                      azimuth=azimuth, fov=fov, near=near, far=far)


def _orbiting(time: float, radius: float, height: float, period: float, target: Sequence[float],
              azimuth: float | str, fov: float | str, near: float, far: float) -> Camera:
    if not (math.isfinite(radius) and radius > 0):
        raise ValueError(f"an orbit's radius is more than 0 units, not {radius!r}")
    if not math.isfinite(period) or period == 0:
        raise ValueError(f"an orbit's period is a number of seconds that is not 0, not {period!r}")
    for name, value in (("time", time), ("height", height)):
        if not math.isfinite(value):
            raise ValueError(f"an orbit's {name} is a finite number, not {value!r}")
    x, y, z = _vector(target, "a camera's target")
    around = angle("azimuth", azimuth) + math.tau * (time / period % 1.0)
    return Camera((x + radius * math.sin(around), y + height, z + radius * math.cos(around)), (x, y, z), fov=fov,
                  near=near, far=far)
