"""The carving seen from the front, as a height for every place of its plan: a palmette on two volutes and a calyx of acanthus.

An Attic acroterion of the fourth century before our era, the ornament that stood on the peak of a gravestone. Nothing of it is
modelled: each part is a stroke along a line, with a width and a cross-section, and the height of the carving is the greatest of
theirs. Lengths are metres, x to the right, y up from the foot and z toward the viewer.
"""

from functools import cache
from math import cos, pi, sin, tau

import numpy as np

FINE = 0.0009                           # how far apart the places of the plan are
LEFT, FOOT = -0.2997, -0.0108             # the plan's lower left corner
ACROSS, UP = 667, 732                   # how many places it has each way
HEART = 0.0, 0.258                      # where every lobe of the palmette starts
STEEP = 9.0                             # how much a wall of the carving falls to a unit outward, as a chisel leaves it

LOBES = 5                               # of the palmette, to each side of the upright one
LENGTHS = 0.352, 0.330, 0.298, 0.256, 0.214, 0.166
WIDTHS = 0.0370, 0.0355, 0.0325, 0.0285, 0.0240, 0.0195    # half of each, where it is widest
VOLUTE, REACH, TURNS = (0.163, 0.127), 0.072, 2.9           # the middle of one, how far it comes from there and how often it goes round

PAIRS = 4                               # of leaflets to a leaf of acanthus


def places():
    """The x and the y of every place of the plan, as two grids whose first axis is x."""
    return np.meshgrid(LEFT + FINE * np.arange(ACROSS, dtype="f4"), FOOT + FINE * np.arange(UP, dtype="f4"), indexing="ij")


def eased(first: float, last: float, value):
    """0 up to ``first``, 1 from ``last`` on, and smooth between."""
    share = np.clip((value - first) / (last - first), 0, 1)
    return share * share * (3 - 2 * share)


def arched(share):
    """Half a wave over the way from 0 to 1."""
    return np.clip(np.sin(np.clip(share, 0, 1) * pi), 0, 1)


def greater(one, other, round_by: float):
    """The greater of two heights, the hollow where they meet filled over ``round_by``."""
    near = np.maximum(round_by - np.abs(one - other), 0) / round_by
    return np.maximum(one, other) + near * near * round_by / 4


class Carving:
    """A height for every place, on which parts are laid one after another."""

    def __init__(self) -> None:
        self.x, self.y = places()
        self.height = np.full(self.x.shape, -0.05, "f4")

    def lay(self, high, outside=0.0, part=np.s_[:, :], round_by: float = 0.0016) -> None:
        """One part: how high it is where it lies, and how far outside of it every other place is, from where it falls away."""
        self.height[part] = greater(self.height[part], (high - STEEP * np.maximum(outside, 0)).astype("f4"), round_by)

    def stroke(self, points, width, high, margin: float = 0.016, round_by: float = 0.0016) -> None:
        """A part along a line: ``width(s)`` is half of its breadth and ``high(s, u)`` its height, ``s`` of the way along and ``u`` of the way out, signed."""
        points = np.asarray(points, float)
        widest = float(np.max(width(np.linspace(0, 1, 60)))) + margin
        low, top = ((end - (LEFT, FOOT)) / FINE for end in (points.min(0) - widest, points.max(0) + widest))
        part = np.s_[max(int(low[0]), 0):int(top[0]) + 2, max(int(low[1]), 0):int(top[1]) + 2]
        x, y = self.x[part], self.y[part]
        steps = np.diff(points, axis=0)
        lengths = np.hypot(*steps.T)
        starts = np.r_[0, np.cumsum(lengths)]
        nearest, along, side = np.full(x.shape, np.inf, "f4"), np.zeros_like(x), np.ones_like(x)
        for (from_x, from_y), (step_x, step_y), length, start in zip(points, steps, lengths, starts):
            share = np.clip(((x - from_x) * step_x + (y - from_y) * step_y) / length ** 2, 0, 1)
            off_x, off_y = x - from_x - share * step_x, y - from_y - share * step_y
            away = np.hypot(off_x, off_y)
            closer = away < nearest
            nearest[closer] = away[closer]
            along[closer] = ((start + share * length) / starts[-1])[closer]
            side[closer] = np.where(step_x * off_y - step_y * off_x > 0, -1, 1)[closer]
        wide = width(along)
        self.lay(high(along, side * np.minimum(nearest / wide, 1)), nearest - wide, part, round_by)


def turning(start, angle: float, length: float, bend: float, by: float = 2.0, count: int = 30):
    """A line that leaves ``start`` at an angle from the upright and has turned by ``bend`` at its end, most of it late."""
    share = np.linspace(0, 1, count)
    angles = angle + bend * share ** by
    return np.array(start) + np.cumsum(np.column_stack([np.sin(angles), np.cos(angles)]) * length / count, axis=0)


