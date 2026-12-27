"""What stands outside the box: two lines and a branch on their ballast, points that move, signals on posts, two trains, and the wires to them."""

from math import cos, hypot, pi, radians, sin

import numpy as np

from sigil import Path, curves, shapes, solids
from sigil.signals import Readable, computed
from sigil.world import cuboid, cylinder, group, instances, lathe, material, model, sphere, torus

from live_values.junction import LEVERS
from live_values.works import FACING, STOP, UP_POINTS, Works

DOWN, UP, GAUGE = -3.0, -1.85, 0.5              # how far off each line is, and between its rails
TURN, HEADING = 6.0, radians(34)                # the radius of the branch, and the way it goes on
RAIL = 0.17                                     # how high the top of a rail is
FIRST, LAST = -15.0, 16.0

INK, RED, STEEL, IRON = "#1c1b19", "#d0102c", "#c4c2bc", "#4b4843"
PLASTER, WOOD, STONE = "#d6d0c2", "#6e6659", "#aaa394"

dull = dict(roughness=0.75, specular=0.4)


def branched(line: float, start: float, along: float) -> tuple[float, float, float]:
    """Where a branch from ``line`` is after so much of its length from its points, and which way it heads."""
    curve = TURN * HEADING
    if along <= 0:
        return start + along, line, 0.0
    if along < curve:
        turned = along / TURN
        return start + TURN * sin(turned), line + TURN * (1 - cos(turned)), turned
    on = along - curve
    return start + TURN * sin(HEADING) + on * cos(HEADING), line + TURN * (1 - cos(HEADING)) + on * sin(HEADING), HEADING


BRACKET = STOP + 0.8                            # where the post of 2 and 3 is, a little beyond where a train stands before them


def way_of(line: float, start: float, end: float = 13.0, step: float = 0.4) -> list[tuple[float, float]]:
    return [branched(line, start, along)[:2] for along in np.arange(0, end, step)]


STRAIGHT = {"down": [(FIRST, DOWN), (LAST, DOWN)], "up": [(FIRST, UP), (LAST, UP)]}
WAYS = {**STRAIGHT, "branch": way_of(DOWN, FACING), "up branch": way_of(UP, UP_POINTS)}


def swept(points, y: float, outline: Path, segments: int = 2):
    return curves.sweep(curves.curve([(x, y, z) for x, z in points], upright=True), outline, segments=segments)


def aside(points, off: float) -> list[tuple[float, float]]:
    """The same way, so far to one side of it."""
    at = np.array(points, float)
    way = np.gradient(at, axis=0)
    way /= np.hypot(way[:, 0], way[:, 1])[:, None]
    return [*zip(at[:, 0] - off * way[:, 1], at[:, 1] + off * way[:, 0])]


def permanent_way():
    """Ballast, sleepers and rails. The rails of a branch begin where the blades of its points end."""
    bed = Path.polygon([(-0.64, 0.0), (-0.47, -0.1), (0.47, -0.1), (0.64, 0.0)])
    head = Path.polygon([(-0.02, -0.035), (0.02, -0.035), (0.024, 0.035), (-0.024, 0.035)])
    stone, steel = material(STONE, roughness=0.95, specular=0.2), material(STEEL, metallic=1, roughness=0.3)
    parts, sleepers, turns = [], [], []
    for name, points in WAYS.items():
        parts.append(model(swept(points, 0.0, bed), material=stone))
        first = 2 if "branch" in name else 0
        for side in (-1, 1):
            parts.append(model(swept(aside(points, side * GAUGE / 2)[first:], RAIL - 0.035, head), material=steel))
        at = np.array(points)
        length = np.append(0, np.hypot(*np.diff(at, axis=0).T).cumsum())
        for along in np.arange(1.5 if first else 0.15, length[-1], 0.33):
            x, z = np.interp(along, length, at[:, 0]), np.interp(along, length, at[:, 1])
            ahead = np.interp(along + 0.1, length, at[:, 0]) - x, np.interp(along + 0.1, length, at[:, 1]) - z
            sleepers.append((x, 0.115, z))
            turns.append((0, -np.arctan2(ahead[1], ahead[0]), 0))
    parts.append(instances(cuboid(0.12, 0.05, 0.86, material=material(WOOD, roughness=0.9, specular=0.2)), sleepers, rotation=turns))
    return group(*parts)


