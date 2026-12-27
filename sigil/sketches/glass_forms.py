"""Any glass on any body before any page, and what comes of their meeting: the page moved, an edge, and light on the table.

A page is drawn and goes on moving. A glass is how strongly it bends light, what it keeps of each colour and how rough it is. A body
is a shape. None of the three knows of the others. What is seen where they meet is all of one cause, light that takes its way through
the body from surface to surface, and here that light is followed: from the eye, for what is seen, and from the sun, for what is
thrown. The drawings under the figures are the same light once more.

What the eye's light comes to is written down once, as a table of places: where on the page, where on the table, how long it went
through the glass on its way. In every frame a program reads the page itself there. So a page may move behind any body, and what a
glass keeps, or how rough it is, is changed without following anything again. An index is not: another one is another way. The
library's own glass bends once, as light goes in, and shows what the finished frame has at the place that leads to. It is set beside
the followed one, and its words are turned one at a time at the end.

On the table stand a reading lens, a tumbler of water with a rod in it, a paperweight with bubbles, a flask, a stopper, a ball and a
prism, before paper that is lit from behind with dark round it, and over them hangs a wet pane. Under it is what glass does to light,
a figure for each word with a cut through what makes it; one body in three fields; every glass on every body; and four bodies before
every page.

EDIT THESE FIRST: each is one word or one number, and everything else follows.
  STANDING    what stands on the table: a body, the name of its glass, and where. What each shows of the others, and the light that it
              throws, come of it.
  GLASSES     a glass is a name and what it is: `index` bends, `kept` is what is left of red, green and blue after one unit of it,
              `dispersion` parts the colours and `rough` sends light aside. A line more is a row more.
  BODIES      a body is a name and a call that is given a glass. A line more is a column more. glass_forms.bodies makes them: a shape
              with the cells it is of, so that a hollow one is hollow.
  PAGES       what makes a page of a size: a tree, HTML, a program, a scene. A line more is a page more.
  FIELDS      what is round a body, which is what draws its edge.
  SAID        the words that run over the paper. etched() draws its scale.
  HIGH, FROM, LUX, SWING: how high the sun is, where it comes from, how strong it is, and how far it swings to each side.
  SLIT, CARD  the sheet of light that the prism opens, and the card that it ends on.
  LEVEL, STICK: how high the water stands, and the rod in it, from one end to the other.
  BEADS       the drops on the wet pane: where each hangs and how large it is. RUNNER is the one that runs.
  PANELS      in glass_forms.rooms, the lamps and the window that every glass mirrors, and that light which leaves one to the side ends on.
  VIEW        the eye. The followed light is for this one, so that it stands still.
  DIALS       the words that one at a time are changed, and their values. LOOP: seconds for all of it.
"""

from collections.abc import Callable
from functools import cache
from math import asin, atan2, ceil, cos, degrees, inf, pi, radians, sin, sqrt, tau
from typing import NamedTuple

import numpy as np

from glass_forms.bodies import (
    Body, about, box_of, carried, cut, drops, flask, joined, lens, letter, lowered, of_planes, pane, prism, round_ball, tumbler, turning,
)
from glass_forms.cuts import INK, PALE, RED, Cut, cutting
from glass_forms.cuts import ground as ground_line
from glass_forms.effects import COLUMN, GAP, WIDE, effects, letters
from glass_forms.ground import ground, in_a_row
from glass_forms.light import AIR, CROWN, WATER, Cell, Followed, Side, Standing, Stuff, flat, follow, moved, rod, round_y, turned
from glass_forms.rooms import ACROSS, BEHIND, MARGIN, around, before, places, sheet_of, straight, surroundings, whole
from glass_forms.seen import Around, Sheet, View, encoded, look, pixels
from glass_forms.thrown import LAMP, Thrown, opened, thrown
from sigil import Graphics, Path, kit, motion, solids, sketch, use_time
from sigil.compositor import shader, solid, stack
from sigil.elements import Tree, box, canvas, column, row, rule, span, text
from sigil.fills import stripes
from sigil.page import Page
from sigil.signals import computed
from sigil.text import layout
from sigil.world import camera, cuboid, cylinder, directional_light, material, model, plane, scene, texture

LOOP, SWING = 16, 9                             # seconds of a round, and how many degrees the sun swings to each side in it
PHASE = tau / LOOP
UNIT = 220                                      # units of a page behind each unit of a scene


# The glasses. What one is told is what it is, and never how large or how deep.

class Glass(NamedTuple):
    index: float
    kept: tuple[float, float, float] = (1, 1, 1)                # of red, green and blue after one unit
    dispersion: float = 0                       # as the library counts it: 20 over the Abbe number
    rough: float = 0                            # how far aside its surface sends light, as a part of how far on

    def stuff(self) -> Stuff:
        return Stuff(self.index, abbe=20 / self.dispersion if self.dispersion else inf)

    @property
    def colors(self) -> int:
        return 3 if self.dispersion else 1


GLASSES = {
    "Clear": Glass(1.5),
    "Water": Glass(1.33),
    "Dense flint": Glass(1.785, dispersion=0.8),
    "Green": Glass(1.5, (0.06, 0.62, 0.34)),
    "Amber": Glass(1.5, (0.7, 0.11, 0.0008)),
    "Smoked": Glass(1.5, (0.20, 0.16, 0.13)),
    "Frosted": Glass(1.5, rough=0.14),
    "Parted ×10": Glass(1.785, dispersion=8),
}

# The bodies. What one is told is what it is made of, and never what it looks like.