def lobe(carving: Carving, place: int, side: int) -> None:
    """A leaf of the palmette: hollow between two rims, its neighbours' rims against its own as far as halfway, its tip rolled forward."""
    length, widest, spacing = LENGTHS[place], WIDTHS[place], 0.190
    line = turning(HEART, side * place * 0.372, length, side * (0.62 * (place / LOBES) ** 0.8 if place else 0), 2.6, 44)

    def width(s):
        # As wide as its share of the round until that is all it needs, and round at the tip.
        wedge = 0.0035 + spacing * s * length
        return np.minimum(-greater(-wedge, -widest * np.ones_like(s), 0.016), widest) * (1 - 0.16 * eased(0.72, 1.0, s))

    def high(s, u):
        out = np.abs(u)
        hollow = (0.35 + 0.65 * eased(0.05, 0.4, s)) * (1 - 0.80 * eased(0.80, 1.0, s))
        rim = 0.0135 * out ** 3 - 0.0060 * eased(0.88, 1.0, out)
        cord = 0.0042 * np.exp(-(u / 0.10) ** 2) * (1 - eased(0.62, 0.84, s))
        roll = 0.024 * eased(0.45, 0.95, s)
        return 0.036 + 0.008 * s + (0.006 if place == 0 else 0) + roll + rim * hollow + cord

    carving.stroke(line, width, high)


def volute(carving: Carving, side: int) -> None:
    """A scroll: a hollow band between two fillets that winds inward to a boss, rising as it goes."""
    middle_x, middle_y = VOLUTE
    x, y = side * carving.x - middle_x, carving.y - middle_y
    far = np.hypot(x, y) + 1e-6
    tight = 0.078                                             # how fast it closes, by the angle
    # The angle from the lowest point on, anticlockwise at the right: the band comes in from under it.
    angle = np.mod(np.arctan2(y, x) + pi / 2, tau)
    turns = np.floor((np.log(REACH / far) / tight - angle) / tau)
    wound = angle + tau * np.clip(turns, 0, None)
    outer = REACH * np.exp(-tight * wound)
    across = np.clip((outer - far) / (outer * (1 - np.exp(-tight * tau))), 0, 1)     # 0 at the outer edge of the band, 1 at the inner
    fillet = 0.0085 * np.exp(-((across - 0.10) / 0.085) ** 2) + 0.0040 * np.exp(-((across - 0.92) / 0.07) ** 2)
    # From one turn to the next it does not step up, which would follow the places of the plan, but climbs over a little way.
    climbed = wound - tau * (1 - eased(0.0, 0.0030, outer - far)) * (turns > 0)
    band = 0.036 + 0.024 * np.clip(climbed / (TURNS * tau), 0, 1) + fillet - 0.0050 * np.sin(np.clip(across, 0, 1) * pi)
    carving.lay(np.where(far < 0.015, 0.056, band), far - REACH * np.exp(-tight * angle))
    boss = far / 0.0135
    carving.lay(0.056 + 0.016 * np.sqrt(np.clip(1 - boss ** 2, 0, 1)), far - 0.0135)


def stem(carving: Carving, side: int) -> None:
    """The stalk that feeds a volute, a channel between two fillets, and a lesser one that curls in under the heart."""
    middle_x, middle_y = VOLUTE
    level = middle_y - REACH + 0.0145
    round_it = np.linspace(-pi / 2, 0.1, 14)
    start = [(0.004, 0.070), (0.040, level - 0.002), (0.090, level - 0.001), (middle_x - 0.03, level),
             *((middle_x + (REACH - 0.0145) * cos(angle), middle_y + (REACH - 0.0145) * sin(angle)) for angle in round_it)]
    line = np.array(start) * (side, 1)

    def channel(s, u):
        return 0.0345 + 0.0095 * np.exp(-((np.abs(u) - 0.80) / 0.16) ** 2) - 0.004 * eased(0.6, 1.0, s)

    carving.stroke(line, lambda s: 0.0095 + 0.0045 * eased(0.1, 0.6, s) - 0.003 * eased(0.75, 1.0, s), channel)
    turn = np.linspace(0, 1.55 * tau, 60)
    curl = 0.0250 * np.exp(-turn * 0.17)
    # It rises between the leaves, goes over outward and comes back in to its own small eye.
    rise = turning((0.010, 0.075), 0.62, 0.112, -0.5, 1.4, 16)
    eye = rise[-1] + (-0.0245, 0.004)
    curled = np.column_stack([eye[0] + curl * np.cos(turn), eye[1] + curl * np.sin(turn)])
    line = np.concatenate([rise, curled])
    carving.stroke(line * (side, 1), lambda s: 0.0070 - 0.0035 * s, lambda s, u: 0.046 + 0.012 * s + 0.004 * np.sqrt(np.clip(1 - u ** 2, 0, 1)))


