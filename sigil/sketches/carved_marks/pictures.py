"""Pictures of what is worked: from straight before it under a low sun, and cut through and seen from the end."""

import gc
from collections.abc import Callable, Mapping
from functools import cache
from math import cos, radians, sin, tan

import numpy as np

from sigil import Graphics, Image, Path, Session, kit, sketch, use_time
from sigil.elements import Element, box, canvas, image
from sigil.kit import LightPanel
from sigil.signals import computed, each
from sigil.world import camera, directional_light

from .bodies import Worked
from .matters import linear_light

__all__ = ["FILLS", "INK", "MATTER", "RED", "ROOM", "album", "facing", "light_on", "photo", "profile", "seen", "shown", "spread", "sun"]

#: How much of what is to be seen a picture has in it. It is a little under all, so that no rim shows.
FILLS = 0.985

INK, RED, MATTER = kit.PALETTE.foreground, kit.PALETTE.warm, "#a9a294"

#: What there is for metal to mirror when it is looked at from straight before it. A wall that leans 60 degrees from the face mirrors what
#: is 30 degrees behind it, so the panel that goes with the lamp stands there, and is much the brightest.
ROOM = {
    "Eye": LightPanel("-3deg", "2deg", 6, 2.6, 2.2, "#fffdf8", 150),
    "Card": LightPanel("-40deg", "34deg", 6, 3.0, 3.0, "#fff7ea", 460),
    "Lamp": LightPanel("-112deg", "26deg", 6, 7, 6, "#ffedd2", 5200),
    "Side": LightPanel("104deg", "-4deg", 6, 3, 7, "#e6edff", 420),
    "Above": LightPanel("20deg", "80deg", 6, 5, 2, "#ffffff", 1200),
}
WHITE = 8000                                    # candela per square metre, a little over the face of the brightest


def sun(round_: float, high: float, lux: float = 9000, size: float = 0.8):
    """Light on a sheet that faces the viewer: from how far round, clockwise from its top, and how high over its face, in degrees.

    One so high that no wall shades another casts no shadow.
    """
    around, over = radians(round_), radians(high)
    return directional_light((-sin(around) * cos(over), -cos(around) * cos(over), -sin(over)), intensity=lux, color="#fff6ea", shadows=high < 60,
                             angular_size=radians(size))


class Album:
    """Pictures of what stands still, taken one after another by one renderer.

    A scene on the page keeps a renderer, the maps of its shadows and what surrounds it for as long as it is there, so a sheet of a
    hundred that never move shows a hundred images. A scene that has left is held in a circle of references until those are looked for,
    which is done here after each.
    """

    MOST, STEP = (1360, 480), 1 / 60

    def __init__(self) -> None:
        self.making: Callable[[], Element] = box
        self.taken = 0

        @sketch(size=self.MOST, pixel_ratio=2)
        def one():
            time = use_time()
            return box(each(computed(lambda: [round(time() / self.STEP)]), lambda at: self.making()))
        self.session = Session(one)

    def take(self, making: Callable[[], Element], wide: float, high: float) -> Image:
        self.making, self.taken = making, self.taken + 1
        picture = self.session.frame(self.taken * self.STEP).draw("device", pixel_ratio=2).image()
        columns, rows = round(2 * wide), round(2 * high)
        gc.collect()
        pixels = np.frombuffer(picture.rgba8(), np.uint8).reshape(picture.height, picture.width, 4)[:rows, :columns]
        return Image.from_rgba8(columns, rows, pixels.tobytes())


@cache
def album() -> Album:
    return Album()


def photo(things: Worked | Callable[[], object], *, wide: float, tall: float, high: float, round_: float = -66, up: float = 25, lux: float = 9000,
          fill: float = 0.4, eye: dict | None = None, panels: Mapping[str, LightPanel] = {}, white: float = WHITE, said: dict | None = None) -> Image:
    """A picture ``wide`` by ``tall`` of what faces the viewer, ``high`` units of it from the top to the foot, by one lamp.

    ``things`` is what was worked, or a call that makes what is to be seen. ``panels`` are more to mirror, as bright as ``white`` at most, and ``said``
    goes to the scene.
    """
    def made():
        around = kit.studio_surroundings(ROOM | dict(panels), ground="#403d38", wall="#46433e", ceiling="#2b2b2b", white=white, diffuse=fill)
        given = {"environment": around, "background": "#2a2825", "lamps": [sun(round_, up, lux)]} | (said or {})
        view = camera(**eye) if eye else camera((0, 0, 10), orthographic=FILLS * high)
        return kit.studio(things.body() if isinstance(things, Worked) else things(), view, panels=ROOM, width=wide, height=tall, **given)
    return album().take(made, wide, tall)


