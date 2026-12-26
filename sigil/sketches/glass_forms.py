"""Any glass on any body before any page, three things that meet here and know nothing of each other.

A page is drawn, and goes on moving. A glass says how it lets light through:
how far it bends it, how it colours it, how rough it is. A body has a shape,
and may be an outline pushed out, a curve turned round, one small body many
times over or one that is made anew in every frame. What a glass has to know of
the body that wears it is how deep that is, and it is told so by the body
itself, once it stands in the scene. So each of the three is one name, and the
other two stay as they are.

On the bench a pane, a lens and a cell of liquid stand before a sheet of ruled
paper whose lines, lettering and scale show what each of them does to it, and a
wet pane, a smoked cover and what stands in for warm air over the cell hang before
it too.
Under it every glass is on every body, with a cut through each body and the way
light takes in it, then four bodies before each page, and one lens for which one
word at a time is changed.

EDIT THESE FIRST: each is one word or one number, and everything else follows.
  STANDING    what stands on the bench: a body and the glass it wears, "Clear" to "Prism" for a start. The order is
              theirs along the table, and the space between them comes of how many there are.
  PAGE        what is behind all of it: a name in PAGES.
  CELL, DROPS, PANE, COVER: the glass that the liquid, the drops, the clear panes and the cover are of.
  GLASSES     a glass is a name and a call; a line more is a row more. `ior` is how strongly it bends light, `dispersion`
              how far blue leaves red, `attenuation_color` what white becomes after `attenuation_distance`, and
              `roughness` how frosted it is.
  BODIES      a body is a name and a call that puts a glass on it and is told how deep it is; a line more is a column
              more. A pane is any outline, one with a hole too, and its rim is round by how deep it is.
  PAGES       what makes a page of a size: a tree, HTML, a program, a scene. A line more is a page more, and
              a picture or a film goes in the same way.
  BEND        how strongly every body bends, as many times its own depth.
  BEAD        what the drops on the wet pane are: any body's mesh. BEADS, SEED, LARGEST: how many, which, how large.
              LANE is where the run goes down.
  LEVEL, RISE, CLIMB: how full the cell is, how far that goes up and down, and how high the liquid climbs its walls.
  HAZE, COARSE, BREATHS: how strong the warm air is, how fine, and how often it breathes in a loop. 0 leaves it out.
  RAILS       the lines of type that run over the paper: words, size, weight, colour, and which way. RULING and UPRIGHTS
              are its grid and the rules that cross it, and etched() draws its scale.
  ROOM, BOXES, AROUND, SCATTERED: what the glass mirrors, its lamps, how bright, and how much of that a matte thing gets.
  SUN         where the light comes from, its colour, its strength and how soft its shadow is.
  SWING, EYE, FOV: how far the eye goes to each side, where it is, how wide it sees. LOOP: seconds for all of it.
  OTHER_GLASS, OTHER_BODY: what the first of STANDING is changed to, at the foot of the sheet.
  DIALLED, DIALS: the body that one word at a time is changed for, the words and their values.
"""

from collections.abc import Callable
from dataclasses import replace
from math import atan2, ceil, cos, dist, hypot, pi, sin, sqrt, tau
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, kit, motion, on_mount, paths, shapes, sketch, solids, use_frame, use_time
from sigil.compositor import shader, solid, stack
from sigil.elements import Tree, box, canvas, column, row, rule, span, text
from sigil.fills import stripes, turbulence
from sigil.page import Page
from sigil.signals import computed, signal
from sigil.surface import normal
from sigil.text import layout
from sigil.world import (
    Mesh, camera, cuboid, cylinder, directional_light, environment, group, instances, material, model, plane, scene, texture,
)

STANDING = [("Soft square", "Clear"), ("Vesica", "Prism"), ("Annulus", "Green"), ("Lens", "Clear")]
PAGE = "Paper"
CELL, DROPS, PANE, COVER = "Amber", "Water", "Clear", "Smoked"

BEND = 2.5
LEVEL, RISE, CLIMB = 0.55, 0.28, 0.06
BEADS, SEED, LARGEST, LANE = 140, 3, 0.13, 0.2
HAZE, COARSE, BREATHS = 1.0, 0.02, 2

