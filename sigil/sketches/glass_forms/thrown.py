"""The light that a body of glass throws on a table, counted from rays that fall through it."""

from math import ceil, radians
from typing import NamedTuple

import numpy as np

from .light import Cell, follow, moved

LAMP = 1.4                                      # degrees that the sun of the table takes up in its sky
BLUER = {"red": -0.45, "green": 0.12, "blue": 1.0}          # how each is bent, counted from yellow


class Thrown(NamedTuple):
    """Light on a square of the table with the body in its middle, as many times as bright as where none is thrown."""

    light: np.ndarray
    wide: float
    barred: np.ndarray                          # how much of the sun does not come to each place straight, and how much green comes to it bent
    came: np.ndarray

    def gathered(self, radius: float) -> float:
        """The part of all the light a body takes that comes down again within one small round, laid where that is the most."""
        dots = len(self.light)
        reach = radius / self.wide * dots
        steps = np.arange(-ceil(reach), ceil(reach) + 1)
        spots = sum(np.roll(self.came, (down, across), (0, 1)) for down in steps for across in steps if down ** 2 + across ** 2 <= reach ** 2)
        return float(spots.max() / self.barred.sum())


def blurred(values, sigma: float):
    """Each row and each column mixed with those beside it."""
    reach = max(1, int(3 * sigma))
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    weights /= weights.sum()
    for axis in (0, 1):
        values = sum(weight * np.roll(values, step, axis) for step, weight in zip(range(-reach, reach + 1), weights))
    return values


def thrown(cells: list[Cell], sun, reach: float, *, wide: float = 3.2, dots: int = 512, rays: int = 700, soft: float = 1.3,
           height: float = 0, size: float = LAMP) -> Thrown:
    """What comes to the table through a body and past it, from a sun whose light goes one way.

    A place is in the shade as far as the way from it to the sun is barred by the body. ``rays`` times as many rays are let fall
    all over the body, ``reach`` from its middle at ``height``, and where those that met it come down there is light: as much as
    they have kept, over the room they have there. The sun is a disc of so many degrees, ``size``, and each ray comes from a place on it,
    so that where a body gathers them is as large as the sun's picture there and no smaller, however finely it is counted.
    """
    sun = np.asarray(sun, float) / np.linalg.norm(sun)
    across = np.cross(sun, (0, 1, 0))
    across /= np.linalg.norm(across)
    up = np.cross(across, sun)
    count = np.arange(rays * rays)              # runs of numbers that are nowhere crowded: two for the place, two for where on the sun
    place = 2 * reach * (np.stack([0.7548777 * count, 0.5698403 * count], 1) % 1) - reach
    start = place[:, :1] * across + place[:, 1:] * up + (0, height, 0) - 6 * sun
    lean, round_ = radians(size) / 2 * np.sqrt((0.8191725 * count) % 1), 2 * np.pi * ((0.6710436 * count) % 1)
    ways = sun + (lean * np.cos(round_))[:, None] * across + (lean * np.sin(round_))[:, None] * up
    start = start + 6 * (sun - ways)
    each = (2 * reach / rays) ** 2 / -sun[1] / (wide / dots) ** 2       # how much of a square of the drawing a ray lights
    light = np.ones((dots, dots, 3))

    def counted(points, weights=None):
        edges = [[-wide / 2, wide / 2]] * 2
        return np.histogram2d(points[:, 2], points[:, 0], bins=dots, range=edges, weights=weights)[0] * each

    ends = (np.arange(dots) + 0.5) * wide / dots - wide / 2
    table = np.stack(np.meshgrid(ends, [0.0], ends, indexing="ij"), -1).reshape(-1, 3)[:, [2, 1, 0]]
    shade, came = np.zeros((dots, dots)), {}
    for turn in np.arange(7):
        lean = 0 if not turn else radians(size) * 0.38
        way = sun + lean * (np.cos(turn * np.pi / 3) * across + np.sin(turn * np.pi / 3) * up)
        barred = follow(table - 6 * way, np.tile(way, (len(table), 1)), cells, most=1).met
        shade += barred.reshape(dots, dots) / 7
    light -= shade[..., None]

    for channel, bluer in enumerate(BLUER.values()):
        found = follow(start, ways, cells, bluer)
        met = found.met
        lands = met & ~found.ended & (found.way[:, 1] < -0.02) & (found.at[:, 1] > -1e-3)
        down = found.at[lands] + found.way[lands] * (-found.at[lands, 1:2] / found.way[lands, 1:2])
        came[channel] = counted(down, found.kept[lands, channel])
        light[..., channel] += came[channel]
    return Thrown(np.maximum(blurred(light, soft), 0), wide, shade, came[1])