BODIES: dict[str, Callable[[Stuff], Body]] = {
    "Pane": pane,
    "Lens": lens,
    "Ball": round_ball,
    "Tumbler": lambda stuff: lowered(tumbler(stuff, wall=0.075)),
    "Flask": lambda stuff: lowered(flask(stuff, wide=0.44, high=1, wall=0.055, floor=0.13)),
    "Stopper": cut,
    "Letter": letter,
    "Drops": drops,
}


# The pages. Each fills whatever size it is asked for.

def etched(pen: Graphics):
    """A scale along the top, a tick for every five units."""
    pen.text_style(font_family=kit.SANS, font_size=15, font_weight=500)
    for at in range(int(pen.width / 5) + 1):
        pen.stroke(INK)
        pen.stroke_width(1.2)
        pen.line(5 * at, 0, 5 * at, 22 if at % 10 == 0 else 15 if at % 5 == 0 else 9)
        if at % 10 == 0:
            pen.no_stroke()
            pen.fill(INK)
            pen.text(f"{at // 10}", 5 * at + 3, 36)


SAID = "REFRACTION · "


def paper(wide: float, high: float) -> Tree:
    """Paper lit from behind, with room on it: a fine net, a line of type that runs once in a loop, a red rule, a scale, a blue upright.

    What is on it is as large on a small sheet as on a large one."""
    time, size = use_time(), 150
    said = {"font_size": size, "font_weight": 800, "font_family": kit.SANS, "letter_spacing": -0.03 * size}
    length = layout(SAID, **said).width
    net = [stripes((color, line), ("transparent", step - line), angle=angle)
           for step, line, color in ((22, 1.2, "#9aa7b866"), (110, 2, "#5d7fae99")) for angle in ("90deg", "180deg")]
    tree = Tree(wide, high)
    tree.render(box(
        box(position="absolute", top=0, width=15, height="100%", background="#2456c8",
            left=computed(lambda: wide * ((0.8 - time() / LOOP) % 1))),
        kit.ticker(text(SAID, color=INK, line_height=1, white_space="pre", **said), gap=0, flex_shrink=0,
                   scrolled=computed(lambda: (length * time() / LOOP + 0.4 * length) % length)),
        box(height=12, background=RED, flex_shrink=0, margin_top=15),
        canvas(etched, height=46, flex_shrink=0, margin_top=25),
        width=wide, height=high, overflow="hidden", justify_content="center", padding_bottom=10,
        background=stack(solid(PALE), *net)))
    return tree


def halves(wide: float, high: float) -> Graphics:
    """Half pale and half black before each body, with a few thin lines and one of red. Any rim finds a ground that it shows on."""
    pen = Graphics(wide, high)
    pen.clear(PALE)
    pen.no_stroke()
    each = ACROSS * UNIT
    pen.fill(INK)
    middle, step = wide / 2 + len(BODIES) % 2 * each / 2, each / 5      # between two bodies
    for at in range(-ceil(middle / each), ceil(middle / each)):
        pen.rect(middle + each * (at + 0.5), 0, each / 2, high)
    pen.fill("rgb(141 139 147 / 0.6)")
    for x in np.arange((middle + step / 2) % step, wide, step):
        pen.rect(x - 0.8, 0, 1.6, high)
    for y in np.arange((high / 2 + step / 2) % step, high, step):
        pen.rect(0, y - 0.8, wide, 1.6)
    pen.fill(RED)
    pen.rect(0, high / 2 - 3, wide, 6)
    return pen


INDICES = [("1.00", "air"), ("1.31", "ice"), ("1.33", "water"), ("1.36", "alcohol"), ("1.47", "glycerol"), ("1.50", "crown"),
           ("1.62", "flint"), ("1.77", "sapphire"), ("2.42", "diamond")]
HTML = """<!doctype html><style>
  body { margin: 0; background: #141411; color: #f4f2ed; font: 700 54px/1 Helvetica Neue, sans-serif; overflow: hidden }
  main { display: grid; grid-template-columns: repeat(auto-fill, minmax(132px, 1fr)); gap: 0 12px }
  p    { margin: 0; padding: 5px 0 11px; border-top: 4px solid #f4f2ed; letter-spacing: -2px;
         animation: turn 9s infinite; animation-timing-function: step-end }
  i    { display: block; font: 500 15px/1.2 Helvetica Neue, sans-serif; letter-spacing: 0 }
  @keyframes turn { 0% { background: #e4002b } 11.1% { background: #141411 } }
</style><main>""" + "".join(f'<p style="animation-delay: {at % 9 - 9}s">{index}<i>{name}</i></p>'
                            for at, (index, name) in enumerate(INDICES * 20)) + "</main>"

WAVES = """fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let bent = (p.y + 26.0 * sin(p.x / 70.0 + frame.time) + 12.0 * sin(p.x / 31.0 - 1.7 * frame.time)) / 34.0;
    let line = fract(bent);
    let ink = smoothstep(0.0, 0.05, line) * (1.0 - smoothstep(0.42, 0.47, line));
    return mix(params.paper, select(params.ink, params.red, i32(floor(bent)) % 6 == 3), ink);
}"""


def waves(wide: float, high: float):
    """Bands that bend, asked for at every pixel."""
    return texture(shader(WAVES, size=(wide, high), ink=INK, paper=PALE, red=RED), wide, high)


