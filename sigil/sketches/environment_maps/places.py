"""Six places, each worked out for any way one looks from its middle: what is there, and how much light comes from it.

Light is counted in the white of a scene whose exposure is 1, which is 998
candela per square metre. A place answers it for an array of ways and for a
point to look from, so the same call draws a whole sheet from the tripod, or
only as much as one camera has in its picture. Nothing is brought from a file:
a wall is where the way meets it, and is as light as its colour and what falls
on it from the windows.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property, lru_cache
from math import cos, pi, radians

import numpy as np

from environment_maps.light import LUMINANCE, SHEET, all_round, bearing, on_a_face, share_of_sphere, ways

LATTICE = np.random.default_rng(4).random((16, 256, 256), np.float32)
UP = np.array([0, 1, 0], np.float32)
TRIPOD = 1.4                                    # how high the middle of a sheet is over the ground
EYE = 0, TRIPOD, 0                              # where every sheet is seen from: over the middle of the set


def noise(x, y, seed=0):
    """Chance between 0 and 1 that goes over smoothly from one whole number to the next."""
    column, line = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    x, y = x - column, y - line
    x, y, chance = x * x * (3 - 2 * x), y * y * (3 - 2 * y), LATTICE[seed % 16]
    left, right, top, foot = column & 255, column + 1 & 255, line & 255, line + 1 & 255
    return (chance[top, left] * (1 - x) + chance[top, right] * x) * (1 - y) + (chance[foot, left] * (1 - x) + chance[foot, right] * x) * y


def rough(x, y, octaves=5, seed=0):
    """Noise on noise, each half as large and half as strong."""
    return sum(noise(x * 2 ** each, y * 2 ** each, seed + each) / 2 ** (each + 1) for each in range(octaves))


def chance(*whole, seed=0):
    """A number between 0 and 1 for each whole place."""
    column, line = (np.floor(each).astype(np.int32) for each in whole)
    return LATTICE[seed % 16][line & 255, column & 255]


def smooth(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


def color(*parts) -> np.ndarray:
    return np.array(parts, np.float32)


def dot(first, other):
    return np.sum(first * other, -1, keepdims=True)


def on_the_ground(sees, eye, under=0.0):
    """Where a way that goes down meets the ground, and how far off that is as one walks."""
    far = (eye[1] + under) / np.clip(-sees[..., 1], 0.001, 1)
    return eye[0] + sees[..., 0] * far, eye[2] + sees[..., 2] * far, far


def parted(sees, over, under):
    """The light of each way, asked of one function for those over the horizon and of another for those under it."""
    light, is_over = np.empty(sees.shape, np.float32), sees[..., 1] > 0
    light[is_over], light[~is_over] = over(sees[is_over]), under(sees[~is_over])
    return light


@dataclass(frozen=True)
class Lamp:
    """A source too small and too bright for a sheet: where it stands, how wide it is, and the light on a face square to it."""

    round: float
    up: float
    wide: float                                 # degrees
    light: tuple[float, float, float]

    @property
    def way(self) -> tuple[float, float, float]:
        return bearing(self.round, self.up)

    @property
    def covers(self) -> float:
        """How much of what is round a point it takes, out of four pi."""
        return 2 * pi * (1 - cos(radians(self.wide / 2)))

    def disc(self, sees: np.ndarray, wide: float | None = None) -> np.ndarray:
        """Where a way meets it, 1, going to 0 within a pixel of its edge."""
        off = np.degrees(np.arccos(np.clip(dot(sees, np.array(self.way, np.float32)), -1, 1)))
        return np.clip(((wide or self.wide) / 2 - off) / 0.12 + 0.5, 0, 1)


@dataclass(frozen=True)
class Place:
    """What is round a point. ``light`` is all of it on one sheet, without its lamps, which a scene is given beside."""

    name: str
    seen: Callable                              # the light that comes to a point from each of some ways
    lamps: tuple[Lamp, ...] = ()
    ground: Callable | None = None              # of a place of the ground: its colour when it is dry, and how much water is on it
    walls: tuple | None = None                  # the least and the most of the box that it is within
    before: tuple | None = None                 # the same of a thing that stands in it
    turn: float = 0                             # how many degrees it is turned to the left behind a set
    key: float = 1                              # how light a picture of it is

    @cached_property
    def level(self) -> float:
        """What its light is multiplied by, as a camera is set: so that a ball has the same light on it, on the mean, in any place."""
        raw = self.seen(all_round(512, 256))
        mean = float((raw @ LUMINANCE * share_of_sphere(512, 256)).sum()) + sum(float(np.dot(lamp.light, LUMINANCE)) for lamp in self.lamps)
        return 0.62 * self.key * 4 * pi / mean

    @cached_property
    def light(self) -> np.ndarray:
        wide, high = SHEET
        step = np.array([0.25 / wide, 0.25 / high])
        round_, down = np.meshgrid((np.arange(wide) + 0.5) / wide, (np.arange(high) + 0.5) / high, sparse=True)
        # Each pixel is the mean of two places in it, so that an edge is not a stair.
        return sum(self.seen(ways(2 * pi * (round_ + side * step[0] - 0.5), pi * (down + side * step[1]))) for side in (-1, 1)) / 2 * self.level

    @cached_property
    def white(self) -> float:
        """The light that white on its sheet stands for: the most there is, so that none is lost."""
        return float(self.light.max())

    @cached_property
    def lit(self) -> tuple[tuple[Lamp, np.ndarray], ...]:
        """Each lamp and what it brings to a face square to it."""
        return tuple((lamp, np.array(lamp.light) * self.level) for lamp in self.lamps)


# Under a sun, a lake that has dried up.

SUN = Lamp(75, 24, 0.53, (8.0, 6.6, 4.8))


def plates(x, z):
    """Where dried mud has cracked: how far each place is from the nearest crack, and which plate it is of."""
    x, z = x + 0.06 * (noise(9 * x, 9 * z, 1) - 0.5), z + 0.06 * (noise(9 * x + 40, 9 * z, 2) - 0.5)
    column, line = np.floor(x), np.floor(z)
    near, next_, which = np.full(x.shape, 9, np.float32), np.full(x.shape, 9, np.float32), np.zeros(x.shape, np.float32)
    for across in (-1, 0, 1):
        for along in (-1, 0, 1):
            at = column + across, line + along
            away = np.hypot(at[0] + chance(*at, seed=3) - x, at[1] + chance(*at, seed=4) - z)
            next_ = np.where(away < near, near, np.minimum(next_, away))
            which = np.where(away < near, chance(*at, seed=5), which)
            near = np.minimum(near, away)
    return next_ - near, which


def bed(x, z, far=0.0, cracks=None):
    """The colour of the lake bed at a place of the ground. Further off than a crack is wide to the eye, it is the mean of both."""
    crack, plate = plates(3.2 * x, 3.2 * z) if cracks is None else cracks
    dust = rough(1.7 * x, 1.7 * z, 5, 6)
    near = np.clip(9 / np.maximum(far, 0.01), 0, 1)
    pale = 0.37 + 0.13 * dust + 0.05 * (plate - 0.5) * near
    pale = pale * (1 - 0.80 * np.exp(-(crack / 0.036) ** 1.5) * near) * (1 + 0.36 * (rough(30 * x, 30 * z, 5, 10) - 0.5) * near)
    return pale[..., None] * color(1.0, 0.86, 0.68)


def rise(x, z, crack):
    """How high the lake bed stands, from 0 to 1: a plate dries from above, so its rim curls up beside the crack."""
    return (0.55 + 0.30 * np.exp(-((crack - 0.10) / 0.07) ** 2) + 0.22 * rough(16 * x, 16 * z, 6, 8)) * (1 - np.exp(-(crack / 0.035) ** 2))


def desert_sky(sees):
    """Blue air that pales toward the horizon and the sun, and thin cloud drawn out by the wind."""
    up, toward = np.clip(sees[..., 1:2], 0, 1), dot(sees, np.array(SUN.way, np.float32))
    air = np.exp(-6 * up)
    sky = color(0.10, 0.21, 0.48) * (1 - air) + color(0.62, 0.60, 0.55) * air
    sky += color(1.0, 0.75, 0.45) * (0.35 * np.exp(8 * (toward - 1)) + 0.9 * np.exp(90 * (toward - 1)))
    reach = 1 / np.clip(up[..., 0], 0.03, 1)
    x, z = sees[..., 0] * reach, sees[..., 2] * reach
    cloud = (np.clip(4.5 * (rough(0.55 * x + 3, 1.5 * z, 7) - 0.5), 0, 1) * np.clip(9 * up[..., 0], 0, 1))[..., None]
    cloud = cloud * smooth(3, 20, np.degrees(np.arccos(np.clip(toward, -1, 1))))        # none before the sun, which casts
    lit = color(0.68, 0.65, 0.60) + color(1.1, 0.8, 0.5) * np.exp(6 * (toward - 1))
    return sky * (1 - 0.8 * cloud) + 0.85 * cloud * lit


def ridge(sees):
    """How high the hills stand each way, as the sine of an angle, and what the air has left of their colour."""
    round_ = np.arctan2(sees[..., 0], -sees[..., 2])
    x, z = np.cos(round_), np.sin(round_)       # so that the ends of the sheet meet
    high = 0.012 + 0.15 * np.clip(rough(3.1 * x + 20, 3.1 * z + 9, 7, 2) - 0.32, 0, 1)
    fold = rough(34 * x + 60 * sees[..., 1], 34 * z + 90, 5, 5) + 4 * sees[..., 1]
    return high, (color(0.25, 0.25, 0.34) + color(0.24, 0.17, 0.09) * np.clip(1.6 * fold - 0.3, 0, 1)[..., None]) * 0.8


@lru_cache
def desert_day() -> np.ndarray:
    """The light on the lake bed, of the sky and of the sun together."""
    sky = desert_sky(all_round(512, 256)) * (all_round(512, 256)[..., 1:2] > 0)
    return on_a_face(sky, UP) + color(*SUN.light) * SUN.way[1]


def lake_bed(sees, eye):
    x, z, far = on_the_ground(sees, eye)
    ground = bed(x, z, far) * desert_day() / pi
    haze = np.exp(-far / 320)[..., None]        # what is far off on the ground goes over into the foot of the hills
    return ground * haze + color(0.36, 0.33, 0.31) * (1 - haze)


def over_the_lake(sees):
    high, hills = ridge(sees)
    return np.where((sees[..., 1] < high)[..., None], hills, desert_sky(sees))


def lake(sees, eye=EYE):
    return parted(sees, over_the_lake, lambda down: lake_bed(down, eye))


# In a room. Each way is followed to the wall it meets.

def met(sees, eye, low, high):
    """Where each way from the eye meets the inside of a box, and which way the wall there faces."""
    eye, low, high = color(*eye), color(*low), color(*high)
    sees = np.where(np.abs(sees) < 1e-6, np.float32(1e-6), sees)        # along a wall is toward it, though not soon
    with np.errstate(divide="ignore", invalid="ignore"):
        far = np.where(sees > 0, (high - eye) / sees, (low - eye) / sees)
    axis = np.argmin(far, -1)
    side = -np.sign(np.take_along_axis(sees, axis[..., None], -1))
    return eye + sees * np.min(far, -1, keepdims=True), np.eye(3, dtype=np.float32)[axis] * side


def before(sees, eye, low, high, point, facing):
    """The same where a box standing in the way is met first: its place, its face, and where that is so."""
    eye, low, high = color(*eye), color(*low), color(*high)
    with np.errstate(divide="ignore", invalid="ignore"):
        first, last = (low - eye) / sees, (high - eye) / sees
    enter, leave = np.minimum(first, last), np.maximum(first, last)
    axis, far = np.argmax(enter, -1), np.max(enter, -1, keepdims=True)
    hit = (far > 0) & (far < np.min(leave, -1, keepdims=True))
    side = -np.sign(np.take_along_axis(sees, axis[..., None], -1))
    return np.where(hit, eye + sees * far, point), np.where(hit, np.eye(3, dtype=np.float32)[axis] * side, facing), hit[..., 0]


def of_a_face(point, facing, corners):
    """The light that an even face of light 1 brings to each point, by Lambert's sum round its edges."""
    way = [corner - point for corner in map(lambda corner: color(*corner), corners)]
    way = [each / np.maximum(np.linalg.norm(each, axis=-1, keepdims=True), 1e-4) for each in way]
    total = 0
    for first, other in zip(way, way[1:] + way[:1]):
        across = np.cross(first, other)
        angle = np.arccos(np.clip(dot(first, other), -1, 1))
        total = total + angle * dot(across, facing) / np.maximum(np.linalg.norm(across, axis=-1, keepdims=True), 1e-5)
    return np.abs(total) / 2