def hue(length) -> np.ndarray:
    """The colour of light of one wave length in nanometres, as red, green and blue that may be under 0."""
    def lobe(middle, low, high):
        return np.exp(-0.5 * ((length - middle) * np.where(length < middle, low, high)) ** 2)
    x = 0.362 * lobe(442, 0.0624, 0.0374) + 1.056 * lobe(599.8, 0.0264, 0.0323) - 0.065 * lobe(501.1, 0.049, 0.0382)
    y = 0.821 * lobe(568.8, 0.0213, 0.0247) + 0.286 * lobe(530.9, 0.0613, 0.0322)
    z = 1.217 * lobe(437, 0.0845, 0.0278) + 0.681 * lobe(459, 0.0385, 0.0725)
    return np.stack([x, y, z], -1) @ np.array([[3.2406, -0.9689, 0.0557], [-1.5372, 1.8758, -0.2040], [-0.4986, 0.0415, 1.0570]])


def bluer(length):
    """How much more than yellow light of a wave length is bent, where 1 is from the red line of hydrogen to its blue one."""
    return ((1000 / length) ** 2 - 1.7004 * 1.7034) / ((1000 / 486.1) ** 2 - (1000 / 656.3) ** 2)


LENGTHS = np.linspace(430, 690, 160)            # nanometres
HUES = np.maximum(hue(LENGTHS), 0)
HUES /= HUES.mean(0)                            # so that all of them together are white


class Fan(NamedTuple):
    """A sheet of white light that a prism opens: what it leaves on the table on its way, and on a card at its end."""

    table: np.ndarray
    card: np.ndarray


def opened(cells: list[Cell], at, start, way, tall: float, thick: float, card: tuple, face: float, *, rays: int = 8000,
           wide: float = 6.4, dots: int = 1280) -> Fan:
    """A sheet of light that starts beside ``start`` and goes ``way`` through a prism that stands at a place, to a card.

    The card is a middle and the way it faces, and ``face`` is how large it is each way. ``wide`` is of the square of table that
    is drawn, about the middle of the scene.
    """
    way = np.asarray(way, float) / np.linalg.norm(way)
    aside = np.cross(way, (0, 1, 0))
    aside /= np.linalg.norm(aside)
    chance = np.random.default_rng(2)
    middle, facing = (np.asarray(each, float) for each in card)
    facing /= np.linalg.norm(facing)
    right = np.cross((0, 1, 0), facing)
    table, shown = np.zeros((dots, dots, 3)), np.zeros((160, 160, 3))
    for length, color in zip(LENGTHS, HUES):
        height = tall * chance.random(rays)
        begun = np.asarray(start, float) + aside * (thick * (chance.random((rays, 1)) - 0.5)) + height[:, None] * np.array([0, 1, 0])
        found = follow(begun, np.tile(way, (rays, 1)), moved(cells, at), bluer(length))
        for origin, going, limit in ((begun, np.tile(way, (rays, 1)), np.where(found.met, ((found.first - begun) * way).sum(1), np.inf)),
                                     (found.at, found.way, np.where(found.met, np.inf, 0))):
            falls = -going[:, 1]
            down = np.where(falls > 1e-6, origin[:, 1] / np.maximum(falls, 1e-6), np.inf)
            to_card = ((middle - origin) @ facing) / np.minimum(going @ facing, -1e-6)
            to_card = np.where(to_card > 0, to_card, np.inf)
            on_table = (down < limit) & (down < to_card)
            places = origin[on_table] + going[on_table] * down[on_table, None]
            table += np.histogram2d(places[:, 2], places[:, 0], dots, [[-wide / 2, wide / 2]] * 2)[0][..., None] * color
            on_card = (to_card < limit) & (to_card < down)
            places = origin[on_card] + going[on_card] * to_card[on_card, None] - middle
            shown += np.histogram2d(-places[:, 1], places @ right, 160, [[-face / 2, face / 2]] * 2)[0][..., None] * color
    return Fan(blurred(table, 1.2), blurred(shown, 1.5))
