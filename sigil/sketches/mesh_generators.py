"""Ways to make a mesh: what is drawn, what is done to it, and the things that are made so.

A made form is a drawing and a motion. An outline is pushed straight through,
turned round an axis or carried along a curve; it may change as it is
carried, or run over into another; a form may come of numbers alone; one body
may be cut out of another. Then it is set out, many times, along a curve. Each
of these answers the same thing, a mesh, and so a thing that has a name is
made in several of them: the stair is one helix used six times.

Red is what was drawn, and each face that a cut has opened. Under the table
each way is shown from its drawing to the made thing sawn through, then every
outline is put through every way, then one word of a call at a time is turned.
Then come the cases that are hard, and what every body holds, counted in its
mesh and, where there is a rule for it, worked out from its drawing.

Three of the ways have no maker in the library, one that changes, one that
runs over and one that is cut. ``mesh_generators/carving.py`` starts from a mesh
that is made: ``moved`` puts its points elsewhere by a rule, and ``cut`` takes
a tool out of it. What is taken out has flat faces, so there is no round
hole bored in anything.

EDIT THESE FIRST
  SECTIONS: the bottle, a height, how far across and an exponent each, 2 for round and more for square. Add one, or move one.
  HELIX, STEPS, SWEPT: the stair, and how far up it the handrail goes; the red line is the rest.
  OUTLINES, WAYS: the crossing. Any outline that lies within one unit of its middle goes in, and any function of one.
  DIALS: a word, the values it is given and the call they go in.
  LIGHTS: where each panel stands, how large it is and how many lux it brings. All that is seen stands under this one list.
  The profiles and the outlines of the things, ROOK to RAIL, are in mesh_generators/things.py.
"""

from collections.abc import Callable
from math import acos, atan, atan2, cos, degrees, pi, sin, tanh, tau
from typing import NamedTuple

import numpy as np

from sigil import Path, curves, kit, on_mount, paths, shapes, sketch, solids
from sigil import text as typesetting
from sigil.elements import box, row, rule, text
from sigil.kit import LightPanel
from sigil.world import Mesh, camera, directional_light, group, instances, material, model, sphere

from mesh_generators import counting
from mesh_generators.carving import across, between, cut, face, joined, moved, open_edges, section, surface, volume
from mesh_generators.table import board, bottle, cap, chain, king, knight, leg, plug, rook, stair, tap
from mesh_generators.things import (
    BALUSTER, BOXWOOD, BRASS, CROSS, DRAWN, EGG, GLAZE, KING, NUT, POST, RAIL, ROOK, SLOTS, SPOUT, WALNUT,
    blown, castle, eased, hanging, helix, horse_head, profile, superellipse, tread, twisted_leg,
)

WIDE, HIGH = 1360, 760
SECTIONS = [(0, 7.4, 6), (1.2, 8.2, 7), (14, 8.2, 7), (19, 2.9, 2), (24, 2.9, 2)]
SWEPT = "80%"
HELIX = {"radius": 8, "rise": 26, "turns": 1.25}
STEPS = 20

# Distances and sizes are as many times REACH.
LIGHTS = {
    "Key": LightPanel("-58deg", "50deg", 6, 1.5, 1.5, "#fffaf2", 2700, shadows=True),
    "Window": LightPanel("-42deg", "30deg", 8, 2.2, 3.4, "#fff9f1", 900),
    "Strip": LightPanel("62deg", "12deg", 7, 0.5, 5.8, "#eef3ff", 800),
    "Rim": LightPanel("-160deg", "44deg", 7, 0.7, 4.6, "#ffffff", 700),
    "Fill": LightPanel("28deg", "24deg", 7, 5.6, 3.8, "#fff5ea", 260),
}
PAPER = kit.PALETTE.cell
ROOM = kit.studio_surroundings(LIGHTS, ground="#8f897c", wall="#38383a")        # darker than the paper, so that metal has an edge on it


def lit(*things, reach, middle=(0, 0, 0), **said):
    """Things in the studio, all of them under one list of panels.

    The Key's light comes from as far off as the sun's and is as wide as its panel looks, so its shadow is found in a picture
    that fits what is there and is as fine under a chain as under a stair.
    """
    key = LIGHTS["Key"]
    lamps = [*kit.studio_lamps({name: panel for name, panel in LIGHTS.items() if panel is not key}, reach=reach, target=middle),
             directional_light([-part for part in key.direction], color=key.color, intensity=key.illuminance,
                               angular_size=2 * atan(key.width / 2 / key.distance), shadows=True)]
    return kit.studio(*things, lamps=lamps, environment=ROOM, reach=reach, target=middle, ground=PAPER, **{"background": PAPER} | said)


def stands(thing, x, z, up=0.0, turn=0.0):
    return group(thing, position=(x, up, z), rotation=(0, turn, 0))


BOARD = -34, 15

THINGS = [  # a name, how it was made, and where on the ground its name lies
    ("Chair leg, 30 cm", "turned · carried and changing · by numbers", (-41, -8.5)),
    ("Bottle, 24 cm, and its cap", "lofted · carried · pushed", (-12, -4.5)),
    ("Tap, 23 cm, and its plug", "turned · carried · pushed · set out", (6, -4.5)),
    ("Stair, 39 cm", "one helix, six times: carried and set out", (33, 8.5)),
    ("Rook, knight and king", "turned · cut · pushed", (-28.6, 24.5)),
    ("Superegg, 8 cm", "turned", (-3, 22.5)),
    ("Soap", "by numbers", (13, 22.5)),
]