LOOP, SWING, EYE, FOV = 16, 0.5, (0, 1.4, 7), "24.5deg"
SUN = {"direction": (0.5, -0.55, -0.67), "color": "#fffaf2", "intensity": 4000, "angular_size": "5deg"}
ROOM, AROUND, SCATTERED = "#2c2d31", 7000, 0.45
BOXES = [(250, 95, 120, 190, "white"), (705, 145, 60, 240, "#7d8794"), (380, 60, 300, 46, "#a8a8a8")]   # on 1024 by 512

INK, PALE, RED = kit.PALETTE.figure, "#f4f2ed", kit.PALETTE.warm
RAILS = [("n = 1.33 water · 1.36 oil · 1.50 crown · 1.62 flint · ", 46, 500, RED, -1),
         ("A pane, a lens and a liquid before a moving page · ", 38, 500, INK, 1),
         ("REFRACTION · MENISCUS · ", 104, 800, INK, 1)]
RULING = (25, 1.4, "#7f97b89a"), (125, 2.6, "#4c75b8b0")        # every so many units, how wide, and its colour
UPRIGHTS = "#e2a91c", "#2c9a5c", RED, "#2e64c4"

UNIT = 220                                      # units of a page behind each unit of a scene
PHASE = tau / LOOP


# The bodies. Each is a unit wide or high, and says nothing of what it is made of. How deep it is it may be told.

def pane(outline, deep: float) -> Mesh:
    """Any outline as a pane a unit large, with a rim that is a half round of its depth, or of all its thinnest part holds."""
    x, y, wide, high = outline.bounds()
    fit = 1 / max(wide, high)
    fitted = outline.transformed((fit, 0, 0, fit, -(x + wide / 2) * fit, -(y + high / 2) * fit))
    rim = deep / 2
    while True:
        try:
            return solids.extrude(fitted, deep, bevel_size=rim, bevel_segments=16, tolerance=0.0004)
        except ValueError as refused:                   # which is how an outline says that it has less room
            if "room" not in str(refused):
                raise
            rim *= 0.9


def lens(deep: float, rim: float = 0.03) -> Mesh:
    """Two caps of a ball back to back, turned round the line of sight.

    ``sigil.solids.lathe`` turns a profile round y, and a mesh cannot be turned afterwards: as a drop, or in a row beside
    the panes, this one has to face the way that they do.
    """
    bulge = (deep - rim) / 2
    ball = (0.25 + bulge * bulge) / (2 * bulge)
    out = np.linspace(0, 0.5, 33)
    front = np.sqrt(ball * ball - out * out) - ball + deep / 2
    return Mesh.grid([[(reach * cos(angle), reach * sin(angle), z) for angle in np.linspace(0, tau, 97)]
                      for reach, z in [*zip(out, front), *zip(out[::-1], -front[::-1])]])


def liquid(deep: float):
    """A pool whose level rises and falls, and climbs whatever stands at its two ends."""
    time = use_time()
    x = np.linspace(-0.5, 0.5, 65)
    climb = CLIMB * (np.exp((-0.5 - x) / 0.07) + np.exp((x - 0.5) / 0.07))

    def filled() -> Mesh:
        top = 0.5 - LEVEL - RISE * sin(PHASE * time()) - climb
        return solids.extrude(shapes.polygon([(-0.5, 0.5), *zip(x, top), (0.5, 0.5)]), deep, bevel_size=0.03, bevel_segments=6)
    return computed(filled)


SQUARE = shapes.xywh(0, 0, 1, 1, corner_radius=0.18)
VESICA = paths.intersect(shapes.circle(x=-0.43), shapes.circle(x=0.43))
ANNULUS = paths.subtract(shapes.circle(), shapes.circle(radius=0.42))
LETTER = layout("R", font_size=2, font_weight=800, font_family=kit.SANS).outline()
BEAD = solids.superellipsoid((0.5, 0.5, 0.25), 2)

FOUR = {"position": [(-0.2, 0.2, 0), (0.3, 0.32, 0), (0.16, -0.2, 0), (-0.32, -0.3, 0)], "scale": [0.92, 0.53, 1, 0.57]}

