"""Any part of a scene in any surface, any places as any body, and the count that comes back.

A frame can be told to do to a scene what no body in it knows of. There are two
rows of blocks, all of one grey surface, and a block knows only which row it is
in. A rule picks some of them, and those are drawn again in another surface.
Seven hundred flakes stand at places worked out from a curve, and the curve is
told nothing of a flake. The places are asked for again: how many there are is
how many posts stand at the front, one for each hundred, and all that is said of
them on the sheet is read from them. The stretch of the curve that is dealt goes
round it by the sketch's clock.

Beneath, five surfaces are crossed with five ways to pick, each cell compared
with the same picture where nothing is picked, and four sources of places with
four bodies. The scene is then made again by the same call with one word changed.

EDIT THESE FIRST, a word or a number each
  SELECT: "Near" to "Far", and the other row is red. SELECTIONS holds the rules: only() with any names, or a function of a row's name
    and the place in it. An entry more there is a column more.
  SURFACE: a name in SURFACES, where any material goes. One that is seen through lies over what it is drawn on. SLATE: what every
    block is declared in.
  HOW: over, instead, alone or untouched, what is done with those that were picked.
  MOTES: how many places. The flakes, the posts and the figures follow. POINTS_PER_POST: how many a post stands for.
  PLACES: a name in SOURCES, where any function goes that answers rows of x, y and z. STAMP: a name in STAMPS, where any body goes.
  RADII, HEIGHTS, STATIONS, SPREAD: the curve's own numbers. SPAN: how much of it is dealt, 1 for all. LAP: the seconds of a round.
  SIZES, FADE: how small and how large a flake is, and its colours from the first place to the last. FACES: the eye, a point, or None.
  BLOCK, BLOCKS, SPACING: the solid of the rows, how many stand in one, and how far apart.
"""

from collections.abc import Callable
from functools import lru_cache, partial
from math import cos, pi, radians, sin, sqrt, tau

import numpy as np
from sigil.color import rgba
from sigil.elements import box, column, row, rule, text
from sigil.fills import stripes
from sigil.signals import access, computed, each, signal
from sigil.text import layout
from sigil.world import (
    Material,
    camera,
    cuboid,
    instances,
    material,
    model,
    plane,
    sphere,
    texture,
)

from sigil import (
    Frame,
    Graphics,
    Path,
    Session,
    arrange,
    curves,
    kit,
    sketch,
    solids,
    use_frame,
    use_time,
)

INK, RED, GREY, PALE = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.sky, kit.PALETTE.background


# A part of the scene, and what is done with it.

def only(*names: str) -> Callable[[str, int], bool]:
    """The rows of these names, and none of the others."""
    return lambda name, place: name in names


def instead(picked: list, others: list, surface: Material) -> list:
    """Each wears the surface in place of its own. What is answered here and below is the bodies that come to the scene by it."""
    for body in picked:
        body.material = surface
    return []


def over(picked: list, others: list, surface: Material) -> list:
    """Each is drawn again on top of itself. Of two that hide what is behind them in one place, the first alone would be seen."""
    if surface.alpha_mode != "blend" and not surface.transmission:
        return instead(picked, others, surface)     # it hides what it is drawn on
    return [model(body.mesh, position=tuple(body.position), rotation=tuple(body.rotation), material=surface)
            for body in picked]


def alone(picked: list, others: list, surface: Material) -> list:
    """Each is drawn again, and the others are not seen."""
    for body in others:
        body.visible = False
    return over(picked, others, surface)


def untouched(picked: list, others: list, surface: Material) -> list:
    """Each stays as it was declared."""
    return []


# Places. Each answers rows of x, y and z, so many of them, at a moment of the lap from 0 to 1.

RADII, HEIGHTS, STATIONS = (250, 150), (90, -20), 6         # by turns far out and high, and close in and low
SPREAD = 16
SPAN, LAP = 0.72, 12.0