def table():
    column, line = BOARD
    space = lit(
        stands(leg(), -41, -13, turn=0.5), stands(bottle(SECTIONS), -13, -13, turn=0.42), stands(cap(), -5.4, -9),
        stands(tap(), 6, -11, turn=-0.35), stands(stair(**HELIX, steps=STEPS, swept=SWEPT), 33, -6),
        chain((7.6, 7.2, -9.2), (16.4, 1.9, -1), 1.25), stands(plug(), 16.4, -1),
        stands(group(*board()), column, line),
        stands(rook(), column, line, 0.9, 0.25), stands(knight(), column + 5.4, line + 5.4, 0.9, 0.55), stands(king(), column + 10.8, line, 0.9, 0.5),
        stands(model(solids.lathe(EGG, segments=96), material=BRASS), -3, 16.5),
        stands(model(solids.superellipsoid((4.4, 1.2, 2.8), 6), position=(0, 1.2, 0), material=GLAZE), 13, 17.5, turn=-0.3),
        camera((0, 56, 104), (0, 12.6, 0), fov="27.6deg"), reach=64, middle=(0, 10, 0), floor=0, width=WIDE, height=HIGH)
    names = [(box(text(name, classes="name"), text(ways, classes="ways"), classes="named"), place) for name, ways, place in THINGS]

    @on_mount
    def place_names():
        for named, (x, z) in names:
            named.translate_x, named.translate_y = space.to_local(*space.project((x, 0, z))[:2])
    return box(space, *(named for named, _ in names), position="relative", width=WIDE, height=HIGH, flex_shrink=0, overflow="hidden")


# What was drawn, and what was done.

INK = material(kit.PALETTE.figure, roughness=0.8, specular=0.3)
CLAY = material("#cfc8b8", roughness=0.42)
ROW = 1096, 206                                 # a row of the second section


def wire(*points, radius=0.03, closed=False, worn=INK):
    """Straight lines from place to place."""
    return model(curves.tube(curves.curve(points, tension=1, closed=closed), radius, radial_segments=10, segments=1), material=worn)


def sawn(mesh: Mesh, point, toward, worn=CLAY):
    """What of a mesh lies toward one side of a plane, its new face in red."""
    left, new = cut(mesh, across(point, toward))
    return group(model(left, material=worn), model(new, material=DRAWN))


def upright(high: float, low: float = 0) -> curves.Curve:
    """A line straight down, which an outline on it is seen along from above as it is drawn."""
    return curves.curve([(0, low + high, 0), (0, low, 0)], up=(0, 0, -1))


def half_plane(turn: float) -> curves.Frame:
    """The page that a profile is drawn on, its left edge the axis, turned round that from the front to the right."""
    return across((0, 0, 0), (cos(turn), 0, -sin(turn)))


def level(height: float) -> curves.Frame:
    """The page that is seen from above, at a height."""
    return across((0, height, 0), (0, -1, 0))


def solid_of(line) -> Path:
    """A profile as an outline, closed along the axis."""
    return Path.polygon([(radius, -height) for radius, height in line])


def part_turned(outline: Path, start: float, end: float, worn=CLAY):
    """Part of a turn with a face at each end, which a lathe leaves open."""
    return group(model(solids.lathe(outline, start=start, end=end), material=worn),
                 *(model(face(outline, half_plane(turn)), material=DRAWN) for turn in (start, end)))


def twisted(turns: float, high: float) -> Callable[[np.ndarray], np.ndarray]:
    """The rule that turns a body about its axis as it goes up, to be given to moved()."""
    def rule(points):
        x, y, z = points.T
        turn = tau * turns * y / high
        return np.stack([x * np.cos(turn) + z * np.sin(turn), y, z * np.cos(turn) - x * np.sin(turn)], axis=1)
    return rule


class Way(NamedTuple):
    name: str
    code: str
    good: str
    tall: float                                 # how many centimetres are as high as the row
    cells: Callable[[], list]
    holds: Callable[[], dict]                   # what its drawing says it holds beside what its mesh does


def pushed_cross():
    up = {"position": (0, 0.65, 0)}
    return [model(solids.extrude(CROSS, 0.01), material=DRAWN, **up), model(solids.extrude(CROSS, 0.2), material=BOXWOOD, **up),
            model(solids.extrude(CROSS, 0.46, bevel_size=0.07), material=BOXWOOD, **up),
            group(sawn(solids.extrude(CROSS, 0.46, bevel_size=0.07), (0, 0, 0), (-1, 0, 0), BOXWOOD), rotation=(0, -0.45, 0), **up)]


def turned_rook():
    drawn, mesh = solid_of(ROOK), solids.lathe(ROOK)
    return [group(model(face(drawn, half_plane(2)), material=DRAWN), wire((0, 0, 0), (0, 7.1, 0))),
            part_turned(drawn, 2, 4.1, BOXWOOD), model(mesh, material=BOXWOOD), part_turned(drawn, 1.3, 1.3 + 0.75 * tau, BOXWOOD)]


CLIMB, MOULDED = helix(3.2, 2.6, 0.5, 0.85, -1.1), RAIL.transformed((1.2, 0, 0, 1.2, 0, 0))


def carried_rail():
    along, drawn = CLIMB, MOULDED
    ways = [wire(place.position, tuple(at + 1.4 * part for at, part in zip(place.position, way)), radius=0.045)
            for place in curves.along(along, 5) for way in (place.up, place.right)]
    part, whole = curves.on_curve(along, "45%"), curves.sweep(along, drawn)
    rest = curves.curve([place.position for place in curves.along(along, 20, start="45%")])
    return [group(model(curves.tube(along, 0.08), material=DRAWN), model(face(drawn, curves.on_curve(along)), material=DRAWN), *ways),
            group(model(curves.sweep(along, drawn, end="45%"), material=WALNUT), model(face(drawn, part, -0.01), material=DRAWN),
                  model(curves.tube(rest, 0.08), material=DRAWN)),
            model(whole, material=WALNUT),
            group(sawn(whole, part.position, [-way for way in part.forward], WALNUT), position=(3.3, 0, -1.6), rotation=(0, -0.9, 0), scale=1.45)]


STRAND = shapes.parametric(lambda turn: ((1.5 + 0.42 * cos(2 * turn)) * cos(turn), (1.5 + 0.42 * cos(2 * turn)) * sin(turn)))