BODIES: dict[str, Callable] = {
    "Soft square": lambda glass, deep=0.26: model(pane(SQUARE, deep), material=glass),
    "Vesica": lambda glass, deep=0.2: model(pane(VESICA, deep), material=glass),
    "Annulus": lambda glass, deep=0.28: model(pane(ANNULUS, deep), material=glass),
    "Letter": lambda glass, deep=0.12: model(pane(LETTER, deep), material=glass),
    "Lens": lambda glass, deep=0.44: model(lens(deep), material=glass),
    "Beads": lambda glass, deep=0.3: instances(model(solids.superellipsoid((0.3, 0.3, deep / 2), 2), material=glass), **FOUR),
    "Liquid": lambda glass, deep=0.4: model(liquid(deep), material=glass),
}


# The glasses. None of them names a size.

GLASSES: dict[str, Callable] = {
    "Clear": lambda: material(transmission=1, roughness=0, ior=1.5),
    "Prism": lambda: material(transmission=1, roughness=0, ior=1.5, dispersion=14),
    "Green": lambda: material(transmission=1, roughness=0, ior=1.5, attenuation_color="#3fb58a", attenuation_distance=0.8),
    "Smoked": lambda: material(transmission=1, roughness=0.05, ior=1.5, attenuation_color="#4a4038", attenuation_distance=0.8),
    "Amber": lambda: material(transmission=1, roughness=0, ior=1.36, attenuation_color="#e8962a", attenuation_distance=0.8),
    "Water": lambda: material(transmission=1, roughness=0, ior=1.33),
    "Frosted": lambda: material(transmission=1, roughness=0.3, ior=1.5),
}


# The pages. Each fills whatever size it is asked for.

def etched(pen: Graphics):
    """A scale along the top, a tick for every five units, with a target after every six numbers."""
    pen.text_style(font_family=kit.SANS, font_size=15, font_weight=500)
    for at in range(ceil(pen.width / 5)):
        pen.stroke(INK)
        pen.stroke_width(1.2)
        pen.line(5 * at, 0, 5 * at, 22 if at % 10 == 0 else 15 if at % 5 == 0 else 9)
        if at % 10 == 0:
            pen.no_stroke()
            pen.fill(INK)
            pen.text(f"{at // 10}", 5 * at + 3, 36)
    for x in range(150, ceil(pen.width), 300):
        pen.no_stroke()
        pen.fill(PALE)
        pen.circle(x, 26, 25)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1)
        for ring in range(1, 6):
            pen.circle(x, 26, 5 * ring - 1)
        ways = [(cos(tau * at / 24), sin(tau * at / 24)) for at in range(24)]
        pen.lines([(x + 5 * across, 26 + 5 * down, x + 24 * across, 26 + 24 * down) for across, down in ways])


def paper(wide: float, high: float) -> Tree:
    """Ruled paper with lines of type that run along it, a scale, and four rules that cross it, all once in a loop."""
    time = use_time()

    def rail(words, size, weight, color, way):
        said = {"font_size": size, "font_weight": weight, "font_family": kit.SANS, "letter_spacing": -0.02 * size}
        length = layout(words, **said).width
        return kit.ticker(text(words, color=color, line_height=1.17, white_space="pre", **said), gap=0, flex_shrink=0,
                          scrolled=computed(lambda: way * length * time() / LOOP))

    def upright(at, color):
        span = max(wide, 500 * len(UPRIGHTS))
        return box(position="absolute", top=0, width=9, height="100%", background=color,
                   left=computed(lambda: span * ((at / len(UPRIGHTS) + time() / LOOP) % 1)))

    numbers, said, large = (rail(*each) for each in RAILS)
    ruled = [stripes((color, line), ("transparent", step - line), angle=angle)
             for step, line, color in RULING for angle in ("90deg", "180deg")]
    tree = Tree(wide, high)
    tree.render(box(
        *map(upright, range(len(UPRIGHTS)), UPRIGHTS),
        numbers, box(height=46, flex_shrink=0), said, canvas(etched, height=52, flex_shrink=0),
        box(height=9, background=RED, flex_shrink=0), large,
        width=wide, height=high, overflow="hidden", justify_content="flex-end", gap=4, background=stack(solid(PALE), *ruled)))
    return tree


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
    places = [(column, line) for column in range(ceil(wide / step) + 1) for line in range(ceil(high / step))]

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

