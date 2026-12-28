"""The square that every camera of the sheet stands in, in metres: a range over ten arches, a wall that is only arches, a tower, a lemon tree.

It is built by rule. The bands in the ground are four metres apart and every arch 3.6 from the next, so a length can be counted in any picture
of it. The sun stands low behind the west wall and comes through its arches.
"""

from collections.abc import Callable, Collection, Mapping, Sequence
from functools import cache
from math import cos, pi, sin, tau

import numpy as np

from sigil import curves
from sigil.signals import computed
from sigil.world import Mesh, directional_light, environment, instances, lumens, material, model, plane, point_light, sphere, texture

from scene_through_a_camera import drawings
from scene_through_a_camera.drawings import SUN_WAY, rgb
from scene_through_a_camera.masonry import Form, along_x, arcade, block, joined, many, pierced, rod, sheets, turned

BAY, SPRING, RADIUS = 3.6, 2.9, 1.35            # from one arch to the next, how high it stands before it turns, and half its width
ARCH = SPRING + RADIUS                          # how high an arch is
NORTH, SOUTH, WEST, EAST = -16.0, 16.3, -18.0, 18.0     # where the face of each side stands
FLOOR, EAVES, WALL, WILD, WING = 5.1, 9.4, 4.8, 5.2, 7.2     # the upper floor, the eaves, the west wall, the south one and the east wing
TREE, TREE_HIGH = (-7.2, 0.0), 2.9
TOWER, TOWER_WIDE, SHAFT, TOWER_HIGH = (-3.6, -24.5), 4.4, 19.0, 28.0
BALLS, BALL_AT, BALL = np.arange(-14.0, 15, 4), 4.5, 0.42
WINDOWS = [((bay + 0.5) * BAY - 0.5, (bay + 0.5) * BAY + 0.5, 6.05, 7.95) for bay in range(10)]
DOOR = 10.0                                     # along the east wing, from its north end

LUX, WHITE, EXPOSURE = 122_000, 17_000, 0.060    # the sun on a face square to it, what the panorama's white stands for, and how it is exposed

# The wire hangs from seven hooks, and comes back to where it began.
WIRE = curves.curve([(-16.9, 4.7, -9), (-8, 4.35, -4), (0, 5.7, -1.5), (8, 4.3, -5), (16.9, 6, -10), (6, 4.7, -13), (-6, 4.7, -13)], closed=True)
BULBS, RUN, LAP = 90, 0.28, 14.0                # how many bulbs, the share of the wire that is lit, and the seconds a run takes round it
TAIL, HEAD = rgb("#ff8a2e") / 255, rgb("#3fc4b4") / 255


# What it is built of, a form for each finish.