def twisted_stem():
    high, turns = 8, 1.5
    stem = moved(curves.sweep(upright(high), STRAND, segments=72), twisted(turns, high))

    def plate(height):
        side, front = sin(tau * turns * height / high), cos(tau * turns * height / high)
        return model(face(STRAND.transformed((front, -side, side, front, 0, 0)), level(max(height, 0.05))), material=DRAWN)
    return [group(plate(0), wire((0, 0, 0), (0, high + 0.8, 0), radius=0.05)), group(*map(plate, np.linspace(0, high, 13))),
            model(stem, material=WALNUT),
            sawn(stem, (0, 5.2, 0), (0, -1, 0), WALNUT)]


def level_section(height: float) -> Path:
    """The bottle's outline at a height, as it is seen from above."""
    wide, exponent = eased(SECTIONS, height)
    return Path.polygon([(side * wide / 2, front * wide / 2) for side, front in
                         (superellipse(turn, exponent) for turn in np.linspace(0, tau, 160, endpoint=False))])


def lofted_bottle():
    def plate(height):
        return model(face(level_section(height), level(max(height, 0.05))), material=DRAWN)

    def axis():
        return wire((0, 0, 0), (0, 25.5, 0), radius=0.09)
    return [group(*(plate(height) for height, *_ in SECTIONS), axis()),
            group(model(blown(SECTIONS, top=14.01), material=GLAZE), *(plate(height) for height, *_ in SECTIONS[3:]), axis()),
            model(blown(SECTIONS), material=GLAZE),
            group(sawn(blown(SECTIONS), (0, 0, 0), (0, 0, -1), GLAZE), rotation=(0, -0.1, 0))]


def egg_by_numbers():
    egg, ball = solids.lathe(EGG, segments=96), solids.superellipsoid((3, 4, 3), 2)
    lines = [wire(*((3 * side, 4 + 4 * front, 0) for side, front in (superellipse(turn, exponent) for turn in np.linspace(0, tau, 97)[:-1])),
                  closed=True, radius=size, worn=worn) for exponent, size, worn in ((2, 0.045, INK), (2.5, 0.09, DRAWN))]
    square = wire((-3, 0.05, 0), (3, 0.05, 0), (3, 8, 0), (-3, 8, 0), closed=True, radius=0.045)
    return [group(*lines, square), group(sawn(egg, (0, 0, 0), (0, 0, -1), BRASS), model(ball, position=(0, 4, 0), material=GLAZE)),
            model(egg, material=BRASS), sawn(egg, (0, 4, 0), (0, -1, 0), BRASS)]


def cut_rook():
    blank = solids.lathe(ROOK)
    walls, *faces = cut(castle(), across((0, 0, 0), (0, 0, -1)))

    def bars():
        return [model(solids.extrude(shapes.xywh(-0.25, -0.62, 0.5, 1.24), 4.2), position=(0, 5.98, 0), rotation=(0, turn, 0), material=DRAWN)
                for turn in SLOTS]
    return [group(*bars()), group(model(blank, material=BOXWOOD), *bars()), rook(),
            group(model(walls, material=BOXWOOD), *(model(each, material=DRAWN) for each in faces))]


GARLAND = hanging((-3.4, 6, 0), (3.4, 6, 0), 1.5)


def set_out_chain():
    line = GARLAND

    def hung(*things):
        return group(*things, *(wire((x, 0, 0), (x, 6.3, 0), radius=0.14, worn=BRASS) for x in (-3.4, 3.4)))

    places = curves.along(line, spacing=0.62)
    ticks = [wire(place.position, tuple(at + 0.55 * part for at, part in zip(place.position, place.up)), radius=0.035) for place in places]
    links = [instances(sphere(0.27, material=STEEL), [place.position for place in places]), model(curves.tube(line, 0.07), material=STEEL)]
    near = [sawn(solids.superellipsoid((1.5, 1.5, 1.5), 2), (0, 0, 0), (0, 0, -1), STEEL) for _ in range(3)]
    return [hung(model(curves.tube(line, 0.06), material=DRAWN)), hung(model(curves.tube(line, 0.06), material=DRAWN), *ticks), hung(*links),
            group(*(group(ball, position=(3.45 * at, 3 + 0.3 * at * at, 0)) for at, ball in zip((-1, 0, 1), near)),
                  sawn(curves.tube(curves.curve([(-3.45, 3.3, 0), (0, 3, 0), (3.45, 3.3, 0)]), 0.3), (0, 0, 0), (0, 0, -1), STEEL), rotation=(0, -0.4, 0))]


STEEL = material("#d6d8dc", metallic=1, roughness=0.12)

def room_in(sections, vessel: Mesh, slices: int = 60) -> float:
    """What a vessel can be filled with: all that is within its outside, less its wall."""
    high = sections[-1][0]
    return sum(abs(level_section((at + 0.5) * high / slices).area()) for at in range(slices)) * high / slices - volume(vessel)


def compared(rule: str, want: float, *parts: Mesh) -> dict[str, str]:
    return {rule: f"{want:.2f} cm³", "Counted in the mesh": f"{volume(*parts):.2f} cm³"}


