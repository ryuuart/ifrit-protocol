"""Solids from outlines, and a mesh read from a file, each over what it was made from and the call that made it.

A star and a plate with a hole are paths pushed into solids, a vase is a
curve turned round an axis, and a crystal is read back from an ``.obj``
the sketch writes as it starts. Each is made once and turns slowly over
one ground, in the look's light, with a round of ticks under it and a
hand that points where its front does.

EDIT THESE FIRST
  PLATE, PROFILE — what is extruded and what is turned.
  CRYSTAL — the corners and the faces of what is written to the file.
"""

import math
import tempfile
from pathlib import Path as FilePath

from sigil import Graphics, Path, kit, shapes, sketch
from sigil.elements import Tree, box, canvas, image, row, rule, text
from sigil.shapes import star
from sigil.solids import extrude, lathe, read
from sigil.world import World, camera, cuboid, material, model

INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash
APART, FLOOR, ROUND = 2.14, -1.36, 0.98  # between the bodies' middles, of the ground, and of the round of ticks on it
WIDE, HIGH, UNIT = 900, 412, 92  # the picture, and how much of it a unit of the scene is
ASIDE = 0.34  # how far right of the bodies' middle the camera looks, where their shadows fall

# A plate is what lies between its two outlines: the inner one runs the other way round.
PLATE = shapes.xywh(-0.85, -0.85, 1.7, 1.7, corner_radius=0.35)
PLATE.extend(shapes.circle(radius=0.42).reversed())

# A vase is drawn to the right of its axis, from the foot up to the lip.
PROFILE = [(0.36, 0.95), (0.5, 0.6), (0.66, 0.2), (0.48, -0.3), (0.22, -0.65), (0.36, -0.95)]
VASE = shapes.curve(PROFILE)

# A crystal: a tip, a belt of six corners and a longer tip below. An .obj counts its corners from 1.
BELT = [(0.62 * math.sin(turn), 0.25, 0.62 * math.cos(turn)) for turn in (math.tau * side / 6 for side in range(6))]
CRYSTAL = "\n".join([
    "v 0 1 0", *(f"v {x} {y} {z}" for x, y, z in BELT), "v 0 -1 0",
    *(f"f 1 {side + 2} {(side + 1) % 6 + 2}" for side in range(6)),
    *(f"f 8 {(side + 1) % 6 + 2} {side + 2}" for side in range(6)),
])


def dots(pen: Graphics, places):
    with pen.state():
        pen.no_stroke()
        pen.fill(INK)
        for x, y in places:
            pen.circle(x, y, 0.05)


def plate_lines(pen: Graphics):
    """The plate's two outlines, and how wide the hole is."""
    pen.path(PLATE)
    pen.stroke(GREY)
    pen.line(-0.42, 0, 0.42, 0)
    for end in (-0.42, 0.42):
        pen.line(end, -0.06, end, 0.06)


def vase_lines(pen: Graphics):
    """The curve and the points it goes through, beside the axis it is turned round."""
    pen.path(VASE)
    dots(pen, PROFILE)
    pen.stroke(GREY)
    pen.line(0, -1.1, 0, 1.1)


def crystal_lines(pen: Graphics):
    """The crystal as the file has it, from the front: every corner, and a line to each it shares a face with."""
    for (x, y, _), (next_x, next_y, _) in zip(BELT, BELT[1:] + BELT[:1]):
        pen.line(x, -y, next_x, -next_y)
        pen.line(0, -1, x, -y)
        pen.line(0, 1, x, -y)
    dots(pen, [(0, -1), (0, 1), *((x, -y) for x, y, _ in BELT)])


def solids(folder: str):
    """Each solid with its name, a line about it, what it was given, what it is made of, its lines and the call that makes it."""
    crystal = FilePath(folder, "crystal.obj")
    crystal.write_text(CRYSTAL, encoding="utf-8")
    return [
        ("Star", "A path pushed into a solid, its edges bevelled.", "10 corners, 0.4 deep", dict(color=RED, roughness=0.45),
         lambda pen: pen.path(star()), lambda: extrude(star(), 0.4, bevel_size=0.05)),
        ("Plate", "An outline that runs the other way round is a hole.", "0.84 across, 0.4 deep", dict(color="#1d1d19", roughness=0.25),
         plate_lines, lambda: extrude(PLATE, 0.4, bevel_size=0.04)),
        ("Vase", "A curve turned round the axis it stands beside.", "6 points", dict(color="#f4f2ed", roughness=0.7, double_sided=True),
         vase_lines, lambda: lathe(VASE)),
        ("Crystal", "Points and faces from a file, made two units long.", "8 corners, 12 faces", dict(color="#8d8778", roughness=0.3),
         crystal_lines, lambda: read(crystal, size=2)),
    ]


def drawn_from(lines, given: str):
    """The lines a solid was made from, two units of them to the height of the well, and what its call was given."""
    def draw(pen: Graphics):
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(pen.height / 2.5)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(0.025)
        lines(pen)

    return kit.well(draw, text(given, classes="caption", position="absolute", left=12, bottom=9), height=196, position="relative")


