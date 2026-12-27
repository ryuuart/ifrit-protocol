"""Things of clay, each an outline that is turned about the upright or drawn along the level, and where every place on one lies.

A drawing that a body wears goes over it in rows and columns: along the outline from the floor inside, over the lip and down to the
foot, and once round. What happens to a glaze happens in space, and is asked of these places and not of the rectangle, on which a neck
is as wide as a belly.
"""

from dataclasses import dataclass
from functools import cached_property, lru_cache
from math import pi, tau

import numpy as np

MILLIMETRE = 0.008                              # of a unit, so that a bowl one unit wide is 125 mm wide


@dataclass(frozen=True, eq=False)
class Form:
    """An outline of points, how far out and how high, from the floor inside to the middle underneath.

    ``bare`` is the height under which its outside is wiped clean. With a ``width`` it is no pot but a slab of that width, whose outline
    is its section: how far to the front and how high.
    """

    outline: tuple[tuple[float, float], ...]
    bare: float = 0.09
    width: float = 0
    ringed: float = 0.4                         # how much of the fingers that drew it up is left in its wall

    @cached_property
    def smooth(self) -> tuple[np.ndarray, np.ndarray]:
        """The outline as a curve through its points, and how far along each place of it is."""
        points = np.array(self.outline, float)
        held, out = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]]), []
        t = np.linspace(0, 1, 48, endpoint=False)[:, None]
        for before, start, end, after in zip(held, held[1:], held[2:], held[3:]):
            out.append(0.5 * (2 * start + (end - before) * t + (2 * before - 5 * start + 4 * end - after) * t ** 2
                              + (3 * start - before - 3 * end + after) * t ** 3))
        line = np.vstack([*out, points[-1:]])
        line[:, 0] = np.maximum(line[:, 0], 0) if not self.width else line[:, 0]
        return line, np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]

    @property
    def length(self) -> float:
        return float(self.smooth[1][-1])

    @property
    def high(self) -> float:
        return float(self.smooth[0][:, 1].max())

    def grid(self, rows: int, columns: int) -> "Grid":
        return _grid(self, rows, columns)


@dataclass(frozen=True, eq=False)
class Grid:
    """Places on a form: so many rows along its outline, and so many columns round it, or across it where it is a slab."""

    form: Form
    line: np.ndarray                            # each row's place on the outline
    along: np.ndarray                           # the way the outline goes there
    around: np.ndarray                          # each column's angle, or how far across the slab it is
    places: np.ndarray
    facing: np.ndarray

    @property
    def step(self) -> float:
        """How far one row is from the next."""
        return self.form.length / (len(self.line) - 1)

    @property
    def round(self) -> np.ndarray:
        """How far it is once round, or across, at each row."""
        return np.full(len(self.line), self.form.width) if self.form.width else tau * np.maximum(self.line[:, 0], 0.004)

    @property
    def lip(self) -> int:
        return int(self.line[:, 1].argmax())

    @property
    def outside(self) -> np.ndarray:
        return np.arange(len(self.line)) >= self.lip

    @cached_property
    def bend(self) -> np.ndarray:
        """How sharply the outline turns at each row, more than 0 where it bulges."""
        turn = np.unwrap(np.arctan2(self.along[:, 1], self.along[:, 0]))
        return -np.gradient(turn, self.step)

    @cached_property
    def sky(self) -> np.ndarray:
        """How much of the room each row sees: all of it outside, and inside less, the deeper and the narrower."""
        if self.form.width:
            return np.ones(len(self.line))
        lip, seen = self.lip, np.ones(len(self.line))
        up = self.line[lip, 1]
        # The narrowest place over it is the window that a place inside looks through.
        inside = self.line[:lip + 1]
        neck = np.array([inside[inside[:, 1] > min(height + 0.04, up - 1e-6), 0].min() for height in inside[:, 1]])
        deep = np.maximum(up - self.line[:lip + 1, 1], 0)
        open_ = neck ** 2 / (neck ** 2 + (0.8 * deep) ** 2)
        seen[:lip + 1] = open_ / (1 - 0.35 * (1 - open_))        # with what the wall across from it sends back
        under = np.clip((self.line[:, 1] - 0.0) / 0.10, 0, 1)
        seen[lip:] *= 0.35 + 0.65 * under[lip:]
        return seen