def blocks(wide: float, high: float) -> Tree:
    """A wall of blocks that turn, in a scene of its own."""
    time, step = use_time(), 84
    places = [(column, line) for column in range(int(wide / step) + 2) for line in range(int(high / step) + 1)]

    def block(at, down):
        return cuboid(52, 52, 52, radius=5, position=(step * at - wide / 2, high / 2 - step * (down + 0.5), 0),
                      rotation=computed(lambda: (0.6, 0.7 * time() + (at + down) / 2, 0)),
                      material=material(RED if (at + 2 * down) % 5 == 0 else INK, roughness=0.5))

    tree = Tree(wide, high, background=PALE)
    tree.render(scene(*(block(*place) for place in places), directional_light((-0.5, -0.6, -1), intensity=3000),
                      camera((0, 0, 900), orthographic=high), ambient_intensity=300, tonemap="none"))
    return tree


PAGES: dict[str, Callable] = {
    "Paper": lambda wide, high: paper(wide, high),
    "HTML": lambda wide, high: Page.from_html(HTML, wide, high),
    "Program": lambda wide, high: waves(wide, high),
    "Scene": lambda wide, high: blocks(wide, high),
}


# Where they meet.

def worn(view: View, behind: Around, body: Body, glass: Glass, page, at=(0, 0, 0), dots: float = 760, table=None, **more):
    """A body in a glass before whatever is there, its light followed to the end."""
    seen = look(view, behind, body.mesh, body.cells, at, dots, colors=glass.colors, **more)
    return model(seen.mesh, position=at, material=seen.worn(page, table, glass.kept, glass.rough), cast_shadow=False)


def bent_once(body: Body, glass: Glass, at=(0, 0, 0), **said):
    """The same as the library has it by itself: bent as it goes in, and then on for as far as the body is deep."""
    dark = {"attenuation_color": color_of(glass.kept), "attenuation_distance": 1} if min(glass.kept) < 1 else {}
    made = material(**{"transmission": 1, "roughness": 0, "ior": glass.index, "thickness": body.deep, **dark, **said})
    return model(body.mesh, position=at, material=made, cast_shadow=False)


def color_of(light) -> str:
    return "rgb({:.1f} {:.1f} {:.1f})".format(*(255 * encoded(np.asarray(light, float))))


# The table.

VIEW = View((0, 2.35, 8.2), (0.02, 0.92, 0), fov=21, aspect=1360 / 760)
PAPER = Sheet((0, 1.25, -2.2), 5.7, 2.3)        # where the page stands, and how large. Past it there is dark, which is what glass draws its edge with
TABLE = Sheet((0, 0, 0.55), 12, 5.9)            # and the table under all of it
LEVEL = 0.6                                     # how high the water stands
STICK = (-0.2, 0.15, 0.1), (0.36, 1.42, -0.1), 0.03          # a rod in the tumbler, from one end to the other
BLACK = {"color": "#131312", "roughness": 0.35}
BRASS = {"color": "#f0c377", "metallic": 1, "roughness": 0.3}
SOOT, GILT, LACQUER = (Stuff(1, paint=light) for light in ((0.012, 0.012, 0.012), (0.42, 0.27, 0.09), (0.5, 0.012, 0.03)))


class Stands(NamedTuple):
    body: Callable[[Stuff], Body]
    glass: str
    at: tuple[float, float, float]
    cause: str


def water_glass(stuff: Stuff) -> Body:
    return tumbler(stuff, holds=WATER, level=LEVEL, inside=(rod(*STICK, LACQUER),))


BUBBLES = ((0, 0.17, 0), 0.05), ((0.02, 0.01, 0), 0.08), ((-0.02, -0.19, 0), 0.055)
STANDING = {
    "Reading lens": Stands(lambda stuff: lens(stuff, radius=0.5, curve=1.8), "Clear", (-2.05, 1.36, -1.25),
                           "The page stands nearer to it than its focus, so what is behind it is larger."),
    "Tumbler": Stands(water_glass, "Clear", (-1.72, 0, 0.3),
                      "Glass, water and air, each with a surface. The rod breaks at the water, and under it is wider than it is."),
    "Flask": Stands(lambda stuff: flask(stuff, wall=0.045, floor=0.14), "Green", (-0.05, 0, -0.55),
                    "One glass, pale where it is thin and deep in its foot, where the look goes the long way through."),
    "Paperweight": Stands(lambda stuff: round_ball(stuff, 0.36, BUBBLES), "Amber", (-0.84, 0.36, 0.72),
                          "The sun goes through it as the look does, so its light on the table has its colour. In it are three bubbles."),
    "Ball": Stands(lambda stuff: round_ball(stuff, 0.45), "Clear", (0.98, 1.13, -0.75),
                   "Its focus is half its radius behind it. All of the page is past that, and stands on its head."),
    "Stopper": Stands(lambda stuff: turning(cut(stuff, 0.38), (1, 0.2)), "Clear", (0.76, 0.304, 0.66),
                      "Twenty-six flat faces. Each shows another piece of the page, of the table or of the room."),
    "Prism": Stands(lambda stuff: prism(stuff, 0.5, 0.8, turn=radians(-35.5), cut=0.016), "Dense flint", (1.62, 0.4, 1.3),
                    "A sheet of white light comes in from the left. Violet is turned farther than red."),
}

HIGH, FROM = 39, 66                             # degrees over the table that the sun stands, and how far round to the left from behind the page
SUN = np.array([sin(radians(FROM)) * cos(radians(HIGH)), -sin(radians(HIGH)), cos(radians(FROM)) * cos(radians(HIGH))])
LUX = 0.62                                      # how bright it makes white paper that lies on the table


