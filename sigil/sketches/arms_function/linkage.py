"""A lamp of two balanced arms as lengths and turns: where its joints go, how far it reaches, and what holds it up.

Lengths are metres and turns radians. Seen from its side the lamp lies in one upright plane, that its post turns about y: x is out
from the post in it, and y is up from the socket that the post stands in.
"""

from functools import cache
from math import acos, asin, atan2, cos, degrees, dist, hypot, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Path, paths, shapes
from sigil.curves import Frame

LENGTH = 0.42                                   # of each arm, from pin to pin
POST = 0.11                                     # the lowest pin over the socket
OUT, UP = 0.104, 0.013                          # the pin of the yoke from that of the wrist
HORN, HOOK = 0.05, 0.16                         # a spring goes from so far over a pin to so far along the arm
BESIDE = (-0.036, -0.012), (-0.012, 0.036)      # from the pin of each arm to that of its second rod
BULB = 0.042                                    # the bulb under the pin of the yoke

GRAVITY = 9.81
HEAD, HIGH_ARM, LOW_ARM, ELBOW = 0.62, 0.21, 0.33, 0.07     # kilograms
FRICTION = 0.15                                 # newton metres that the pins of an arm hold by themselves

LIMITS = {"lower": (35, 125), "upper": (-75, 60), "elbow": (28, 172), "spigot": (-80, 80), "shade": (-70, 70)}     # degrees
FLOOR = 0.1                                     # the pin of the yoke is kept so far over the mouth of the socket, for the shade under it to clear the board
SWING = 340                                     # degrees that the post turns before its cord is taut


class Pose(NamedTuple):
    """The turns that are stated. Those of the two plates are not: each is what its arm leans, the other way."""

    post: float                                 # of the post in the scene, about y
    lower: float                                # of each arm from the level, about z
    upper: float
    spigot: float                               # about its own length, x
    shade: float                                # in the yoke, about z

    @property
    def elbow(self) -> float:
        """How far the elbow is open."""
        return pi - self.lower + self.upper


def solve(head, aim, foot) -> Pose:
    """The turns that put the pin of the yoke at ``head`` and have the lamp shine along ``aim``, from a post at ``foot``."""
    x, y, z = (end - start for end, start in zip(head, foot))
    post = atan2(-z, x)
    out, up = hypot(x, z) - OUT, y - POST - UP
    far = min(hypot(out, up), 2 * LENGTH - 1e-6)
    lower = atan2(up, out) + acos(far / (2 * LENGTH))           # both arms are of one length, so the triangle has two equal sides
    upper = atan2(up - LENGTH * sin(lower), out - LENGTH * cos(lower))
    x, y, z = (part / hypot(*aim) for part in aim)
    ahead, aside = x * cos(post) - z * sin(post), x * sin(post) + z * cos(post)
    return Pose(post, lower, upper, atan2(-aside, -y), asin(ahead))


def spare(pose: Pose) -> float:
    """By how many degrees the joint that is nearest to one of its limits is short of it, and under 0 by how many one is past it."""
    turned = {"lower": pose.lower, "upper": pose.upper, "elbow": pose.elbow, "spigot": pose.spigot, "shade": pose.shade}
    return min(min(degrees(turned[name]) - low, high - degrees(turned[name])) for name, (low, high) in LIMITS.items())


def within(pose: Pose) -> bool:
    """Whether every joint can turn so far."""
    return spare(pose) >= 0


# Which way a thing of a scene is turned. A thing answers where its points are in the scene and not that, so it is asked for four.

