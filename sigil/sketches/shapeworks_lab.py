"""Any outline, worked by any rule, given any body, wearing any surface: four words make a thing, and none is told of the others.

An outline is a path. A rule answers another path. A body is what a craft makes of a path: plate cut and bevelled, limbs filed to a
ridge, a cell for enamel, a medal, a moulding, a turning, tiles on a dome. A surface is what was done to it afterwards. ``made``
looks the four words up and calls one after another, and every thing on the sheet comes of it, so any word changes by itself.

What makes that true of worn gold as it is of plain steel is what a body hands on: how many millimetres its sheet of texture is, and
where on that sheet it has edges and hollows. A surface asks for those two and for nothing else.

EDIT THESE FIRST: each is one word, and all else follows.
  BENCH       what lies on the bench: four words each, and where. Write "twirled" for "as it is", or "raised" for "struck".
  OUTLINES, RULES, BODIES, SURFACES
              the words there are. A line more in one is a row or a column more in each table that has it.
  TURNS       what the large piece is by turns, each one word from the last. EVERY is the seconds of each.
  LAMPS, OVER_BENCH, DUSK
              the panels of light there are over the tables, over the bench, and over it at dusk. Each is also what metal mirrors.
  SWING, LOOP how far the light goes round to each side, and the seconds of a round.
  shapeworks_lab/bodies.py: FADES, how far from an edge a surface still feels it.
  shapeworks_lab/surfaces.py: LEAF, CLAY, BLUE, and how much of each layer there is, in the last word of each Layer.
"""

from collections.abc import Callable
from functools import lru_cache
from math import atan, cos, pi, radians, sin, tan, tau
from typing import NamedTuple

import numpy as np

from shapeworks_lab import bodies, surfaces
from shapeworks_lab.bodies import Piece, carried, celled, faceted, fitted, inward, laid, raised, reach, sized, struck, sunk, swept, turned
from shapeworks_lab.surfaces import BLUE, RED, SURFACES, bronze, enamel, engraved, founders, gilders, gilding, glass, layered
from sigil import Frame, Graphics, Path, curves, io, kit, motion, paths, shapes, sketch, solids, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas, column, row, rule, text
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.text import layout
from sigil.surface import normal
from sigil.world import camera, cuboid, group, material, model, plane, texture

SWING, LOOP, EVERY = 14, 18, 2.4


# The four words.

def letter(character: str, font: str, weight: int) -> Path:
    outline = layout(character, font_family=f"{font}, Georgia, serif", font_size=185, font_weight=weight).outline()
    x, y, wide, high = outline.bounds()
    return outline.transformed((1, 0, 0, 1, -x - wide / 2, -y - high / 2))


def quatrefoil() -> Path:
    discs = [shapes.circle(radius=33, x=40 * cos(turn), y=40 * sin(turn)) for turn in (0, pi / 2, pi, 3 * pi / 2)]
    return paths.subtract(paths.union(*discs), shapes.star(4, inner_radius=0.42, radius=36))


OUTLINES = {                                                # each about (0, 0), some 74 mm out from it
    "star": shapes.star(8, inner_radius=0.6, radius=74),
    "&": letter("&", "Baskerville", 600),
    "quatrefoil": quatrefoil(),
    "moulding": Path.from_svg("M-74 54 L-74 22 L-62 22 L-62 14 C-40 14 -40 -10 -18 -10 L-18 -16 C-18 -34 8 -34 8 -16 L8 -10 L14 -10 "
                              "C16 -28 26 -38 40 -38 L40 -44 C40 -60 64 -60 64 -44 L64 -36 L74 -36 L74 54 Z"),
    "thin &": letter("&", "Didot", 400),
    "rosette": paths.subtract(shapes.star(18, inner_radius=0.84, radius=74), shapes.circle(radius=20)),
}


# A rule of place says where each point of an outline goes. It is handed all their x and all their y at once.

def bloat(x, y, by=0.4):
    times = np.maximum(np.hypot(x, y) / 74, 0.02) ** -by
    return x * times, y * times


def twirl(x, y, by=0.9):
    turn = by * (1 - np.hypot(x, y) / 74)
    return x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn)


def bend(x, y, by=0.5):
    """About a point that lies ``74 / by`` under the middle, which has to be farther than the outline comes."""
    turn, out = x * by / 74, 74 / by - y
    return out * np.sin(turn), 74 / by - out * np.cos(turn) + 2


def shake(x, y, by=3):
    return tuple(along + motion.noise((x, y), -by, by, frequency=1 / 14, seed=seed) for along, seed in ((x, 1), (y, 2)))


RULES = {
    "as it is": lambda outline: outline,
    "bloated": lambda outline: outline.transformed(bloat),
    "twirled": lambda outline: outline.transformed(twirl),
    "bent": lambda outline: outline.transformed(bend),
    "roughened": lambda outline: outline.transformed(shake),
    "grown": lambda outline: paths.offset(outline, 4),
}
BODIES = {"struck": struck, "faceted": faceted, "celled": celled, "raised": raised, "swept": swept, "turned": turned, "laid": laid}


@lru_cache(maxsize=None)
def piece(outline: str, rule: str, body: str, times: float = 1, **how) -> Piece:
    return (BODIES | {"sunk": sunk, "squared": squared})[body](sized(RULES[rule](OUTLINES[outline]), times), **how)


def made(outline: str, rule: str, body: str, surface: str, *, fine: float = 1, **how):
    """A thing out of four words."""
    shaped = piece(outline, rule, body, **how)
    return shaped.wearing(SURFACES[surface](shaped, fine=fine))


def squared(outline: Path, wide: float = 110, high: float = 84, thick: float = 62) -> Piece:
    """Carried round four corners, and mitred at each: at a tension of 1 a curve is straight from point to point."""
    return carried(curves.curve([(-wide, -high, 0), (wide, -high, 0), (wide, high, 0), (-wide, high, 0)], closed=True, tension=1,
                                up=(0, 0, 1)), outline, thick, segments=1)