@lru_cache(maxsize=128)
def _grid(form: Form, rows: int, columns: int) -> Grid:
    whole, far = form.smooth
    at = np.linspace(0, far[-1], rows)
    line = np.stack([np.interp(at, far, whole[:, part]) for part in (0, 1)], 1)
    along = np.gradient(line, axis=0)
    along /= np.maximum(np.hypot(*along.T), 1e-9)[:, None]
    out = np.stack([-along[:, 1], along[:, 0]], 1)
    flat, up = np.ones(columns), np.ones((1, columns))
    if form.width:
        # A slab closes at its two sides, where its section shrinks to its own middle.
        around = np.linspace(-0.5, 0.5, columns) * form.width
        near = np.clip((form.width / 2 - np.abs(around)) / 0.02, 0, 1)
        thin = np.sqrt(1 - (1 - near) ** 2)
        middle = np.interp(line[:, 1], *_spine(line))
        ahead = middle[:, None] + (line[:, :1] - middle[:, None]) * thin
        places = np.stack([around * np.ones((rows, 1)), line[:, 1:] * up, ahead], -1)
        side = np.sign(around) * (1 - near)
        facing = np.stack([side * np.ones((rows, 1)), out[:, 1:] * up, out[:, :1] * flat], -1)
        facing /= np.linalg.norm(facing, axis=-1, keepdims=True)
    else:
        around = np.linspace(0, tau, columns) - pi
        sin, cos = np.sin(around), np.cos(around)
        places = np.stack([line[:, :1] * sin, line[:, 1:] * up, line[:, :1] * cos], -1)
        facing = np.stack([out[:, :1] * sin, out[:, 1:] * up, out[:, :1] * cos], -1)
    return Grid(form, line, along, around, places.astype(np.float32), facing.astype(np.float32))


