"""Paragraphs in gold foil, in ink, in shell gold, in varnish and with nothing but the press, all on one sheet.

A page of type is stamped from a die etched in metal, which is heated and pressed on a film
that carries a skin of metal. Each letter ends up at the foot of its own bite. A stroke is
held up by the grain it lies on: one that is thinner than a valley of the grain breaks over
it, so the hairlines go first, and a smooth sheet holds smaller type than a rough one. What
is squeezed out round a letter closes the small counters. Ink carried by raised type bites
in the same way and does not shine. A title in leaf lies on a ground that was raised for it.
Letters pushed up with nothing on them are seen by their shoulders alone, so they are large.

The text is set by the text engine and styled by class like any page. Each colour of the page
stands for a finish, and ``sheet((page, {GILT: FOIL, ...}))`` says which. The lamp is a long low
bar that goes up and down before the sheet, so it is mirrored in one or two lines at a time.
Foil that mirrors it is as light as paper, so the lines that are to burn lie on a solid of dark ink.

EDIT THESE FIRST
  LEAD, INKED, FOILED, ...: what the sheet says. The foil follows the words, and so it does in gilt().
  FINISHES: what each colour of the page is printed in.
  STOCK: the paper, whose ``tooth`` is where thin strokes break.
  lamp_at(), sheet_at(): where the lamp stands, and how the sheet is turned before it.
"""

from dataclasses import fields, replace
from math import atan, cos, degrees, radians, sin

from sigil import Gradient, Graphics, Path, fills, finishing, kit, sketch, use_time
from sigil.elements import Tree, box, canvas, grid, image, rule, span, text
from sigil.finishing import (
    BLIND_EMBOSS, BURNISHED_LEAF, CLAY, COTTON, FOIL, INK, MATT_LEAF, METALLIC_INK, RAISED_FOIL, SMOOTH, VARNISH, Finish, Stock, sheet,
)
from sigil.signals import Readable, computed
from sigil.text import hyphenate
from sigil.world import camera, directional_light, environment, lumens, material, plane, rect_light, scene

# A roman whose thin strokes are stout, with small capitals and old-style figures of its own, and one whose thins are hairlines.
FACE = "Iowan Old Style"
ROMAN = f"{FACE}, Charter, Georgia, serif"
HAIRLINED = "Didot, Bodoni 72, serif"

LEAD = ("Foil is metal, so it has no colour to show until it has something to mirror. Watch the lamp pass over the sheet: each line "
        "burns as it is reached, those above and below sink to brown, and the solid they lie on hardly changes, since dull ink "
        "scatters what falls on it, and sends the same to every eye.")
INKED = ("These words are ink. Type was locked up in the bed of a press, inked and driven into the sheet, so each letter lies at the "
         "foot of its own bite. A few words of the same column may be ", "in foil, which fades as it burns", " where the ink beside "
         "it does not. The small capitals and the figures, 1234567890, were cut for the face and are not others made small. "
         "The column is justified: its spaces give a little, a long word is broken at a syllable, a stop hangs in the margin, "
         "and both edges stand. Ink is seen by its colour, so it is seen in any light.")
FOILED = ("These words are foil. The page was etched in metal, heated, and pressed on a film that carries a skin of "
          "aluminium under a yellow lacquer. Where the die touched, the skin let go of the film and stayed on the sheet. "
          "A hairline has little to hold on to: on a rough sheet it breaks over every valley of the grain, and this one is smooth "
          "enough to hold it. The column is ragged, so its spaces are all one width and no word in it is broken. "
          "Turn the sheet, and it is read by its shine.")
WRITTEN = ("This is shell gold, which is leaf ground to powder, bound in gum and written with a pen. Its grains lie every way, so it "
           "glows a little all over, and no line of it flashes.")
LEAFED = ("The initial is leaf. It was laid over red clay on a raised ground and rubbed with a stone, so it alone is a mirror "
          "with a round edge. Where it shines, you can see each stroke of the stone.")
LAIN = ("Foil that burns is as light as pale paper, and is lost on it, so all that is to burn here lies on "
        "the dark. Ink is lost on the dark, and lies on the paper. Letters that were only pressed are seen by a low light from one side.")
PUSHED = "Pressed, and nothing else"
BOLD = "The paper keeps still and the gold does not"
CLEAR = "Varnish has no colour. It is only gloss."
REVERSED = ("These letters were left out of the solid, and what is seen is the sheet. Ink creeps in from every side, so "
            "reversed type is never set in a face with hairlines.")