# The light. Each panel is said once and is a lamp and what metal mirrors. A flat face mirrors one place alone, and is black where that
# is dark, so there is a wide dim one where the flat faces of a table look, and bevels, which look everywhere, find the brighter ones.

LAMPS = {
    "Key": LightPanel("-52deg", "30deg", 6, 2, 3.4, "#fff3e2", 2700, shadows=True),
    "Strip": LightPanel("66deg", "8deg", 6, 0.5, 5, "#e6efff", 900),
    "Rim": LightPanel("-128deg", "32deg", 6, 0.6, 4, "#ffffff", 700),
    "Over": LightPanel("10deg", "80deg", 6, 5, 3, "#f6f8ff", 300),
}
OVER_BENCH = {
    "Key": LightPanel("-62deg", "34deg", 5, 1.5, 3.4, "#ffeed8", 3000, shadows=True),
    "Strip": LightPanel("64deg", "14deg", 5, 0.4, 5, "#e2ecff", 1000),
    "Rim": LightPanel("-140deg", "20deg", 6, 0.6, 4, "#ffffff", 800),
    "Over": LightPanel("174deg", "46deg", 5, 6, 1.6, "#f4f6ff", 380),
    "Front": LightPanel("14deg", "26deg", 6, 5, 1.4, "#fff2e0", 420),
}
DUSK = {"Window": LightPanel("-80deg", "24deg", 4.4, 3, 3, "#bcd2ff", 2600, shadows=True),
        "Lamp": LightPanel("58deg", "30deg", 4, 1, 1, "#ff9a4d", 1500)}

TILT = 0.6                                                  # how far a table leans back from the eye, in radians
FLAT = cos(TILT)                                            # and so how much of its depth is seen


def table(*things, wide: float, tall: float, across: float, turn=0, ground=kit.PALETTE.cell, lean=TILT, lens=4, **said):
    """Things that lie on one ground and are seen from over its near edge: ``across`` millimetres of it in ``wide`` units of the page,
    through a lens that takes in ``lens`` degrees from side to side."""
    away = across / 2 / tan(radians(lens / 2))
    ground = plane(20 * across, 20 * across, material=material(ground, roughness=1, specular=0))
    eye = camera((0, 0, away), fov=2 * atan(tan(radians(lens / 2)) * tall / wide))
    return kit.studio(group(*things, ground, rotation=(-lean, 0, 0)), eye, panels=LAMPS, reach=across / 2.2, turn=turn, height=tall, **said)