@cache
def forms() -> dict[str, Form]:
    """Everything in the square that stands still, by what it wears."""
    made: dict[str, list[Form]] = {}

    def put(finish: str, *forms: Form) -> None:
        made.setdefault(finish, []).extend(forms)

    # The range at the north: arches below, windows over them, and a loggia five metres deep.
    lower = arcade(10, BAY, 0, FLOOR, SPRING, RADIUS, 0.6)
    upper = pierced(36, FLOOR, EAVES, WINDOWS, 0.3)
    put("ochre", joined(lower, upper).drawn(along_x, 0, 36, 0, EAVES).moved(WEST, 0, NORTH))
    put("recess", sheets([(WEST, 0, NORTH - 5.6), (EAST, 0, NORTH - 5.6), (EAST, FLOOR, NORTH - 5.6), (WEST, FLOOR, NORTH - 5.6)]))
    put("shaded", block(0, FLOOR, NORTH - 3.2, 36, 0.3, 5),
        *(block(WEST + bay * BAY, 4.35, NORTH - 3.1, 0.34, 0.75, 5) for bay in range(1, 10)))
    put("plain", block(WEST + 0.3, 0, NORTH - 3.1, 0.6, EAVES, 5), block(EAST - 0.3, 4.3, NORTH - 3.1, 0.6, EAVES - 4.3, 5), block(0, 0, NORTH - 5.9, 36, EAVES, 0.5))
    put("glass", *(sheets([(WEST + left, sill, NORTH - 0.24), (WEST + right, sill, NORTH - 0.24), (WEST + right, head, NORTH - 0.24), (WEST + left, head, NORTH - 0.24)])
                   for left, right, sill, head in WINDOWS))
    for place, (left, right, sill, head) in enumerate(WINDOWS):
        middle = WEST + (left + right) / 2
        put("stone", block(middle, sill - 0.12, NORTH + 0.1, 1.24, 0.12, 0.28), block(middle, head, NORTH + 0.03, 1.2, 0.14, 0.12))
        put("frames", block(middle, sill, NORTH - 0.2, 0.05, head - sill, 0.05), block(middle, sill + 1.25, NORTH - 0.2, 1, 0.05, 0.05))
        for side in (-1, 1):
            # Each leaf hangs at the edge of its window: laid back on the wall, closed, or left half open.
            leaf = block(0, 0, 0, 0.5, head - sill, 0.05).moved(side * 0.25)
            if place in (3, 8):
                leaf = leaf.moved(-side * 0.5)
            hinged = leaf.moved(0, 0, 0, side * {5: 0.95}.get(place, 0.0))
            put("shutters", hinged.moved(middle + side * 0.5, sill, NORTH + 0.07))
    trim = [block(0, FLOOR - 0.06, NORTH + 0.05, 36.2, 0.26, 0.2), block(0, EAVES - 0.42, NORTH + 0.09, 36.3, 0.12, 0.22), block(0, EAVES - 0.1, NORTH + 0.2, 36.5, 0.16, 0.62)]
    trim += [block(x, EAVES - 0.3, NORTH + 0.19, 0.16, 0.2, 0.42) for x in np.arange(WEST + 0.3, EAST, 0.6)]
    put("stone", *trim, *archivolts(10, WEST, NORTH))
    put("tiles", roof(36.6, 7.2, 1.9).moved(0, EAVES + 0.06, NORTH + 0.62))
    put("plain", gable(36, 5.9, EAVES, 1.72).moved(0, 0, NORTH - 0.1))

    # The west: a wall that is only arches, open both ways.
    put("rose", arcade(9, BAY, 0, WALL, SPRING, RADIUS, 0.7).drawn(along_x, 0, 9 * BAY, 0, WALL).moved(WEST, 0, 16.2, pi / 2))
    put("stone", block(WEST - 0.35, WALL, 0, 1.0, 0.16, 32.8), *archivolts(9, 0, 0, thick=0.7, moved=lambda form: form.moved(WEST, 0, 16.2, pi / 2)))
    put("tiles", roof(32.8, 0.62, 0.2).moved(0, 0, 0, pi / 2).moved(WEST + 0.2, WALL + 0.16, 0), roof(32.8, 0.62, 0.2).moved(0, 0, 0, -pi / 2).moved(WEST - 0.9, WALL + 0.16, 0))

    # The south: the wall that a camera may stand behind.
    put("wild", arcade(10, BAY, 0, WILD, SPRING, RADIUS, 0.6).drawn(along_x, 0, 36, 0, WILD).moved(EAST, 0, SOUTH, pi))
    put("wild stone", block(0, WILD, SOUTH + 0.3, 36.2, 0.18, 0.9), *archivolts(10, 0, 0, moved=lambda form: form.moved(EAST, 0, SOUTH, pi)))

    # The east wing takes the shadows.
    openings = [(1.6, 2.5, 1.2, 2.7), (5.2, 6.1, 1.2, 2.7), (DOOR - 0.75, DOOR + 0.75, 0.12, 2.75), (15.2, 16.1, 1.2, 2.7), (19.6, 20.5, 1.2, 2.7), (24.0, 24.9, 1.2, 2.7), (28.4, 29.3, 1.2, 2.7)]
    high = [(left, right, 4.55, 6.0) for left, right in ((1.6, 2.5), (5.2, 6.1), (DOOR - 0.45, DOOR + 0.45), (15.2, 16.1), (19.6, 20.5), (24.0, 24.9), (28.4, 29.3))]
    wing = joined(pierced(31, 0, 3.9, openings, 0.28), pierced(31, 3.9, WING, high, 0.28)).drawn(along_x, 0, 31, 0, WING)

    def at_the_wing(form: Form) -> Form:
        return form.moved(EAST, 0, NORTH, -pi / 2)

    put("salmon", at_the_wing(wing))
    put("plain", at_the_wing(block(15.5, 0, -3.3, 31, WING, 5.8)))
    for left, right, sill, head in [*openings, *high]:
        middle, across = (left + right) / 2, right - left
        door = sill < 1
        put("stone", at_the_wing(block(middle, head, 0.03, across + 0.3, 0.16, 0.14)), at_the_wing(block(middle, sill - 0.12, 0.08, across + 0.24, 0.12, 0.26)))
        if door:
            put("stone", *(at_the_wing(block(middle + side * (across / 2 + 0.09), 0, 0.03, 0.18, head, 0.14)) for side in (-1, 1)))
            put("door", at_the_wing(block(middle, sill, -0.22, across, head - sill, 0.1)), *(at_the_wing(block(middle + x, y, -0.15, 0.52, 0.72, 0.08)) for x in (-0.36, 0.36) for y in (0.3, 1.15, 2.0)))
        else:
            put("glass", at_the_wing(sheets([(left, sill, -0.22), (right, sill, -0.22), (right, head, -0.22), (left, head, -0.22)])))
            put("frames", at_the_wing(block(middle, sill, -0.18, 0.05, head - sill, 0.05)), at_the_wing(block(middle, sill + (head - sill) * 0.64, -0.18, across, 0.05, 0.05)))
            if head < 4:
                put("iron", *(at_the_wing(rod((left + across * bar / 6, sill, -0.05), (left + across * bar / 6, head, -0.05), 0.013)) for bar in range(1, 6)))
            else:
                for side in (-1, 1):
                    put("shutters", at_the_wing(block(middle + side * (across / 2 + 0.24), sill, 0.05, 0.46, head - sill, 0.05)))
    put("stone", at_the_wing(block(15.5, 3.82, 0.04, 31.1, 0.16, 0.14)), at_the_wing(block(15.5, WING - 0.12, 0.16, 31.4, 0.16, 0.5)), at_the_wing(block(15.5, 0, 0.02, 31, 0.42, 0.1)))
    put("tiles", at_the_wing(roof(31.6, 6.6, 1.75).moved(15.5, WING + 0.04, 0.5)))
    put("plain", at_the_wing(gable(31, 6.0, WING, 1.6).moved(15.5, 0, -0.1)))

    # The tower.
    x, z = TOWER
    for turn in range(4):
        side = sheets([(-TOWER_WIDE / 2, 0, TOWER_WIDE / 2), (TOWER_WIDE / 2, 0, TOWER_WIDE / 2), (TOWER_WIDE / 2, SHAFT, TOWER_WIDE / 2), (-TOWER_WIDE / 2, SHAFT, TOWER_WIDE / 2)])
        put("brick", side.moved(x, 0, z, turn * pi / 2))
        belfry = arcade(1, 4.2, 0, 4.4, 2.05, 1.15, 0.55)
        put("brick", belfry.drawn(along_x, 0, 4.4, -14.6, 4.4).moved(-2.1, 19.5, 2.1).moved(x, 0, z, turn * pi / 2))
        put("stone", *(form.moved(x, 0, z, turn * pi / 2) for form in archivolts(1, 0, 0, bay=4.2, spring=2.05, radius=1.15, thick=0.55, moved=lambda form: form.moved(-2.1, 19.5, 2.1))))
        put("dark", *(block(at, y, TOWER_WIDE / 2 - 0.02, 0.34, 1.3, 0.1).moved(x, 0, z, turn * pi / 2) for at, y in ((0, 3.6), (0, 9.2), (0, 13.6) if turn else (0, 12.9))))
    put("stone", *(block(x, y, z, TOWER_WIDE + 0.24, high, TOWER_WIDE + 0.24) for y, high in ((6.6, 0.22), (12.4, 0.22))), block(x, SHAFT, z, 5.2, 0.22, 5.2), block(x, SHAFT + 0.22, z, 5.6, 0.28, 5.6),
        block(x, 23.9, z, 4.7, 0.2, 4.7), block(x, 24.1, z, 5.3, 0.3, 5.3), turned([(0, 0.62), (0.22, 0.44), (0.3, 0.22), (0.2, 0.04), (0.08, 0), (0.08, -0.4), (0, -0.4)], 20).moved(x, TOWER_HIGH - 0.1, z))
    apex = [turned([(3.5, 0), (0.05, TOWER_HIGH - 24.4)], 4)]
    put("roof", *(form.moved(x, 24.4, z, pi / 4) for form in apex))
    put("bronze", turned([(0, 1.05), (0.22, 1.0), (0.3, 0.78), (0.36, 0.36), (0.55, 0.05), (0.58, 0), (0.5, 0), (0, 0.5)], 24).moved(x, 20.9, z))
    put("clock", sheets([(x - 1.3, 14.7, z + TOWER_WIDE / 2 + 0.1), (x + 1.3, 14.7, z + TOWER_WIDE / 2 + 0.1), (x + 1.3, 17.3, z + TOWER_WIDE / 2 + 0.1), (x - 1.3, 17.3, z + TOWER_WIDE / 2 + 0.1)]))

    # What stands in the middle.
    put("pots", turned([(0, 0.74), (0.45, 0.74), (0.47, 0.8), (0.56, 0.8), (0.58, 0.72), (0.56, 0.62), (0.5, 0.6), (0.47, 0.42), (0.49, 0.38), (0.46, 0.35), (0.37, 0.07), (0.4, 0), (0, 0)], 48).moved(TREE[0], 0, TREE[1]))
    put("trunk", rod((TREE[0], 0.7, TREE[1]), (TREE[0] + 0.03, 1.3, TREE[1]), 0.05), rod((TREE[0] + 0.028, 1.22, TREE[1]), (TREE[0] - 0.02, 1.8, TREE[1] + 0.02), 0.045),
        *(rod((TREE[0], 1.55, TREE[1]), (TREE[0] + 0.45 * cos(turn), 2.15, TREE[1] + 0.45 * sin(turn)), 0.018) for turn in np.arange(6) * tau / 6))
    leaves, fruit = crown()
    put("leaves", leaves.moved(TREE[0], 0, TREE[1]))
    # The leaves are apart enough to be seen through, and each would shade the next. What is dark among them, and what throws the shadow of them all, is one body.
    put("core", turned([(0.6 * sin(turn), -0.56 * cos(turn)) for turn in np.linspace(pi, 0, 17)], 24).moved(TREE[0], (leaves.points[:, 1].max() + leaves.points[:, 1].min()) / 2, TREE[1]))
    put("lemons", fruit.moved(TREE[0], 0, TREE[1]))
    # A few have dropped, and lie where they rolled to.
    fallen = np.array([(1.05, 0.62), (0.42, 1.18), (1.62, 0.30), (-0.75, 1.02), (0.98, 1.72), (-1.30, -0.45), (2.35, 1.05)])
    put("lemons", many(lemon(), np.column_stack([fallen[:, 0] + TREE[0], np.full(7, 0.055), fallen[:, 1] + TREE[1]]), np.array([(pi / 2, 0.9 * place, 0) for place in range(7)]), np.full(7, 1.2)))
    ball = turned([(BALL * sin(turn), BALL * (1 - cos(turn))) for turn in np.linspace(pi, 0, 25)], 44)
    put("balls", *(ball.moved(at, 0, BALL_AT) for at in BALLS))
    put("iron", *(rod((px, py, pz), (px + dx, py, pz + dz), 0.02) for px, py, pz, dx, dz in ((WEST, 4.7, -9, 1.1, 0), (EAST, 6.0, -10, -1.1, 0))),
        rod((LAMP[0], LAMP[1] + 0.32, LAMP[2]), (LAMP[0], FLOOR, LAMP[2]), 0.015), turned([(0, 0.34), (0.06, 0.3), (0.2, 0.2), (0.21, 0.18), (0, 0.18)], 6).moved(*LAMP))
    put("flame", turned([(0, 0.18), (0.13, 0.17), (0.1, -0.06), (0, -0.07)], 6).moved(*LAMP))
    return {finish: joined(each) for finish, each in made.items()}