def holder(name: str) -> list[Cell]:
    """What holds a body up, as light meets it, about where the body itself stands."""
    if name == "Reading lens":
        high = STANDING[name].at[1]
        ring = Cell([Side(np.diag([1.0, 1, 0]), np.zeros(3), -0.532 ** 2), flat((0, 0, 1), 0.026), flat((0, 0, -1), 0.026)], GILT)
        hole = Cell([Side(np.diag([1.0, 1, 0]), np.zeros(3), -0.48 ** 2), flat((0, 0, 1), 0.3), flat((0, 0, -1), 0.3)], AIR)
        return [ring, hole, round_y((0.022, 0.02 - high), (0.022, -0.52), GILT), round_y((0.27, -high), (0.2, 0.05 - high), GILT)]
    if name == "Ball":
        high, size = STANDING[name].at[1], 0.45
        return [round_y((0.24, -high), (0.24, 0.03 - high), SOOT), round_y((0.03, 0.03 - high), (0.03, -size - 0.05), SOOT),
                round_y((0.03, -size - 0.05), (0.14, 0.025 - size), SOOT)]
    return []


@cache
def standing(name: str) -> Body:
    """One of STANDING, with what holds it."""
    stands = STANDING[name]
    body = stands.body(GLASSES[stands.glass].stuff())
    return body._replace(cells=[*holder(name), *body.cells])


@cache
def others() -> dict[str, Standing]:
    """Everything that light can come to on the table but the page and the table: each body, the foot of the page and the card."""
    found = {}
    for name, stands in STANDING.items():
        low, high = (np.array(side(standing(name).mesh.measures[0], axis=0)) + stands.at for side in (np.min, np.max))
        if holder(name):
            low, high = np.minimum(low, (stands.at[0] - 0.27, 0, stands.at[2] - 0.27)), high + 0.03
        if name == "Tumbler":
            high = high + (0, 0.45, 0)
        found[name] = Standing.within(moved(standing(name).cells, stands.at), low, high)
    size, place = map(np.array, FOOT)
    found["Foot"] = Standing.within(moved([box_of(*size, SOOT, cut=0)], place), place - size / 2, place + size / 2)
    middle, facing, face = np.array(CARD[0]), CARD[1], CARD[2]
    card = moved(turned([box_of(face, face, 0.01, Stuff(1, paint=(0.3, 0.29, 0.27)), cut=0)], about(1, atan2(facing[0], facing[2]))), middle)
    found["Card"] = Standing.within(card, middle - face / 2, middle + face / 2)
    return found


@cache
def cast(name: str) -> Thrown:
    """What one of STANDING takes from the light of the table and what it throws on it, counted where it stands about the middle of one."""
    stands = STANDING[name]
    glass, up = GLASSES[stands.glass], stands.at[1]
    cells = [cell if cell.stuff.paint or cell.stuff == AIR or cell.stuff == WATER else cell._replace(stuff=cell.stuff._replace(kept=glass.kept))
             for cell in standing(name).cells]
    return thrown(moved(cells, (0, up, 0)), SUN, 0.95 if up > 1 or not up else 0.6, wide=3.6, dots=640, rays=1000, soft=2.6 if up > 1 else 1.4,
                  height=0.72 * up if up > 1 else up or 0.6)


FOOT = (PAPER.wide + 0.1, 0.09, 0.08), (0, 0.045, PAPER.middle[2] + 0.041)              # a black bar that the page stands in: its size and its middle
SLIT = {"start": (-3.4, 0, 1.15), "way": (1, -0.035, 0.036), "tall": 0.95, "thick": 0.03}
CARD = (2.72, 0.36, -1.35), (-0.45, 0, 1), 0.72         # its middle, the way it faces, and how large it is


@cache
def spectrum():
    stands = STANDING["Prism"]
    return opened(standing("Prism").cells, stands.at, card=CARD[:2], face=CARD[2], **SLIT)


def where_it_crosses(found: Followed) -> np.ndarray:
    """The sheet of light on the faces of the prism, as a surface that is not perfectly clean shows it: white where it comes in, and parted
    where it goes out. Every look is asked at each surface that it comes to, so the lines are mirrored in the glass as anything else is."""
    stands, way = STANDING["Prism"], np.array([SLIT["way"]], float)
    cells = moved(standing("Prism").cells, stands.at)
    crossed = [follow(np.array([SLIT["start"]]) + (0, 0.45, 0), way, cells, bluer) for bluer in (-0.5, 0, 0.5)]
    light, lines = np.zeros((len(found.met), 3)), [(crossed[1].first[0], np.ones(3))] + [(each.at[0], part) for each, part in zip(crossed, np.eye(3))]
    for step, corner in enumerate(found.corners[1:]):
        fresh = found.met & (np.abs(corner - found.corners[step]).sum(1) > 1e-6)
        for line, color in lines:
            off = np.hypot(corner[:, 0] - line[0], corner[:, 2] - line[2]) / SLIT["thick"]
            light += (np.exp(-(1.5 * off) ** 4) * fresh * (2.2 if step == 0 else 1.1))[:, None] * color
    return light


