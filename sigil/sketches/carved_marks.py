"""One letter, whatever is done along its edge, in whatever it is done to: a cut, a stamp, a die, a stencil, and the light that reads them.

A mark is a drawing. A work is what a tool does to the matter along that drawing. A matter is what is left to be lit. None of the three
knows of the others. All that is seen where they meet comes of one field, how far each place is from the edge of the letter, put through
the section that the tool leaves: the body and its shadow, the way it faces, how much of the sky a hollow has over it, and from those
what a cloth has rubbed bright, where dirt has stayed, how deep an enamel is and so how dark.

The field is numbers and not a picture, so that it can be as fine as a wall asks. It is made here in NumPy, and so are the bodies, whose
surface really goes down: the relief that a material has of its own only turns the light, which is shown at the end beside this. The
sheet begins as the lamp of the bench is at its lowest over the stone, when both walls of every letter show.

EDIT THESE FIRST, a word or a number each
  LINES, STATES   in carved_marks.bench, the inscription and how far each letter of its last line has come.
  R               the letter of every figure. Any path will do: carved_marks.marks has a seal, a mason's mark and a wedge sign too.
  WORKS           a name, a work and what is laid in it. A line more is a row more. Every work is a call in carved_marks.works, which is
                  given the field and answers a height.
  MATTERS         a name and a matter, of carved_marks.matters. A line more is a column more.
  MARKS           a name and a path. A line more is another in the row of marks.
  UP              how high the lamp of the figures stands over the face, in degrees. ANGLES: the V's that are compared.
  SWING, LOOP     how far the lamps of the bench go to each side of where they stand, in degrees, and the seconds of a round.
  PANELS          in carved_marks.bench, the light on the bench. ROOM, in carved_marks.pictures, what metal mirrors in the figures.
"""

from math import cos, radians, sin, tan, tau
from typing import NamedTuple

import numpy as np

from carved_marks.bench import LAST, STRIP, bench, last_line, lit, sunburst
from carved_marks.bodies import Worked, worked
from carved_marks.field import turned_map, ways
from carved_marks.marks import letter, mason, seal, wedges
from carved_marks.matters import (
    Laid, Matter, bare, brass, bronze, celadon, clay, dipped, enamel, encoded, gilt, hopton, limestone, linear, oak, pickled, silver, slate,
)
from carved_marks.pictures import INK, RED, FILLS, album, facing, light_on, photo, profile, seen, shown, spread
from carved_marks.works import Work, claw, cut, flats, matted, pierced, point, pressed, punched, raised, rubbed, struck, sunk, worn
from sigil import Graphics, Path, kit, paths, sketch, solids, use_time
from sigil.elements import box, canvas, column, row, rule, text
from sigil.fills import distance
from sigil.io import image
from sigil.signals import computed
from sigil.kit import LightPanel
from sigil.world import camera, cuboid, material, model, plane, texture

SWING, LOOP = 17, 16
WIDE, HIGH = 1360, 740                          # the large picture
EYE = {"position": (0, 2.35, 8.2), "target": (0, 0.66, 0), "fov": "20.4deg"}
UP = 25
R = letter("R", 0.68)
TILE = 1.24, 0.90
THROUGH = 0.10                                  # how high over its middle a letter is cut through, across its stem and its bowl


# What was measured of the field, which is what the figures are told by.

def stem_and_hair(made: Worked) -> tuple[float, float]:
    """How far the matter is from its face in the stem of the R, and in the thin arch at the top of its bowl."""
    at, heights = made.cut.at, np.abs(made.cut.heights)
    stem = (at.x < -0.08) & (np.abs(at.y) < 0.1) & (at.edge > 0)
    hair = (np.abs(at.x + 0.02) < 0.02) & (at.y > 0.2) & (at.edge > 0)
    return float(np.percentile(heights[stem], 99.5)), float(np.percentile(heights[hair], 98))


def stem_wide(made: Worked) -> float:
    at = made.cut.at
    return 2 * float(at.edge[(at.x < -0.08) & (np.abs(at.y) < 0.02)].max())


# The line that is under way.

STAGES = {"R": ("Finished", "Cut, its edge rubbed, and red lead laid in."), "O": ("Finished", "The red is gone from the edge first."),
          "M": ("Cut", "cut(60). Both walls clean."), "A": ("Chopped", "To its full depth, a blow at a time. A flat to each."),
          "N": ("Roughed out", "Most of the waste is out, inside the lines."), "V": ("Stabbed", "A line of blows down the middle, for the chips to break to."),
          "S": ("Drawn", "With a flat brush, which is where its thick and thin come from.")}


