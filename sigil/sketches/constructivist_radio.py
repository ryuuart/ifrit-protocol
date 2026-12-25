"""A radio broadside in two inks: letters ruled on a grid, a lattice mast that sends rings, a screened horn, a street.

The sheet is three plates, each printed once. The line plate holds what is
cut solid, the tone plate what is a photograph, broken into dots of black
ink as it prints, and the red plate goes under both, laid a little off
them. So a black dot over the red is both inks, a letter left out of the
red is bare paper, and the mast turns from black to paper where it crosses
the black panel.

The letters are drawn for this sheet, each an outline on a grid ten high,
and a word is stretched over four corners: the call to listen grows as it
leaves the horn. The print holds still, and the light on the folded paper
drifts very slowly.

EDIT THESE FIRST
  PAPER, BLACK, RED — the stock and the two inks.
  PITCH, MISFIT — how far one dot of the screen is from the next, and how far off the red plate was laid.
  RADII, LEAN, BEAMS — the mast's rings from the foot up, how far round a beam goes between two, how many each way.
  WAVE — where the needle of the dial stands, in metres.
"""

from math import atan2, log, tau
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Path, sketch
from sigil.color import rgba
from sigil.compositor import shader, solid, stack
from sigil.geometry import Transform

SIZE = WIDTH, HEIGHT = 900, 1260
PAPER, BLACK, RED = "#e2d1a6", "#1f1e1a", "#c02c1a"
INK, BARE = "#000", "#fff"  # On a plate: all the ink there is, and none.
PITCH, MISFIT = 3.6, (1.1, -0.7)
RISE = -0.2016  # How far the title, the bars and the street climb for each unit across.
FOOT, HEAD = np.array([(150, 1004), (596, 260)])  # The mast's axis.
RADII, LEAN, BEAMS = (138, 110, 87, 67, 49, 32, 17), 0.64, 20
HORN, THROAT, TILT = (302, 698), (271, 725), 0.29
BELL_SIZE = 225, 163
HOUSES = 150, 98, 160, 118, 146, 124, 100, 80  # How tall each is, from the nearest.
WAVE = 900
LIGHT_SPEED = 299_792  # Kilometres a second, which is also metres times kilocycles.

# The light on the horn's flank, from its upper edge to its under side.
FLANK = [("hsl(0 0% 92%)", 0), ("hsl(0 0% 55%)", 0.35), ("hsl(0 0% 12%)", 0.8), ("hsl(0 0% 30%)", 1)]
NECK = (96, 806), 26  # The end of the horn's flank, where the neck takes over, and how thick it is there.
PROGRAMME = 690, 185, 168, 181  # The column of the hours on the panel: its left, its top, and how wide and tall.
PANEL = (548, 208.6), (858, 146), (858, 338), (548, 512)
CLIMB = atan2(RISE, 1)
UP = (HEAD - FOOT) / np.hypot(*(HEAD - FOOT))
ACROSS = np.array([-UP[1], UP[0]])
# The corners of the word beside the mast, which lies along it.
ANTENNA = [FOOT + up * UP - off * ACROSS for up, off in ((548, 114), (790, 74), (790, 50), (548, 80))]

# ---------------------------------------------------------------------------------------------------- the letters