def worn(body: Callable, glass: Callable):
    """A body in a glass of its own, which is told in every frame how deep the body stands there."""
    thing = body(glass())
    thing.cast_shadow = False

    @use_frame
    def deepen(_):
        scale = dist(thing.to_global(), thing.to_global((0, 0, 1)))
        deep = thing.bounds.size[2] / scale
        thing.material.thickness = BEND * deep
    return thing


def before(page: str, wide: float, high: float, **said):
    """What a sheet of a size is made of where a page fills it."""
    return material(color_texture=PAGES[page](wide * UNIT, high * UNIT), **said)


def room():
    """What the glass mirrors: a dark room, and in it the lamps of a studio."""
    pen = Graphics(1024, 512)
    pen.clear(ROOM)
    pen.no_stroke()
    for *place, color in BOXES:
        pen.fill(color)
        pen.rect(*place, 12)
    return environment(pen, intensity=AROUND, diffuse=SCATTERED)


ACROSS, DOWN = 1.24, 1.15                       # from a body to the next, along a row and from row to row


def crossed(rows: list[list], page: str = PAGE, sheets: int = 1):
    """Bodies in rows, seen straight on, each row before the same page, or before so many sheets of it that are alike."""
    wide, high = len(rows[0]) * ACROSS, len(rows) * DOWN
    size = wide / sheets - (0.04 if sheets > 1 else 0), DOWN - 0.04
    sheet = before(page, *size, color="#e4e1da", unlit=True)

    def place(at, of, line, z):
        return wide * ((at + 0.5) / of - 0.5), high / 2 - DOWN * (line + 0.5), z

    return scene(
        *(plane(*size, position=place(at, sheets, line, -0.8), material=sheet)
          for line in range(len(rows)) for at in range(sheets)),
        *(group(thing, position=place(at, len(things), line, 0))
          for line, things in enumerate(rows) for at, thing in enumerate(things)),
        camera((0, 0, 30), orthographic=high), environment=room(), tonemap="none", background=kit.PALETTE.background,
        height="auto", aspect_ratio=wide / high)


# The bench.

def cell(glass: Callable):
    """A glass cell on a foot, a rod that leans in it, a scale in enamel, and the liquid.

    It is open toward the viewer: of more than four bodies of glass in a scene not all are seen through each other, and a
    pane before the liquid would hide it.
    """
    walls = paths.subtract(shapes.xywh(-0.56, -1.24, 1.12, 1.3), shapes.xywh(-0.5, -1.3, 1, 1.3))
    # Blended, so that it is laid over the liquid and is not in what the liquid bends.
    enamel = material(PALE, roughness=0.5, alpha_mode="blend")
    marks = [(0.1 * at + 0.1, 0.14 if at % 5 == 0 else 0.07) for at in range(11)]
    return group(
        foot(1.24, 0.6),
        group(worn(lambda made: model(solids.extrude(walls, 0.46, bevel_size=0.02), material=made), GLASSES[PANE]),
              group(worn(BODIES["Liquid"], glass), position=(0, 0.5, 0)),
              cylinder(0.035, 1.6, position=(0.18, 0.74, -0.04), rotation=(-0.08, 0, -0.26),
                       material=material("#1d3aa6", roughness=0.15)),
              *(cuboid(wide, 0.01, 0.01, position=(0.5 - wide / 2, y, 0.24), material=enamel, cast_shadow=False)
                for y, wide in marks),
              position=(0, 0.18, 0)))


def foot(wide: float, deep: float):
    return cuboid(wide, 0.12, deep, radius=0.02, position=(0, 0.06, 0), material=material("#1b1b18", roughness=0.4))


