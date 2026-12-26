"""How a subject is shown in a world: a room with a ground and soft light, bare lights, and a camera that goes round it."""

from __future__ import annotations

import math
from collections.abc import Sequence
from functools import lru_cache
from typing import TYPE_CHECKING, Any

from sigil.color import Color
from sigil.draw import Graphics
from sigil._native import Gradient
from sigil._angle import read as angle
from sigil._checked import _vector
from sigil.world.lights import DirectionalLight, directional_light, lumens, rect_light, spot_light
from sigil.world.materials import material
from sigil.world.objects import plane
from sigil.world.scenes import scene
from sigil.world.surroundings import Environment, environment
from sigil.world.thing import Amount, Triple
from sigil.world.view import Camera, CameraThing, worked_out
from .look import PALETTE

if TYPE_CHECKING:
    from sigil.world.element import SceneElement

__all__ = ["orbit_camera", "studio", "three_point"]


def studio(*things: Any, reach: float = 2.0, floor: float | None = None, ground: Color = PALETTE.cell,
           **stated: Any) -> SceneElement:
    """A scene in the look's light: a soft key from over the viewer's left shoulder, a window behind, and a pale room round it.

    ``reach`` is how far the subject comes from the middle of the scene, in
    units, and the lamps stand off by it, so a subject of any size is lit
    alike. ``floor`` is the height of a ground for it to stand on and throw
    its shadow on, in the colour ``ground``; left out there is none, for a
    scene that brings its own or whose subject hangs free. What else is
    stated is what :func:`sigil.world.scene` takes, a camera among it::

        kit.studio(sphere(0.8, material=clay), camera((0, 3, 6), fov="28deg"), reach=1.5, floor=-0.8)

    A face turned to the viewer is lit and shows the colour it was given.
    The lamps have a size, so shadows are soft and near a body they are
    sharp. What a smooth surface mirrors is the room and its two windows.
    """
    if not (math.isfinite(reach) and reach > 0):
        raise ValueError(f"a subject reaches more than 0 units from the middle of a studio, not {reach!r}")
    away, window = 11.0 * reach / 2, 6.0 * reach / 2
    around = (-0.4 * away, 0.72 * away, 0.74 * away)
    return scene(
        *things,
        # At the usual distance from its own shadow a round body is speckled by a lamp as large as this one, and with every
        # step farther the shadow draws in from where it should fall: this is the least at which there are no specks.
        spot_light(around, radius=0.1 * away, intensity=lumens(3900, away), inner_cone_angle=0.7, outer_cone_angle=1.25,
                   shadows=True, shadow_normal_bias=2),
        rect_light((0.7 * window, window, -0.8 * window), width=0.8 * window, height=0.35 * window,
                   intensity=lumens(500, 1.46 * window, width=0.8 * window, height=0.35 * window)),
        plane(20 * reach, 20 * reach, position=(0, floor, 0), rotation=(-math.pi / 2, 0, 0),
              material=material(ground, roughness=1, specular=0)) if floor is not None else None,
        **{"environment": _room(), "tonemap": "neutral", **stated},
    )


@lru_cache(maxsize=1)
def _room() -> Environment:
    """What is round a subject: a room pale above and dim below, with two windows for a smooth surface to mirror."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#efeee9", 0), ("#98948a", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill("white")
    pen.rect(140, 70, 150, 160)
    pen.rect(620, 60, 240, 90)
    return environment(pen, intensity=560)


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
