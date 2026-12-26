"""What stands round the glass, and glass by itself before a page.

The panels are listed once. The glass mirrors them, and light that leaves a body to a side ends on them, so the two agree.
"""

from collections.abc import Callable
from functools import cache

import numpy as np

from sigil.world import camera, environment, material, plane, scene

from .seen import Around, View, encoded, pixels

ACROSS = 1.2                                    # units of a scene that each body has to itself
BEHIND = -1.0                                   # where a page stands
ROOM_LIGHT = 3.2                                # how many times brighter than white paper a panel is
PANELS = {"Window": (0.165, 0.12, 0.13, 0.36), "Strip": (0.715, 0.14, 0.028, 0.44), "Over": (0.42, 0.05, 0.16, 0.05)}      # across, down, wide, high


@cache
def room() -> np.ndarray:
    """What is all round the table, as light: a dark room above and a dim table below, a window with a cross in it, and a thin strip."""
    high, wide = 512, 1024
    down = np.linspace(-1, 1, high)[:, None, None]
    light = np.where(down < 0, 0.012 + 0.05 * (1 + down) ** 3, 0.03 - 0.022 * down) * np.ones((high, wide, 3))
    for name, (x, y, across, down) in PANELS.items():
        left, top, right, foot = round(x * wide), round(y * high), round((x + across) * wide), round((y + down) * high)
        light[top:foot, left:right] = (1, 0.97, 0.92) if name == "Window" else (0.8, 0.88, 1)
        if name == "Window":
            middle, sill = (left + right) // 2, top + round(0.42 * (foot - top))
            light[top:foot, middle - 3:middle + 3] = light[sill - 3:sill + 3, left:right] = 0.02
    return light


def surroundings(rotation=0, scattered: float = 0.5):
    return environment(pixels(encoded(room())), intensity=1000 * ROOM_LIGHT, diffuse=scattered, rotation=rotation)


def around(page: float, table: float | None = None, wood=(0.3, 0.29, 0.27)) -> Around:
    return Around(room() * ROOM_LIGHT, page, table, wood)


# What can be round it. A field is one word: what the frame has behind the glass, and what is to the sides of it.

def lit(sides: float, windows: bool = False) -> np.ndarray:
    return room() * ROOM_LIGHT if windows else np.full((64, 128, 3), float(sides))


ROOMS: dict[str, Callable[[float], Around]] = {
    "Studio": lambda page: around(page),
    "White": lambda page: Around(lit(1), page),
    "Black": lambda page: Around(lit(0.004), page),
    "Sides": lambda page: Around(sides_only(), page),
}
SURROUNDINGS = {
    "Studio": surroundings,
    "White": lambda: environment(pixels(encoded(lit(1))), intensity=1000),
    "Black": lambda: environment(pixels(encoded(lit(0.004))), intensity=1000),
    "Sides": lambda: environment(pixels(encoded(sides_only())), intensity=1000),
}


def sides_only() -> np.ndarray:
    """Dark ahead, and a lamp to each side that the frame does not show."""
    light = np.full((256, 512, 3), 0.004)
    for left in (0.6, 0.12):
        light[20:236, round(left * 512):round((left + 0.28) * 512)] = 0.95
    return light


# Glass seen with no perspective.

def places(count: int) -> list[float]:
    return [ACROSS * (at - (count - 1) / 2) for at in range(count)]


def straight(units: float, wide: float, high: float) -> View:
    """So many units from side to side, in a picture so many pixels wide and high. Both are whole, so that no edge of a page shows."""
    return View((0, 0, 8), height=units * high / wide, aspect=wide / high)


def before(view: View, *things, page, behind: float = BEHIND, wide: float, room: str = "Studio", background: str = "#0b0b0d", samples: int = 4):
    """A scene that is as wide as it is told, with a page that fills it behind what stands there."""
    down, across = view.height, view.height * view.aspect
    back = plane(across, down, position=(0, 0, behind), material=material(color_texture=page, unlit=True)) if page is not None else None
    return scene(back, *things, camera(view.eye, view.target, orthographic=down), environment=SURROUNDINGS[room](), background=background,
                 samples=samples, width=wide, height=wide / view.aspect, flex_shrink=0)