def archivolts(bays: int, x: float, z: float, *, bay: float = BAY, spring: float = SPRING, radius: float = RADIUS, thick: float = 0.6, moved=lambda form: form) -> list[Form]:
    """The moulding round each arch, and the block on each pier that it springs from."""
    out, stand, made = 0.2, 0.05, []
    turns = np.linspace(pi, 0, 19)
    for place in range(bays):
        middle, face, edge, turned_out = x + (place + 0.5) * bay, [], [], []
        for one, other in zip(turns, turns[1:]):
            inner, outer = [[(middle + reach * cos(turn), spring + reach * sin(turn)) for turn in (one, other)] for reach in (radius, radius + out)]
            face.append([(*inner[0], z + stand), (*inner[1], z + stand), (*outer[1], z + stand), (*outer[0], z + stand)])
            edge.append([(*outer[0], z + stand), (*outer[1], z + stand), (*outer[1], z), (*outer[0], z)])
            turned_out.append([(cos(one), sin(one), 0), (cos(other), sin(other), 0)] + [(cos(other), sin(other), 0), (cos(one), sin(one), 0)])
        made += [sheets(face), sheets(edge, np.array(turned_out))]
    for place in range(bays + 1):
        reach = bay / 2 - radius
        left, right = (max(place * bay - reach, 0), min(place * bay + reach, bays * bay))
        made.append(block(x + (left + right) / 2, spring - 0.2, z - thick / 2, right - left + 0.12, 0.2, thick + 0.16))
        made.append(block(x + (left + right) / 2, 0, z - thick / 2, right - left + 0.1, 0.34, thick + 0.12))
    return [moved(form) for form in made]


