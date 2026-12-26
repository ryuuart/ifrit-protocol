"""The map: the blocks round the hero from above, or the whole country with its rivers."""

from math import cos, degrees, radians, sin, tau

import numpy as np

from sigil.elements import box, image
from sigil.signals import computed

from .amounts import colour, eased
from .country import CHUNK, COUNTRY
from .display import FOE_BAR, MAP, MARKER, PLACE, ZOOM, entering
from .land import EYE, HERO, TROLL
from .pixels import GLASS, INK, SLATE, Plate, centred


def seen_from_above(land):
    """The blocks as the map has them, lit from the north-west, west to east and north to south."""
    layers = (land.solid | land.wet)[:, ::-1]
    top = layers.shape[1] - 1 - layers.argmax(1)
    columns, rows = np.indices(top.shape)
    shade = np.clip(1 + 0.10 * (top - np.roll(top, 1, 0)) + 0.10 * (top - np.roll(top, 1, 1)), 0.5, 1.5)
    return np.clip(land.color[columns, top, rows] * shade[..., None], 0, 1)


def whole_country(country):
    """The country a pixel to half a chunk or less: its relief, and every stream that drains two dozen chunks or more."""
    down, right = np.gradient(country.height)
    height = country.height / country.height.max()
    low, high, snow = colour("#3f7a34"), colour("#8a7757"), colour("#e2eaff")
    color = low + (high - low) * eased(height * 2.6)[..., None]
    color = np.clip((color + (snow - color) * eased(height * 4 - 1.9)[..., None]) * np.clip(1 - 0.028 * (down + right), 0.35, 1.5)[..., None], 0, 1)
    rows = np.arange(MAP) * COUNTRY // MAP
    picture = color[rows][:, rows]
    # A stream is drawn from chunk to chunk along the way the water takes.
    for chunk, gathered in enumerate(country.drained.ravel().tolist()):
        if gathered >= 24:
            start, end = (np.array(divmod(place, COUNTRY)) for place in (chunk, int(country.to.ravel()[chunk])))
            for share in np.linspace(0, 1, 5):
                y, x = ((start + (end - start) * share + 0.5) * MAP / COUNTRY).astype(int)
                picture[min(y, MAP - 1), min(x, MAP - 1)] = colour("#3f8fd8" if gathered < 400 else "#7cc4ff")
    return picture


def rose(east, north):
    """An eight-pointed compass rose, for pixels so far from its middle: its colour there, and how much of it is laid on.

    The four winds are long and the four between them short, and each point is cut in two, one half light and one dark.
    """
    away, turn = np.hypot(east, north), np.arctan2(east, north)
    color, laid = np.zeros((*away.shape, 3)), np.zeros(away.shape)
    for start, long in (tau / 8, 15), (0, 25):
        aside = away * np.sin((turn - start + tau / 8) % (tau / 4) - tau / 8)  # how far from the middle line of the nearest point
        # A point is a kite: it widens for a short way, and then runs out to nothing.
        inside = np.abs(aside) < np.minimum(away * 0.7, (long - away) * 0.24)
        color[inside], laid[inside] = np.where(aside[inside, None] < 0, colour("#f6eed8"), colour("#4a3f2c")), 0.8
    return color, laid[..., None]