SAME = ("This paragraph was set once and is printed four ways, so its breaks and its spaces are the same. What differs is how it comes to be "
        "seen: by its colour, by its shoulders, by what it mirrors, or by its gloss.")

GILT, LEAF, RAISED, SHELL, PRESSED, GLOSS = "#d9a520", "#f0b400", "#c98a10", "#b08d4a", "#cbbf9f", "#3f7a6d"
BLACK, SOLID, PAPER = "#1c1b18", "#1a4a40", COTTON.color

STOCK = replace(COTTON, tooth=0.3)
ROUGH = replace(COTTON, tooth=0.9)  # a sheet dried on a coarse felt, for what it does to small type
GRAINS = fills.turbulence(("#303030", 0.3), ("#d0d0d0", 0.7), type="fractalNoise", base_frequency=0.4, num_octaves=2, seed=5)
FINISHES = {
    GILT: replace(FOIL, roughness=0.15, reach=0.2),  # small type is pressed harder than a solid is, and breaks less
    LEAF: replace(BURNISHED_LEAF, leaf=70, seed=5, bowed=0.09),
    RAISED: replace(RAISED_FOIL, reach=0.25),
    SHELL: replace(METALLIC_INK, color="#c4902f", metallic=1, roughness=0.3, skin=GRAINS),
    PRESSED: replace(BLIND_EMBOSS, raised=3.2, bowed=0),
    GLOSS: replace(VARNISH, color="#030c0acc", bowed=0),
    BLACK: replace(INK, struck=-0.8, pressed=0.5),
}


@sketch(size=(1440, 2976), pixel_ratio=2, capture_at=0.8)
def paragraphs():
    time = use_time()
    return page(computed(lambda: lamp_at(time())), computed(lambda: sheet_at(time())))


def lamp_at(seconds: float) -> float:
    """How far above the middle of the sheet the lamp stands, in radians, seen from there."""
    return radians(27) * cos(0.45 * seconds)


def sheet_at(seconds: float) -> float:
    """How far to the right the sheet is turned, as a hand turns it to see it flash."""
    return radians(4) * sin(0.8 * seconds)


IMPORTS = """from math import cos, sin
from sigil import Graphics, kit, sketch, use_time
from sigil.finishing import FOIL, Stock, sheet
from sigil.signals import computed
from sigil.world import camera, lumens, plane, rect_light
"""


def gilt():
    page = Graphics(1110, 330)
    page.text("Change a word here and the foil follows, for the letters "
              "are set first and the paper is stamped after.",
              60, 104, width=990, font_size=53, line_height=1.45,
              font_family="Iowan Old Style", text_align="justify")
    dark, time = Stock("#1a4a40"), use_time()
    turn = computed(lambda: 0.47 * cos(0.45 * time()))
    lamp = rect_light(computed(lambda: (0, 6 * sin(turn()), 6 * cos(turn()))),
                      width=9, height=0.7,
                      intensity=lumens(900, 6, width=9, height=0.7))
    made = sheet((page, FOIL), stock=dark)
    return kit.studio(plane(5.55, 1.65, material=made), lamp,
                      camera((0, 0, 6), fov=0.273))


# The sheet. A point is two units, so that the grain is as fine beside the type as that of a sheet in the hand.

WIDE, HIGH = 1290, 840  # points
EDGE, GAP = 44, 22
BAND = 322              # where that of the lead ends, over the columns
PANEL = 870             # where the solid of ink begins
MEASURE = (PANEL - 2 * EDGE - 2 * GAP) / 3
BODY, LEADING = 15, 19.5
LARGE = 63              # of the line that is pressed and not printed


def pt(points: float) -> float:
    return 2 * points