def gable(length: float, run: float, foot: float, rise: float) -> Form:
    """What closes a roof of one slope: the two ends under it, and the wall behind."""
    half, low = length / 2, foot + 0.05
    return sheets([[(half, low, 0), (half, low, -run), (half, low + rise, -run), (half, low, 0)], [(-half, low, -run), (-half, low, 0), (-half, low, 0), (-half, low + rise, -run)],
                   [(half, low, -run), (-half, low, -run), (-half, low + rise, -run), (half, low + rise, -run)]])


def roof(length: float, run: float, rise: float) -> Form:
    """Rows of half round tiles that come down toward z = 0, a colour to each row."""
    wide = 0.24
    rows, turns = round(length / wide), np.linspace(0, pi, 7)
    ring = np.array([(cos(turn) * wide * 0.52, sin(turn) * 0.1) for turn in turns])
    steps = max(1, round(run / 0.45))
    corners, normals, places = [], [], []
    chance = np.random.default_rng(5)
    for row in range(rows):
        x = -length / 2 + (row + 0.5) * length / rows
        for step in range(steps):
            near, far = step / steps, (step + 1) / steps
            lift, dip, lot = 0.045, 0.0, chance.random()
            for (ax, ay), (bx, by), one, other in zip(ring, ring[1:], turns, turns[1:]):
                corners.append([(x + ax, ay + near * rise + lift, -near * run), (x + ax, ay + far * rise + dip, -far * run), (x + bx, by + far * rise + dip, -far * run), (x + bx, by + near * rise + lift, -near * run)])
                normals.append([(cos(one), sin(one), 0.2), (cos(one), sin(one), 0.2), (cos(other), sin(other), 0.2), (cos(other), sin(other), 0.2)])
                places += [(lot, 0.5)] * 4
    bed = sheets([(-length / 2, 0, 0), (length / 2, 0, 0), (length / 2, rise, -run), (-length / 2, rise, -run)])
    made = sheets(corners, np.array(normals))
    lying = joined(Form(made.points, made.normals, np.array(places), made.triangles), Form(bed.points, bed.normals, np.full((4, 2), (0.02, 0.5)), bed.triangles))
    return lying


def lemon() -> Form:
    return turned([(0, 0.075), (0.012, 0.068), (0.034, 0.045), (0.046, 0.01), (0.046, -0.01), (0.034, -0.045), (0.012, -0.066), (0, -0.07)], 14)