def under_way():
    """The last line of the slab as a strip, and under each letter how far it has come."""
    wide, high = STRIP
    names = [box(text(STAGES[name][0], classes="label"), text(STAGES[name][1], classes="caption"), position="absolute", top=0,
                 left=WIDE * ((first + end) / 2 / wide / FILLS + 0.5) - 68, width=138)
             for name, first, end in LAST]
    return (seen(last_line(), wide=WIDE, tall=WIDE * high / wide, high=high, round_=-62, up=20, lux=7600),
            box(*names, position="relative", height=76))


# What happens to the matter.

class Deed(NamedTuple):
    name: str
    made: Worked
    number: str
    of: str                                     # what the number is of
    said: str
    laid: str = RED


def across(count: int, of: float = WIDE, gap: float = 20) -> float:
    """How wide each of so many columns is."""
    return (of - (count - 1) * gap) / count


def tile(work: Work, matter: Matter, laid: Laid = bare, mark: Path = R, **said) -> Worked:
    return worked(mark, work, matter, laid, **{"size": TILE, "density": 500, "every": 2} | said)


def deeds() -> list[Deed]:
    v, floor, coin = tile(cut(60), hopton), tile(sunk(0.05), hopton), tile(struck(0.045), silver)
    push, old = tile(pressed(0.055), clay), tile(worn(cut(60), 0.25 * stem_and_hair(v)[0]), hopton)
    left = tile(matted(raised(0.055), 0.045), bronze)
    deep, thin = stem_and_hair(v)
    moved = push.cut.heights
    return [
        Deed("Taken away", v, f"{deep / stem_wide(v):.2f}", "of the stem's width deep",
             "Two walls lean until they meet, so depth follows the width of the stroke. The stem is deep, the hairline shallow, and at each end of a "
             "stroke the valley forks into the corners."),
        Deed("Sunk", floor, f"{stem_and_hair(floor)[1] / stem_and_hair(floor)[0]:.0%}", f"as deep in the hairline as in the stem. The V: {thin / deep:.0%}",
             "One floor for all, whatever the width. The wall throws as wide a shadow on a hairline as on a stem, so the hairline goes black."),
        Deed("Left standing", left, f"{np.mean(left.cut.heights < -0.02):.0%}", "of the plate beaten down round it",
             "The top is where hands come, so it is bright. The ground is matted with a ring punch, and brown and green stay in the foot of the wall."),
        Deed("Struck", coin, f"{stem_and_hair(coin)[1] / stem_and_hair(coin)[0]:.0%}", "of the stem's height in the hairline",
             "The die, over the piece, is the same field with the other sign. Metal flows up into it, so the stroke is round at its foot and over its top. What is narrow fills less of the die."),
        Deed("Pushed aside", push, f"{moved.max() / -moved.min():.0%}", "of the hollow's depth, the height of its lip",
             "Clay is not taken away. The lip is made as high as it takes to hold all that was in the hollow, and by it a stamp is told from a cut."),
        Deed("Gone through", tile(pierced(0.05), brass), "1", "bridge, or the counter falls out",
             "The plate is in three pieces along the line. Light goes on between them and lies on whatever is behind. The bar beside the stem holds the middle of the R."),
        Deed("Put in", tile(sunk(0.05), silver, enamel()), "0", "is left of the hollow", "Glass is melted into a sunk letter and stoned level, so no wall is left to throw "
             "a shadow. The light goes down to the silver and up again, and the colour is of how deep that is.", laid="#1d8a55"),
        Deed("Worn", old, f"{stem_and_hair(old)[1] / thin:.0%}", f"of the hairline is left where the stem has {stem_and_hair(old)[0] / deep:.0%}",
             "The edge goes first, since it is rubbed from two sides. It is round now and ends at no line, and a thin stroke is gone long before a thick one."),
    ]


BRIDGED = paths.subtract(letter("R", 560), Path.rect(-78, -400, 36, 800)).transformed((0.001, 0, 0, 0.001, -0.27, 0))