def stands_for(name: str, at):
    """What holds a body up, as it is seen beside it."""
    x, y, z = at
    if name == "Reading lens":
        ring = [(0.505 + 0.027 * cos(turn), 0.027 * sin(turn)) for turn in np.linspace(0, tau, 25)]
        return [model(solids.lathe(ring, segments=192), position=at, rotation=(pi / 2, 0, 0), material=material(**BRASS)),
                cylinder(0.022, y - 0.5, position=(x, (y - 0.5) / 2, z), material=material(**BRASS)),
                model(solids.lathe([(0, 0.05), (0.05, 0.05), (0.25, 0.03), (0.27, 0.015), (0.27, 0), (0, 0)], segments=96),
                      position=(x, 0, z), material=material(**BRASS))]
    if name == "Ball":
        size = 0.45
        return [model(solids.lathe([(0, 0), (0.24, 0), (0.24, 0.03), (0.05, 0.06), (0.03, 0.12), (0.03, y - size - 0.05), (0.14, y - size + 0.01),
                                    (0.14, y - size + 0.025), (0, y - size)], segments=96), position=(x, 0, z), material=material(**BLACK))]
    if name == "Tumbler":
        # Only what stands out over the lip. What is in the glass is seen through it, and drawn by the light that comes from it.
        start, end, radius = (np.array(each) for each in STICK)
        along = (end - start) / np.linalg.norm(end - start)
        start = start + along * (0.7 - start[1]) / along[1]
        turn = (np.arctan2(along[2], along[1]), 0, -asin(along[0]))
        return [cylinder(float(radius), float(np.linalg.norm(end - start)), position=tuple((start + end) / 2 + at),
                         rotation=tuple(map(float, turn)), material=material("#c8102e", roughness=0.2))]
    return []


HUNG = (2.42, 1.62, -0.6)                       # the middle of the wet pane. The edge of the page is behind it
BEADS = [((-0.27, 0.26), 0.095), ((0.27, 0.31), 0.08), ((-0.33, -0.02), 0.06), ((0.3, 0.02), 0.115), ((-0.2, -0.24), 0.12), ((0.21, -0.27), 0.08),
         ((-0.09, 0.4), 0.05), ((-0.36, 0.42), 0.035), ((0.38, -0.12), 0.03), ((0.38, 0.43), 0.032), ((-0.4, -0.38), 0.032), ((0.36, -0.42), 0.03),
         ((-0.15, 0.07), 0.034), ((0.13, 0.2), 0.03), ((0.12, -0.42), 0.034), ((-0.41, 0.14), 0.026), ((0.15, -0.08), 0.026)]
RUNNER = 0.0, 0.052                             # across the pane, where a drop runs down between the others, and how large it is


def wet_pane(page, table, behind: Around):
    """Drops on a sheet of glass, each followed as any other body is. One runs down, and reads the page the lower the lower it is."""
    time, stuff = use_time(), Stuff(1.5)
    slab = box_of(0.96, 1.02, 0.03, stuff, cut=0.006)
    wet = drops(WATER, [((0, 0), 1)], deep=0.8)

    def beads(places) -> list[Body]:
        return [Body(carried(wet.mesh, radius * np.eye(3), (x, y, 0.014)), moved(drops(WATER, [((0, 0), radius)], deep=0.8).cells, (x, y, 0.014)), 0)
                for (x, y), radius in places]

    def seen(bodies: list[Body], *meshes):
        cells = [slab, *(cell for each in bodies for cell in each.cells)]
        return look(VIEW, behind, joined(*meshes, *(each.mesh for each in bodies)), cells, HUNG, 1520)

    still, runs = beads(BEADS), beads([((RUNNER[0], 0), RUNNER[1])])
    fallen = computed(lambda: 0.62 - 1.3 * motion.smoothstep(0.05, 0.8, (time() / LOOP + 0.42) % 1) ** 1.6)
    lower = computed(lambda: (0, -fallen() / PAPER.high))
    x, y, z = HUNG
    return [
        model((hung := seen(still, of_planes(slab, deep=0.03).mesh)).mesh, position=HUNG, material=hung.worn(page, table), cast_shadow=False),
        model((one := seen(runs)).mesh, position=computed(lambda: (x, y + fallen(), z)), material=one.worn(page, table, by=lower),
              visible=computed(lambda: abs(fallen()) < 0.45), cast_shadow=False),
        *(cylinder(0.004, 1.4, position=(x + way * 0.4, y + 0.51 + 0.7, z), material=material(**BRASS), cast_shadow=False) for way in (-1, 1))]