def haze():
    """What stands in for warm air: a sheet of the thinnest glass that faces a little every way, and less toward its edge.

    Air has no body, and this is one, so by itself it shifts what is behind it as a pane does, the more the farther it
    is turned from the eye. Turned to the eye it does so by less than shows, and its edge is lost.
    """
    time = use_time()
    calm = Graphics(230, 260)
    calm.no_stroke()
    calm.fill(Gradient.radial(115, 130, 130, [("#80808000", 0.3), ("#808080", 0.85)]))
    calm.rect(0, 0, 230, 260)
    air = stack(turbulence("black", "white", type="fractalNoise", base_frequency=COARSE, num_octaves=2, seed=7), calm)
    return plane(1.05, 1.2, cast_shadow=False, material=material(
        transmission=1, roughness=0, specular=0, ior=1.05, normal_texture=texture(normal(air, depth=26).blurred(4), 230, 260),
        thickness=computed(lambda: HAZE * (1 + 0.4 * sin(BREATHS * PHASE * time())))))


def turned_to(eye, place):
    """The turns that have what stands at a place face the eye."""
    across, up, ahead = (to - at for to, at in zip(eye, place))
    return -atan2(up, hypot(across, ahead)), atan2(across, ahead), 0


def rained_on(glass: Callable):
    """A pane with drops strewn on it. Once a loop one runs down, takes up those in its way and leaves a wet trail."""
    time = use_time()
    wide, high, grain, tries = 1.9, 1.05, 2 * LARGEST, np.arange(4000)
    chance = [motion.random(tries, seed=SEED + each) for each in range(4)]
    radius = 0.014 + (LARGEST - 0.014) * chance[0] ** 3
    x = (chance[1] - 0.5) * (wide - 0.06 - 2 * radius)
    y = (chance[2] - 0.5) * (high - 0.06 - 2 * radius)
    kept: list[int] = []
    for at in tries:
        if len(kept) < BEADS and np.all(np.hypot(x[kept] - x[at], y[kept] - y[at]) > radius[kept] + radius[at] + 0.012):
            kept.append(at)
    x, y, radius, hangs = x[kept], y[kept], radius[kept], np.where((radius > 0.04) & (chance[3] < 0.45), 1.3, 1)[kept]
    top, bottom = high / 2 - 0.1, -high / 2

    def lane(down):
        return LANE + 0.06 * np.sin(2.3 * down + 4.1) + 0.025 * np.sin(6.4 * down + 9.4)

    life = computed(lambda: (time() / LOOP + 0.2) % 1)
    head = computed(lambda: top - 0.02 - (high + 0.1) * motion.smoothstep(0, 0.72, life()) ** 2)
    drained = computed(lambda: motion.smoothstep(0.7, 0.94, life()))

    def places():
        across, up = [*x, lane(head())], [*y, head()]
        return np.stack([across, up, np.zeros(len(up))], 1) / grain

    def sizes():
        back = motion.smoothstep(0.86, 1, life())
        taken = (np.abs(x - lane(y)) < radius + 0.05) & (y > head())
        large = np.array([*radius * np.where(taken, back, 1), 0.06 * (head() > bottom)])
        return 2 * large[:, None] * np.stack([large * 0 + 1, [*hangs, 1.5], large * 0 + 1], 1) / grain

    def trail() -> Mesh:
        """Half an arch swept down the lane, wider the nearer it is to the drop. ``sigil.curves.tube`` keeps one radius."""
        down = np.linspace(top, max(head(), bottom + 0.01), 48)
        wide = (0.014 + 0.05 * np.linspace(0, 1, 48) ** 1.6) * (1.001 - drained())
        return Mesh.grid([[(at + half * cos(angle), y, half * sin(angle)) for angle in np.linspace(pi, 0, 13)]
                          for at, y, half in zip(lane(down), down, wide)])

    outline = shapes.xywh(-wide / 2, -high / 2, wide, high, corner_radius=0.03)
    return group(
        worn(lambda made: model(solids.extrude(outline, 0.03, bevel_size=0.01), material=made), GLASSES[PANE]),
        group(worn(lambda made: instances(model(BEAD, material=made), computed(places), scale=computed(sizes)), glass),
              position=(0, 0, 0.015), scale=grain),
        group(worn(lambda made: model(computed(trail), material=made), glass), position=(0, 0, 0.015),
              visible=computed(lambda: drained() < 1)),
        *(cuboid(0.1, 0.14, 0.08, radius=0.01, position=(side * (wide / 2 - 0.2), high / 2, 0),
                 cast_shadow=False, material=material("#1b1b18", roughness=0.4)) for side in (-1, 1)))


