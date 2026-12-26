"""Particles that keep no velocity, and the constraints between them, solved one after another and over again.

A particle is where it is and where it was a step ago. A step carries it on by the difference, and then each constraint moves it to
the nearest place that satisfies that one alone; going through them all again undoes part of what the last ones spoiled. The
points of ``sigil.physics`` carry a velocity and say nothing of what lies between two rounds, which is what is shown here, so the
step is written out.
"""

from dataclasses import dataclass, field
from math import inf, sqrt

DRAG = 0.99                                                  # of the difference carried on: the 1.99 of the law, on both its terms
GRAVITY = 0.757                                              # acceleration times the square of a step, in units
FRICTION = 0.14                                              # of the depth something had sunk in, taken off how fast it slides
SIDE = 1000.0                                                # the world is the inside of a cube
RIDGE = ((470.0, 0.0), (560.0, 120.0), (650.0, 0.0))         # and has a bump on its floor, of this section

HEAD, NECK, RIGHT_SHOULDER, LEFT_SHOULDER, RIGHT_ELBOW, LEFT_ELBOW, RIGHT_HAND, LEFT_HAND = range(8)
RIGHT_WAIST, LEFT_WAIST, RIGHT_HIP, LEFT_HIP, RIGHT_KNEE, LEFT_KNEE, RIGHT_FOOT, LEFT_FOOT = range(8, 16)


@dataclass
class Body:
    """Particles, what holds them together, and how often a step goes through that."""

    now: list
    sticks: list = field(default_factory=list)               # (first, second, rest length)
    apart: list = field(default_factory=list)                # the same, but enforced only of two that are nearer than that
    pinned: set = field(default_factory=set)
    iterations: int = 1
    radius: float = 0.0                                      # of the capped cylinder a stick is to the world, 0 in no world
    solid: bool = False                                      # whether the sticks meet the world, and not their ends alone

    def __post_init__(self):
        self.now = [list(map(float, point)) for point in self.now]
        self.before = [list(point) for point in self.now]
        self.contacts = []

    def join(self, first, second):
        self.sticks.append((first, second, distance(self.now[first], self.now[second])))

    def errors(self):
        """How far each stick is from its rest length, as a share of that."""
        return [abs(distance(self.now[first], self.now[second]) - rest) / rest for first, second, rest in self.sticks]


def distance(one, other):
    return sqrt((one[0] - other[0]) ** 2 + (one[1] - other[1]) ** 2 + (one[2] - other[2]) ** 2)


def verlet(body, gravity=(0.0, -GRAVITY, 0.0)):
    """x' = x + 0.99 (x - x*) + a, and x* = x. There is no velocity to be found in it."""
    for index, (x, was) in enumerate(zip(body.now, body.before)):
        if index in body.pinned:
            was[:] = x
            continue
        for axis in range(3):
            x[axis], was[axis] = x[axis] + DRAG * (x[axis] - was[axis]) + gravity[axis], x[axis]


def satisfy(body, holding=None, seen=None):
    """Every constraint in turn, ``iterations`` times over: the world, then the sticks, then what is held. ``seen`` is called with
    how the body stands after each round."""
    for _ in range(body.iterations):
        body.contacts = []
        if body.radius:
            collide(body)
        for first, second, rest in body.sticks:
            pull(body, first, second, rest)
        for first, second, least in body.apart:
            if distance(body.now[first], body.now[second]) < least:
                pull(body, first, second, least)
        if holding:                                          # the hand of a corpse, that follows the hand of the player
            body.now[holding[0]][:] = holding[1]
        if seen:
            seen(body)


def pull(body, first, second, rest):
    """Two particles moved to their distance, each by half, or one of them by all of it where the other is pinned. The square root is
    left out: it is taken for its first two terms about the length it should have."""
    one, other = body.now[first], body.now[second]
    x, y, z = other[0] - one[0], other[1] - one[1], other[2] - one[2]
    factor = rest * rest / (x * x + y * y + z * z + rest * rest) - 0.5
    if first in body.pinned or second in body.pinned:
        factor *= 2
    if first not in body.pinned:
        one[0] -= x * factor
        one[1] -= y * factor
        one[2] -= z * factor
    if second not in body.pinned:
        other[0] += x * factor
        other[1] += y * factor
        other[2] += z * factor


def collide(body):
    """What is in the wall is put on it. How deep it was is taken first, since friction goes by that."""
    for index, x in enumerate(body.now):
        out = None if index in body.pinned else projected(x, body.radius)
        if out is None:
            continue
        way = [there - here for there, here in zip(out, x)]
        deep = sqrt(sum(part * part for part in way))
        if deep < 1e-5:
            continue
        normal = [part / deep for part in way]
        x[:] = out
        was = body.before[index]
        goes = [here - there for here, there in zip(x, was)]
        inward = sum(part * across for part, across in zip(goes, normal))
        slides = [part - inward * across for part, across in zip(goes, normal)]
        fast = sqrt(sum(part * part for part in slides))
        if fast > 1e-6:                                      # it may be stopped, and not turned back
            share = min(fast, FRICTION * deep) / fast
            for axis in range(3):
                was[axis] += slides[axis] * share
        body.contacts.append((out, normal))
    if not body.solid:
        return
    for first, second, _ in body.sticks:                     # the middle of a stick is half of either end
        one, other = body.now[first], body.now[second]
        middle = [(here + there) / 2 for here, there in zip(one, other)]
        out = projected(middle, body.radius)
        if out is None:
            continue
        way = [there - here for there, here in zip(out, middle)]
        for axis in range(3):                                # c1 = c2 = 1/2, so each goes c / (c1² + c2²) = 1 times the way
            one[axis] += way[axis]
            other[axis] += way[axis]
        deep = sqrt(sum(part * part for part in way))
        if deep > 1e-4:
            body.contacts.append((out, [part / deep for part in way]))


def projected(point, radius):
    """The nearest place where a ball of ``radius`` is free of the walls and of the ridge, or None where it is."""
    x, y, z = (min(max(part, radius), SIDE - radius) for part in point)
    if y < RIDGE[1][1] + radius and RIDGE[0][0] - radius < x < RIDGE[2][0] + radius:
        nearest = inf
        for (ax, ay), (bx, by) in zip(RIDGE, RIDGE[1:]):
            along = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)
            along = min(max(along, 0.0), 1.0)
            px, py = ax + along * (bx - ax), ay + along * (by - ay)
            far = sqrt((x - px) ** 2 + (y - py) ** 2)
            if far < nearest:
                nearest, foot, slope = far, (px, py), (ay - by, bx - ax)
        within = (x - foot[0]) * slope[0] + (y - foot[1]) * slope[1] < 0
        if within or nearest < radius:
            if within or nearest < 1e-4:
                long = sqrt(slope[0] ** 2 + slope[1] ** 2)
                x, y = foot[0] + slope[0] / long * radius, foot[1] + slope[1] / long * radius
            else:
                x, y = (at + (here - at) / nearest * radius for at, here in zip(foot, (x, y)))
            y = max(y, radius)
    out = [x, y, z]
    return None if out == list(point) else out


def push(body, centre, strength, most=45.0):
    """A bomb: every particle is put further from it by ``strength`` over the square of how far it is, once. The next step makes a
    velocity of that."""
    for index, x in enumerate(body.now):
        if index in body.pinned:
            continue
        way = [here - there for here, there in zip(x, centre)]
        far = max(sqrt(sum(part * part for part in way)), 12.0)
        gone = min(strength / far ** 2, most)
        for axis in range(3):
            x[axis] += way[axis] / far * gone
