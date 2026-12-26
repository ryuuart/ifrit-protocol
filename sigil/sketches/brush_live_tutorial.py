"""Any brush, in any ink, along any path, through any field, on any ground: six short scenes and what they cross.

A stroke is ``brush.paint(pen, bent(path, field, seconds), tool, color=ink)``,
and no part of that knows another. A field answers which way to turn at a place
and a time, so what goes through one moves while the brush, its ink and its
chance stand still. The window plays the scenes one after another, beside the
frame of a scene and the body that draws it. Two of them keep what they drew.
Under it every field meets every line, every tool meets every way of covering a
letter with a hole in it, and six scenes stand with one word changed.

A click on the window holds the scene where it stands, and another lets it go on.

EDIT THESE FIRST: each is one word or one number, and everything else follows.
  SCENES      a row a scene: its field, the tools and inks it deals from, its ground, whether its canvas is
              kept, its seed and the word it signs with. Move a row, leave one out or add one.
  SECONDS     how long each scene stays.
  FIELDS      a function a field, of x, y and the time. An entry more is a column more, and one more in the walk.
              "current" and "orbit" are a wave and a vortex, each with its own numbers.
  TOOLS       a brush a name, stock or made of one that is.
  LINES       what goes through the fields, and WAYS how a region is covered: a call each, a row each.
  LETTER      the outline in both: another letter, or any path.
  PIGMENTS    the inks that the scenes share.
  DROPS, RAYS, RUNS, RIBBONS, EVERY, TURN, BREATH: how many drops a frame, how many of the others, how many frames
              from one patch to the next, how fast the wheel goes round, and how far and how fast the corners walk.
  CHANGES     the edits of the last row, each a scene with something replaced.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, fields, replace
from itertools import cycle, islice
from math import atan2, ceil, cos, degrees, dist, pi, radians, sin, tau
from random import Random

import numpy as np

from sigil import (
    Graphics, Image, Path, arrange, brush, kit, motion, render_cpu, shapes, sketch, text, use_frame, use_time,
)
from sigil.brush import Brush, Drive
from sigil.color import with_alpha
from sigil.elements import box, canvas, image, rule
from sigil.elements import text as words
from sigil.signals import computed, signal

SIDE = 600                                      # every scene is drawn in a square this wide
SECONDS, FPS = 5, 30
DROPS, RUNS, RAYS, RIBBONS, EVERY = 1, 30, 20, 4, 5
TURN = 30                                       # degrees a second
BREATH = (20, 3.0), (30, 2.3)                   # how far the corners of each region walk, and how fast

PIGMENTS = "#002185", "#003d33", "#fcd400", "#ff2603", "#6b9405"
WET = "#2b6959", "#4ad6b0", "#80abc7", "#4f94cc", "#f5694f", "#ffd400"
CREAM, NIGHT, SAGE, PEACH, SLATE = "#fffceb", "#080f15", "#e2e7dc", "#ffe6d4", "#445e87"
PALE, NAVY, ROSE, GOLD = "#f5f7f0", "#0d2e59", "#c76182", "#e0b512"

# The tools.

# workaround: the device refuses a picture of some tens of thousands of soft dabs, so the grains here have a hard edge.
GRAIN = Path.circle(0, 0, 0.5)
LEAD = replace(brush.pencil, tip=GRAIN, spacing="0.45px", scatter=0.62, dab=0.17, flow=1, size_by=(),
               dab_by=Drive("random", (0.5, 1, 1.6)))
STICK = replace(brush.charcoal, size=13, tip=GRAIN, dab=0.07, spacing=0.45, jitter=1, bristles=5, flow=0.62, density=0.9)
BLOCK = Path.rect(-0.5, -0.5, 1, 1)
CHIP = Path.polygons([[(-0.47, -0.47), (0.31, -0.47), (0.31, 0.31), (-0.47, 0.31)],
                      [(0.19, 0.19), (0.5, 0.19), (0.5, 0.5), (0.19, 0.5)]])
TOOLS = {
    "marker": Brush(size=12, tip=BLOCK, spacing=0.28, scatter=0.13, flow=0.3, opacity=0.36, blend_mode="multiply"),
    "watercolor": Brush(size=13, tip=CHIP, spacing="2.4px", scatter=0.1, flow=0.085, pressure=(0.6, 1, 0.6),
                        size_by=Drive("pressure"), blend_mode="multiply"),
    "spray": brush.spray,
    "charcoal": STICK,
    "HB": replace(LEAD, size=5, density=0.8),
    "2B": replace(LEAD, size=7, spacing="0.36px"),
    "coloured pencil": replace(LEAD, size=6, density=0.9, flow=0.5),
    "2H": replace(LEAD, size=3.5, dab=0.24, flow=0.6),
    "technical pen": replace(brush.ink, size=1.4, size_by=()),
    "white charcoal": replace(STICK, size=11, blend_mode="screen", pressure=0.7),
}

# The fields: which way to turn at a place and a time, in radians.


def wave(x: float, seconds: float, direction=0.0, amplitude=0.48, wavelength=118.0, speed=0.6) -> float:
    return direction + amplitude * sin(tau * x / wavelength + speed * seconds)


def vortex(x: float, y: float, middle=(300, 300), way=-1, pull=0.12) -> float:
    return atan2(y - middle[1], x - middle[0]) + (way - pull) * pi / 2


FIELDS = {
    "none": lambda x, y, t: 0,
    "hand": lambda x, y, t: 0.18 * sin(0.045 * x + 0.021 * y + t),
    "waves": lambda x, y, t: 0.42 * sin(0.018 * x + t),
    "seabed": lambda x, y, t: 0.24 * sin(0.011 * x + 0.006 * y + t) - 0.18,
    "current": lambda x, y, t: wave(x, t, amplitude=0.48, wavelength=118),
    "zigzag": lambda x, y, t: 0.55 if sin(0.08 * x) >= 0 else -0.55,
    "columns": lambda x, y, t: pi / 2 + 0.12 * sin(0.025 * y),
    "curved": lambda x, y, t: atan2(y, x) + pi / 2,
    "spiral": lambda x, y, t: atan2(y, x) + 0.42 * pi,
    "orbit": lambda x, y, t: vortex(x, y, way=-1, pull=0.12),
}

# What is made by hand, since the package has no word for it. Each takes any path.


def bent(path: Path, field: Callable[[float, float, float], float], seconds: float, step: float = 5) -> Path:
    """A path of which every step keeps its length and turns by what a field answers where it sets out.

    ``sigil.paths.displace`` moves a line by the distance along it, and a field goes by the place. An open line sets out
    from where it did. The closed ones are one piece: the way from the first to each of the others goes through the
    field too, so where that turns everything alike a hole stays in its letter. Each is kept closed, what it misses by
    shared out along it, and all of them stand about where they stood.
    """
    def walk(places: np.ndarray, start) -> np.ndarray:
        x, y = start
        walked = [(x, y)]
        for across, down in np.diff(places, axis=0).tolist():
            turn = field(x, y, seconds)
            x, y = x + across * cos(turn) - down * sin(turn), y + across * sin(turn) + down * cos(turn)
            walked.append((x, y))
        return np.array(walked)

    made, rings, walked = Path(), [], []
    for line in path.subpaths():
        places = np.array([line.point_at_length(along)[:2]
                           for along in np.linspace(0, line.length(), max(2, round(line.length() / step) + 1))])
        if not line.is_closed():
            made.extend(Path.polygon(walk(places, places[0]), closed=False))
            continue
        rings.append(places)
        first = rings[0][0]
        way = np.linspace(first, places[0], 2 + int(dist(first, places[0]) / step))
        ring = walk(places, walk(way, first)[-1])
        walked.append((ring - np.linspace(0, 1, len(ring))[:, None] * (ring[-1] - ring[0]))[:-1])
    if rings:
        aside = np.concatenate(rings).mean(0) - np.concatenate(walked).mean(0)
        made.extend(Path.polygons([ring + aside for ring in walked]))
    return made


def wash(pen: Graphics, region: Path, ink: str, *, bleed=0.3, opacity=0.35, texture=0.4, rim=0.4, seed=0) -> None:
    """A wash that runs on past its outline, thin copies one over another, where ``brush.fill`` stops at the outline."""
    chance, dice = Random(seed), np.random.default_rng(Random(seed).getrandbits(32))
    x, y, width, height = region.bounds()
    size = min(width, height)
    # workaround: sigil.paths.displace fails on an outline with a side so short that one place of it is left, as the
    # letters b and 8 have, so each place is moved by hand here, out along the way that the outline faces.
    rings = [np.array([ring.point_at_length(along) for along in np.arange(0, ring.length(), 3)]).T
             for ring in region.subpaths() if ring.length()]
    clockwise = sum(np.sum(across * np.roll(down, -1) - np.roll(across, -1) * down) for across, down, _ in rings) > 0

    def wet(reach: float, ripple: float) -> Path:
        """The region with its edge moved out so far, and rippled so far either way."""
        copy, moved = chance.uniform(0, 999), []
        for across, down, heading in rings:
            out = reach + motion.noise((across, down, copy), -ripple, ripple, frequency=1 / 40)
            out = out if clockwise else -out
            moved.append(np.stack([across + out * np.sin(heading), down - out * np.cos(heading)], 1))
        return Path.polygons(moved)

    with pen.layer(blend_mode="multiply"):
        pen.no_stroke()
        for copy in range(18):
            pen.fill(with_alpha(ink, opacity / 4 * chance.uniform(0.7, 1.2)))
            pen.path(wet(size * chance.gauss(0.2 * bleed / 18, 0.004 + 0.03 * bleed), size * (0.008 + 0.09 * bleed)))
        with pen.layer(blend_mode="destination-out", clip=region):      # blooms, where clean water lifts the pigment
            pen.fill(with_alpha("white", 0.1 * texture))
            middle, spread = (x + width / 2, y + height / 2), (width / 2.8, height / 2.8)
            pen.instances(Path.circle(0, 0, 1), dice.normal(middle, spread, (140, 2)),
                          scale=size * dice.uniform(0.03, 0.2, 140))
        with pen.layer(clip=region):                                     # and grains, where it settles
            pen.fill(with_alpha(ink, 0.5 * opacity))
            grains = int(width * height * texture / 30)
            pen.instances(Path.circle(0, 0, 1), dice.uniform((x, y), (x + width, y + height), (grains, 2)),
                          scale=dice.uniform(0.2, 0.8, grains))
        pen.no_fill()
        for line in range(3):
            pen.stroke(with_alpha(ink, opacity * rim * chance.uniform(0.6, 1.2)))
            pen.stroke_width(size * chance.uniform(0.004, 0.014))
            pen.path(wet(chance.uniform(-1, 1.5), size * 0.02))


# The scenes. A body is told the pen, the row it stands in, what bends a path, its chance and the time, and answers how
# many marks it laid.


@dataclass(frozen=True)
class Scene:
    word: str
    body: Callable
    field: str | Sequence[str]                  # a name, or several to go through while the scene lasts
    tools: Sequence[str]
    inks: Sequence[str]
    ground: str
    ink: str                                    # of the word
    kept: bool = False                          # whether a frame is laid over the ones before it
    seed: int = 1


def rain(pen, scene, bend, chance, seconds):
    for drop in range(DROPS):
        tool = TOOLS[chance.choice(scene.tools)]
        x, y = chance.uniform(0, SIDE), chance.uniform(0, SIDE)
        way, long = chance.uniform(0, tau), chance.uniform(140, 240)
        fall = Path.line(x, y, x + long * cos(way), y + long * sin(way))
        brush.paint(pen, bend(fall), tool, color=chance.choice(scene.inks),
                    size=tool.size * chance.uniform(0.7, 1.6), seed=drop)
    return DROPS


def currents(pen, scene, bend, chance, seconds):
    first, last = TOOLS[scene.tools[0]], TOOLS[scene.tools[-1]]
    ring = shapes.blob(scene.seed, lobes=40, amplitude=0.02,
                       radius=180, x=300, y=300)
    brush.paint(pen, bend(ring), first, color=scene.inks[0])
    starts = [(SIDE * chance.random(), SIDE * chance.random())
              for run in range(RUNS)]
    runs = Path.lines([(x, y, x + 75, y) for x, y in starts])
    brush.paint(pen, bend(runs), last, color=scene.inks[-1])
    return 1 + RUNS


def wheel(pen, scene, bend, chance, seconds):
    for ray in range(RAYS):
        way = radians(TURN * seconds) + tau * ray / RAYS
        start = arrange.on_ring(300, 300, 100, -way)
        line = Path.line(start.x, start.y, start.x + 320 * cos(way),
                         start.y + 320 * sin(way))
        dealt = Random(f"{scene.seed} {ray}")
        brush.paint(pen, bend(line), TOOLS[dealt.choice(scene.tools)],
                    color=dealt.choice(scene.inks), seed=ray)
    hub = Path.circle(300, 300, 100)
    dealt = Random(f"{scene.seed}, {int(2 * seconds)}")
    brush.paint(pen, hub, TOOLS[dealt.choice(scene.tools)],
                color=dealt.choice(scene.inks))
    return RAYS + 1


def hatches(pen, scene, bend, chance, seconds):
    laid = 0
    dealt = zip(cycle(scene.tools), cycle(scene.inks))
    for corners, (reach, rate), ruled, size, (tool, ink) in zip(
            CORNERS, BREATH, RULED, (6.5, 3), dealt):
        places = [arrange.on_ring(x, y, reach,
                                  tau * chance.random() + rate * seconds)
                  for x, y in corners]
        region = bend(Path.polygon([(at.x, at.y) for at in places]))
        lines = brush.hatch(region, **ruled)
        brush.paint(pen, lines, TOOLS[tool], color=ink, size=size)
        laid += len(lines.subpaths())
    return laid


def patches(pen, scene, bend, chance, seconds):
    if round(seconds * FPS) % EVERY:
        return 0
    x, y = SIDE * chance.random(), SIDE * chance.random()
    width, height = chance.uniform(50, 140), chance.uniform(50, 140)
    patch = bend(Path.rect(x - width / 2, y - height / 2, width, height))
    wash(pen, patch, chance.choice(scene.inks), seed=f"{x}",
         bleed=chance.uniform(0.1, 0.55),
         opacity=chance.uniform(0.24, 0.43))
    brush.paint(pen, patch, TOOLS[scene.tools[0]], color=GOLD, size=1)
    return 2


def ribbons(pen, scene, bend, chance, seconds):
    phase = 1.6 * seconds
    x, y = 280 - 150 * cos(tau * sin(phase)), 300 + 50 * sin(0.83 * phase)
    press = 0.77 + 0.23 * sin(0.71 * phase)
    round, thick, thin = islice(cycle(scene.tools), 3)
    moon = Path.circle(155, 140, 50)
    brush.paint(pen, moon, TOOLS[round], color=scene.inks[0], size=13)
    for ribbon in range(RIBBONS + 1):
        points = [(30 + 55 * ribbon, 30),
                  (250 - 3 * ribbon, 100 + 5 * ribbon),
                  (x, y), (570 - 100 * ribbon, 570)]
        curve = shapes.curve(points)
        tool = TOOLS[thin if ribbon else thick]
        brush.paint(pen, bend(curve), tool, color=scene.inks[-1],
                    pressure=(0.68, 0.8, press, 0.68),
                    at=[curve.nearest(*point)[2] for point in points])
    return RIBBONS + 2


CORNERS = [[(80, 150), (180, 150), (420, 150), (480, 450), (280, 450), (130, 450)],
           [(250, 250), (500, 300), (300, 520)]]
RULED = {"spacing": 15, "angle": "45deg"}, {"spacing": 10, "angle": "130deg", "jitter": 0.1}
RAIN = Scene("*SIGILDRAW", rain, "seabed", [name for name in TOOLS if name != "white charcoal"], WET,
             CREAM, "#0a0d0d", kept=True)
FIELD = Scene("*field()", currents, [*FIELDS], ["white charcoal", "HB"], [PALE], NIGHT, "#d1d6d6")
WHEEL = Scene("*stroke()", wheel, "seabed",
              ["marker", "marker", "watercolor", "watercolor", "charcoal", "HB", "2B", "technical pen"],
              PIGMENTS, SAGE, "#292926")
HATCH = Scene("*hatch()", hatches, "none", ["HB", "marker"], [ROSE, GOLD], PEACH, "#332e2b")
FILL = Scene("*fill()", patches, "none", ["marker"], PIGMENTS, CREAM, "#0d0d0a", kept=True)
SPLINE = Scene("*spline()", ribbons, "none", ["2B", "white charcoal", "2H"], [NAVY, PALE], SLATE, "#d6dbd9")
SCENES = [RAIN, FIELD, WHEEL, HATCH, FILL, SPLINE]


def standing(scene: Scene, seconds: float) -> str:
    """The name of the field that a scene goes through at a time."""
    names = [scene.field] if isinstance(scene.field, str) else scene.field
    return names[int(seconds / SECONDS * len(names)) % len(names)]


def passed(scene: Scene) -> str:
    if isinstance(scene.field, str):
        return "no field" if scene.field == "none" else scene.field
    return f"{len(scene.field)} fields in turn"


def lay(sheet: Graphics, scene: Scene, frame: int) -> int:
    """One frame of a scene, over the ones before it where the scene keeps its canvas, and how many marks that laid."""
    seconds = frame / FPS
    if not scene.kept or frame == 0:
        sheet.clear(scene.ground)
    field = FIELDS[standing(scene, seconds)]
    chance = Random(f"{scene.seed} {frame if scene.kept else 0}")       # fresh canvases are dealt the same every time
    with sheet.state():
        return scene.body(sheet, scene, lambda path: bent(path, field, seconds), chance, seconds)


def signed(pen: Graphics, sheet: Graphics, scene: Scene) -> None:
    """A canvas at the size of whatever it is shown in, with the word of its scene over it."""
    pen.scale(pen.width / SIDE)
    pen.draw(sheet)
    pen.fill(scene.ink)
    pen.text_style(kit.SANS, 40)
    pen.text_align("center", "middle")
    pen.text(scene.word, SIDE / 2, SIDE / 2)


def still(scene: Scene, seconds: float) -> Callable[[Graphics], None]:
    """A scene as it stands at a time, which is every frame up to then where its canvas is kept."""
    def draw(pen: Graphics):
        sheet, last = Graphics(SIDE, SIDE), round(seconds * FPS)
        for frame in range(0 if scene.kept else last, last + 1):
            lay(sheet, scene, frame)
        signed(pen, sheet, scene)
    return draw


# The crossings. A cell is the middle of the square, half of it each way.

SEEN = SIDE / 2


def letter(character: str) -> Path:
    outline = text.layout(character, font_family=kit.SANS, font_weight=700, font_size=330).outline()
    x, y, width, height = outline.bounds()
    return outline.transformed((1, 0, 0, 1, 300 - x - width / 2, 300 - y - height / 2))


LETTER = letter("a")
RUNG = Path.lines([(x, y, x + 62, y) for x in (190, 270, 350) for y in (200, 250, 300, 350, 400)])
CURVE = shapes.curve([(285, 262), (343, 244), (347, 307), (397, 334)])
RING = Path.circle(300, 300, 92)
LINES = {
    "Straight runs": lambda pen, bend: brush.paint(pen, bend(RUNG), TOOLS["technical pen"], color=NAVY, size=4),
    "A curve, pressed": lambda pen, bend: brush.paint(pen, bend(CURVE), brush.ink, color="#ff2603", size=22,
                                                       pressure=(0, 1, 0.1, 1)),
    "A ring": lambda pen, bend: brush.paint(pen, bend(RING), TOOLS["charcoal"], color="#003d33", size=26),
    "A letter with a hole": lambda pen, bend: brush.paint(pen, bend(LETTER), TOOLS["marker"], color="#002185", size=11),
    "The letter, hatched": lambda pen, bend: brush.paint(pen, brush.hatch(bend(LETTER), 11, angle="45deg"), TOOLS["2B"],
                                                          color=ROSE),
}
WAYS = {
    "Outline": lambda pen, region, tool, ink: brush.paint(pen, region, tool, color=ink),
    "Hatch": lambda pen, region, tool, ink: brush.paint(pen, brush.hatch(region, 17, angle="45deg"), tool, color=ink),
    "Fill": lambda pen, region, tool, ink: brush.fill(pen, region, tool, color=ink, edge=0.5),
    "Wash, then outline": lambda pen, region, tool, ink: [
        wash(pen, region, ink), brush.paint(pen, region, tool, color=ink)],
}
CHANGES = [
    lambda: replace(WHEEL, field="orbit"),
    lambda: replace(WHEEL, tools=["charcoal"]),
    lambda: replace(WHEEL, kept=True),
    lambda: replace(RAIN, field="zigzag"),
    lambda: replace(HATCH, field="current"),
    lambda: replace(SPLINE, tools=["spray"]),
]
LABEL, GAP = 168, 6
WIDE = (1120 - LABEL) / len(FIELDS) - GAP       # a cell of the fields, and one of the tools
BROAD = (1120 - LABEL) / len(RAIN.tools) - GAP


def crossing(heads: Sequence, rows: Sequence[tuple[str, Callable, Sequence]]):
    """A column for each head and a row for each call, with its words beside it."""
    return box(box(), *heads,
               *(cell for name, call, cells in rows for cell in (
                   box(words(name, classes="label"), words(kit.source(call), classes="code"), gap=4), *cells)),
               display="grid", grid_template_columns=f"{LABEL}px repeat({len(heads)}, 1fr)", gap=GAP)


def middle(pen: Graphics) -> None:
    pen.scale(pen.width / SEEN)
    pen.translate((SEEN - SIDE) / 2, (SEEN - SIDE) / 2)


def covered(way: Callable, tool: Brush, ink: str, wide: float):
    """The letter covered one way with one tool, and how much of it that hides, read from its own pixels."""
    def drawn(draw: Callable[[Graphics], object]) -> Image:
        pen = Graphics(wide, wide)
        middle(pen)
        draw(pen)
        return render_cpu(pen.finish(), wide, wide, pixel_ratio=2, reference=False)

    def whole(pen: Graphics):
        pen.no_stroke()
        pen.fill("black")
        pen.path(LETTER)

    marks = drawn(lambda pen: way(pen, LETTER, tool, ink))
    hides, within = (np.frombuffer(picture.rgba8(), np.uint8)[3::4] / 255 for picture in (marks, drawn(whole)))
    return box(image(marks, width=wide, height=wide, background=CREAM, flex_shrink=0),
               words(f"{(hides * within).sum() / within.sum():.0%} hidden", classes="caption"), gap=3)


def headings(pen: Graphics, field: Callable, seconds: float, apart: float = 30) -> None:
    """A short line at every so many units of the square, the way the field turns one that runs to the right."""
    pen.scale(pen.width / SIDE)
    pen.stroke(kit.PALETTE.figure)
    pen.stroke_width(2.2)
    half, places = 0.36 * apart, np.arange(apart / 2, SIDE, apart).tolist()
    pen.lines([(x - half * cos(turn), y - half * sin(turn), x + half * cos(turn), y + half * sin(turn))
               for x in places for y in places for turn in [field(x, y, seconds)]])


def headed(name: str, field: Callable):
    """A field by name, as the lines it would turn at every place."""
    turns = [degrees(field(x, y, 0)) for x in range(150, 451, 10) for y in range(150, 451, 10)]
    said = f"{min(turns):.0f}° to {max(turns):.0f}°".replace("-", "−")
    return box(words(name, classes="label"), words(kit.source(field), classes="code", font_size=9.4),
               words(said, classes="caption"), classes="top")


SHEET = [kit.STYLESHEET, rule(".content", gap=30), rule(".well", border_radius=0, padding=0),
         rule(".code", font_size=10, overflow_wrap="anywhere"), rule(".listing", font_size=10, white_space="pre-wrap"),
         rule(".top", gap=3, padding_bottom=2)]


def row_of(scene: Scene) -> str:
    """All that a scene states, a line each, but for its body."""
    return "\n".join(f"{part.name}={getattr(scene, part.name)!r}".replace("'", '"')
                     for part in fields(Scene) if part.name != "body")


def tall(code: str, wide: float, size: float = 10, line_height: float = 1.25) -> float:
    """How tall some code is in a column so wide, so that the page has room for a longer row or call."""
    return text.layout(code, width=wide, font_family=kit.MONO, font_size=size, line_height=line_height,
                       overflow_wrap="anywhere").height


TOP = max(712, *(396 + tall(row_of(each), 455, line_height=1.5) + tall(kit.source(each.body), 455, line_height=1.5)
                 for each in SCENES))
HEIGHT = round(430 + TOP + max(tall(kit.source(field), WIDE, 9.4) for field in FIELDS.values())
               + sum(max(WIDE, tall(kit.source(call), LABEL) + 19) + GAP for call in LINES.values())
               + sum(max(BROAD + 22, tall(kit.source(way), LABEL) + 19) + GAP for way in WAYS.values())
               + 262 * ceil(len(SCENES) / 6)
               + (238 + max(tall(kit.source(change), 170) for change in CHANGES)) * ceil(len(CHANGES) / 6))


@sketch(size=(1200, HEIGHT), pixel_ratio=2, fps=FPS, capture_at=12.5)
def brush_live_tutorial():
    time = use_time()
    held, waited = signal(None), signal(0.0)     # the time a click stopped at, and how long the clicks have stopped for
    now = computed(lambda: (time() if held() is None else held()) - waited())
    place = computed(lambda: int(now() // SECONDS) % len(SCENES))
    scene = computed(lambda: SCENES[place()])
    frame = computed(lambda: int(now() % SECONDS * FPS))

    through = computed(lambda: standing(scene(), frame() / FPS))

    def press():
        if held() is None:
            held.set(time())
        else:
            waited.set(waited() + time() - held())
            held.set(None)

    sheet, marks = Graphics(SIDE, SIDE), signal(0)
    shown, last = None, -1

    @use_frame
    def catch_up(_):
        """Lays the frames that are missing, so a canvas that is kept is the same after a leap in time."""
        nonlocal shown, last
        if (shown, last) == (scene(), frame()):
            return
        if shown is not scene() or last > frame():
            shown, last = scene(), -1
        kept = shown.kept
        laid = [lay(sheet, shown, missing) for missing in range(last + 1 if kept else frame(), frame() + 1)]
        marks.set(sum(laid) + (marks() if kept and last >= 0 else 0))
        last = frame()

    def window(pen: Graphics):
        frame()
        signed(pen, sheet, scene())

    def hand(pen: Graphics):
        """Every tool of the row in every ink of it, a short stroke each."""
        pen.clear(scene().ground)
        small = min(1, pen.height / len(scene().inks) / 16)
        pen.scale(small)
        across, down = pen.width / small / len(scene().tools), pen.height / small / len(scene().inks)
        for row, ink in enumerate(scene().inks):
            for column, tool in enumerate(scene().tools):
                line = Path.line(across * (column + 0.15), down * (row + 0.5), across * (column + 0.85), down * (row + 0.5))
                brush.paint(pen, line, TOOLS[tool], color=ink, seed=row)

    def moving(call: Callable):
        def draw(pen: Graphics, field: Callable):
            middle(pen)
            call(pen, lambda path: bent(path, field, time()))
        return [kit.well(lambda pen, field=field: draw(pen, field), height=WIDE, background=CREAM)
                for field in FIELDS.values()]

    return kit.stage(
        kit.columns(
            kit.section(
                "The scenes in turn",
                kit.well(canvas(window, on_click=press, flex_grow=1, align_self="stretch"), height=643),
                kit.timeline([*((at / len(SCENES), each.word) for at, each in enumerate(SCENES)), 1],
                             at=computed(lambda: now() / SECONDS / len(SCENES) % 1)),
                index=1, note="A click holds the time, and another lets it go."),
            kit.section(
                "The row, and its body",
                kit.comparison(
                    kit.numeral(computed(lambda: f"{marks()}"), font_size=118, caption=computed(lambda: (
                        f"marks on the canvas, laid over {frame() + 1} frames" if scene().kept
                        else "marks on the canvas, all of this frame"))),
                    kit.figure(kit.well(lambda pen: headings(pen, FIELDS[through()], frame() / FPS), height=219),
                               code=computed(lambda: f"FIELDS[\"{through()}\"]"))),
                kit.listing(computed(lambda: row_of(scene())), marked=[f"{part.name}=" for part in fields(Scene)]),
                kit.listing(computed(lambda: kit.source(scene().body)), marked=["bend", "scene"]),
                kit.well(canvas(hand, flex_grow=1, align_self="stretch"), flex_grow=1, min_height=60),
                words(computed(lambda: f"Its hand of {len(scene().tools) * len(scene().inks)}: its tools across, its inks down."),
                      classes="caption"), index=2, flex_grow=1),
            spans=(7, 5), height=TOP),
        kit.section(
            "Each of them half way", kit.comparison(
                (kit.figure(kit.well(still(each, SECONDS / 2), height=170), label=each.word,
                           code=f"{each.body.__name__}, kept={each.kept}",
                           caption=f"Through {passed(each)}.")
                for each in SCENES), columns=6),
            index=3, note="A row is all a scene is told."),
        kit.section(
            "Any line through any field", crossing([headed(*each) for each in FIELDS.items()],
                                                   [(name, call, moving(call)) for name, call in LINES.items()]),
            index=4, note="A step keeps its length and turns by what the field answers. "
                          "A hole goes along, and crosses its letter where that is sudden.",
            code="bent(path, field, seconds)"),
        kit.section(
            "Any tool over any region", crossing(
                [box(words(name, classes="label"), classes="top") for name in RAIN.tools],
                [(name, way, [covered(way, TOOLS[tool], ink, BROAD) for tool in RAIN.tools])
                 for (name, way), ink in zip(WAYS.items(), cycle(["#002185", "#003d33", "#ff2603", "#6b9405"]))]),
            index=5, note="How much of the letter is hidden is read from its pixels.",
            code="way(pen, region, tool, ink)"),
        kit.section(
            "One word changed", kit.comparison(
                (kit.figure(kit.well(still(change(), 1.5), height=170), code=kit.source(change)) for change in CHANGES),
                columns=6),
            index=6, note="Each is a scene of the window at 1.5 seconds, with something else in its row."),
        title="Any brush, any line",
        subtitle="A mark is a brush, an ink, a path and a field, and none of them knows the others.",
        footer="bent() and wash() are written in this sketch: no word yet bends a path by the place, "
               "and brush.fill stops at the outline.",
        stylesheet=SHEET)
