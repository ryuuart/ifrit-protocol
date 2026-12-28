"""Things made along the line: rails and a spine on a run of places, ties, columns, and the cars of a train."""

from itertools import pairwise
from math import hypot

import numpy as np

from sigil import curves, shapes, solids
from sigil.curves import Frame
from sigil.world import cuboid, cylinder, group, instances, material, model

from along_a_curve.ride import AHEAD, AT, RIDE, STARTS, Run, beside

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


HEART, STEELWORK = 1.6, .6              # how near a post may come to the line of the hearts, and to the middle of the spine


def nearest(points, one, other):
    """How near a rod from one point to another comes to any of some points."""
    one, along = np.array(one, float), np.subtract(other, one)
    share = np.clip((points - one) @ along / (along @ along), 0, 1)
    return float(np.linalg.norm(points - one - share[:, None] * along, axis=1).min())


def columns(run: Run, spacing=6.0):
    """What holds the track up, a foot every so often: no part of it stands where the train goes.

    A post stands straight under the spine, and where it is high a braced pair does. Where the line comes by again beneath, the
    track is held from beside it, by an arm to a post outside the lower round, and a lower round is held by such a post too.
    """
    spine = run.points - UNDER * run.ups
    along = np.arange(len(spine)) * run.length / len(spine)

    def clear(rods, own):
        """Whether rods keep off the riders everywhere, and off the spine everywhere but at their own place."""
        apart = np.abs(along - own)
        elsewhere = spine[(np.minimum(apart, run.length - apart) if run.closed else apart) > 3]
        return all(nearest(run.points, *each) > HEART and nearest(elsewhere, *each) > STEELWORK for each in rods)

    posts, arms, braces = [], [], []
    loop = STARTS["Loop"] + 5, STARTS["Hill"] - 9
    stations = [run.place(distance) for distance in np.arange(2, run.length - 1, spacing) if not (run.closed and loop[0] < distance < loop[1])]
    owns = [distance for distance in np.arange(2, run.length - 1, spacing) if not (run.closed and loop[0] < distance < loop[1])]
    for at, own in sorted(zip(stations, owns), key=lambda each: -beside(each[0], up=-UNDER)[1]):
        x, y, z = held = beside(at, up=-UNDER)
        if y < .6:
            continue
        # By an arm to a post that stands already.
        near = [post for post in posts if len(post) == 3 and np.hypot(post[0][0] - x, post[0][2] - z) < 3.4 and post[1][1] > y]
        near = [((post[0][0], y, post[0][2]), held) for post in near]
        near = [arm for arm in near if clear([arm], own)]
        if near:
            arms.append(near[0])
            continue
        if at.up[1] > .25 and y > 6.5:
            legs, crossed = _pair(at, y)
            if clear([*legs, *crossed], own):
                posts += legs
                braces += crossed
                continue
        elif at.up[1] > .25 and clear([((x, 0, z), held)], own):
            posts.append(((x, 0, z), held))
            continue
        # Out to the side the spine is on, as far as it has to be for a post to pass what lies beneath.
        out = -np.array([at.up[0], at.up[2]])
        out /= max(hypot(*out), 1e-6)
        for reach in np.arange(1.2, 6, .3):
            foot = x + out[0] * reach, z + out[1] * reach
            post, arm = ((foot[0], 0, foot[1]), (foot[0], y + .3, foot[1])), ((foot[0], y, foot[1]), held)
            if clear([post, arm], own):
                posts.append((*post, "outside"))
                arms.append(arm)
                break
    if run.closed:
        posts += _loop_legs(run, clear)
    feet = [(post[0][0], post[0][2]) for post in posts]
    return _standing([post[:2] for post in posts], arms, braces, feet)


def _pair(at, y):
    """Two legs apart across the track, which a rod joins and two cross at every 4.5 m or so."""
    x, _, z = beside(at, up=-UNDER)
    away = np.array([-at.forward[2], at.forward[0]])
    away /= hypot(*away)
    apart = lambda height, side: (x + side * (.22 + .11 * (y - height)) * away[0], height, z + side * (.22 + .11 * (y - height)) * away[1])
    crossed = []
    for low, high in pairwise(np.linspace(0, y, round(y / 4.6) + 1)):
        crossed += [(apart(low, -side), apart(high, side)) for side in (-1, 1)]
        if low:
            crossed.append((apart(low, -1), apart(low, 1)))
    return [(apart(0, side), apart(y, side)) for side in (-1, 1)], crossed


def _loop_legs(run: Run, clear):
    """Two legs to each side of the loop, where it runs straight up and straight down, splayed until they pass the track at its foot."""
    within = np.flatnonzero((AT > STARTS["Loop"]) & (AT < STARTS["Hill"]))
    legs = []
    for picked, way in ((within[AHEAD[within, 1].argmax()], 1), (within[AHEAD[within, 1].argmin()], -1)):
        x, y, z = held = tuple((run.points[picked] - UNDER * run.ups[picked]).tolist())
        for deep in (-1, 1):
            tried = [((x + aside * way, 0, z + deep * apart), held) for apart in np.arange(2.4, 9, .3) for aside in (2.6, 3.4, 1.8)]
            legs += [leg for leg in tried if clear([leg], AT[picked])][:1]
    return legs


def _standing(posts, arms, braces, feet):
    """Posts, each on its foot, the arms that reach from them, and what braces them."""
    return [rods(posts, .17, WHITE), rods(arms, .13, WHITE) if arms else None, rods(braces, .065, WHITE) if braces else None,
            instances(cylinder(.46, .2, material=INK), np.array([(x, .1, z) for x, z in feet]))]


# A car, about the heart of whoever sits in it: x is ahead, y up and z to the right.

HULL = solids.extrude(shapes.polygon([(-1.12, .72), (-1.12, -.02), (-.86, -.12), (.42, .06), (.86, .2), (1.2, .52), (1.16, .72)],
                                     corner_radius=.13), 1.24, bevel_size=.07, bevel_segments=4)
SEAT = solids.extrude(shapes.polygon([(-.13, .46), (-.2, -.5), (-.05, -.58), (.06, -.5), (.14, .3), (.5, .34), (.5, .46)], corner_radius=.07),
                      .46, bevel_size=.05, bevel_segments=3)
BAR = curves.tube(curves.curve([(.52, -.3, -.2), (.4, .06, -.2), (.3, .12, 0), (.4, .06, .2), (.52, -.3, .2)]), .035, radial_segments=8)
HOOP = curves.tube(curves.curve([(.8, -.42, -.52), (.98, -.1, -.5), (1.1, .16, -.36), (1.13, .2, 0), (1.1, .16, .36), (.98, -.1, .5), (.8, -.42, .52)]), .045, radial_segments=12)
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
        model(HOOP, material=STEEL),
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
