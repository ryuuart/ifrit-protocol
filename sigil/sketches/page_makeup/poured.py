"""Through a shape: a coin that rolls over three columns, a whale that is the room and a whale that is in the way, and a line along its back."""

from collections import Counter
from functools import cache
from math import cos, degrees, pi, sin

from page_makeup import whale
from page_makeup.passages import PASSAGES
from page_makeup.spread import FACE, INK, RED
from sigil import Graphics, Path, kit, paths, shapes
from sigil.elements import Element, box, canvas, rule, text
from sigil.motion import keyframes, sine
from sigil.plot import dots
from sigil.signals import computed
from sigil.text import Flow, hyphenate, layout

COIN, RIM = 78, "REPUBLICA DEL ECUADOR: QUITO \u00b7 "        # its radius, and what the round border of it bears
ROLLS = 34.0                                            # seconds until the coin is back
OVER_THE_BACK = [(12, 40), (52, 12), (130, 5), (240, 3), (350, 6), (450, 12), (530, 8), (600, 26), (680, 60), (756, 94)]
COLUMNS, WIDTH, DEEP = 3, 852, 17 * 18
PAPER = kit.PALETTE.background

VERSES = hyphenate(" \u00b6 ".join([*PASSAGES["hymn"], *PASSAGES["sermon"]]))
SAYING = "He is, without doubt, the largest inhabitant of the globe"
LONG, HIGH = 852, 372                                   # the poured whale, and the room it swims in

STYLESHEET = [
    rule(".over_columns", font_family=FACE, font_size=30, line_height="32px", letter_spacing=-0.4),
    rule(".coined", font_family=FACE, font_size=14, line_height="18px", lang="en-US", text_align="justify", hanging_marks={",.;": (0, 0.6), "-": (0, 0.5)},
         justification_limits=dict(word_spacing=(0.75, 1.4), letter_spacing=(-0.01, 0.03), horizontal_scale=(0.98, 1.02))),
]


@cache
def struck() -> tuple[Path, Path]:
    """What is raised on the coin about its middle, in ink and in the metal over it: three summits, a flame, a tower, a cock, the zodiac and its sun."""
    ink, metal = Path(), Path()
    inner = 0.7
    ground = Path.from_svg("M -66 60 L -66 24 L -50 4 L -42 -10 L -32 6 L -22 18 L -8 -8 L 0 -24 L 9 -8 L 22 16 L 34 2 L 42 -10 L 51 4 L 66 24 L 66 60 Z")
    disc = Path.circle(0, 0, 100 * inner - 6)
    ink.extend(paths.intersect(ground, disc))
    for crest in ("M -42 -10 L -32 6 L -36 3 L -41 8 L -46 2 L -50 4 Z", "M 0 -24 L 9 -8 L 5 -10 L 0 -5 L -4 -11 L -8 -8 Z", "M 42 -10 L 51 4 L 46 2 L 42 7 L 38 1 L 34 2 Z"):
        metal.extend(Path.from_svg(crest))
    ink.extend(Path.from_svg("M -42 -13 C -53 -17 -51 -27 -46 -32 C -46 -28 -45 -27 -43 -26 C -45 -33 -42 -40 -37 -44 C -38 -36 -31 -33 -31 -24 C -31 -17 -36 -13 -42 -13 Z"))
    ink.extend(Path.from_svg("M -5 -23 L -5 -40 L -7 -40 L -7 -48 L -4 -48 L -4 -45 L -1.5 -45 L -1.5 -48 L 1.5 -48 L 1.5 -45 L 4 -45 L 4 -48 L 7 -48 L 7 -40 L 5 -40 L 5 -23 Z"))
    ink.extend(Path.from_svg("M 41 -11 L 41 -16 C 34 -17 31 -23 31 -31 C 34 -28 36 -26 40 -26 C 44 -26 45 -29 45 -34 C 46 -38 50 -38 51 -35 L 55 -33 L 51 -32 C 51 -25 49 -18 44 -16 L 44 -11 Z"))
    for month in range(9):
        turn = -pi / 2 + (month - 4) * 0.3
        reach = 58 if month != 4 else 54
        if month == 4:
            ink.extend(shapes.star(12, inner_radius=0.55).transformed((8, 0, 0, 8, reach * cos(turn), reach * sin(turn))))
        else:
            ink.extend(Path.circle(reach * cos(turn), reach * sin(turn), 2.4 if month % 2 else 1.6))
    return ink, metal