def bench():
    """The table and what stands on it, before a lit page with dark round it."""
    time = use_time()
    swung = computed(lambda: radians(SWING * sin(PHASE * time())))
    names = [name for name in STANDING]
    drawings = in_a_row([cast(name) for name in names])
    feet = [(STANDING[name].at[0], STANDING[name].at[2], cast(name).wide) for name in names]
    lines = spectrum()
    fan = pixels(np.sqrt(np.clip(lines.table / np.quantile(lines.table[lines.table > 0], 0.985), 0, 1)))
    middle, facing, face = CARD
    walls = [(PAPER.middle[0], PAPER.middle[2], PAPER.wide / 2, PAPER.middle[1] + PAPER.high / 2, 0),
             (middle[0], middle[2], face / 2, middle[1] + face / 2, atan2(facing[0], facing[2]))]
    top = computed(lambda: texture(ground(TABLE, about(1, swung()) @ SUN, swung(), feet, drawings, fan, 6.4, walls, lux=LUX, lamp=0.8),
                                   TABLE.wide, TABLE.high, density=230))
    paper_ = whole(PAGES["Paper"](PAPER.wide * UNIT, PAPER.high * UNIT), PAPER.wide, PAPER.high, 450)
    stone = whole(top, TABLE.wide, TABLE.high, 200)
    things = []
    for name, stands in STANDING.items():
        rest = tuple(each for other, each in others().items() if other != name)
        things += [worn(VIEW, around("Studio", PAPER, table=TABLE, others=rest), standing(name), GLASSES[stands.glass], paper_, stands.at, dots=1520,
                        table=stone, lit=where_it_crosses if name == "Prism" else None), *stands_for(name, stands.at)]
    things += wet_pane(paper_, stone, around("Studio", PAPER, table=TABLE, others=(others()["Card"], others()["Foot"])))
    parted = pixels(encoded(lines.card / np.quantile(lines.card[lines.card > 0], 0.9) * 0.9))
    space = scene(
        plane(TABLE.wide, TABLE.high, position=TABLE.middle, rotation=(-pi / 2, 0, 0), material=material(color_texture=top, unlit=True)),
        plane(PAPER.wide, PAPER.high, position=PAPER.middle, material=material(color_texture=paper_, unlit=True)),
        cuboid(*FOOT[0], position=FOOT[1], material=material(**BLACK)),
        *things,
        plane(face, face, position=middle, rotation=(0, atan2(facing[0], facing[2]), 0), material=material(
            "#4a4843", roughness=0.9, double_sided=True, emissive_texture=parted)),
        directional_light(computed(lambda: tuple(about(1, swung()) @ SUN)), color="#fff6ea", intensity=3000, angular_size=f"{LAMP}deg", shadows=True),
        camera(VIEW.eye, VIEW.target, fov=f"{VIEW.fov}deg"),
        environment=surroundings("Studio", 0.35), tonemap="none", background="#0b0b0d", samples=16)
    causes = [(name, stands.glass, stands.cause) for name, stands in STANDING.items()]
    causes.append(("Wet pane", "Water", "A drop is so strong a lens that the page is far past its focus. "
                   "Each holds it upside down, with the dark that is on its right on its left."))
    said = [column(text(span(name, font_weight=700), f"  {glass}", classes="label"), text(cause, classes="caption"), flex="1 1 0", gap=4)
            for name, glass, cause in causes]
    return column(box(space, height=760, flex_shrink=0, overflow="hidden"), row(*said, gap=18), gap=12, flex_shrink=0)


# Glass by itself, seen with no perspective before a page that stands a unit behind it.


@cache
def looked(view: View, name: str, index: float, dispersion: float, at: tuple, room: str, page: Sheet, dots: float, fine: int = 2):
    """A body followed for one eye. What colour its glass is, and what is on the page, is no part of it."""
    body = BODIES[name](Glass(index, dispersion=dispersion).stuff())
    return look(view, around(room, page), body.mesh, body.cells, at, dots, fine=fine, colors=3 if dispersion else 1)


# An edge.

FIELDS = {
    "Page all round": ("White", PALE,
                       "As much light comes from the sides as from behind. All that is left to see is what surfaces in the glass send back."),
    "Bright field": ("Black", PALE, "Light behind, none to the sides. A rim looks to the side, so each is drawn in black."),
    "Dark field": ("Sides", "#0b0b0d", "Two lamps to the sides, none behind. The same rims look to the lamps, and each is drawn in light."),
}


def edges():
    wide, names = (WIDE - 2 * GAP) // 3, ("Ball", "Tumbler", "Stopper")
    view = straight(3 * ACROSS, wide, 150)

    def field(name, where, color, why):
        blank = Graphics(8, 8)
        blank.clear(color)
        page, things = whole(blank, 1, 1, 8), []
        for body, x in zip(names, places(3)):
            # Each stands in the middle of a page of its own that is as wide as it is high, so its edge is as thick on one side as on the other.
            seen = looked(view, body, 1.5, 0, (x, 0, 0), where, Sheet((x, 0, BEHIND), 2.6, 2.6), 300, 3)
            things.append(model(seen.mesh, position=(x, 0, 0), material=seen.worn(page)))
        return column(before(view, *things, page=page, wide=wide, room=where), text(name, classes="label"), text(why, classes="caption"), gap=7)
    return kit.comparison(*(field(name, *each) for name, each in FIELDS.items()), columns=3, gap=GAP)


# Any glass on any body.

ASIDE = 200                                     # how wide the names of the glasses are
EACH, HIGH_EACH = (WIDE - ASIDE) // len(BODIES), 140
IN_A_ROW = straight(ACROSS * len(BODIES), EACH * len(BODIES), HIGH_EACH)


def line_of(glass: Glass, page):
    """One glass on every body."""
    sheet, things = sheet_of(IN_A_ROW), []
    for name, x in zip(BODIES, places(len(BODIES))):
        seen = looked(IN_A_ROW, name, glass.index, glass.dispersion, (x, 0, 0), "Studio", sheet, 2 * HIGH_EACH)
        things.append(model(seen.mesh, position=(x, 0, 0), material=seen.worn(page, None, glass.kept, glass.rough)))
    return before(IN_A_ROW, *things, page=page, wide=EACH * len(BODIES))