def shown(picture: Image, **said) -> Element:
    """A photo on the page, at the size it was taken for."""
    return image(picture, width=picture.width / 2, height=picture.height / 2, flex_shrink=0, **said)


def seen(things: Worked | Callable[[], object], *, rotate: str = "0deg", margin_top: float = 0, **taken) -> Element:
    return shown(photo(things, **taken), rotate=rotate, margin_top=margin_top)


def spread(picture: Image) -> float:
    """How far the light in a photo goes from its mean, as a share of the mean: 0 for a blank sheet."""
    light = linear_light(np.frombuffer(picture.rgba8(), np.uint8).reshape(-1, 4)[:, :3] / 255) @ (0.2126, 0.7152, 0.0722)
    return float(light.std() / light.mean())


def facing(picture: Element, wide: float, high: float, at: float | None = None, **said) -> Element:
    """A picture of a sheet with a line across it where it is cut through, ``at`` so many units over its middle."""
    def line(pen: Graphics):
        if at is None:
            return
        y = pen.height * (0.5 - at / high)
        pen.stroke(RED)
        pen.stroke_width(1)
        pen.line(0, y, pen.width, y)
    return box(picture, canvas(line, position="absolute", inset=0), position="relative", flex_shrink=0, **said)


def profile(thing: Worked, wide: float, at: float, *, deep: float = 0.16, thick: float | None = None, over: float = 0.05, laid: str = RED,
            also: Callable[[Graphics, Callable], None] | None = None, middle: float = 0, **said) -> Element:
    """The same line seen from the end, as wide as the picture and drawn to the same scale: the matter, and whatever was laid over it.

    With ``thick`` its back is seen too, and where the tool came to it there is nothing. Without, it goes on down past the picture.
    """
    def draw(pen: Graphics):
        scale = pen.width / wide

        def on(x, z):
            return (np.asarray(x) - middle + wide / 2) * scale, (over - np.asarray(z)) * scale

        across, heights, level = thing.through(at, 1200)
        keep = np.abs(across - middle) <= wide / 2 + 0.01
        across, heights, level = across[keep], heights[keep], level[keep]
        across = np.concatenate([[middle - wide], across, [middle + wide]])
        heights, level = (np.concatenate([part[:1], part, part[-1:]]) for part in (heights, level))
        pen.no_stroke()
        with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
            fill(pen, on, across, heights, level)

    def fill(pen: Graphics, on, across, heights, level):
        if np.max(level - heights) > 1e-4:
            pen.fill(laid)
            pen.polygon([*zip(*on(across, np.maximum(level, heights))), *zip(*(part[::-1] for part in on(across, heights - 0.002)))])
        pen.fill(MATTER)
        back = thick or 2 * deep
        there = heights > -back + 1e-6
        begins = np.flatnonzero(np.diff(np.concatenate([[False], there, [False]]).astype(int)))
        for first, end in zip(begins[::2], begins[1::2]):
            part = across[first:end]
            pen.polygon([*zip(*on(part, heights[first:end])), *zip(*(line[::-1] for line in on(part, np.full_like(part, -back))))])
        if also:
            also(pen, on)
    return canvas(draw, flex_shrink=0, **said)


def light_on(angle: float, up: float, half: float, middle: float = 0) -> Callable[[Graphics, Callable], None]:
    """Lines of light that come over a V from the left, and in red what they miss: its near wall, and the foot of the far one."""
    slope, rise = 1 / tan(radians(angle / 2)), tan(radians(up))
    lit = min(1, 2 * rise / (rise + slope))

    def draw(pen: Graphics, on: Callable):
        def line(*ends):
            (x, to_x), (z, to_z) = on([middle + ends[0], middle + ends[2]], [ends[1], ends[3]])
            pen.line(float(x), float(z), float(to_x), float(to_z))

        pen.stroke_width(1)
        pen.stroke(INK)
        for start in np.arange(-4, 4, 0.5) * half:
            x = (half * slope + start * rise) / (slope + rise) if abs(start) < half else start
            line(x - 1, (start - x + 1) * rise, x, (start - x) * rise)
        pen.stroke(RED)
        pen.stroke_width(3.5)
        line(-half, 0, 0, -half * slope)
        line(0, -half * slope, half * (1 - lit), -half * slope * lit)
    return draw
