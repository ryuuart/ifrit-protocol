"""Things made along the line: rails and a spine on a run of places, ties, columns, and the cars of a train."""

from itertools import pairwise
from math import hypot

import numpy as np

from sigil import curves, shapes, solids
from sigil.curves import Frame
from sigil.world import cuboid, cylinder, group, instances, material, model

from along_a_curve.ride import AHEAD, AT, LENGTH, PLACES, RIDE, STARTS, Run, beside

DOWN = 1.1                              # how far under the heart the rails are
GAUGE, RAIL = 1.24, 0.13                # from rail to rail, and how thick half of one is
UNDER, SPINE = 1.72, 0.30               # how far under the heart the spine is, and its radius
TIES = 1.25                             # from one tie to the next

RED = material("#d4122b", roughness=.34, clearcoat=.8, clearcoat_roughness=.08)
STEEL = material("#c6cad0", metallic=1, roughness=.2)
WHITE = material("#efede7", roughness=.5)
INK = material("#1b1b19", roughness=.38)
GREY = material("#8b8982", roughness=.6)

def turned(ways_x, ways_y) -> tuple:
    """The rotation that takes a body's x and y to two ways that are square to each other."""
    return Frame((0, 0, 0), tuple(ways_x), tuple(ways_y), tuple(np.cross(ways_x, ways_y))).rotation


def rail(run: Run, right, down, radius, sides=12):
    """A round bar along a run, so far to the right of it and under it as its own ups have those.

    A round bar looks alike however it is rolled, so a tube along a second curve serves. ``curves.sweep`` would make both rails and
    the spine of the one curve, but stands them only as the curve does by itself.
    """
    offset = run.points + right * run.sides - down * run.ups
    return curves.tube(curves.curve(offset.tolist(), closed=run.closed), radius, radial_segments=sides, segments=1)


BRACKET = solids.extrude(shapes.polygon([(-.72, -.06), (.72, -.06), (.72, .12), (.2, .62), (-.2, .62), (-.72, .12)], corner_radius=.04), .14, bevel_size=.02)


def ties(on, made=RED):
    """A bracket from both rails down to the spine at each of some places. It is drawn looking along the line."""
    return instances(model(BRACKET, material=made), np.array([beside(each, up=-DOWN) for each in on]),
                     rotation=np.array([turned(np.negative(each.right), each.up) for each in on]))


def track(run: Run, made=RED):
    """Rails, spine and ties along a run."""
    return [*(model(rail(run, side * GAUGE / 2, DOWN, RAIL), material=STEEL) for side in (-1, 1)),
            model(rail(run, 0, UNDER, SPINE, 16), material=made), ties(run.places(round(run.length / TIES)), made)]


def rods(pairs, radius, made):
    """A round rod from one point to another, for each of some pairs."""
    ends = np.array(pairs, float)
    along = ends[:, 1] - ends[:, 0]
    long = np.linalg.norm(along, axis=1)
    along /= long[:, None]
    across = np.cross(along, [.31, .17, .93])
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    thick = np.broadcast_to(radius, long.shape)
    return instances(cylinder(1, 1, material=made), ends.mean(1), rotation=np.array([turned(x, y) for x, y in zip(across, along)]),
                     scale=np.stack([thick, long, thick], 1))


def columns(run: Run, spacing=6.4):
    """What holds the track up: a post under the spine every so often, a braced pair where it is high, and legs to the loop."""
    posts, braces, feet = [], [], []
    for distance in np.arange(2, LENGTH, spacing):
        at = run.place(distance)
        x, y, z = beside(at, up=-UNDER - SPINE * .6)
        if at.up[1] < .25 or y < .5 or STARTS["Loop"] - 2 < distance < STARTS["Hill"] - 4:
            continue
        below = (np.hypot(PLACES[:, 0] - x, PLACES[:, 2] - z) < 1.9) & (PLACES[:, 1] < y - 1)
        if below.any():
            continue
        if y < 6.5:
            posts.append(((x, 0, z), (x, y, z)))
            feet.append((x, z))
            continue
        # Two legs apart across the track, which a rod joins and two cross at every 4.5 m or so.
        away = np.array([-at.forward[2], at.forward[0]])
        away /= hypot(*away)
        apart = lambda height: (.22 + .11 * (y - height)) * away
        levels = np.linspace(0, y, round(y / 4.6) + 1)
        for side in (-1, 1):
            foot, head = side * apart(0), side * apart(y)
            posts.append(((x + foot[0], 0, z + foot[1]), (x + head[0], y, z + head[1])))
            feet.append((x + foot[0], z + foot[1]))
        for low, high in pairwise(levels):
            one, other = apart(low), apart(high)
            braces += [((x - side * one[0], low, z - side * one[1]), (x + side * other[0], high, z + side * other[1])) for side in (-1, 1)]
            if low:
                braces.append(((x - one[0], low, z - one[1]), (x + one[0], low, z + one[1])))
    if not run.closed:
        return _standing(posts, braces, feet)
    # The loop is held by a pair of legs at each of its two sides, where it runs straight up and straight down.
    loop = np.flatnonzero((AT > STARTS["Loop"]) & (AT < STARTS["Hill"]))
    for picked, way in ((loop[AHEAD[loop, 1].argmax()], 1), (loop[AHEAD[loop, 1].argmin()], -1)):
        x, y, z = beside(run.place(AT[picked]), up=-UNDER)
        for deep in (-1, 1):
            foot = (x + 2.6 * way, z + 2.1 * deep)
            posts.append(((foot[0], 0, foot[1]), (x, y, z)))
            feet.append(foot)
        braces.append(((x + 1.3 * way, y / 2, z - 1.05), (x + 1.3 * way, y / 2, z + 1.05)))
    return _standing(posts, braces, feet)


