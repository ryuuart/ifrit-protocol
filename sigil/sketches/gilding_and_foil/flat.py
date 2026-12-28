"""How a specimen is lit: a flat piece of a sheet, seen square on from far off, so that every part of it has the same light and finishes compare."""

from math import cos, radians, sin

from sigil import Gradient, Graphics
from sigil.signals import computed
from sigil.world import camera, directional_light, environment, lumens, plane, rect_light, scene

STILL = radians(7)                      # how far to the right a specimen is turned


def room(windows=((13, 7, 13, 26),), light: float = 1500, soft: float = 9):
    """Behind the one who looks, which is what a flat sheet mirrors: a dim wall over a dark floor, with soft windows, each so far round and so high, and so wide and tall, in degrees."""
    pen = Graphics(1440, 720)           # four units to a degree, and straight behind at either edge
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 720, [("#cfc6b6", 0), ("#8d8272", 0.36), ("#4c4236", 0.5), ("#2a231c", 0.6), ("#16120e", 1)]))
    pen.rect(0, 0, 1440, 720)
    for round_to, up, wide, high in windows:
        with pen.layer(blur=soft):
            pen.fill("#fff8ea")
            for edge in (0, 1440):
                pen.rect(edge + 4 * (-round_to - wide / 2), 360 - 4 * (up + high / 2), 4 * wide, 4 * high)
    return environment(pen, intensity=light)


def even(color: str, light: float):
    """The same on every side."""
    pen = Graphics(64, 32)
    pen.clear(color)
    return environment(pen, intensity=light)


ROOM, BARE = room(), room(())


def lamp(turned, away: float = 60, wide: float = 14, high: float = 40, light: float = 420, up: float = 6):
    """A lamp with a face, so far round to the right of the one who looks. ``turned`` is an angle or a signal of one."""
    size = {"width": wide, "height": high}

    def stands(at: float):
        return away * sin(at), up, away * cos(at)

    return rect_light(computed(lambda: stands(turned())) if callable(turned) else stands(turned), (0, 0, 0), intensity=lumens(light, away, **size), **size)


def low(light: float = 2900, soft: str = "5deg"):
    """A light so low at the left that it finds the grain and the shoulders."""
    return directional_light((1, -0.72, -0.60), intensity=light, angular_size=soft)


def lit(made, wide: float, high: float, close: float = 1.0, turned=STILL, lamps=None, around=ROOM, over: float = 1.012, exposure: float = 1):
    """A piece of a sheet so many units large, shown so many times as large as that. It is made ``over`` that size, and what is over is not seen."""
    angle = turned if callable(turned) else None
    return scene(
        # A sheet that is turned is seen narrower, so it is a little larger than what is seen of it.
        plane(wide / 100, high / 100, material=made, scale=over, rotation=computed(lambda: (0, angle(), 0)) if angle else (0, turned, 0)),
        *(lamps if lamps is not None else (lamp(radians(24)), low())),
        camera((0, 0, 20), orthographic=high / 100), environment=around, exposure=exposure, tonemap="neutral", width=wide * close, height=high * close)