ROWS = [
    Way("Pushed", "solids.extrude(cross, 0.46, bevel_size=0.07)", "One outline, straight through: plates, letters, gears, the cross on a king. "
        "The bevel is what catches the light.", 1.75, pushed_cross,
        lambda: compared("Area × depth, no bevel", counting.pushed(CROSS, 0.46), solids.extrude(CROSS, 0.46, bevel_size=0.07))),
    Way("Turned", "solids.lathe(profile)", "Half an outline, round an axis. Bead, cove and fillet: a crease where two of them meet, and none along each.",
        7.9, turned_rook, lambda: compared("Area × the way its middle goes", counting.turned(ROOK), solids.lathe(ROOK))),
    Way("Carried", "curves.sweep(climb, moulding)", "One outline along a curve, kept level: a handrail, a screw thread, a picture frame.",
        7.6, carried_rail, lambda: compared("Area × length", counting.carried(CLIMB, MOULDED), curves.sweep(CLIMB, MOULDED))),
    Way("Carried and changing", "moved(sweep, twisted(1.5, 8))", "The outline turns as it goes up. No maker takes a section that changes, so the "
        "points of a straight one are turned afterwards.", 10, twisted_stem,
        lambda: compared("Area × height, as if straight", abs(STRAND.area()) * 8, moved(curves.sweep(upright(8), STRAND, segments=72), twisted(1.5, 8)))),
    Way("Lofted", "moved(lathe, rule)", "A skin over unlike sections, square at the foot and round at the neck. What makes it is which place goes "
        "to which, and how fast.", 28, lofted_bottle,
        lambda: {"Its wall": f"{volume(blown(SECTIONS)):.0f} cm³", "Room inside": f"{room_in(SECTIONS, blown(SECTIONS)):.0f} cm³"}),
    Way("By numbers", "superellipse, exponent 2.5", "A rule and no drawing: between the ellipse and the box. Round across and 2.5 upright, it is two "
        "numbers, so it is the lathe that turns it.", 9.6, egg_by_numbers,
        lambda: compared("By discs", counting.superegg(3, 4, 2.5), solids.lathe(EGG, segments=96))),
    Way("Cut", "cut(rook, *bar)", "A solid less a solid. Each new face is a section by one side of the tool. The library has no word for it: this is "
        "the sketch's own, with flat sides only, so no round hole is bored here.", 7.9, cut_rook,
        lambda: {"Before": f"{volume(solids.lathe(ROOK)):.2f} cm³", "Three bars later": f"{volume(*castle()):.2f} cm³"}),
    Way("Set out", "instances(ball, places)", "What is done with a mesh afterwards: one body, at places that a curve gives.", 7.9, set_out_chain,
        lambda: {"Places": f"{len(curves.along(GARLAND, spacing=0.62))}", "Along the chain": f"{GARLAND.length():.2f} cm"}),
]


def shown(way: Way):
    """A way's four stages in one scene, on one ground, beside its name and its call."""
    wide, high = ROW
    apart = way.tall * wide / high / 4
    lean = 0.3
    scene = lit(*(stands(thing, (at - 1.5) * apart, 0, turn=-0.45) for at, thing in enumerate(way.cells())),
                camera((0, 0.43 * way.tall + 90 * sin(lean), 90 * cos(lean)), (0, 0.43 * way.tall, 0), orthographic=way.tall),
                reach=2.5 * way.tall, middle=(0, way.tall / 3, 0), floor=0, width=wide, height=high)
    return row(box(text(way.name, classes="way"), text(way.code, classes="code"), text(way.good, classes="caption"),
                   kit.output(way.holds()), classes="beside"), scene,
               classes="stages")


def stages():
    heads = row(*(text(name, classes="stage_name") for name in ("Drawn", "Under way", "Made", "Cut through")), classes="stage_names")
    return box(heads, *map(shown, ROWS), gap=8)


# Any outline, any way. Each outline lies within one unit of its middle, and each way takes any of them.

PALE = material("#d9d2c3", roughness=0.4)
BOTH_SIDES = material("#d9d2c3", roughness=0.4, double_sided=True)
BEND = curves.curve([(1.2 * sin(turn) - 0.8, 0.2 - 1.2 * cos(turn), 0) for turn in np.linspace(0, pi / 2, 9)]
                    + [(0.4, 0.6, 0), (0.4, 0.95, 0)], up=(0, 0, 1))
CORNICE = Path.from_svg("M-.85.85L-.85-.85L.85-.85L.85-.58C.45-.58.5-.1.1-.1C-.3-.1-.2.42-.5.55L-.5.85Z")


def toothed(turn: float) -> tuple[float, float]:
    reach = 0.81 + 0.12 * tanh(4 * sin(9 * turn))
    return reach * cos(turn), reach * sin(turn)


OUTLINES = {
    "Disc": shapes.circle(radius=0.85),
    "Rounded square": shapes.xywh(-0.78, -0.78, 1.56, 1.56, corner_radius=0.25),
    "Quatrefoil": paths.union(*(shapes.circle(radius=0.5, x=x, y=y) for x, y in ((0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4)))),
    "Cornice": CORNICE,
    "Gear with a bore": paths.subtract(shapes.parametric(toothed, samples=360), shapes.circle(radius=0.34)),
}


def sized(outline: Path, size: float, x: float = 0) -> Path:
    return outline.transformed((size, 0, 0, size, x, 0))


def pushed(outline):
    return (model(solids.extrude(outline, 1, bevel_size=0.09, parts=("sides", "back")), material=PALE),
            model(solids.extrude(outline, 1, bevel_size=0.09, parts="front"), material=DRAWN))


def turned(outline):
    # A lathe takes the first line of a path alone and leaves a part of a turn open, so each line is turned by itself, seen from both
    # its sides, and the ends are closed by the outline.
    start, end, beside = 1.25, 1.25 + 0.75 * tau, sized(outline, 0.52, 1)
    return (*(model(solids.lathe(line, start=start, end=end), material=BOTH_SIDES) for line in beside.subpaths()),
            *(model(face(beside, half_plane(turn)), material=DRAWN) for turn in (start, end)))


def carried(outline):
    small = sized(outline, 0.56)
    return (model(curves.sweep(BEND, small), material=PALE),
            *(model(face(small, curves.on_curve(BEND, at), off), material=DRAWN) for at, off in ((0, 0.004), ("100%", -0.004))))


def carried_and_twisted(outline, turns: float = 0.25):
    line, small = upright(2, -1), sized(outline, 0.78)
    return (model(moved(curves.sweep(line, small, segments=48), twisted(turns, 2)), material=PALE),
            model(moved(face(small, curves.on_curve(line), 0.004), twisted(turns, 2)), material=DRAWN))


def lofted(outline):
    line, small, foot = upright(1.9, -0.95), sized(outline, 0.78), Path()
    for contour in small.subpaths():
        disc = shapes.circle(radius=1.06 if contour.area() > 0 else 0.3)
        foot.extend(disc if contour.area() > 0 else disc.reversed())
    rule = between(small, foot, lambda height: 0.5 - 0.5 * np.sin(pi * height / 1.9))
    return model(moved(curves.sweep(line, small, segments=32), rule), material=PALE), model(face(small, curves.on_curve(line), 0.004), material=DRAWN)