def _standing(posts, braces, feet):
    """Posts, each on its foot, and what braces them."""
    return [rods(posts, .17, WHITE), rods(braces, .065, WHITE) if braces else None,
            instances(cylinder(.46, .2, material=INK), np.array([(x, .1, z) for x, z in feet]))]


# A car, about the heart of whoever sits in it: x is ahead, y up and z to the right.

HULL = solids.extrude(shapes.polygon([(-1.12, .72), (-1.12, -.02), (-.86, -.12), (.42, .06), (.86, .2), (1.2, .52), (1.16, .72)],
                                     corner_radius=.13), 1.24, bevel_size=.07, bevel_segments=4)
SEAT = solids.extrude(shapes.polygon([(-.13, .46), (-.2, -.5), (-.05, -.58), (.06, -.5), (.14, .3), (.5, .34), (.5, .46)], corner_radius=.07),
                      .46, bevel_size=.05, bevel_segments=3)
BAR = curves.tube(curves.curve([(.52, -.3, -.2), (.4, .06, -.2), (.3, .12, 0), (.4, .06, .2), (.52, -.3, .2)]), .035, radial_segments=8)
BOGIES = .72                            # how far ahead of the middle and behind it a car stands on the rails


def wheels():
    """The wheels of two bogies: one on each rail, one at its outer side and one under it."""
    at, facing, wide = [], [], []
    level, flat = turned((0, 1, 0), (0, 0, 1)), (0, 0, 0, 1)
    for x in (-BOGIES, BOGIES):
        for side in (-1, 1):
            z = side * GAUGE / 2
            at += [(x, -DOWN + RAIL + .15, z), (x, -DOWN, z + side * (RAIL + .11)), (x, -DOWN - RAIL - .1, z)]
            facing += [level, flat, level]
            wide += [(.15, .13, .15), (.11, .1, .11), (.1, .11, .1)]
    return instances(cylinder(1, 1, material=INK), np.array(at), rotation=np.array(facing), scale=np.array(wide))


def car(made, **placed):
    """One car, its hull in one paint, with four seats in two rows."""
    return group(
        model(HULL, position=(0, -.08, 0), material=made),
        [model(SEAT, position=(x, -.12, z), material=WHITE) for x in (-.6, .22) for z in (-.29, .29)],
        [model(BAR, position=(x, .0, z), material=STEEL) for x in (-.6, .22) for z in (-.29, .29)],
        cuboid(1.9, .12, .5, radius=.04, position=(0, -.76, 0), material=GREY),
        [cuboid(.34, .1, 1.5, radius=.04, position=(x, -.79, 0), material=GREY) for x in (-BOGIES, BOGIES)],
        cuboid(.6, .07, .07, position=(-1.3, -.74, 0), material=STEEL), wheels(), **placed)


def seated(distance, run: Run = RIDE) -> Frame:
    """Where a car is whose middle is so far along the line: on two places of the rails, so it is their chord."""
    front, back = run.place(distance + BOGIES), run.place(distance - BOGIES)
    one, other = np.array(beside(front, up=-DOWN)), np.array(beside(back, up=-DOWN))
    ahead = (one - other) / np.linalg.norm(one - other)
    up = np.add(front.up, back.up)
    up -= up @ ahead * ahead
    up /= np.linalg.norm(up)
    return Frame(tuple((one + other) / 2 + DOWN * up), tuple(ahead), tuple(up), tuple(np.cross(ahead, up)))