STYLES = [
    rule(".sheet", position="relative", font_family=ROMAN, font_size=pt(BODY), line_height=LEADING / BODY, color=BLACK,
         font_variant_numeric="oldstyle-nums", hanging_punctuation="allow-end"),
    rule(".part", position="absolute"),
    rule(".head", font_variant_caps="all-small-caps", letter_spacing=pt(1.4), font_size=pt(15)),
    rule(".lead", font_size=pt(31), line_height=38 / 31),
    rule(".justified", text_align="justify", hyphenate_limit_chars="7 4 3",
         justification_limits=dict(word_spacing=(0.75, 1.5), letter_spacing=(-0.01, 0.02))),
    rule(".foil", color=GILT),
    rule(".written", color=SHELL, font_style="italic", font_size=pt(19), line_height=24 / 19),
    rule(".pressed", color=PRESSED, font_size=pt(LARGE), font_weight=700, line_height=1),
    rule(".bold", color=RAISED, font_size=pt(55), font_weight=700, line_height=58 / 55),
    rule(".gloss", color=GLOSS, font_size=pt(40), font_weight=700, line_height=44 / 40),
    rule(".reversed", color=PAPER),
    rule(".least", font_size=pt(13.5), line_height=16 / 13.5, font_variant_numeric="lining-nums tabular-nums"),
    rule(".ruled", border_top=(pt(0.5), "solid", BLACK), padding_top=pt(4), padding_bottom=pt(3.5)),
]

# What most shops ask of an author, in points: the smallest type and the thinnest line. They differ from one another.
ASKED = [("Ink, from raised type", "6", "½"), ("Foil", "8", "½"), ("Reversed out of either", "10", "1"), ("Varnish", "10", "1"),
         ("Pressed, with no ink", "10", "1")]


def artwork() -> Tree:
    """The page as an author hands it in: a colour for each finish."""
    page = Tree(pt(WIDE), pt(HIGH), stylesheet=STYLES)

    def part(left: float, top: float, width: float, *content):
        return box(*content, classes="part", left=pt(left), top=pt(top), width=pt(width))

    columns = [EDGE + place * (MEASURE + GAP) for place in range(3)]
    inside, room, below = PANEL + 36, WIDE - PANEL - 36 - EDGE, BAND + 24
    page.render(box(
        box(classes="part", left=0, top=0, width=pt(WIDE), height=pt(BAND), background=SOLID),
        box(classes="part", left=pt(PANEL), top=pt(BAND), width=pt(WIDE - PANEL), height=pt(HIGH - BAND), background=SOLID),
        part(EDGE, 38, PANEL - 2 * EDGE, text("Seven ways to print a word, on one sheet", classes="head foil")),
        part(EDGE, 70, PANEL - 2 * EDGE, text(
            span(LEAD[0], color=LEAF, initial_letter=3, font_weight=700), hyphenate(LEAD[1:]), classes="lead foil justified")),
        part(inside, 38, room, text("Varnish, on dull ink", classes="head foil")),
        part(inside, 68, room, text(CLEAR, classes="gloss", text_wrap="pretty")),
        part(inside, 224, room, text(BOLD, classes="bold")),
        part(inside, 480, room, text("Foil", classes="head foil"), text(FOILED, classes="foil", text_wrap="pretty")),
        part(inside, 724, room, text("Reversed", classes="head reversed"), text(REVERSED, classes="reversed", text_wrap="pretty")),
        part(columns[0], below, MEASURE, text("Ink", classes="head"),
             text(hyphenate(INKED[0]), span(hyphenate(INKED[1]), color=GILT), hyphenate(INKED[2]), classes="justified")),
        part(columns[1], below, MEASURE, text("Shell gold", classes="head"), text(WRITTEN, classes="written", text_wrap="pretty"),
             text("Leaf", classes="head", margin_top=pt(12)), text(LEAFED, text_wrap="pretty")),
        part(columns[2], below, MEASURE, text("Shops ask at least", classes="head"), grid(*(
            text(cell, classes="ruled", text_align="right" if place else "left")
            for row in [("In points", "type", "line"), *ASKED] for place, cell in enumerate(row)),
            grid_template_columns=f"1fr {pt(40)}px {pt(40)}px", classes="least"),
            text("Which ground", classes="head", margin_top=pt(12)), text(LAIN, text_wrap="pretty")),
        part(EDGE, 703, PANEL - EDGE, text(PUSHED, classes="pressed")),
        part(EDGE, 783, PANEL - 2 * EDGE, text(
            f"{FACE}, {BODY} on {LEADING:g} points, to a measure of {MEASURE / 12:.1f} picas. The line above is {LARGE} points: letters with no ink on them "
            f"are only their shoulders.", font_size=pt(11.5))),
        classes="sheet", width=pt(WIDE), height=pt(HIGH)))
    return page


SATIN = 0.09  # how rough the varnish is, so that the lamp is as tall in it as a line of display type