# How wide each is, and its outline with its counters, on a grid ten high. A foot or a breve goes beyond.
LETTERS = {
    "А": (9.6, "M2.7 0H6.9L9.6 10H6.5L6.1 8.2H3.5L3.1 10H0Z M4.8 2.4L4 6H5.6Z"),
    "В": (7.8, "M0 0H6.1L7.4 1.3V3.8L6.4 4.9L7.8 6.2V8.6L6.4 10H0Z M3 2.1V3.9H4.1L4.5 3.5V2.5L4.1 2.1Z "
               "M3 5.9V7.9H4.3L4.8 7.4V6.4L4.3 5.9Z"),
    "Г": (6.4, "M0 0H6.4V2.6H3V10H0Z"),
    "Д": (10, "M2.6 0H8.9V7.7H10V12H7.4V10H2.6V12H0V7.7H1Z M4.9 2.3L3.9 7.7H5.9V2.3Z"),
    "Е": (6.6, "M0 0H6.6V2.4H3V3.9H6.2V6.1H3V7.6H6.6V10H0Z"),
    "З": (7.4, "M1.5 0H5.9L7.4 1.5V3.9L6.4 5L7.4 6.1V8.5L5.9 10H1.5L0 8.5V6.6H3V7.1L3.5 7.7H4L4.5 7.2V6.6L4 6.1H2.2"
               "V3.9H4L4.5 3.4V2.8L4 2.3H3.5L3 2.9V3.4H0V1.5Z"),
    "И": (8.6, "M0 0H3V5L5.6 0H8.6V10H5.6V5L3 10H0Z"),
    "Й": (8.6, "M0 0H3V5L5.6 0H8.6V10H5.6V5L3 10H0Z M1.8 -2.8H3.6L4.1 -2.2H4.5L5 -2.8H6.8L5.8 -.8H2.8Z"),
    "К": (8.6, "M0 0H3V3.9L5.2 0H8.6L5.6 5L8.6 10H5.2L3 6.1V10H0Z"),
    "Л": (8.4, "M2 0H8.4V10H5.4V2.4H4.6L3.2 10H0Z"),
    "Н": (8.4, "M0 0H3V3.8H5.4V0H8.4V10H5.4V6.2H3V10H0Z"),
    "О": (8, "M1.5 0H6.5L8 1.5V8.5L6.5 10H1.5L0 8.5V1.5Z M3 2.9V7.1L3.6 7.7H4.4L5 7.1V2.9L4.4 2.3H3.6Z"),
    "Р": (7.8, "M0 0H6.3L7.8 1.5V5L6.3 6.5H3V10H0Z M3 2.3V4.3H4.3L4.8 3.8V2.8L4.3 2.3Z"),
    "С": (7.6, "M1.5 0H6.1L7.6 1.5V3.8H4.6V2.9L4 2.3H3.6L3 2.9V7.1L3.6 7.7H4L4.6 7.1V6.2H7.6V8.5L6.1 10H1.5L0 8.5"
               "V1.5Z"),
    "Т": (7.6, "M0 0H7.6V2.5H5.3V10H2.3V2.5H0Z"),
    "У": (8.4, "M0 0H3L4.4 4L5.5 0H8.4L5.6 8.8L4.4 10H.9V7.7H2.8L3.1 7Z"),
    "Ф": (10.4, "M1.5 1.2H3.7V0H6.7V1.2H8.9L10.4 2.7V6.5L8.9 8H6.7V10H3.7V8H1.5L0 6.5V2.7Z "
                "M3.7 3.5H3.2L2.8 3.9V5.3L3.2 5.7H3.7Z M6.7 3.5V5.7H7.2L7.6 5.3V3.9L7.2 3.5Z"),
    "Х": (8.8, "M0 0H3.2L4.4 2.9L5.6 0H8.8L6.3 5L8.8 10H5.6L4.4 7.1L3.2 10H0L2.5 5Z"),
    "Ш": (10.8, "M0 0H3V7.6H3.9V0H6.9V7.6H7.8V0H10.8V10H0Z"),
    "Э": (7.6, "M1.5 0H6.1L7.6 1.5V8.5L6.1 10H1.5L0 8.5V6.6H3V7.1L3.6 7.7H4L4.6 7.1V6.1H2.4V3.9H4.6V2.9L4 2.3H3.6"
               "L3 2.9V3.4H0V1.5Z"),
    "Я": (8, "M1.5 0H8V10H5V6.6H4.6L3.2 10H0L1.7 6.3L.2 5V1.5Z M5 2.3H3.6L3.1 2.8V3.8L3.6 4.3H5Z"),
    "0": (8, "M1.5 0H6.5L8 1.5V8.5L6.5 10H1.5L0 8.5V1.5Z M3 2.9V7.1L3.6 7.7H4.4L5 7.1V2.9L4.4 2.3H3.6Z"),
    "2": (7.4, "M1.5 0H5.9L7.4 1.5V4.4L3.9 7.6H7.4V10H0V7.4L4.4 3.4V2.8L3.9 2.3H3.5L3 2.8V3.6H0V1.5Z"),
    " ": (3, ""),
}
LETTER_GAP = 0.85


def onto(corners):
    """The function that lays a square one unit wide over four corners, clockwise from the top left, as a view does.

    A ``Transform`` keeps parallel lines parallel, and these corners do not: the letters stand larger at one end.
    """
    rows, sides = [], []
    for (u, v), (x, y) in zip(((0, 0), (1, 0), (1, 1), (0, 1)), corners):
        rows += [(u, v, 1, 0, 0, 0, -u * x, -v * x), (0, 0, 0, u, v, 1, -u * y, -v * y)]
        sides += [x, y]
    view = np.append(np.linalg.solve(rows, sides), 1).reshape(3, 3)

    def place(points):
        seen = np.column_stack([points, np.ones(len(points))]) @ view.T
        return seen[:, :2] / seen[:, 2:]
    return place


def lettering(words, *corners):
    """Words drawn from ``LETTERS``, the box of their capitals stretched over four corners."""
    outlines, across = [], 0
    for letter in words:
        width, outline = LETTERS[letter]
        outlines += [np.array(part.points()) + (across, 0) for part in Path.from_svg(outline).subpaths()]
        across += width + LETTER_GAP
    place = onto(corners)
    return Path.polygons([place(outline / (across - LETTER_GAP, 10)) for outline in outlines])