def bench(standing=STANDING, page=PAGE):
    """The cell and whatever else stands on the table, before a page that stands at the back of it."""
    time = use_time()
    names, wall = [("Liquid", CELL), *standing], -1.2
    pitch = 5.2 / max(1, len(names) - 1)
    size = min(1.05, 0.81 * pitch)                              # of each, so that they stand clear however many there are
    xs = [pitch * (at - (len(names) - 1) / 2) for at in range(len(names))]
    slate = turbulence("black", "white", type="fractalNoise", base_frequency=(0.004, 0.02), num_octaves=4)
    eye = computed(lambda: (EYE[0] + SWING * sin(PHASE * time()), *EYE[1:]))
    warm = xs[0], 1.98 * size / 1.05, 0.1
    space = scene(
        plane(11, 3.4, position=(0, 1.7, wall), material=before(page, 11, 3.4, roughness=0.85, specular=0.3)),
        plane(16, 9, position=(0, 0, wall + 4.5), rotation=(-pi / 2, 0, 0),
              material=material("#24262a", roughness=0.55, normal_texture=texture(normal(slate, depth=2), 1024, 640))),
        group(cell(GLASSES[CELL]), position=(xs[0], 0, 0), scale=size / 1.05),
        group(haze(), position=warm, rotation=computed(lambda: turned_to(eye(), warm)), scale=size / 1.05, visible=HAZE > 0),
        *(group(foot(0.48, 0.29), group(worn(BODIES[body], GLASSES[glass]), position=(0, 0.6, 0)), position=(x, 0, 0), scale=size)
          for (body, glass), x in zip(standing, xs[1:])),
        group(worn(lambda made: model(pane(shapes.xywh(0, 0, 540, 124, corner_radius=14), 0.09), material=made), GLASSES[COVER]),
              position=(1.5, 1.49, wall + 0.1), scale=2.5),
        group(rained_on(GLASSES[DROPS]), position=(-0.75, 2.25, wall + 0.2)),
        directional_light(shadows=True, **SUN),
        camera(eye, (0, 1.16, -0.3), fov=FOV),
        environment=room(), tonemap="neutral", background="#0d0e11")
    labels = [text(span(body, font_weight=700), f"  {glass}", classes="standing") for body, glass in names]

    @use_frame
    def follow(frame):
        for label, x in zip(labels, xs):
            across, down = space.to_local(*space.project((x, 0, 0.6))[:2])
            label.translate_x, label.translate_y = across - 100, down

    return box(space, *labels, position="relative", height=590, flex_shrink=0, overflow="hidden")


# What a body does to light that comes straight in, found by asking the scene where it meets the body.

class Cut(NamedTuple):
    front: list
    back: list
    rays: list                                  # where each meets the body, and where it is seen from: x and z of both
    deep: float


INTO = 0.3                                      # how far before the middle of a body its light is drawn from
CUT = -0.12                                     # how far under its middle each body is cut
WALL = -0.7                                     # behind every body, and before the page


def cut(space, thing) -> Cut:
    x, y, _ = thing.to_global()
    made, front, back, rays = thing.material, [], [], []
    for at in range(121):
        across = at / 120 - 0.5
        met = [hit for hit in space.raycast((x + across, y + CUT, 1), (0, 0, -1)) if hit.point[2] > WALL]
        behind = [hit for hit in space.raycast((x + across, y + CUT, WALL), (0, 0, 1)) if met]
        front.append((across, met[0].point[2]) if behind else None)
        back.append((across, behind[0].point[2]) if behind else None)
        if behind and at % 8 == 4:
            aside, _, ahead = met[0].normal
            turned = ahead / made.ior - sqrt(1 - (1 - ahead ** 2) / made.ior ** 2)      # by the law of refraction
            z = met[0].point[2]
            rays.append((across, z, across + made.thickness * turned * aside, z + made.thickness * (turned * ahead - 1 / made.ior)))
    return Cut(front, back, rays, thing.bounds.size[2])


