"""Type in foil: how small it holds, what is lost first, and one paragraph printed in four ways."""

from dataclasses import replace
from math import atan, cos, sin, tau

from sigil import Graphics, kit
from sigil.elements import Tree, box, canvas, grid, rule, span, text
from sigil.finishing import BLIND_EMBOSS, INK, SMOOTH, VARNISH, Stock, sheet
from sigil.scales import log
from sigil.signals import computed
from sigil.text import hyphenate
from sigil.world import camera, plane, rect_light, lumens, scene

from gilding_and_foil.artwork import BLACK, GILT, GLOSS, HAIRLINED, NIGHT, PAPER, PRESSED, ROMAN
from gilding_and_foil.flat import BARE, lit, low
from gilding_and_foil.look import INKED, stroked, words
from gilding_and_foil.measure import FOILED, POINT, ROUGH, closed

LADDER = [
    (72, "All is clean"), (52, "and bowls open,"), (38, "for a stroke is far wider"),
    (28, "than any valley in the grain,"), (20, "until the thins are as narrow as that. Then"),
    (14, "foil has nothing under it where a thin crosses a valley, and breaks."),
    (10, "Look at the bar of the e. On the smooth sheet it is whole, and on the rough one it comes and goes."),
    (8, "Most shops stamp nothing smaller than this. They ask for a face with stout thins, as this one has, and room between letters."),
    (6, "Here is a note or an imprint, which a smooth sheet will take, and on a rough one is a row of sparks that is read by those who know what it says."),
    (4.5, "A die can be etched as fine as this. Whether it can be stamped is for the sheet to say."),
]
HALF = 668
INKS = {GILT: FOILED, BLACK: replace(INK, struck=-0.8, pressed=0.5)}


def ladder(stock: Stock):
    """Sizes from display type down, at the size of life, and under them one word at four of the sizes under a glass."""
    high, close = 446, 5
    rungs = Tree(HALF, high, padding=(4, 12), gap=3, font_family=ROMAN, color=GILT)
    rungs.render([box(text(f"{size:g}", font_family="Helvetica Neue, sans-serif", font_size=9, color=BLACK, width=26, flex_shrink=0),
                      text(said, font_size=size * POINT, line_height=1.06, text_wrap_mode="nowrap"), flex_direction="row", align_items="baseline") for size, said in LADDER])
    near = Tree(HALF / close, 22, font_family=ROMAN, color=GILT, padding=(0, 3), flex_direction="row", justify_content="space-between", align_items="baseline")
    near.render([text("here", font_size=size * POINT, line_height=1.1) for size in (14, 10, 8, 6, 4.5)])
    return box(lit(sheet((rungs, INKS), stock=stock, density=2.5), HALF, high), lit(sheet((near, INKS), stock=stock, density=5), HALF / close, 22, close), gap=4)


SIZES = (4.5, 6, 8, 10, 14, 20, 28, 38, 52, 72)


def holds():
    """The share of letters e that kept their eye, for two faces on the rough sheet and on the smooth, and the smallest size each face can be trusted at."""
    counted = {"Iowan Old Style": [(size, closed(ROMAN, size, True)) for size in SIZES], "Didot": [(size, closed(HAIRLINED, size, True)) for size in SIZES],
               "either face, smooth": [(size, min(closed(face, size, False) for face in (ROMAN, HAIRLINED))) for size in (4.5, 10, 28, 72)]}

    def trusted(name: str) -> str:
        """The smallest size from which on nine in ten are whole."""
        good = None
        for size, share in reversed(counted[name]):
            if share < 0.9:
                break
            good = size
        return "at no size here" if good is None else f"{good:g} points and up"

    chart = kit.chart(counted, x=log((4.5, 72)), x_ticks={size: f"{size:g}" for size in SIZES}, y=(0, 1), y_ticks=(0, 0.5, 0.9, 1), y_tick_format=".0%",
                      marked="Iowan Old Style", height=214, names_at={"Iowan Old Style": 24, "Didot": 9, "either face, smooth": 12})
    rows = [("Iowan Old Style, rough", trusted("Iowan Old Style")), ("Didot, rough", trusted("Didot")), ("either, smooth", trusted("either face, smooth"))]
    return chart, kit.table(rows, heads=("nine eyes in ten are shut", ""), marked=0)


# What most shops ask of an author, in points: the smallest type and the thinnest line. They differ from one another.
ASKED = [("Ink, from raised type", "6", "½"), ("Foil", "8", "½"), ("Reversed out of either", "10", "1"), ("Varnish", "10", "1"), ("Pressed, with no ink", "10", "1")]


def asked():
    return kit.table(ASKED, heads=("in points", "type", "line"))