def minimap(country, land, arrived, surveying, turned):
    """The map in its frame: the blocks round the hero as far as they have come, turned as he is, or the whole country."""
    near, whole = seen_from_above(land), whole_country(country)
    row, column = (int((place + 0.5) * MAP / COUNTRY) for place in (country.origin[0] + HERO[1] / CHUNK, country.origin[1] + HERO[0] / CHUNK))
    # Until a chunk has come the map has only the country's own colours for it, large and dim.
    wide, deep, _ = near.shape
    rough = near.reshape(wide // 4, 4, deep // 4, 4, 3).mean((1, 3)).repeat(4, 0).repeat(4, 1) * 0.5
    x, z = (((np.arange(size) // CHUNK + 0.5) * CHUNK + first) for size, first in ((wide, land.west), (deep, land.north)))
    ring = np.hypot(x[:, None] - EYE[0], z[None] - EYE[2])  # how far the chunk of each block is
    down, right = np.indices((MAP, MAP)) + 0.5 - MAP / 2
    # The way he looks is up. The map is turned by half a degree at a time, so that it does not swim under him.
    heading = computed(lambda: 0.0 if surveying() else radians(round(2 * degrees(turned())) / 2))

    def on_map(east, south):
        """Where a way from the hero, in pixels east and south, goes on the map as it is turned."""
        turn = heading()
        return east * cos(turn) + south * sin(turn), south * cos(turn) - east * sin(turn)

    def ground():
        plate, turn = Plate(MAP, MAP), heading()
        plate.pixels[..., 3] = 1
        if surveying():
            plate.pixels[..., :3] = whole
            return plate.frame(column - 4, row - 4, 9, 9, "#ffffff").image()
        east, south = right * cos(turn) - down * sin(turn), right * sin(turn) + down * cos(turn)
        block = (np.floor(HERO[0] + east / ZOOM).astype(int) - land.west, np.floor(HERO[1] + south / ZOOM).astype(int) - land.north)
        plate.pixels[..., :3] = np.where((ring[block] <= arrived())[..., None], near[block], rough[block])
        return plate.lay(slice(None), slice(None), *rose(east, -south)).image()

    frame = Plate(MAP + 6, MAP + 25).rect(0, 0, MAP + 6, 21, GLASS, 0.85)
    frame.frame(0, 0, MAP + 6, 21, notch=0).frame(1, 1, MAP + 4, 19, notch=0)
    frame.frame(0, 20, MAP + 6, MAP + 5, notch=0).frame(1, 21, MAP + 4, MAP + 3, notch=0).frame(2, 22, MAP + 2, MAP + 1, "#000000", 0.7, notch=0)
    for x_line in (19, 37, MAP - 32, MAP - 14):
        frame.rect(x_line, 1, 2, 19, SLATE)
    frame.rect(7, 10, 8, 2, SLATE).rect(25, 10, 8, 2, SLATE).rect(28, 7, 2, 8, SLATE)
    frame.write("N", MAP - 25, 7, "#7fb0b4")
    for step in range(4):
        frame.rect(MAP - 8 + step, 8 + step, 2, 2, "#7fb0b4").rect(MAP - 2 - step, 8 + step, 2, 2, "#7fb0b4")

    def pointer():
        """The hero as an arrowhead, black in a white line, what is near him, and the four winds round the rim."""
        plate = Plate(MAP, MAP)
        for wind, east, south in (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0)):
            x_wind, y_wind = (round(MAP / 2 + (MAP / 2 - 9) * way) for way in on_map(east, south))
            plate.write(wind, x_wind - 2, y_wind - 4, "#ff4a40" if wind == "N" else INK, edged=True)
        if surveying():
            return plate.image()
        rows, aside = np.indices((17, 17)) - 8.0
        ahead, aside = -rows, abs(aside)
        shape = (ahead < 6.5 - 0.1 * aside) & (aside * 1.7 < 6.5 - ahead) & (ahead > -5 + 0.8 * (3 - aside))
        edge = shape & ~(np.roll(shape, 1, 0) & np.roll(shape, -1, 0) & np.roll(shape, 1, 1) & np.roll(shape, -1, 1))
        plate.mark(shape, MAP // 2 - 8, MAP // 2 - 8, "#0b0d10").mark(edge, MAP // 2 - 8, MAP // 2 - 8, "#ffffff")
        for place, color in ((TROLL, FOE_BAR), (CACHE, "#ebc200")):
            x_pin, y_pin = (round(MAP / 2 + ZOOM * way) for way in on_map(place[0] - HERO[0], place[1] - HERO[1]))
            plate.rect(x_pin - 3, y_pin - 2, 6, 4, "#000000").rect(x_pin - 2, y_pin - 3, 4, 6, "#000000").rect(x_pin - 2, y_pin - 2, 4, 4, color)
        return plate.image()

    held = [box(*(image(computed(one), width=MAP, height=MAP, position="absolute", left=0, top=0) for one in (ground, pointer)),
                position="absolute", left=3, top=22, width=MAP, height=MAP), frame.element(0, 0)]
    held += [centred(PLACE, 88, 7), centred(f"{MARKER[0]}, {MARKER[1]}", MAP / 2 + 3, MAP + 28)]
    return box(*held, position="absolute", right=25, top=8, width=MAP + 6, height=MAP + 40, **entering(0, "0 0"))


CACHE = (16.5, -45)  # where the map marks something worth the walk
