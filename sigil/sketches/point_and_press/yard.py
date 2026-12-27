"""The practice yard of a surveying school, as a model on a plaster base: what there is to point at.

``Yard`` is made once for each picture it is seen in, since a body stands in one place at a time. Where the poles are and
how far the table is turned is kept elsewhere, in signals, so that every yard shows the same.
"""

from collections.abc import Callable
from math import atan2, cos, pi, sin

from sigil import Graphics
from sigil.compositor import shader
from sigil.signals import computed, each
from sigil.world import Body, cuboid, cylinder, group, instances, lathe, material, plane, texture

from .lines import upright_to

WIDE, DEEP = 6.4, 4.4                               # the base, in metres
STANDS, HIGH = (-2.05, 1.05), 1.5                   # where the instrument stands, and how high the axis of its telescope is
TRUNNION = STANDS[0], HIGH, STANDS[1]
STAFF, STAFF_HIGH = (0.86, -1.62), 3.0
TABLE, ROUND = (1.72, 1.02), 0.66                   # the middle of the turntable, and its radius
TABLE_HIGH = 0.12
BLOCK = 0.42, 0.52, 0.42
EASED = 0.012                                       # how round its edges are
CORNER = BLOCK[0] / 2, BLOCK[1] / 2, BLOCK[2] / 2   # the corner with the flag, as the block has it
PEGS = [(-0.4 + 0.048 * index, 0.0, 1.62 - 0.2 * index) for index in range(9)]        # ranged in a line, nearly the way one looks
PEG_HIGH = 0.36
WALLS = {"wall": (-1.15, -1.72, 2.9, 0.2, 1.5), "low wall": (0.2, -1.0, 0.2, 1.64, 1.0)}    # middle, width, depth and height
WINDOW = -1.2, 0.62, 0.84, 0.56                     # its middle, its sill, its width and its height
STEPS = [(2.3, -0.62 - 0.27 * index, 1.3, 0.27, 0.14 * (index + 1)) for index in range(5)]
SOIL, PLASTER, RED, INK = "#b5afa3", "#dfdbd0", "#e4002b", "#141410"
PALE, FAR = "#d6d1c5", "#cbc5b8"                   # the ground of the smaller pictures, and what is behind it

