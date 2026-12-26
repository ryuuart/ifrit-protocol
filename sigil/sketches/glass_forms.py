"""Any glass on any body before any page, and what comes of their meeting: the page moved, an edge, and light on the table.

A page is drawn and goes on moving. A glass is how strongly it bends light, what it keeps of each colour and how rough it is. A body
is a shape. None of the three knows of the others. What is seen where they meet is all of one cause, light that takes its way through
the body from surface to surface, and here that light is followed: from the eye, for what is seen, and from the sun, for what is
thrown. The drawings under the figures are the same light once more.

The library's own glass bends once, as light goes in, and looks on from there for a distance it is told. It is the material here too,
and what it is told is where the followed light comes out: its ``normal_texture`` is a drawing of the facing whose one bend leads
there, its ``color_texture`` of what is left of the light by then, and its ``emissive_texture`` of the room, where a look ends past
the edge of the picture. What the surface itself mirrors is left to the coat, which keeps the body's own facing. So one drawing of a
cause reaches three words, a page may move behind it, and a glass is swapped without following anything again.

On the table stand a reading lens, a tumbler of water with a rod in it, a ball, a paperweight with bubbles, a flask, a stopper and a
prism, before paper that is lit from behind with dark round it. Under it is what glass does to light, a figure for each word with a
cut through what makes it; one body in three fields; every glass on every body; four bodies before every page; and one ball of the
library's own glass for which one word at a time is changed.

EDIT THESE FIRST: each is one word or one number, and everything else follows.
  STANDING    what stands on the table: a body, the name of its glass, and where. The light that each throws comes of it.
  GLASSES     a glass is a name and what it is: `index` bends, `kept` is what is left of red, green and blue after one unit of it,
              `said` is any other word of a material. A line more is a row more.
  BODIES      a body is a name and a call that is given a glass. A line more is a column more. glass_forms.bodies makes them: a shape
              with the cells it is of, so that a hollow one is hollow.
  PAGES       what makes a page of a size: a tree, HTML, a program, a scene. A line more is a page more.
  FIELDS      what is round a body, which is what draws its edge.
  SAID        the words that run over the paper. etched() draws its scale.
  HIGH, SUN, LUX, SWING: how high the sun is, where it comes from, how strong it is, and how far it swings to each side.
  SLIT, CARD  the sheet of light that the prism opens, and the card that it ends on.
  LEVEL, STICK: how high the water stands, and the rod in it, from one end to the other.
  PANELS      in glass_forms.rooms, the lamps and the window that every glass mirrors, and that light which leaves one to the side ends on.
  VIEW        the eye. The followed light is for this one, so that it stands still.
  DIALS       the words that one at a time are changed, and their values. LOOP: seconds for all of it.
"""

from collections.abc import Callable
from functools import cache
from math import asin, cos, degrees, pi, radians, sin, sqrt, tau
from typing import NamedTuple

import numpy as np

from glass_forms.bodies import (
    Body, about, carried, cut, drops, flask, lens, letter, lowered, pane, prism, round_ball, tumbler, turning,
)
from glass_forms.cuts import INK, PALE, RED, Cut, cutting, ground
from glass_forms.effects import COLUMN, GAP, WIDE, effects, letters
from glass_forms.light import CROWN, WATER, Stuff, follow, moved, rod
from glass_forms.rooms import ACROSS, BEHIND, ROOMS, around, before, places, straight, surroundings
from glass_forms.seen import Around, View, encoded, look, pixels
from glass_forms.thrown import Thrown, opened, thrown
from sigil import Gradient, Graphics, Image, Path, kit, motion, shapes, sketch, solids, use_frame, use_time
from sigil.compositor import shader, solid, stack
from sigil.elements import Tree, box, canvas, column, row, rule, span, text
from sigil.fills import stripes, turbulence
from sigil.page import Page
from sigil.signals import computed
from sigil.text import layout
from sigil.world import (
    Mesh, camera, cuboid, cylinder, directional_light, group, instances, material, model, plane, scene, texture,
)

LOOP, SWING = 16, 9                             # seconds of a round, and how many degrees the sun swings to each side in it
PHASE = tau / LOOP
UNIT = 220                                      # units of a page behind each unit of a scene


