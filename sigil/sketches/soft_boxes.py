"""Any light over any surface, as a gaffer knows them: what each light is, what each finish keeps of it, and why.

A light is a size, a distance and a direction. Its size as it is seen from the
subject is how soft its shadows are. What it brings falls off with distance, and
how bright it looks in a mirror does not. Which way it comes from is read on a
face by the shadow of the nose. What the light falls on decides which of the
three is seen: steel shows the lamp itself, plaster only the turn of the form,
skin both, glass nothing but edges.

The large picture is a set of six things that are photographed for a living,
under a small soft box that goes round them, beside the same set seen from a ladder.
Under it every light meets every finish as rows and columns, and then each cause
stands by itself with what was measured of it. Whatever number is printed is
worked out from the scene or read back from a picture of it.

EDIT THESE FIRST, a word or a number each
  LIGHTS: a call each, of a light and what it comes out of. Make ``rect_light`` a ``disk_light`` with a ``radius``, and what is seen,
    mirrored and shaded follows. An entry more is a row more. ``panes`` and ``ring`` part a face, ``body=None`` hides one.
  BODIES: a form and a call that makes its material, each of which may be any other's. An entry more is a column more.
  SET: where each lamp of the large picture stands: how far round, to the right of the camera, how high, how far off and how many
    lux it brings. ON_THE_SET: the lights that stand there, where one is to be other than in the crossing. ON_CARD: its white card.
  MOVES, TRAVEL, LOOP: which of them goes round, how far, half to each side of its place, and the seconds of there and back.
  STOPS: what portrait light is called, by how far round the key is.
  CROSSED: the one place where every light of the crossing stands. FACE: where the key of the six portraits does.
  PAPER, WALL: the sheet they stand on. BOARDS: what a mirror sees beside the lamps. DIM: how much of that is left where it is the
    lamp that a mirror is to show. EVEN: how much light comes from all round.
  GELS: a sheet of film each, by what its maker publishes of it. ONE_GEL: the one that the head is seen under.
  EXPOSURE, TONEMAP: how the picture is taken.
"""

from collections.abc import Callable
from dataclasses import replace
from functools import cache
from math import atan, cos, degrees, log2, pi, radians, tan, tau
from typing import NamedTuple

import numpy as np

from sigil import Frame, Gradient, Graphics, kit, sketch, use_frame, use_time
from sigil.elements import box, canvas, column, row, rule, text
from sigil.kit import LightPanel
from sigil.scales import log
from sigil.signals import computed
from sigil.world import (
    Material, camera, cuboid, cylinder, disk_light, environment, group, material, plane, point_light, rect_light, scene, sphere, spot_light,
)

from soft_boxes import drawings, things
from soft_boxes.lamps import (
    board, boom, bowl, cloth_box, facing, frame, holder, luminance, metered, panes, placed, ring, stand, toward, tube, visible,
)
from soft_boxes.reading import edge, mark, read

CREAM, TUNGSTEN, DAYLIGHT = "#fff1de", "#ffd6a6", "#cfe0ff"

LIGHTS = {
    "Softbox": lambda: visible(rect_light(width=0.6, height=0.6, color=CREAM, shadows=True), cloth_box),
    "Strip": lambda: visible(rect_light(width=0.14, height=1.1, shadows=True), cloth_box),
    "Dish": lambda: visible(ring(disk_light(radius=0.27, shadows=True), hole=0.1), bowl),
    "Bulb": lambda: visible(point_light(radius=0.025, color=TUNGSTEN, shadows=True), holder),
    "Snoot": lambda: visible(spot_light(radius=0.025, inner_cone_angle="4deg", outer_cone_angle="6deg", color=TUNGSTEN, shadows=True), tube),
    "Window": lambda: visible(panes(rect_light(width=1.0, height=1.5, color=DAYLIGHT, shadows=True), 2, 3, bar=0.05), frame),
    "No size": lambda: visible(point_light(shadows=True)),
}


class Body(NamedTuple):
    form: Callable
    call: Callable[[], Material]
    tall: float                                 # how high it is, for the eye of a cell
    over: float = 0.14                          # how far over it that eye stands, to each metre off


BODIES = {
    "Steel": Body(things.shaker, lambda: material("#dcdee2", metallic=1, roughness=0.03), 0.214, 0.03),
    "Satin": Body(things.flask, lambda: material("#d2d4d8", metallic=1, roughness=0.3), 0.179, 0.03),
    "Lacquer": Body(things.bowl, lambda: material("#a3161d", roughness=0.6, clearcoat=1, clearcoat_roughness=0.02), 0.12),
    "Skin": Body(things.bust, lambda: material("#cc9f86", roughness=0.45, specular=0.6), 0.325),
    "Glass": Body(things.bottle, lambda: material(roughness=0, transmission=1, thickness=0.02, attenuation_color="#a9dcc0",
                                                  attenuation_distance=0.08), 0.217),
    "Velvet": Body(things.cushion, lambda: material("#2c1a4a", roughness=1, specular=0, sheen_color="#b9a4e8", sheen_roughness=0.35), 0.13),
    "Plaster": Body(things.ball, lambda: material("#dcd8d0", roughness=0.95, specular=0.3), 0.15),
}


# The large picture.

class Place(NamedTuple):
    azimuth: float
    elevation: float
    away: float
    lux: float
    on: Callable | None = None


FACE_AT = (0.02, 0.345, 0.05)                   # the middle of the face, which every lamp of the set is turned to
# A nose throws a shadow with an end to it only where the light is small and high. So the box of the set is a third as wide as that of
# the crossing, and a surface is lifted off itself by less than it would be, to have the shadow begin at the nose.
ON_THE_SET = {**LIGHTS, "Softbox": lambda: visible(rect_light(width=0.2, height=0.2, color=CREAM, shadows=True, shadow_normal_bias=0.2), cloth_box)}
SET = {
    "Softbox": Place(-45, 45, 0.8, 3.4, boom),
    "Strip": Place(148, 24, 1.1, 4.0, stand),
    "Window": Place(-122, 16, 2.1, 0.22),
}
SWITCHED_OFF = {"Dish": Place(-46, 16, 2.0, 0, stand), "Bulb": Place(-150, 6, 1.5, 0, stand), "Snoot": Place(-172, 12, 1.5, 0, stand)}
MOVES, TRAVEL, LOOP = "Softbox", -90, 16.0
STOPS = {"Butterfly": (0, 15), "Loop": (30, 38), "Rembrandt": (45, 60), "Split": (90, 180)}       # where each is best, and where it ends
STANDS = {                                      # across, up, toward the camera, and the turn
    "Skin": (0.02, 0.12, 0, 0), "Steel": (-0.165, 0, 0.06, 0), "Satin": (-0.272, 0, -0.03, 0), "Lacquer": (0.2, 0, 0.13, 0),
    "Glass": (0.268, 0, -0.06, 0), "Velvet": (-0.03, 0, 0.25, 0.45),
}
CAMERA = {"position": (0.1, 0.48, 3.4), "target": (0, 0.235, 0), "fov": "9.8deg"}
LADDER = {"position": (2.42, 1.62, 1.35), "target": (-0.38, 0.6, -0.08), "fov": "44deg"}
WIDE, HIGH = 900, 720                           # the large picture