def _spine(line: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The middle of a slab's section at each height."""
    lip = int(line[:, 1].argmax())
    heights = np.linspace(line[:, 1].min(), line[lip, 1], 60)
    behind = np.interp(heights, line[:lip + 1, 1], line[:lip + 1, 0])
    before = np.interp(heights, line[lip:, 1][::-1], line[lip:, 0][::-1])
    return heights, (behind + before) / 2


def noise(places: np.ndarray, seed: int) -> np.ndarray:
    """A number by chance at each whole place in space and a smooth way between them, from 0 to 1."""
    by_chance = np.random.default_rng(seed).random((32, 32, 32), np.float32)
    whole = np.floor(places)
    part = (places - whole).astype(np.float32)
    part = part * part * (3 - 2 * part)
    low = whole.astype(np.int32) & 31
    high = (low + 1) & 31
    x, y, z = part[..., 0], part[..., 1], part[..., 2]

    def mixed(first, second, share):
        return first + (second - first) * share

    def line(of_y, of_z):
        return mixed(by_chance[low[..., 0], of_y, of_z], by_chance[high[..., 0], of_y, of_z], x)
    return mixed(mixed(line(low[..., 1], low[..., 2]), line(high[..., 1], low[..., 2]), y),
                 mixed(line(low[..., 1], high[..., 2]), line(high[..., 1], high[..., 2]), y), z)


def clouds(places: np.ndarray, seed: int, octaves: int = 3) -> np.ndarray:
    """The same with finer and fainter parts added."""
    total = sum(noise(places * 2.1 ** each + 5 * each, seed + each) / 2 ** each for each in range(octaves))
    return total / (2 - 2 / 2 ** octaves)


def down_the_wall(grid: Grid, fine: float, drawn: float) -> np.ndarray:
    """Places to ask for noise at, so many to a turn, that is drawn out down the wall by so many times."""
    if grid.form.width:
        across = grid.places[..., 0] * fine
        return np.stack([across, np.cumsum(np.full(len(grid.line), grid.step))[:, None] * fine / drawn + 0 * across, 0 * across], -1)
    far = np.cumsum(np.full(len(grid.line), grid.step))[:, None]
    around = fine / 6
    return np.stack([around * np.cos(grid.around) + 0 * far, far * fine / drawn + 0 * grid.around, around * np.sin(grid.around) + 0 * far], -1) + 9


BOTTLE = Form(((0, .13), (.27, .15), (.345, .33), (.31, .53), (.18, .77), (.112, .96), (.104, 1.18), (.106, 1.3), (.112, 1.335), (.122, 1.34),
               (.131, 1.332), (.13, 1.30), (.129, 1.18), (.14, .97), (.21, .77), (.35, .55), (.394, .35), (.35, .17), (.255, .075), (.248, .04),
               (.252, .008), (.24, 0), (.215, .004), (.2, .05), (0, .05)), bare=.022, ringed=.12)
JAR = Form(((0, .1), (.27, .12), (.45, .42), (.52, .74), (.42, .98), (.24, 1.09), (.205, 1.16), (.23, 1.235), (.245, 1.245), (.262, 1.235),
            (.245, 1.17), (.262, 1.115), (.44, 1.02), (.565, .75), (.49, .4), (.335, .06), (.32, .008), (.3, 0), (0, .004)), bare=-1, ringed=0.5)
VASE = Form(((0, .08), (.2, .09), (.24, .3), (.33, .72), (.33, .95), (.22, 1.1), (.115, 1.17), (.105, 1.21), (.125, 1.245), (.137, 1.25),
             (.147, 1.24), (.137, 1.205), (.15, 1.175), (.25, 1.125), (.365, .97), (.37, .73), (.28, .3), (.235, .06), (.232, .008), (.22, 0),
             (.2, .004), (.19, .03), (0, .03)), bare=.035, ringed=.1)
MALLET = Form(((0, .08), (.25, .1), (.3, .3), (.27, .47), (.12, .58), (.088, .66), (.09, .9), (.14, .985), (.16, .995), (.17, .985), (.15, .95),
               (.12, .88), (.119, .68), (.15, .6), (.3, .5), (.34, .3), (.3, .09), (.225, .045), (.222, .008), (.21, 0), (.19, .004), (.18, .03),
               (0, .03)), bare=.03, ringed=.1)
TEA_BOWL = Form(((0, .1), (.1, .105), (.2, .17), (.36, .37), (.44, .49), (.455, .53), (.462, .545), (.472, .55), (.482, .54), (.475, .5),
                 (.4, .345), (.27, .165), (.185, .1), (.17, .085), (.168, .02), (.16, .002), (.14, 0), (.13, .03), (0, .035)), bare=.165, ringed=.5)
BASIN = Form(((0, .05), (.3, .05), (.46, .055), (.515, .085), (.54, .16), (.55, .235), (.556, .246), (.566, .25), (.576, .244), (.572, .2),
              (.55, .08), (.49, .035), (.44, .03), (.43, .006), (.42, 0), (.4, .003), (.39, .02), (0, .02)), bare=.012, ringed=.1)
BOWL = Form(((0, .1), (.12, .105), (.3, .19), (.42, .35), (.45, .47), (.445, .505), (.452, .517), (.462, .52), (.473, .51), (.48, .45),
                   (.452, .33), (.33, .14), (.2, .07), (.19, .055), (.186, .012), (.176, 0), (.152, .002), (.140, .05), (0, .062)), bare=.055, ringed=.12)
SHINO_BOWL = Form(((0, .1), (.22, .11), (.36, .17), (.395, .34), (.375, .5), (.385, .575), (.40, .592), (.418, .595), (.435, .582), (.43, .5),
                   (.445, .34), (.42, .15), (.27, .075), (.215, .05), (.21, .01), (.2, 0), (.17, .002), (.16, .028), (0, .03)), bare=.07, ringed=1.4)
CUP = Form(((0, .07), (.2, .075), (.31, .14), (.348, .27), (.325, .42), (.283, .53), (.281, .555), (.291, .565), (.305, .558), (.33, .5),
            (.372, .39), (.392, .26), (.35, .1), (.25, .05), (.225, .04), (.222, .006), (.21, 0), (.19, .003), (.18, .022), (0, .025)), bare=.065)
LITTLE_JAR = Form(((0, .1), (.25, .12), (.37, .36), (.38, .56), (.29, .72), (.21, .78), (.2, .83), (.22, .875), (.232, .885), (.245, .875),
                   (.235, .84), (.24, .8), (.33, .74), (.42, .57), (.41, .35), (.28, .1), (.24, .05), (.238, .008), (.225, 0), (.2, .003),
                   (.19, .03), (0, .035)), bare=.09)
# A slab stands on its foot, leaning a little back: its outline goes up behind, over the top and down in front.
TILE = Form(((-.13, 0), (-.235, .45), (-.33, .86), (-.33, .885), (-.313, .897), (-.292, .895), (-.27, .87), (-.17, .45), (-.066, .02), (-.066, 0),
             (-.08, -.004)), bare=.05, width=.78)
STEPS = Form(((-.13, 0), (-.235, .45), (-.33, .86), (-.33, .885), (-.313, .897), (-.292, .895), (-.27, .87), (-.225, .68), (-.217, .655),
              (-.19, .645), (-.18, .63), (-.135, .44), (-.127, .41), (-.1, .40), (-.09, .385), (-.045, .2), (-.037, .17), (-.01, .16), (0, .145),
              (.032, .02), (.032, 0), (.02, -.004)), bare=.05, width=.6)
# A piece of a slab about an inch wide, to be seen close.
PIECE = Form(((-.05, 0), (-.085, .14), (-.115, .27), (-.115, .283), (-.107, .29), (-.097, .288), (-.085, .275), (-.052, .14), (-.02, .01), (-.02, 0),
              (-.026, -.004)), bare=-1, width=.34)