def minted(pen: Graphics, radius: float, turn: float):
    """The coin in the middle of a square as wide as it, turned."""
    raised, over = struck()
    size = radius / COIN
    pen.translate(radius, radius)
    pen.rotate(turn)
    pen.scale(size)
    pen.no_stroke()
    pen.fill(INK)
    pen.circle(0, 0, COIN)
    pen.fill(PAPER)
    pen.circle(0, 0, COIN - 2.5)
    pen.fill(INK)
    for bead in range(72):
        pen.circle((COIN - 5.5) * cos(bead * pi / 36), (COIN - 5.5) * sin(bead * pi / 36), 1.1)
    # Once round: the letters are brought to the length of the circle they stand on.
    pen.text_on_path(lettering(), Path.circle(0, 0, COIN - 21), 0, text_length="100%")
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(1)
    pen.circle(0, 0, COIN - 24.5)
    pen.no_stroke()
    pen.scale((COIN - 25) / 66)
    pen.fill(INK)
    pen.path(raised)
    pen.fill(PAPER)
    pen.stroke(INK)
    pen.stroke_width(0.8)
    pen.path(over)


@cache
def lettering():
    return layout(RIM, font_family=FACE, font_size=13.5)


def coin(time) -> Element:
    """The columns with the coin in the way of them. It is a circle to them, and turns as far as it has rolled."""
    radius = COIN
    across = keyframes([(0, 0), (3, 0), (16, 1), (20, 1), (ROLLS, 0)], easing="ease-in-out")
    left = computed(lambda: 120 + (WIDTH - 2 * radius - 240) * across(time() % ROLLS))

    def draw(pen: Graphics):
        minted(pen, radius, (left() - WIDTH / 2 + radius) / radius)
    rolling = canvas(draw, position="absolute", left=left, top=64, width=2 * radius, height=2 * radius, wrap_flow="both", shape_outside="circle()", shape_margin=9)
    first, *rest = PASSAGES["doubloon"]
    head, opening = first[:first.index(".") + 1], first[first.index(".") + 2:]
    body = text(hyphenate("\n\t".join([opening, *rest])), classes="coined", tab_stops=[14], width=WIDTH, height=DEEP, column_count=COLUMNS, column_gap=24, column_fill="auto",
                text_overflow="ellipsis")
    return kit.figure(
        kit.well(box(text(head, classes="over_columns", text_wrap="balance", width=WIDTH), box(rolling, body, position="relative", width=WIDTH, height=DEEP), gap=18),
                 height=DEEP + 64 + 18 + 28, padding=14, place="start"),
        label="A coin that rolls through three columns", code='text(…, column_count=3), canvas(coin, wrap_flow="both", shape_outside="circle()", shape_margin=9)',
        caption="To the lines it is a circle, whichever way it is turned, so they are set again for where it is and never for how it is turned. "
                "Where what is left beside it holds no word, the line begins after it.")


def border() -> Element:
    """The coin by itself, large."""
    radius, long = 165, 2 * pi * (COIN - 21)
    return kit.figure(
        kit.well(canvas(lambda pen: minted(pen, radius, 0), width=2 * radius, height=2 * radius), height=DEEP + 64 + 18 + 28),
        label="The words round its border", code='pen.text_on_path(RIM, circle, 0, text_length="100%")',
        caption=f"One line, {lettering().width:.0f} px as it is set, brought to the {long:.0f} px of a closed path by the room between its letters. "
                f"Both are of the coin in the columns. Here it is drawn {radius / COIN:.1f} times as large.")


@cache
def shoal() -> tuple[Path, Path, float, float]:
    """The whale lying level, a line a little over its back that passes over the knuckles behind the hump, and how large it is."""
    (body, back), wide, high = whale.set_down((whale.whale(), shapes.curve(OVER_THE_BACK)), LONG / 934 * 1000)
    down = (HIGH - high) * 0.66
    return body.transformed((1, 0, 0, 1, 0, down)), back.transformed((1, 0, 0, 1, 0, down)), wide, high