def climbing(left, top, width, height):
    """The four corners of a box that climbs along the sheet's one slope, its sides upright."""
    return ((left, top), (left + width, top + RISE * width), (left + width, top + RISE * width + height),
            (left, top + height))


# ----------------------------------------------------------------------------------------------------- the plates


class Plates(NamedTuple):
    """What the two inks are printed from: black that is cut solid, black that is screened, and red."""

    line: Graphics
    tone: Graphics
    red: Graphics


def shape(graphics, color, path):
    graphics.no_stroke()
    graphics.fill(color)
    graphics.fill_rule("evenodd")
    graphics.path(path)


def plane(graphics, color, *corners):
    shape(graphics, color, Path.polygon(corners))


def small(graphics, color, words, x, y, size, *, turn=0.0, spacing=0.08, align="left"):
    """A line of small condensed type set by hand: no letter stands quite true, and no two took the same ink."""
    with graphics.state():
        graphics.translate(x, y)
        graphics.rotate(turn)
        graphics.no_stroke()
        graphics.fill(color)
        graphics.text_style("Helvetica Neue, Arial Narrow", size, font_weight=700, font_stretch=0.75,
                            letter_spacing=spacing * size)
        setting = graphics.text_layout(words)
        chance = np.random.default_rng(int(x * 7 + y * 31))
        letters = []
        for glyph in setting.glyphs:
            along, down = chance.normal(0, (0.014, 0.02)) * size
            ink = (*rgba(color)[:3], chance.uniform(0.8, 1))
            resting = setting.rest(glyph)
            letters.append(resting._replace(fill=ink, transform=Transform.translate(along, down) @ resting.transform
                                            @ Transform.rotate(chance.normal(0, 0.012))))
        left = {"left": 0, "center": -setting.width / 2, "right": -setting.width}[align]
        graphics.glyphs(setting, letters, left, -setting.baseline)


def draw_title(plates):
    line, red = plates.line, plates.red
    small(line, INK, "ВОЗДУХ СТАНОВИТСЯ ГОЛОСОМ", 41, 59, 17)
    small(red, INK, "THE AIR BECOMES A VOICE", 41, 78, 13.4)
    shape(line, INK, lettering("РАДИО", *climbing(41, 165, 664, 118)))
    shape(red, INK, lettering("02", (735, 47), (858, 47), (858, 115), (735, 115)))
    plane(line, INK, *climbing(41, 296, 817, 19))
    plane(line, INK, *climbing(41, 326, 400, 30))
    small(line, BARE, "VOICE / WAVE / CITY", 53, 346, 17, turn=CLIMB, spacing=0.3)
    for x in range(41, 134, 23):
        plane(line, INK, (x, 368), (x + 13, 365.4), (x + 72, 411), (x + 59, 413.6))


def draw_programme(plates):
    """The black panel: the hours on the air, shared evenly between what is sent."""
    line = plates.line
    x, y, width, height = PROGRAMME
    left = x + 10
    # The rules the rings stop at: along the bar above, down beside the hours and under them.
    plane(line, BARE, *climbing(548, 213, 310, 1.8))
    plane(line, BARE, (x - 1.1, y), (x + 1.1, y), (x + 1.1, y + height), (x - 1.1, y + height))
    plane(line, BARE, *climbing(x - 1.1, y + height - 1.1, width + 2.2, 2.2))
    shape(line, BARE, lettering("ЭФИР", *climbing(left, 216, 146, 44)))
    kinds = "ЛИТЕРАТУРА", "МУЗЫКА", "КИНО"
    for row, kind in enumerate(kinds):
        y = 282 + 25 * row
        plane(line, BARE, *climbing(left, y, 146, 1))
        small(line, BARE, f"{6 + row * 18 // len(kinds):02}", left, y + 19, 17, turn=CLIMB)
        small(line, BARE, kind, left + 29, y + 19 + 29 * RISE, 17, turn=CLIMB)


# ------------------------------------------------------------------------------------------------------- the mast


def on_ring(stage, angles):
    """The places at some angles round one of the mast's rings, a row each."""
    middle, radius = FOOT + (HEAD - FOOT) * stage / (len(RADII) - 1), RADII[stage]
    return middle + np.outer(radius * np.cos(angles), ACROSS) - np.outer(0.24 * radius * np.sin(angles), UP)