# The room.

PAPER, WALL, FAR = "#b3aea5", "#6f6b65", "#45433f"
BOARDS = {
    "Left": LightPanel("-78deg", "4deg", 4, 1.3, 4, "#f2eee8", 0.9),
    "Right": LightPanel("104deg", "6deg", 4, 1.6, 3.6, "#f2eee8", 0.6),
}
DIM = 0.1                                       # how bright they are, to that, where a mirror is to show the lamp it is lit by
EVEN = 0.16
WHITE = 2.6                                     # what is as bright as that is white in the drawing of the room
UNIT, EXPOSURE, TONEMAP = 998, 0.9, "none"      # at UNIT, 1 lux on white is seen at a part in pi of white, and a face of 1 as white
CROSSED = Place(-40, 14, 1.5, 3.0)
FACE = Place(-45, 40, 1.4, 3.4)


@cache
def around(even: float = EVEN, bright: float = 1):
    """What is round a subject: two white boards in a dim room, and the table it stands on."""
    boards = {name: replace(board, illuminance=bright * board.illuminance) for name, board in BOARDS.items()}
    return kit.studio_surroundings(boards, ground="#57534d", ceiling="#26262a", wall="#4b4946", white=WHITE, diffuse=even)


def shown(*parts, **given):
    return scene(*parts, **{"exposure": UNIT * EXPOSURE, "tonemap": TONEMAP, "background": FAR, "environment": around(), **given})


def sheet_of(paper: str = PAPER, wall: str = WALL, far: str = FAR, **shape):
    """A sheet of paper that comes down from the wall, where it is darker, and curves out over the ground."""
    graded = Graphics(16, 512)
    graded.no_stroke()
    graded.fill(Gradient.linear(0, 0, 0, 512, [(far, 0.1), (wall, 0.36), (paper, 0.58)]))
    graded.rect(0, 0, 16, 512)
    return things.sweep(material(color_texture=graded, roughness=0.95, specular=0.2), **shape)


def body(name: str, bodies=BODIES, **placed_at):
    each = bodies[name]
    return group(each.form(each.call()), **placed_at)


def stage(share, lights=ON_THE_SET, bodies=BODIES, moves=MOVES, travel=TRAVEL, ground: Callable = sheet_of, eye=CAMERA, whole: bool = False,
          **given):
    """The set under its lamps, and what stands round it by name. One lamp goes ``travel`` round as ``share`` goes from 0 to 1, half of
    it to each side of its place."""
    stands, stood = {}, []
    for name, (azimuth, *rest) in {**SET, **(SWITCHED_OFF if whole else {})}.items():
        around_it = computed(lambda azimuth=azimuth: azimuth + travel * (share() - 0.5)) if name == moves else azimuth
        if name == "Softbox":
            stood.append(card(SET[name]._replace(azimuth=around_it), ON_CARD, FACE_AT))
            stands["Card"] = stood[-1]
        elevation, away, lux, on = rest
        lamp = lights[name]()
        stands[name] = lamp.rig
        stood.append(placed(lamp, around_it, elevation, away, lux, FACE_AT, on=on if whole else None))
    stood += [body(name, bodies, position=(x, y, z), rotation=(0, turn, 0)) for name, (x, y, z, turn) in STANDS.items()]
    plinth = cylinder(0.115, 0.12, position=(0.02, 0.06, -0.026), material=material("#2a2927", roughness=0.5))
    return shown(*stood, plinth, ground(), camera(**eye, near=0.05), **given), stands


def pattern(round_: float) -> str:
    """What a portrait light so many degrees round is called."""
    return next(name for name, (_, ends) in STOPS.items() if abs(round_) <= ends)


# Every light over every finish.