def saying():
    return layout(SAYING, font_family=FACE, font_size=21, font_style="italic", font_variant_ligatures="none")


def room_of_words(time) -> tuple[Element, Element]:
    """The whale filled with words, a line along its back, and how far each letter of that is turned."""
    body, back, _, _ = shoal()
    # The open part of the page is what the whale covers, so what is cut out of the page is everything else.
    beside = paths.subtract(Path.rect(0, 0, LONG, HIGH), body)
    marks = [(at, at + 1, dict(color=kit.DARK.warm)) for at, letter in enumerate(VERSES) if letter == "\u00b6"]
    set_ = layout(VERSES, flow=Flow(LONG, HIGH).exclude(beside, 5), font_family=FACE, font_size=12.5, line_height="14px", text_align="justify", text_overflow="ellipsis",
                  lang="en-US", spans=marks, color=PAPER, justification_limits=dict(word_spacing=(0.7, 1.5), letter_spacing=(-0.01, 0.04)))
    line = saying()
    start = computed(lambda: sine(time(), 50, back.length() - line.width - 40, period=22))

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        pen.path(body)
        pen.fill(PAPER)
        pen.text(set_, 0, set_.baseline)

    def riding(pen: Graphics):
        pen.no_stroke()
        pen.fill(RED)
        pen.text_on_path(line, back, start())
    stretches = Counter(round(each.top) for each in set_.lines)
    rows, parted, most = len(stretches), sum(many > 1 for many in stretches.values()), max(stretches.values())
    poured = kit.figure(
        kit.well(box(canvas(draw, position="absolute", inset=0), canvas(riding, position="absolute", inset=0), position="relative", width=LONG, height=HIGH),
                 height=HIGH + 28, padding=14, place="start"),
        label="The outline as the room", code="Flow(…).exclude(subtract(page, whale), 5)",
        caption=f"Father Mapple\u2019s hymn and his sermon in {rows} lines, {parted} of them in two stretches or, at the most, {('two', 'three', 'four')[most - 2]}, where the outline is open more than once at one height. "
                "It begins in the fluke, which is the highest of it. A red mark is where a verse ended.")

    def climbs(at):
        return -degrees(back.point_at_length(at)[2])
    letters = [glyph for glyph in line.glyphs if not SAYING[glyph.character].isspace()]

    def turned():
        return [dots({at: climbs(at) for glyph in letters if (at := start() + glyph.x + glyph.advance / 2) <= back.length()}, radius=2.4, fill=RED)]
    chart = kit.figure(
        kit.chart([(at, climbs(at)) for at in range(0, int(back.length()), 4)], computed(turned), height=110, y_tick_format=lambda value: f"{value:g}\u00b0", y=(-40, 60), y_ticks=(-30, 0, 30, 60)),
        label="How far each letter is turned", code="pen.text_on_path(line, back, start)",
        caption="How steeply the line over the back climbs along its length, in px from the snout, and in red the letters of the line that rides it. Each has the turn of the place it is at.")
    return poured, chart


def in_the_way() -> Element:
    (body,), wide, high = whale.set_down((whale.whale(),), 330)
    words = text(VERSES.replace("\u00b6 ", ""), classes="coined", font_size=12.5, line_height="16px", width=412, height=11 * 16, column_count=1, text_overflow="ellipsis")
    fish = box(position="absolute", left=(412 - wide) / 2, top=36, width=wide, height=high, background=INK, border_shape=lambda w, h: body,
               wrap_flow="both", shape_outside="border-box", shape_margin=6)
    return kit.figure(
        kit.well(box(fish, words, position="relative", width=412, height=11 * 16), height=11 * 16 + 28, padding=14, place="start"),
        label="The same outline in the way", code='box(border_shape=whale, wrap_flow="both", shape_outside="border-box", shape_margin=6)',
        caption="One path is the picture, the obstacle and the room.")


def section(time) -> Element:
    poured, chart = room_of_words(time)
    return kit.section(
        "Through a shape",
        kit.columns(coin(time), border(), spans=(8, 4)),
        kit.columns(poured, box(in_the_way(), chart, gap=16), spans=(8, 4)),
        index=5, note="What is in the way of one text is the room of another")
