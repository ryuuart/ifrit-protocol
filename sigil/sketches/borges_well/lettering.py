"""All that is written in the well: cast in the iron of its edge, painted on the boards, and tied to the line that measures it.

Nothing is laid over the picture. A floor is level with the sheet, so what is written on one is read as it stands; and since
every floor is the same floor, it is written on each of them, smaller by the rule that it states.
"""

from functools import cache
from math import log, log10

import numpy as np
from borges_library.numbering import BOOKS, COLUMNS, FREE, LETTERS, LINES, PAGES, SHELVES, SIDES, SYMBOLS

from sigil import Graphics, fills

CASTING, PAINTED = "Superclarendon", "Avenir Next Condensed"
INSCRIBED = ["LA BIBLIOTECA DE BABEL", "MCMXLI", "", "", "", "JORGE LUIS BORGES"]
WHITE, RED = "#fbf6e6", "#e0442c"
READING = 300                                                # the lux that a page is comfortably read by


def spaced(number):
    """A whole number with its figures in threes."""
    return f"{number:,}".replace(",", "\N{NARROW NO-BREAK SPACE}")


# Cast in iron.


def cast(pen, kind, side, rim, outer, root):
    """One plate of the edge of the well, from its middle, in one of the drawings that a surface wears: its colour, how high it
    stands, where it is bare and how rough."""
    chance = np.random.default_rng(40 + side)
    raised = {"paint": "#e8dfc4", "height": "#ffffff", "bare": "#e0e0e0", "rough": "#5c5c5c"}[kind]
    ground = {"paint": None, "height": "#505050", "bare": None, "rough": None}[kind]
    near, far = rim * root, outer * root
    if ground:
        pen.fill(ground)
        pen.polygon([(-rim / 2, near), (rim / 2, near), (outer / 2, far), (-outer / 2, far)])
    bead = lambda y, high: pen.polygon([(-y / root / 2, y), (y / root / 2, y), ((y + high) / root / 2, y + high), (-(y + high) / root / 2, y + high)])
    pen.fill(raised if kind != "paint" else "#6f8272")
    if kind != "bare":
        bead(near, 0.010)
        bead(far - 0.012, 0.007)
    middle = near + 0.050
    if words := INSCRIBED[side]:
        said = dict(font_family=CASTING, font_weight=700, letter_spacing=0.004)
        size = min(0.074, 0.84 * rim * 0.05 / pen.text_layout(words, font_size=0.05, **said).width)
        pen.text_align("center", "alphabetic")
        if kind == "paint":                                  # grime lies round what stands up
            with pen.layer(blur=0.004):
                pen.fill("#030806")
                pen.text(words, 0, middle + 0.36 * size, font_size=size, **said)
        pen.fill(raised)
        pen.text(words, 0, middle + 0.36 * size, font_size=size, **said)
        if kind in ("paint", "bare"):                        # in some letters paint is left
            with pen.layer(blur=0.012):
                for _ in range(7):
                    pen.fill("#000000b0" if kind == "bare" else "#2f524780")
                    pen.circle(chance.uniform(-0.4, 0.4), middle + chance.uniform(-0.03, 0.03), chance.uniform(0.006, 0.02))
    else:                                                    # where nothing is written the plate has lozenges, for a foot not to slip
        pen.fill({"paint": "#486656", "height": "#d0d0d0", "bare": "#303030", "rough": "#808080"}[kind])
        for row in range(5):
            y = near + 0.030 + row * 0.027
            for x in np.arange(-0.5, 0.5, 0.036) + (row % 2) * 0.018:
                if abs(x) < y / root / 2 - 0.045:
                    slope = 0.008 if (row % 2) else -0.008
                    pen.polygon([(x - 0.012, y - slope), (x - 0.001, y - 0.0045), (x + 0.012, y + slope), (x + 0.001, y + 0.0045)])
    for end in (-1, 1):                                      # two bolts at each end, and the open joint
        for y in (near + 0.045, far - 0.045):
            x = end * (y / root / 2 - 0.028)
            pen.fill(raised if kind != "paint" else "#8f9c8a")
            pen.polygon([(x + 0.012 * np.cos(turn), y + 0.012 * np.sin(turn)) for turn in np.arange(6) * np.pi / 3 + side])
    pen.fill({"paint": "#030605", "height": "#000000", "bare": "#000000", "rough": "#ffffff"}[kind])
    pen.polygon([(rim / 2 - 0.002, near), (rim / 2 + 0.002, near), (outer / 2 + 0.002, far), (outer / 2 - 0.002, far)])


# Painted on the boards.


@cache
def longest_number():
    """How many figures the number of all the books has."""
    return int(LETTERS * log(len(SYMBOLS)) / log(10)) + 1


def table(sight, fall, start, floors=(1, 2, 3, 5, 10, 20, 30)):
    """The rule in numbers, floor by floor, and what each row comes to when the floors do not end."""
    of = sight.of
    rows = []
    for floor in floors:
        deep, lux = float(sight.below(floor)), float(sight.sent_up(floor))
        clear = 100 * float(sight.clear(deep))
        rows.append((str(floor), f"{deep:.1f}", f"{2 * sight.focal * of.rim / deep:.0f}", f"{clear:.{0 if clear > 1 else 1}f}", f"{lux:.{max(2, -int(np.floor(log10(lux))))}f}",
                     f"{fall.takes(deep - start):.1f}"))
    total = float(sight.sent_up(np.arange(1, 4000)).sum())
    return rows, ("all", "no end", "no end", "", f"{total:.2f}", "no end"), total