def draw_mast(graphics, ink, bare):
    """Rings joined by straight beams that lean both ways, the near ones cased so that they pass over the far."""
    def beams(stage, near, lean):
        begin = np.arange(BEAMS) * tau / BEAMS
        begin = begin[(np.sin(begin) + np.sin(begin + lean) >= 0) == near]
        return np.stack([on_ring(stage, begin), on_ring(stage + 1, begin + lean)], axis=1)

    graphics.no_fill()
    graphics.stroke_linecap("butt")
    for near in (False, True):
        if near:  # The ladder up the middle stands behind them.
            rungs = FOOT + (HEAD - FOOT) * np.linspace(0, 1, 120)[:, None]
            graphics.stroke([(ink, 0.8)])
            graphics.lines(np.stack([rungs - 4 * ACROSS, rungs + 4 * ACROSS], axis=1))
            graphics.lines(np.array([(FOOT + side * ACROSS, HEAD + side * ACROSS) for side in (-4, 4)]))
        for stage in range(len(RADII) - 1):
            heavy = 1 - 0.08 * stage
            for lean in (LEAN, -LEAN):
                graphics.stroke([(ink, 2.7 * heavy), (bare, 4.6 * heavy)] if near else [(ink, 0.95 * heavy)])
                graphics.lines(beams(stage, near, lean))
        for stage, radius in enumerate(RADII):
            half = np.linspace(0, tau / 2, 48) + (0 if near else tau / 2)
            heavy = 1.4 + radius / 42
            graphics.stroke([(ink, heavy), (bare, heavy + 2.4)] if near else [(ink, 0.5 * heavy)])
            graphics.path(Path.polygon(on_ring(stage, half), closed=False))
    x, y = HEAD
    graphics.stroke([(ink, 2.4)])
    graphics.line(x, y, x + 25, y - 42)
    for up, wide in ((0.45, 15), (0.8, 9)):
        middle = x + 25 * up, y - 42 * up
        graphics.line(middle[0] - wide, middle[1] - 0.59 * wide, middle[0] + wide, middle[1] + 0.59 * wide)


def draw_antenna(line):
    """What it is, said along its side, and what it is made of, said at its foot."""
    shape(line, INK, lettering("АНТЕННА", *ANTENNA))
    rings, storeys = len(RADII), len(RADII) - 1
    facts = f"{2 * BEAMS * storeys} БАЛОК", "ВСЕ ПРЯМЫЕ", f"{rings} КОЛЕЦ", f"{storeys} ЯРУСОВ"
    for row, words in enumerate(facts):
        small(line, INK, words, 340, 942 + 17 * row, 14)


def draw_note(plates):
    """What the rings are."""
    plane(plates.red, INK, (41, 440), (49, 440), (49, 500), (41, 500))
    for row, words in enumerate(("ВОЛНА ИДЁТ", "ОТ БАШНИ", "ВО ВСЕ СТОРОНЫ")):
        small(plates.line, INK, words, 57, 454 + 22 * row, 19)


def clear_the_word(red):
    """Takes the red from round the word beside the mast, so that no ring runs through a letter."""
    with red.layer(blend_mode="destination-out"):
        red.fill(INK)
        red.stroke(INK)
        red.stroke_width(9)
        red.path(lettering("АНТЕННА", *ANTENNA))


def draw_rings(graphics, color, narrower=0.0):
    """What the mast sends: rings that stand farther apart and weaken as they go."""
    graphics.no_fill()
    graphics.stroke(color)
    for ring in range(11):
        radius = 42 * 1.255 ** ring
        graphics.stroke_width(9 * 0.83 ** ring + 0.5 - narrower)
        graphics.circle(*HEAD, radius)


# ----------------------------------------------------------------------------------------------- the horn's mount


def draw_mount(line):
    """The arm and the leg the horn stands on, each with a lit edge, and the bolts that hold them."""
    plane(line, INK, (45, 740), (195, 671), (241, 706), (84, 799))
    plane(line, INK, (45, 740), (84, 754), (70, 948), (30, 943))
    plane(line, INK, (24, 940), (74, 948), (112, 1004), (17, 1004))
    line.no_fill()
    line.stroke(BARE)
    line.stroke_width(1.6)
    line.lines([(52, 744, 195, 678), (54, 750, 40, 937), (27, 950, 73, 957)])
    line.no_stroke()
    line.fill(BARE)
    line.instances(Path.circle(0, 0, 1.9), [(63, 757), (76, 763), (74, 779), (59, 786), (52, 918), (64, 920),
                                            (34, 990), (54, 992), (74, 994), (94, 996)])