def goes_through(high: float, **said):
    """The plate with the letter out of it, some way before a white card that the light comes to."""
    whole = Path.rect(-590, -400, 640, 800)
    plate = paths.subtract(whole, BRIDGED.transformed((1000, 0, 0, 1000, 0, 0))).transformed((0.001, 0, 0, 0.001, 0, 0))

    def things():
        return [model(solids.extrude(plate, 0.05), position=(0, 0, -0.025), material=material("#e3b566", metallic=1, roughness=0.3)),
                plane(4, 4, position=(0, 0, -0.46), material=material("#efe9dc", roughness=1, specular=0))]
    return seen(things, high=high, round_=-86, up=38, **said)


def done(deed: Deed):
    wide, high = TILE
    size = {"wide": across(4), "tall": across(4) * high / wide}
    picture = goes_through(high, **size) if deed.name == "Gone through" else seen(deed.made, high=high, up=UP, **size)

    def with_die(pen: Graphics, on):
        across, heights, _ = deed.made.through(THROUGH, 1200)
        lifted = heights + 0.018
        pen.no_stroke()
        pen.fill(INK)
        pen.polygon([*zip(*on(across, lifted)), *zip(*(part[::-1] for part in on(across, np.full_like(across, 0.2))))])

    if deed.name == "Gone through":
        cut_ = tile(pierced(0.05), brass, mark=BRIDGED)
        below = profile(cut_, wide, THROUGH, height=62, over=0.06, thick=0.05)
    else:
        below = profile(deed.made, wide, THROUGH, height=62, laid=deed.laid, over=0.075 if deed.name == "Struck" else 0.06,
                        also=with_die if deed.name == "Struck" else None)
    return column(
        facing(picture, wide, high, THROUGH), below,
        row(text(deed.number, classes="figure_number"), text(deed.of, classes="caption", flex="1 1 0"), align_items="baseline", gap=10, margin_top=10),
        text(deed.name, classes="label"), text(deed.said, classes="caption"), gap=4)


# Which side the light comes from.

def compass():
    """The same slab lit from eight sides, each picture standing on the side its light comes from."""
    side = across(3, across(12) * 5 + 80, 8)
    small, best = worked(R, cut(60), hopton, size=(0.86, 0.86), density=420, every=2), 45
    cells = {}
    for turn in range(-135, 181, 45):
        name = "best" if turn == best else ""
        cells[turn] = column(seen(small, wide=side, tall=side, high=0.86, round_=turn, up=18),
                             text(SIDES[turn], classes=f"side {name}"), gap=3)

    def middle(pen: Graphics):
        size = pen.height / 0.86
        with pen.layer():
            pen.translate(pen.width / 2, pen.height / 2)
            pen.scale(size)
            pen.no_stroke()
            pen.fill(INK)
            pen.path(R)
    order = -45, 0, 45, -90, None, 90, -135, 180, 135
    return box(*(canvas(middle, height=side) if turn is None else cells[turn] for turn in order), classes="compass")


SIDES = {-45: "Upper left: the leg goes flat", 0: "Above: the stem goes flat", 45: "Upper right: nothing does", -90: "Left: the bars go flat",
         90: "Right: the bars go flat", -135: "Lower left: nothing does", 180: "Below: the stem goes flat", 135: "Lower right: the leg goes flat"}


def apart(stroke: float, round_: float, up: float = 18, lean: float = 60) -> float:
    """How much brighter one wall of a V is than the other, where its stroke rises so many degrees to the right and the light comes from
    so far round."""
    across = cos(radians(round_ + stroke))
    near, far = (sin(radians(up)) * cos(radians(lean)) + side * across * cos(radians(up)) * sin(radians(lean)) for side in (-1, 1))
    return abs(max(0, near) - max(0, far))


def by_stroke():
    """The strokes of an R, and how far apart its two walls are under light from each side."""
    strokes = {"stem": 90, "bars": 0, "leg": -52}
    rows = []
    for name, round_ in (("Above, below", 0), ("Upper right, lower left", 45), ("Left, right", 90), ("Upper left, lower right", -45)):
        each = [apart(stroke, round_) for stroke in strokes.values()]
        rows.append((name, *(f"{part:.2f}" for part in each), f"{min(each):.2f}"))
    return kit.table(rows, heads=("Light from", *strokes, "the weakest"), marked=1)


RAISED = (785 - 20) / 2