def cut_out(outline):
    block = shapes.xywh(-1.05, -1.05, 2.1, 2.1)
    return (model(solids.extrude(paths.subtract(block, outline), 1, parts=("front", "back")), material=PALE),
            model(solids.extrude(block, 1, parts="sides"), material=PALE), model(solids.extrude(outline, 1, parts="sides"), material=DRAWN))


WAYS = {
    "Pushed": (pushed, "solids.extrude"), "Turned": (turned, "solids.lathe"), "Carried": (carried, "curves.sweep"),
    "Carried, a quarter turn": (carried_and_twisted, "moved(sweep, twisted)"), "Run into a disc": (lofted, "moved(sweep, between)"),
    "Cut out": (cut_out, "paths.subtract"),
}


def crossing():
    """Every outline by every way: one cell is WAYS[column](OUTLINES[row])."""
    apart, down, high = 3.1, 2.86, 900
    left = -apart * len(WAYS) / 2
    things = [group(*way(outline), position=(left + apart * (column + 1), -down * (line - 2), 0), rotation=(0.45, -0.5, 0))
              for line, outline in enumerate(OUTLINES.values()) for column, (way, _) in enumerate(WAYS.values())]
    flat = [model(solids.extrude(outline, 0.01), position=(left, -down * (line - 2), 0), material=DRAWN)
            for line, outline in enumerate(OUTLINES.values())]
    scene = lit(*things, *flat, camera((0, 0, 60), (0, 0, 0), orthographic=apart * 7 * high / WIDE), reach=9, exposure=1.15, width=WIDE, height=high)
    heads = row(*(box(text(name, classes="stage_name"), text(code, classes="code"), classes="crossed")
                  for name, code in (("The outline", ""), *((name, code) for name, (_, code) in WAYS.items()))))
    names = [text(name, classes="outline", top=high * (line + 0.5) / 5 + 66) for line, name in enumerate(OUTLINES)]
    return box(heads, box(scene, *names, position="relative"), gap=8)


# One number at a time.

class Dial(NamedTuple):
    word: str
    values: tuple
    make: Callable[..., Mesh]
    code: str
    said: str
    tall: float
    names: tuple = ()
    worn: object = CLAY


def letter(words: str, size: float, **style) -> Path:
    """Letters as an outline, their middle at the origin."""
    outline = typesetting.layout(words, font_size=size, **{"font_family": "Helvetica Neue", "font_weight": 700} | style).outline()
    x, y, wide, high = outline.bounds()
    return outline.transformed((1, 0, 0, 1, -x - wide / 2, -y - high / 2))


LETTER = letter("R", 4)
PAWN = profile((0, 0), (1.5, 0), (1.5, 0.4), (1.2, 0.8, 0.6), (0.55, 2.2, -0.3), (0.5, 2.7), (0.9, 2.8), (0.9, 3.05, 1), (0.5, 3.15), (0, 4.7, 0.85))


def standing(mesh: Mesh) -> Mesh:
    """A mesh with its lowest point on the ground."""
    low = min(y for _, y, _ in mesh.measures[0])
    return moved(mesh, lambda points: points - (0, low, 0))


def stands_in(outline: Path, mesh: Mesh) -> float:
    """How far the front of an extrusion stands in from its outline: the bevel it was given, whatever it was asked for."""
    points = np.asarray(mesh.measures[0])
    front = points[points[:, 2] > points[:, 2].max() - 1e-6]
    _, top, _, high = outline.bounds()
    return front[:, 1].min() + top + high


DIALS = [
    Dial("bevel_size", ((0, 5), (0.08, 5), (0.16, 5), (9, 5), (9, 1)), lambda size, steps: solids.extrude(LETTER, 0.9, bevel_size=size, bevel_segments=steps),
         "solids.extrude(letter, 0.9, bevel_size=…)", "", 4.1, ("0", "0.08", "0.16", "9", "9, in 1 step")),
    Dial("bevel_thickness", (0.06, 0.2, 0.4, 0.7, 1), lambda thick: solids.extrude(NUT, 2.2, bevel_size=0.3, bevel_thickness=thick, bevel_segments=1),
         "solids.extrude(nut, 2.2, bevel_size=0.3, bevel_segments=1, bevel_thickness=…)",
         "How much of the depth the same bevel takes. Even at 0.3, and steep past it. The bore is turned inward too.", 4.7),
    Dial("exponent", (1, 2, 2.5, 5, 14), lambda exponent: solids.superellipsoid((1.6, 1.5, 1.6), exponent, width_segments=96, height_segments=64),
         "solids.superellipsoid((1.6, 1.5, 1.6), …)", "Eight flat faces, a ball, and by 14 a box. It is one number for the way round and the way up, "
         "so there is no puck that is round one way and square the other.", 5.4),
    Dial("segments", (4, 6, 8, 12, 64), lambda count: solids.lathe(PAWN, segments=count), "solids.lathe(pawn, segments=…)",
         "Flat sides up to 11, and from 12 one round to the light: a crease is 30°, and a twelfth of a turn is no more. The outline still has 12 sides.", 5.6),
    Dial("crease_angle", ("0deg", "15deg", "30deg", "60deg", "180deg"), lambda crease: solids.lathe(PAWN, segments=48, crease_angle=crease),
         "solids.lathe(pawn, segments=48, crease_angle=…)", "The same points five times, and only the light is another. At 0 all is flat, at 30° a bead "
         "has an edge beside its fillet, at 180° nothing has.", 5.6, ("0°", "15°", "30°", "60°", "180°")),
    Dial("twist", (0, 0.25, 1, 2, 4), lambda turns: moved(curves.sweep(upright(5), sized(OUTLINES["Rounded square"], 1.35), segments=96), twisted(turns, 5)),
         "moved(sweep, twisted(turns, 5))", "Turns from the foot to the top of one square bar. The pitch is the height over the turns.", 6, worn=WALNUT),
]