# The glasses. What one is told is what it is, and never how large or how deep.

class Glass(NamedTuple):
    index: float
    kept: tuple[float, float, float] = (1, 1, 1)                # of red, green and blue after one unit
    said: dict = {}                             # what else its material is told

    def stuff(self) -> Stuff:
        return Stuff(self.index, abbe=20 / self.said["dispersion"] if "dispersion" in self.said else 64)


GLASSES = {
    "Clear": Glass(1.5),
    "Water": Glass(1.33),
    "Dense flint": Glass(1.785, said={"dispersion": 0.8}),
    "Green": Glass(1.5, (0.06, 0.62, 0.34)),
    "Amber": Glass(1.5, (0.78, 0.2, 0.004)),
    "Smoked": Glass(1.5, (0.20, 0.16, 0.13)),
    "Frosted": Glass(1.5, said={"roughness": 0.8, "clearcoat_roughness": 0.4}),
    "Parted ×10": Glass(1.785, said={"dispersion": 8}),
}

# The bodies. What one is told is what it is made of, and never what it looks like.

BODIES: dict[str, Callable[[Stuff], Body]] = {
    "Pane": pane,
    "Lens": lens,
    "Ball": round_ball,
    "Tumbler": lambda stuff: lowered(tumbler(stuff)),
    "Flask": lambda stuff: lowered(flask(stuff, wide=0.44, high=1)),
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
    """Paper lit from behind, with room on it: a fine net, a line of type that runs once in a loop, a red rule, a scale, a blue upright."""
    time, size = use_time(), 0.3 * high
    said = {"font_size": size, "font_weight": 800, "font_family": kit.SANS, "letter_spacing": -0.03 * size}
    length = layout(SAID, **said).width
    net = [stripes((color, line), ("transparent", step - line), angle=angle)
           for step, line, color in ((22, 1.2, "#9aa7b866"), (110, 2, "#5d7fae99")) for angle in ("90deg", "180deg")]
    tree = Tree(wide, high)
    tree.render(box(
        box(position="absolute", top=0, width=0.03 * high, height="100%", background="#2456c8",
            left=computed(lambda: wide * ((0.8 - time() / LOOP) % 1))),
        kit.ticker(text(SAID, color=INK, line_height=1, white_space="pre", **said), gap=0, flex_shrink=0,
                   scrolled=computed(lambda: (length * time() / LOOP + 0.4 * length) % length)),
        box(height=0.024 * high, background=RED, flex_shrink=0, margin_top=0.03 * high),
        canvas(etched, height=46, flex_shrink=0, margin_top=0.05 * high),
        width=wide, height=high, overflow="hidden", justify_content="center", padding_bottom=0.02 * high,
        background=stack(solid(PALE), *net)))
    return tree


def halves(wide: float, high: float) -> Graphics:
    """Half pale and half black before each body, with thin lines and one of red. Any rim finds a ground that it shows on."""
    pen = Graphics(wide, high)
    pen.clear(PALE)
    pen.no_stroke()
    each = ACROSS * UNIT
    pen.fill(INK)
    for at in range(round(wide / each)):
        pen.rect(each * (at + 0.5), 0, each / 2, high)
    pen.fill("#8d8b93")
    for x in np.arange(0, wide, each / 10):
        pen.rect(x - 0.7, 0, 1.4, high)
    for y in np.arange(high / 2 % (each / 10), high, each / 10):
        pen.rect(0, y - 0.7, wide, 1.4)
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

def worn(view: View, behind: Around, body: Body, glass: Glass, at=(0, 0, 0), dots: float = 760, **said):
    """A body in a glass before whatever is there, its light followed to the end."""
    seen = look(view, behind, body.mesh, body.cells, at, dots)
    return model(seen.mesh, position=at, material=seen.worn(glass.kept, **glass.said, **said), cast_shadow=False)


def bent_once(body: Body, glass: Glass, at=(0, 0, 0), **said):
    """The same as the library has it by itself: bent as it goes in, and then on for as far as the body is deep."""
    dark = {"attenuation_color": color_of(glass.kept), "attenuation_distance": 1} if min(glass.kept) < 1 else {}
    made = material(**{"transmission": 1, "roughness": 0, "ior": glass.index, "thickness": body.deep, **dark, **glass.said, **said})
    return model(body.mesh, position=at, material=made, cast_shadow=False)


def color_of(light) -> str:
    return "rgb({:.1f} {:.1f} {:.1f})".format(*(255 * encoded(np.asarray(light, float))))


# The table.

VIEW = View((0, 2.0, 8.2), (0, 0.93, 0), fov=22, aspect=1360 / 760)
WALL, EDGE = -2.2, -2.35                        # where the page stands, and where the table ends
SHEET = 5.7, 2.3                               # how large the page is. Past it there is dark, which is what glass draws its edge with
LEVEL = 0.6                                     # how high the water stands
STICK = (-0.24, 0.15, 0.06), (0.36, 1.42, -0.1), 0.03          # a rod in the tumbler, from one end to the other
STONE = 0.60, 0.575, 0.53                       # how much of each colour the table sends back


class Stands(NamedTuple):
    body: Callable[[Stuff], Body]
    glass: str
    at: tuple[float, float, float]
    cause: str


def water_glass(stuff: Stuff) -> Body:
    return tumbler(stuff, holds=WATER, level=LEVEL, inside=(rod(*STICK, Stuff(1.5, solid=True)),))


STANDING = {
    "Reading lens": Stands(lambda stuff: lens(stuff, radius=0.5, curve=1.8), "Clear", (-2.0, 1.36, -1.25),
                           "The page stands nearer to it than its focus, so what is behind it is larger."),
    "Tumbler": Stands(water_glass, "Clear", (-1.6, 0, 0.4),
                    "Glass, water and air, each with a surface. The rod breaks at the water and doubles at the wall."),
    "Ball": Stands(lambda stuff: round_ball(stuff, 0.47), "Clear", (-0.7, 1.12, -0.5),
                   "Its focus is half its radius behind it. All of the page is past that, and stands on its head."),
    "Paperweight": Stands(lambda stuff: round_ball(stuff, 0.38, (((0, 0.17, 0), 0.05), ((0.02, 0.01, 0), 0.08), ((-0.02, -0.19, 0), 0.055))),
                          "Clear", (-0.36, 0.38, 0.85),
                          "Three bubbles. Each spreads what the ball gathers, and its rim mirrors all that comes to it."),
    "Flask": Stands(flask, "Amber", (0.95, 0, -0.65),
                    "One glass, pale where it is thin and deep in its foot, where the look goes the long way through."),
    "Stopper": Stands(lambda stuff: turning(cut(stuff, 0.4), (1, 0.2)), "Clear", (0.66, 0.32, 0.8),
                      "Twenty-six flat faces. Each shows another piece of the page, or of the room."),
    "Prism": Stands(lambda stuff: prism(stuff, 0.5, 0.8, turn=radians(-35.5)), "Dense flint", (1.62, 0.4, 1.3),
                    "A sheet of white light comes in from the left. Violet is turned farther than red."),
}

HIGH = 36                                       # degrees over the table that the sun stands, far behind it and to the left
SUN = np.array([sin(radians(38)) * cos(radians(HIGH)), -sin(radians(HIGH)), cos(radians(38)) * cos(radians(HIGH))])
LUX = 3300
PEAK = 14                                       # the most times brighter than bare that light on the table is drawn


@cache
def cast(name: str) -> Thrown:
    """The light that one of STANDING throws. It is counted where the body stands about the middle of a table."""
    stands = STANDING[name]
    height = stands.at[1]
    body = stands.body(GLASSES[stands.glass].stuff()._replace(kept=GLASSES[stands.glass].kept))
    middle = height if height else 0.55
    return thrown(moved(body.cells, (0, height, 0)), SUN, 0.8 if not height else 0.62, wide=3.8, dots=560, rays=600, soft=1.6, height=middle)


def as_drawn(name: str) -> tuple[Image, Image]:
    """What a body takes from the table's light and what it adds to it, a drawing each."""
    light = cast(name).light
    return pixels(encoded(np.minimum(light, 1))), pixels(encoded(np.maximum(light - 1, 0) / PEAK))


SLIT = {"start": (-3.4, 0, 1.15), "way": (1, -0.035, 0.036), "tall": 0.95, "thick": 0.03}
CARD = (2.72, 0.36, -1.35), (-0.45, 0, 1), 0.72         # its middle, the way it faces, and how large it is


@cache
def spectrum():
    stands = STANDING["Prism"]
    body = stands.body(GLASSES[stands.glass].stuff())
    return opened(body.cells, stands.at, card=CARD[:2], face=CARD[2], **SLIT)


def table(turned):
    """The stone, whose colour is told the shade of each body and whose own light is told what that body gathers.

    The library's glass lets no light through to what is behind it from a lamp, so both are drawings, of one count of rays. They
    turn with the sun about the foot of what threw them.
    """
    wide, deep = 12.0, 6.4
    per, back = 160, EDGE
    shade, glow = Graphics(wide * per, deep * per), Graphics(wide * per, deep * per)
    drawings = {name: as_drawn(name) for name in STANDING if name != "Prism"}
    grain = turbulence("#cdc8be", "#e8e4da", type="fractalNoise", base_frequency=(0.012, 0.03), num_octaves=5, seed=5)
    dusk = Gradient.linear(0, 0, 0, deep * per, [("#4a4a50", 0), ("#b9b6b2", 0.24), ("white", 0.48)])
    fan = pixels(encoded(spectrum().table / np.quantile(spectrum().table[spectrum().table > 0], 0.985) * 0.55))

    @use_frame
    def drawn(_):
        shade.clear("white")
        shade.image(grain, 0, 0, wide * per, deep * per)
        with shade.layer(blend_mode="multiply"):
            shade.no_stroke()
            shade.fill(dusk)
            shade.rect(0, 0, wide * per, deep * per)
        glow.clear("black")
        for name, (dark, light) in drawings.items():
            x, _, z = STANDING[name].at
            size = cast(name).wide * per
            for pen, image, mode in ((shade, dark, "multiply"), (glow, light, "plus-lighter")):
                with pen.layer(blend_mode=mode):
                    pen.push()
                    pen.translate((x + wide / 2) * per, (z - back) * per)
                    pen.rotate(-radians(turned()))
                    pen.image(image, -size / 2, -size / 2, size, size)
                    pen.pop()
        with glow.layer(blend_mode="plus-lighter"):
            size = 6.4 * per
            glow.image(fan, (wide / 2 - 3.2) * per, (-3.2 - back) * per, size, size)

    falls = LUX * -SUN[1] / pi / 998
    return plane(wide, deep, position=(0, 0, back + deep / 2), rotation=(-pi / 2, 0, 0), material=material(
        color_of(STONE), color_texture=shade, roughness=0.8, specular=0.4,
        emissive=color_of(STONE), emissive_texture=glow, emissive_strength=falls * PEAK))


BLACK = {"color": "#131312", "roughness": 0.35}
BRASS = {"color": "#f0c377", "metallic": 1, "roughness": 0.3}


def stands_for(name: str, at):
    """What holds a body up."""
    x, y, z = at
    if name == "Reading lens":
        ring = [(0.505 + 0.027 * cos(turn), 0.027 * sin(turn)) for turn in np.linspace(0, tau, 25)]
        return [model(solids.lathe(ring, segments=192), position=at, rotation=(pi / 2, 0, 0), material=material(**BRASS)),
                cylinder(0.022, y - 0.5, position=(x, (y - 0.5) / 2, z), material=material(**BRASS)),
                model(solids.lathe([(0, 0.05), (0.05, 0.05), (0.25, 0.03), (0.27, 0.015), (0.27, 0), (0, 0)], segments=96),
                      position=(x, 0, z), material=material(**BRASS))]
    if name == "Ball":
        return [model(solids.lathe([(0, 0), (0.24, 0), (0.24, 0.03), (0.05, 0.06), (0.03, 0.12), (0.03, y - 0.52), (0.14, y - 0.46),
                                    (0.14, y - 0.445),
                                    (0, y - 0.47)], segments=96), position=(x, 0, z), material=material(**BLACK))]
    if name == "Tumbler":
        start, end, radius = (np.array(each) for each in STICK)
        along = (end - start) / np.linalg.norm(end - start)
        turn = (np.arctan2(along[2], along[1]), 0, -asin(along[0]))
        return [cylinder(float(radius), float(np.linalg.norm(end - start)), position=tuple((start + end) / 2 + at), rotation=tuple(map(float, turn)),
                         material=material("#c8102e", roughness=0.2))]
    return []


def rained_on(wide: float, high: float, *, beads: int = 90, seed: int = 3, largest: float = 0.075, lane: float = 0.12):
    """A pane with drops strewn on it. Once a loop one runs down, takes up those in its way and leaves a wet trail.

    A drop is so small a lens that any page is far past its focus. The library's glass is told so by a ``thickness`` that is many
    times what the drop has, and by that alone each drop holds the page upside down.
    """
    time = use_time()
    grain, tries = 2 * largest, np.arange(4000)
    chance = [motion.random(tries, seed=seed + each) for each in range(4)]
    radius = 0.009 + (largest - 0.009) * chance[0] ** 3
    x, y = ((chance[1 + axis] - 0.5) * (side - 0.05 - 2 * radius) for axis, side in enumerate((wide, high)))
    kept: list[int] = []
    for at in tries:
        if len(kept) < beads and np.all(np.hypot(x[kept] - x[at], y[kept] - y[at]) > radius[kept] + radius[at] + 0.008):
            kept.append(at)
    x, y, radius, hangs = x[kept], y[kept], radius[kept], np.where((radius > 0.03) & (chance[3] < 0.45), 1.25, 1)[kept]
    top, bottom = high / 2 - 0.08, -high / 2

    def runs(down):
        return lane + 0.04 * np.sin(3.1 * down + 4.1) + 0.02 * np.sin(8.4 * down + 9.4)

    life = computed(lambda: (time() / LOOP + 0.35) % 1)
    head = computed(lambda: top - 0.02 - (high + 0.1) * motion.smoothstep(0, 0.72, life()) ** 2)
    drained = computed(lambda: motion.smoothstep(0.7, 0.94, life()))

    def places():
        across, up = [*x, runs(head())], [*y, head()]
        return np.stack([across, up, np.zeros(len(up))], 1) / grain

    def sizes():
        back = motion.smoothstep(0.86, 1, life())
        taken = (np.abs(x - runs(y)) < radius + 0.03) & (y > head())
        large = np.array([*radius * np.where(taken, back, 1), 0.045 * (head() > bottom)])
        return 2 * large[:, None] * np.stack([large * 0 + 1, [*hangs, 1.5], large * 0 + 1], 1) / grain

    def trail() -> Mesh:
        """Half an arch swept down the lane, wider the nearer it is to the drop."""
        down = np.linspace(top, max(head(), bottom + 0.01), 48)
        half = (0.008 + 0.034 * np.linspace(0, 1, 48) ** 1.6) * (1.001 - drained())
        return Mesh.grid([[(at + size * cos(angle), y, 0.6 * size * sin(angle)) for angle in np.linspace(pi, 0, 13)]
                          for at, y, size in zip(runs(down), down, half)])

    wet = {"transmission": 1, "roughness": 0, "ior": 1.33}
    bead = carried(solids.lathe([(0.5 * sin(turn), 0.3 * cos(turn)) for turn in np.linspace(0, pi / 2, 20)], segments=48), about(0, pi / 2))
    # A drop's rim looks past the page into the dark, which the one bend does not find: it is told how much is left, from its middle out.
    rim = Graphics(8, 64)
    rim.no_stroke()
    rim.fill(Gradient.linear(0, 0, 0, 64, [("white", 0.6), ("#8b8f94", 0.82), ("#1d1f22", 1)]))
    rim.rect(0, 0, 8, 64)
    return group(
        model(solids.extrude(shapes.xywh(-wide / 2, -high / 2, wide, high, corner_radius=0.02), 0.03, bevel_size=0.01),
              material=material(transmission=1, roughness=0, thickness=0.03)),
        group(instances(model(bead, material=material(**wet, thickness=1.2, color_texture=rim)), computed(places), scale=computed(sizes)),
              position=(0, 0, 0.015), scale=grain),
        group(model(computed(trail), material=material(**wet, thickness=0.25)), position=(0, 0, 0.015), visible=computed(lambda: drained() < 1)),
        cast_shadow=False)


def bench():
    """The table and what stands on it, before a lit page with dark round it."""
    time = use_time()
    turned = computed(lambda: SWING * sin(PHASE * time()))
    before = around(WALL, 0, wood=(0.55, 0.52, 0.47))
    things = []
    for name, stands in STANDING.items():
        glass = GLASSES[stands.glass]
        things += [worn(VIEW, before, stands.body(glass.stuff()), glass, stands.at, dots=1520), *stands_for(name, stands.at)]
    page = PAGES["Paper"](SHEET[0] * UNIT, SHEET[1] * UNIT)
    shown = spectrum().card
    middle, facing, face = CARD
    space = scene(
        table(turned),
        plane(*SHEET, position=(0, 0.1 + SHEET[1] / 2, WALL), material=material(color_texture=page, unlit=True)),
        cuboid(SHEET[0] + 0.1, 0.09, 0.08, position=(0, 0.045, WALL), material=material(**BLACK)),
        *things,
        plane(face, face, position=middle, rotation=(0, float(np.arctan2(facing[0], facing[2])), 0), material=material(
            "#e6e2d8", roughness=0.9, double_sided=True, emissive_texture=pixels(encoded(shown / np.quantile(shown[shown > 0], 0.9) * 0.9)))),
        group(rained_on(1.2, 1.0, largest=0.12), position=(2.0, 1.72, -1.5), rotation=(0, -0.12, 0)),
        directional_light(computed(lambda: tuple(about(1, radians(turned())) @ SUN)), color="#fff6ea", intensity=LUX, angular_size="1.4deg",
                          shadows=True),
        camera(VIEW.eye, VIEW.target, fov=f"{VIEW.fov}deg"),
        environment=surroundings(computed(lambda: radians(turned())), 0.35), tonemap="neutral", background="#0b0b0d", samples=16)
    causes = [(name, stands.glass, stands.cause) for name, stands in STANDING.items()]
    causes.append(("Wet pane", "Water", "A drop is so small that any page is past its focus. One runs down and leaves its trail."))
    said = [column(text(span(name, font_weight=700), f"  {glass}", classes="label"), text(cause, classes="caption"), flex="1 1 0", gap=4)
            for name, glass, cause in causes]
    return column(box(space, height=760, flex_shrink=0, overflow="hidden"), row(*said, gap=18), gap=12, flex_shrink=0)


# Glass by itself, seen with no perspective before a page that stands a unit behind it.


@cache
def looked(view: View, name: str, index: float, at: tuple, page: float, room: str, dots: float):
    """A body followed for one eye. What colour its glass is, and what is on the page, is no part of it."""
    body = BODIES[name](Stuff(index))
    return look(view, ROOMS[room](page), body.mesh, body.cells, at, dots)


# An edge.

FIELDS = {
    "Page all round": ("White", PALE, "As much light comes from the sides as from behind. The body has an outline only where it is mirror enough."),
    "Bright field": ("Black", PALE, "Light behind, none to the sides. A rim looks to the side, so each is drawn in black."),
    "Dark field": ("Sides", "#0b0b0d", "Two lamps to the sides, none behind. The same rims look to the lamps, and each is drawn in light."),
}


def edges():
    wide, names = (WIDE - 2 * GAP) // 3, ("Ball", "Tumbler", "Stopper")
    view = straight(3 * ACROSS, wide, 150)

    def field(name, where, color, why):
        page = Graphics(8, 8)
        page.clear(color)
        things = [model((seen := looked(view, body, 1.5, (x, 0, 0), BEHIND, where, 620)).mesh, position=(x, 0, 0), material=seen.worn())
                  for body, x in zip(names, places(3))]
        return column(before(view, *things, page=page, wide=wide, room=where), text(name, classes="label"), text(why, classes="caption"), gap=7)
    return kit.comparison(*(field(name, *each) for name, each in FIELDS.items()), columns=3, gap=GAP)


# Any glass on any body.

ASIDE = 200                                     # how wide the names of the glasses are
EACH, HIGH_EACH = (WIDE - ASIDE) // len(BODIES), 140


def line_of(glass: Glass, page, names=tuple(BODIES), behind: float = BEHIND):
    """One glass on a line of bodies."""
    view = straight(ACROSS * len(names), EACH * len(names), HIGH_EACH)
    things = []
    for name, x in zip(names, places(len(names))):
        seen = looked(view, name, glass.index, (x, 0, 0), behind, "Studio", 330)
        things.append(model(seen.mesh, position=(x, 0, 0), material=seen.worn(glass.kept, **glass.said)))
    return before(view, *things, page=page, behind=behind, wide=EACH * len(names))


def crossing():
    page = halves(len(BODIES) * ACROSS * UNIT, ACROSS * HIGH_EACH / EACH * UNIT)
    plain = [bent_once(body(CROWN), GLASSES["Clear"], (x, 0, 0)) for body, x in zip(BODIES.values(), places(len(BODIES)))]

    def named(name, *said):
        return column(text(name, classes="label"), *(text(each, classes="code") for each in said), width=ASIDE, flex_shrink=0,
                      justify_content="center", gap=4, padding_right=16)

    def words(glass: Glass):
        kept = "  ".join(f"{100 * part:.0f}" for part in glass.kept)
        yield f"ior {glass.index:g}"
        if min(glass.kept) < 1:
            yield f"keeps {kept} % a unit"
        yield from (f"{word} {value:g}" for word, value in glass.said.items() if not word.startswith("clearcoat"))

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
            before(straight(ACROSS * len(BODIES), EACH * len(BODIES), HIGH_EACH), *plain, page=page, wide=EACH * len(BODIES)), margin_top=14),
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
    ground(pen, cut, -1)