def printed(drawn: Tree):
    made = sheet((drawn, FINISHES), stock=STOCK, density=0.75)
    return replace(made, clearcoat_roughness=SATIN)


# The light: a long low bar before the sheet, a lamp low at the left for the grain, and a room for metal to mirror.

FAR, BEFORE = 16, 9  # how far off the eye and the lamp are, in hundreds of points


def bar(turn: Readable[float] | float, before: float, high: float, wide: float, light: float = 820, shadows: bool = False):
    def stands(at: float):
        return 0, before * sin(at), before * cos(at)

    return (
        rect_light(computed(lambda: stands(turn())) if callable(turn) else stands(turn), (0, 0, 0), width=wide, height=high,
                   intensity=lumens(light, before, width=wide, height=high)),
        directional_light((1, -0.75, -0.62), intensity=1450, angular_size="12deg", shadows=shadows),
    )


def room():
    """Behind the one who looks: a pale ceiling, a dim wall with four windows in it, and a dark floor."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#e6e0d4", 0), ("#8a8072", 0.3), ("#2c251e", 0.47), ("#120e0b", 1)]))
    pen.rect(0, 0, 1024, 512)
    for middle in (0, 1024):  # the two edges of a panorama are one place, straight behind
        with pen.layer(blur=5):
            pen.fill("#efe6d2")
            for left in (-118, -46, 24, 96):
                pen.rect(middle + left, 150, 26, 150)
    return environment(pen, intensity=850)


ROOM = room()
WELL = (1360, 900)


def held_up(made_of, turn: Readable[float], held: Readable[float]):
    margin = 0.3
    return scene(
        plane(WIDE / 100, HIGH / 100, material=made_of, rotation=computed(lambda: (0, held(), -0.012)), receive_shadow=False),
        plane(19, 13, position=(0, 0, -0.7), material=material("#cfc9bb", roughness=1, specular=0)),
        *bar(turn, BEFORE, 0.5, 24, light=1000, shadows=True), camera((0, 0, FAR), fov=2 * atan((HIGH / 200 + margin) / FAR)),
        environment=ROOM, tonemap="neutral", width=WELL[0], height=WELL[1])


def lit(made_of, wide: float, high: float, turn, close: float = 1.0):
    """A piece of a sheet, seen from so far that every part of it is lit alike."""
    return scene(plane(wide / 100, high / 100, material=made_of, scale=1.01), *bar(turn, 60, 14, 60),
                 camera((0, 0, 20), orthographic=high / 100), environment=ROOM, tonemap="neutral",
                 samples=4 if callable(turn) else 16, width=wide * close, height=high * close)


# The page around it.

STILL = radians(10)  # where the lamp is held for what is compared
STYLESHEET = [
    *kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".key", font_size=11.5, line_height=1.25),
]


def page(turn: Readable[float], held: Readable[float]):
    drawn = artwork()
    made = printed(drawn)
    return kit.stage(
        kit.section("One sheet, and all of it type", held_up(made, turn, held),
                    code="sheet((page, FINISHES), stock=STOCK)"),
        kit.columns(
            kit.section("The fewest lines", kit.listing(IMPORTS + "\n\n@sketch(size=(1110, 330))\n" + kit.source(gilt), font_size=10, line_height=1.5,
                                                        marked=("FOIL", "sheet", "rect_light")),
                        box(gilt(), height=165)),
            kit.section("The lamp", kit.numeral(computed(lambda: f"{abs(round(degrees(turn())))}°"), font_size=92),
                        text(computed(lambda: f"{'below' if turn() < 0 else 'above'} the middle of the sheet"), classes="caption"),
                        canvas(lambda pen: seen_from_the_side(pen, turn()), height=176),
                        text("What a line of foil sends to the eye is what stands where the line of sight is mirrored "
                             "to. When that is the lamp, the line burns.", classes="caption"),
                        grid(*(box(passed(degree), text(f"{degree}°".replace("-", "−"), classes="caption"), gap=3) for degree in (16, 0, -16)),
                             grid_template_columns="repeat(3, 101px)", column_gap=11),
                        code="rect_light(computed(…))"),
            kit.section("The artwork", proof(drawn), key(),
                        text("The page flat, on the lines it was set out on. A colour that is named is printed in its finish, and any other is "
                             f"plain ink. The paper is {as_written(COTTON, 'COTTON', STOCK)}, and the varnish {SATIN:g} rough.", classes="caption"), code="Tree(…, stylesheet=STYLES)"),
            spans=(5, 3, 4)),
        kit.columns(
            ladder(1, "Down to the smallest, on a smooth sheet", SMOOTH, "stock=SMOOTH"),
            ladder(2, "The same die, on a rough one", ROUGH, "replace(COTTON, tooth=0.9)"), spans=(6, 6)),
        kit.section("One paragraph, printed four ways", four_ways(turn), index=3,
                    note=f"20 on 26 points, to a measure of {WAY / 12:.1f} picas. A lamp passes all four at once.",
                    code='text(hyphenate(SAME), classes="justified", color=…)'),
        kit.columns(*figures()),
        kit.columns(
            kit.section("What the sheet wears, by the initial and by the varnish", kit.comparison(
                *(kit.figure(canvas(piece(made, name), height=104), code=name.replace("_", "_\u200b")) for name in WORN), columns=len(WORN)), index=8),
            kit.section("What it is not", text(LIMITS, classes="caption"), index=9), spans=(8, 4)),
        title="Paragraphs in foil",
        subtitle="The type is set first, as any page is. What it is printed with is said by colour, once, and the lamp shows it.",
        stylesheet=STYLESHEET)


LIMITS = ("A finish has one shoulder for every size of type, where an engraver cuts a finer one for small letters. Foil lies over a gap "
          "between two strokes only as far as the line round each letter that the author states. The grain is noise and not the scan of a "
          "sheet, so where a hairline breaks is chance, and how thin one must be to break is not. No letter throws a shadow on the next.")

WORN = ("color_texture", "metallic_texture", "roughness_texture", "normal_texture", "anisotropy_texture", "clearcoat_texture")


def piece(made, name: str):
    def draw(pen: Graphics) -> None:
        with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
            pen.scale(0.42)
            pen.image(getattr(made, name).source, -pt(PANEL + 24 if "clearcoat" in name else EDGE - 8), -pt(66), pt(WIDE), pt(HIGH))

    return draw


def passed(degree: float):
    """A word of foil and one of ink with the lamp at one place."""
    words = Tree(pt(101), pt(62), font_family=ROMAN, font_size=pt(25), color=GILT, align_items="center", justify_content="center")
    words.render([text("foil ", span("ink", color=BLACK))])
    return lit(sheet((words, FINISHES), stock=STOCK, density=1.3), 101, 62, radians(degree))


NAMES = {GILT: ("foil", "FOIL"), LEAF: ("burnished leaf", "BURNISHED_LEAF"), RAISED: ("raised foil", "RAISED_FOIL"),
         SHELL: ("shell gold", "METALLIC_INK"), PRESSED: ("pressed, no ink", "BLIND_EMBOSS"), GLOSS: ("varnish", "VARNISH"),
         BLACK: ("ink, from raised type", "INK")}


def as_written(ready: Finish | Stock, name: str, made: Finish | Stock) -> str:
    """How one finish or paper is made of a ready one, as code: only what it changes."""
    changed = [f"{field.name}={'GRAINS' if getattr(made, field.name) is GRAINS else repr(getattr(made, field.name))}"
               for field in fields(made) if getattr(made, field.name) != getattr(ready, field.name)]
    return f"replace({', '.join([name, *changed])})" if changed else name


def proof(drawn: Tree):
    """The page flat, in its own colours, and the lines it was set out on."""
    scale = 440 / pt(WIDE)

    def lines(pen: Graphics) -> None:
        pen.stroke(kit.PALETTE.warm)
        pen.stroke_width(0.5)
        for at in (EDGE, *(EDGE + place * (MEASURE + GAP) + side for place in range(3) for side in (0, MEASURE)), PANEL + 36, WIDE - EDGE):
            pen.line(pt(at) * scale, 0, pt(at) * scale, pen.height)
        for at in (38, 70, 322, 703):
            pen.line(0, pt(at) * scale, pen.width, pt(at) * scale)

    high = pt(HIGH) * scale
    return box(image(drawn, width=440, height=high, background=PAPER), canvas(lines, position="absolute", inset=0), position="relative", height=high)


def key():
    return grid(*(cell for color, finish in FINISHES.items() for cell in (
        box(background=color, width=12, height=12), text(NAMES[color][0], classes="key"),
        text(as_written(getattr(finishing, NAMES[color][1]), NAMES[color][1], finish), classes="code", font_size=9.2, line_height=1.3))),
        grid_template_columns="12px 116px 1fr", gap=(4, 8))


# From display type down.

LADDER = [
    (72, "Serifs bite clean"), (52, "and every bowl is open,"), (38, "for each stroke is far wider"),
    (28, "than any valley in the grain of a sheet,"), (20, "until the thins come down to that width. Then foil has"),
    (14, "nothing under it where a thin crosses a valley, and it breaks there, at a joint or a serif."),
    (10, "Look at the bar of the e. On the smooth sheet it is whole, and on the rough one it comes and goes from word to word."),
    (8, "Most shops stamp nothing smaller than this. They ask for a face with stout thins, as this one has, and room between letters."),
    (6, "Here is a note or an imprint, which a smooth sheet will take, and on a rough one is a row of sparks that can be read by those who know what it says."),
    (4.5, "A die can be etched as fine as this. Whether it can be stamped is for the sheet to say."),
]


def ladder(index: int, heading: str, stock, code: str):
    wide, high, close = 670, 352, 5
    rungs = Tree(pt(wide), pt(high), padding=(pt(12), pt(16)), gap=pt(5), font_family=ROMAN, color=GILT)
    rungs.render([box(
        text(f"{size:g}", font_family="Helvetica Neue, sans-serif", font_size=pt(9), color=BLACK, width=pt(26)),
        text(words, font_size=pt(size), line_height=1.08, text_wrap_mode="nowrap"), flex_direction="row", align_items="baseline")
        for size, words in LADDER])
    near = Tree(pt(wide / close), pt(17), font_family=ROMAN, color=GILT, padding=(0, pt(3)), flex_direction="row",
                justify_content="space-between", align_items="baseline")
    near.render([text("hairline", font_size=pt(size), line_height=1.4) for size in (10, 8, 6, 4.5)])
    finishes = {GILT: FOIL, BLACK: FINISHES[BLACK]}
    return kit.section(heading, lit(sheet((rungs, finishes), stock=stock, density=1.25), wide, high, STILL),
                       lit(sheet((near, finishes), stock=stock, density=3.5), wide / close, 17, STILL, close),
                       text("Sizes in points. Below, one word at 10, 8, 6 and 4.5 points, five times as large.", classes="caption"),
                       index=index, code=code)


# One paragraph, four ways.

WAY = 296
WAYS = [("Ink", BLACK), ("Pressed, with no ink", PRESSED), ("Foil, on a solid", GILT), ("Varnish, on a solid", GLOSS)]


def four_ways(turn: Readable[float]):
    wide, high, size = 1360, 188, 20
    across = wide / 4
    aside = (across - WAY) / 2
    strip = Tree(pt(wide), pt(high), font_family=ROMAN, font_size=pt(size), line_height=26 / size, hanging_punctuation="allow-end", stylesheet=STYLES)
    strip.render(box(
        box(classes="part", left=pt(2 * across), top=0, width=pt(2 * across), height=pt(high), background=SOLID),
        *(box(text(hyphenate(SAME), classes="justified", color=color), classes="part", left=pt(across * place + aside),
              top=pt(15), width=pt(WAY)) for place, (_, color) in enumerate(WAYS)),
        position="relative", width=pt(wide), height=pt(high)))
    made = replace(sheet((strip, {**FINISHES, PRESSED: replace(FINISHES[PRESSED], raised=2.6)}), stock=replace(STOCK, tooth=0.12), density=0.8),
                   clearcoat_roughness=SATIN)
    away = 16
    return box(
        scene(plane(wide / 100, high / 100, material=made, scale=1.003), *bar(computed(lambda: 0.3 * turn()), BEFORE, 0.5, 24, light=1000),
              camera((0, 0, away), fov=2 * atan(high / 200 / away)), environment=ROOM, tonemap="neutral", width=wide, height=high),
        grid(*(text(name, font_weight=500, font_size=12.5, padding_left=aside) for name, _ in WAYS), grid_template_columns="repeat(4, 1fr)", margin_top=8))


# Close to.


def close_to(index: int, heading: str, code: str, close: float, cells: list, note: str, high: float = 150):
    """Letters many times as large as they are, each on a piece of its own sheet, under its name."""
    wide = (325 - 4 * (len(cells) - 1)) // len(cells)
    shown = []
    for name, finish, stock, words in cells:
        letters = Tree(pt(wide / close), pt(high / close), font_family=ROMAN, color=GILT, align_items="center", justify_content="center")
        letters.render(words())
        shown.append(box(lit(sheet((letters, finish), stock=stock, density=min(1.2 * close / 2, 8)), wide / close, high / close, STILL, close),
                         text(name, font_weight=500, font_size=12.5), gap=7))
    return kit.section(heading, grid(*shown, grid_template_columns=f"repeat({len(cells)}, {wide}px)", column_gap=4), text(note, classes="caption"),
                       index=index, code=code)


def figures():
    squeezed = {"#34322c": FINISHES[BLACK], "#0a0908": replace(FINISHES[BLACK], struck=-0.5)}
    foil = {GILT: FINISHES[GILT]}

    def set_in(words: str, size: float, **said):
        return lambda: text(words, font_size=pt(size), **said)

    yield close_to(4, "The bite", "font_size=pt(24)", 5, [
        (f"ink, struck {FINISHES[BLACK].struck:g}".replace("-", "−"), squeezed, STOCK, set_in("ag", 24, color="#34322c", text_stroke="1px #0a0908")),
        (f"foil, struck {FINISHES[GILT].struck:g}".replace("-", "−"), foil, STOCK, set_in("ag", 24))],
        "Raised type squeezes its ink outward, so the rim is darker and the letter fatter than the metal. Foil stays where the die was.")
    yield close_to(5, "Hairlines go first", 'font_family="Didot"', 6.4, [
        ("Iowan Old Style", foil, ROUGH, set_in("nea", 14)), ("Didot", foil, ROUGH, set_in("nea", 14, font_family=HAIRLINED))],
        "Both are 14 points, on the rough sheet. A stroke is held up by the peaks of the grain under it, and a hairline finds few.")
    yield close_to(6, "Counters close", 'text_stroke="0.8px …"', 12, [
        (name, foil, SMOOTH, set_in("ea", 6, text_stroke=f"{gain}px {GILT}" if gain else "none"))
        for name, gain in (("no gain", 0), ("0.2 points", 0.8), ("0.4 points", 1.6))],
        "At 6 points on a smooth sheet nothing breaks. Too much heat or pressure lays the foil past the die, and the eyes of the letters fill.")
    yield close_to(7, "An initial in leaf", "leaf=30", 1.6, [
        (name, {GILT: finish}, STOCK, set_in("R", 74, font_weight=700)) for name, finish in (
            ("red clay", CLAY), ("laid", replace(MATT_LEAF, leaf=30, seed=2)), ("burnished", replace(BURNISHED_LEAF, leaf=30, seed=2)))],
        "Clay is built up under the letter, leaf is laid over it in squares, and a stone rubs it until it mirrors.")


def seen_from_the_side(pen: Graphics, turn: float) -> None:
    """The sheet on edge, the eye before it and the lamp between, and the line of foil that is mirrored into the lamp."""
    left, middle, unit = 14, 88, 17
    alight = BEFORE * sin(turn) * FAR / (FAR + BEFORE * cos(turn))
    lamp = (left + unit * BEFORE * cos(turn), middle - unit * BEFORE * sin(turn))
    eye, at = (left + unit * FAR, middle), (left, middle - unit * alight)
    pen.stroke(kit.PALETTE.sky)
    pen.stroke_width(1)
    pen.line(*eye, *at)
    pen.stroke(kit.PALETTE.warm)
    pen.stroke_width(2)
    pen.line(*at, *lamp)
    pen.stroke(kit.PALETTE.figure)
    pen.stroke_width(3)
    pen.line(left, middle - unit * HIGH / 200, left, middle + unit * HIGH / 200)
    pen.stroke(kit.PALETTE.warm)
    pen.stroke_width(5)
    pen.line(lamp[0] - 6 * sin(turn), lamp[1] - 6 * cos(turn), lamp[0] + 6 * sin(turn), lamp[1] + 6 * cos(turn))
    pen.no_stroke()
    pen.circle(*at, 4)
    pen.fill(kit.PALETTE.figure)
    pen.circle(*eye, 3.5)
    pen.text_style(font_size=10.5)
    pen.text("sheet", left + 8, middle + unit * HIGH / 200)
    pen.text("eye", eye[0] - 8, eye[1] + 17)
    pen.fill(kit.PALETTE.warm)
    pen.text("lamp", lamp[0] + 10, lamp[1] + 4)