def cut_or_raised():
    made = worked(letter("&", 0.68), cut(75), hopton, size=(1.0, 0.92), density=520, every=2)

    def picture(**said):
        return seen(made, wide=RAISED, tall=0.92 * RAISED, high=0.92, up=22, **said)
    return kit.comparison(
        kit.figure(picture(), label="As it is", caption="Lit from the upper left. It is a cut."),
        kit.figure(picture(rotate="180deg"), label="The same picture, upside down", code='rotate="180deg"',
                   caption="Nothing else was changed. The eye takes light to come from above, and sees it stand up."))


HEIGHTS = 8, 15, 25, 45, 70, 90


def wall_light(lean: float):
    """How bright a wall is that leans so many degrees from the face, away from the lamp or toward it, as the lamp comes up."""
    return lambda up: max(0.0, sin(radians(min(up + lean, 180))))


def lit_share(angle: float, up: float) -> float:
    """How much of the far wall of a V the near edge lets light come to."""
    return min(1.0, 2 * tan(radians(up)) / (tan(radians(up)) + 1 / tan(radians(angle / 2)))) if up < 90 else 1.0


def how_high(up):
    made = worked(R, cut(60), hopton, size=(0.86, 0.86), density=420, every=2)
    row_of = kit.comparison(*(kit.figure(seen(made, wide=across(6), tall=across(6), high=0.86, up=each, lux=6400), label=f"{each}°",
                                         caption=f"{lit_share(60, each):.0%} of the far wall") for each in HEIGHTS))
    lean = 60                                   # each wall of a V of 60 degrees leans as far from the face
    return row_of, kit.chart({"far wall": wall_light(lean), "face": wall_light(0), "near wall": wall_light(-lean)}, x=(0, 90), y=(0, 1), marked="far wall",
                             at=up, x_ticks={0: "0°", 25: "25°", 45: "45°", 60: "60°", 90: "90°"}, y_ticks=(0, 0.5, 1), height=210,
                             names_at={"far wall": 22, "face": 40, "near wall": 74})


# The angle of the V.

ANGLES = 45, 60, 90, 120
LOW = -0.17                                     # where only the stem is near, and the leg is well off