def bench(light: str, name: str, bodies=BODIES, **given):
    """A cell of the crossing. The eye stands so far off that each body is as high in its picture as any other."""
    tall, lamp = bodies[name].tall, LIGHTS[light]()
    away, middle = 7.2 * max(tall, 0.15), 0.46 * tall
    for part in lamp.parts:
        part.shadow_normal_bias = 3                         # nearer to itself, a round thing puts specks of shade on its own lit side
        if not lamp.is_ball:
            part.shadow_samples = max(96, 256 // len(lamp.parts))       # with fewer, the places that a light is asked at show as a weave
    return shown(placed(lamp, *CROSSED[:4], (0, middle, 0)), body(name, bodies), sheet_of(),
                 camera((0, middle + bodies[name].over * away, away), (0, middle, 0), fov="11.4deg", near=0.05),
                 **{"environment": around(bright=DIM), **given})


def alone(light: str, **given):
    """A light by itself, turned a little from the eye. All are seen from one distance, so they are at one scale."""
    lamp = LIGHTS[light]()
    metered(lamp, *CROSSED[3:1:-1])
    for part in lamp.parts:
        part.shadows = False
    lamp.rig.rotation = 0, 0.45, 0
    return shown(lamp.rig, plane(9, 9, position=(0, 0, -2), material=material("#8d8983", unlit=True)),
                 camera((0, 0, 5), (0, 0, -0.1), fov="19deg", near=0.05), **given)


def on_a_ball(light: str, made: Callable[[], Material]):
    """One light over a ball and nothing else, for a picture to measure."""
    def make(**taken):
        lamp = LIGHTS[light]()
        rig = placed(lamp, *CROSSED[:4])
        for part in lamp.parts:
            part.shadows = False                # there is nothing for one to fall on
        return scene(rig, sphere(0.08, material=made()), camera((0, 0, 1.4), fov="7.6deg", near=0.05),
                     environment=None, ambient_intensity=0, background="black", **taken)
    return make


BEFORE_IT = 0.3                                 # how far before a wall a card stands, to which a light counts
FINEST = 0.05                                   # how much of the wall is measured at the least, for the narrowest of edges


def by_rule(lamp, away: float = CROSSED.away) -> float:
    """How wide the edge of a shadow is by geometry, from a tenth of the light to nine tenths of it, for a light of any shape."""
    return lamp.most * BEFORE_IT / away


def looked_at(rule: float) -> float:
    """How much of the wall is measured for an edge that is to be so wide."""
    return max(FINEST, 5 * rule)


def across_an_edge(make: Callable, away: float, wide: float):
    """So much of a wall, with a card before it that hides the left half of a light straight ahead, from between the two."""
    def made(**taken):
        rig = placed(make(), 0, 0, away + BEFORE_IT, 2, (0, 0, 0))
        return scene(rig, cuboid(2, 3, 0.004, position=(-1, 0, BEFORE_IT), material=material("black", roughness=1, specular=0)),
                     plane(4, 4, material=material("white", roughness=1, specular=0)),
                     camera((0, 0, 0.28), (0, 0, 0), fov=2 * atan(wide / 2 / 0.28), near=0.01), environment=None, ambient_intensity=0,
                     background="black", **taken)
    return made


ROUGHNESSES = 0.03, 0.12, 0.2, 0.3, 0.45, 0.6, 0.75


@cache
def crossing_read():
    """What is printed under the cells: the mark of each light on a ball of each finish that has one, how its length goes with
    roughness, and how wide the edge of its shadow is."""
    shiny = [name for name in ("Steel", "Satin", "Lacquer") if name in BODIES]
    drawn = [name for name in ("Strip", "Softbox", "Window", "Dish", "No size") if name in LIGHTS]
    scenes = [on_a_ball(light, BODIES[name].call) for light in LIGHTS for name in shiny]
    scenes += [on_a_ball(light, lambda rough=rough: material("#dcdee2", metallic=1, roughness=rough)) for light in drawn for rough in ROUGHNESSES]
    edged = {**LIGHTS, "Softbox, in 16": IN_PARTS}
    walls = {light: looked_at(by_rule(make())) for light, make in edged.items()}
    scenes += [across_an_edge(make, CROSSED.away, walls[light]) for light, make in edged.items()]
    pictures = iter(read(scenes, UNIT))
    whole = pi * (144 / 2 * 0.08 / 1.4 / tan(radians(3.8))) ** 2
    marks = {(light, name): mark(next(pictures), whole) for light in LIGHTS for name in shiny}
    lengths = {light: [(rough, mark(next(pictures), whole)[1]) for rough in ROUGHNESSES] for light in drawn}
    edges = {light: (by_rule(make()), edge(next(pictures), walls[light])[0]) for light, make in edged.items()}
    return marks, lengths, edges


def spelled(share: float, longer: float) -> str:
    return f"{100 * share:.2g}% of it, {longer:.1f} : 1" if share >= 0.001 else "a speck"


# Near and far.

SIDE_BY_SIDE = 0.62, 1.25, 2.5                  # how far the box is, in metres
WALL_BEHIND = -1.3


def wall(color: str = "#a5a099", z: float = WALL_BEHIND, **size):
    return plane(8, 5, position=(0, 1.5, z), material=material(color, roughness=1, specular=0))


def table(color: str = "#a5a099"):
    return plane(8, 6, position=(0, 0, 0), rotation=(-pi / 2, 0, 0), material=material(color, roughness=1, specular=0))


CHEEK = (-0.06, 0.225, 0.05)


def near_and_far(away: float, **given):
    return shown(placed(LIGHTS["Softbox"](), -38, 34, away, 3.4, CHEEK), body("Skin", position=(-0.06, 0, 0)),
                 body("Steel", position=(0.165, 0, 0.05)), wall(), table(), camera((0, 0.22, 2.6), (0.02, 0.19, 0), fov="9.2deg", near=0.05),
                 **{"environment": around(bright=DIM), **given})


def left_for_the_wall(away: float) -> float:
    """What the wall straight behind the head gets of a lamp that is so far off, to what a cheek that is turned to the lamp gets."""
    out = toward(-38, 34)
    way = np.array([CHEEK[0], CHEEK[1], WALL_BEHIND]) - np.add(CHEEK, away * out)
    far = float(np.linalg.norm(way))
    return (away / far) ** 2 * float(way @ -out) / far * -way[2] / far


@cache
def falling_off() -> dict:
    """One box whose face is kept as bright, farther and farther off: what a dull ball and a lacquered one give back at most."""
    def lit_from(away, made):
        def make(**taken):
            lamp = LIGHTS["Softbox"]()
            rig = placed(lamp, -38, 34, away, 2)
            for part in lamp.parts:
                part.intensity, part.shadows = pi * part.width * part.height / luminance(part.color), False      # a face as bright as white
            return scene(rig, sphere(0.08, material=made), camera((0, 0, 1.4), fov="7.6deg", near=0.05), environment=None,
                         ambient_intensity=0, background="black", **taken)
        return make

    aways = 0.5, 0.8, 1.25, 2, 3.2, 5
    dull, coated = material("#d0d0d0", roughness=1, specular=0), material("#0a0a0a", roughness=1, clearcoat=1, clearcoat_roughness=0.02)
    pictures = read([lit_from(away, made) for made in (dull, coated) for away in aways], UNIT)
    peaks = [float(np.percentile(picture, 99.98)) for picture in pictures]
    return {"a dull ball": [*zip(aways, peaks[:len(aways)])], "its shine, lacquered": [*zip(aways, peaks[len(aways):])]}


# Size is an angle.

ANGLES = {"Small, near": (0.3, 1.0), "Large, far": (0.75, 2.5), "Large, near": (0.75, 1.0)}      # how wide the box is, and how far


def wide_box(wide: float) -> Callable:
    return lambda: visible(rect_light(width=wide, height=wide, color=CREAM, shadows=True))


def cast(wide: float, away: float, **given):
    """A post and a ball on the ground, from high enough to see the whole of what they cast."""
    plaster = BODIES["Plaster"].call()
    return shown(placed(wide_box(wide)(), -62, 34, away, 3.0, (0.06, 0.05, 0)), group(things.post(plaster), position=(-0.12, 0, -0.03)),
                 group(things.ball(plaster, 0.06), position=(0.03, 0, 0.16)), table("#c4bfb6"),
                 camera((0.12, 1.5, 1.5), (0.1, 0.05, 0.02), fov="17deg", near=0.05), **given)


# What stands before a light.

BLACK = lambda: material("#0b0b0b", roughness=1, specular=0, double_sided=True)


def between(target, light: Place, share: float, *made):
    """Things on the way from a subject to a lamp, ``share`` of the way there, turned as the lamp is."""
    way = toward(light.azimuth, light.elevation)
    return group(*made, position=tuple(np.add(target, share * light.away * way)), rotation=facing(tuple(way), (0, 0, 0)))


CUT = Place(-42, 30, 1.3, 3.4)
AT_THE_FACE = (0, 0.225, 0.05)


def slats():
    """Ten of them, with a gap in the middle of the way, by which a lamp is still mirrored in what stands there."""
    return [cuboid(0.3, 0.03, 0.003, position=(0, 0.06 * (line - 4.5), 0), material=BLACK()) for line in range(10)]


def flag():
    """A black board whose lower edge is in the middle of the way."""
    return [cuboid(0.7, 0.4, 0.004, position=(0, 0.2, 0), material=BLACK())]


def cut_wide(wide: float, share: float) -> float:
    """How wide the edge is at the face of what stands ``share`` of the way to a square light."""
    return 0.8 * wide * share / (1 - share)


# Of one large light the renderer asks what its middle sees, and dims the whole of it by that. Laid out of sixteen, each part is
# asked by itself, so that what stands before it cuts it, on a wall and in a mirror.
def in_parts(wide: float) -> Callable:
    return lambda: visible(panes(rect_light(width=wide, height=wide, color=CREAM, shadows=True, shadow_normal_bias=3), 4, 4, bar=0, samples=1024),
                           cloth_box)


IN_PARTS, SMALL_BOX = in_parts(0.6), in_parts(0.2)
CLEAR_BULB = lambda: visible(point_light(radius=0.008, color=TUNGSTEN, shadows=True), holder)


def cut_scene(light: Callable, *before, subject: Callable | None = None, **given):
    """A head before a wall, under a light and what stands before it."""
    return shown(placed(light(), *CUT[:4], AT_THE_FACE), *before, subject() if subject else body("Skin"), wall(z=-0.32), table(),
                 camera((0, 0.27, 2.5), (0.06, 0.18, 0), fov="10.5deg", near=0.05), **given)


def in_chrome(light: Callable, *before, **given):
    """The same light and what stands before it, in a chrome ball where the face was."""
    return shown(placed(light(), *CUT[:4], AT_THE_FACE), *before, sphere(0.1, position=(0, 0.225, 0), material=BODIES["Steel"].call()),
                 camera((0, 0.225, 2.5), (0, 0.225, 0), fov="4.9deg", near=0.05), **{"environment": around(bright=DIM), **given})


CUTS = (
    ("Slats before a clear bulb", CLEAR_BULB, lambda: between(AT_THE_FACE, CUT, 0.5, *slats()),
     f"Hard bars, their edges {1000 * 0.69 * 0.016:.0f} mm wide. A light of 16 mm draws whatever is before it."),
    ("The same before the box", IN_PARTS, lambda: between(AT_THE_FACE, CUT, 0.5, *slats()),
     "Gone. Each place still sees half of a face that is 60 cm wide. In the chrome they should lie across the mark, and only dim it."),
    ("The snoot", LIGHTS["Snoot"], lambda: None, "A pool with a soft rim, and nothing on the wall round it."),
    ("A flag by a box of 20 cm", SMALL_BOX, lambda: between(AT_THE_FACE, CUT, 0.8, *flag()),
     f"The edge is {100 * cut_wide(0.2, 0.8):.0f} cm wide on the face, which is more than the face: half the light, and no line."),
    ("The same flag by the face", SMALL_BOX, lambda: between(AT_THE_FACE, CUT, 0.13, *flag()),
     f"The edge is {100 * cut_wide(0.2, 0.13):.1f} cm wide. The brow is out, and the mouth has all of the light."),
)
FEATHER = 45
NEAR_ONE, FAR_ONE = (-0.146, 0.07, -0.073), (0.207, 0.07, 0.06)       # seen from the box, 45 cm off and 58, and 40 degrees apart
ON_THE_TWO = {"position": (0.035, 0.22, 2.5), "target": (0.035, 0.19, 0), "fov": "14deg"}


def two_balls(feather: float, **given):
    """Two plaster balls and a box at the left, which is turned so far past the near one, toward the far one and beyond."""
    plaster, gained = BODIES["Plaster"].call(), 1 / cos(radians(feather))
    return shown(placed(SMALL_BOX(), -20, 30, 0.45, 3.0 * gained, NEAR_ONE, feather=-feather),
                 *(group(things.ball(plaster, 0.07), position=(x, 0, z)) for x, _, z in (NEAR_ONE, FAR_ONE)), wall(z=-0.75), table(),
                 camera(**ON_THE_TWO, near=0.05), **{"environment": around(bright=DIM), **given})


# A face.

KEY = lambda: visible(spot_light(radius=0.1, inner_cone_angle="20deg", outer_cone_angle="25deg", color=CREAM, shadows=True), bowl)


class Card(NamedTuple):
    """A white card that gives back what the key gives it. Nothing in the renderer does, so a lamp stands before it."""
    azimuth: float = 82
    elevation: float = -6
    away: float = 0.34
    wide: float = 0.55
    white: float = 0.9


ON_CARD = Card(76, -7, 0.75, 0.4)              # that of the large picture, just out of it at the right


def card(key: Place, card: Card = Card(), target=AT_THE_FACE):
    """The card and the lamp that stands before it, as bright as white paper is in what of the key falls on it."""
    lamp = visible(rect_light(width=card.wide, height=card.wide, color=CREAM, shadows=True, shadow_samples=64), board, body=None)
    rig = placed(lamp, card.azimuth, card.elevation, card.away, 1, target)

    def given():
        at, around_it = card.away * toward(card.azimuth, card.elevation), key.azimuth
        way = key.away * toward(around_it() if callable(around_it) else around_it, key.elevation) - at
        far = float(np.linalg.norm(way))
        lux = key.lux * (key.away / far) ** 2 * max(0.0, float(way @ -at) / (far * card.away))
        return card.white * lux * lamp.area / luminance(CREAM)
    lamp.parts[0].intensity = computed(given) if callable(key.azimuth) else given()
    return rig


def portrait(azimuth: float, elevation: float, *more, light: Callable = KEY, eye=None, exposure: float = 1.0, **given):
    return shown(placed(light(), azimuth, elevation, FACE.away, FACE.lux, AT_THE_FACE), body("Skin"), *(make() for make in more),
                 plane(8, 5, position=(0, 1.5, -1.1), material=material("#5d5a55", roughness=1, specular=0)),
                 eye or camera((0, 0.2, 2.5), (0, 0.185, 0), fov="7.7deg", near=0.05), **given)


FACES = (
    ("Butterfly", -2, 50, "High and straight in front. The nose's shadow lies under it.", ()),
    ("Loop", -32, 36, "The shadow slides to the side, and stops short of the cheek's.", ()),
    ("Rembrandt", -46, 42, "The two meet, and leave a triangle of light on the far cheek.", ()),
    ("Split", -90, 6, "Half a face. The far eye is out.", ()),
)
FILLED = (
    ("And a white card", -46, 42, "A card just out of the picture gives back a share of the key. A lamp stands in for what it gives.",
     (lambda: card(FACE),), "card"),
    ("And a strip behind", -46, 42, "An edge of light parts the dark side from the ground.",
     (lambda: placed(LIGHTS["Strip"](), 142, 14, 1.0, 3.4, AT_THE_FACE),), "strip"),
)


PLAIN = {"Skin": Body(things.bust, lambda: material("white", roughness=1, specular=0), 0.325)}


def cheeks(*more) -> Callable:
    """The head in white plaster with no shine, for how much light comes to each cheek."""
    def make(**taken):
        return scene(placed(KEY(), -46, 42, FACE.away, FACE.lux, AT_THE_FACE), body("Skin", PLAIN), *(each() for each in more),
                     camera((0, 0.195, 3), (0, 0.195, 0), orthographic=0.2, near=0.05), environment=around(), background="black", **taken)
    return make


def cheeks_on_the_set(share: float) -> Callable:
    """The same of the head in the large picture, with the lamps where they then are."""
    x, y, z, _ = STANDS["Skin"]
    eye = {"position": (x, y + 0.195, z + 3), "target": (x, y + 0.195, z), "orthographic": 0.2}
    return lambda **taken: stage(lambda: share, bodies={**BODIES, **PLAIN}, eye=eye, **taken)[0]


@cache
def ratios() -> list[float]:
    """How many times as much light comes to the near cheek as to the side of the far one: with the key, a card, a strip, and on the set."""
    def one(picture):
        near, far = (picture[69:75, 72 + place - 3:72 + place + 3].mean() for place in (-34, 40))
        return near / far
    return [one(picture) for picture in read([cheeks(), *(cheeks(*more) for *_, more, _ in FILLED), cheeks_on_the_set(0.5)], UNIT, across=4)]


def feathered() -> list[float]:
    """How many times as much light the near ball gives back as the far one, straight at them and turned past them: the mean of the
    fifth of each that gives most."""
    eye, aimed = np.array(ON_THE_TWO["position"]), np.array(ON_THE_TWO["target"])
    ahead = (aimed - eye) / np.linalg.norm(aimed - eye)
    upright = np.cross((1, 0, 0), ahead)

    def one(picture, at):
        way = np.subtract(at, eye)
        unit = 72 / tan(radians(float(ON_THE_TWO["fov"][:-3]) / 2)) / (way @ ahead)
        y, x = np.mgrid[:144, :144]
        seen = np.sort(picture[np.hypot(x - 72 - unit * way[0], y - 72 + unit * (way @ upright)) < 0.95 * 0.07 * unit])
        return seen[-len(seen) // 5:].mean()
    return [one(picture, NEAR_ONE) / one(picture, FAR_ONE)
            for picture in read([lambda feather=feather, **taken: two_balls(feather, **taken) for feather in (0, FEATHER)], UNIT, across=2)]


# Glass.

FIELD = 0.147, 0.14, -0.3                       # half as wide and half as high as what is right behind the glass, and how far behind
PAST = 2                                        # how many times wider the scene is than what is shown of it


def solid():
    """Glass that is as thick as the eye's rays need to be bent by, past what is right behind it and out to what stands at the sides."""
    return material(roughness=0, transmission=1, thickness=0.5, attenuation_color="#a9dcc0", attenuation_distance=2)


def before(panel: str, height: float):
    """A bottle and a stemmed glass before a white panel with dark at its sides, before a black card with white at its sides, or with a
    window at the left. A rim sees what is at the sides, and glass shows only what is in the scene, so the scene goes on past its picture."""
    white, black, grey = (material(color, unlit=True) for color in ("#f6f4ef", "#0b0b0c", "#2b2a29"))
    wide, high, back = FIELD
    middle, dark = (0, 0.125, back), "#0a0a0a"
    boards = {"Bright field": [plane(2 * wide, 2 * high, position=middle, material=white)],
              "Dark field": [plane(4.4 * wide, 3.4 * high, position=np.add(middle, (0, 0, -0.02)), material=white),
                             plane(2 * wide, 2 * high, position=middle, material=black)],
              "From the side": [plane(4, 3, position=middle, material=grey)]}[panel]
    seen = Graphics(2048, 1024)
    seen.no_stroke()
    seen.fill("#060606")
    seen.rect(0, 0, 2048, 1024)
    if panel == "From the side":
        seen.fill("white")
        for at in range(2):
            for line in range(3):
                seen.rect(1024 - 640 + 92 * at, 300 + 96 * line, 80, 84)
    ground = plane(1.4, 1.1, position=(0, -0.001, 0.3), rotation=(-pi / 2, 0, 0), material=material("#0e0e0f", roughness=0.18))
    taken = scene(things.glasses(solid()), *boards, ground,
                  camera((0, 0.14, 2.4), (0, 0.112, 0), fov=2 * atan(PAST * tan(radians(3.3))), near=0.05),
                  environment=environment(seen, intensity=2.6 if panel == "From the side" else 1.1, diffuse=0.2), background=dark,
                  exposure=UNIT, tonemap=TONEMAP, position="absolute", left=f"{50 - 50 * PAST}%", top=f"{50 - 50 * PAST}%",
                  width=f"{100 * PAST}%", height=f"{100 * PAST}%")
    return box(taken, classes="take", height=height)


# Colour.

def three_colours(**given):
    white = material("#e6e3dc", roughness=1, specular=0)
    lamps = [placed(visible(spot_light(radius=0.03, inner_cone_angle="15deg", outer_cone_angle="19deg", color=color, shadows=True)),
                    side * 15, 14, 1.8, 2.7 * luminance(color), (0, 0.2, 0))
             for side, color in ((-1, "#ff0000"), (0, "#00ff00"), (1, "#0000ff"))]
    return shown(*lamps, group(things.ball(white, 0.07), position=(0, 0.13, 0)), cuboid(0.012, 0.14, 0.012, position=(0, 0.07, 0), material=white),
                 plane(4, 3, position=(0, 1, -0.32), material=white), table("#e6e3dc"),
                 camera((0, 0.26, 2.6), (0, 0.16, 0), fov="9.4deg", near=0.05), **{"environment": around(0.02), **given})


def warm_and_cold(**given):
    warm = visible(rect_light(width=0.5, height=0.5, color="#ff8a3c", shadows=True))
    cold = visible(rect_light(width=0.14, height=1.1, color="#3c7dff", shadows=True))
    return shown(placed(warm, -62, 22, 1.1, 1.7, AT_THE_FACE), placed(cold, 116, 14, 1.0, 1.9, AT_THE_FACE), body("Skin"),
                 plane(8, 5, position=(0, 1.5, -1.1), material=material("#3d3b39", roughness=1, specular=0)),
                 camera((0, 0.2, 2.5), (0, 0.19, 0), fov="8.6deg", near=0.05), **{"environment": around(0.05), **given})


class Gel(NamedTuple):
    """A sheet of coloured film: how much of daylight it lets through, in hundredths, and what colour that then has, as x and y."""
    passes: float
    x: float
    y: float

    @property
    def color(self) -> str:
        """The colour as a screen has it, with the most of it at full."""
        light = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]) @ (
            self.x / self.y, 1, (1 - self.x - self.y) / self.y)
        light = np.clip(light / light.max(), 0, 1)
        return "#" + "".join(f"{round(255 * each):02x}" for each in np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055))