def crown() -> tuple[Form, Form]:
    """The leaves of the lemon tree, folded along the middle and lit as the ball they make, and what hangs among them."""
    chance, count = np.random.default_rng(2), 4400
    ways = chance.normal(size=(count, 3))
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    lumps = 1 + 0.10 * np.sin(3.1 * ways[:, 0] + 1) * np.cos(2.7 * ways[:, 1]) + 0.07 * np.sin(5 * ways[:, 2] + 2 * ways[:, 0])
    deep = 0.66 + 0.34 * chance.random(count) ** 0.6
    places = ways * (0.70 * lumps * deep)[:, None] * (1.02, 0.96, 1.02)
    leaf = sheets([[(0, low, dip), (side * wide, low, dip + wide * 0.35), (side * wider, high, rise + wider * 0.35), (0, high, rise)][::side]
                   for side in (1, -1) for low, high, wide, wider, dip, rise in ((0, 0.07, 0.006, 0.034, 0, 0.004), (0.07, 0.165, 0.034, 0.002, 0.004, -0.012))])
    turns = np.column_stack([chance.uniform(-1.3, 1.3, count), chance.uniform(0, tau, count), chance.uniform(-1.1, 1.1, count)])
    leaves = many(leaf, places, turns, chance.uniform(0.6, 1.1, count))
    size = len(leaf.points)
    shade = np.clip(chance.random(count) * 0.55 + (deep - 0.66) * 1.35, 0, 0.98)
    out = np.repeat(ways, size, axis=0) * 0.75 + leaves.normals * 0.45
    leaves = Form(leaves.points, out / np.linalg.norm(out, axis=1)[:, None], np.column_stack([np.repeat(shade, size), np.full(count * size, 0.5)]), leaves.triangles)
    leaves = leaves.moved(0, TREE_HIGH - leaves.points[:, 1].max(), 0)
    ways = chance.normal(size=(30, 3)) * (1, 0.8, 1) - (0, 0.25, 0)
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    middle = leaves.points[:, 1].mean()
    return leaves, many(lemon(), ways * 0.74 + (0, middle - 0.02, 0), chance.uniform(-0.5, 0.5, (30, 3)), np.full(30, 1.15))


LAMP = (WEST + 2.5 * BAY, 3.35, NORTH - 2.6)    # the lantern that hangs in the third bay of the loggia


# What each of them wears.

def _walls() -> dict:
    ochre = drawings.rained(36, EAVES, "#ebcb98", [(left - 0.1, right + 0.1, sill - 0.12) for left, right, sill, _ in WINDOWS], 61)
    rose = drawings.rained(9 * BAY, WALL, "#dca88a", [], 71, 48)
    wild = drawings.rained(36, WILD, "#e2bd8c", [], 81, 48)
    salmon = drawings.rained(31, WING, "#dd9f80", [(left - 0.12, right + 0.12, sill - 0.12) for left, right, sill in ((1.6, 2.5, 4.55), (5.2, 6.1, 4.55), (9.55, 10.45, 4.55), (15.2, 16.1, 4.55), (19.6, 20.5, 4.55), (24, 24.9, 4.55), (28.4, 29.3, 4.55), (1.6, 2.5, 1.2), (5.2, 6.1, 1.2), (15.2, 16.1, 1.2), (19.6, 20.5, 1.2), (24, 24.9, 1.2), (28.4, 29.3, 1.2))], 91, 56)
    brick = drawings.tower_brick()
    return {name: material(color_texture=color, roughness_texture=rough) for name, (color, rough) in
            {"ochre": ochre, "rose": rose, "wild": wild, "salmon": salmon, "brick": brick}.items()}


def _rows() -> drawings.Image:
    chance = np.random.default_rng(9)
    tones = np.array([rgb(tone) for tone in ("#8f4a33", "#b4603f", "#c4744e", "#a4553b", "#cf8a5f", "#b96a48", "#9c5a44", "#c97f58")])
    return drawings.picture((tones[chance.integers(0, 8, 64)] * chance.uniform(0.9, 1.08, (64, 1))).repeat(4, 0)[None].repeat(4, 0))


COLOURS = _walls() | {
    "recess": material(color_texture=drawings.recess(), roughness=0.95, specular=0),
    "shaded": material("#5d4634", roughness=1, specular=0), "plain": material("#d6ab80", roughness=0.95),
    "stone": material("#ddd3c0", roughness=0.85), "wild stone": material("#ddd3c0", roughness=0.85),
    "glass": material("#2a3338", roughness=0.08), "frames": material("#d8d0c0", roughness=0.6), "iron": material("#1d1c1d", roughness=0.5, metallic=0.4),
    "shutters": material(color_texture=drawings.slats(), roughness=0.6), "door": material("#4c6a5e", roughness=0.5), "flame": material("#ffd9a0", unlit=True), "dark": material("#1e1714", roughness=1),
    "tiles": material(color_texture=_rows(), roughness=0.9), "roof": material("#b0603f", roughness=0.9), "bronze": material("#6b5a3a", roughness=0.4, metallic=0.8),
    "clock": material(color_texture=drawings.clock(), roughness=0.5, alpha_mode="mask"), "pots": material("#cc7c58", roughness=0.85), "trunk": material("#6d573f", roughness=0.9),
    "leaves": material(color_texture=drawings.greens(), roughness=0.5, double_sided=True, diffuse_transmission=0.12), "core": material("#24401f", roughness=1, specular=0), "lemons": material("#f4c22b", roughness=0.4), "balls": material("#e2dac9", roughness=0.75),
}
CARD = {name: material("#fbfaf6", roughness=1, specular=0, double_sided=name == "leaves") for name in COLOURS} | {
    name: material("#2b2925", roughness=1, specular=0) for name in ("recess", "shaded", "glass", "dark")}