def angles():
    side = across(4, 1015)
    for angle in ANGLES:
        made = tile(cut(angle), hopton)
        half, wide = stem_wide(made) / 2, 0.36
        at = made.cut.at
        stem = float(at.x[0, at.edge[at.edge.shape[0] // 2, :at.edge.shape[1] // 2].argmax()])
        yield kit.figure(
            facing(seen(made, wide=side, tall=side * TILE[1] / TILE[0], high=TILE[1], up=UP), *TILE, LOW),
            profile(made, wide, LOW, height=146, over=0.05, deep=0.17, middle=stem, also=light_on(angle, UP, half, stem), margin_top=6),
            label=f"{angle}°", code=f"cut({angle})",
            caption={45: "For slate, whose edge will stand.", 60: "For marble and close limestone. What the letters here are cut at.",
                     90: "For limestone and sandstone, whose edge would crumble if it were keener.", 120: f"The far wall is nearly all lit and the near one still dark. With the lamp {90 - 120 // 2 - UP}° higher it would be lit too."}[angle])


def angle_table():
    rows = [(f"{angle}°", f"{0.5 / tan(radians(angle / 2)):.2f}", f"{sin(radians(UP + 90 - angle / 2)):.2f}", f"{max(0, sin(radians(UP - 90 + angle / 2))):.2f}",
             f"{lit_share(angle, UP):.0%}", f"{sin(radians(angle / 2)):.2f}") for angle in ANGLES]
    return kit.table(rows, heads=("V", "depth / width", "far wall", "near wall", "of it lit", "of the sky"), marked=1)


# Any mark, any work, any matter.

WORKS: dict[str, tuple[Work, Laid]] = {
    "cut(60)": (cut(60), bare),
    "sunk(0.05)": (sunk(0.05), bare),
    "raised(0.05)": (raised(0.05, 0.05), bare),
    "pressed(0.05)": (pressed(0.05), bare),
    "cut(60), gilt": (cut(60), gilt),
    "sunk(0.05), enamel": (sunk(0.05), enamel()),
}
MATTERS: dict[str, Matter] = {"limestone": limestone, "slate": slate, "oak": oak, "bronze": bronze, "silver": silver, "celadon": celadon}
ASIDE, CELL, APART = 142, (1.0, 0.82), 1.03


def crossing():
    small = letter("R", 0.6)

    def line(work: Work, laid: Laid):
        made = [worked(small, work, matter, laid, size=CELL, density=380, seed=3 + place) for place, matter in enumerate(MATTERS.values())]
        wide = APART * len(made)

        def things():
            return [each.body(position=((place - (len(made) - 1) / 2) * APART, 0, 0)) for place, each in enumerate(made)]
        return seen(things, wide=WIDE - ASIDE, tall=164, high=wide * 164 / (WIDE - ASIDE) / FILLS, up=UP + 3, said={"background": None})
    return column(
        row(box(width=ASIDE), *(text(name, classes="code", flex="1 1 0") for name in MATTERS)),
        *(row(text(name, classes="code", width=ASIDE, flex_shrink=0), line(*each)) for name, each in WORKS.items()), gap=5)


MARKS = {"R": R, "&": letter("&", 0.68), "8": letter("8", 0.68), "福": seal(0.72), "A mason's mark": mason(0.68), "A wedge sign": wedges(0.74)}
OF_MARKS = {"R": "Stem, hairline, bowl.", "&": "A wall for every way there is.", "8": "The light runs round it.", "福": "Strokes that taper: the V thins with them.",
            "A mason's mark": "Five straight strokes, five valleys.", "A wedge sign": "Drawn for a reed in clay, cut here with a chisel."}


def marks():
    for name, mark in MARKS.items():
        made = worked(mark, cut(60), slate if name in ("8", "&") else hopton, gilt if name == "8" else bare, size=(0.96, 0.96), density=440, every=2)
        yield kit.figure(seen(made, wide=across(6), tall=across(6), high=0.96, up=UP), label=name, caption=OF_MARKS[name])


# One depth tells every word.

def pictured(amount: np.ndarray, low: float = 0, high: float = 1):
    """An array as a grey picture, from one amount to another."""
    return drawn_as(image(np.clip((amount - low) / (high - low), 0, 1)))


def drawn_as(picture):
    def show(pen: Graphics):
        pen.image(picture, 0, 0, pen.width, pen.height)
    return canvas(show, height=128, flex_shrink=0)


def one_depth():
    made = tile(cut(60), slate, gilt)
    told, words = made.material, {}
    steps = [("Which way it faces", "normal_texture", "The body goes down and is white."), ("Colour", "color_texture", "Paint of a gold colour."),
             ("Metal", "metallic_texture", "What is hollow mirrors: one wall the lamp, and the other the dark side of the room."),
             ("Roughness", "roughness_texture", "Leaf is smoother than slate. What it mirrors draws together, and the lit walls of the bowl run from bright to dark.")]
    maps = [("The field", pictured(made.cut.at.edge, -0.08, 0.08), "how far from the edge"), ("Height", pictured(made.cut.heights, -0.09, 0), "cut(60)"),
            ("Facing", drawn_as(told.normal_texture.source), "normal_texture"), ("Open to the sky", pictured(made.cut.open), "into the colour"),
            ("Colour", drawn_as(told.color_texture.source), "color_texture"), ("Metal", drawn_as(told.metallic_texture.source), "metallic_texture"),
            ("Roughness", drawn_as(told.roughness_texture.source), "roughness_texture")]
    built = []
    for name, word, said in steps:
        words[word] = getattr(told, word)
        if word != "normal_texture":
            words[word.removesuffix("_texture")] = getattr(told, word.removesuffix("_texture"))
        built.append(kit.figure(seen(made._replace(material=material(**words)), wide=across(4), tall=across(4) * TILE[1] / TILE[0], high=TILE[1], up=UP, lux=6400),
                                label=name, code=word, caption=said))
    return (kit.comparison(*(column(show, text(name, classes="label"), text(code, classes="code"), gap=3) for name, show, code in maps)),
            kit.comparison(*built))


KEPT = 26.0, 5.0, 13.0                          # how fast each of red, green and blue is lost on its way through the enamel


WINDOW = {"Window": LightPanel("-3.4deg", "3.4deg", 6, 0.62, 0.74, "#f4f8ff", 220)}


def glass_over():
    """Things that have a top and a bottom: each is told its shine by the one and its colour by the other. They are seen from near by, so
    that a top which is flat has the edge of a window in it."""
    of = {"density": 480, "every": 2}
    thin, ran = (worked(seal(0.72), pressed(0.045), matter, size=(0.90, 0.90), **of) for matter in (dipped, celadon))
    dry, deep, both = (worked(Path.circle(0, 0, 0.40), sunburst, pickled, laid, size=(0.90, 0.90), **of)
                       for laid in (bare, enamel(KEPT), enamel(KEPT, 0.2)))
    pictures = [
        (thin, "A thin glaze", "dipped", "As thick on an edge as in a hollow. It shines as the clay lies, and is one colour."),
        (ran, "A glaze that ran", "celadon", "It drew itself nearly level. The shine is of its top, and the colour of how thick it is: grey green where it pooled, pale on an edge."),
        (dry, "Silver, cut in rays", "sunburst, pickled", "Pickled white for the glass. Forty V's from the middle, deeper as they go out."),
        (deep, "Enamel, by its depth", "enamel(KEPT)", "The top is flat and has one window in it. All there is of the rays is that the glass is deeper over them."),
        (both, "And by its floor", "enamel(KEPT, floor=0.2)", "With a fifth of which way the silver faces. That is what makes rays flash, and depth what makes them green."),
    ]
    near = {"position": (0, 0, 3.0), "fov": "16.4deg"}
    return [kit.figure(seen(made, wide=across(6), tall=across(6), high=0.9, up=UP + 8, eye=near, panels=WINDOW, white=20000, lux=5600), label=name, code=code, caption=said)
            for made, name, code, said in pictures]


def by_depth(pen: Graphics):
    """The colour that is left of white silver at each depth."""
    count = 90
    for step in range(count):
        color = image(encoded(linear("#dcdcd8") * np.exp(-2 * 0.09 * step / count * np.array(KEPT)))[None, None])
        pen.image(color, pen.width * step / count, 0, pen.width / count + 1, pen.height)


# The edge, and the tool.

WEAR = {0: "Sharp. Every wall starts at a line.", 0.05: "Handled. The line is a soft one.", 0.12: "Rounded. The lit wall fades into the face, and the serif is blunt.",
        0.25: "The serif has gone, and most of the hairline after it.", 0.40: "The hairline has gone. The stem is a dent that has kept its place and lost what drew it."}


def wearing():
    size, wide, high, line = letter("R", 1.0), 0.60, 0.46, -0.11
    corner = size.transformed((1, 0, 0, 1, 0.16, 0.38))
    whole = worked(corner, cut(60), hopton, size=(wide, high), density=900, every=2)
    stem, hair = depths(whole)
    for share, said in WEAR.items():
        made = worked(corner, worn(cut(60), round(share * stem, 4)), hopton, size=(wide, high), density=900, every=2)
        left, thin = depths(made)
        yield kit.figure(
            facing(seen(made, wide=across(5), tall=across(5) * high / wide, high=high, round_=-60, up=18, lux=6400), wide, high, line),
            profile(made, wide, line, height=92, over=0.02, deep=0.14),
            label=f"{share:.0%} of the stem's depth", code=f"worn(cut(60), {share * stem:.2g})",
            caption=f"{said} Left: {left / stem:.0%} of the stem, {thin / hair:.0%} of the hairline.")


def depths(made: Worked) -> tuple[float, float]:
    """How deep the stem is and how deep the top of the bowl, in the corner of the R that is worn."""
    at, heights = made.cut.at, -made.cut.heights
    return float(heights[(at.y < -0.1) & (np.abs(at.x + 0.10) < 0.12)].max()), float(np.percentile(heights[(np.abs(at.x - 0.15) < 0.03) & (at.y > 0.02)], 99.5))


TOOLS = {"The claw": (claw, limestone, "Teeth, dragged. How a face is brought down."), "The point": (point, limestone, "Pits and runs. How a block is roughed out."),
         "The flat": (flats, limestone, "A blow beside a blow."), "The matting punch": (punched, bronze, "Rings over rings. Metal keeps its marks under any lamp, since it mirrors."),
         "Rubbed": (rubbed, limestone, "With sand, and then a finer stone. What is left is the stone's own.")}


def tools():
    size = {"wide": across(5), "tall": across(5) * 0.5 / 0.9}
    for name, (work, matter, said) in TOOLS.items():
        made = worked(Path.circle(9, 9, 0.1), work, matter, size=(0.9, 0.5), density=560, every=2)
        low, high = photo(made, high=0.5, round_=-60, up=12, lux=14000, **size), photo(made, high=0.5, round_=-60, up=78, lux=5200, **size)
        yield kit.figure(shown(low), shown(high, margin_top=2), label=name, code=f"{spread(low):.2f} low, {spread(high):.2f} high", caption=said)


# Lit, and not displaced.

def two_ways():
    wide, high, large = 1.24, 0.90, 1000
    big = letter("R", 1.06 * large)
    placed = big.transformed((1, 0, 0, 1, wide * large / 2, high * large / 2))
    widest = 70
    deep = widest / tan(radians(30))
    relief = material("#d5c8ac", roughness=0.94, specular=0.3, relief_depth=-deep,
                      relief=texture(distance(placed, ("white", -widest), ("black", 0)), wide * large, high * large, density=0.7))
    made = worked(big.transformed((0.001, 0, 0, 0.001, 0, 0)), cut(60), hopton, size=(wide, high), density=500, every=2)
    plain = made._replace(material=material("#d5c8ac", roughness=0.94, specular=0.3, normal_texture=turned_map(ways(made.cut.heights, 500)[0])),
                          around=material("#d5c8ac", roughness=0.94))
    low = {"position": (0.0, -3.4, 0.62), "target": (0.02, -0.12, 0), "up": (0, 0, 1), "fov": "14.5deg"}

    def slab(**said):
        def things():
            return [cuboid(wide, high, 0.3, position=(0, 0, -0.151), material=material("#d5c8ac", roughness=0.94)), plane(wide, high, material=relief)]
        return seen(things, high=high, up=UP, **size, **said)
    size = {"wide": across(6), "tall": across(6) * high / wide}
    cloudy = {"lamps": [], "environment": None, "ambient_intensity": 900}
    return [
        kit.figure(slab(), label="relief=", code="relief=distance(R, …)", caption="The far wall is lit from top to bottom. No edge stands before it."),
        kit.figure(seen(plain, high=high, up=UP, **size), label="Cut", code="worked(R, cut(60), …)", caption="The near edge shades the foot of the far wall."),
        kit.figure(slab(eye=low, round_=-70), label="relief=, from the edge", caption="The rim runs straight on past the letter."),
        kit.figure(seen(plain, high=high, up=UP, eye=low, round_=-70, **size), label="Cut, from the edge",
                   caption="Each stroke that reaches the rim leaves its V in it."),
        kit.figure(seen(plain, high=high, said=cloudy, **size), label="Cut, no lamp", code="ambient_intensity=900",
                   caption="As deep as before, and gone. Light from all round comes to the bottom of a hollow whole."),
        kit.figure(seen(made, high=high, said=cloudy, **size), label="Its share of sky, painted", code="color_texture=…",
                   caption="The same light, and in the colour how much of the sky each place has over it."),
    ]


UNSEEN = ("Light does not go from wall to wall. Pale walls light one another, and what that comes to is worked into their colour. The shade in a hollow is in "
          "the colour too, so it dims the lamp as well as the sky, and the bright wall of a cut is a little duller than it would be. How deep a glaze "
          "or an enamel is, is a colour worked out for an eye straight before it, and does not change as one leans. The lamp of the bench is a spot, though what metal "
          "mirrors is a panel, since a panel's shadow is too coarse for a letter. No stone was ever stamped, nor oak filled with enamel, and a V of 60° would not "
          "stand in porous limestone: the crossing does what it is told.")


STUFF = {
    "slab": ("Inscription", "cut(60), marble, minium", "The Senate and People of Rome, red lead in what is finished. The last line is under way, and is below."),
    "slate": ("House number", "cut(80), slate, gilt", "One wall of the gold has the lamp in it. As the lamps go round it fades there, and the wall across from it lights."),
    "plaque": ("Plaque", "matted(raised(…)), bronze", "Hands have kept the letters bright. The ground, beaten with a ring, keeps its green."),
    "die": ("Die, piece, blank", "die(struck(…)), steel; struck(…), silver", "One field with two signs, turned over between them."),
    "tile": ("Tile", "pressed(0.034), celadon", "Good fortune, stamped before it was glazed. The glaze is deep where it pooled."),
    "medal": ("Medal", "sunburst, gold, enamel(…)", "Rays cut in the floor, and green glass stoned level over them."),
    "stencil": ("Stencil", "extrude(subtract(…))", "The lamp goes through, and lays the R on a card, where it moves as the lamp does."),
}


@sketch(size=(1440, 7700), capture_at=0.01, pixel_ratio=2)
def carved_marks():
    time = use_time()
    turn = computed(lambda: radians(-SWING * cos(tau * time() / LOOP)))
    row_of, chart = how_high(UP)
    maps, built = one_depth()
    sheet = kit.stage(
        box(lit(*bench().values(), camera(**EYE), turn=turn, width=WIDE, height=HIGH), flex_shrink=0),
        kit.comparison(*(column(text(name, classes="label"), text(code, classes="code"), text(said, classes="caption"), gap=3)
                         for name, code, said in STUFF.values()), gap=16),
        kit.section("One line, seven stages", *under_way(), note="ROMANVS as it stands on the slab, close to. Each letter is as far as the one before it was a while ago."),
        kit.section("What happens to the matter", kit.comparison(*map(done, deeds()), columns=4),
                    note="One letter, one lamp, eight works. Under each it is cut through along the red line, and drawn to the same scale."),
        kit.columns(
            kit.section("Which side the light comes from", compass(), note="A stroke that lies along the light has two walls alike, and no valley."),
            kit.section("Cut, or raised?", cut_or_raised(), by_stroke(), text(
                "How far apart the two walls of a stroke are, where 1 is the light on what faces it. Drawings are lit from the upper left by habit. That is along the "
                "leg of an R, the middle of an N and the right side of an A.", classes="caption")), spans=(5, 7)),
        kit.section("How high it stands", row_of, kit.columns(
            chart, column(kit.numeral(f"{lit_share(60, UP):.0%}", caption=f"of the far wall is lit when the lamp is {UP}° over the face and square to the stroke. The near edge shades "
                                      "the rest. The brightest and the darkest thing on the stone meet in one line, and that is what looks deep."), gap=8), spans=(8, 4)),
            note="A V of 60°. Low, it is black and white. From overhead both walls are half lit, and it is a grey letter on a white page."),
        kit.section("The angle of the V", kit.columns(kit.comparison(*angles()), column(angle_table(), text(
            f"The lamp is {UP}° up. A keener V is deeper and darker, and has less of the sky.", classes="caption"), gap=10), spans=(9, 3)),
            note="Lines of light over the stem, at one scale. In red, what they do not come to."),
        kit.section("Any work, any matter", crossing(), note="A row is one work and a column one matter. Each swap is one word.",
                    code="worked(R, cut(60), slate, gilt)"),
        kit.section("Any mark", kit.comparison(*marks()), note="One work, and six drawings."),
        kit.section("One depth tells every word", maps, built, note="Seven drawings of one field, and gilt slate made of them a word at a time."),
        kit.section("A top and a bottom", kit.comparison(*glass_over(), column(
            canvas(by_depth, height=34), kit.chart({name: glassy(rate) for name, rate in zip(("red", "green", "blue"), KEPT)}, x=(0, 0.09), y=(0, 1), height=150,
                                                   x_ticks=(0, 0.03, 0.06, 0.09), y_ticks=(0, 0.5, 1), names_at={"red": 0.052, "green": 0.06, "blue": 0.045}),
            text("What is left of each colour after going down so deep and up again. Nothing is mixed: green is only what is lost last.", classes="caption"),
            gap=8)),
            note="What is over a matter mirrors with its top and is coloured by how far down the matter lies."),
        kit.section("The edge goes first", kit.comparison(*wearing()), note="The top of the stem and the arch of the bowl, close to, under a lamp 18° up. A hairline goes before a stem."),
        kit.section("What the tool leaves", kit.comparison(*tools()),
                    note="Above under a lamp 12° up, below under one nearly overhead. The figures are how far the light in each picture strays from its mean."),
        kit.section("Lit, and not displaced", kit.comparison(*two_ways()), text(UNSEEN, classes="caption", max_width=1000),
                    note="The library's own relief beside a body that goes down. One outline, one lamp."),
        title="Carved marks",
        subtitle="A letter is one drawing. What a tool does along its edge, and what light then finds there, is everything else.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".figure_number", font_size=30, font_weight=700, letter_spacing=-1, color=INK),
            rule(".compass", display="grid", grid_template_columns="repeat(3, 1fr)", gap=(10, 8)),
            rule(".side", font_size=11, color=kit.PALETTE.ash),
            rule(".best", color=RED, font_weight=700),
        ],
    )
    album.cache_clear()
    return sheet


def glassy(rate: float):
    return lambda deep: float(np.exp(-2 * deep * rate))
