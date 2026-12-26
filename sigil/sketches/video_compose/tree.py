"""A Joshua tree near by, as a lamp finds it at night.

An arm of it is one growing point that goes straight on until it flowers, and
forks there. Its leaves are blades as long as a forearm, which stand out on
all sides for as long as they are green, and then die where they are and hang
down, so an arm is green toward its end and shaggy below, and the trunk is shag
alone.
"""

from math import atan2, cos, hypot, pi, sin
from random import Random

from sigil import Graphics

GREEN, BROWN = ((0.045, 0.048, 0.012), (0.50, 0.42, 0.12)), ((0.040, 0.024, 0.008), (0.50, 0.33, 0.135))  # in the dark, and in the lamp
LAMP = 0.80 * pi  # which way the lamp is: down on the left

# Each arm by its places, as shares of the picture's height from the foot of the trunk, how thick it is at both ends,
# and the share of it that is dead. Those behind come first.
ARMS = [
    ([(0.02, -0.52), (0.10, -0.60), (0.155, -0.80)], 0.052, 0.040, 0.10),
    ([(-0.03, -0.34), (-0.14, -0.28), (-0.30, -0.235)], 0.045, 0.034, 0.05),
    ([(0.03, 0.06), (0.03, -0.25), (-0.02, -0.46), (-0.12, -0.61), (-0.17, -0.68)], 0.092, 0.052, 1.0),
    ([(-0.12, -0.58), (-0.22, -0.62), (-0.33, -0.60)], 0.046, 0.040, 0.12),
    ([(-0.13, -0.62), (-0.22, -0.76), (-0.36, -0.92), (-0.46, -1.06)], 0.055, 0.042, 0.10),
]


def joshua_tree(width: float, height: float) -> Graphics:
    pen, chance = Graphics(width, height), Random(8)
    pen.no_stroke()

    def blade(x: float, y: float, angle: float, long: float, wide: float, tones, share: float):
        """A leaf from its foot to its point. It is flat, so it takes the lamp's light by how square it lies to it."""
        light = share * (0.16 + 0.84 * abs(sin(angle - LAMP)) ** 1.5) * chance.uniform(0.45, 1.15)
        across, down = cos(angle), sin(angle)
        pen.fill(tuple(low + (high - low) * light for low, high in zip(*tones)))
        pen.polygon([(x - down * wide, y + across * wide), (x + across * long, y + down * long), (x + down * wide, y - across * wide)])

    def arm(places, first: float, last: float, dead: float):
        points = [(width * 0.60 + height * x, height * (1 + y)) for x, y in places]
        lengths = [hypot(u - x, v - y) for (x, y), (u, v) in zip(points, points[1:])]
        whole, gone = sum(lengths), 0.0
        leaves = []
        for (x, y), (u, v), length in zip(points, points[1:], lengths):
            along = atan2(v - y, u - x)
            for _ in range(int(length * (5.5 if dead < 1 else 7.5))):
                part = chance.random()
                share = (gone + part * length) / whole
                leaves.append((share, along, x + (u - x) * part, y + (v - y) * part))
            gone += length
        # The wood itself is all but black between the leaves.
        pen.fill((0.022, 0.016, 0.008))
        for share, _, x, y in leaves[::40]:
            pen.circle(x, y, height * (first + (last - first) * share) * (0.9 if share < dead else 0.45))
        for share, along, x, y in sorted(leaves):
            girth = height * (first + (last - first) * share)
            aside, toward = chance.uniform(-1, 1), chance.uniform(0, 1)
            foot = (x - sin(along) * aside * girth, y + cos(along) * aside * girth)
            # The side that is turned from the lamp has what light the ground gives back.
            lit = 0.32 + 0.68 * max(0.0, 0.55 - 0.75 * aside * sin(along - LAMP) + 0.25 * toward)
            if share < dead:
                way = along + pi - aside * chance.uniform(0.2, 0.7) + chance.uniform(-0.3, 0.3)
                blade(*foot, way, height * chance.uniform(0.035, 0.075), height * 0.0021, BROWN, lit)
            else:
                # Out to its side and on, the more forward the nearer the growing point; one that comes at the eye is short.
                way = along + aside * chance.uniform(0.8, 1.5) * (1.45 - 0.45 * share)
                blade(*foot, way, height * chance.uniform(0.75, 1.1) * (0.145 - 0.070 * toward), height * 0.0017, GREEN, lit)

    for stated in ARMS:
        arm(*stated)
    return pen