def drawn(found, every):
    """A cut seen from above, light coming in at the top: ink is its way, and red where it is taken to come from.

    All of them are of one size, the largest at which the longest way of any has room.
    """
    def draw(pen: Graphics):
        if not (made := found()):
            return
        reach = max(-z for each in every if each() for *_, z in each().rays)
        size = min(pen.width / ACROSS, (pen.height - 4) / (INTO + reach))
        pen.translate(pen.width / 2, INTO * size)
        pen.scale(size, -size)
        pen.no_stroke()
        pen.fill(kit.PALETTE.rule)
        for a, b, c, d in zip(made.front, made.front[1:], made.back[1:], made.back):
            if a and b:
                pen.polygon([a, b, c, d])
        pen.no_fill()
        pen.stroke_width(0.8 / size)
        pen.stroke(kit.PALETTE.foreground)
        pen.lines([(x, INTO, x, z) for x, z, *_ in made.rays] + made.rays)
        pen.no_stroke()
        pen.fill(RED)
        for *_, x, z in made.rays:
            pen.circle(x, z, 2.4 / size)
    return canvas(draw, height=140)


def measured(found) -> str:
    if not (made := found()):
        return ""
    return f"{made.deep:.2f} deep, moved {max(abs(to - x) for x, _, to, _ in made.rays):.2f}"


DIALLED = "Lens"
DIALS: list[tuple[str, str, tuple, Callable]] = [
    ("ior", "How strongly it bends. At 1 it is air.", (1, 1.15, 1.33, 1.5, 1.62, 1.9),
     lambda value: worn(BODIES[DIALLED], lambda: replace(GLASSES["Clear"](), ior=value))),
    ("deep", "Said to the body alone. The glass finds out.", (0.05, 0.1, 0.2, 0.3, 0.4, 0.5),
     lambda value: worn(lambda glass: BODIES[DIALLED](glass, value), GLASSES["Clear"])),
    ("dispersion", "How far blue is bent past red.", (0, 3, 7, 14, 25, 40),
     lambda value: worn(BODIES[DIALLED], lambda: replace(GLASSES["Clear"](), dispersion=value))),
    ("roughness", "How frosted it is.", (0, 0.1, 0.2, 0.35, 0.55, 0.8),
     lambda value: worn(BODIES[DIALLED], lambda: replace(GLASSES["Clear"](), roughness=value))),
    ("attenuation_distance", "How far in it has taken its colour.", (8, 2, 1, 0.5, 0.25, 0.12),
     lambda value: worn(BODIES[DIALLED], lambda: replace(GLASSES["Green"](), attenuation_distance=value))),
]

OTHER_GLASS, OTHER_BODY = "Frosted", "Letter"  # what the first thing on the bench is changed to
ASIDE, WIDE = 240, 1360
CELL_WIDE = (WIDE - ASIDE) / len(BODIES)
CALLS = max(layout(kit.source(call), width=CELL_WIDE - 12, font_family=kit.MONO, font_size=10.5, line_height=1.25,
                   overflow_wrap="anywhere").height for call in BODIES.values())