def blades(works: Works, number: int, line: float, start: float):
    """The two movable rails of a pair of points, on a bar that a rod from the lever draws across."""
    drawn = works.blades[number]
    steel = material("#e9e7e1", metallic=1, roughness=0.2)
    blade = Path.polygon([(-0.75, 0.0), (0.75, -0.02), (0.75, 0.02)])
    mesh = solids.extrude(blade, 0.09)
    throw = 0.09
    return group(
        *(model(mesh, position=(start + 0.72, RAIL - 0.03, line + side * (GAUGE / 2 - 0.035)), rotation=(pi / 2, 0, 0), material=steel) for side in (-1, 1)),
        cuboid(0.05, 0.03, 1.1, position=(start + 0.1, 0.13, line), material=material(IRON, **dull)),
        position=computed(lambda: (0, 0, throw * (drawn() - 0.5))),
    )


# Signals.

ARM, DEEP = 1.15, 0.19


def arm(kind: str, lit: bool):
    """A semaphore arm that goes to the left of the middle of its pivot, with the plate that holds its two glasses at the right."""
    front, band = ("#e8b417", INK) if kind == "distant" else (RED, "#f6f3ea")
    half = DEEP / 2

    def across(start: float, end: float, notch: float = 0.0, lead: float = 0.0) -> Path:
        corners = [(-start, -half), (-end, -half), *([(-end + notch, 0)] if notch else []), (-end, half), (-start, half), *([(-start + lead, 0)] if lead else [])]
        return Path.polygon(corners)

    tail = 0.12 if kind == "distant" else 0.0
    pieces = [(across(0.02, 0.74, tail, 0), front), (across(0.74, 0.88, tail, tail), band), (across(0.88, ARM, tail, tail), front)]
    face = [model(solids.extrude(outline, 0.02), position=(0, 0, 0.012), material=material(color, roughness=0.35, clearcoat=0.4, clearcoat_roughness=0.1))
            for outline, color in pieces]
    back = [model(solids.extrude(outline, 0.02), position=(0, 0, -0.012), material=material(INK if color == band else "#f1eee6", roughness=0.5)) for outline, color in pieces]
    plate = solids.extrude(paths_with_holes(), 0.05, bevel_size=0.008)
    glasses = [sphere(0.085, position=(0.2, y, 0), scale=(1, 1, 0.25),
                      material=material(color, roughness=0.1, emissive=color, emissive_strength=60 if lit else 0)) for y, color in ((0.0, "#c40d22"), (-0.22, "#1f8a63"))]
    return [*face, *back, model(plate, material=material(IRON, **dull)), *glasses,
            cylinder(0.05, 0.14, rotation=(pi / 2, 0, 0), material=material(STEEL, metallic=1, roughness=0.35))]


def paths_with_holes() -> Path:
    outline = shapes.xywh(-0.06, -0.11, 0.38, 0.44, corner_radius=0.1)
    for y in (0.0, 0.22):
        outline.extend(shapes.circle(x=0.2, y=y, radius=0.085).reversed())
    return outline


def post(works: Works, number: int, x: float, z: float, high: float, facing: float, *, foot: float = 0.0):
    """A post with its arm, turned by ``facing`` about itself. The arm goes up as its lever has it go."""
    degrees = works.arm[number]
    white, iron = material("#efece4", roughness=0.55), material(IRON, **dull)
    moving = group(*arm(LEVERS[number].works, True), position=(0, high - 0.3, 0.1), rotation=computed(lambda: (0, 0, -radians(degrees()))),
                   on_click=lambda: works.press(number))
    return group(
        cylinder(0.055, high - foot, position=(0, (high + foot) / 2, 0), material=white),
        lathe([(0, 0.34), (0.018, 0.3), (0.03, 0.12), (0.075, 0.1), (0.06, 0.04), (0.075, 0), (0, 0)], position=(0, high, 0), material=iron),
        cuboid(0.16, 0.24, 0.14, radius=0.02, position=(0.2, high - 0.3, -0.05), material=iron),
        moving, position=(x, 0, z), rotation=(0, facing, 0),
    )