def close_to():
    """Seven pairs of letters at one scale: what a press does to an edge, to a hairline and to a counter."""
    # The sheet is seen a little larger than it is, for its edge has a grain of its own, and stays out of sight.
    close, high, over = 5.6, 150, 1.06
    squeezed = {"#5d594e": replace(INKS[BLACK], color="#5d594e"), "#060505": replace(INKS[BLACK], color="#0c0b09", struck=-0.5), NIGHT: replace(INK, color=NIGHT)}
    foil = {GILT: FOILED}
    wide = 190 / close

    def letters(said: str, size: float, face: str = ROMAN, ground: str | None = None, **style):
        page = Tree(wide, high / close, font_family=face, color=GILT, align_items="center", justify_content="center", padding_bottom=3.5, background=ground)
        page.render([text(said, font_size=size * POINT, line_height=1, **style)])
        return page

    cells = [
        ("Ink, and its rim", "text_stroke in a darker ink", letters("ag", 14, color="#5d594e", text_stroke="0.7px #060505"), squeezed, SMOOTH),
        ("Foil, with none", "struck=-0.35", letters("ag", 14), foil, SMOOTH),
        ("Reversed: ink creeps in", "stroked in the ink", letters("ag", 14, color=PAPER, ground=NIGHT, text_stroke=f"0.7px {NIGHT}"), squeezed, SMOOTH),
        ("Stout thins, rough", 'font_family="Iowan"', letters("ne", 14), foil, ROUGH),
        ("Hairlines, rough", 'font_family="Didot"', letters("ne", 14, HAIRLINED), foil, ROUGH),
        ("Counters, a little hot", "text_stroke=0.5px", letters("ea", 11, text_stroke=f"0.5px {GILT}"), foil, SMOOTH),
        ("Counters, too hot", "text_stroke=1.5px", letters("ea", 11, text_stroke=f"1.5px {GILT}"), foil, SMOOTH),
    ]
    def scale(pen: Graphics) -> None:
        # Four units are a millimetre.
        stroked(pen, INKED, 1)
        pen.line(0, 10, 8 * close * over, 10)
        for end in (0.5, 8 * close * over - 0.5):
            pen.line(end, 5, end, 10)
        words(pen, "2 mm", 8 * close * over + 7, 11, 10)

    pictures = [lit(sheet((page, finishes), stock=stock, density=5.6), wide, high / close, close, over=over) for _, _, page, finishes, stock in cells]
    pictures[0] = box(pictures[0], canvas(scale, position="absolute", left=8, bottom=6, width=90, height=14), position="relative")
    return grid(*(box(picture, text(name, classes="small"),
                      text(code, classes="code", font_size=10), gap=4) for picture, (name, code, *_) in zip(pictures, cells)),
                grid_template_columns=f"repeat({len(cells)}, 190px)", column_gap=5)


SAME = (" and the gold does not. This paragraph was set once, in 16 on 19, and is printed four ways, so its breaks and its spaces are the same. "
        "What differs is how it comes to be seen: by its colour, its shoulders, what it mirrors or the gloss it has.")
WAYS = [("Ink", BLACK, "seen from every side alike"), ("Pressed, with no ink", PRESSED, "seen by its shoulders, in a low light"),
        ("Foil, on a solid", GILT, "seen by what it mirrors"), ("Varnish, on a solid", GLOSS, "darker than the ink until the lamp is in it")]
SOLID = "#1a4a40"


def four_ways(clock):
    """One setting in four finishes on one sheet, before a long low lamp that goes up and down."""
    wide, high, size, measure = 1360, 318, 16 * POINT, 292
    across = wide / 4
    aside = (across - measure) / 2
    page = Tree(wide, high, font_family=ROMAN, font_size=size, line_height=19 / 16, font_variant_numeric="oldstyle-nums", hanging_punctuation="force-end", stylesheet=[
        rule(".part", position="absolute", top=0, height=high),
        rule(".set", text_align="justify", hyphenate_limit_chars="6 3 3", justification_limits=dict(word_spacing=(0.75, 1.5), letter_spacing=(-0.01, 0.02)))])
    said = span("P", initial_letter=2, font_weight=700), span("aper keeps still", font_variant_caps="all-small-caps", letter_spacing=1), hyphenate(SAME)
    page.render(box(
        box(classes="part", left=2 * across, width=2 * across, background=SOLID),
        *(box(text(*said, classes="set", color=color), classes="part", left=across * place + aside, width=measure, padding_top=16)
          for place, (_, color, _) in enumerate(WAYS)), position="relative", width=wide, height=high))
    finishes = {**INKS, PRESSED: replace(BLIND_EMBOSS, raised=2.6, bowed=0), GLOSS: replace(VARNISH, color="#030c0acc", bowed=0)}
    made = replace(sheet((page, finishes), stock=SMOOTH, density=2), clearcoat_roughness=0.09)
    away, before, bar = 16, 9, {"width": 24, "height": 0.5}

    def stands() -> tuple[float, float, float]:
        turn = 0.10 * sin(tau * clock() / 12)
        return 0, before * sin(turn), before * cos(turn)

    return box(
        scene(plane(wide / 100, high / 100, material=made, scale=1.003), rect_light(computed(stands), (0, 0, 0), intensity=lumens(900, before, **bar), **bar), low(),
              camera((0, 0, away), fov=2 * atan(high / 200 / away)), environment=BARE, tonemap="neutral", width=wide, height=high),
        grid(*(box(text(name, classes="small"), text(said, classes="caption"), padding_left=aside, gap=1) for name, _, said in WAYS), grid_template_columns="repeat(4, 1fr)"), gap=7)