def crossing():
    sheet = sheet_of(IN_A_ROW)
    page = whole(halves(sheet.wide * UNIT, sheet.high * UNIT), sheet.wide, sheet.high)
    plain = [bent_once(body(CROWN), GLASSES["Clear"], (x, 0, 0)) for body, x in zip(BODIES.values(), places(len(BODIES)))]

    def named(name, *said):
        return column(text(name, classes="label"), *(text(each, classes="code") for each in said), width=ASIDE, flex_shrink=0,
                      justify_content="center", gap=4, padding_right=16)

    def words(glass: Glass):
        kept = "  ".join(f"{100 * part:.2g}" for part in glass.kept)
        yield f"index {glass.index:g}"
        if min(glass.kept) < 1:
            yield f"keeps {kept} % a unit"
        if glass.dispersion:
            yield f"dispersion {glass.dispersion:g}"
        if glass.rough:
            yield f"rough {glass.rough:g}"

    cuts = []
    for name, call in BODIES.items():
        body = call(CROWN)
        level = 0.12 if name == "Drops" else -0.12
        cuts.append(column(cutting(Cut(-0.6, 0.6, -1.06, 0.55, level), lambda pen, cut, body=body: both(pen, cut, body), EACH - 10),
                           text(f"{measured(body):.2f} off", classes="caption"), width=EACH, gap=4))
    return column(
        row(box(width=ASIDE), *(text(name, classes="label", width=EACH, text_align="center") for name in BODIES)),
        *(row(named(name, *words(glass)), line_of(glass, page)) for name, glass in GLASSES.items()),
        row(named("Clear, bent once", "the library's own glass,", "thickness = the body's"),
            before(IN_A_ROW, *plain, page=page, wide=EACH * len(BODIES)), margin_top=14),
        row(column(text("A cut through each", classes="label"),
                   text("Seen from above, light coming in at the top. Ink is its way to the page. Red is the one bend of the row above, and the "
                        "number is how far from the true place the page is read, on the whole. The ball is 0.92 wide.", classes="caption"),
                   width=ASIDE, flex_shrink=0, padding_right=20, gap=5), *cuts, margin_top=6))


def once(body: Body, across, up):
    """Rays that come straight in, followed, and where the one bend takes them: on from the front for as far as the body is deep."""
    ways = np.tile((0.0, 0, -1), (len(across), 1))
    found = follow(np.stack([across, up, np.full_like(across, 0.6)], 1), ways, body.cells)
    ahead = -(found.facing * ways).sum(1)[:, None]
    bent = ways / 1.5 + found.facing * (ahead / 1.5 - np.sqrt(np.maximum(1 - (1 - ahead ** 2) / 1.5 ** 2, 0)))
    return found, found.first + body.deep * bent


def both(pen: Graphics, cut: Cut, body: Body):
    cut.draw(pen, body.cells)
    across = np.linspace(-0.44, 0.44, 12)
    cut.light(pen, body.cells, across, 0.55, (0, -1), -1)
    found, ends = once(body, across, np.full_like(across, cut.level))
    pen.stroke(RED)
    for x, first, end, met in zip(across, cut.flat(found.first), cut.flat(ends), found.met):
        if met:
            pen.line(*first, *end)
    ground_line(pen, cut, -1)


def measured(body: Body) -> float:
    """How far off the one bend is where the page is, as the middle of all rays that come to the page at all."""
    across, up = (each.ravel() for each in np.meshgrid(np.linspace(-0.45, 0.45, 41), np.linspace(-0.45, 0.45, 41)))
    found, read = once(body, across, up)
    comes = found.met & (found.way[:, 2] < -0.2)
    true = found.at + found.way * ((BEHIND - found.at[:, 2]) / np.minimum(found.way[:, 2], -0.2))[:, None]
    return float(np.median(np.hypot(*(read - true)[comes, :2].T)))


def pages():
    names = "Lens", "Ball", "Tumbler", "Stopper"
    view = straight(2 * ACROSS, COLUMN, 310)
    at, sheet = [(x, y, 0) for y in (view.height / 4, -view.height / 4) for x in (-ACROSS / 2, ACROSS / 2)], sheet_of(view)
    glasses = "Clear", "Clear", "Clear", "Dense flint"

    def shown(call):
        page, things = whole(call(sheet.wide * 280, sheet.high * 280), sheet.wide, sheet.high), []
        for name, place, glass in zip(names, at, map(GLASSES.get, glasses)):
            seen = looked(view, name, glass.index, glass.dispersion, place, "Studio", sheet, 620)
            things.append(model(seen.mesh, position=place, material=seen.worn(page, None, glass.kept, glass.rough)))
        return before(view, *things, page=page, wide=COLUMN)
    return kit.comparison(*(kit.figure(shown(call), label=name, code=kit.source(call)) for name, call in PAGES.items()), gap=GAP)


# One word at a time, on the library's own glass.

DIALS: list[tuple[str, str, tuple, tuple]] = [
    ("ior", "How strongly it bends. Told as against air, so 1 is no glass, and there is no less.", (1, 1.15, 1.33, 1.5, 1.785, 2.42),
     ("air", "", "water", "crown", "dense flint", "diamond")),
    ("thickness", "Told, not found: one number for the whole body, that says how far ahead the bend looks. The same ball at a fifth to five "
                  "times its depth.",
     (0.18, 0.5, 0.92, 1.4, 2.8, 4.6), ("×0.2", "", "its own", "", "", "×5")),
    ("roughness", "How frosted it is. The blur is the same however far the page is.", (0, 0.1, 0.2, 0.35, 0.55, 0.8), ("",) * 6),
    ("attenuation_distance", "How far in it has taken its colour.", (8, 2, 1, 0.5, 0.25, 0.12), ("",) * 6),
    ("dispersion", "How far blue is bent past red: 20 over the Abbe number of a glass. Past 0.8 there is no such glass.", (0, 0.31, 0.55, 0.8, 3, 8),
     ("none", "crown", "flint", "dense flint", "no glass", "no glass")),
]