def bracket(works: Works, facing: float):
    """One post that carries two dolls: the way straight on at the left and higher, the branch at the right."""
    x, z = BRACKET, DOWN - 1.05
    iron, white = material(IRON, **dull), material("#efece4", roughness=0.55)
    across = (cos(-facing), sin(-facing))
    at = {2: (x - 0.75 * across[0], z - 0.75 * across[1]), 3: (x + 0.75 * across[0], z + 0.75 * across[1])}
    deck = 2.5
    return group(
        cylinder(0.085, deck, position=(x, deck / 2, z), material=white),
        group(cuboid(2.0, 0.09, 0.5, radius=0.02, position=(0, deck, 0), material=iron),
              *(model(curves.tube(curves.curve([(0, deck - 0.8, 0), (side * 0.35, deck - 0.45, 0), (side * 0.8, deck - 0.05, 0)]), 0.03), material=iron) for side in (-1, 1)),
              *(cylinder(0.012, 0.5, position=(px, deck + 0.29, pz), material=iron) for px in (-0.97, 0, 0.97) for pz in (-0.23,)),
              cuboid(1.96, 0.02, 0.02, position=(0, deck + 0.54, -0.23), material=iron),
              position=(x, 0, z), rotation=(0, facing, 0)),
        post(works, 2, *at[2], 4.7, facing, foot=deck), post(works, 3, *at[3], 4.1, facing, foot=deck),
        cuboid(0.5, 0.16, 0.5, radius=0.03, position=(x, 0.08, z), material=material(PLASTER, roughness=0.9)),
    )


# Trains.

def wheel(x: float, radius: float, wide: float = GAUGE):
    return [cylinder(radius, 0.05, position=(x, radius, side * wide / 2), rotation=(pi / 2, 0, 0), material=material(INK, roughness=0.45)) for side in (-1, 1)]


def engine():
    """A small tank engine, its front the way of x, the middle of it at 0."""
    black = material("#22211f", roughness=0.28, clearcoat=0.6, clearcoat_roughness=0.08)
    brass, buffer = material("#c79a3a", metallic=1, roughness=0.22), material(RED, roughness=0.4)
    return group(
        cuboid(1.9, 0.1, 0.72, radius=0.02, position=(0, 0.38, 0), material=black),
        cylinder(0.25, 1.15, position=(0.28, 0.72, 0), rotation=(0, 0, pi / 2), material=black),
        cylinder(0.262, 0.05, position=(0.86, 0.72, 0), rotation=(0, 0, pi / 2), material=material(STEEL, metallic=1, roughness=0.3)),
        cuboid(1.0, 0.4, 0.7, radius=0.03, position=(0.18, 0.6, 0), material=black),
        cuboid(0.5, 0.74, 0.7, radius=0.03, position=(-0.55, 0.8, 0), material=black),
        cuboid(0.62, 0.05, 0.8, radius=0.02, position=(-0.55, 1.19, 0), material=black),
        *(cuboid(0.24, 0.22, 0.012, radius=0.005, position=(-0.52, 0.98, side * 0.352), material=material("#cfd6da", roughness=0.08, metallic=0.9)) for side in (-1, 1)),
        lathe([(0.085, 0), (0.07, 0.04), (0.07, 0.3), (0.095, 0.33), (0.095, 0.36), (0.06, 0.36)], position=(0.7, 0.94, 0), material=black),
        lathe([(0.12, 0), (0.115, 0.08), (0.06, 0.15), (0, 0.16)], position=(0.25, 0.94, 0), material=brass),
        cuboid(0.06, 0.16, 0.76, radius=0.01, position=(0.97, 0.36, 0), material=buffer),
        *(cylinder(0.055, 0.05, position=(1.06, 0.38, side * 0.24), rotation=(0, 0, pi / 2), material=material(STEEL, metallic=1, roughness=0.3)) for side in (-1, 1)),
        *(each for x, size in ((0.6, 0.2), (0.05, 0.2), (-0.6, 0.15)) for each in wheel(x, size)),
        cuboid(0.62, 0.05, 0.03, radius=0.01, position=(0.32, 0.2, 0.31), material=material(STEEL, metallic=1, roughness=0.25)),
        cuboid(0.62, 0.05, 0.03, radius=0.01, position=(0.32, 0.2, -0.31), material=material(STEEL, metallic=1, roughness=0.25)),
    )