PAVING, ROUGH, RELIEF = drawings.paving()
GROUND = material(color_texture=PAVING, roughness_texture=ROUGH, normal_texture=RELIEF)
SHADE_SIDE = 40.0
# With the south wall and without it.
SHADE, SHADE_OPEN = (material(color_texture=drawings.shade_on_the_ground(SHADE_SIDE, [(*TREE, 0.62, 0.95), *((x, BALL_AT, BALL, 0.95) for x in BALLS)], south), alpha_mode="blend", unlit=True) for south in (SOUTH, 99.0))


@cache
def meshes() -> dict[str, Mesh]:
    return {finish: form.mesh() for finish, form in forms().items()}


OUT_TO_THE_FIELDS, ON_A_SLAB = (-13, 13, -13, 13), (-6, 7, -8, 5)      # squares of paving, from west to east and from north to south


@cache
def cells(west: int, east: int, north: int, south: int) -> Mesh:
    """The ground in squares of four metres, each wearing the one drawing of it whole."""
    places = [(x * 4.0, z * 4.0) for x in range(west, east) for z in range(north, south)]
    return sheets([[(x, 0, z + 4), (x + 4, 0, z + 4), (x + 4, 0, z), (x, 0, z)] for x, z in places]).mesh()


@cache
def country() -> tuple[tuple[Mesh, object], ...]:
    """What lies past the square: fields, two rows of hills, and cypresses along the nearer."""
    turns = np.linspace(0, tau, 181)
    ring = lambda reach, heights, foot: sheets([[(reach * cos(one), foot, reach * sin(one)), (reach * cos(other), foot, reach * sin(other)), (reach * cos(other), high, reach * sin(other)), (reach * cos(one), low, reach * sin(one))]
                                                for one, other, low, high in zip(turns, turns[1:], heights, heights[1:])])
    near = 5.5 + 2.4 * np.sin(3 * turns + 1) + 1.6 * np.sin(7 * turns) + 0.7 * np.sin(13 * turns + 2)
    far = 15 + 5 * np.sin(2 * turns + 2) + 3 * np.sin(5 * turns + 0.5) + 1.3 * np.sin(11 * turns)
    chance = np.random.default_rng(12)
    stands = chance.uniform(0, tau, 120)
    cypress = many(turned([(0, 1), (0.05, 0.86), (0.105, 0.5), (0.09, 0.14), (0.02, 0.05), (0.02, 0)], 9),
                   np.column_stack([132 * np.cos(stands), np.interp(stands, turns, near) * 0.72 - 0.4, 132 * np.sin(stands)]), np.zeros((120, 3)), chance.uniform(5, 9.5, 120))
    fields = sheets([[(52 * cos(one), -0.06, 52 * sin(one)), (52 * cos(other), -0.06, 52 * sin(other)), (150 * cos(other), -0.06, 150 * sin(other)), (150 * cos(one), -0.06, 150 * sin(one))][::-1]
                     for one, other in zip(turns, turns[1:])] + [[(-52, -0.07, 52), (52, -0.07, 52), (52, -0.07, -52), (-52, -0.07, -52)]])
    flat = lambda color: material(color, unlit=True, double_sided=True)
    return ((ring(150, near, -0.1).mesh(), flat("#8f9468")), (ring(230, far, -0.1).mesh(), flat("#b9b096")), (cypress.mesh(), flat("#5a6b4c")), (fields.mesh(), material("#b89f74", roughness=1)))


# What moves.

def swift() -> Form:
    """A swift with its nose to -z: a body like a spindle, two wings like sickles and a forked tail."""
    spindle = turned([(0, 0.15), (0.018, 0.135), (0.033, 0.095), (0.037, 0.04), (0.028, -0.05), (0.012, -0.13), (0, -0.15)], 12)
    # What is turned stands upright. Its head is laid forward.
    laid = lambda ways: np.column_stack([ways[:, 0], ways[:, 2] * 0.85, -ways[:, 1]])
    out = np.linspace(0, 1, 9)
    lead, chord, high = -0.075 + 0.02 * out + 0.20 * out**2.2, 0.095 * (1 - out**2.6) + 0.004, 0.05 * np.sin(out * 2.2)
    wings = [[(side * 0.38 * out[at], high[at], lead[at] + chord[at] * (at in back)) for at, back in ((place, ()), (place + 1, ()), (place + 1, (place + 1,)), (place, (place,)))][::side]
             for side in (-1, 1) for place in range(8)]
    fork = [[(0, 0, 0.09), (side * 0.022, 0, 0.12), (side * 0.05, 0, 0.23), (0, 0, 0.165)][::side] for side in (-1, 1)]
    return joined(Form(laid(spindle.points), laid(spindle.normals), spindle.uvs, spindle.triangles), sheets(wings), sheets(fork))