RAIL = curves.curve([(RADII[at % 2] * cos(tau * at / STATIONS), HEIGHTS[at % 2], RADII[at % 2] * sin(tau * at / STATIONS))
                     for at in range(STATIONS)], closed=True)


@lru_cache
def chance(count: int, seed: int) -> np.ndarray:
    """A number from 0 to 1 for each of so many, the same ones every time."""
    return np.random.default_rng(seed).random(count)


def rail(count: int, moment: float, span: float = SPAN) -> np.ndarray:
    """Along a stretch of the curve that ends where the moment is, and out from it as far as SPREAD."""
    head = moment * RAIL.length()
    dealt = curves.along(RAIL, count, start=head - span * RAIL.length(), end=head)
    at, up, right = np.array([(place.position, place.up, place.right) for place in dealt]).swapaxes(0, 1)
    out, angle = SPREAD * np.sqrt(chance(count, 1)), tau * chance(count, 2)
    return at + (out * np.sin(angle))[:, None] * up + (out * np.cos(angle))[:, None] * right


def grid(count: int, moment: float) -> np.ndarray:
    """A square of rows and columns, with a wave that runs through it."""
    side = round(sqrt(count))
    down, across = np.divmod(np.arange(count), side)
    x, z = 420 * (across / (side - 1) - 0.5), 420 * (down / (side - 1) - 0.5)
    return np.column_stack([x, 40 + 34 * np.sin(np.hypot(x, z) / 38 - tau * moment), z])


def ball(count: int, moment: float) -> np.ndarray:
    """Evenly over a ball that turns."""
    high, around = np.linspace(-1, 1, count), np.arange(count) * pi * (3 - sqrt(5)) + tau * moment
    wide = np.sqrt(1 - high**2)
    return 105 * np.column_stack([wide * np.cos(around), high, wide * np.sin(around)]) + (0, 45, 0)


def letter(character: str, high: float) -> Path:
    """The outline of a letter, its middle at the middle."""
    drawn = layout(character, font_family=kit.SANS, font_weight=700, font_size=1.4 * high).outline()
    left, top, width, height = drawn.bounds()
    return drawn.transformed((1, 0, 0, 1, -left - width / 2, -top - height / 2))


def outline(count: int, moment: float) -> np.ndarray:
    """Round the edge of a letter and of the hole in it."""
    return np.array([(place.x, 60 - place.y, 0) for place in arrange.along(letter("R", 260), count)])


# What meets.

SLATE = material(GREY, roughness=0.6)
SURFACES = {
    "Paint": lambda: material(RED, roughness=0.6),
    "Metal": lambda: material("#ff3b52", metallic=1, roughness=0.22),
    "Stripes": lambda: material(color_texture=texture(stripes(RED, PALE, size=8), 256, 128), roughness=0.6),
    "Film": lambda: material("#e4002b80", alpha_mode="blend", roughness=0.6),
    "Bars": lambda: material(color_texture=texture(stripes(RED, "transparent", size=8, angle="90deg"), 256, 128), alpha_mode="blend"),
}
SELECTIONS = {
    "Near": lambda: only("near"),
    "Far": lambda: only("far"),
    "Both": lambda: only("near", "far"),
    "Every other": lambda: lambda name, place: place % 2 == 0,
    "None": lambda: only(),
}
SOURCES = {"A curve": rail, "A grid": grid, "A ball": ball, "A letter": outline}
STAMPS = {
    "Flake": lambda: plane(7, 7),
    "Block": lambda: cuboid(6, 6, 6, radius=1),
    "Ball": lambda: sphere(3.6),
    "Letter": lambda: solids.extrude(letter("R", 9), 3, bevel_size=0.3),
}


