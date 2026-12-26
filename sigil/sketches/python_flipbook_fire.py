"""Pictures that are data: a sheet of cells, three greys in one and a map of ways, each put where another could stand.

Two fires burn on one sheet of 64 cells. The left one mixes the two cells it
is between, the right one stands on a cell and jumps to the next, and each lamp
is as strong as the cell that plays. After them a sheet of numbers says which
cell is chosen, and how. Then the numbers and a ripple go, by the same call,
into four channels of four bodies. Last, one grey of three is carried along a
map with no seam. An operator takes any drawing and answers a drawing, and
knows nothing of fire: `play`, `channel` and `flow` stand whole at the foot.

EDIT THESE FIRST, each by one word
  FIRES: a row to a fire. Its sheet (FLAME, RIPPLE or COUNT), whether it blends, the cell it starts on, where it
    stands and the body that wears it (a word of BODIES). A third fire is one more row.
  FLAME, RIPPLE, COUNT: each sheet with its columns, its rows and its cells a second. FLAME at 8 a second tells the
    two fires plainly apart.
  HEAT: the colours of the flame, from cold to hot.
  CHOSEN: what chooses the cell, the clock, one number, a share of the whole, or a number for each copy.
  SHOWN, CHANNELS, WEARERS: which sheets fill the table, what of a surface they drive and which of BODIES wear them.
  HOT, FLOWING, WAY: the grey of the mask that heats the coals (r, g or b), what streams over them (MASK or a
    sheet), and along which map (SWIRL, DRIFT or SPREAD). STRENGTH, SPEED: how far it is carried, and how many times a
    second.
  GLOW: how much light the flame, the sparks and the coals give. MEETS: "blend" lays a flame over the scene as light,
    "opaque" shows the card it is on. FACES: "upright", "square" or "placed".
  SPARKS, CLIMB, SPARK: how many rise from a fire, how high, and how large each is.
  LAMP, EYE, EXPOSURE, TONE, BLOOM: the light over a fire, where the eye is, and how the light is taken.
"""

from collections.abc import Callable
from math import cos, pi, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, io, kit, render_cpu, sketch, use_frame, use_time
from sigil.compositor import layer, shader, stack
from sigil.elements import box, canvas, row, rule, span, text
from sigil.fills import frame
from sigil.filters import color_matrix
from sigil.motion import smoothstep
from sigil.signals import computed
from sigil.world import (camera, cuboid, curved_plane, directional_light, environment, group, instances, lathe, lumens,
                         material, plane, point_light, scene, texture)


class Sheet(NamedTuple):
    """Pictures of one size in rows, and how many of them pass in a second."""

    picture: object
    columns: int
    rows: int
    rate: float

    @property
    def cells(self) -> int:
        return self.columns * self.rows


# The operators.


def play(sheet: Sheet, at: float, blend: bool = True):
    """The sheet at a place counted in cells. Between two it is both, or the first alone."""
    def cell(index):
        return frame(sheet.picture, index, columns=sheet.columns, rows=sheet.rows)

    if not blend:
        return cell(at)
    return stack(layer(cell(at), opacity=1 - at % 1),
                 layer(cell(at + 1), opacity=at % 1, blend_mode="plus-lighter"))


def channel(drawing, which: str):
    """One of the three greys that a picture holds: "r", "g" or "b"."""
    row = [float(which == name) for name in "rgb"] + [0, 0]
    return color_matrix(drawing, [*row, *row, *row, 0, 0, 0, 1, 0])


def flow(drawing, way, strength: float, at: float):
    """The drawing carried along a map, whose red says how far across and green how far down."""
    return shader(STREAM, drawing, way, strength=strength, at=at)