_LOT = np.random.default_rng(7)
SWIFTS = 60
REACH, HEIGHT_OF, STARTS = _LOT.uniform(4.0, 11.5, SWIFTS), _LOT.uniform(13.5, 27.5, SWIFTS), _LOT.uniform(0, tau, SWIFTS)
FLIGHT, SWAY = _LOT.uniform(8.5, 12, SWIFTS), _LOT.uniform(0, tau, SWIFTS)
MIDDLE_X, MIDDLE_Z = np.full(SWIFTS, TOWER[0] + 1.0), np.full(SWIFTS, TOWER[1] + 4.5)
# Three of them have come down over the square, low and near.
LOW = slice(0, 3)
MIDDLE_X[LOW], MIDDLE_Z[LOW], REACH[LOW], HEIGHT_OF[LOW], STARTS[LOW] = -3.0, 1.0, (7.0, 8.2, 6.2), (6.6, 7.6, 5.6), (5.3, 2.5, 5.95)
FLIGHT[LOW] = 6.4, 7.5, 7.0


def swifts(time: float) -> tuple[np.ndarray, np.ndarray]:
    """Where each of the birds is about the belfry, and how it is turned: nose along its ring, and leaning into it."""
    turn = STARTS - FLIGHT / REACH * time
    places = np.column_stack([MIDDLE_X + REACH * np.cos(turn), HEIGHT_OF + 1.1 * np.sin(0.9 * time + SWAY), MIDDLE_Z + REACH * np.sin(turn)])
    lean = np.arctan(FLIGHT**2 / REACH / 9.81)
    return places, banked(turn, lean)


def banked(turn: np.ndarray, lean: np.ndarray) -> np.ndarray:
    """The three turns of a body whose nose is -z, that goes round clockwise as seen from above and leans inward by ``lean``."""
    # Along the ring the way ahead is (sin, 0, -cos) of the turn: the nose comes there by a turn about y, after the lean about z.
    heading = np.arctan2(-np.sin(turn), np.cos(turn))
    a, b = np.zeros_like(turn), heading
    return euler_after_roll(a, b, -lean)


def euler_after_roll(pitch: np.ndarray, heading: np.ndarray, roll: np.ndarray) -> np.ndarray:
    """A roll about the body's own length, then a heading, as turns about x, y and z in that order."""
    cr, sr, ch, sh = np.cos(roll), np.sin(roll), np.cos(heading), np.sin(heading)
    # The matrix is that of the heading over that of the roll.
    row = np.array([[ch * cr, -ch * sr, sh], [sr, cr, np.zeros_like(cr)], [-sh * cr, sh * sr, ch]])
    return np.column_stack([np.arctan2(row[2, 1], row[2, 2]), -np.arcsin(np.clip(row[2, 0], -1, 1)), np.arctan2(row[1, 0], row[0, 0])]) + pitch[:, None] * 0


BIRD = swift().mesh()
PLACES = np.array([place.position for place in curves.along(WIRE, BULBS)]) - (0, 0.17, 0)
SHARES = np.arange(BULBS) / BULBS


def run_of_light(time: float) -> tuple[np.ndarray, np.ndarray]:
    """How far along the lit run each bulb is, from 0 at its tail to 1 at its head, and which of them are in it."""
    along = 1 - ((time / LAP - SHARES) % 1) / RUN
    return np.clip(along, 0, 1), along >= 0


def facing(places: np.ndarray, eye) -> np.ndarray:
    """The turns about x and about y that point a flat card, whose face is its own z, from each place at the eye."""
    x, y, z = (np.asarray(eye, float) - places).T
    return np.column_stack([-np.arctan2(y, np.hypot(x, z)), np.arctan2(x, z), np.zeros(len(places))])


def halos(time: float, eye) -> dict:
    """The soft round of light at every lit bulb, turned to the eye, orange at the tail of the run and teal at its head."""
    share, lit = run_of_light(time)
    return dict(position=PLACES, rotation=facing(PLACES, eye), scale=np.where(lit, 0.55 + 0.75 * share, 0.0), color=TAIL + (HEAD - TAIL) * share[:, None])


WHITE_LIGHT = material("white", unlit=True)
CARD_OF_LIGHT = material(color_texture=drawings.halo(), unlit=True, alpha_mode="blend")
FEATHERS = material("#23201f", roughness=0.8, double_sided=True)


def bulbs(time: float) -> np.ndarray:
    share, lit = run_of_light(time)
    return np.where(lit[:, None], 0.45 + 0.55 * (TAIL + (HEAD - TAIL) * share[:, None]), np.array([0.93, 0.86, 0.72]))


# The light.

def lights(way=SUN_WAY, lux: float = LUX, lantern: bool = True, color: str = "#ffe4c0") -> list:
    """The sun, and the lantern in the loggia."""
    sun = directional_light(tuple(way), color=color, intensity=lux, shadows=True, angular_size="0.5deg")
    return [sun, point_light(LAMP, color="#ffb765", intensity=lumens(16_000, 3.2), range=14, radius=0.12, shadows=True)] if lantern else [sun]