def painted(pen, sight, fall, start, thrown, page, line, top):
    """The boards before the reader's feet, in white lead: what the rule is, what it comes to, and what the tale counts. ``pen``
    counts as the sheet does, from the middle of the side and the edge of the iron on, and the rail hides what is over ``top``."""
    of = sight.of
    rows, last, total = table(sight, fall, start)

    def say(words, x, y, size=18.5, align="left", ink=WHITE, weight=600):
        pen.text_align(align)
        pen.fill(ink)
        pen.text(words, x, y, font_family=PAINTED, font_size=size, font_weight=weight, letter_spacing=0.2)

    def lines(words, x, y, wide, align="left", step=22.0):
        """Words set in lines that are as long as the board is there."""
        rest = words.split(" ")
        while rest:
            count = 1
            while count < len(rest) and pen.text_layout(" ".join(rest[:count + 1]), font_family=PAINTED, font_size=18.5, font_weight=600, letter_spacing=0.2).width < wide(y):
                count += 1
            say(" ".join(rest[:count]), x(y), y, align=align)
            rest, y = rest[count:], y + step
        return y

    # The boards widen away from the well as the sides of the room do.
    edge = lambda y: (sight.focal / sight.up * (of.rim + 0.20) * 3**0.5 / 2 + y) / 3**0.5 - 22
    columns = (-168, -106, -44, 20, 96, 164)
    left, right = lambda y: -edge(y), lambda y: edge(y)
    room = lambda y: edge(y) - 226
    y = top
    for x, words in zip(columns, ("floor", "m down", "ring", "% clear", "lux", "s to fall"), strict=True):
        say(words, x, y, 15, "right", "#c3cbb8")
    for row in rows:
        y += 20
        for x, words in zip(columns, row, strict=True):
            say(words, x, y, 18.5, "right")
    pen.fill(RED)
    pen.rect(columns[0] - 30, y + 6.5, columns[-1] - columns[0] + 30, 1.6)
    y += 26
    for x, words in zip(columns, last, strict=True):
        say(words, x, y, 18.5, "right", "#ff9a78", 700)
    least, most = sight.on_books()
    y = lines(f"What is B wide and D down is {sight.focal}\N{NO-BREAK SPACE}B\N{NO-BREAK SPACE}/\N{NO-BREAK SPACE}D wide here.", left, top, room)
    y = lines(f"Floors {of.storey:.3f} m apart, the eye {sight.up:.2f} m up: rings go as 1 over n + {sight.up / of.storey:.2f}.", left, y + 5, room)
    lines(f"All the lamps, without end, bring {total:.1f} lux up here. The books have {least:.0f} to {most:.0f}. Reading takes {READING}.", left, y + 5, room)
    walls = SIDES - FREE
    room_number, wall, shelf, volume = thrown
    y = lines(f"{SIDES} sides, {FREE} free. {walls} × {SHELVES} × {BOOKS} books.", right, top, room, "right")
    y = lines(f"{PAGES} pages of {LINES} × {COLUMNS} in {len(SYMBOLS)} signs: how many volumes takes {spaced(longest_number())} figures to write.", right, y + 5, room, "right")
    lines(f"The one that falls: {room_number}, {wall}, {shelf}, {volume}. Page {page}, line {line} has “babel”. "
          f"It never passes {fall.fastest:.0f} m a second.", right, y + 5, room, "right")


def worn(pen, width, height):
    """Takes off of a paint what feet have taken."""
    with pen.layer(blend_mode="destination-out"):
        pen.no_stroke()
        pen.fill(fills.turbulence("#00000000", "#00000070", type="fractalNoise", num_octaves=4, seed=11, base_frequency=(0.05, 0.4)))
        pen.rect(0, 0, width, height)


# Tied to the line.

#: The marks of a sounding line, by which a hand knows a depth in the dark: strips of leather, and rags of three stuffs.
RAGS = {2: ("#6b4a2e", 2), 3: ("#6b4a2e", 3), 5: ("#d8d2bf", 1), 7: (RED, 1), 10: ("#6b4a2e", 1), 13: ("#3c5a86", 1), 15: ("#d8d2bf", 1), 17: (RED, 1)}


@cache
def tag(floor, deep):
    """A label of card at a knot of the line: the floor, and how deep it is."""
    pen = Graphics(300, 110)
    pen.no_stroke()
    pen.fill("#c9bd9c")
    pen.polygon([(0, 55), (26, 6), (300, 6), (300, 104), (26, 104)])
    pen.fill(fills.turbulence("#5a432000", "#5a4320c0", type="fractalNoise", num_octaves=4, seed=floor, base_frequency=(0.02, 0.03)))
    pen.polygon([(0, 55), (26, 6), (300, 6), (300, 104), (26, 104)])
    pen.fill("#1a1410")
    pen.circle(30, 55, 7)
    pen.text_align("left", "alphabetic")
    pen.text(str(floor), 48, 82, font_family=PAINTED, font_size=78, font_weight=700)
    pen.text_align("right", "alphabetic")
    pen.text(f"{deep:.2f} m", 290, 78, font_family=PAINTED, font_size=52, font_weight=500)
    return pen
