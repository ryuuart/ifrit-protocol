"""What stands round the glass, and glass by itself before a page.

The panels are listed once. The glass mirrors them, and light that leaves a body to a side ends on them, so the two agree.
"""

from functools import cache
from math import radians, tan

import numpy as np

from sigil import use_frame
from sigil.world import Mesh, Object, Scene, World, camera, environment, material, plane, scene

from .seen import Around, Sheet, View, encoded, pixels

ACROSS = 1.2                                    # units of a scene that each body has to itself
BEHIND = -1.0                                   # where a page stands
MARGIN = 1.6                                    # how far a page goes on past each side of the picture, for what looks there through glass
FINE = 300                                      # how finely a page is drawn that is read through glass: so much to each unit of the scene
ROOM_LIGHT = 3.2                                # how many times brighter than white paper a panel is
PANELS = {"Window": (0.165, 0.12, 0.13, 0.36), "Strip": (0.715, 0.14, 0.028, 0.44), "Over": (0.42, 0.05, 0.16, 0.05)}      # across, down, wide, high


@cache
def room() -> np.ndarray:
    """What is all round the table, as light: dark ahead and paler overhead, a dim table below, a window with a cross in it, and a thin strip."""
    high, wide = 512, 1024
    down = np.linspace(-1, 1, high)[:, None, None]
    # As dark ahead, and a little under it, as the ground of the picture is.
    light = np.where(down < 0, 0.001 + 0.035 * np.abs(down) ** 1.5, 0.001 + 0.03 * np.clip(4 * down - 1, 0, 1)) * np.ones((high, wide, 3))
    for name, (x, y, across, down) in PANELS.items():
        left, top, right, foot = round(x * wide), round(y * high), round((x + across) * wide), round((y + down) * high)
        light[top:foot, left:right] = (1, 0.97, 0.92) if name == "Window" else (0.8, 0.88, 1)
        if name == "Window":
            middle, sill = (left + right) // 2, top + round(0.42 * (foot - top))
            light[top:foot, middle - 3:middle + 3] = light[sill - 3:sill + 3, left:right] = 0.02
    return light


def sides_only() -> np.ndarray:
    """Dark ahead, and a lamp to each side that the frame does not show."""
    light = np.full((256, 512, 3), 0.004)
    for left in (0.6, 0.12):
        light[20:236, round(left * 512):round((left + 0.28) * 512)] = 0.95
    return light


# What can be round it: how much light comes from each way, where 1 is white, and how many times brighter than that the most of it is.
ROOMS = {
    "Studio": (room, ROOM_LIGHT),
    "White": (lambda: np.ones((64, 128, 3)), 1),
    "Black": (lambda: np.full((64, 128, 3), 0.004), 1),
    "Sides": (sides_only, 1),
}


def surroundings(name: str = "Studio", scattered: float = 0.5):
    light, times = ROOMS[name]
    return environment(pixels(encoded(light())), intensity=1000 * times, diffuse=scattered)


def around(name: str, page: Sheet, **more) -> Around:
    light, times = ROOMS[name]
    return Around(light() * times, page, **more)


# A program is given a drawing in the drawing's own units, cut at the size of what the program makes, and only a world is stretched
# over the whole of it. So that glass can read all of a page, the page is put on a sheet that fills a world.
FILLED = 10 * tan(radians(45) / 2)              # how high a sheet is that fills what a scene with no camera of its own shows


def whole(page, wide: float, high: float, fine: float = FINE) -> World:
    """All of a page as one picture, so many units wide and high, that a program can read anywhere. ``page`` may be a computed."""
    world = World(round(wide * fine), round(high * fine))
    sheet = Mesh.grid([[(across * FILLED * world.width / world.height / 2, up * FILLED / 2, 0) for across in (-1, 1)] for up in (1, -1)])

    def shown(page):
        world.render(Scene((Object(sheet, material(color_texture=page, unlit=True, double_sided=True)),), ambient_intensity=0, tonemap="none",
                           background="black", samples=1))
    if callable(page):
        use_frame(lambda _: shown(page()))
    else:
        shown(page)
    return world


# Glass seen with no perspective.

def places(count: int) -> list[float]:
    return [ACROSS * (at - (count - 1) / 2) for at in range(count)]


def straight(units: float, wide: float, high: float) -> View:
    """So many units from side to side, in a picture so many pixels wide and high."""
    return View((0, 0, 8), height=units * high / wide, aspect=wide / high)


def sheet_of(view: View, behind: float = BEHIND) -> Sheet:
    """The page behind a picture, which goes on past it on every side."""
    return Sheet((0, 0, behind), view.height * view.aspect + 2 * MARGIN, view.height + 2 * MARGIN)


def before(view: View, *things, page, behind: float = BEHIND, wide: float, room: str = "Studio", background: str = "#0b0b0d", samples: int = 4):
    """A scene that is as wide as it is told, with a page behind what stands there, of the size that ``sheet_of`` says."""
    sheet = sheet_of(view, behind)
    back = plane(sheet.wide, sheet.high, position=sheet.middle, material=material(color_texture=page, unlit=True)) if page is not None else None
    return scene(back, *things, camera(view.eye, view.target, orthographic=view.height), environment=surroundings(room), background=background,
                 tonemap="none", samples=samples, width=wide, height=wide / view.aspect, flex_shrink=0)