WINDOWS = (-1.5, 1.2)                           # how far along the left wall the middle of each is
PANE = 0.6, 1.15, 1.55                          # half as wide, half as high, and how high its middle is
SLANT = color(-0.42, 0.86, 0.22) / np.linalg.norm((-0.42, 0.86, 0.22))      # toward the sun outside
INSIDE = (-3, 0, -3.5), (3, 3, 3.5)
TABLE = (1.6, 0, -2.9), (2.8, 0.76, -1.7)
PICTURE = -1.75, 0.62                           # how far along the wall ahead its middle is, and how high, as it leans there on the floor


def bars(along, up):
    """Whether a place of a window is one of its glazing bars."""
    half, tall, middle = PANE
    return (np.abs((along + half) % half - half / 2) > half / 2 - 0.016) | (np.abs((up - middle + tall) % (tall / 1.5) - tall / 3) > tall / 3 - 0.016)


def room(sees, eye=EYE):
    half, tall, middle = PANE
    point, facing = met(sees, eye, *INSIDE)
    point, facing, cloth = before(sees, eye, *TABLE, point, facing)
    x, y, z = point[..., 0], point[..., 1], point[..., 2]
    floor, wall = (facing[..., 1] > 0.5) & (y < 0.01), np.abs(facing[..., 1]) < 0.5

    paint = np.empty(sees.shape, np.float32)
    paint[:] = 0.74, 0.71, 0.65
    paint[facing[..., 1] < -0.5] = 0.82, 0.81, 0.78
    board = np.floor(x / 0.14)
    end = z / 1.3 + 3 * (board * 0.618 % 1)
    grain = 0.72 + 0.4 * chance(board, end, seed=7) + 0.22 * (rough(90 * x, 2.2 * z + board, 3, 9) - 0.5)
    seam = (x % 0.14 < 0.005) | (end % 1 < 0.004)
    paint = np.where(floor[..., None], color(0.42, 0.24, 0.12) * (grain * (1 - 0.7 * seam))[..., None], paint)
    paint[wall & (y < 0.14) & ~cloth] = 0.82, 0.81, 0.78
    ahead = facing[..., 2] > 0.5
    ahead &= ~cloth
    door = ahead & (np.abs(x - 0.45) < 0.46) & (y < 2.1)
    paint[door] = 0.07, 0.13, 0.12
    paint[door & (np.abs(np.abs(x - 0.45) - 0.3) < 0.012)] = 0.03, 0.06, 0.06
    across, over = np.abs(x - PICTURE[0]), np.abs(y - PICTURE[1])
    paint[ahead & (across < 0.74) & (over < 0.60)] = 0.05, 0.04, 0.03
    canvas = ahead & (across < 0.69) & (over < 0.55)
    paint[canvas] = 0.60, 0.07, 0.04
    paint[canvas & (np.hypot(x - PICTURE[0] + 0.22, y - PICTURE[1] - 0.02) < 0.21)] = 0.86, 0.80, 0.68
    fold = 0.78 + 0.09 * np.sin(38 * (x + z)) * (y < 0.72)
    paint[cloth] = (fold[..., None] * color(1, 0.99, 0.96))[cloth]

    # The sky at each window, the patch of sun that it lets in, and what has been round the room already.
    falls = np.zeros(sees.shape, np.float32)
    for along in WINDOWS:
        corners = [(-3, middle + up * tall, along + side * half) for up, side in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        falls += 13 * of_a_face(point, facing, corners) * color(0.93, 0.98, 1.08)
        patch = [(-3 + corner[1] * -SLANT[0] / SLANT[1], 0.001, corner[2] - corner[1] * SLANT[2] / SLANT[1]) for corner in corners]
        falls += 9 * of_a_face(point, facing, patch) * color(1.15, 0.72, 0.42) * (y > 0.02)[..., None] * (point[..., :1] > -2.98)
    falls += color(1.35, 1.24, 1.10)
    light = paint * falls / pi

    back = (-3 - x) / SLANT[0]
    up, along = y + back * SLANT[1], z + back * SLANT[2]
    let_in = np.zeros(sees.shape[:-1], bool)
    for window in WINDOWS:
        let_in |= (np.abs(along - window) < half) & (np.abs(up - middle) < tall) & ~bars(along - window, up)
    square = np.clip(dot(facing, SLANT), 0, 1)[..., 0]
    light += paint * (square * let_in * 34)[..., None] * color(1, 0.86, 0.66)

    left = facing[..., 0] > 0.5
    left &= ~cloth
    outside = np.where(sees[..., 1:2] > -0.03, color(11, 13, 16) * (0.8 + 0.5 * np.clip(sees[..., 1:2], 0, 1)),
                       color(4.2, 5.6, 2.4) * (0.7 + 0.6 * rough(20 * sees[..., 2], 60 * sees[..., 1], 4))[..., None])
    for window in WINDOWS:
        opening = left & (np.abs(z - window) < half) & (np.abs(y - middle) < tall)
        surround = left & (np.abs(z - window) < half + 0.09) & (np.abs(y - middle) < tall + 0.09)
        light = np.where((surround & ~opening)[..., None], color(0.9, 0.9, 0.88), light)
        light = np.where(opening[..., None], np.where(bars(z - window, y)[..., None], 0.35, outside), light)
    return light


# A yard under cloud.

def cloud_cover(sees):
    """An overcast sky: three times as bright straight up as at the horizon."""
    up = np.clip(sees[..., 1], 0, 1)
    reach = 1 / np.clip(up, 0.06, 1)
    lumps = rough(0.8 * sees[..., 0] * reach + 30, 0.8 * sees[..., 2] * reach + 8, 5, 3) - 0.48
    return ((1 + 2 * up) / 3 * (1 + 0.45 * lumps * smooth(0.02, 0.3, up)))[..., None] * color(0.95, 0.99, 1.06)


COURT = (-13, 0, -17), (15, 60, 12)


def tarmac(x, z, far=0.0):
    """The yard's ground when it is dry, and how wet it is: asphalt, a row of white lines, and hollows in which water stands."""
    asphalt = 0.075 * (0.7 + 0.6 * rough(6 * x, 6 * z, 5, 1)) * (0.7 + 0.6 * rough(40 * x, 40 * z, 3, 7))
    line = (np.abs((x + 60) % 3 - 1.5) < 0.06) & (z < -5.5) & (z > -11)
    asphalt = np.where(line, 0.55 * (0.6 + 0.5 * rough(5 * x, 5 * z, 4, 8)), asphalt)
    stands = smooth(0.50, 0.56, rough(0.5 * x + 11, 0.7 * z + 3, 5, 9))
    return (asphalt * (1 - 0.5 * stands))[..., None] * color(1, 1, 1.02), 0.30 + 0.70 * stands


def yard(sees, eye=EYE, wet=True):
    point, facing = met(sees, eye, *COURT)
    x, y, z = point[..., 0], point[..., 1], point[..., 2]
    ground = facing[..., 1] > 0.5
    along = np.where(np.abs(facing[..., 0]) > 0.5, z, x + 40)
    house = np.floor(along / 9.5)
    tall = 5.2 + 5 * chance(house, 2 * facing[..., 0] + facing[..., 2] + 5, seed=2)
    walled = ~ground & (y < tall)
    sky = cloud_cover(sees)

    kind = chance(house, facing[..., 0] - 2 * facing[..., 2] + 9, seed=6)[..., None]
    paint = np.where(kind > 0.62, color(0.30, 0.14, 0.10), np.where(kind > 0.3, color(0.36, 0.37, 0.38), color(0.50, 0.46, 0.38)))
    paint = paint * (0.86 + 0.14 * np.sin(24 * along))[..., None] * (0.8 + 0.4 * rough(0.9 * along, 0.35 * y, 4, 4))[..., None]
    door = (np.abs(along % 9.5 - 4.6) < 1.7) & (y < 3.6)
    paint = np.where(door[..., None], color(0.09, 0.17, 0.25) * (0.75 + 0.25 * np.sin(20 * y))[..., None], paint)
    glass = (y > 4.0) & (y < 4.8) & (along % 1.9 > 0.35)
    paint = np.where(glass[..., None], 0.05, paint)
    light = np.where(walled[..., None], paint * 0.42 * (0.7 + 0.3 * np.clip(y / 5, 0, 1))[..., None], sky)
    if not wet:
        return light

    # The ground is wet: where water stands it mirrors, the more the lower it is looked at.
    paint, how_wet = tarmac(x, z)
    sends = (0.03 + 0.97 * (1 - np.clip(-sees[..., 1], 0, 1)) ** 5) * how_wet
    mirrored = yard(sees * color(1, -1, 1), (eye[0], -eye[1], eye[2]), wet=False)
    return np.where(ground[..., None], paint * 0.80 + mirrored * sends[..., None], light)


# Over the sea, when the sun has just gone.

GONE = np.array(bearing(50, -3), np.float32)


def evening(sees):
    """Air lit from under the horizon, orange there and violet across from it, and cloud with its underside on fire."""
    up = np.clip(sees[..., 1:2], 0, 1)
    toward = dot(sees * color(1, 0, 1), GONE) / np.maximum(np.linalg.norm(sees * color(1, 0, 1), axis=-1, keepdims=True), 1e-4)
    side = 0.5 + 0.5 * toward                   # 1 where the sun went, 0 across from it
    high = color(0.045, 0.105, 0.21) * (0.6 + 0.5 * side)
    band = color(2.1, 0.72, 0.10) * side ** 3 + color(0.22, 0.13, 0.22) * (1 - side)
    rosy = color(0.95, 0.30, 0.09) * side ** 2 + color(0.10, 0.09, 0.16) * (1 - side)
    sky = high + band * np.exp(-14 * up) + rosy * np.exp(-4.5 * up)
    sky += color(1.0, 0.6, 0.2) * np.exp(70 * (dot(sees, GONE) - 1))
    reach = 1 / np.clip(up[..., 0], 0.035, 1)
    x, z = sees[..., 0] * reach, sees[..., 2] * reach
    streak = rough(0.30 * x + 5, 1.1 * z + 2, 7, 1)
    cloud = (np.clip(5 * (streak - 0.46), 0, 1) * smooth(0.01, 0.13, up[..., 0]))[..., None]
    under = np.clip(1.6 - 1.7 * cloud, 0, 1)    # thin at its edge, where the light comes through
    lit = color(0.10, 0.09, 0.125) + under * (color(3.2, 0.85, 0.16) * side ** 2.5 * np.exp(-2.2 * up) + color(0.28, 0.15, 0.14) * (1 - 0.5 * side))
    return sky * (1 - 0.85 * cloud) + 0.85 * cloud * lit


QUAY = -1.5                                     # where its edge is: the set stands on it, and the sea begins past it


def water(sees, eye):
    """A wave leans the water, less to the eye the further off it is, and the water mirrors the sky there."""
    x, z, far = on_the_ground(sees, eye, 0.8)
    calm = 1 / (1 + 0.05 * far)
    lean = [(rough(0.9 * x + seed, 2.1 * z + 3 * seed, 5, seed) - 0.48) * 0.42 * calm for seed in (2, 6)]
    normal = np.stack([lean[0], np.ones_like(x), lean[1]], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    square = np.clip(-dot(sees, normal), 0, 1)
    sent = sees + 2 * square * normal
    sent[..., 1] = np.maximum(np.abs(sent[..., 1]), 0.01 + 0.05 * calm)
    sent /= np.linalg.norm(sent, axis=-1, keepdims=True)
    share = 0.03 + 0.97 * (1 - square) ** 5
    return evening(sent) * share + color(0.010, 0.022, 0.035) * (1 - share)


@lru_cache
def evening_light() -> np.ndarray:
    return on_a_face(evening(all_round(512, 256)) * (all_round(512, 256)[..., 1:2] > 0), UP)


def quay(x, z, far=0.0):
    """Its stones in courses, and the kerb at its edge."""
    row_ = np.floor(z / 0.55)
    along = x / 1.1 + 0.5 * (row_ % 2)
    joint = (np.abs(along % 1 - 0.5) > 0.493) | (np.abs(z / 0.55 % 1 - 0.5) > 0.488)
    stone = (0.20 + 0.12 * chance(along, row_, seed=3) + 0.16 * (rough(11 * x, 11 * z, 5, 4) - 0.5)) * (1 - 0.7 * joint)
    kerb = z < QUAY + 0.32
    stone = np.where(kerb, (0.30 + 0.14 * (rough(9 * x, 9 * z, 5, 2) - 0.5)) * (1 - 0.6 * (z > QUAY + 0.30)), stone)
    return stone[..., None] * color(1, 1, 0.86), np.zeros(np.shape(x), np.float32)


def shore(sees, eye):
    x, z, _ = on_the_ground(sees, eye)
    return np.where((z > QUAY)[..., None], quay(x, z)[0] * evening_light() / pi, water(sees, eye))


def dusk(sees, eye=EYE):
    return parted(sees, evening, lambda down: shore(down, eye))


# A street at night.

SODIUM = color(1.0, 0.50, 0.13)
POSTS = [(-4.6, 5.6, -7.0), (4.4, 5.6, -17.0), (-4.6, 5.6, -28.0), (4.4, 5.6, 4.5), (-4.6, 5.6, 15.0), (4.4, 5.6, 27.0), (4.4, 5.6, -40.0)]
FRONTS = (-7.5, 0, -62), (7.0, 60, 50)


def lamp_at(post, eye=EYE, wide=3.2) -> Lamp:
    x, y, z = (place - at for place, at in zip(post, eye))
    away = float(np.linalg.norm((x, y, z)))
    return Lamp(float(np.degrees(np.arctan2(x, -z))), float(np.degrees(np.arcsin(y / away))), wide, tuple(float(part) for part in 190 / away ** 2 * SODIUM))


def of_the_lamps(point, facing=UP):
    """What the seven bring to a place, each as it is near."""
    return sum((np.clip(dot(color(*post) - point, facing), 0, None) / np.maximum(dot(color(*post) - point, color(*post) - point), 1) ** 1.5
                for post in POSTS), np.zeros(1, np.float32)) * 190 * SODIUM


def houses(sees, eye):
    """The fronts on both sides, their windows, some lit, and the sky over them."""
    point, facing = met(sees, eye, (-7.5, -40, -62), (7.0, 60, 50))
    x, y, z = point[..., 0], point[..., 1], point[..., 2]
    along = np.where(np.abs(facing[..., 0]) > 0.5, z, x) + 200
    house, side = np.floor(along / 10.5), facing[..., 0] + 2 * facing[..., 2] + 7
    tall = 8 + 9 * chance(house, side, seed=2)
    tone = chance(house, side, seed=9)[..., None]
    paint = (0.16 + 0.24 * tone) * color(1.0, 0.86, 0.74) * (0.85 + 0.3 * rough(3 * along, 3 * y, 4, 3))[..., None]
    light = paint * (of_the_lamps(point, facing) + 0.25 * color(0.6, 0.55, 0.7)) / pi
    column, storey = along / 1.75, y / 3.1
    pane = (np.abs(column % 1 - 0.5) < 0.29) & (np.abs(storey % 1 - 0.56) < 0.27) & (storey > 1)
    mullion = np.abs(column % 1 - 0.5) < 0.02
    burns = chance(column, storey + 40 * side, seed=11)
    glow = np.where((burns > 0.86)[..., None], color(3.4, 3.6, 3.3), np.where((burns > 0.62)[..., None], color(5.2, 2.9, 1.1), color(0.03, 0.035, 0.05)))
    glow = glow * (0.45 + 0.9 * chance(column, storey + 40 * side, seed=12))[..., None]
    light = np.where((pane & ~mullion)[..., None], glow, light)
    shop = (storey > 0.12) & (storey < 0.85) & (np.abs(along % 10.5 - 5.2) < 4.2)
    trade = chance(house, side, seed=13)[..., None]
    front = np.where(trade > 0.80, color(6.5, 6.8, 6.4), np.where(trade > 0.66, color(6.0, 1.5, 0.6), 0.04)) * (0.5 + 0.7 * chance(along / 0.7, storey * 4, seed=14))[..., None]
    light = np.where((shop & (along % 2.1 > 0.12))[..., None], front, light)
    dark = color(0.030, 0.024, 0.040) + color(0.10, 0.055, 0.025) * np.exp(-5 * np.clip(sees[..., 1:2], 0, 1))
    return np.where((y < tall)[..., None], light, dark)


def setts(x, z, far=0.0):
    """The street when it is dry, and how wet it is: asphalt, a crossing, a pavement on each side, and hollows in which water stands."""
    asphalt = 0.07 * (0.6 + 0.8 * rough(5 * x, 5 * z, 5, 1)) * (0.7 + 0.6 * rough(40 * x, 40 * z, 3, 7))
    asphalt = np.where((np.abs(z + 5.5) < 1.6) & (x % 1.0 < 0.5) & (np.abs(x) < 4), 0.42, asphalt)
    asphalt = np.where(np.abs(x) > 4.1, 0.13 * (0.8 + 0.3 * (np.abs(z % 0.9 - 0.45) < 0.43)), asphalt)[..., None]
    stands = smooth(0.50, 0.57, rough(0.6 * x + 4, 0.8 * z + 7, 5, 12))
    return asphalt * color(1, 1, 1), 0.08 + 0.92 * stands


def setts_under_the_lamps(x, z, far=0.0):
    """The same, as light as the lamps make it there beside where the set stands. A lamp of the scene brings as much everywhere."""
    paint, how_wet = setts(x, z)
    here = of_the_lamps(np.zeros(3, np.float32)) @ LUMINANCE
    return paint * np.clip(of_the_lamps(np.stack([x, np.zeros_like(x), z], -1)) @ LUMINANCE / here, 0, 2.2)[..., None], how_wet


def street(sees, eye):
    """What is under the horizon: the feet of the houses, and a wet street, which mirrors each light as a streak."""
    x, z, _ = on_the_ground(sees, eye)
    paint, how_wet = setts(x, z)
    mirrored = 0
    for lean in np.linspace(-0.15, 0.15, 5):    # what leans on it leans toward and away
        flipped = sees * color(1, -1, 1) + UP * (lean * (0.4 + noise(7 * x, 3 * z, 5))[..., None])
        flipped[..., 1] = np.abs(flipped[..., 1])
        flipped /= np.linalg.norm(flipped, axis=-1, keepdims=True)
        mirrored = mirrored + houses(flipped, (eye[0], -eye[1], eye[2])) / 5
        for post in POSTS:
            mirrored = mirrored + SODIUM * 5 * np.exp(700 * (dot(flipped, np.array(lamp_at(post).way, np.float32)) - 1))
    share = 0.04 + 0.7 * (1 - np.clip(-sees[..., 1:2], 0, 1)) ** 4
    within = (x > FRONTS[0][0]) & (x < FRONTS[1][0]) & (z > FRONTS[0][2]) & (z < FRONTS[1][2])
    falls = of_the_lamps(np.stack([x, np.zeros_like(x), z], -1))
    return np.where(within[..., None], paint * (falls + 0.3) / pi + mirrored * share * how_wet[..., None], houses(sees, eye))


def over_the_street(sees, eye):
    """The fronts and the sky, and each lamp in its glow. Its disc is no lighter than a lit window: the scene is given the rest of it."""
    light = houses(sees, eye)
    for lamp in (lamp_at(post, eye) for post in POSTS):
        light = light * (1 - lamp.disc(sees)) + lamp.disc(sees) * color(7.5, 5.2, 2.4)
        light += SODIUM * 0.9 * np.exp(380 * (dot(sees, np.array(lamp.way, np.float32)) - 1))
    return light


def night(sees, eye=EYE):
    return parted(sees, lambda up: over_the_street(up, eye), lambda down: street(down, eye))


LAKE = Place("Lake", lake, (SUN,), lambda x, z, far=0.0: (bed(x, z, far), np.zeros(np.shape(x), np.float32)), turn=-50)
ROOM = Place("Room", room, walls=INSIDE, before=TABLE, turn=-45)
YARD = Place("Yard", yard, ground=tarmac, walls=COURT, turn=-20)
DUSK = Place("Dusk", dusk, ground=quay, walls=((-900, -1, QUAY), (900, 60, 900)), turn=-38, key=0.40)
NIGHT = Place("Night", night, tuple(map(lamp_at, POSTS)), setts_under_the_lamps, FRONTS, turn=12, key=0.7)