SELECT, SURFACE, HOW = "Near", "Paint", over
BLOCK, BLOCKS, SPACING = solids.superellipsoid((30, 44, 30), 5), 5, 96
ROWS = {"far": -300, "near": 110}                           # how far toward the viewer each row stands
PLACES, STAMP, MOTES = "A curve", "Flake", 700
SIZES, FADE = (0.5, 1.5), (GREY, INK)
POST, POINTS_PER_POST = solids.superellipsoid((9, 18, 9), 2), 100
EYE = {"position": (0, 210, 620), "target": (0, -28, 0), "fov": "37deg"}
FACES = EYE["position"]
FLOOR, WALL = -104, "#a5a195"
HIGH, CELL = 590, 620 // len(SELECTIONS)                    # the large picture, and one of the first crossing


def rows(block=BLOCK) -> dict[str, list]:
    """The scene: two rows alike. A block is told where it stands, and not that it will be picked."""
    return {name: [model(block, position=(SPACING * (at - (BLOCKS - 1) / 2), -60, z), rotation=(0, radians(9 * at), 0), material=SLATE)
                   for at in range(BLOCKS)] for name, z in ROWS.items()}


def pick(parts: dict[str, list], select: Callable) -> tuple[list, list]:
    """The bodies that a rule picks, and the others."""
    asked = [(select(name, at), body) for name, bodies in parts.items() for at, body in enumerate(bodies)]
    return [body for yes, body in asked if yes], [body for yes, body in asked if not yes]


def stand(stamp, places, sizes=SIZES, fade=FADE, faces=FACES):
    """A body at every place there is."""
    def turned():
        if faces is None:
            return 0, 0, 0
        x, y, z = (np.array(faces) - access(places)).T
        return np.column_stack([-np.arctan2(y, np.hypot(x, z)), np.arctan2(x, z), np.zeros(len(x))])

    count = computed(lambda: len(access(places)))
    tail, head = (np.array(rgba(color)) for color in fade)
    return instances(stamp(), places, rotation=computed(turned),
                     scale=computed(lambda: sizes[0] + (sizes[1] - sizes[0]) * chance(count(), 3)),
                     color=computed(lambda: tail + (head - tail) * np.linspace(0, 1, count())[:, None]))