def draw_flank(plates):
    """The back of the horn beyond its rim: the metal draws in to a neck, which bends down into the leg."""
    line, tone, _ = plates
    turned = np.linspace(0, tau, 180, endpoint=False)
    ways = np.column_stack([np.cos(turned), np.sin(turned)])
    lean = np.array([(np.cos(TILT), -np.sin(TILT)), (np.sin(TILT), np.cos(TILT))])

    def farthest(middle, size):
        """The place of a leaning ellipse that is farthest each way."""
        across = ways @ lean.T * size
        return middle + (across / np.hypot(*across.T)[:, None] * size) @ lean

    # A skin stretched over the rim and the neck: each way, whichever of the two reaches farther.
    end, thick = NECK
    places = np.stack([farthest(HORN, BELL_SIZE), farthest(end, (thick, thick))])
    reach = (places * ways).sum(axis=2)
    skin = Path.polygon(places[reach.argmax(axis=0), np.arange(len(ways))])
    for graphics in plates:
        with graphics.layer(blend_mode="destination-out"):
            shape(graphics, INK, skin)
    shape(tone, Gradient.linear(70, 700, 190, 850, FLANK), skin)
    line.no_fill()
    line.stroke(INK)
    line.stroke_width(1.6)
    line.path(skin)
    x, y = end
    bend = Path.from_svg(f"M {x} {y} C {x - 22} {y + 18} {x - 38} {y + 20} {x - 39} {y + 56}")
    line.stroke([(INK, 2 * thick - 8), (BARE, 2 * thick - 4)])
    line.path(bend)
    line.stroke([(BARE, 2.2)])
    line.path(bend.transformed((1, 0, 0, 1, -9, -7)))


# ----------------------------------------------------------------------------------------------------- the street


def draw_house(plates, index, height):
    """One house of the row: its lit wall, its roof and its end, and three windows to a floor."""
    x, y = 46 * index, 121 - 7.8 * index
    height *= 1 - 0.047 * index
    top, right = y - height, x + 40
    outline = (x, y), (x, top), (x + 14, top - 8), (right + 14, top - 17), (right + 14, y - 17), (right, y - 9)
    for graphics in plates:
        with graphics.layer(blend_mode="destination-out"):
            plane(graphics, INK, *outline)
    plane(plates.tone, f"hsl(0 0% {90 - 5 * index}%)", (x, y), (x, top), (right, top - 9), (right, y - 9))
    line = plates.line
    plane(line, INK, (right, top - 9), (right + 14, top - 17), (right + 14, y - 17), (right, y - 9))
    for floor in np.arange(top + 9, y - 14, 12.5):
        for column in range(3):
            left = x + 5 + 11.6 * column
            head = floor - 2.6 * column
            plane(line, INK, (left, head), (left + 8.4, head - 1.9), (left + 8.4, head + 5.1), (left, head + 7))
    line.no_fill()
    line.stroke(INK)
    line.stroke_width(1.2)
    line.path(Path.polygon(outline[:4], closed=False))
    line.path(Path.polygon([(x, top), (right, top - 9), (right + 14, top - 17)], closed=False))
    line.lines([(x, y, x, top), (x + 9, top - 6, x + 9, top - 26), (x + 3, top - 20, x + 15, top - 22.6)])


def draw_street(plates):
    """A row of houses that recedes up the slope, the farthest drawn first, over the rails of a tram."""
    line = plates.line
    plane(line, INK, (474, 950), (858, 803), (858, 876), (474, 954))
    line.no_fill()
    line.stroke(BARE)
    line.stroke_width(1.5)
    line.lines([(490, 944.5, 858, 838), (490, 946.5, 858, 852)])
    for graphics in plates:
        graphics.push()
        graphics.translate(449, 832)
        graphics.rotate(CLIMB)
    for index in reversed(range(len(HOUSES))):
        draw_house(plates, index, HOUSES[index])
    for graphics in plates:
        graphics.pop()


def draw_wires(line):
    """The tram's wires, which sag from the nearest house to the edge of the sheet."""
    line.no_fill()
    line.stroke(INK)
    line.stroke_width(0.8)
    for wire in range(4):
        line.bezier(449, 838 + 13 * wire, 570, 820 + 12 * wire, 720, 790 + 11 * wire, 858, 757 + 10 * wire)


# ------------------------------------------------------------------------------------------------- the call, the dial


def draw_call(plates):
    """A wedge of red from the horn's throat to the edge of the sheet, and what it says growing along it."""
    x, y = THROAT
    top, bottom = (358 - y) / (858 - x), (748 - y) / (858 - x)
    plane(plates.red, INK, THROAT, (858, 358), (858, 748))

    def row(begin, end, left=497, right=844):
        def at(along, share):
            return along, y + (along - x) * (top + (bottom - top) * share)
        return at(left, begin), at(right, begin), at(right, end), at(left, end)

    for words, begin, end in (("СЛУШАЙ", 0.15, 0.37), ("ГОРОД", 0.435, 0.71)):
        for graphics in (plates.line, plates.red):
            shape(graphics, BARE, lettering(words, *row(begin, end)))
    shape(plates.line, INK, lettering("ГОВОРИТ", *row(0.80, 0.92, left=529)))