def dials():
    wide = 880 - 150
    view = straight(6 * ACROSS, wide, 118)
    page = letters(view.height * view.aspect + 2 * MARGIN, view.height + 2 * MARGIN, step=0.3)

    def dial(word, remark, values, names):
        base = {} if word == "ior" else {"thickness": 0.45}
        if word == "attenuation_distance":
            base["attenuation_color"] = "#17a673"
        things = [bent_once(round_ball(CROWN), GLASSES["Clear"], (x, 0, 0), **{**base, word: value}) for x, value in zip(places(6), values)]
        return row(column(text(word, classes="label"), text(remark, classes="caption"), width=150, flex_shrink=0, padding_right=14, gap=4),
                   column(before(view, *things, page=page, wide=wide),
                          row(*(text(span(f"{value:g}", font_weight=700, color=INK), f"  {name}", classes="caption", flex="1 1 0",
                                     text_align="center") for value, name in zip(values, names))), gap=5))
    return [dial(*each) for each in DIALS]


def inward(pen: Graphics):
    """Light from a point in glass, to a surface over it: out, less and less of it, and then none."""
    pen.clear("#0b0b0d")
    with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
        rays_inward(pen)


def rays_inward(pen: Graphics):
    floor, top, middle = pen.height - 26, 96, pen.width * 0.36
    pen.no_stroke()
    pen.fill("#26343b")
    pen.rect(0, top, pen.width, pen.height)
    limit = asin(1 / 1.5)
    for slant in np.radians(np.arange(-64, 80, 6.0)):
        x = middle + (floor - top) * np.tan(slant)
        out = 1.5 * sin(slant)
        whole = abs(slant) >= limit
        lost = 1.0 if whole else 0.5 * (((cos(slant) * 1.5 - sqrt(1 - out ** 2)) / (cos(slant) * 1.5 + sqrt(1 - out ** 2))) ** 2
                                        + ((sqrt(1 - out ** 2) * 1.5 - cos(slant)) / (sqrt(1 - out ** 2) * 1.5 + cos(slant))) ** 2)
        color = "228 0 43" if whole else "244 242 237"
        pen.stroke_width(1.5)
        pen.stroke(f"rgb({color} / 0.95)")
        pen.line(middle, floor, x, top)
        pen.stroke(f"rgb({color} / {max(0.06, lost):.2f})")
        pen.line(x, top, 2 * x - middle, floor)
        if not whole:
            pen.stroke(f"rgb({color} / {1 - lost:.2f})")
            pen.line(x, top, x + 200 * out, top - 200 * sqrt(1 - out ** 2))
    pen.no_stroke()
    pen.fill("#f4f2ed")
    pen.circle(middle, floor, 4)


def meeting():
    every = len(BODIES) * len(GLASSES) * len(PAGES)
    return [
        canvas(inward, height=250, flex_shrink=0),
        kit.numeral(f"{degrees(asin(1 / 1.5)):.1f}°",
                    caption="From under a surface of glass, light that slants more than this does not get out. It is asin(1 / index), so it is "
                            f"{degrees(asin(1 / 1.33)):.1f}° in water and {degrees(asin(1 / 1.785)):.1f}° in the prism, whose glass is dense. "
                            "It draws the rims of the bubbles and the faces of the stopper and the prism that show the table where one looks "
                            "for the page."),
        kit.table([("A glass more", f"+{every // len(GLASSES)}"), ("A body more", f"+{every // len(BODIES)}"),
                   ("A page more", f"+{every // len(PAGES)}"), ("Of all three, by now", f"{every}")], heads=("One line more adds", "pictures")),
        text("Where they meet", classes="label", margin_top=8),
        kit.listing(kit.source(worn), marked=("body", "glass", "page", "look"), font_size=9.5, white_space="pre-wrap"),
        text("What is not shown", classes="label", margin_top=8),
        text("The followed light holds for one eye, so on the table the sun and the page move and the eye does not. Where a surface inside "
             "a body splits light, only what goes on is followed, not what is mirrored back. What each body throws is counted by itself, and as "
             "the sun swings is turned about its foot with it, which is exact only for what is round. Light thrown on another body is not seen "
             "there. Through glass a stand is seen flat, and the spectrum on its card as a grey card. The drop that runs was followed at one height.",
             classes="caption"),
    ]


LOOK = [kit.STYLESHEET, rule(".code", font_size=10.5, overflow_wrap="anywhere")]


@sketch(size=(1440, 5170), capture_at=3, pixel_ratio=2)
def glass_forms():
    return kit.stage(
        bench(),
        kit.section("What it does to light", effects(GLASSES["Green"].kept, GLASSES["Amber"].kept),
                    note="Each figure is one property. Under it is a cut, with the light that made it."),
        kit.section("An edge is lit", edges(), note="One word changed: what is round the glass."),
        kit.section("Any glass on any body", crossing(), note="A row is one glass and a column one body. Every row stands before the same page."),
        kit.section("Before any page", pages(), note="The same four bodies. Each page goes on moving, and none knows what stands before it."),
        kit.columns(
            kit.section("One word at a time", *dials(),
                        note="A ball in the library's own glass, before one page. But for the first two it is told to be 0.45 deep."),
            kit.section("Too flat to leave", *meeting()),
            spans=(8, 4)),
        title="Glass forms",
        subtitle="Any glass, on any body, before any page: the page moved, an edge drawn, and light thrown on the table. "
                 "All three are one light, followed.",
        stylesheet=LOOK)