def stands(thing) -> Frame:
    """Where a thing is and which way it is turned, in the scene."""
    origin, *ends = (thing.to_global(point) for point in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    return Frame(origin, *(tuple(end - start for end, start in zip(each, origin)) for each in ends))


# Reach.

@cache
def edges() -> list[tuple[str, np.ndarray]]:
    """The way of the pin of the yoke round all that it reaches, a stretch for each limit that stops it there.

    The two leans say where it is, and no two pairs of them the same place, so round the outside of what the leans may be is round
    the outside of where it may be.
    """
    (low, high), (down, up), (folded, straight) = (LIMITS[name] for name in ("lower", "upper", "elbow"))
    leans = [(low, down, "lower arm down"), (180 - folded + down, down, "upper arm down"), (high, high + folded - 180, "elbow folded"),
             (high, up, "lower arm up"), (up + 180 - straight, up, "upper arm up"), (low, low + straight - 180, "elbow straight")]
    # The corners are in the order they are gone round in, each with the limit that is followed from it.
    names = ["upper arm down", "elbow folded", "lower arm back", "upper arm up", "elbow straight", "lower arm forward"]
    made = []
    for name, (start_low, start_up, _), (end_low, end_up, _) in zip(names, leans, leans[1:] + leans[:1]):
        lower, upper = (np.radians(np.linspace(start, end, 60)) for start, end in ((start_low, end_low), (start_up, end_up)))
        made.append((name, np.column_stack([LENGTH * (np.cos(lower) + np.cos(upper)) + OUT,
                                            POST + UP + LENGTH * (np.sin(lower) + np.sin(upper))])))
    return made


@cache
def section() -> Path:
    """What the pin of the yoke reaches at one side of the post, y down as a path has it, down to where it is kept over the socket."""
    return paths.intersect(shapes.polygon([(x, -y) for _, way in edges() for x, y in way]), shapes.xywh(0, -2, 2, 2 - FLOOR))


def swept() -> tuple[float, float]:
    """How large that section is, and what it takes up when the post is turned, in square and cubic metres."""
    points = [np.array(part.points(1e-4)) for part in section().subpaths()]
    area = moment = 0.0
    for part in points:
        x, y = part[:, 0], part[:, 1]
        next_x, next_y = np.roll(x, -1), np.roll(y, -1)
        crossed = x * next_y - next_x * y
        area, moment = area + crossed.sum() / 2, moment + ((x + next_x) * crossed).sum() / 6
    return abs(area), abs(moment) * tau * SWING / 360


# Balance. What an arm carries pulls it down by its moment, and a spring to a horn over its pin pulls it up.

class Load(NamedTuple):
    """What one arm has to hold: its moment when level, in newton metres. A spring is told that, and its horn and its hook."""

    level: float

    @property
    def stiffness(self) -> float:
        """What its springs pull together for each metre they are long, for the two moments to be one at every lean."""
        return self.level / (HORN * HOOK)

    def weight(self, lean, more=0.0):
        """The moment of the weight, with so many kilograms more in the head."""
        return (self.level + more * GRAVITY * LENGTH) * np.cos(lean)

    def pull(self, lean, free=0.0):
        """The moment of the springs. One that pulls by its whole length has no ``free`` length, at which it would not pull yet."""
        return self.stiffness * (stretched(lean) - free) * lever(lean)


UPPER = Load(GRAVITY * LENGTH * (HEAD + HIGH_ARM / 2))
LOWER = Load(GRAVITY * LENGTH * (HEAD + HIGH_ARM + ELBOW + LOW_ARM / 2))


def lever(lean):
    """How far off the pin the line of a spring goes by."""
    return HORN * HOOK * np.cos(lean) / stretched(lean)


def stretched(lean):
    """How long a spring is, from its horn to its hook."""
    return np.sqrt(HORN ** 2 + HOOK ** 2 - 2 * HORN * HOOK * np.sin(lean))


def let_go(load: Load, lean: float, seconds: float, more=0.0, free=0.0) -> np.ndarray:
    """An arm's leans from when a hand leaves it, sixty a second: it creeps while what is left over is more than friction holds."""
    leans, low = [lean], radians(LIMITS["upper"][0])
    for _ in range(round(60 * seconds)):
        left = float(load.pull(lean, free) - load.weight(lean, more))
        lean = max(low, lean + (max(left - FRICTION, 0) + min(left + FRICTION, 0)) * 4.5 / 60)
        leans.append(lean)
    return np.array(leans)


# The board, and what the lamp reads on it.

TILT, SHEET = radians(10), (0.841, 0.594)       # how far the board leans to the reader, and the size of what is on it
MIDDLE = 0.05, 0.03                             # of the sheet on the board


def on_paper(u: float, v: float, over: float = 0.0) -> tuple[float, float, float]:
    """A place of the sheet in the scene: so far right of its middle and so far down it, and so far off it."""
    y, z = 0.0115 + over, v + MIDDLE[1]
    return MIDDLE[0] + u, y * cos(TILT) - z * sin(TILT), y * sin(TILT) + z * cos(TILT)


def met(start, way) -> tuple[float, float]:
    """Where on the sheet a line from a place of the scene ends, as right and down from the middle."""
    lift = lambda point: point[1] * cos(TILT) + point[2] * sin(TILT)
    along = (0.0115 - lift(start)) / lift(way)
    x, y, z = (from_ + along * part for from_, part in zip(start, way))
    return x - MIDDLE[0], z * cos(TILT) - y * sin(TILT) - MIDDLE[1]


def lux(lumens: float, bulb, spot) -> float:
    """What a lamp that would give so many lumens all round gives a place of the sheet."""
    way = [end - start for start, end in zip(bulb, spot)]
    facing = abs(way[1] * cos(TILT) + way[2] * sin(TILT)) / hypot(*way)
    return lumens / (4 * pi) / dist(bulb, spot) ** 2 * facing