STREAM = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let way = (sample(input1, uv).rg * 2.0 - 1.0) * params.strength;
    let first = fract(params.at);
    let second = fract(params.at + 0.5);
    return mix(sample(input0, fract(uv - way * first)),
               sample(input0, fract(uv - way * second)),
               abs(1.0 - 2.0 * first));
}"""


# The pictures.


def noise(x, y, period: int, seed: int):
    """A number by chance at every whole place and a smooth way between, the same again after a period."""
    kept = np.random.default_rng(seed).random((period, period))
    column, row = np.floor(x).astype(int), np.floor(y).astype(int)
    right, down = smoothstep(0, 1, x - column), smoothstep(0, 1, y - row)
    near, far = (kept[(row + step) % period, column % period] * (1 - right)
                 + kept[(row + step) % period, (column + 1) % period] * right for step in (0, 1))
    return near * (1 - down) + far * down


def heat(u, v, turn):
    """How hot a flame is at a place in its cell. All that rises comes round a whole number of times in a turn."""
    up, rise = 1 - v, 8 * turn
    across = (u - 0.5 + 0.42 * up * (noise(3 * u + 4, 2.5 * up - rise, 8, 1) - 0.5)
              + 0.2 * np.sqrt(up) * (noise(8 * u, 5 * up - 2 * rise, 16, 2) - 0.5))
    torn = (0.55 * noise(7 * across + 8, 2.6 * up - rise, 8, 3) + 0.3 * noise(12 * across + 16, 5 * up - 2 * rise, 16, 4)
            + 0.15 * noise(24 * across + 16, 10 * up - 4 * rise, 32, 5))
    body = 1 - (np.abs(across) / (0.4 - 0.16 * up)) ** 2
    hot = 1.45 * body * smoothstep(0, 0.14, up) - 2.9 * torn * up ** 0.8 + 0.35 * up
    edge = smoothstep(0, 0.05, up) * smoothstep(1, 0.8, up) * smoothstep(0, 0.08, 0.5 - np.abs(u - 0.5))
    return np.clip(hot, 0, 1) * edge


def ripple(u, v, turn):
    """Rings that run outward from the middle and die away before the edge."""
    out = 2 * np.hypot(u - 0.5, v - 0.5)
    return smoothstep(1, 0.7, out) * (0.5 + 0.5 * np.cos(tau * (2.5 * out - turn)))


def cells(what: Callable, columns: int, rows: int, width: int, height: int):
    """A sheet worked out pixel by pixel, from a number for every place in a cell and every share of the turn."""
    v, u = np.mgrid[:rows * height, :columns * width] + 0.5
    v, u = v / height, u / width
    return what(u % 1, v % 1, (v // 1 * columns + u // 1) / (columns * rows))


def numbered(columns: int, rows: int):
    """A sheet that says of every cell which it is."""
    pen = Graphics(columns * 96, rows * 96)
    pen.clear("black")
    pen.fill("white")
    pen.text_style(font_family="Helvetica Neue", font_size=84, font_weight=700)
    pen.text_align("center", "alphabetic")
    for index in range(columns * rows):
        pen.text(f"{index}", index % columns * 96 + 48, index // columns * 96 + 78)
    return render_cpu(pen.finish(), int(pen.width), int(pen.height), 2)


def in_three(*greys):
    return io.image(np.stack(np.broadcast_arrays(*greys), -1).clip(0, 1).astype(np.float32))


def way(along: Callable):
    """A map of ways, from how far across and down a place goes. It is counted from the middle, and a half is nowhere."""
    v, u = (np.mgrid[:64, :64] + 0.5) / 64 - 0.5
    across, down = along(u, v)
    return in_three(0.5 + 0.5 * across, 0.5 + 0.5 * down, 0 * u)


HEAT = ("#000000", 0), ("#730a00", 0.22), ("#fa4d08", 0.50), ("#ffb338", 0.76), ("#fff5d1", 1)
FLAME = Sheet(io.image(cells(heat, 8, 8, 96, 144), colors=HEAT), columns=8, rows=8, rate=32)
RIPPLE = Sheet(io.image(cells(ripple, 6, 4, 128, 128), colors=("#14284a", "#f0e6d2")), columns=6, rows=4, rate=12)
COUNT = Sheet(numbered(5, 2), columns=5, rows=2, rate=2)

V, U = (np.mgrid[:256, :256] + 0.5) / 256
OUT = 2 * np.hypot(U - 0.5, V - 0.5)
GRAIN = 0.6 * noise(7 * U, 7 * V, 7, 6) + 0.4 * noise(15 * U, 15 * V, 15, 7)
MASK = in_three(smoothstep(1, 0.2, OUT), smoothstep(0.35, 0.85, GRAIN), smoothstep(0.25, 0, np.abs(OUT - 0.7)))
SWIRL = way(lambda u, v: (0.4 * u - 1.4 * v, 1.4 * u + 0.4 * v))
DRIFT = way(lambda u, v: (0.7, 0))
SPREAD = way(lambda u, v: (1.4 * u, 1.4 * v))


# The fires.


class Fire(NamedTuple):
    sheet: Sheet
    blend: bool
    start: float
    x: float
    body: str = "card"


FIRES = [Fire(FLAME, blend=True, start=0, x=-172), Fire(FLAME, blend=False, start=23, x=172)]
HOT, WAY, STRENGTH, SPEED = "g", SWIRL, 0.18, 0.5
FLOWING = MASK
GLOW = {"flame": 0.009, "spark": 0.03, "coals": 0.02}
MEETS, FACES = "blend", "upright"
SPARKS, CLIMB, SPARK = 40, 250, 10
LAMP, LAMP_LIGHT = "#ffa35c", 4.0               # its colour, and what it delivers 220 units off
EYE, TARGET = (0, 215, 560), (0, 132, 0)
EXPOSURE, TONE, BLOOM = 1000, "aces", 0.05
RIM, CARD = 92, (150, 230)
STAGE = (900, 620)


def worn(drawing):
    return texture(drawing, 256, 256)


def giving(drawing, strength: float, tint="white"):
    """A surface that is only light. It covers what is behind it as far as it is bright."""
    cover = color_matrix(drawing, [0] * 15 + [0.5, 0.5, 0.5, 0, 0])
    return material("#000", alpha_mode=MEETS, specular=0, double_sided=True, color_texture=worn(cover),
                    emissive=tint, emissive_texture=worn(drawing), emissive_strength=strength)


def facing(place, how: str = FACES):
    """The turns that have a card at a place, or at each of many, look at the eye."""
    across, up, toward = np.moveaxis(np.asarray(EYE) - place, -1, 0)
    turn = np.arctan2(across, toward) * (how != "placed")
    lean = -np.arctan2(up, np.hypot(across, toward)) * (how == "square")
    return np.stack([lean, turn, 0 * turn], -1)


def each_its_own(sheet: Sheet, size: float, strength: float, tint, copies):
    """Many of one card, each on the cell that its own number names. Those on one cell are one body."""
    def those_on(cell: int):
        def of(name):
            return computed(lambda: copies()[name][copies()["cell"].astype(int) % sheet.cells == cell])
        return instances(plane(size, size, material=giving(play(sheet, cell, blend=False), strength, tint)), of("position"),
                         rotation=of("rotation"), scale=of("scale"), color=of("color"), cast_shadow=False)
    return [those_on(cell) for cell in range(sheet.cells)]


def rising(fire: Fire, seconds: float, seed: int) -> dict:
    """Where every spark of a fire is, how large and how strong, and the cell it is on."""
    own, long, bearing, spread = np.random.default_rng(seed).random((4, SPARKS))
    age = (seconds / np.where(long < 0.5, 2, 1) + own) % 1
    reach, sway = (10 + 26 * spread) * (0.4 + age), 9 * np.sin(tau * (1.5 * age + own)) * age
    place = np.stack([fire.x + np.cos(tau * bearing) * reach + sway, RIM - 6 + CLIMB * age,
                      np.sin(tau * bearing) * reach], -1)
    alpha = smoothstep(0, 0.08, age) * (1 - age) ** 1.6
    return {"position": place, "rotation": facing(place, "square"), "scale": 1 - 0.6 * age,
            "color": np.outer(alpha, (0, 0, 0, 1)), "cell": own * fire.sheet.cells + seconds * fire.sheet.rate}


def shine(sheet: Sheet) -> np.ndarray:
    """How much light each cell gives, one being the mean of them, from its pixels."""
    bright = io.to_array(sheet.picture)[..., :3] @ (0.2126, 0.7152, 0.0722)
    each = bright.reshape(sheet.rows, -1, sheet.columns, bright.shape[1] // sheet.columns).mean((1, 3)).ravel()
    return each / each.mean()


BOWL = [(0, 52), (34, 54), (58, 70), (70, 90), (74, 92), (66, 93), (56, 76), (32, 62), (0, 60)]
COALS = [(0, 84), (62, 84), (58, 92), (42, 100), (20, 104), (0, 105)]


def burning(fire: Fire, seed: int, seconds, iron, hot):
    """A bowl on three legs, its coals, the card that plays, the sparks and the lamp over it."""
    at = computed(lambda: seconds() * fire.sheet.rate + fire.start)
    light = shine(fire.sheet)

    def strength():
        place = at() if fire.blend else at() // 1
        return lumens(LAMP_LIGHT * np.interp(place, np.arange(len(light)), light, period=len(light)), 220)

    card = BODIES[fire.body](computed(lambda: giving(play(fire.sheet, at(), fire.blend), GLOW["flame"])))
    card.position, card.scale = (fire.x, RIM + 88, 0), (*CARD, CARD[0])
    card.rotation, card.cast_shadow = tuple(facing(np.array([fire.x, RIM + 88, 0]))), False
    return [
        group(lathe(BOWL, material=iron), lathe(COALS, material=hot),
              [cuboid(7, RIM - 34, 7, position=(34 * cos(turn), (RIM - 34) / 2, 34 * sin(turn)), material=iron)
               for turn in (0.5, 0.5 + tau / 3, 0.5 + 2 * tau / 3)], position=(fire.x, 0, 0)),
        card, each_its_own(fire.sheet, SPARK, GLOW["spark"], "#ffc785", computed(lambda: rising(fire, seconds(), seed))),
        point_light((fire.x, RIM + 70, 0), color=LAMP, intensity=computed(strength), radius=6, shadows=True),
    ]


def streamed(seconds: float):
    return play(FLOWING, seconds * FLOWING.rate) if isinstance(FLOWING, Sheet) else channel(FLOWING, HOT)


def fires(seconds):
    iron = material("#7c766f", metallic=1, roughness=0.42)
    hot = material("#1d1714", roughness=0.9, emissive="#ff6a24", emissive_strength=GLOW["coals"], emissive_texture=computed(
        lambda: worn(flow(streamed(seconds()), WAY, STRENGTH, seconds() * SPEED))))
    space = scene([burning(fire, seed, seconds, iron, hot) for seed, fire in enumerate(FIRES)],
                  plane(1600, 1600, rotation=(-pi / 2, 0, 0), material=material("#6f6863", roughness=0.85)),
                  camera(EYE, TARGET, fov="40deg"),
                  ambient_intensity=0.25, ambient_color="#5a6180", ambient_ground_color="#40302a",
                  exposure=EXPOSURE, tonemap=TONE, bloom=BLOOM, samples=4, background="#030304", height=STAGE[1])

    def says(fire: Fire):
        at = (seconds() * fire.sheet.rate + fire.start) % fire.sheet.cells
        return mixed(at, fire.sheet.cells) if fire.blend else f"cell {int(at)}"

    names = [box(text("Blended" if fire.blend else "Stepped", font_weight=700, font_size=15),
                 text(computed(lambda fire=fire: says(fire)), font_size=12.5, font_variant_numeric="tabular-nums"),
                 position="absolute", top=STAGE[1] - 52, left=0, width=260, align_items="center", gap=2,
                 color=kit.DARK.foreground) for fire in FIRES]

    @use_frame
    def follow(_):
        for name, fire in zip(names, FIRES):
            name.translate_x = space.project((fire.x, 0, 0)).x - space.bounds.x - 130

    return box(space, names, position="relative", height=STAGE[1])


def mixed(at: float, count: int) -> str:
    part = round(100 * (at % 1))
    return f"cells {int(at)} and {int(at + 1) % count}, {100 - part} to {part}"


def sheet_of(sheet: Sheet, seconds):
    """A sheet as it was cut, with the cells the fires are on ringed, and beneath it how much light each cell gives."""
    light, tall, foot = shine(sheet), STAGE[1] - 78, STAGE[1] - 30

    def draw(pen: Graphics):
        across, down, bar = pen.width / sheet.columns, tall / sheet.rows, pen.width / sheet.cells
        pen.image(sheet.picture, 0, 0, pen.width, tall)
        inks = [kit.PALETTE.ash] * sheet.cells
        for fire in (fire for fire in FIRES if fire.sheet is sheet):
            at = (seconds() * sheet.rate + fire.start) % sheet.cells
            part = at % 1 if fire.blend else 0
            pen.no_fill()
            pen.stroke(kit.DARK.warm if fire.blend else kit.DARK.foreground)
            for cell, share in ((int(at), 1 - part), (int(at + 1) % sheet.cells, part)):
                if share:
                    inks[cell] = kit.PALETTE.warm if fire.blend else kit.PALETTE.figure
                    pen.stroke_width(0.5 + 2.5 * share)
                    pen.rect(cell % sheet.columns * across + 1.5, cell // sheet.columns * down + 1.5, across - 3, down - 3)
        pen.no_stroke()
        for cell, (much, ink) in enumerate(zip(light, inks)):
            pen.fill(ink)
            pen.rect(cell * bar, foot - 40 * much / light.max(), bar - 1.5, 40 * much / light.max())

    width, height = sheet.picture.width // sheet.columns, sheet.picture.height // sheet.rows
    return box(canvas(draw, position="absolute", inset=0),
               text(f"{sheet.cells} cells of {width} by {height} pixels, {sheet.rate} a second. The bars are the light of "
                    f"each: the brightest gives {light.max() / light.min():.2f} times the dimmest.",
                    classes="caption", margin_top=foot + 4),
               position="relative", height=STAGE[1])


# What chooses the cell.

SECONDS = 5                                     # what the line under each of them spans, a round of COUNT


class Choice(NamedTuple):
    name: str
    at: Callable[[float], float]
    said: str
    blend: bool = True


CHOSEN = [
    Choice("The clock, stepped", lambda seconds: seconds * 2, "It stands on a cell, and jumps.", blend=False),
    Choice("The clock, blended", lambda seconds: seconds * 2, "Half way between two it is half of each."),
    Choice("Started elsewhere", lambda seconds: seconds * 2 + 4, "Two of one sheet are not seen to be one."),
    Choice("One number", lambda seconds: 7, "A sheet is a set of pictures as well.", blend=False),
    Choice("Once, and held", lambda seconds: min(seconds % SECONDS / 3, 1) * 9, "A share of the whole, which ends at 1."),
]


def specimen(name: str, shown, under: Callable, code: str, said: str):
    """What was made, with what is to be read of it beneath, over its call."""
    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(kit.PALETTE.rule)
        pen.lines([(0, 0, pen.width, 0), (0, pen.height, pen.width, pen.height)])
        pen.stroke(kit.PALETTE.figure)
        under(pen)

    return box(text(name, classes="label"), shown, canvas(draw, height=30, margin_bottom=2), text(code, classes="code"),
               text(said, classes="caption"), classes="figure")


def runs(pen: Graphics, choice: Choice, seconds: float, dot: float = 3.5):
    """The cell that is chosen over a round of COUNT, and where the clock is."""
    def place(at):
        return pen.height * (1 - (at if choice.blend else at // 1) % COUNT.cells / COUNT.cells)

    now, times = seconds % SECONDS, np.linspace(0, SECONDS, 401)
    pen.polygon([(time * pen.width / SECONDS, place(choice.at(time))) for time in times], closed=False)
    with pen.state():
        pen.no_stroke()
        pen.fill(kit.PALETTE.warm)
        pen.circle(now * pen.width / SECONDS, place(choice.at(now)), dot)


def chosen(choice: Choice, seconds):
    def draw(pen: Graphics):
        pen.image(play(COUNT, choice.at(seconds()), choice.blend), 0, 0, pen.width, pen.height)

    return specimen(
        choice.name, canvas(draw, height=210), lambda pen: runs(pen, choice, seconds()),
        f"play(COUNT, {kit.source(choice.at)}{'' if choice.blend else ', blend=False'})", choice.said)


def crowd(seconds):
    """Nine copies of one card, each a cell further on than the one before it."""
    place = np.array([(index % 3 - 1, 1 - index // 3, 0) for index in range(9)], float)
    each = [Choice("", lambda time, index=index: time * COUNT.rate + index, "", blend=False) for index in range(9)]

    def copies():
        return {"position": place, "rotation": 0 * place, "scale": np.ones(9), "color": np.tile((0, 0, 0, 1), (9, 1)),
                "cell": np.array([choice.at(seconds()) for choice in each])}

    return specimen(
        "A number for each copy",
        scene(each_its_own(COUNT, 0.96, 1, "white", computed(copies)), camera((0, 0, 9), orthographic=3), exposure=3140,
              tonemap="none", height=210, background="black"),
        lambda pen: [runs(pen, choice, seconds(), dot=1.8) for choice in each],
        "each_its_own(COUNT, …, copies)", "Many of one card, each on a cell of its own, as every spark is.")


# A sheet in every channel of every body.

CLAY, STEEL = "#b9b3a8", "#b8bcc2"
SHOWN = {"FLAME": FLAME, "COUNT": COUNT, "RIPPLE": RIPPLE}
CHANNELS = {
    "Light": lambda drawing: material("#000", emissive="white", emissive_texture=drawing, emissive_strength=0.008),
    "Colour": lambda drawing: material(color_texture=drawing, roughness=0.6),
    "Roughness": lambda drawing: material(STEEL, metallic=1, roughness_texture=drawing),
    "Relief": lambda drawing: material(CLAY, roughness=0.45, relief=drawing, relief_depth=14, relief_shoulder=6),
}
# A box is turned until its back is in front, the one side of the four that shows a drawing upright.
BODIES = {
    "card": lambda worn: plane(1, 1, material=worn),
    "panel": lambda worn: curved_plane(1.35, 1, "150deg", material=worn),
    "ball": lambda worn: lathe([(0.52 * sin(turn), -0.52 * cos(turn)) for turn in np.linspace(0, pi, 33)], material=worn),
    "box": lambda worn: cuboid(0.74, 0.74, 0.74, rotation=(-0.42, 2.55, 0), material=worn),
    "bowl": lambda worn: lathe([(0, -0.3), (0.26, -0.26), (0.44, -0.08), (0.52, 0.24), (0.48, 0.24), (0.4, -0.05),
                                (0.24, -0.21), (0, -0.25)], rotation=(0.6, 0, 0), material=worn),
}
WEARERS = "card", "panel", "ball", "box"
TALL, HEAD = 112, 184                          # a row of the table, and the room for what a row is
ACROSS = (1360 - HEAD) / len(WEARERS) / len(SHOWN) / TALL


def table(seconds):
    """Every sheet that is shown, in every channel of every body."""
    bodies, across, down = [], len(SHOWN) * len(WEARERS), len(CHANNELS)
    for line, wears in enumerate(CHANNELS.values()):
        for block, sheet in enumerate(SHOWN.values()):
            surface = wears(computed(lambda sheet=sheet: worn(play(sheet, seconds() * sheet.rate))))
            for place, body in enumerate(WEARERS, block * len(WEARERS)):
                made = BODIES[body](surface)
                made.position = (place - (across - 1) / 2) * ACROSS, (down - 1) / 2 - line, 0
                made.scale = 0.8 * min(1, ACROSS)
                bodies.append(made)
    room = Graphics(512, 256)
    room.clear("#1b1c20")
    room.no_stroke()
    room.fill("white")
    room.rect(300, 40, 60, 110)
    room.rect(120, 20, 40, 150)
    space = scene(bodies, directional_light((-0.7, -0.6, -0.9), intensity=3.2), camera((0, 0, 30), orthographic=down),
                  environment=environment(room, intensity=1.5), exposure=1000, tonemap="aces", height=down * TALL)
    heads = [text(name, classes="caption", flex=1, text_align="center") for _ in SHOWN for name in WEARERS]
    names = [text([span(name, font_weight=700, color=kit.PALETTE.foreground),
                   f"  {sheet.columns} by {sheet.rows} cells, {sheet.rate} a second"], classes="caption", flex=1)
             for name, sheet in SHOWN.items()]
    rows = [box(text(name, classes="label"), text(kit.source(wears), classes="code", font_size=9), height=TALL, gap=4,
                border_top=(1, "solid", kit.PALETTE.rule), padding_top=8) for name, wears in CHANNELS.items()]
    return box(row(names, padding_left=HEAD), row(heads, padding_left=HEAD, margin_top=6, margin_bottom=8),
               row(box(rows, width=HEAD - 14, margin_right=14), box(space, flex=1)))


# The mask and its flow.


def ways(pen: Graphics, taken, side: float):
    """How far a map sends a place in one turn, read from its own pixels."""
    pixels = io.to_array(taken)[..., :2] / 255 * 2 - 1
    pen.stroke(kit.DARK.warm)
    for down in range(4, 64, 9):
        for across in range(4, 64, 9):
            x, y = (across + 0.5) * side / 64, (down + 0.5) * side / 64
            right, low = pixels[down, across] * 0.18 * side
            pen.line(x, y, x + right, y + low)
            pen.circle(x, y, 1)


def levels(names: str):
    """The greys along the middle of the mask, each a line."""
    def draw(pen: Graphics, _):
        for name in names:
            kept = io.to_array(MASK)[128, :, "rgb".index(name)] / 255
            pen.stroke({"r": "#d1493c", "g": "#3f8f5c", "b": "#2f6fc4"}[name] if len(names) > 1 else kit.PALETTE.figure)
            pen.polygon(np.stack([np.linspace(0, pen.width, len(kept)), pen.height * (1 - kept)], -1), closed=False)
    return draw


def shares(pen: Graphics, seconds: float):
    """How much is shown of each of the two copies over two turns, and where the clock is."""
    turns = np.linspace(0, 2, 201)
    for late, ink in ((0.5, kit.PALETTE.ash), (0, kit.PALETTE.figure)):
        pen.stroke(ink)
        pen.polygon(np.stack([turns * pen.width / 2, pen.height * np.abs(1 - 2 * ((turns + late) % 1))], -1), closed=False)
    pen.stroke(kit.PALETTE.warm)
    now = seconds * 0.5 % 2 * pen.width / 2
    pen.line(now, 0, now, pen.height)


def swatch(seconds, name: str, call: Callable, said: str, under: Callable, taken=None):
    """A drawing that follows the clock, with the map that carries it drawn over it."""
    def draw(pen: Graphics):
        pen.image(call(seconds()), 0, 0, pen.width, pen.height)
        if taken is not None:
            with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
                ways(pen, taken, pen.width)

    return specimen(name, canvas(draw, height=153), lambda pen: under(pen, seconds()), kit.source(call), said)


def carried(seconds):
    return kit.comparison(swatch(seconds, *each) for each in (
        ("A mask", lambda _: MASK, "Three greys with nothing to do with one another, and all three along its middle.",
         levels("rgb")),
        ("Its red", lambda _: channel(MASK, "r"), "A soft disc.", levels("r")),
        ("Its green", lambda _: channel(MASK, "g"), "A grain that repeats.", levels("g")),
        ("Its blue", lambda _: channel(MASK, "b"), "A ring.", levels("b")),
        ("Round", lambda seconds: flow(channel(MASK, "g"), SWIRL, 0.18, seconds * 0.5),
         "A red line is as far as a place goes in a turn.", shares, SWIRL),
        ("Across", lambda seconds: flow(channel(MASK, "g"), DRIFT, 0.18, seconds * 0.5),
         "Another map: one word.", shares, DRIFT),
        ("Outward", lambda seconds: flow(channel(MASK, "g"), SPREAD, 0.18, seconds * 0.5),
         "Two copies by turns, neither seen as it starts again.", shares, SPREAD),
        ("A cell, carried", lambda seconds: flow(play(COUNT, 8), SWIRL, 0.18, seconds * 0.5),
         "Here the two are seen for what they are.", shares),
    ))


def whole(*named: Callable, then: str = ""):
    """Functions as they are written, their names marked."""
    return box([kit.listing(kit.source(each), marked=(each.__name__,), font_size=10.5) for each in named],
               then and kit.listing(then.strip(), font_size=10.5), gap=14)


@sketch(size=(1440, 2440), pixel_ratio=2, capture_at=0.6)
def python_flipbook_fire():
    seconds = use_time()
    return kit.stage(
        kit.columns(
            kit.section("Two fires from one sheet", fires(seconds), index=1,
                        note="Each lamp is as strong as the cell that plays. The coals are heated by one grey of a mask."),
            kit.section("The sheet", sheet_of(FIRES[0].sheet, seconds)),
            spans=(8, 4)),
        kit.section("What chooses the cell",
                    kit.comparison([chosen(choice, seconds) for choice in CHOSEN], crowd(seconds)), index=2,
                    note="COUNT says of every cell which it is. The line is the cell over five seconds."),
        kit.section("What it drives, and on what", table(seconds), index=3,
                    note="Each sheet is played once, and every body in every channel wears it."),
        kit.section("One grey of three, and the way it goes", carried(seconds), index=4,
                    note="Beneath: how light the mask is along its middle, or how much is seen of each of the two copies "
                         "that are carried."),
        kit.section("The operators, whole", kit.columns(whole(play, channel), whole(flow, then=STREAM)), index=5),
        title="Flipbook, channel, flow", stylesheet=[kit.STYLESHEET, rule(".code", font_size=10)],
        subtitle="A sheet of cells, a mask and a map are pictures that hold numbers. Each operator takes a drawing and "
                 "answers one, so any goes into any channel of any body.",
        footer="Not shown: two cells carried along their motion while they are mixed, which wants a second sheet; and "
               "light that adds to what is behind it and covers none of it.",
    )
