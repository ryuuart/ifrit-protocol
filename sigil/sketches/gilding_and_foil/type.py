"""Type in foil: how small it holds, what is lost first, and one paragraph printed in four ways."""

from dataclasses import replace
from math import atan, cos, sin, tau

import numpy as np

from sigil import Graphics, kit
from sigil.elements import Tree, box, canvas, grid, rule, span, text
from sigil.finishing import BLIND_EMBOSS, INK, SMOOTH, VARNISH, Finish, Stock, sheet
from sigil.plot import area, line
from sigil.scales import log
from sigil.signals import computed
from sigil.text import hyphenate
from sigil.world import camera, plane, rect_light, lumens, scene

from gilding_and_foil.artwork import BLACK, GILT, GLOSS, HAIRLINED, NIGHT, PAPER, PRESSED, ROMAN
from gilding_and_foil.flat import BARE, lit, low
from gilding_and_foil.look import INKED, RED, stroked, words
from gilding_and_foil.measure import FOILED, PLACES, POINT, ROUGH, broken

LADDER = [
    (72, "All is clean"), (52, "and bowls open,"), (38, "for a stroke is far wider"),
    (28, "than any valley in the grain,"), (20, "until the thins are as narrow as that. Then"),
    (14, "foil has nothing under it where a thin crosses a valley, and breaks."),
    (10, "Look at the bar of the e. On the smooth sheet it is whole, and on the rough one it comes and goes."),
    (8, "A printer may ask for no smaller than this, for a face with stout thins, as this one has, and for room between the letters."),
    (6, "Here is a note or an imprint, which a smooth sheet will take, and on a rough one is a row of sparks that is read by those who know what it says."),
    (4.5, "A die can be etched as fine as this. Whether it can be stamped is for the sheet to say."),
]
HALF = 668
INKS = {GILT: FOILED, BLACK: replace(INK, struck=-0.8, pressed=0.5)}


def finer_for(stock: Stock) -> tuple[int, Finish]:
    """How many times as fine the units of a sheet are that is seen under a glass, and the foil for it.

    A struck edge is as wide in units whatever the drawing is, and its height has 256 levels, which are seen as steps when it is magnified. In finer units
    they are not. A rough sheet keeps its own, for its grain is so many of them, and hides any step."""
    return (1, FOILED) if stock is ROUGH else (3, replace(FOILED, struck=-0.7, bowed=0, skin=None))


def ladder(stock: Stock):
    """Sizes from display type down, at the size of life, and under them one word at four of the sizes under a glass."""
    high, close = 446, 5
    rungs = Tree(HALF, high, padding=(4, 12), gap=3, font_family=ROMAN, color=GILT)
    rungs.render([box(text(f"{size:g}", font_family="Helvetica Neue, sans-serif", font_size=9, color=BLACK, width=26, flex_shrink=0),
                      text(said, font_size=size * POINT, line_height=1.06, text_wrap_mode="nowrap"), flex_direction="row", align_items="baseline") for size, said in LADDER])
    by, foil = finer_for(stock)
    wide, tall = by * HALF / close, by * 22
    near = Tree(wide, tall, font_family=ROMAN, color=GILT, padding=(0, 3 * by), flex_direction="row", justify_content="space-between", align_items="baseline")
    near.render([text("here", font_size=size * POINT * by, line_height=1.1) for size in (14, 10, 8, 6, 4.5)])
    return box(lit(sheet((rungs, INKS), stock=stock, density=2.5), HALF, high), lit(sheet((near, {GILT: foil}), stock=stock, density=5 / by), wide, tall, close / by), gap=4)


SIZES = (4.5, 6, 8, 10, 14, 20, 28, 38, 52, 72)
FACES = {"Iowan Old Style": ROMAN, "Didot": HAIRLINED}
NICK = 1 / 20                           # of the way round the eye of a letter: a break that is no longer is taken for a nick