SKY = environment(texture(drawings.sky(), 2048, 1024), intensity=WHITE, diffuse=0.5, specular=0.7)
AIR = dict(environment=SKY, background=SKY, tonemap="neutral", exposure=EXPOSURE)


def standing(made: Callable = lambda mesh, worn, **said: model(mesh, material=worn, **said), finishes: Mapping = COLOURS, *, without: Collection[str] = (), ground: tuple[int, int, int, int] | None = OUT_TO_THE_FIELDS,
             land: bool = True, wire: bool = True) -> list:
    """The square and all that stands still in it, each part ``made`` of its mesh and of what it wears."""
    things = [made(mesh, finishes[finish], **({"cast_shadow": False} if finish == "leaves" else {})) for finish, mesh in meshes().items() if finish not in without]
    if ground:
        things += [made(cells(*ground), GROUND), made(FLAT_SHADE, SHADE_OPEN if "wild" in without else SHADE)]
    if land:
        things += [made(mesh, worn) for mesh, worn in country()]
    if wire:
        things += [made(WIRE_MESH, finishes["iron"])]
    return things


FLAT_SHADE = sheets([(-SHADE_SIDE / 2, 0.012, SHADE_SIDE / 2), (SHADE_SIDE / 2, 0.012, SHADE_SIDE / 2), (SHADE_SIDE / 2, 0.012, -SHADE_SIDE / 2), (-SHADE_SIDE / 2, 0.012, -SHADE_SIDE / 2)]).mesh()
SLAB, SLAB_STONE = block(2, -1.4, -6, 52, 1.38, 52).mesh(), material("#e9e2d2", roughness=1)       # what the square stands on where it is a model
WIRE_MESH = curves.tube(WIRE, 0.018, segments=14, radial_segments=6)


def moving(time: float, eye) -> list:
    """The birds, the bulbs and the light round them at an instant, as seen from ``eye``."""
    places, turned_to = swifts(time)
    return [instances(model(BIRD, material=FEATHERS), places, rotation=turned_to), instances(sphere(0.075, material=WHITE_LIGHT), PLACES, color=bulbs(time)),
            instances(plane(1, 1, material=CARD_OF_LIGHT), **halos(time, eye))]


def alive(time: Callable[[], float], eye: Callable[[], Sequence[float]]) -> list:
    """The same as they go on: ``eye`` is wherever the camera is that is looked through, since each card of light faces that one."""
    birds = computed(lambda: swifts(time()))
    cards = computed(lambda: halos(time(), eye()))
    return [instances(model(BIRD, material=FEATHERS), computed(lambda: birds()[0]), rotation=computed(lambda: birds()[1])),
            instances(sphere(0.075, material=WHITE_LIGHT), PLACES, color=computed(lambda: bulbs(time()))),
            instances(plane(1, 1, material=CARD_OF_LIGHT), PLACES, **{name: computed(lambda name=name: cards()[name]) for name in ("rotation", "scale", "color")})]


SOUTH_WALL = ("wild", "wild stone")             # what the south wall is made of, for a picture that is taken without it


# The square as it is cut at 1.2 m from the ground.

CUT_AT = 1.2


def cut() -> list[tuple[float, float, float, float]]:
    """Every wall and pier that stands through that height, as ``(x, z, x, z)`` from its least corner to its greatest."""
    pier = BAY / 2 - RADIUS
    across = [(max(bay * BAY - pier, 0), min(bay * BAY + pier, 36)) for bay in range(11)]
    walls = [(WEST + left, NORTH - 0.6, WEST + right, NORTH) for left, right in across]
    walls += [(WEST + left, SOUTH, WEST + right, SOUTH + 0.6) for left, right in across]
    walls += [(WEST - 0.7, 16.2 - right, WEST, 16.2 - left) for left, right in ((max(bay * BAY - pier, 0), min(bay * BAY + pier, 32.4)) for bay in range(10))]
    walls += [(WEST, NORTH - 6.15, EAST, NORTH - 5.6), (WEST, NORTH - 5.6, WEST + 0.6, NORTH - 0.6)]
    gaps, reached = [(1.6, 2.5), (5.2, 6.1), (DOOR - 0.75, DOOR + 0.75), (15.2, 16.1), (19.6, 20.5), (24.0, 24.9), (28.4, 29.3)], 0.0
    for left, right in [*gaps, (31.0, 31.0)]:
        walls.append((EAST, NORTH + reached, EAST + 0.4, NORTH + left))
        reached = right
    walls += [(EAST + 5.8, NORTH, EAST + 6.2, NORTH + 31), (EAST, NORTH, EAST + 6.2, NORTH + 0.4), (EAST, NORTH + 30.6, EAST + 6.2, NORTH + 31)]
    x, z, half, thick = *TOWER, TOWER_WIDE / 2, 0.8
    return walls + [(x - half, z - half, x + half, z - half + thick), (x - half, z + half - thick, x + half, z + half), (x - half, z - half, x - half + thick, z + half), (x + half - thick, z - half, x + half, z + half)]