@sketch(size=(1440, round(2310 + CALLS + CELL_WIDE * DOWN / ACROSS * len(GLASSES))), capture_at=3, pixel_ratio=2)
def glass_forms():
    rows = [[worn(body, glass) for body in BODIES.values()] for glass in GLASSES.values()]
    space = crossed(rows)
    cuts = [signal(None) for _ in BODIES]

    @on_mount
    def measure():
        for found, thing in zip(cuts, rows[0]):
            found.set(cut(space, thing))

    def named(name, call):
        return column(text(name, classes="label"), text(kit.source(call), classes="code"), flex="1 1 0", justify_content="center",
                      gap=5, padding_right=16)

    def dial(word, remark, values, call):
        return row(
            column(text(word, classes="label"), text(remark, classes="caption"), width=150, flex_shrink=0, padding_right=14, gap=4),
            column(crossed([[call(value) for value in values]], sheets=len(values)),
                   row(*(text(f"{value:g}", classes="caption", flex="1 1 0", text_align="center") for value in values)),
                   flex_grow=1, gap=5))

    def standing(line, marked=()):
        return column(crossed([[worn(BODIES[body], GLASSES[glass]) for body, glass in line]]),
                      kit.listing(", ".join(f"({body}, {glass})" for body, glass in line), marked=marked, font_size=9.5,
                                  white_space="pre-wrap"), gap=5)

    four_of_them = ("Soft square", "Clear"), ("Lens", "Clear"), ("Letter", "Prism"), ("Annulus", "Green")
    body, glass = STANDING[0]
    every, on_one = len(BODIES) * len(GLASSES) * len(PAGES), len(BODIES) * len(GLASSES)
    return kit.stage(
        bench(),
        kit.section(
            "Any glass on any body",
            column(
                row(box(width=ASIDE), *(text(name, classes="label", width=CELL_WIDE, text_align="center") for name in BODIES)),
                row(column(*map(named, GLASSES, GLASSES.values()), width=ASIDE, flex_shrink=0), box(space, width=WIDE - ASIDE)),
                gap=8),
            row(column(text("A cut through each", classes="label"),
                       text(f"Seen from above, {next(iter(GLASSES)).lower()} as in the first row. Light comes straight in, is bent "
                            "once and goes on for BEND times how deep the body is. Red is where it is seen to come from, and "
                            "the second number how far to a side that is at most.",
                            classes="caption"),
                       width=ASIDE, flex_shrink=0, padding_right=24, gap=5),
                *(column(drawn(found, cuts), text(computed(lambda found=found: measured(found)), classes="caption", min_height=16),
                         text(kit.source(call), classes="code"), width=CELL_WIDE, padding_right=12, gap=5)
                  for found, call in zip(cuts, BODIES.values()))),
            note="A row is one glass and a column one body. Every row stands before the same page."),
        kit.section("Before any page", kit.comparison(
            kit.figure(crossed([[worn(BODIES[body], GLASSES[glass]) for body, glass in pair]
                                for pair in (four_of_them[:2], four_of_them[2:])], name),
                       label=name, code=kit.source(call)) for name, call in PAGES.items()),
            note="The same four bodies, made by the same call. Each page goes on moving, and none knows what stands before it."),
        kit.columns(
            kit.section("One word at a time", *(dial(*each) for each in DIALS),
                        text("What is not shown: a glass is told one depth for the whole of a body, so at its rim one bends and "
                             "colours light as if it were as deep there as in its middle. The warm air over the cell is a thin "
                             "glass, since nothing without a body bends light, and the cell has no pane before the liquid, "
                             "which would be a glass too many to be seen through.", classes="caption"),
                        note=f"The {DIALLED.lower()}, before one page. Nothing else is changed."),
            kit.section(
                "What one line more adds",
                kit.numeral(every, caption=f"pictures, from {len(GLASSES)} glasses, {len(BODIES)} bodies and {len(PAGES)} pages. "
                                           f"{on_one} of them are above."),
                kit.table([("A glass more", f"+{every // len(GLASSES)}"), ("A body more", f"+{every // len(BODIES)}"),
                           ("A page more", f"+{on_one}")]),
                text("One word of STANDING", classes="label", margin_top=10),
                standing([(body, OTHER_GLASS), *STANDING[1:]], marked=[OTHER_GLASS]),
                standing([(OTHER_BODY, glass), *STANDING[1:]], marked=[OTHER_BODY]),
                text("Where they meet", classes="label", margin_top=10),
                kit.listing(kit.source(worn), marked=("body", "glass"), font_size=10.5)),
            spans=(8, 4)),
        title="Glass forms",
        subtitle="Any glass, on any body, before any page. Each of the three is one name, and the other two stay as they are.",
        stylesheet=[kit.STYLESHEET, rule(".code", font_size=10.5, overflow_wrap="anywhere"),
                    rule(".standing", position="absolute", left=0, top=0, width=200, text_align="center", font_size=12.5,
                         color=PALE)])