def measured(body: Body) -> float:
    """How far off the one bend is where the page is, as the middle of all rays that come to the page at all."""
    across, up = (each.ravel() for each in np.meshgrid(np.linspace(-0.45, 0.45, 41), np.linspace(-0.45, 0.45, 41)))
    found, read = once(body, across, up)
    comes = found.met & (found.way[:, 2] < -0.2)
    true = found.at + found.way * ((BEHIND - found.at[:, 2]) / np.minimum(found.way[:, 2], -0.2))[:, None]
    return float(np.median(np.hypot(*(read - true)[comes, :2].T)))


def pages():
    names = "Lens", "Ball", "Tumbler", "Stopper"
    wide, view = COLUMN, straight(2 * ACROSS, COLUMN, 310)
    at = [(x, y, 0) for y in (view.height / 4, -view.height / 4) for x in (-ACROSS / 2, ACROSS / 2)]
    glasses = "Clear", "Clear", "Clear", "Dense flint"

    def sheet(call):
        things = []
        for name, place, glass in zip(names, at, map(GLASSES.get, glasses)):
            seen = looked(view, name, glass.index, place, BEHIND, "Studio", 640)
            things.append(model(seen.mesh, position=place, material=seen.worn(glass.kept, **glass.said)))
        return before(view, *things, page=call(2 * ACROSS * 280, view.height * 280), wide=wide)
    return kit.comparison(*(kit.figure(sheet(call), label=name, code=kit.source(call)) for name, call in PAGES.items()), gap=GAP)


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
    page = letters(6 * ACROSS, 6 * ACROSS * 118 / wide, step=0.3)

    def dial(word, remark, values, names):
        view, base = straight(6 * ACROSS, wide, 118), {} if word == "ior" else {"thickness": 0.45}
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
                    caption="From under a surface of glass, light that slants more than this does not get out. It is asin(1 / ior), and it draws "
                            "the rims of the bubbles and the faces of the prism and the stopper that show no page."),
        kit.table([("A glass more", f"+{every // len(GLASSES)}"), ("A body more", f"+{every // len(BODIES)}"),
                   ("A page more", f"+{every // len(PAGES)}"), ("Of all three, by now", f"{every}")], heads=("One line more adds", "pictures")),
        text("Where they meet", classes="label", margin_top=8),
        kit.listing(kit.source(worn), marked=("body", "glass", "behind", "look"), font_size=9.5, white_space="pre-wrap"),
        text("What is not shown", classes="label", margin_top=8),
        text("The followed light holds for one eye, so on the table the sun and the page move and the eye does not. Of the light that a "
             "surface inside a body splits, only what goes on is followed, not what is mirrored back. A glass seen through another is left out where the "
             "library leaves it out.", classes="caption"),
    ]


LOOK = [kit.STYLESHEET, rule(".code", font_size=10.5, overflow_wrap="anywhere")]


@sketch(size=(1440, 5060), capture_at=3, pixel_ratio=2)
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
