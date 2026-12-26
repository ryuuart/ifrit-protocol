"""The map: the blocks round the hero from above, or the whole country with its rivers."""

from math import cos, floor, sin

import numpy as np

from sigil.elements import box, image
from sigil.signals import computed

from .amounts import colour, eased
from .country import CHUNK, COUNTRY
from .display import FOE_BAR, MAP, MARKER, PLACE, ZOOM, entering
from .land import EYE, HERO, TROLL
from .pixels import GLASS, INK, SLATE, Plate, centred, written


def seen_from_above(land, middle):
    """The blocks round the hero as the map has them, lit from the north-west, and the first of them each way."""
    layers = (land.solid | land.wet)[:, ::-1]
    top = layers.shape[1] - 1 - layers.argmax(1)
    columns, rows = np.indices(top.shape)
    shade = np.clip(1 + 0.10 * (top - np.roll(top, 1, 0)) + 0.10 * (top - np.roll(top, 1, 1)), 0.5, 1.5)
    picture = np.clip(land.color[columns, top, rows] * shade[..., None], 0, 1)
    across = MAP // ZOOM
    x, z = floor(middle[0]) - land.west - across // 2, floor(middle[1]) - land.north - across // 2
    return np.swapaxes(picture[x:x + across, z:z + across], 0, 1).repeat(ZOOM, 0).repeat(ZOOM, 1), (x, z)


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


def minimap(country, land, arrived, surveying, turned):
    """The map in its frame: the blocks round the hero as far as they have come, or the whole country."""
    near, (west, north) = seen_from_above(land, HERO)
    whole = whole_country(country)
    row, column = (int((place + 0.5) * MAP / COUNTRY) for place in (country.origin[0] + HERO[1] / CHUNK, country.origin[1] + HERO[0] / CHUNK))
    # Until a chunk has come the map has only the country's own colours for it, large and dim.
    rough = near.reshape(MAP // 8, 8, MAP // 8, 8, 3).mean((1, 3)).repeat(8, 0).repeat(8, 1) * 0.5
    x, z = (((np.arange(MAP) // ZOOM + first) // CHUNK + 0.5) * CHUNK for first in (west, north))
    ring = np.hypot(x[None] + land.west - EYE[0], z[:, None] + land.north - EYE[2])  # how far the chunk of each pixel is

    def ground():
        plate = Plate(MAP, MAP)
        plate.pixels[..., 3] = 1
        if surveying():
            plate.pixels[..., :3] = whole
            return plate.frame(column - 4, row - 4, 9, 9, "#ffffff").image()
        plate.pixels[..., :3] = np.where((ring <= arrived())[..., None], near, rough)
        return plate.image()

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
        """The hero as an arrowhead turned the way he looks, black in a white line, or his place in the country."""
        plate = Plate(MAP, MAP)
        if surveying():
            return plate.image()
        rows, columns = np.indices((17, 17)) - 8.0
        ahead = columns * sin(turned()) - rows * cos(turned())
        aside = abs(columns * cos(turned()) + rows * sin(turned()))
        shape = (ahead < 6.5 - 0.1 * aside) & (aside * 1.7 < 6.5 - ahead) & (ahead > -5 + 0.8 * (3 - aside))
        edge = shape & ~(np.roll(shape, 1, 0) & np.roll(shape, -1, 0) & np.roll(shape, 1, 1) & np.roll(shape, -1, 1))
        plate.mark(shape, MAP // 2 - 8, MAP // 2 - 8, "#0b0d10").mark(edge, MAP // 2 - 8, MAP // 2 - 8, "#ffffff")
        for place, color in ((TROLL, FOE_BAR), (CACHE, "#ebc200")):
            x_pin, y_pin = (round(MAP / 2 + ZOOM * (place[axis] - HERO[axis])) for axis in (0, 1))
            plate.rect(x_pin - 3, y_pin - 2, 6, 4, "#000000").rect(x_pin - 2, y_pin - 3, 4, 6, "#000000").rect(x_pin - 2, y_pin - 2, 4, 4, color)
        return plate.image()

    held = [box(*(image(computed(one), width=MAP, height=MAP, position="absolute", left=0, top=0) for one in (ground, pointer)),
                position="absolute", left=3, top=22, width=MAP, height=MAP), frame.element(0, 0)]
    held += [centred(PLACE, 88, 7), centred("N", MAP / 2 + 4, 26, "#ff4a40"), centred("S", MAP / 2 + 4, MAP + 11),
             written("W", 7, MAP // 2 + 18), written("E", MAP - 4, MAP // 2 + 18)]
    held.append(centred(f"{MARKER[0]}, {MARKER[1]}", MAP / 2 + 3, MAP + 28, INK))
    return box(*held, position="absolute", right=25, top=8, width=MAP + 6, height=MAP + 40, **entering(0, "0 0"))


CACHE = (16.5, -45)  # where the map marks something worth the walk