def tally(places):
    """A post for each hundred, counted from the places that came back."""
    posts = computed(lambda: len(places()) // POINTS_PER_POST)

    def post(at: int):
        across = computed(lambda: min(34, 420 / posts()) * (at - (posts() - 1) / 2))
        return model(POST, position=(across, FLOOR + 18, 200), material=material(INK))

    return each(computed(lambda: range(posts())), post)


def shown(*things, **given):
    return kit.studio(*things, **{"camera": camera(**EYE), "reach": 330, "floor": FLOOR, "background": WALL, **given})


def bench(select: str, surface: str, how: Callable = HOW, **placed):
    """The two rows by themselves, with one thing done to them: a cell of the first crossing."""
    parts = rows()
    picked, others = pick(parts, SELECTIONS[select]())
    return shown(picked, others, how(picked, others, SURFACES[surface]()),
                 camera=camera((0, 240, 620), (0, -62, 0), fov="29deg"), **placed)


def changed(selections: list[str], surfaces: list[str], wide: int, high: int) -> np.ndarray:
    """What share of each picture is another than where nothing is picked, read from the pixels."""
    @sketch(size=(wide * len(selections), high * (len(surfaces) + 1)))
    def sheet():
        cell = {"width": wide, "height": high, "samples": 4}
        return column(row(bench(select, surface, how, **cell) for select in selections)
                      for surface, how in [*((surface, HOW) for surface in surfaces), (surfaces[0], untouched)])

    image = Session(sheet).frame(0).draw("device", pixel_ratio=1).image()
    cells = np.frombuffer(image.rgba8(), np.uint8).reshape(len(surfaces) + 1, high, len(selections), wide, 4)[..., :3].astype(int)
    return (abs(cells[:-1] - cells[-1:]).max(-1) > 4).mean((1, 3))


@sketch(size=(1440, 1984 + (CELL + 32) * len(SURFACES) + 184 * len(SOURCES)), capture_at=4.0, pixel_ratio=2)
def compute_variant():
    time = use_time()
    moment = computed(lambda: time() / LAP % 1)

    def room(select=SELECT, surface=SURFACE, how=HOW, block=BLOCK, places=PLACES, stamp=STAMP, motes=MOTES, faces=FACES, **given):
        """The scene and all that is done to it, with its rows, what was picked of them and the places."""
        parts = rows(block)
        picked, others = pick(parts, SELECTIONS[select]())
        source = SOURCES.get(places, places)
        dealt = computed(lambda: source(motes, moment()))
        return (shown(picked, others, how(picked, others, SURFACES[surface]()), stand(STAMPS[stamp], dealt, faces=faces),
                      tally(dealt), **given), parts, picked, dealt)

    space, parts, picked, places = room(position="absolute", inset=0)
    names = [(text(name, classes=["name", {"live": bodies[0] in picked}]), lambda body=bodies[0]: beside(body))
             for name, bodies in parts.items()]
    ground = signal(())

    @use_frame
    def follow(frame: Frame):
        for name, place in names:
            name.translate_x, name.translate_y = space.to_local(*space.project(place())[:2])
        ground.set(tuple((body in picked, *body.bounds.min[::2], *body.bounds.size[::2]) for bodies in parts.values() for body in bodies))

    def read(words: str, reading: Callable[[np.ndarray], float]):
        return words, computed(lambda: f"{reading(places()):,.0f}")

    def again(label: str, code: str, caption: str, **words):
        return kit.figure(room(height=214, **words)[0], label=label, code=code, caption=caption)

    other = "Near" if SELECT == "Far" else "Far"
    shares = changed([*SELECTIONS], [*SURFACES], 1100 // len(SELECTIONS), CELL)
    return kit.stage(
        kit.columns(
            box(space, *(name for name, _ in names), classes="room", height=HIGH),
            kit.section("What came back",
                kit.numeral(computed(lambda: len(places())), caption=computed(lambda:
                    f"places, so {len(places()) // POINTS_PER_POST} posts stand, one for each {POINTS_PER_POST}. "
                    "They are counted from the places, and not from the number that was asked for.")),
                kit.table([read("Highest", lambda at: at[:, 1].max()), read("Lowest", lambda at: at[:, 1].min()),
                           read("Farthest from the middle", lambda at: np.hypot(at[:, 0], at[:, 2]).max()),
                           read("Nearest to the eye", lambda at: np.linalg.norm(at - EYE["position"], axis=1).min())]),
                kit.chart(computed(lambda: [*places()[::7, 1]]), x_ticks=(), height=112),
                text("How high each place is, from the first to the last.", classes="caption"),
                kit.listing(f"picked, others = pick(rows(), {kit.source(SELECTIONS[SELECT])})",
                            f"{HOW.__name__}(picked, others, {kit.source(SURFACES[SURFACE])})",
                            f"stand({kit.source(STAMPS[STAMP])}, places)", "tally(places)",
                            marked=("pick", HOW.__name__, "stand", "tally"), font_size=11, white_space="pre-wrap")),
            spans=(8, 4)),
        kit.columns(
            kit.section("From above", kit.well(lambda pen: plan(pen, places(), ground()), padding=0, height=300),
                        note="Drawn from the places."),
            kit.section("What is done with those that were picked", kit.comparison(
                kit.figure(bench(SELECT, "Film", how, height=118), code=f"HOW = {how.__name__}", caption=said) for how, said in (
                    (over, "Drawn again, on top of itself."), (instead, "The film in place of the grey."),
                    (alone, "The others are not drawn."), (untouched, "As it was declared."))),
                kit.listing(kit.source(over), marked=("over", "model"), font_size=11),
                note="A film, on those that SELECT picks."),
            spans=(4, 8)),
        kit.section("Any part, in any surface", box(
            text(""), *(box(text(name, classes="label"), text(kit.source(call), classes="code")) for name, call in SELECTIONS.items()),
            *(part for (surface, call), cells in zip(SURFACES.items(), shares) for part in (
                box(text(surface, classes="label"), text(kit.source(call), classes="code")),
                *(box(bench(select, surface, height=CELL), text(f"{share:.1%}" if share else "0", classes="caption"), gap=5)
                  for select, share in zip(SELECTIONS, cells)))),
            classes="crossing", grid_template_columns=f"200px repeat({len(SELECTIONS)}, 1fr)"),
            note="Under a cell is how much of the picture is another than where none is picked: as much for every surface that covers."),
        kit.section("Any places, as any body", box(
            text(""), *(box(text(name, classes="label"), text(kit.source(call), classes="code")) for name, call in STAMPS.items()),
            *(part for name, source in SOURCES.items() for part in (
                box(text(name, classes="label"), text(f"{source.__name__}(100, 0.3)", classes="code"),
                    text(extent(source(100, 0.3)), classes="caption")),
                *(shown(stand(stamp, source(100, 0.3), sizes=(2.6, 4)), height=170, camera=camera((0, 210, 620), (0, 20, 0), fov="34deg"))
                  for stamp in STAMPS.values()))),
            classes="crossing", grid_template_columns=f"200px repeat({len(STAMPS)}, 1fr)"),
            note="No source is told what will stand at its places. From the first to the last they run from grey to ink."),
        kit.section("One word changed", kit.comparison(
            again("The other row", f'select="{other}"', "What was picked is as it was declared.", select=other),
            again("Another surface", 'surface="Bars"', "It lies over the grey.", surface="Bars"),
            again("Fewer places", "motes=300", f"{300 // POINTS_PER_POST} posts, and nothing else was told.", motes=300),
            again("A shorter stretch", "places=partial(rail, span=0.2)", "As many places, nearer together.",
                  places=partial(rail, span=0.2))),
            kit.comparison(
            again("Other places", 'places="A ball"', "Neither a flake nor a post knows.", places="A ball"),
            again("Another body at them", 'stamp="Letter"', "Each with its hole.", stamp="Letter"),
            again("Another solid in the rows", 'block=solids.extrude(letter("R", 88), 40)', "The rule is of names, and not of a shape.",
                  block=solids.extrude(letter("R", 88), 40, bevel_size=4)),
            again("Turned to another place", "faces=(900, 200, 900)", "Each flake is seen from the side.", faces=(900, 200, 900))),
            note="The same scene, made again by the same call."),
        title="Any part, any places",
        subtitle="A frame draws any part of a scene again in any surface, stands a body at any places, and is asked for "
                 "what it made. No body in it knows.",
        footer="The places are arrays, worked out by the sketch on the processor and there at once. A program that works them out on "
               "the graphics device, and is asked for them a frame later, is not shown.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", overflow="hidden"),
            rule(".name", position="absolute", left=0, top=0, padding=(1, 5), background=PALE, font_size=12, font_weight=700),
            rule(".live", color=RED),
            rule(".crossing", display="grid", gap=(12, 8)),
            rule(".code", font_size=10, overflow_wrap="anywhere"), rule(".caption", font_size=11),
        ])


def beside(body) -> tuple[float, float, float]:
    """A place on the ground to the left of a body."""
    low, high = body.bounds.min, body.bounds.max
    return low[0] - 56, low[1], high[2]


def extent(places: np.ndarray) -> str:
    wide, high, deep = np.ptp(places, axis=0)
    return f"{len(places)} places, {wide:.0f} wide, {high:.0f} high and {deep:.0f} deep"


def plan(pen: Graphics, places: np.ndarray, ground: tuple):
    """The scene from above: the places as dots, the last of them ringed, and the ground each block takes up."""
    pen.translate(pen.width / 2, pen.height / 2 + 24)
    pen.scale(pen.height / 640)
    pen.no_stroke()
    for picked, x, z, wide, deep in ground:
        pen.fill(RED if picked else GREY)
        pen.rect(x, z, wide, deep)
    pen.fill(INK)
    pen.instances(Path.circle(0, 0, 2.2), places[:, ::2])
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(2.5)
    pen.circle(places[-1, 0], places[-1, 2], 13)