GELS = {                                        # as the maker of them, Lee Filters, publishes them, for daylight
    "201 Full CTB": Gel(34.0, 0.228, 0.233), "204 Full CTO": Gel(55.4, 0.437, 0.392), "106 Primary Red": Gel(9.3, 0.699, 0.285),
    "139 Primary Green": Gel(11.9, 0.196, 0.712), "119 Dark Blue": Gel(3.1, 0.142, 0.054),
}
ONE_GEL = "201 Full CTB"


def under_a_gel(gel: Gel, share: float, **given):
    """The head under a dish with a gel on it, which brings so much of what it would bring without."""
    lamp = visible(spot_light(radius=0.1, inner_cone_angle="20deg", outer_cone_angle="25deg", color=gel.color, shadows=True), bowl)
    return shown(placed(lamp, -40, 34, FACE.away, FACE.lux * share, AT_THE_FACE), body("Skin"),
                 plane(8, 5, position=(0, 1.5, -1.1), material=material("#5d5a55", roughness=1, specular=0)),
                 camera((0, 0.2, 2.5), (0, 0.19, 0), fov="7.4deg", near=0.05), **{"environment": around(0.05), **given})


# The sheet.

def picture(made, height: float | None = None, inset=None):
    """A scene in a frame that it fills, with a small one over its corner where there is one."""
    return box(made, box(inset, classes="inset") if inset else None, position="relative", height=height, flex_shrink=0)