def holds():
    """How long the longest break round the eye of an e is, by size, and the size from which on it is no more than a nick."""
    # At each size a few hundred letters are counted in each of four places on the grain, and the line is through all of them together.
    counted = {name: {size: [broken(face, size, True, place) for place in PLACES] for size in SIZES} for name, face in FACES.items()}
    mean = {name: [(size, float(np.mean(found))) for size, found in sizes.items()] for name, sizes in counted.items()}
    worst = {name: [(size, float(np.quantile(found, 0.9))) for size, found in sizes.items()] for name, sizes in counted.items()}
    smooth = max(float(broken(face, size, False, (0, 0)).max()) for face in FACES.values() for size in (4.5, 10, 28))

    def trusted(name: str) -> str:
        """The smallest size from which on nine letters in ten have a nick at most, in every one of the four counts."""
        good = None
        for size in reversed(SIZES):
            if max(float(np.quantile(each, 0.9)) for each in counted[name][size]) > NICK:
                break
            good = size
        return "at no size here" if good is None else f"{good:g} points and up"

    chart = kit.chart(mean, area(worst["Iowan Old Style"], fill=RED + "1c"), line(worst["Didot"], stroke=INKED, stroke_width=1, stroke_dasharray=(2, 3)), x=log((4.5, 72)), x_ticks={size: f"{size:g}" for size in SIZES}, y=(0, 0.16), y_ticks=(0, 0.05, 0.10, 0.15), y_tick_format=".0%",
                      marked="Iowan Old Style", height=214, names_at={"Iowan Old Style": 4.9, "Didot": 26})
    rows = [(f"{name}, rough", trusted(name)) for name in FACES] + [("either, smooth", "4.5 points and up" if smooth <= NICK else "at no size here")]
    return chart, kit.table(rows, heads=("nine in ten have a nick at most", ""), marked=0)


# As two printers have it in the guides they publish, in points: the smallest type and the thinnest line.
ASKED = [("Ink, from raised type", "6", "¼"), ("Left out of that ink", "12", ""), ("Foil", "8", "¼"), ("Left out of foil", "10", ""), ("Varnish on one place", "10", "1")]
ASKERS = "Ink and foil as Boxcar Press asks, and varnish as 4over4 does, in the guides they publish for those who send them work. Others ask for more: half a point for a line in foil is common."


def asked():
    return kit.table(ASKED, heads=("in points", "type", "line"))


def close_to():
    """Eight pairs of letters at one scale: what a press does to an edge, to a hairline and to a counter."""
    # The sheet is seen a little larger than it is, for its edge has a grain of its own, and stays out of sight.
    across, close, high, over = 165, 5.6, 150, 1.06
    foil, plain = {GILT: finer_for(SMOOTH)[1]}, {GILT: FOILED}
    inks = {"#5d594e": replace(INKS[BLACK], color="#5d594e"), "#060505": replace(INKS[BLACK], color="#0c0b09", struck=-0.5), NIGHT: replace(INK, color=NIGHT)}

    def shown(said: str, size: float, finishes, stock: Stock = SMOOTH, face: str = ROMAN, color: str = GILT, ground: str | None = None, stroke: str = "none"):
        by, _ = finer_for(stock)
        wide, tall = by * across / close, by * high / close
        page = Tree(wide, tall, font_family=face, color=color, align_items="center", justify_content="center", padding_bottom=3.5 * by, background=ground)
        page.render([text(said, font_size=size * POINT * by, line_height=1, text_stroke=stroke)])
        return lit(sheet((page, finishes), stock=stock, density=5.6 / by), wide, tall, close / by, over=over)

    cells = [
        ("Ink, and its rim", 'text_stroke="{stroke}"', "ag", 14, inks, dict(color="#5d594e", stroke="2.1px #060505")),
        ("Foil, with none", "struck=-0.7", "ag", 14, foil, {}),
        ("Reversed: ink creeps in", 'text_stroke="{stroke}"', "ag", 14, inks, dict(color=PAPER, ground=NIGHT, stroke=f"2.1px {NIGHT}")),
        ("Stout thins, rough", 'font_family="Iowan Old Style"', "ne", 14, plain, dict(stock=ROUGH)),
        ("Hairlines, rough", 'font_family="Didot"', "ne", 14, plain, dict(stock=ROUGH, face=HAIRLINED)),
        ("Counters, clean", 'text_stroke="none"', "ea", 11, foil, {}),
        ("Counters, a little hot", 'text_stroke="{stroke}"', "ea", 11, foil, dict(stroke=f"1.5px {GILT}")),
        ("Counters, too hot", 'text_stroke="{stroke}"', "ea", 11, foil, dict(stroke=f"4.5px {GILT}")),
    ]

    def scale(pen: Graphics) -> None:
        # Four units are a millimetre.
        stroked(pen, INKED, 1)
        pen.line(0, 10, 8 * close * over, 10)
        for end in (0.5, 8 * close * over - 0.5):
            pen.line(end, 5, end, 10)
        words(pen, "2 mm", 8 * close * over + 7, 11, 10)

    pictures = [shown(said, size, finishes, **how) for _, _, said, size, finishes, how in cells]
    pictures[0] = box(pictures[0], canvas(scale, position="absolute", left=8, bottom=6, width=90, height=14), position="relative")
    return grid(*(box(picture, text(name, classes="small"), text(code.format(stroke=how.get("stroke")), classes="code", font_size=9.2), gap=4)
                  for picture, (name, code, _, _, _, how) in zip(pictures, cells)), grid_template_columns=f"repeat({len(cells)}, {across}px)", column_gap=(1360 - len(cells) * across) / (len(cells) - 1))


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