def acanthus(carving: Carving, start, angle: float, length: float, spread: float, bend: float, base: float, curl: float) -> None:
    """A leaf of acanthus: a few pairs of leaflets off a raised rib, three teeth to each, with an eye where one lies on the next."""
    count = 40
    line = turning(start, angle, length, bend, 1.6, count)
    ahead = np.gradient(line, axis=0)
    way = np.arctan2(ahead[:, 0], ahead[:, 1])

    def level(s):
        return base + 0.010 * np.sin(np.clip(s, 0, 1) * pi) + curl * s ** 2.4

    for pair in range(PAIRS):
        at = 0.08 + 0.80 * pair / PAIRS
        long = spread * (0.70 + 0.34 * sin(pi * min(at * 1.1 + 0.15, 1))) * (1 - 0.36 * eased(0.5, 1.0, at))
        place = min(int(at * count), count - 1)
        for side in (-1, 1):
            for tooth, (fan, share) in enumerate(((-0.56, 0.78), (-0.05, 1.06), (0.46, 0.84))):
                toward = way[place] + side * (0.98 - 0.45 * at - fan)
                points = turning(line[place], toward, long * share, -side * 0.35, 1.5, 9)

                def width(s, long=long):
                    return 0.0006 + 0.200 * long * arched(0.26 + 0.74 * s) * (1.55 - 0.75 * s)

                def high(s, u, at=at, tooth=tooth):
                    # Raised at its root and sunk at its edge, with a groove down its middle, and lying over the leaflet above it.
                    return (level(at + 0.16 * s) + 0.0060 - 0.0150 * s ** 1.5 - 0.0014 * abs(tooth - 1)
                            - 0.0046 * np.exp(-(u / 0.22) ** 2) * eased(0.0, 0.3, s) - 0.0012 * u ** 2)

                carving.stroke(points, width, high, 0.009, 0.0012)
    tip = turning(line[int(0.76 * count)], way[int(0.76 * count)], 0.25 * length, 0, 1, 6)
    carving.stroke(tip, lambda s: 0.0010 + 0.20 * spread * arched(0.3 + 0.7 * s), lambda s, u: level(0.8 + 0.2 * s) + 0.004 - 0.003 * np.abs(u) - 0.002 * np.exp(-(u / 0.2) ** 2), 0.009)
    carving.stroke(line[: int(0.86 * count)], lambda s: 0.0044 - 0.0034 * s,
                   lambda s, u: level(0.86 * s) + 0.0072 - 0.0050 * s + 0.0030 * np.sqrt(np.clip(1 - u ** 2, 0, 1)), 0.008)


def ground(carving: Carving) -> None:
    """The slab that the parts are carved on, set in from their edge, and the block at the foot with its mouldings."""
    x, y = carving.x, carving.y
    from_heart = np.hypot(x - HEART[0], y - HEART[1])
    turned = np.abs(np.arctan2(x - HEART[0], y - HEART[1]))
    reach = np.interp(turned, [0.372 * place for place in range(LOBES + 1)] + [2.3, pi], [0.74 * length for length in LENGTHS] + [0.11, 0.11])
    carving.lay(0.026 + 0 * x, from_heart - reach)
    behind = np.interp(y, [0.04, 0.07, 0.13, 0.19, 0.225, 0.27], [0.205, 0.200, 0.190, 0.150, 0.085, 0.05])
    carving.lay(0.027 + 0 * x, np.maximum(np.abs(x) - behind, np.maximum(0.03 - y, y - 0.262)))
    for wide, low, top, high in ((0.236, -0.002, 0.034, 0.086), (0.229, 0.034, 0.042, 0.080), (0.2205, 0.040, 0.050, 0.074)):
        carving.lay(high + 0 * x, 2.6 * np.maximum(np.abs(x) - wide, np.maximum(low - y, y - top)), round_by=0.0006)


def softened(values, rounds: int = 1):
    """Each number with its neighbours, as a worn edge is."""
    for _ in range(rounds):
        for axis in (0, 1):
            values = (np.roll(values, 1, axis) + 2 * values + np.roll(values, -1, axis)) / 4
    return values


@cache
def heights():
    """How high the carving is at every place of the plan, before any of it was lost."""
    carving = Carving()
    ground(carving)
    for side in (-1, 1):
        volute(carving, side)
        stem(carving, side)
    for place in range(LOBES, -1, -1):
        for side in ((-1, 1) if place else (1,)):
            lobe(carving, place, side)
    for side in (-1, 1):
        acanthus(carving, (side * 0.014, 0.050), side * 1.22, 0.120, 0.046, -side * 0.50, 0.052, 0.012)
        acanthus(carving, (side * 0.010, 0.050), side * 0.56, 0.155, 0.052, side * 0.35, 0.056, 0.020)
    acanthus(carving, (0, 0.049), 0, 0.205, 0.060, 0, 0.062, 0.026)
    return softened(carving.height, 2)