@sketch(size=(1440, 6215), capture_at=LOOP / 4, pixel_ratio=2)
def soft_boxes():
    time = use_time()
    share = computed(lambda: 0.5 - 0.5 * cos(tau * time() / LOOP))
    round_ = computed(lambda: abs(TRAVEL) * share())
    return kit.stage(
        opening(share, round_),
        crossed(),
        kit.section("Near and far", *distance_row(), note="One box at three distances, metered each time to bring the cheek the same light."),
        kit.section("Its size is an angle", *angle_row(), note="How soft a shadow is goes by how wide the light is seen from where it falls."),
        kit.section("Cut it", *cut_rows(), note="What stands before a light. In the corner, a chrome ball in the place of the face."),
        kit.section("A face", *face_rows(), note="The shadow of the nose says where the key is. One hard dish, with a grid on it."),
        kit.section("Glass has no surface to light, only edges", glass_row(), note="What stands behind it lights it."),
        kit.section("Gels add", colour_row(), note="A coloured light takes away what it is not. Two together give back more."),
        kit.section("One word changed", swaps(share), note="The set again, made by the same call."),
        title="Any light, any surface",
        subtitle="A light is a size, a distance and a direction. What it falls on decides which of the three you see.",
        footer="Not shown, since the renderer has no way to it: a cloth, a gel or a scrim before a lamp, which would stop its light as a wall does; "
               "the edge of a flag across what a mirror shows of one light; the light that one thing throws on another, for which a lamp "
               "stands before the card; the grid of a gridded box; a wall of glass with two sides, for a ray is bent once and by a thickness "
               "that is said; and the red that skin has at the edge of a shadow.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".take", position="relative", flex_shrink=0, overflow="hidden"),
            rule(".name", position="absolute", left=0, top=0, width=90, text_align="center", font_size=11, font_weight=700,
                 color=kit.DARK.foreground),
            rule(".live", color="#ff4a5e"),
            rule(".crossing", display="grid", gap=(12, 8)),
            rule(".inset", position="absolute", right=8, bottom=8, width=84, height=84, border=(1, "solid", "#ffffff55")),
            rule(".code", font_size=10), rule(".caption", font_size=11), rule(".pattern", font_size=30, font_weight=700, letter_spacing=-0.6),
            rule(".nothing", position="absolute", left=0, right=0, top=62, text_align="center", color=kit.DARK.foreground, font_size=11),
        ])