SOFT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = length(max(abs(uv - 0.5) * params.size - 0.5 * params.foot, vec2(0.0)));
    let left = clamp(1.0 - away / params.spread, 0.0, 1.0);
    return vec4(vec3(0.0), params.dark * left * left);
}
"""


def dull(color: str, **words: object):
    return material(color, **{"roughness": 0.85, "specular": 0.6} | words)


def shade(width: float, depth: float, spread: float = 0.16, dark: float = 0.5, **place: object) -> Body:
    """The dark about the foot of what stands on a ground, which the light from all round does not leave there by itself."""
    size = width + 2 * spread, depth + 2 * spread
    drawn = shader(SOFT, size=size, foot=(width, depth), spread=spread, dark=dark)
    return plane(*size, rotation=(-pi / 2, 0, 0), cast_shadow=False, pointer_events="none", key="shade",
                 material=material(color_texture=texture(drawn, 256, 256), unlit=True, alpha_mode="blend"), **place)


def ruled() -> Graphics:
    """The top of the base: a line every metre, a lesser one every half, and the letters and figures of the squares."""
    pen, unit = Graphics(1920, 1320), 300
    pen.clear(PLASTER)
    for half in range(13):
        pen.stroke("#c3bdaf" if half % 2 else "#a29b8c")
        pen.stroke_width(1.2 if half % 2 else 2.2)
        across, down = 60 + half * unit / 2, 60 + half * unit / 2
        pen.line(across, 60, across, 1260)
        if half < 9:
            pen.line(60, down, 1860, down)
    pen.no_stroke()
    pen.fill("#6f695d")
    pen.text_style(font_family="Helvetica Neue", font_size=42, font_weight=500)
    pen.text_align("center")
    for index, letter in enumerate("ABCDEF"):
        pen.text(letter, 210 + index * unit, 1304)
    for index in range(4):
        pen.text(f"{index + 1}", 30, 224 + index * unit)
    return pen


def square_of(place) -> str:
    """The name of the square of the base that a place is in."""
    across, deep = min(5, max(0, int(place[0] + 3))), min(3, max(0, int(place[2] + 2)))
    return f"{'ABCDEF'[across]}{deep + 1}"


def staff_face() -> Graphics:
    """A levelling staff: an E and two teeth to a decimetre, every tooth a centimetre, black and red by turns."""
    pen = Graphics(120, 3000)
    pen.clear("#fbfaf6")
    pen.no_stroke()
    for centimetre in range(300):
        tenth, tooth = divmod(centimetre, 10)
        foot = 2990 - 10 * centimetre
        pen.fill(INK if tenth % 2 else RED)
        if tooth < 5:
            pen.rect(8, foot, 40 if tooth % 2 == 0 else 14, 10)
        elif tooth % 2:
            pen.rect(52, foot, 26, 10)
        if tooth == 0:
            pen.text_style(font_family="Helvetica Neue", font_size=33, font_weight=700, letter_spacing=-1)
            pen.text(f"{tenth / 10:.1f}", 53, foot + 9)
    return pen


def bands() -> Graphics:
    """A ranging rod as it is painted: red and white by fifths, and the steel of its shoe."""
    pen = Graphics(16, 600)
    pen.no_stroke()
    for band in range(6):
        pen.fill(RED if band % 2 == 0 else "#f6f3ec")
        pen.rect(0, 100 * band, 16, 100)
    pen.fill("#3b3a37")
    pen.rect(0, 572, 16, 28)
    return pen


def quartered() -> Graphics:
    """A target that is stuck to a wall, black and white by quarters."""
    pen = Graphics(128, 128)
    pen.clear("#fbfaf6")
    pen.no_stroke()
    pen.fill(INK)
    pen.rect(8, 8, 56, 56)
    pen.rect(64, 64, 56, 56)
    return pen


def links() -> Graphics:
    """A panel of wire netting: what is not wire is left out."""
    pen = Graphics(600, 480)
    pen.no_fill()
    pen.stroke("#8b8f8c")
    pen.stroke_width(4)
    for at in range(-480, 601, 40):
        pen.line(at, 0, at + 480, 480)
        pen.line(at + 480, 0, at, 480)
    pen.stroke("#5c605d")
    pen.stroke_width(18)
    pen.rect(0, 0, 600, 480)
    return pen


ROD = [(0.0, 0.0), (0.012, 0.05), (0.016, 0.06), (0.016, 1.195), (0.0, 1.2)]
ROD_HIGH = 1.2
PEG = [(0, 0), (0.046, 0), (0.05, 0.01), (0.05, 0.2), (0.036, 0.235), (0.036, 0.255), (0.056, 0.275), (0.056, 0.315), (0.03, 0.352), (0, PEG_HIGH)]


def pole(place, **handlers: Callable) -> Body:
    """A ranging rod, plumb, whatever it is planted on."""
    return lathe(ROD, position=place, segments=20, key="pole", material=material(color_texture=bands(), roughness=0.35), **handlers)


def plate(place, normal, **handlers: Callable) -> Body:
    """A target on a face that a rod cannot stand on, square to it."""
    turned = upright_to(normal)
    seen = plane(0.2, 0.2, rotation=(-pi / 2, 0, 0), key="target", material=material(color_texture=quartered(), roughness=0.5), **handlers)
    held = group(seen, position=tuple(at + 0.006 * part for at, part in zip(place, normal)))
    held.quaternion = turned
    return held


def staff_turn() -> float:
    """How far the staff is turned, so that it faces the instrument."""
    return atan2(STANDS[0] - STAFF[0], STANDS[1] - STAFF[1])


def turntable(*more, size=1.0, **place) -> tuple[Body, Body]:
    """A round table with a line for every ten degrees, and a block on it with a flag at one corner. Answers it, and the block."""
    block = cuboid(*BLOCK, radius=EASED, position=(0, BLOCK[1] / 2, 0), material=dull("#7f918a", roughness=0.5), key="block")
    flag = group(cylinder(0.006, 0.24, position=(0, 0.12, 0), key="flag", material=dull("#3b3a37")),
                 cuboid(0.13, 0.08, 0.004, position=(0.068, 0.195, 0), key="flag", material=dull(RED, roughness=0.6)),
                 position=(CORNER[0] - 0.014, BLOCK[1], CORNER[2] - 0.014))
    disc = lathe([(0, 0), (ROUND - 0.02, 0), (ROUND, 0.02), (ROUND, TABLE_HIGH - 0.012), (ROUND - 0.012, TABLE_HIGH), (0, TABLE_HIGH)],
                 segments=96, material=dull("#cfc9bb", roughness=0.6), key="turntable")
    rim = [(ROUND * 0.93 * sin(at * pi / 18), TABLE_HIGH + 0.001, ROUND * 0.93 * cos(at * pi / 18)) for at in range(36)]
    ticks = instances(cuboid(0.008, 0.002, 0.05, material=dull(INK)), rim, cast_shadow=False,
                      rotation=[(0, at * pi / 18, 0) for at in range(36)], key="turntable", pointer_events="none")
    return group(disc, ticks, group(block, flag, position=(0, TABLE_HIGH, 0), scale=size), *more, **place), block


def net(**place) -> Body:
    """A panel of wire netting between two posts. A ray meets it in its holes too."""
    return group(plane(1.0, 0.8, position=(0, 0.5, 0), key="net",
                       material=material(color_texture=links(), alpha_mode="mask", double_sided=True, roughness=0.4)),
                 *(cylinder(0.018, 0.94, position=(side * 0.5, 0.47, 0), key="post", material=dull("#5c605d", roughness=0.4)) for side in (-1, 1)), **place)


class Yard:
    """The bodies of one yard, with a name for each. ``survey`` has what they follow."""

    def __init__(self, survey, live: bool = False):
        """With ``live`` it takes the pointer, as the large picture does. The others are only looked at."""
        hears = survey.handlers() if live else {"brake": {}, "yard": {}, "pole": lambda _: {}}
        chalk, pale = dull(PLASTER), dull("#e9e5db")
        self.base = cuboid(WIDE, 0.16, DEEP, radius=0.02, position=(0, -0.081, 0), material=dull("#d3cec2"), key="ground")
        self.ground = plane(WIDE - 0.04, DEEP - 0.04, rotation=(-pi / 2, 0, 0), key="ground",
                            material=dull("white", color_texture=ruled()))
        x, z, width, depth, high = WALLS["wall"]
        middle, sill, wide, tall = WINDOW
        left, right = x - width / 2, x + width / 2
        self.wall = [cuboid(b - a, top - foot, depth, position=((a + b) / 2, (foot + top) / 2, z), material=chalk, key="wall")
                     for a, b, foot, top in ((left, middle - wide / 2, 0, high), (middle + wide / 2, right, 0, high),
                                             (middle - wide / 2, middle + wide / 2, 0, sill),
                                             (middle - wide / 2, middle + wide / 2, sill + tall, high))]
        self.wall.append(cuboid(width + 0.06, 0.05, depth + 0.04, radius=0.012, position=(x, high + 0.025, z), material=pale, key="wall"))
        self.pane = cuboid(wide, tall, 0.012, position=(middle, sill + tall / 2, z), key="glass", pointer_events="none",
                           material=material("#eef6f3", transmission=1, roughness=0.02, ior=1.5))
        x, z, width, depth, high = WALLS["low wall"]
        self.low = [cuboid(width, high, depth, position=(x, high / 2, z), material=chalk, key="low wall"),
                    cuboid(width + 0.04, 0.05, depth + 0.03, radius=0.012, position=(x, high + 0.025, z + 0.015), material=pale, key="low wall")]
        self.steps = [cuboid(wide, high, deep + 0.002, radius=0.006, position=(x, high / 2, z), material=chalk, key=f"step {index + 1}")
                      for index, (x, z, wide, deep, high) in enumerate(STEPS)]
        self.pegs = instances(lathe(PEG, segments=40, material=material("white", roughness=0.42, clearcoat=0.3)), PEGS,
                              color=computed(lambda: [RED if survey.peg() == index else "#efe8d8" for index in range(9)]),
                              key="pegs")
        turn = staff_turn()
        face = plane(0.12, STAFF_HIGH, position=(0, STAFF_HIGH / 2, 0.0151), key="staff",
                     material=material(color_texture=staff_face(), roughness=0.55))
        self.staff = group(cuboid(0.12, STAFF_HIGH, 0.03, position=(0, STAFF_HIGH / 2, 0), key="staff", material=material("#c9a878", roughness=0.5)),
                           face, position=(STAFF[0], 0, STAFF[1]), rotation=(0, turn, 0))
        self.table, self.block = turntable(each(survey.riding, lambda made: pole(made.place, **hears["pole"](made))),
                                           position=(TABLE[0], 0, TABLE[1]), rotation=(0, survey.turned, 0))
        self.lever = group(cylinder(0.014, 0.3, position=(0, 0.15, 0), key="brake", material=material("#d5d6d4", metallic=1, roughness=0.25)),
                           lathe([(0, 0.29), (0.03, 0.3), (0.036, 0.33), (0.024, 0.36), (0, 0.365)], segments=24, key="brake",
                                 material=material(RED, roughness=0.3, clearcoat=0.5)),
                           rotation=computed(lambda: (0, 0, -0.75 if survey.braked() else 0.35)))
        self.brake = group(cuboid(0.14, 0.05, 0.1, radius=0.01, position=(0, 0.025, 0), key="brake", material=dull("#4c4f4b", roughness=0.4)), self.lever,
                           position=(TABLE[0] + ROUND + 0.2, 0, TABLE[1] + 0.35), key="brake of the table", **hears["brake"])
        feet = [shade(w, d, position=(x, 0.003, z)) for x, z, w, d, _ in WALLS.values()] + [
            shade(1.3, 1.35, position=(2.3, 0.003, -1.16)),
            shade(1.9 * ROUND * 0.9, 1.9 * ROUND * 0.9, 0.2, position=(TABLE[0], 0.003, TABLE[1])),
            *(shade(0.05, 0.05, 0.07, 0.55, position=(x, 0.0035, z)) for x, _, z in PEGS)]
        self.all = group(self.base, self.ground, *self.wall, self.pane, *self.low, *self.steps, self.pegs, self.staff, self.table, self.brake,
                         *feet, each(survey.standing, lambda made: pole(made.place, **hears["pole"](made))),
                         each(survey.plates, lambda made: plate(made.place, made.normal, **hears["pole"](made))),
                         key="yard", **hears["yard"])