def in_cells(things, columns: int, rows: int, pitch: float, deep: float):
    """Each in its place, row after row. ``pitch`` and ``deep`` are what a cell is of the picture, in millimetres."""
    for at, thing in enumerate(things):
        yield group(thing, position=((at % columns - (columns - 1) / 2) * pitch, ((rows - 1) / 2 - at // columns) * deep / FLAT, 0))


# The bench. Millimetres: across, away from you, and up.

STEP, BACK = 46, 168                                        # how high the step is, and how far away it begins
LEAN = radians(62)                                          # how steeply a thing stands that leans on it


class Stand(NamedTuple):
    name: str                                               # none for what is set on the thing before it
    words: tuple[str, str, str, str]
    place: tuple[float, float, float]
    turn: float = 0
    how: dict = {}
    leans: float = 0                                        # how high what leans on the step is; its place is then of its foot
    behind: Path | None = None                              # the outline of the velvet at its back


BENCH = [
    Stand("Square frame", ("moulding", "as it is", "squared", "gilding"), (-388, 128, 0), 0, {"wide": 110, "high": 84, "thick": 62},
          230, shapes.xywh(-90, -64, 180, 128)),
    Stand("", ("thin &", "as it is", "struck", "silver"), (-388, 128, 0), 0, {"times": 0.62, "depth": 12}, 230),
    Stand("Oval frame", ("moulding", "as it is", "swept", "gilding"), (-62, 128, 0), 0, {"wide": 92, "high": 116, "thick": 54}, 286,
          shapes.circle(radius=80).transformed((1, 0, 0, 1.28, 0, 0))),
    Stand("", ("quatrefoil", "twirled", "faceted", "silver"), (-62, 128, 0), 0, {"times": 0.72}, 286),
    Stand("Domed lid", ("star", "as it is", "laid", "enamel"), (212, 278, STEP + 8), 0, {"radius": 86}),
    Stand("", ("moulding", "as it is", "swept", "silver"), (212, 278, STEP), 0, {"wide": 92, "high": 92, "thick": 26}),
    Stand("Medal", ("star", "twirled", "raised", "bronze"), (440, 128, 0), 0, {"coin": 92}, 184),
    Stand("Salver", ("moulding", "as it is", "turned", "silver"), (-408, -158, 0), 0, {"across": 112, "deep": 34}),
    Stand("Star of an order", ("star", "as it is", "faceted", "engraved"), (-74, -160, 0), 0.2, {"times": 1.9, "slope": 0.17}),
    Stand("", ("quatrefoil", "as it is", "celled", "enamel"), (-74, -160, 20), 0.2, {"times": 1.2}),
    Stand("", ("&", "as it is", "raised", "gilding"), (-74, -160, 27), 0, {"high": 5, "coin": 33}),
    Stand("Its die", ("star", "twirled", "sunk", "steel"), (206, -146, 0), 0, {"coin": 92}),
    Stand("Escutcheon", ("quatrefoil", "as it is", "faceted", "lacquer"), (446, -170, 0), 0.3, {"times": 1.2, "slope": 0.4}),
]


def bench(stands=BENCH, *, height: float, panels=OVER_BENCH, turn=0, fine: float = 1, **said):
    """The bench with everything on it, and each thing by the name it has there."""
    things, velveteen = {}, material("#241a2e", roughness=1, sheen_color="#5a4a78")
    for at, stand in enumerate(stands):
        x, y, z = stand.place
        if stand.leans:
            y, z = y + stand.leans / 2 * cos(LEAN), z + stand.leans / 2 * sin(LEAN)
        velvet = [model(solids.extrude(stand.behind, 3), material=velveteen)] if stand.behind else []
        things[stand.name or at] = group(made(*stand.words, fine=fine, **stand.how), *velvet, position=(x, y, z),
                                         rotation=(LEAN if stand.leans else 0, 0, stand.turn))
    hide = texture(normal(surfaces.clouds(0.3, 3, 5), depth=1.2), 1500, 700)
    mat = model(solids.extrude(shapes.xywh(-750, -140, 1500, 700, corner_radius=14), 6, bevel_size=2), position=(0, 0, -3),
                material=material("#4a443d", roughness=0.8, normal_texture=hide))
    step = cuboid(1800, 400, STEP + 30, radius=3, position=(0, BACK + 200, (STEP - 30) / 2), material=material("#8b837a", roughness=0.7))
    ground = plane(6000, 6000, position=(0, 0, -6), material=material("#8b837a", roughness=0.9))
    space = kit.studio(group(*things.values(), mat, step, ground, rotation=(-pi / 2, 0, 0)),
                       camera((0, 1500, 2050), (0, 42, -30), fov="13.9deg"), panels=panels, reach=420, turn=turn, ground="#8b837a",
                       height=height, **said)
    return space, things


def shown_bench(turn):
    space, things = bench(height=740, turn=turn, fine=1.5, position="absolute", inset=0)
    lines = {}
    for stand in BENCH:
        if stand.name:
            lines[stand.name] = held = []
        held.append(" . ".join(stand.words))
    names = [(column(text(name, classes="name"), *(text(words, classes="words") for words in each), classes="tagged"), things[name])
             for name, each in lines.items()]

    @use_frame
    def follow(frame: Frame):
        for name, thing in names:
            around = thing.bounds
            x, y = space.to_local(*space.project((around.center[0], around.min[1], around.max[2]))[:2])
            name.translate_x, name.translate_y = x - 110, y + 5
    return box(space, *(name for name, *_ in names), position="relative", height=740, flex_shrink=0, overflow="hidden")


# One word at a time.

TURNS = [
    ("quatrefoil", "as it is", "celled", "enamel"), ("star", "as it is", "celled", "enamel"), ("star", "as it is", "faceted", "enamel"),
    ("star", "as it is", "faceted", "gilding"), ("star", "twirled", "faceted", "gilding"), ("star", "twirled", "faceted", "steel"),
    ("star", "twirled", "raised", "steel"), ("&", "twirled", "raised", "steel"), ("&", "roughened", "raised", "steel"),
    ("&", "roughened", "raised", "bronze"), ("&", "as it is", "raised", "bronze"), ("&", "as it is", "swept", "bronze"),
    ("&", "as it is", "turned", "bronze"), ("&", "as it is", "turned", "enamel"), ("&", "as it is", "celled", "enamel"),
]


def changed(at: int) -> int:
    """Which of its four words a turn has that the one before it had not."""
    return next(place for place, (word, before) in enumerate(zip(TURNS[at], TURNS[at - 1])) if word != before)


def sharp(outline: Path) -> list[paths.Corner]:
    """Where an outline turns at one point. A curve between two straight lines is counted as a corner too, however little it turns, and
    is left out here."""
    return [corner for corner in paths.corners(outline) if corner.length == 0]


def figures(outline: str, rule: str, body: str) -> dict[str, str]:
    worked, shaped = RULES[rule](OUTLINES[outline]), piece(outline, rule, body)
    return {"corners": f"{len(sharp(worked))}", "round the outline": f"{worked.length():.0f} mm",
            "inside it": f"{abs(worked.area()) / 100:.1f} cm²", "its sheet": f"{shaped.sheet[0]:.0f} × {shaped.sheet[1]:.0f} mm"}


def one_at_a_time(time, turn):
    at = computed(lambda: int(time() / EVERY) % len(TURNS))
    things = [group(made(*words, fine=2)) for words in TURNS]
    measured = [figures(*words[:3]) for words in TURNS]
    places = "outline", "rule", "body", "surface"

    def line(place: int):
        here = computed(lambda: changed(at()) == place)
        return row(text(places[place], classes="caption", width=74), text(computed(lambda: TURNS[at()][place]), classes="word",
                   color=computed(lambda: kit.PALETTE.warm if here() else kit.PALETTE.foreground)), align_items="baseline")
    strip = table(*in_cells([group(made(*words)) for words in TURNS], len(TURNS), 1, 184, 1), wide=1360, tall=86, across=184 * len(TURNS))
    return kit.section(
        "One word at a time",
        kit.columns(
            table(group(computed(lambda: things[at()])), wide=893, tall=410, across=350, turn=turn),
            column(*map(line, range(4)),
                   text(computed(lambda: f"made({', '.join(map(repr, TURNS[at()]))})".replace("'", '"')), classes="code"),
                   kit.numeral(f"{len(OUTLINES) * len(RULES) * len(BODIES) * len(SURFACES)}", font_size=64, margin_top=20, margin_bottom=20,
                               caption=f"things, of {len(OUTLINES) + len(RULES) + len(BODIES) + len(SURFACES)} words"),
                   kit.output({name: computed(lambda name=name: measured[at()][name]) for name in measured[0]}), gap=5),
            spans=(8, 4)),
        column(strip, row(*(column(*(text(word, classes="tiny", color=kit.PALETTE.warm if place == changed(each) else kit.PALETTE.ash,
                                          font_weight=700 if place == changed(each) else 400) for place, word in enumerate(words)),
                                   flex="1 1 0", align_items="center") for each, words in enumerate(TURNS))), gap=6),
        note="The other three hold. Under it is the whole round, each a word from the one at its left.",
        code='made("star", "twirled", …)')


# The tables. A row or a column of each is one entry of a dict.

ASIDE = 152                                                 # how wide the names at the left of a table are
CRAFT = {
    "struck": "Cut from plate, its edge turned over.", "faceted": "Filed to a ridge between two sides.",
    "celled": "A wall round a sunken floor.", "raised": "Struck up from a round blank.",
    "swept": "The section of a moulding, round an oval.", "turned": "The same section, on a lathe.",
    "laid": "Small, as tiles on a dark dome.",
}
WORK = {
    "silver": "Black where no cloth reaches.", "engraved": f"{surfaces.APART} mm from cut to cut.",
    "enamel": "Glass over the same cuts, and gilt where it is bare.",
    "gilding": "Clay where hands rub.", "bronze": "Bright there, green in hollows.",
    "steel": "Drawn with a flame at its edges: blue, purple, brown, straw, and grey.",
    "lacquer": "Black over red.",
}


def flat(outline: Path, under: Path | None = None, high: float = 62):
    """An outline in ink, over what it was before in grey."""
    def show(pen: Graphics):
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(pen.height / 158)
        pen.no_stroke()
        for path, paint in ((under, "#bfbab0"), (outline, kit.PALETTE.figure)):
            if path is not None:
                pen.fill(paint)
                pen.path(path)
    return canvas(show, height=high)


def crossing(heads, rows, things, readings=None, *, high: float, reds=()):
    """Things in rows and columns on one ground, under their columns' heads and beside their rows' names, a reading in each cell."""
    wide, count = 1360 - ASIDE, len(heads)
    pitch, lift = (228, 11) if readings else (196, 4)       # a thing with a reading leaves a clear strip under it
    scale = wide / count / pitch
    lifted = [group(thing, position=(0, lift / FLAT, 0)) for thing in things]
    ground = table(*in_cells(lifted, count, len(rows), pitch, high / scale), wide=wide, tall=high * len(rows), across=pitch * count,
                   position="absolute", inset=0)
    said = [text(reading, position="absolute", left=wide / count * (at % count), top=high * (at // count + 1) - 19, classes="tiny",
                 width=wide / count, text_align="center",
                 **{"color": kit.PALETTE.warm, "font_weight": 700} if at in reds else {}) for at, reading in enumerate(readings or ())]
    return column(
        row(box(width=ASIDE, flex_shrink=0), *(column(*head, width=wide / count, align_items="stretch", gap=4) for head in heads)),
        row(column(*(column(text(name, classes="label"), text(remark, classes="caption"), height=high, justify_content="center", gap=3,
                            padding_right=16) for name, remark in rows), width=ASIDE, flex_shrink=0),
            box(ground, *said, position="relative", width=wide, height=high * len(rows))), gap=8)


def head(name: str, *above):
    return [*above, text(name, classes="label", text_align="center")]


def reading(outline: str, body: str) -> str:
    drawn, shaped = OUTLINES[outline], piece(outline, "as it is", body)
    match body:
        case "struck":
            return f"bevel {fitted(drawn):.1f}"
        case "faceted" | "raised":
            return f"rises {max(place[2] for place in shaped.mesh.measures[0]) - (9 if body == 'faceted' else 7):.1f}"
        case "celled":
            return f"floor {abs(paths.offset(drawn, -3.2).area()) / 100:.0f} cm²"
        case "swept" | "turned":
            shut = shut_in(outline, body)
            return f"{shut} hole{'s' * (shut > 1)} shut in" if shut else f"{shaped.sheet[1]:.0f} round"
        case _:
            return ""


def shut_in(outline: str, body: str) -> int:
    """How many holes of a section nobody sees once it is carried round."""
    return len(OUTLINES[outline].subpaths()) - 1 if body in ("swept", "turned") else 0


def outlines_by_bodies():
    pairs = [(outline, body) for body in BODIES for outline in OUTLINES]
    return kit.section(
        "Any outline in any body",
        crossing([head(name, flat(outline)) for name, outline in OUTLINES.items()], [(name, CRAFT.get(name, "")) for name in BODIES],
                 [made(outline, "as it is", body, "silver") for outline, body in pairs], [reading(*pair) for pair in pairs], high=152,
                 reds={at for at, pair in enumerate(pairs) if pair == ("thin &", "struck") or shut_in(*pair)}),
        text("In red, what gives way. A bevel is one width all over a path, so the hairline of the thin & holds the whole letter to it, "
             "where the ridge under it is as wide as each limb. And carried right round, every hole of a section is shut inside the body.",
             classes="caption"),
        note="All worked in one silver. Millimetres.", code='made(outline, "as it is", body, "silver")')


def surfaces_by_bodies():
    return kit.section(
        "Any surface on any body",
        crossing([head(name) for name in BODIES], [(name, WORK.get(name, "")) for name in SURFACES],
                 [made("&", "as it is", body, surface) for surface in SURFACES for body in BODIES], high=152),
        note="All of the one &. No surface names a body, and each wears where its body has edges. "
             "The dome under the tiles is no part of them.",
        code='made("&", "as it is", body, surface)')


def rules_by_outlines():
    pairs = [(outline, rule) for outline in ("star", "&", "quatrefoil") for rule in RULES]
    drawn, bloated = (len(sharp(RULES[rule](OUTLINES["quatrefoil"]))) for rule in ("as it is", "bloated"))
    return kit.section(
        "Any rule, before there is a body",
        crossing([head(name, flat(rule(OUTLINES["star"]), OUTLINES["star"])) for name, rule in RULES.items()],
                 [("star", "Its sides bend, and its corners stay corners."), ("&", "Its holes go where it goes."),
                  ("quatrefoil", "United of four discs, cut by a star.")],
                 [made(outline, rule, "struck", "gilding") for outline, rule in pairs],
                 [f"{len(sharp(RULES[rule](OUTLINES[outline])))} corners" for outline, rule in pairs], high=152),
        text(f"A corner turns by 30° or more at one point. Bloated, {drawn - bloated} of the quatrefoil's open so wide that they turn by "
             "less, and are not counted.", classes="caption"),
        note="The bevel and the wear follow what nobody drew.", code='made(outline, rule, "struck", "gilding")')


# What a surface is told.

UNROLLED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let edge = sample(input0, uv);
    return vec4(vec3(0.5 + 0.5 * edge.r - 0.5 * edge.g), 1.0);
}
"""


def unrolled(shaped: Piece, scale: float = 0.44):
    wide, high = (length * scale for length in shaped.sheet)

    def show(pen: Graphics):
        pen.translate(0, pen.height - high - 4)
        pen.image(shader(UNROLLED, shaped.edge), 0, 0, wide, high)
        pen.stroke(kit.PALETTE.warm)
        pen.stroke_width(1)
        for x0, y0, x1, y1 in ((0, -8, wide, -8), (0, -12, 0, -4), (wide, -12, wide, -4), (wide + 8, 0, wide + 8, high),
                               (wide + 4, 0, wide + 12, 0), (wide + 4, high, wide + 12, high)):
            pen.line(x0, y0, x1, y1)
        pen.no_stroke()
        pen.fill(kit.PALETTE.warm)
        pen.text_style(font_family=kit.SANS, font_size=10.5, font_weight=700)
        pen.text(f"{shaped.sheet[0]:.0f}", 4, -11)
        pen.text(f"{shaped.sheet[1]:.0f}", wide + 14, 10)
    return canvas(show, height=166)


TOLD = {
    "struck": "The plate laid out flat, bevel and wall with it, as leaf is laid. White is the bevel, black the foot and each inner corner.",
    "swept": "As long as the oval is round. Each corner of the section is a line down its whole length.",
    "turned": "The same corners, as rings. It is as long as the middle of its rings, so squares are narrower toward the axis.",
    "raised": "What stands over its surroundings is white and what lies under them black, which is where water stands.",
}


def told():
    kinds = {body: piece("&", "as it is", body) for body in TOLD}
    bare = kinds | {"struck": kinds["struck"]._replace(mesh=solids.extrude(OUTLINES["&"], 20, bevel_size=7, bevel_segments=6))}
    x, y, wide, high = OUTLINES["&"].bounds()
    own = {body: tuple(length / 10 for length in shaped.sheet) for body, shaped in kinds.items()} | {"struck": (wide / 10, high / 10)}

    def pair(side, shapes_of):
        things = [group(shaped.wearing(surfaces.chequered(shaped, side)), position=(0, 0, 10 if name == "struck" and not side else 0))
                  for name, shaped in shapes_of.items()]
        return table(*in_cells(things, 4, 1, 215, 1), wide=1360, tall=236, across=215 * 4)

    def under(words):
        return row(*(text(each, classes="caption", flex="1 1 0", padding_right=22) for each in words))
    return kit.section(
        "What a body tells a surface",
        row(*(column(text(name, classes="label"), unrolled(shaped), text(TOLD[name], classes="caption", padding_right=22), flex="1 1 0", gap=6)
              for name, shaped in kinds.items())),
        column(pair(10, kinds), under(["Squares of 10 mm, by the sheet's own size", "10 × 10 mm at its middle line",
                                             "10 mm at the middle ring", "10 × 10 mm"]), gap=6),
        column(pair(None, bare), under(f"{'Ten squares each way, whatever the size: ' if name == 'struck' else ''}{across:.0f} × {down:.0f} mm"
                                       for name, (across, down) in own.items()), gap=6),
        note="Two things and no more: how large its sheet is, in millimetres, and where on that it has edges and hollows.",
        code="piece.sheet, piece.edge")


# One limb, cut through.

HALF = 22                                                   # of the limb's width, in millimetres
CUTS = {
    "Square": ("bevel=0", {"bevel": 0}), "Chamfered": ("bevel=7, steps=1", {"bevel": 7, "steps": 1}), 
    "Turned over": ("bevel=7", {"bevel": 7}), "To the ridge": ("faceted", None), "Raised": ("raised", None), "Sunk": ("sunk", None),
}


def limb(name: str) -> Piece:
    bar = shapes.xywh(-HALF, -62, 2 * HALF, 124)
    if (how := CUTS[name][1]) is not None:
        return struck(bar, 18, **how)
    if name == "To the ridge":
        return faceted(bar)
    way = 1 if name == "Raised" else -1
    return bodies.carved(shapes.xywh(-HALF - 14, -76, 2 * HALF + 28, 152),
                         lambda x, y, inside: way * bodies.struck_up(10, inward(bar, x, y)), 14)


def section_of(name: str):
    """The pieces of line in which a limb's surface meets an upright plane across it: their ends, and the way it faces at each."""
    places, facing, _, corners = bodies.taken(limb(name).mesh)
    lanes = np.concatenate([places, facing], axis=1)[corners.reshape(-1, 3)]
    ahead = lanes[..., 1] > 0.13
    lanes, ahead = (each[(ahead.sum(axis=1) % 3) > 0] for each in (lanes, ahead))
    alone = np.argmax(ahead == (ahead.sum(axis=1) == 1)[:, None], axis=1)
    first, *others = (lanes[np.arange(len(lanes)), (alone + turn) % 3] for turn in range(3))
    ends = [first + (other - first) * ((0.13 - first[:, 1]) / (other[:, 1] - first[:, 1]))[:, None] for other in others]
    return np.stack(ends, axis=1)[..., [0, 2, 3, 5]]


def mirrored(across: float, up: float) -> bool:
    """Whether a surface that faces this way in the cut shows a panel to the eye."""
    facing = np.array((across, up * sin(TILT), up * cos(TILT)))
    sight = 2 * facing[2] * facing - (0, 0, 1)
    for panel in LAMPS.values():
        toward, level = np.array(panel.direction), np.array((cos(panel.azimuth), 0, -sin(panel.azimuth)))
        ahead = sight @ toward
        if ahead > 0 and abs(sight @ level) / ahead < panel.width / 2 / panel.distance and \
                abs(sight @ np.cross(toward, level)) / ahead < panel.height / 2 / panel.distance:
            return True
    return False


def cut_through(name: str):
    lines = section_of(name)

    def show(pen: Graphics):
        pen.translate(pen.width / 2, pen.height - 6)
        pen.scale(1.9)
        pen.fill("#bfbab0")
        pen.stroke("#bfbab0")
        pen.stroke_width(0.15)
        for (x0, z0, *_), (x1, z1, *_) in lines:
            pen.polygon([(x0, 0), (x0, -z0), (x1, -z1), (x1, 0)])
        drawn = set()
        for start, end in lines:
            for share in np.arange(0.5, count := max(1, round(np.hypot(*(end - start)[:2]) / 2.6))) / count:
                x, z, across, up = start + (end - start) * share
                if z < 1 or up < -0.1 or np.hypot(*(end - start)[:2]) < 0.3 or (at := (round(x / 2.2), round(z / 2.2))) in drawn:
                    continue
                drawn.add(at)
                shows = mirrored(across, up)
                pen.stroke(kit.PALETTE.warm if shows else kit.PALETTE.figure)
                pen.stroke_width(0.7 if shows else 0.3)
                pen.line(x + across, -z - up, x + 9 * across, -z - 9 * up)
    return canvas(show, height=100)


def edges():
    count = len(CUTS)
    return kit.section(
        "Where an edge is",
        row(*(column(text(name, classes="label"), cut_through(name), flex="1 1 0", gap=4) for name in CUTS)),
        table(*in_cells([group(shaped.wearing(surfaces.silver(shaped))) for shaped in map(limb, CUTS)], count, 1, 180, 1), wide=1360,
              tall=196, across=180 * count),
        row(*(text(code, classes="code", flex="1 1 0") for code, _ in CUTS.values())),
        note="One limb cut across. Each stroke is the way its surface faces there, and in red where the eye finds a panel in it.")


# A surface is what was done to it.

def returned(deep: float) -> str:
    """How much of green light comes back from silver under so much blue enamel."""
    return f"{deep:g} mm, {0.89 * BLUE[1] ** (2 * deep):.0%} of green comes back"


STEPS = {
    ("Enamel", "quatrefoil", "celled"): [
        ("From the engine", lambda it: engraved(it), f"Barleycorn, {surfaces.APART} mm from cut to cut."),
        ("Fired once", lambda it: enamel(it, deep=0.2, pools=0, gilt=0, clearcoat=0.3), returned(0.2)),
        ("Three times", lambda it: enamel(it, deep=0.7, pools=0, gilt=0, clearcoat=0.3), returned(0.7)),
        ("Pooled at the wall", lambda it: enamel(it, gilt=0, clearcoat=0.3), "Where it climbs and gathers, {:.1f} mm."),
        ("Stoned, gilt, polished", lambda it: enamel(it), "Bare metal is gilt. A smooth skin over cuts that are not."),
    ],
    ("Gilding", "&", "struck"): [
        (name, call, remark) for name, call, remark in (
            ("Gesso", lambda it: layered(it, *gilders(it)[:1]), "Chalk and glue."),
            ("Clay", lambda it: layered(it, *gilders(it)[:2]), "Red, so that gold over it is warm."),
            ("Leaf", lambda it: layered(it, *gilders(it)[:3]), "In squares of 40 mm that lap."),
            ("Rubbed", lambda it: layered(it, *gilders(it)[:4]), "Through to the clay, at edges first."),
            ("And dusted", lambda it: layered(it, *gilders(it)), "Dirt keeps to the corners."))
    ],
    ("Bronze", "&", "raised"): [
        ("Cast", lambda it: layered(it, *founders(it)[:1]), "Dull from the mould."),
        ("Brown", lambda it: layered(it, *founders(it)[:2]), "All over, by heat and liver of sulphur."),
        ("Green", lambda it: layered(it, *founders(it)[:3]), "Where water stood."),
        ("Touched", lambda it: layered(it, *founders(it)), "Bright where it stands out."),
        ("Waxed", lambda it: bronze(it), "A thin coat over all of it."),
    ],
}


def steps():
    def strip(name, outline, body, each):
        shaped = piece(outline, "as it is", body)
        return row(
            column(text(name, classes="label"), text(f"on the {body} {outline}", classes="caption"), width=ASIDE, flex_shrink=0,
                   padding_top=8),
            column(table(*in_cells([group(shaped.wearing(call(shaped))) for _, call, _ in each], len(each), 1, 236, 1), wide=1360 - ASIDE,
                         tall=148, across=236 * len(each)),
                   row(*(column(text(label, classes="label"), text(kit.source(call).removeprefix("lambda it: "), classes="code"),
                                text(remark.format(glass(shaped).max()), classes="caption"), flex="1 1 0", gap=2, padding_right=14)
                         for label, call, remark in each)),
                   gap=6, width=1360 - ASIDE))
    return kit.section("A surface is what was done to it", *(strip(*names, each) for names, each in STEPS.items()),
                       note="Each step has the ones before it too.")


# The hard cases.

def close_to(*things, across: float, tall: float = 196, wide: float = 325, look=(0, 0), readings=(), gives=False, **said):
    ground = table(group(*things, position=(-look[0], -look[1] / FLAT, 0)), wide=wide, tall=tall, across=across, **said)
    if not readings:
        return ground
    in_red = {"color": kit.PALETTE.warm, "font_weight": 700} if gives else {}
    return box(ground, row(*(text(each, classes="tiny", flex="1 1 0", text_align="center", **in_red) for each in readings),
                           position="absolute", left=0, right=0, bottom=6), position="relative")


def side_by_side(*worn, apart: float, lift: float = 8):
    return [group(thing, position=((at - (len(worn) - 1) / 2) * apart, lift, 0)) for at, thing in enumerate(worn)]


def opened(outline: Path, across: float = 72):
    """A turning with a quarter left out. A lathe turns one line and leaves the cut open, so each line of the outline is turned by itself,
    and a face of the section is set at both ends."""
    x, y, wide, high = outline.bounds()
    scale = across / wide
    section = outline.transformed((scale, 0, 0, scale, 4 - x * scale, -(y + high) * scale))
    worn = dict(metallic=1, roughness=0.2, double_sided=True)
    walls = [model(solids.lathe(line, start="-60deg", end="210deg", segments=100), material=material("#e9e6df", **worn))
             for line in section.subpaths()]
    face = solids.extrude(section, 0.05, parts=("front", "back"))
    cut = material("#b8402c", roughness=0.6, double_sided=True)
    ends = [model(face, rotation=(0, radians(turn - 90), 0), material=cut) for turn in (-60, 210)]
    return group(*walls, *ends, rotation=(pi / 2, 0, 0))


def at_sizes():
    """Engraved silver at four sizes, and again with its roughness raised as the cuts grow too fine to be seen."""
    shaped = piece("star", "as it is", "struck")
    for down, rough in ((79, (0.2, 0.2, 0.2, 0.2)), (-79, (0.2, 0.3, 0.42, 0.5))):
        across = -170
        for size, roughness in zip((1, 0.5, 0.25, 0.125), rough):
            even = surfaces.on(shaped, surfaces.solid(surfaces.grey(roughness)))
            yield group(shaped.wearing(engraved(shaped, roughness_texture=even)),
                        position=(across, down, 0), scale=size)
            across += 92 * size + 66


def cast_from(die: Piece) -> Piece:
    """What comes out of a die: its face alone, turned over, and seen from its other side."""
    places, facing, shares, corners = bodies.taken(die.mesh)
    face = corners.reshape(-1, 3)
    face = face[(facing[face][..., 2] > 0.01).all(axis=1)]
    return Piece(bodies.body(places * (-1, 1, -1) + (0, 0, 31), facing * (1, -1, 1), shares, face[:, ::-1]), die.sheet,
                 io.image(io.to_array(die.edge)[..., [1, 0, 2]].copy()))


def drawn_relief(medal: Piece):
    """A flat plate that wears a medal's heights, rim and all, as a map, and is told of its edges as the medal is."""
    blank = shapes.circle(radius=bodies.COIN)
    plate = struck(blank, 7, 0.5)._replace(edge=medal.edge)
    inside = inward(blank, *(places := bodies.lattice(plate.sheet[0] / 2, 0.45)))
    lifted = np.where(inside > 0, bodies.struck_up(10, inward(sized(OUTLINES["&"], 0.76), *places)) + bodies.rim(inside), 0)
    relief = surfaces.on(plate, normal(io.image(lifted / lifted.max()), depth=lifted.max()), 2)
    return plate, relief


def crossed() -> Path:
    """Five lines from point to point, drawn in one stroke, that cross one another within."""
    points = [(74 * sin(turn), -74 * cos(turn)) for turn in np.arange(5) * 2 * tau / 5]
    return Path.from_svg("M" + " L".join(f"{x} {y}" for x, y in points) + " Z")


def cases():
    letter_in = paths.subtract(shapes.circle(radius=76), sized(OUTLINES["&"], 0.8))
    tight = curves.curve([(70 * cos(turn) * (1 if step % 2 else 0.34), 70 * sin(turn) * (1 if step % 2 else 0.34), 0)
                          for step, turn in enumerate(np.arange(6) * tau / 6)], closed=True, up=(0, 0, 1))
    medal, cast = piece("&", "as it is", "raised"), cast_from(piece("&", "as it is", "sunk"))
    words = layout("Any word", font_family="Baskerville, Georgia, serif", font_size=96, font_weight=600).outline()
    x, y, wide, high = words.bounds()
    words = sized(words, 1, -x - wide / 2, -y - high / 2)
    phrase = struck(words, 16)
    folded, pierced = carried(tight, OUTLINES["star"], 30), struck(letter_in)
    letter_on = bodies.bowed(bodies.carved(OUTLINES["&"], lambda x, y, inside: 0 * x, 5), 78)
    dome = model(solids.superellipsoid((78, 78, 78), 2, width_segments=96, height_segments=64),
                 material=material("#14213f", roughness=0.25))
    folded_through = struck(OUTLINES["star"].transformed(lambda x, y: bend(x, y, 1.1)))
    shrunk = [paths.offset(OUTLINES["&"], -by) for by in (3, 5, 7)]
    stroke, alone = crossed(), paths.union(crossed())
    stars = struck(stroke), faceted(stroke), faceted(alone)
    plate, relief = drawn_relief(medal)
    return kit.section("The hard cases", kit.comparison(
        kit.figure(close_to(made("moulding", "as it is", "squared", "gilding", fine=3), across=150, look=(94, 62)), label="A mitred corner",
                   code="curve(corners, tension=1)",
                   caption="Each line of the section meets itself across the joint, and the wear goes round it."),
        kit.figure(close_to(folded.wearing(surfaces.silver(folded)), across=250), label="A bend tighter than its section",
                   code="carried(tight, star, 30)",
                   caption="Inside the bend the walls pass through one another. Nothing gathers or shortens them."),
        kit.figure(close_to(dome, group(letter_on.wearing(gilding(letter_on))), across=290, look=(0, 14)),
                   label="One tile, bent over a ball",
                   code="bowed(carved(outline, …), 78)",
                   caption="It lies on the ball because its face has points all over it. A plate's has none, and sinks through."),
        kit.figure(close_to(pierced.wearing(surfaces.enamel(pierced, RED)), across=255), label="A letter that is a hole",
                   code='paths.subtract(disc, OUTLINES["&"])',
                   caption=f"Its counters are islands. The bevel is {fitted(letter_in):.1f} mm, by the narrowest of them all."),
        kit.figure(close_to(group(opened(OUTLINES["&"]), rotation=(0, 0, 2.2)), across=225, lean=0.95, look=(0, 24)),
                   label="A turning, opened",
                   code='lathe(line, end="210deg")', caption="The two counters of the & are rings that nobody sees. In red, the section."),
        kit.figure(close_to(*at_sizes(), across=500, look=(-15, 0)), label="Cuts too fine to see", code="roughness=0.2 … 0.5",
                   caption="At ½, ¼ and ⅛ the cuts run together. Above, they are left as shiny as they were. "
                           "Below, they are told to be rougher."),
        kit.figure(close_to(group(medal.wearing(bronze(medal)), position=(-88, 0, 0)),
                            group(cast.wearing(bronze(cast)), position=(88, 0, 0)), across=385), label="A medal, and a cast of its die",
                   code="raised(outline), sunk(outline)",
                   caption="At the right is the hollow of the die, turned over. Its edges and hollows change places."),
        kit.figure(close_to(*(group(thing, position=(across, up, over), rotation=(faces, 0, 0), scale=0.7)
                              for up, over, faces in ((-20, 54, 1.12), (-138, 0, 0))
                              for across, thing in ((-66, medal.wearing(surfaces.silver(medal, normal_texture=None))),
                                                    (66, plate.wearing(surfaces.silver(plate, normal_texture=relief))))),
                            across=345, look=(0, 4), lean=1.12),
                   label="Relief that is only drawn", code="normal_texture=normal(heights)",
                   caption="At the right the same heights, rim and all, are a map on a flat plate. Faced, the two shade alike. From low "
                           "down the map lies flat, and no limb hides another."),
        kit.figure(close_to(phrase.wearing(gilding(phrase)), across=460), label="A whole line of type",
                   code='layout("Any word").outline()',
                   caption=f"One path of {len(words.subpaths())} lines and {len(sharp(words))} corners, and one bevel for all, "
                           f"{fitted(words, 16):.1f} mm."),
        kit.figure(close_to(folded_through.wearing(gilding(folded_through)), across=290, look=(0, -9), gives=True,
                            readings=[f"bevel {fitted(OUTLINES['star'].transformed(lambda x, y: bend(x, y, 1.1))):.1f}"]),
                   label="Bent past its pole", code="bend(x, y, by=1.1)",
                   caption=f"It turns about a point {74 / 1.1:.0f} mm down, and the star comes {reach(OUTLINES['star']):.0f} mm. What lies past "
                           "that folds through itself, and leaves a bevel no room."),
        kit.figure(close_to(*side_by_side(*(each.wearing(surfaces.silver(each)) for each in map(struck, shrunk)), apart=128), across=390,
                            readings=[f"{by} mm in, {pieces} piece{'s' * (pieces > 1)}" for by, each in zip((3, 5, 7), shrunk)
                                      for pieces in [sum(line.area() * each.area() > 0 for line in each.subpaths())]]),
                   label="Shrunk until it parts", code='paths.offset(OUTLINES["&"], -5)',
                   caption="A limb no wider than twice the distance is gone. What is left is still one outline, and one body."),
        kit.figure(close_to(*side_by_side(*(each.wearing(surfaces.silver(each)) for each in stars), apart=150), across=450,
                            readings=["struck", "faceted", "faceted, united first"]),
                   label="A line that crosses itself", code="paths.union(star)",
                   caption="A plate takes what is enclosed, and its inner lines are gone. A ridge is measured from every line, those within "
                           "too, until the star is united by itself."),
        columns=4))


# The bench again, told another word.

def again(label: str, code: str, change: Callable = lambda stand: stand, **said):
    return kit.figure(bench([change(stand) for stand in BENCH], height=240, fine=0.5, **said)[0], label=label, code=code)


def as_large(stand: Stand) -> dict[str, float]:
    """The size of an oval that comes as far out as a thing on the bench does."""
    shaped = piece(*stand.words[:3], **stand.how)
    wide, high = np.abs(bodies.taken(shaped.mesh)[0][:, :2]).max(axis=0) if stand.words[2] != "laid" else (stand.how["radius"],) * 2
    thick = 0.46 * min(wide, high)
    return {"wide": wide - thick / 2, "high": high - thick / 2, "thick": thick}


def with_word(place: int, word: str):
    def change(stand: Stand) -> Stand:
        words = tuple(word if at == place else each for at, each in enumerate(stand.words))
        if place != 2:
            return stand._replace(words=words)
        return stand._replace(words=words, how=stand.how if "thick" in stand.how else as_large(stand))
    return change


def another_word():
    return kit.section("The bench is told another word", kit.comparison(
        again("Every outline", 'words[0] = "&"', with_word(0, "&")),
        again("Every surface", 'words[3] = "enamel"', with_word(3, "enamel")),
        again("Every rule", 'words[1] = "twirled"', with_word(1, "twirled")),
        again("Every body", 'words[2] = "swept"', with_word(2, "swept")),
        again("Every surface once more", 'words[3] = "bronze"', with_word(3, "bronze")),
        again("Another light", "panels=DUSK", panels=DUSK), columns=3),
        note="The same call, and the same things in the same places, each as large as it was.")


@sketch(size=(1440, 8190), capture_at=1.5, pixel_ratio=2)
def shapeworks_lab():
    time = use_time()
    turn = computed(lambda: radians(SWING * sin(tau * time() / LOOP)))
    return kit.stage(
        shown_bench(turn),
        one_at_a_time(time, turn),
        outlines_by_bodies(),
        surfaces_by_bodies(),
        rules_by_outlines(),
        told(),
        edges(),
        steps(),
        cases(),
        another_word(),
        title="Any outline, any body, any surface",
        subtitle="Four words make a thing. None is told which of the others it met.",
        footer="Not shown: the cuts do not shift under the enamel as the eye moves, nor does its colour deepen toward the rim of what is "
               "round. No thing throws its colour on another. Glass has a sheet of its own.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".tagged", position="absolute", left=0, top=0, width=220, align_items="center", gap=1),
            rule(".name", font_size=12.5, font_weight=700, color="#ffffff"),
            rule(".words", font_size=10.5, color="#ffffff", opacity=0.78),
            rule(".word", font_size=25, font_weight=700, letter_spacing=-0.5, line_height=1.1),
            rule(".tiny", font_size=10, line_height=1.3, color=kit.PALETTE.ash),
        ],
    )