def opening(share, round_):
    space, _ = stage(share, position="absolute", inset=0)
    set_, stands = stage(share, eye=LADDER, whole=True, samples=4, background="#0d0d0d", position="absolute", inset=0)
    names = [(text(name, classes=["name", {"live": name == MOVES}]), stood) for name, stood in stands.items()]

    @use_frame
    def follow(frame: Frame):
        for name, rig in names:
            held = rig.bounds
            x, y = set_.to_local(*set_.project((held.center[0], held.max[1], held.center[2]))[:2])
            name.translate_x, name.translate_y = min(max(x - 45, 0), 444 - 90), max(y - 18, 6)

    softbox = ON_THE_SET[MOVES]()
    spot = SET[MOVES]
    face = metered(softbox, spot.lux, spot.away)
    return box(
        box(space, classes="take", width=WIDE, height=HIGH),
        column(
            box(set_, *(name for name, _ in names), classes="take", height=300),
            row(kit.numeral(computed(lambda: f"{round_():.0f}°"), font_size=128),
                column(text(computed(lambda: pattern(round_())), classes="pattern"),
                       text(f"is what the light on the face is called, with the box so far round and {spot.elevation}° up.", classes="caption"),
                       gap=4, width=190, padding=(20, 0, 0, 0)),
                justify_content="space-between"),
            kit.table([("From the face", f"{spot.away:g} m"), ("Seen from there", f"{degrees(2 * atan(softbox.wide / 2 / spot.away)):.0f}° wide"),
                       ("Its face", f"{face:.1f} × white"), ("Near cheek to far, at 45°", f"{ratios()[-1]:.1f} : 1")]),
            row(canvas(lambda pen: drawings.plan_of(pen, round_(), {name: at for name, (at, _) in STOPS.items()}), width=170, height=150, flex_shrink=0),
                kit.listing("lamp = visible(rect_light(...), cloth_box)", "placed(lamp, azimuth, elevation,", "       away, lux)", marked="visible",
                            font_size=10, flex="1 1 0"), gap=16),
            gap=12, flex="1 1 0", min_width=0),
        display="flex", flex_direction="row", gap=16)