def turned_up(dial: Dial):
    """One body made five times, with a word told more and more."""
    wide, high, lean = 670, 164, 0.26
    apart = dial.tall * wide / high / len(dial.values)
    made_of = [dial.make(*value) if isinstance(value, tuple) else dial.make(value) for value in dial.values]
    scene = lit(*(stands(model(standing(mesh), material=dial.worn), (at - (len(made_of) - 1) / 2) * apart, 0, turn=-0.42) for at, mesh in enumerate(made_of)),
                camera((0, 0.42 * dial.tall + 60 * sin(lean), 60 * cos(lean)), (0, 0.42 * dial.tall, 0), orthographic=dial.tall),
                reach=2.5 * dial.tall, middle=(0, dial.tall / 3, 0), floor=0, height=high)
    said = dial.said or (f"Rounded in 5 steps, and in 1. Of 9 cm it is given {stands_in(LETTER, made_of[3]):.2f}: what its narrowest neck "
                         "leaves, on every edge alike. The hole is turned inward.")
    readings = row(*(text(name if isinstance(name, str) else f"{name:g}", classes="reading_of") for name in dial.names or dial.values))
    return kit.figure(scene, readings, label=dial.word, code=dial.code, caption=said)


# Where it gives.

class Case(NamedTuple):
    label: str
    code: str
    things: list
    tall: float
    said: str
    lean: float = 0.3
    turn: float = -0.42


MOULDING = Path.from_svg("M-.7.3L-.7-.32C-.7-.5-.42-.5-.36-.32C-.3-.12.1-.1.24-.1L.5-.1L.5.3Z")
KNOT = curves.curve([(2.5 * cos(turn), 0.62 * sin(3 * turn), 2.5 * sin(turn)) for turn in np.linspace(0, tau, 24, endpoint=False)], closed=True)


def mitred() -> Case:
    rail = curves.curve([(-2.5, -1.9, 0), (2.5, -1.9, 0), (2.5, 1.9, 0), (-2.5, 1.9, 0)], closed=True, tension=1, up=(0, 0, 1))
    frame = curves.sweep(rail, MOULDING)
    points = np.array(MOULDING.points(0.002))
    middle = sum((a[0] + b[0]) * (a[0] * b[1] - b[0] * a[1]) for a, b in zip(points, np.roll(points, -1, axis=0))) / 6 / MOULDING.area()
    # To the right of a rail that runs round to the left is outside, and each of its four sides is longer there by twice as much.
    rule = MOULDING.area() * (rail.length() + 8 * middle)
    left, new = cut(standing(frame), across((0.5, 0, 0), (-1, 0, 0)))
    return Case("A corner is a mitre", "curve(corners, closed=True, tension=1)", [model(left, material=WALNUT), model(new, material=DRAWN)], 6,
                f"A moulding along straight lines meets itself on the slant. The whole frame holds {volume(frame):.2f} cm³, and its section times "
                f"the way its middle goes {rule:.2f}.", turn=-0.75)


def folded() -> Case:
    elbow = curves.curve([(-2.4, 3.1, 0), (0.95, 3.1, 0), (1.05, 3, 0), (1.05, 0, 0)])
    pipe = curves.tube(elbow, 1.5, radial_segments=48)
    plane = across((0, 0, 0), (0, 0, -1))
    walls, new = cut(pipe, plane)
    seen = section(pipe, plane)
    twice = paths.subtract(seen, seen, fill_rule=("nonzero", "evenodd"))
    return Case("A bend tighter than the pipe", "curves.tube(elbow, 1.5)",
                [model(walls, material=PALE), model(new, material=CLAY), model(face(twice, plane, 0.02), material=DRAWN)], 5.6,
                f"Cut open: in red, what the pipe holds twice, {twice.area():.2f} cm² of the section. "
                "The inside of the bend has folded through itself, and nothing says so.",
                turn=-0.15, lean=0.2)


def level_or_rolling() -> Case:
    bar, turned = shapes.xywh(-0.42, -0.42, 0.84, 0.84), []
    for upright_too in (False, True):
        climb = curves.curve([(1.5 * sin(turn), 0.75 + 0.62 * turn, 1.5 * cos(turn)) for turn in np.linspace(0, 1.25 * tau, 40)], upright=upright_too)
        turned.append((climb, curves.on_curve(climb, "100%").up[1]))
    rolled = degrees(acos(turned[0][1])) - degrees(acos(turned[1][1]))
    things = [group(model(curves.sweep(climb, bar), material=WALNUT), model(face(bar, curves.on_curve(climb), 0.01), material=DRAWN),
                    model(face(bar, curves.on_curve(climb, "100%"), -0.01), material=DRAWN), position=(x, 0, 0)) for (climb, _), x in zip(turned, (-2.3, 2.3))]
    return Case("Rolling, or level", "curve(climb, upright=True)", things, 6.6,
                f"At the left the frame turns only as the curve bends, and on a climb it has leaned {rolled:.0f}° more by the top. At the right "
                "it is told to keep level, as a handrail must.", turn=0)


def carry(line: curves.Curve, long: float) -> Callable[[np.ndarray], np.ndarray]:
    """The rule that lays a body standing on y along a curve instead, its top at the start, so that what was done to it when it was straight goes with it."""
    def rule(points):
        heights, place = np.unique(np.round(points[:, 1], 6), return_inverse=True)
        frames = [curves.on_curve(line, float((1 - height / long) * line.length())) for height in heights]
        at, right, up = (np.array([getattr(frame, way) for frame in frames])[place.ravel()] for way in ("position", "right", "up"))
        return at + points[:, :1] * right - points[:, 2:] * up
    return rule


def met_itself() -> Case:
    three = shapes.regular_polygon(3, radius=0.62, corner_radius=0.08)
    long, outline = KNOT.length(), Path.polygon(three.points(0.01))
    straight = curves.sweep(upright(long), outline, segments=240)
    lines = Path()
    for turn in (0, tau / 3, 2 * tau / 3):
        lines.extend(Path.rect(-0.06, 0.28, 0.12, 0.06).transformed((cos(turn), sin(turn), -sin(turn), cos(turn), 0, 0)))
    strip = curves.sweep(upright(long), lines, segments=240)
    turning = twisted(1 / 3, long)
    def body(mesh):
        return moved(moved(mesh, turning), carry(KNOT, long))
    line = body(strip)
    return Case("A loop that meets itself", "moved(moved(bar, twisted), carry(knot))",
                [group(model(body(straight), material=PALE), model(line, material=DRAWN), position=(0, 1.75, -0.4))], 7.1,
                "A three-sided bar, turned a third of the way round before it is carried round the loop. Its ends meet, and the three faces "
                "are one: one red line goes round three times.", lean=0.95)