def draw_dial(plates):
    """The red band: tune in, and the waves from 200 to 2000 metres over the kilocycles they are."""
    line, red = plates.line, plates.red
    plane(red, INK, (41, 1020), (858, 1020), (858, 1164), (41, 1164))
    shape(red, BARE, lettering("НАСТРОЙСЯ", (60, 1047), (478, 1047), (478, 1101), (60, 1101)))
    shape(red, BARE, lettering("НА ВОЛНУ", (530, 1047), (839, 1047), (839, 1101), (530, 1101)))
    small(red, BARE, "06:00 — 24:00", 60, 1148, 21, spacing=0.05)

    def at(metres):
        return 262 + 577 * log(metres / 200) / log(10)

    red.stroke(BARE)
    red.stroke_linecap("butt")
    red.stroke_width(1.5)
    red.line(at(200), 1134, at(2000), 1134)
    for metres in (*range(200, 600, 20), *range(600, 2001, 50)):
        red.stroke_width(1.5 if metres % 100 == 0 else 0.8)
        red.line(at(metres), 1134, at(metres), 1134 - (9 if metres % 100 == 0 else 5))
    for kilocycles in (*range(150, 400, 10), *range(400, 1500, 50)):
        red.stroke_width(1.5 if kilocycles % 100 == 0 else 0.8)
        x = at(LIGHT_SPEED / kilocycles)
        red.line(x, 1134, x, 1134 + (8 if kilocycles % 100 == 0 else 5))
    for metres in (200, 300, 400, 500, 600, 800, 1000, 1500, 2000):
        small(red, BARE, str(metres), at(metres), 1122, 10.5, spacing=0.02, align="center")
    for kilocycles in (1000, 700, 500, 400, 300, 200):
        small(red, BARE, str(kilocycles), at(LIGHT_SPEED / kilocycles), 1153, 10.5, spacing=0.02, align="center")
    for unit, y in (("М", 1122), ("КЦ", 1153)):
        small(red, BARE, unit, 244, y, 10.5, align="right")
    line.stroke(INK)
    line.stroke_width(2.4)
    line.line(at(WAVE), 1110, at(WAVE), 1158)


def draw_margins(plates):
    """What a sheet carries for the printer: the facts of it, a strip that checks both inks alone and together, and
    the register marks."""
    line, tone, red = plates
    small(line, INK, "A TRANSMISSION IN TWO INKS", 41, 1194, 13)
    small(line, INK, "СЛОВА / ЗВУК / ПРОСТРАНСТВО / ДВИЖЕНИЕ", 41, 1213, 13)
    small(line, INK, f"ВОЛНА {WAVE} М = {LIGHT_SPEED / WAVE:.0f} КЦ", 41, 1232, 13)
    patches = (False, 0.25), (False, 0.5), (False, 0.75), (False, 1), (True, 1), (True, 0.5), (True, 0)
    for place, (of_red, of_black) in enumerate(patches):
        box = Path.rect(662 + 28 * place, 1184, 28, 15)
        if of_red:
            shape(red, INK, box)
        if of_black:
            shape(line if of_black == 1 else tone, f"hsl(0 0% {100 - 100 * of_black}%)", box)
    small(line, INK, "ЧЁРНАЯ", 662, 1213, 11)
    small(red, INK, "КРАСНАЯ", 858, 1213, 11, align="right")
    for graphics in (line, red):
        graphics.no_fill()
        graphics.stroke(INK)
        graphics.stroke_width(0.7)
        for x in (20, WIDTH - 20):
            for y in (20, HEIGHT - 20):
                graphics.circle(x, y, 5.5)
                graphics.line(x - 10, y, x + 10, y)
                graphics.line(x, y - 10, x, y + 10)


# --------------------------------------------------------------------------------------------------- the printing

