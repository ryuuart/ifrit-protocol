"""Things dealt along a curve: by count and by spacing, over a part of it and backwards, rolled in their frames, and a part that grows."""

from math import cos, pi, radians, sin

import numpy as np

from sigil import curves, kit, solids
from sigil.signals import computed
from sigil.world import camera, group, instances, model

from along_a_curve.hero import lit, paper
from along_a_curve.look import shown
from along_a_curve.ride import Run, beside
from along_a_curve.track import BRACKET, DOWN, GAUGE, INK, RAIL, RED, SPINE, STEEL, UNDER, WHITE, columns, rods, turned

# A dart, its nose along x as a place's own is.
DART = solids.lathe([(0, .72), (.07, .5), (.12, .1), (.2, -.4), (.09, -.5), (0, -.42)], segments=24)
NOSE = (.5, -.5, -.5, .5)               # the rotation that takes a body's y to x
WAVE = curves.curve([(x, .75 * sin(x * .8), .5 * cos(x * .8)) for x in np.linspace(-5.2, 5.2, 15)], upright=True)
DEALS = {
    "By how many": ("curves.along(line, 9)", {"count": 9}, "Nine, from the one end to the other."),
    "By how far apart": ("curves.along(line, spacing=2.2)", {"spacing": 2.2}, "One every 2.2, and what is left over is left at the end."),
    "Over a part of it": ("curves.along(line, 9, start=\"30%\", end=\"70%\")", {"count": 9, "start": "30%", "end": "70%"}, "As many, in the middle two fifths."),
    "From the end": ("curves.along(line, 9, start=\"100%\", end=\"0%\")", {"count": 9, "start": "100%", "end": "0%"}, "The first is in red. It is at the end, and still points the way the line runs."),
}


def dealt(said):
    places = curves.along(WAVE, **said)
    darts = [group(model(DART, rotation=NOSE, material=RED if index == 0 else INK), position=place.position, rotation=place.rotation,
                   scale=1.15) for index, place in enumerate(places)]
    return shown(lit(model(curves.tube(WAVE, .045), material=STEEL), darts, paper(-1.9, .3), camera((-2.5, 4.5, 14), (0, -.3, 0), fov="24deg")), 170)


def deals():
    return kit.comparison(kit.figure(dealt(said), label=name, code=code, caption=caption) for name, (code, said, caption) in DEALS.items())


GATES, ROLL = 19, radians(11)
ROUND = curves.curve([(x, 1.5 * sin(x * .22), -3.2 * (1 - cos(x * .2))) for x in np.linspace(0, 23, 24)], upright=True)
GATE = [((-.95, -.95), (.95, -.95)), ((.95, -.95), (.95, .95)), ((.95, .95), (-.95, .95)), ((-.95, .95), (-.95, -.95))]


def gates(time):
    """Square gates down a bend, each rolled further in its own frame than the last, and a dart that flies through them."""
    stood = []
    for index, place in enumerate(curves.along(ROUND, GATES, start="3%", end="97%")):
        # A roll in the frame is a turn of what stands in it about its own x, which is along the line.
        square = rods([((0, y, z), (0, up, side)) for (z, y), (side, up) in GATE], .05, RED if index == 0 else WHITE)
        stood.append(group(group(square, rotation=(index * ROLL, 0, 0)), position=place.position, rotation=place.rotation))
    at = computed(lambda: curves.on_curve(ROUND, ROUND.length() * (.09 * time() % 1)))
    flown = group(model(DART, rotation=NOSE, material=INK), scale=1.8, position=computed(lambda: at().position), rotation=computed(lambda: at().rotation))
    return shown(lit(model(curves.tube(ROUND, .05), material=STEEL), stood, flown, paper(-3.2, .5), camera((-5.2, 3.2, 6.6), (7.6, -.35, -2.2), fov="29deg")), 400)


def _laid():
    """A piece of track that climbs out of a bend, and its bank."""
    around = np.linspace(0, 1, 160)
    turn = -.2 + 3.9 * around
    line = np.stack([9 * np.sin(turn) * (1 + .15 * around), 2.6 + 3.2 * around ** 2, 7 * np.cos(turn)], 1)
    many = curves.curve(line.tolist())
    line = np.array([place.position for place in curves.along(many, 160)])
    lean = np.radians(48) * np.sin(pi * around) ** .7
    out = line * (1, 0, 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    return Run(line, np.cos(lean)[:, None] * (0, 1, 0) - np.sin(lean)[:, None] * out)


LAID = _laid()
SECONDS = 9                             # of one laying


def laid(share, height):
    """Track that is laid as far as a share of the way: the spine first, then the rails, then a tie wherever both have come to."""
    until = lambda late: computed(lambda: f"{max(.4, 100 * min(1, share() - late)):.2f}%")
    offset = lambda right, down: curves.curve((LAID.points + right * LAID.sides - down * LAID.ups).tolist())
    lines = [(offset(0, UNDER), SPINE, 0, RED, 16), *((offset(side * GAUGE / 2, DOWN), RAIL, .14, STEEL, 12) for side in (-1, 1))]
    bodies = [model(computed(lambda line=line, radius=radius, end=until(late), sides=sides: curves.tube(line, radius, end=end(), radial_segments=sides, segments=1)), material=made)
              for line, radius, late, made, sides in lines]
    places = LAID.places(44)
    at = np.array([beside(place, up=-DOWN) for place in places])
    facing = np.array([turned(np.negative(place.right), place.up) for place in places])
    there = computed(lambda: np.array([1.0 if index / 43 < share() - .17 else 0.001 for index in range(44)]))
    return shown(lit(*bodies, instances(model(BRACKET, material=RED), at, rotation=facing, scale=there), *columns(LAID, 5), paper(0, .6),
                     camera((-9, 14, 25), (1.2, 2.1, -.2), fov="25deg")), height)


def laying(time):
    """The track being laid, over and over, and three moments of it that stand still."""
    going = computed(lambda: min(1.2, (time() / SECONDS) % 1 * 1.5))
    stills = [kit.figure(laid(lambda share=share: share, 110), label=f"end=\"{share:.0%}\"") for share in (.3, .6, .9)]
    return kit.figure(laid(going, 258), kit.comparison(stills))