def crossed_itself() -> Case:
    line = Path.polygon([(1.7 * sin(tau * at * 2 / 5), -1.7 * cos(tau * at * 2 / 5)) for at in range(5)])
    things = [model(solids.extrude(line, 0.8, bevel_size=0.09, fill_rule=fill), position=(x, 1.42, 0), material=PALE)
              for x, fill in ((-2.05, "nonzero"), (2.05, "evenodd"))]
    return Case("An outline that crosses itself", "extrude(star, 0.8, fill_rule=\"evenodd\")", things, 5.4,
                "One line of five strokes. What it goes round twice is inside by nonzero, and outside by evenodd. Only extrude takes the word: "
                "a sweep has the first, a lathe neither.", turn=-0.3)


def held_by_a_hair() -> Case:
    things, given = [], []
    for x, words, style in ((-2.6, "N", {"font_family": "Didot, 'Bodoni 72', serif"}), (2.6, "N", {})):
        outline = letter(words, 4.6, **style)
        head = solids.extrude(outline, 1, bevel_size=9)
        given.append(stands_in(outline, head))
        things.append(model(standing(head), position=(x, 0, 0), material=PALE))
    return Case("The narrowest place holds the rest", "extrude(letter, 1, bevel_size=9)", things, 6.6,
                f"Both are asked for 9 cm. Didot's hairlines leave {given[0]:.2f} for its thick stroke too, and a letter of even strokes is given "
                f"{given[1]:.2f}: one bevel for the whole outline.", turn=-0.3)


def left_open() -> Case:
    cup = profile((0, 0), (1.2, 0), (1.2, 0.2), (0.3, 0.6, -0.5), (0.3, 1.4), (1.5, 2.5, 0.35), (1.6, 4), (1.42, 4), (1.3, 2.6), (0, 1.6, -0.3))
    outline, start, end = solid_of(cup), 1.5, 1.5 + 0.7 * tau
    mesh = solids.lathe(outline, start=start, end=end)
    things = [group(model(mesh, material=PALE), position=(-2.1, 0, 0)), group(part_turned(outline, start, end, PALE), position=(2.1, 0, 0))]
    return Case("A part of a turn is open", "solids.lathe(cup, start=…, end=…)", things, 6.5,
                f"A lathe leaves the ends of a cutaway open, {open_edges(mesh)} edges with one side, and one sees through the back of its walls. "
                "At the right the profile is laid on both.", turn=-0.5, lean=0.2)


def chord_and_arc() -> Case:
    curve = curves.curve([(-3.4, 0.3, 0), (-1.4, 0.3, 0), (-0.3, 1, 0), (-0.75, 2.35, 0), (0.3, 3.35, 0),
                          (1.35, 2.35, 0), (0.9, 1, 0), (1.9, 0.3, 0), (3.6, 0.3, 0)])
    count = round(curve.length() / 0.95)
    long = curve.length() / count
    link = paths.subtract(shapes.xywh(-long / 2 - 0.26, -0.26, long + 0.52, 0.52, corner_radius=0.26),
                          *(shapes.circle(radius=0.1, x=x) for x in (-long / 2, long / 2)))
    middles = curves.along(curve, count, start=long / 2, end=curve.length() - long / 2)
    ends = [[np.array(place.position) + way * long / 2 * np.array(place.forward) for way in (-1, 1)] for place in middles]
    gaps = [(before[1], after[0]) for before, after in zip(ends, ends[1:])]
    apart = [float(np.linalg.norm(b - a)) for a, b in gaps]
    things = [instances(model(solids.extrude(link, 0.16, bevel_size=0.04), material=STEEL),
                        [np.add(place.position, (0, 0, 0.12 * (at % 2))) for at, place in enumerate(middles)],
                        rotation=[(0, 0, atan2(place.forward[1], place.forward[0])) for place in middles]),
              *(wire(a + (0, 0, 0.3), b + (0, 0, 0.3), radius=0.07, worn=DRAWN) for (a, b), gap in zip(gaps, apart) if gap > 0.02)]
    return Case("As far along is not as far across", "curves.along(track, count)", things, 4.9,
                f"Stiff links {long:.2f} cm long, set out every {long:.2f} cm along the track. Where it bends their ends do not meet, by up to "
                f"{max(apart):.2f} cm, in red.", turn=0, lean=0.12)


CASES = mitred, folded, level_or_rolling, met_itself, crossed_itself, held_by_a_hair, left_open, chord_and_arc


def given_way(make: Callable[[], Case]):
    case, high = make(), 236
    scene = lit(group(*case.things, rotation=(0, case.turn, 0)),
                camera((0, 0.44 * case.tall + 60 * sin(case.lean), 60 * cos(case.lean)), (0, 0.44 * case.tall, 0), orthographic=case.tall),
                reach=2.2 * case.tall, middle=(0, case.tall / 3, 0), floor=0, height=high)
    return kit.figure(scene, label=case.label, code=case.code, caption=case.said)


# Counted.

class Counted(NamedTuple):
    body: str
    way: str
    parts: tuple
    rule: str
    want: float
    density: float                              # grams in a cubic centimetre
    times: int = 1