def ticks():
    """A round of ticks to lie on the ground under a body: thin plates, every ninth the longer."""
    lines = Path()
    for tick in range(36):
        length, thick = (0.12, 0.022) if tick % 9 == 0 else (0.05, 0.011)
        across, up = math.cos(math.tau * tick / 36), math.sin(math.tau * tick / 36)
        lines.extend(shapes.xywh(ROUND - length, -thick / 2, length, thick).transformed((across, up, -up, across, 0, 0)))
    return extrude(lines, 0.004)


def scale(pen: Graphics):
    """A rule of the scene's units along the foot of the picture."""
    pen.stroke(INK)
    pen.stroke_width(1.5)
    pen.line(0, 0, pen.width, 0)
    pen.stroke_width(1)
    pen.translate(pen.width / 2 - ASIDE * UNIT, 0)
    for tenth in range(-44, 52):
        pen.line(tenth * UNIT / 10, 0, tenth * UNIT / 10, 9 if tenth % 10 == 0 else 4)
    pen.no_stroke()
    pen.fill(INK)
    pen.text_style(kit.SANS, 11)
    pen.text_align("center", "top")
    for unit in range(-4, 6):
        pen.text(f"{unit}".replace("-", "\N{MINUS SIGN}"), unit * UNIT, 12)


@sketch(size=(1440, 932), capture_at=2.0)
class Solids:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=[kit.STYLESHEET, rule(".title", font_size=72)])
        # The picture is drawn at twice the size it is shown at, so its edges are fine on any screen.
        self.world = World(2 * WIDE, 2 * HIGH)
        # Each solid is made once; a frame only turns it.
        with tempfile.TemporaryDirectory() as folder:
            made = [(make(), *rest, make) for *rest, make in solids(folder)]
        self.places = [APART * (index - 1.5) for index in range(len(made))]
        ring, ink = ticks(), material(INK, roughness=1, specular=0)
        self.rounds = [model(ring, material=ink, position=(x, FLOOR + 0.004, 0), rotation=(-math.pi / 2, 0, 0)) for x in self.places]
        self.bodies = [model(mesh, material=material(**stuff), position=(x, 0, 0))
                       for x, (mesh, _, _, _, stuff, *_) in zip(self.places, made)]
        self.figures = [
            kit.figure(drawn_from(lines, given), index=index, label=label, code=kit.source(make), caption=caption)
            for index, (_, label, caption, given, _, lines, make) in enumerate(made, 1)]
        # A mesh describes itself: "mesh of 242 points in 196 triangles", and a name for what it holds.
        counts = [(label, *map(int, mesh.describe().split()[2:6:3])) for mesh, label, *_ in made]
        most = max(triangles for *_, triangles in counts)
        self.counts = [(label, f"{points:,}", f"{triangles:,}", box(width=130 * triangles / most, min_width=1, height=8, position="relative", top=4, background=INK))
                       for label, points, triangles in counts]

    def draw(self):
        turned = math.radians(-35 + 12 * self.context.clock.time)
        level, lift = 12 * math.cos(math.radians(17)), 12 * math.sin(math.radians(17))
        self.world.render(kit.studio(
            *(body.replace(rotation=(math.radians(14), turned, 0)) for body in self.bodies),
            *self.rounds,
            *(cuboid(0.035, 0.008, 0.8, position=(x + 0.4 * math.sin(turned), FLOOR + 0.006, 0.4 * math.cos(turned)),
                     rotation=(0, turned, 0), material=material(RED, roughness=1, specular=0)) for x in self.places),
            camera((ASIDE, lift - 0.36, level), (ASIDE, -0.36, 0), orthographic=HIGH / UNIT), reach=4.4, floor=FLOOR))
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("Over one ground", box(
                    image(self.world, width=WIDE, height=HIGH),
                    (text(f"{index}", classes="index", position="absolute", left=WIDE / 2 + (x - ASIDE) * UNIT - 8, bottom=44)
                     for index, x in enumerate(self.places, 1)),
                    canvas(scale, position="absolute", left=0, bottom=0, width=WIDE, height=30), position="relative"),
                    note="The hand under each points where its front does.", code="kit.studio(*solids, camera)"),
                kit.section(
                    "The turn",
                    row(kit.numeral(f"{math.degrees(turned) % 360:.0f}°"), kit.dial(math.pi / 2 - turned, width=92, height=92),
                        justify_content="space-between", align_items="flex-end"),
                    text("round the upright, twelve degrees a second; the dial is seen from above", classes="caption"),
                    kit.section("What is in the mesh", kit.table(
                        self.counts, heads=("", "points", "triangles", ""), grid_template_columns="1fr auto auto 144px"),
                        minor=True, code="mesh.describe()", margin_top=14),
                    code="rotation=(tilt, turn, 0)"),
                spans=(8, 4)),
            kit.section("What each is made from", kit.comparison(self.figures), note="In red, the lines its call was given."),
            title="Solids", subtitle="Three meshes made from paths and one read from a file, each made once. Only the turn is new "
                                     "in a frame.",
        ))
        return self.tree