def coach():
    body = material("#6b2a26", roughness=0.32, clearcoat=0.5, clearcoat_roughness=0.08)
    glass = material("#dfe5e6", roughness=0.08, metallic=0.9)
    return group(
        cuboid(2.0, 0.62, 0.72, radius=0.03, position=(0, 0.72, 0), material=body),
        cuboid(2.0, 0.12, 0.74, radius=0.055, position=(0, 1.06, 0), material=material("#d9d4c8", roughness=0.6)),
        instances(cuboid(0.2, 0.22, 0.012, radius=0.005, material=glass), [(-0.8 + 0.32 * at, 0.84, side * 0.362) for at in range(6) for side in (-1, 1)]),
        cuboid(1.9, 0.08, 0.5, position=(0, 0.36, 0), material=material(INK, roughness=0.6)),
        *(each for x in (-0.65, 0.65) for each in wheel(x, 0.15)),
    )


CARS = (1.06, 3.25, 5.45)                       # how far the middle of each vehicle is behind the front


def down_train(works: Works):
    """An engine and two coaches. Each asks by itself where it is, so on a curve each heads its own way."""
    def at(behind: float):
        def place():
            along = works.train() - behind
            return branched(DOWN, FACING, along - FACING) if works.turned_out() else (along, DOWN, 0.0)

        found = computed(place)
        return {"position": computed(lambda: (found()[0], RAIL, found()[1])), "rotation": computed(lambda: (0, -found()[2], 0))}

    return [group(made(), **at(behind)) for made, behind in zip((engine, coach, coach), CARS)]


def up_train(works: Works):
    return group(engine(), position=computed(lambda: (works.up_train() + 1.06, RAIL, UP)), rotation=(0, pi, 0))


# From the box to the line.

class Run:
    """A wire that is drawn along its way by a lever, with a joint on it by which its movement is seen."""

    def __init__(self, stroke: Readable, points: list[tuple[float, float, float]], color: str, thick: float = 0.013):
        self.points = points
        worn = material(color, **(dull if color == IRON else dict(roughness=0.4)))
        legs = [cylinder(thick, hypot(*(b - a for a, b in zip(one, other))), position=tuple((a + b) / 2 for a, b in zip(one, other)),
                         rotation=toward(one, other), material=worn) for one, other in zip(points, points[1:])]
        joints = []
        for one, other in zip(points, points[1:]):
            length = hypot(*(b - a for a, b in zip(one, other)))
            step = tuple((b - a) / length for a, b in zip(one, other))
            for along in np.arange(0.6, length - 0.4, 1.7):
                joints.append(cylinder(2.6 * thick, 0.16, rotation=toward(one, other), material=worn, position=computed(
                    lambda one=one, step=step, along=along: tuple(a + s * (along - 0.3 * stroke()) for a, s in zip(one, step)))))
        self.element = group(*legs, *joints)


def toward(one, other) -> tuple[float, float, float]:
    """The turn that lays a body standing along y from one point to the other, where the two are level, upright or square to z."""
    x, y, z = (b - a for a, b in zip(one, other))
    if abs(y) > max(abs(x), abs(z)):
        return 0.0, 0.0, 0.0
    if abs(z) > abs(x):
        return pi / 2, 0.0, 0.0
    return 0.0, 0.0, pi / 2


def pulley(x: float, y: float, z: float, turned: Readable | None = None, radius: float = 0.12, flat: bool = True):
    """A grooved wheel on a stake. It turns as the wire over it is drawn."""
    iron = material("#77736b", metallic=0.8, roughness=0.4)
    spokes = [cuboid(1.8 * radius, 0.02, 0.022, rotation=(0, turn, 0), material=iron) for turn in (0, pi / 3, 2 * pi / 3)]
    rim = torus(radius, 0.018, rotation=(pi / 2, 0, 0), material=iron)
    round_ = group(rim, *spokes, rotation=computed(lambda: (0, 2.5 * turned(), 0)) if turned else (0, 0, 0))
    return group(group(round_, rotation=(0, 0, 0) if flat else (pi / 2, 0, 0)), cylinder(0.022, 0.12, position=(0, -0.05, 0), material=iron), position=(x, y, z))