NOISE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p) * fract(p) * (3.0 - 2.0 * fract(p));
    return mix(mix(hash(i), hash(i + vec2<f32>(1.0, 0.0)), f.x),
               mix(hash(i + vec2<f32>(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}
"""

# How light the horn is: a bell of twelve sheets of metal that narrows to a dark throat off its middle, in a rolled rim.
BELL = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let v = uv * frame.resolution / frame.pixel_ratio - params.middle;
    let tilt = params.tilt;
    let q = vec2<f32>(cos(tilt) * v.x - sin(tilt) * v.y, sin(tilt) * v.x + cos(tilt) * v.y);
    let n = q / params.size;
    let outer = length(n);
    // How far out of the bell this is, from the throat's edge at 0 to the rim at 1, on rings whose middles slide.
    let throat = vec2<f32>(-0.164, 0.104);
    var out = outer;
    for (var i = 0; i < 9; i++) { out = (length(n - throat * (1.0 - out)) - 0.19) / 0.81; }
    let round = normalize(n - throat * (1.0 - out) + 1e-5);
    let turn = atan2(round.y, round.x);
    let lamp = normalize(vec3<f32>(-0.55, -0.62, 0.56));

    let steep = mix(2.6, 0.55, pow(clamp(out, 0.0, 1.0), 0.6));
    let wall = normalize(vec3<f32>(-round * steep, 1.0));
    var light = 0.15 + 0.62 * max(0.0, dot(wall, lamp));
    light += 0.55 * pow(max(0.0, cos(turn - 0.55)), 22.0) * smoothstep(0.02, 0.5, out);
    light += 0.30 * pow(max(0.0, cos(turn - 1.75)), 60.0) * smoothstep(0.1, 0.6, out);
    light += 0.50 * pow(max(0.0, cos(turn + 2.35)), 20.0) * smoothstep(0.25, 0.9, out);
    light -= 0.22 * pow(max(0.0, cos(turn - 1.25)), 40.0);
    // Each sheet takes the light a little otherwise, and laps the next in a dark line beside a bright one.
    let sheet = (turn / 6.28318 + 0.5) * 12.0;
    light += 0.07 * (hash(vec2<f32>(floor(sheet), 3.0)) - 0.5);
    let lap = (fract(sheet) - 0.5) * 0.5236 * (0.19 + 0.81 * out) * 190.0;
    light -= 0.34 * exp(-lap * lap / 2.6) - 0.20 * exp(-(lap - 3.4) * (lap - 3.4) / 3.0);
    light *= smoothstep(-0.02, 0.26, out);
    light -= 0.05 * noise(q / 23.0);

    if (out > 0.90) {
        let over = (out - 0.95) / 0.05;
        let rolled = normalize(vec3<f32>(round * over, 0.75 * sqrt(max(0.0, 1.0 - over * over)) + 0.02));
        light = 0.06 + 1.0 * pow(max(0.0, dot(rolled, lamp)), 1.6);
    }
    if (out < 0.0) { light = 0.0; }
    light += (0.35 + 0.35 * dot(round, vec2<f32>(0.7, 0.7))) * exp(-out * out / 0.0002);
    let inside = 1.0 - smoothstep(1.0, 1.006, outer);
    return vec4<f32>(vec3<f32>(clamp(light, 0.0, 1.0)), 1.0) * inside;
}
"""

# The two inks laid on the stock: input0 is the line plate, input1 the tone and input2 the red.
PRESS = NOISE + """
fn screened(shadow: f32, p: vec2<f32>) -> f32 {
    let cell = vec2<f32>(p.x + p.y, p.y - p.x) * 0.7071 / params.pitch;
    let soft = 0.5 / (params.pitch * frame.pixel_ratio);
    let dot_of_ink = sqrt(shadow / 3.14159);
    let hole = sqrt((1.0 - shadow) / 3.14159);
    let dots = 1.0 - smoothstep(dot_of_ink - soft, dot_of_ink + soft, length(fract(cell) - 0.5));
    let holes = smoothstep(hole - soft, hole + soft, length(fract(cell + 0.5) - 0.5));
    let broken = select(holes, dots, shadow <= 0.5);
    return mix(broken, step(0.5, shadow), step(0.94, max(shadow, 1.0 - shadow)));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let units = frame.resolution / frame.pixel_ratio;
    let p = uv * units;
    // Ink creeps along the fibres, so no edge is quite straight.
    let creep = (vec2<f32>(noise(p / 1.9), noise(p / 1.9 + 40.0)) - 0.5) * 0.6
              + (vec2<f32>(noise(p / 0.7), noise(p / 0.7 + 90.0)) - 0.5) * 0.3;
    let cut = sample(input0, uv + creep / units);
    let shadow = 1.0 - sample(input1, uv).r;
    let laid = uv + (creep - params.misfit) / units;
    var red = 1.0 - sample(input2, laid).r;
    var black = screened(clamp(shadow * 1.04 - 0.01, 0.0, 1.0), p) * (1.0 - cut.a) + cut.a - cut.r;

    let press = 0.5 * noise(p / 47.0) + 0.3 * noise(p / 13.0) + 0.2 * noise(p / 3.1);
    let pick = smoothstep(0.88, 0.97, noise(p * vec2<f32>(0.9, 0.34))) * smoothstep(0.5, 0.8, noise(p / 29.0));
    black *= 0.86 + 0.14 * press - 0.45 * pick;
    red *= 0.84 + 0.16 * press - 0.35 * pick;

    // Worn off where the sheet was folded.
    let bend = vec2<f32>(p.x - 450.0 - 1.4 * sin(p.y / 71.0), p.y - 630.0 - 1.4 * sin(p.x / 83.0));
    let fold = min(abs(bend.x), abs(bend.y));
    let rubbed = smoothstep(0.58, 0.68, noise(p / 1.7) * 0.45 + noise(p / 37.0) * 0.7);
    // Less so beside the mast, where a word small enough to lose a letter lies across the crease.
    let spared = smoothstep(params.spared.x - 12.0, params.spared.x, p.y)
               * (1.0 - smoothstep(params.spared.y, params.spared.y + 12.0, p.y));
    let worn = (1.0 - smoothstep(0.6, 2.2, fold)) * rubbed * (1.0 - 0.9 * spared);
    black *= 1.0 - 0.8 * worn;
    red *= 1.0 - 0.8 * worn;

    let edge = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
    let tan = (1.0 - smoothstep(0.0, 0.10, edge)) * (0.05 + 0.05 * noise(p / 64.0));
    let fibre = pow(noise(p * vec2<f32>(1.9, 0.067)), 7.0) * 0.03 + 0.02 * (noise(p / 1.3) - 0.5);
    let fleck = smoothstep(0.965, 0.99, noise(p / 2.6)) * 0.12;
    var sheet = params.paper.rgb + (noise(p / 103.0) - 0.5) * 0.03 - fibre - fleck - tan * vec3<f32>(0.6, 0.9, 1.3);
    sheet = mix(sheet, sheet * params.red.rgb / params.paper.rgb, red);
    sheet = mix(sheet, params.black.rgb * mix(vec3<f32>(1.0), sheet / params.paper.rgb, 0.45), black);
    return vec4<f32>(sheet, 1.0);
}
"""

# A lamp that swings slowly over a sheet that still stands up a little at its folds.
LAMP = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let from_side = vec2<f32>(0.8 + 0.5 * sin(frame.time * 0.31), 0.7 + 0.5 * cos(frame.time * 0.23));
    let bend = vec2<f32>(p.x - 450.0 - 1.4 * sin(p.y / 71.0), p.y - 630.0 - 1.4 * sin(p.x / 83.0));
    let slope = sign(bend) * exp(-abs(bend) / 26.0) * 0.5 + bend / 2.5 * exp(-bend * bend / 6.0);
    let light = 1.0 + 0.05 * dot(slope, from_side) + 0.012 * sin(frame.time * 0.4 + uv.x * 2.0);
    return vec4<f32>(sample(input0, uv).rgb * light, 1.0);
}
"""


@sketch(size=SIZE, capture_at=4, pixel_ratio=2, tags=("Studies/Cultural", "Typography/Lettering", "Drawing/Engraving"))
class ConstructivistRadio:
    def setup(self):
        plates = Plates(*(Graphics(*SIZE) for _ in Plates._fields))
        line, tone, red = plates

        lean = Transform.translate(*HORN) @ Transform.rotate(-TILT)
        rim = Path.ellipse(0, 0, *BELL_SIZE).transformed(lean.coefficients)
        beside_horn = Path.rect(0, 0, WIDTH, 1004)
        beside_horn.extend(rim)
        # Where the rings run: under the bars, over the wedge, and as far as the rules of the programme.
        left, top, width, height = PROGRAMME
        sky = Path.polygon([(0, 363), (441, 274), (441, 236), (left, 186), (left, top + height),
                            (858, top + height + RISE * width), (858, 352), THROAT, (0, 725)])

        with red.layer(clip=beside_horn, fill_rule="evenodd"), red.layer(clip=sky):
            draw_rings(red, INK)
            clear_the_word(red)
        with line.layer(clip=beside_horn, fill_rule="evenodd"):
            draw_mast(line, INK, BARE)
            draw_mount(line)
            with tone.layer(clip=beside_horn, fill_rule="evenodd"):
                draw_flank(plates)
            with line.layer(clip=Path.polygon(PANEL)):
                plane(line, INK, *PANEL)
                with line.layer(clip=sky):
                    draw_rings(line, BARE, narrower=0.6)
                draw_mast(line, BARE, INK)
        draw_title(plates)
        draw_programme(plates)
        draw_antenna(line)
        draw_note(plates)
        line.no_fill()
        line.stroke(INK)
        line.stroke_width(1.6)
        line.path(rim)
        draw_call(plates)
        draw_street(plates)
        draw_wires(line)
        plane(line, INK, *climbing(439, 958, 419, 39))
        shape(line, BARE, lettering("ЗВУК ДЛЯ ВСЕХ", *climbing(452, 965, 250, 20)))
        line.stroke(INK)
        line.stroke_width(2)
        line.line(41, 1004, 858, 1004)
        draw_dial(plates)
        draw_margins(plates)

        tones = stack(solid(BARE), shader(BELL, middle=HORN, size=BELL_SIZE, tilt=TILT), tone)
        self.print = shader(LAMP, shader(PRESS, line, tones, stack(solid(BARE), red), paper=PAPER, black=BLACK, red=RED,
                                         pitch=PITCH, misfit=MISFIT, spared=(286, 494)))

    def draw(self):
        return self.print