def crossed():
    marks, lengths, edges = crossing_read()

    def told(light: str, name: str) -> str:
        if (light, name) in marks:
            return spelled(*marks[light, name])
        return f"edge {1000 * edges[light][1]:.0f} mm" if name == "Plaster" else ""

    def row_of(light: str):
        lamp = LIGHTS[light]()
        face = metered(lamp, CROSSED.lux, CROSSED.away)
        seen = degrees(2 * atan(lamp.wide / 2 / CROSSED.away))
        yield box(text(light, classes="label"), text(kit.source(LIGHTS[light]).replace("(", "(\u200b"), classes="code"),
                  text(f"{seen:.0f}° wide, face {face:,.{1 if face < 100 else 0}f} × white" if lamp.area else "No face, so no shape and no softness.",
                       classes="caption"))
        yield box(box(alone(light, height=140), None if lamp.area else text("Nothing to see", classes="nothing"), position="relative"), gap=5)
        for name in BODIES:
            yield box(bench(light, name, height=140), text(told(light, name), classes="caption"), gap=5)

    return kit.section("Every light over every surface", box(
        text(""), text("The light itself", classes="label"),
        *(text(name, classes="label") for name in BODIES),
        *(part for light in LIGHTS for part in row_of(light)),
        classes="crossing", grid_template_columns=f"188px repeat({len(BODIES) + 1}, 1fr)"),
        kit.columns(
            kit.well(kit.chart({name: along for name, along in lengths.items()}, x=(0, 0.75), y=log((0.9, 14)), marked="Strip",
                               y_ticks={1: "1", 2: "2", 5: "5", 10: "10"}), place="stretch", padding=14, height=344),
            column(text("How many times longer than wide the mark is on a ball of metal, against how rough the metal is. At 1 it is round, whatever the "
                 "light was. So a strip is only worth its shape on what is smoother than about a third.", classes="caption"),
                kit.table([(light, *(f"{1000 * each:.0f} mm" for each in both)) for light, both in edges.items()],
                          heads=("Edge of a shadow", "worked out", "read back")),
                text("One straight light reads a sixth narrow, for its shadow is let go early on the outer side. Laid out of sixteen it reads true. "
                     f"A light with no size reads {1000 * edges['No size'][1]:.0f} mm, which is the grain of the map that its shadow is looked up in.",
                     classes="caption"), gap=10),
            spans=(8, 4)),
        note="Each is metered to bring the same light to one place, 1.5 m off. Under a cell, what of a ball of that finish is at least half as bright as "
             "its brightest place and how long that part is, and how wide the edge of a shadow is 30 cm behind what casts it.")


def distance_row():
    def one(away: float):
        lamp = LIGHTS["Softbox"]()
        face = metered(lamp, 3.4, away)
        return kit.figure(near_and_far(away, height=300), label=f"{away:g} m",
                          caption=f"The box is {degrees(2 * atan(lamp.wide / 2 / away)):.0f}° wide and {face:.1f} × white, all of which the steel "
                          f"can only show as white. The wall behind gets {left_for_the_wall(away):.0%} of what the cheek gets.")
    lines = falling_off()
    yield kit.comparison(
        *map(one, SIDE_BY_SIDE),
        kit.figure(kit.well(kit.chart(lines, x=log((0.5, 5)), y=log((0.002, 2)), marked="its shine, lacquered", x_ticks={0.5: "0.5 m", 1: "1", 2: "2", 5: "5"},
                                      y_ticks={0.01: "0.01", 0.1: "0.1", 1: "1"}), place="stretch", padding=12, height=300),
                   label="Bring it closer, and the skin gains",
                   caption="The shine does not. A mirror shows the face of the lamp, which is as bright from anywhere. One box, its face kept as bright."))


