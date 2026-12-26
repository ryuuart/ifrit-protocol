"""All that is written in the well: cast in the iron of its edge and painted on the boards.

Nothing is laid over the picture. A floor is level with the sheet, so what is written on one is read as it stands; and since
every floor is the same floor, it is written on each of them, smaller by the rule that it states.
"""

from math import log10

import numpy as np
from borges_library.numbering import BOOKS, COLUMNS, FREE, LINES, PAGES, SHELVES, SIDES

from sigil import Gradient, fills

CASTING, PAINTED = "Superclarendon", "Avenir Next Condensed"
INSCRIBED = ["LA BIBLIOTECA DE BABEL", "MCMXLI", "", "", "", "JORGE LUIS BORGES"]
WHITE, RED = "#fbf6e6", "#e0442c"
READING = 300                                                # the lux that a page is comfortably read by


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


def table(sight, fall, start, floors):
    """The rule in numbers, floor by floor, and what each row comes to when the floors do not end."""
    of = sight.of
    rows = []
    for floor in floors:
        deep, lux = float(sight.below(floor)), float(sight.sent_up(floor))
        clear = 100 * float(sight.clear(deep))
        rows.append((str(floor), f"{deep:.1f}", f"{2 * sight.focal * of.rim / deep:.0f}", f"{clear:.{0 if clear > 1 else 1}f}", f"{lux:.{max(2, -int(np.floor(log10(lux))))}f}",
                     f"{fall.takes(deep - start):.1f}"))
    return rows, ("all", "no end", "no end", "", f"{float(sight.sent_up(np.arange(1, 4000)).sum()):.2f}", "no end")


def boards(of):
    """How far out from the axis, square to a side, the boards begin and end, and that they are four broad."""
    return (of.rim + 0.20) * 3**0.5 / 2, of.reach - of.deep + 0.05, 4


def painted(pen, sight, fall, start, word, thrown, page, line, top):
    """The boards before the reader's feet, in white lead: what the rule is, what it comes to, and what the tale counts. ``pen``
    counts as the sheet does, from the middle of the side and the edge of the iron on, and the rail hides what is over ``top``.
    The shadow of that rail lies along the middle of the boards, so the near floors are written on one side of it and the far
    ones on the other, and the sum is drawn where two boards meet."""
    of = sight.of
    from_, to, broad = boards(of)
    scale = sight.focal / sight.up
    joint = lambda index: (to - from_) * index / broad * scale
    pen.no_stroke()

    def say(words, x, y, size=18.5, align="left", ink=WHITE, weight=600):
        pen.text_align(align)
        pen.fill(ink)
        pen.text(words, x, y, font_family=PAINTED, font_size=size, font_weight=weight, letter_spacing=0.2)

    # The boards widen away from the well as the sides of the room do, and so do the lines that are written along their ends.
    edge = lambda y: (scale * from_ + y) / 3**0.5 - 24
    columns = (-168, -106, -44, 20, 96, 164)
    for x, words in zip(columns, ("floor", "m down", "width", "% clear", "lux", "s to fall"), strict=True):
        say(words, x, joint(1) - 4, 15, "right", "#c3cbb8")
    near, last = table(sight, fall, start, (1, 2, 3, 10, 20, 30))
    for index, row in enumerate(near):
        y = joint(1) + 18.5 * (index + 1) if index < 3 else joint(3) - 5 - 18.5 * (5 - index)
        for x, words in zip(columns, row, strict=True):
            say(words, x, y, 18.5, "right")
    pen.fill("#ff9a78")
    pen.rect(columns[0] - 30, joint(3) + 2, columns[-1] - columns[0] + 30, 1.8)
    for x, words in zip(columns, last, strict=True):
        say(words, x, joint(3) + 20, 18.5, "right", "#ff9a78", 700)
    least, most = sight.on_books()
    room, wall, shelf, volume = thrown
    for side, align, blocks in (
            (-1, "left", (("Width on the sheet:", f"{sight.focal} × width ÷ depth."), (f"A floor is {of.storey:.3f} m,", f"the eye {sight.up:.2f} m over one."),
                          (f"The books have {least:.0f} to {most:.0f} lux.", f"To read takes {READING}."))),
            (1, "right", ((f"{SIDES} sides, {FREE} of them free;", f"{SIDES - FREE} walls of {SHELVES} shelves,", f"{BOOKS} books to a shelf."), (f"{PAGES} pages, {LINES} lines each,", f"{COLUMNS} letters to a line."),
                          ("The book that falls:", f"room {room}, wall {wall}, shelf {shelf},", f"volume {volume}. On page {page}, line {line},", f"it has the word {word}.")))):
        y = top
        for block in blocks:
            for words in block:
                say(words, side * edge(y), y, align=align)
                y += 23
            y += 6


def worn(pen, sight, width, height, near, scale):
    """Takes off of a paint what feet have taken: most of it in the middle of the way that all go, where the grain of the wood stands
    through what is left, little at either side of that, and all of it where two boards meet."""
    from_, to, broad = boards(sight.of)
    track = ((from_ + to) / 2 - near) * scale
    with pen.layer(blend_mode="destination-out"):
        pen.no_stroke()
        for thick, seed, across, along in (("#000000a0", 11, 0.012, 0.55), ("#00000090", 12, 0.05, 0.12)):  # by the grain, and in flakes
            with pen.layer():
                pen.fill(fills.turbulence("#00000000", thick, type="fractalNoise", num_octaves=4, seed=seed, base_frequency=(across, along)))
                pen.rect(0, 0, width, height)
                with pen.layer(blend_mode="destination-in"):
                    pen.fill(Gradient.linear(0, track - 110, 0, track + 110, [("#00000038", 0), ("#00000088", 0.36), ("#00000098", 0.5), ("#00000088", 0.64), ("#00000038", 1)]))
                    pen.rect(0, 0, width, height)
        pen.fill("#000000d0")
        for joint in range(1, broad):
            pen.rect(0, (from_ + (to - from_) * joint / broad - near) * scale - 0.9, width, 1.8)