def counted() -> list[Counted]:
    """Bodies of the table, each beside what its drawing says it holds."""
    walnut, box_wood, brass, china, soap = 0.65, 0.95, 8.5, 2.4, 1.05
    climb = helix(HELIX["radius"], HELIX["rise"], HELIX["turns"])
    winder = tread(HELIX["radius"] - 0.1, tau * HELIX["turns"] / STEPS)
    vessel, stem = blown(SECTIONS), twisted_leg()
    head, castled, string = horse_head(), castle(), shapes.xywh(-0.22, -1.35, 0.44, 2.6)
    return [
        Counted("Post of the stair", "turned", (solids.lathe(POST),), "Pappus", counting.turned(POST), box_wood),
        Counted("Baluster", "turned, set out", (solids.lathe(BALUSTER, segments=20),), "Pappus", counting.turned(BALUSTER), box_wood, 2 * STEPS),
        Counted("Tread", "pushed, set out", (solids.extrude(winder, 0.42, bevel_size=0.14),), "area × depth", counting.pushed(winder, 0.42), walnut, STEPS),
        Counted("String", "carried", (curves.sweep(climb, string, segments=3),), "area × length", counting.carried(climb, string), box_wood),
        Counted("Handrail", "carried", (curves.sweep(climb, RAIL, end=SWEPT, segments=3),), "area × length",
                counting.carried(climb, RAIL, float(SWEPT.rstrip("%")) / 100), walnut),
        Counted("Spout", "carried", (curves.tube(SPOUT, 0.85, radial_segments=40, segments=3),), "area × length", pi * 0.85 ** 2 * SPOUT.length(), brass),
        Counted("Nut", "pushed", (solids.extrude(NUT, 1, bevel_size=0.16, bevel_segments=1),), "area × depth", counting.pushed(NUT, 1), brass),
        Counted("Leg", "turned, twisted", (stem,), "160 slices", counting.sliced(stem, 160), walnut),
        Counted("Bottle", "lofted", (vessel,), "60 slices", counting.sliced(vessel), china),
        Counted("King", "turned", (solids.lathe(KING),), "Pappus", counting.turned(KING), box_wood),
        Counted("Rook", "turned, cut", tuple(castled), "60 slices", counting.sliced(joined(*castled)), box_wood),
        Counted("Knight's head", "pushed, thinned", (head,), "60 slices", counting.sliced(head), walnut),
        Counted("Superegg", "turned", (solids.lathe(EGG, segments=96),), "discs", counting.superegg(3, 4, 2.5), brass),
        Counted("Soap", "by numbers", (solids.superellipsoid((4.4, 1.2, 2.8), 6),), "gamma function", counting.superellipsoid((4.4, 1.2, 2.8), 6), soap),
    ]


def off_by(share: float):
    """A bar from the middle to the side a difference lies on, an eighth of the whole being all of the room."""
    room, wide = 48, min(abs(share) / 0.125, 1) * 48
    return box(box(position="absolute", left=room, top=0, width=1, height=12, background=kit.PALETTE.cool),
               box(position="absolute", left=room if share > 0 else room - wide, top=2, width=max(wide, 1), height=8, background=kit.PALETTE.figure),
               position="relative", width=2 * room + 1, height=12, margin_left="auto")


def count_of(bodies: list[Counted]):
    rows = []
    for each in bodies:
        holds = volume(*each.parts)
        share = holds / each.want - 1
        points, triangles = (sum(len(part.measures[lane]) for part in each.parts) // over for lane, over in ((0, 1), (3, 3)))
        rows.append((each.body, each.way, f"{each.times}", f"{points:,}", f"{triangles:,}",
                     f"{open_edges(each.parts[0])}" if len(each.parts) == 1 else "in 4 parts",
                     f"{surface(*each.parts):.1f}", f"{holds:.2f}", each.rule, f"{each.want:.2f}", f"{share:+.2%}", off_by(share),
                     f"{each.times * holds * each.density:,.0f} g"))
    return kit.table(rows, heads=("Body", "Made by", "Times", "Points", "Triangles", "Open edges",
                                  "Surface, cm²", "Holds, cm³", "By the rule of", "cm³", "Off by", "", "Weighs"),
                     left=[1, 8], grid_template_columns="1.2fr 1.1fr 0.5fr 0.7fr 0.8fr 0.8fr 0.9fr 0.8fr 1.2fr 0.7fr 0.7fr 1fr 0.8fr")


STYLESHEET = [
    kit.STYLESHEET,
    rule(".named", position="absolute", left=-150, top=0, width=300, align_items="center", text_align="center", gap=1),
    rule(".name", font_size=12.5, font_weight=700),
    rule(".beside", width=244, flex_shrink=0, gap=6),
    rule(".way", font_size=20, font_weight=700, letter_spacing="-0.02em", line_height=1.05),
    rule(".stages", gap=20),
    rule(".stage_names", gap=0, padding_left=264),
    rule(".stage_name", flex="1 1 0", text_align="center", font_size=12.5, font_weight=500),
    rule(".crossed", flex="1 1 0", align_items="center", gap=2),
    rule(".outline", position="absolute", left=0, width=1360 / 7, text_align="center", font_size=11, color=kit.PALETTE.cool),
    rule(".reading_of", flex="1 1 0", text_align="center", font_size=11.5, font_weight=500, font_variant_numeric="tabular-nums"),
    rule(".ways", font_size=11, color=kit.PALETTE.cool),
]


@sketch(size=(1440, 5872), pixel_ratio=2, capture_at=0, tags=("Geometry/Meshes",))
def mesh_generators():
    return kit.stage(
        table(),
        kit.section("What was drawn, and what was done", stages(),
                    note="Each way of making, from the drawing at the left to the thing sawn through at the right."),
        kit.section("Any outline, any way", crossing(), note="Each row is one outline, and each column takes any of them.",
                    code="WAYS[column](OUTLINES[row])"),
        kit.section("One number at a time", kit.comparison(map(turned_up, DIALS), columns=2),
                    note="One call for each row, and one word of it turned. Centimetres, where it is a length."),
        kit.section("Where it gives", kit.comparison(map(given_way, CASES), columns=4),
                    note="The hard cases, which are tried first by whoever makes such things."),
        kit.section("Counted", count_of(counted()),
                    note="What each mesh holds, and what its drawing says it should. Slices are the mesh's own, added up a second way. A mesh is flat "
                         "between its points, so it holds a little less than its curves would, and a bevel takes more. The string holds more: each piece "
                         "of its tall wall is two flat triangles on a climb, and stands out along the slant between them."),
        title="Seven ways to make a mesh",
        subtitle="A form is a drawing and what is done to it. Red is what was drawn, and every face that a cut has opened.",
        stylesheet=STYLESHEET)