def angle_row():
    on_the_wall = 0.8
    read_back = [edge(shot, on_the_wall) for shot in
                 read([across_an_edge(wide_box(wide), away, on_the_wall) for wide, away in ANGLES.values()], UNIT, across=3)]

    def one(name, wide, away, width, along):
        seen = degrees(2 * atan(wide / 2 / away))
        return kit.figure(cast(wide, away, height=250), canvas(lambda pen: drawings.profile(pen, along), height=44),
                          label=name, code=f"{wide:g} m wide, {away:g} m off",
                          caption=f"{seen:.0f}° wide. The edge of a shadow is {100 * width:.0f} cm across, 30 cm behind what casts it.")
    yield kit.comparison(
        *(one(name, *sizes, *measured) for (name, sizes), measured in zip(ANGLES.items(), read_back)),
        kit.figure(kit.well(lambda pen: drawings.section(pen, [(name, *sizes) for name, sizes in ANGLES.items()], BEFORE_IT), place="stretch",
                            padding=12, height=294),
                   label="Why", caption="From between the two outer rays only a part of the light is seen. That is the edge, in red."))


def cut_rows():
    figures = [kit.figure(picture(cut_scene(light, before(), height=250), 250, in_chrome(light, before(), width="100%", height="100%")),
                          label=name, caption=said)
               for name, light, before, said in CUTS]
    straight, past = feathered()
    pair = kit.figure(row(two_balls(0, height=250, flex="1 1 0"), two_balls(FEATHER, height=250, flex="1 1 0"), gap=6),
                      label=f"Straight at them, and turned {FEATHER}° past",
                      caption=f"The box is at the upper left. The near ball gives back {straight:.1f} times as much as the far one, and then "
                      f"{past:.1f}. The far one is now before the face of the box, and the near one at its side.")
    yield kit.comparison(*figures, pair, columns=3)
    yield text("The box is laid out of sixteen smaller lights here. What stands before a light dims the whole of it, and cannot part one face, "
               "neither on the wall nor in the chrome.",
               classes="caption")


def face_rows():
    key, filled, rimmed, _ = ratios()

    def one(name, azimuth, elevation, said, more=(), extra=None, ratio=None):
        others = {"card": (("card", 82, 0.4, False),), "strip": (("strip", 142, 0.12, True),)}.get(extra, ())
        return kit.figure(portrait(azimuth, elevation, *more, height=268), canvas(lambda pen: drawings.little_plan(pen, azimuth, others), height=110),
                          label=name,
                          code=f"{abs(azimuth)}° round, {elevation}° up" + (f", {ratio:.1f} : 1" if ratio else ""),
                          caption=said)
    yield kit.comparison(*(one(*each, ratio=key if each[0] == "Rembrandt" else None) for each in FACES),
                         *(one(*each, ratio=ratio) for each, ratio in zip(FILLED, (filled, rimmed))))
    yield kit.comparison(*(
        kit.figure(portrait(-24, 24, light=LIGHTS[name], eye=camera((0, 0.205, 1.2), (0, 0.2055, 0), fov="2.1deg", near=0.05), height=118),
                   label=name, caption=said)
        for name, said in (("Softbox", "The eye carries a picture of the light: a square,"), ("Dish", "a ring round its cup,"),
                           ("Bulb", "a point,"), ("Window", "or a window with its bars."))))


def glass_row():
    return kit.comparison(
        *(kit.figure(before(panel, height=300), label=panel, caption=said) for panel, said in (
            ("Bright field", "A white panel straight behind, with dark at its sides. The rims find the dark."),
            ("Dark field", "A black card straight behind, with white at its sides. The rims find the white."),
            ("From the side", "One window at the left, and a mark of it on every curve that turns to it."))),
        kit.figure(canvas(lambda pen: drawings.rims(pen, False), height=146), canvas(lambda pen: drawings.rims(pen, True), height=146),
                   label="Where a rim looks",
                   caption="At its edge glass bends the eye's rays away to the side. In red, those that find the other of light and dark."))


def colour_row():
    return kit.comparison(
        kit.figure(three_colours(height=300), label="Red, green and blue", caption="White together. Each shadow is what the other two make."),
        kit.figure(warm_and_cold(height=300), label="Warm and cold", caption="Two colours turn a form with neither of them bright."),
        column(
            kit.figure(kit.table([(row(box(width=22, height=12, background=gel.color), name, gap=8, align_items="center"), f"{gel.passes:.0f}%",
                                   f"{log2(100 / gel.passes):.1f}", f"{luminance(gel.color):.0%}") for name, gel in GELS.items()],
                                 heads=("Gel", "lets through", "stops", "colour alone")),
                       label="What a gel costs",
                       caption="Of daylight, as Lee Filters publishes it. The last is what a light of that colour keeps of a white one here: it has a "
                               "colour and no gel, so what the film takes has to be taken from its lumens."),
            gap=14),
        kit.figure(row(*(under_a_gel(GELS[ONE_GEL], share, height=300, flex="1 1 0") for share in (GELS[ONE_GEL].passes / 100, 1)), gap=6),
                   label=f"{ONE_GEL}, as it is and metered",
                   caption=f"The lamp as it was, and turned up by the {log2(100 / GELS[ONE_GEL].passes):.1f} stops that the gel takes."),
        columns=4)


NEARER = {"position": (-0.04, 0.4, 3.4), "target": (-0.04, 0.268, 0.03), "fov": "6.6deg"}
AT_THE_STEEL = {"position": (-0.09, 0.4, 3.4), "target": (-0.085, 0.262, 0.03), "fov": "4.4deg"}


def swaps(share):
    def changed(label, code, caption, eye=NEARER, **words):
        return kit.figure(stage(share, height=330 * HIGH / WIDE, eye=eye, samples=4, environment=around(bright=DIM), **words)[0],
                          label=label, code=code, caption=caption)
    disc = lambda: visible(disk_light(radius=0.3, color=CREAM, shadows=True), bowl)
    steel = Body(things.bust, BODIES["Steel"].call, 0.325)
    return kit.comparison(
        changed("Another light", "disk_light(radius=0.3)", "Round in the steel, and so soft on the face that the nose has hardly a shadow.", AT_THE_STEEL,
                lights={**ON_THE_SET, "Softbox": disc}),
        changed("Another one moves", 'moves="Strip"', "The box stays, and the edge of light runs round the dark side.", moves="Strip", travel=-60),
        changed("Another finish", "Body(bust, STEEL)", "A face is only what it mirrors.", bodies={**BODIES, "Skin": steel}),
        changed("Another curve", 'tonemap="neutral"', "The same light, but what is dark takes on colour.", tonemap="neutral"))
