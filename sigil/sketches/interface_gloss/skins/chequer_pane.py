"""Chequer Pane: glass, as it was had before a window could be faint. Every second pixel of it is cut away.

The list of points can say in or out and nothing between. So the pane is a
chessboard: a pixel that is kept is pale blue, the next is a hole, and in the
holes is the water, the real one. From a little way off the eye mixes the two.
A press that falls in a hole falls through it.

The room's window lies across the pane as a slant of nearly white pixels, and
it was painted, so it goes along when the pane is moved. The edge of the sheet
is a dark line with a light one in it, and those are whole. So is whatever is
under a word: letters want a ground. A key has three pixels kept of four, and
an edge one pixel wide, whose light and dark change places while it is held.
The holes do not: they are the window's and not the key's.
"""

import numpy as np

from interface_gloss.letters import CAPITALS, FINE, SIGNS, THIN, digits, spelled
from interface_gloss.skeleton import CUTS, KEYS, LEVELS, ON, ON_PRESSED, PRESSED
from interface_gloss.skin import Book, Cel, Skin, frame, handles, rounded, thumbs

COLORS = {
    "pane": "#a9d6ea", "tint": "#7fb9d6", "streak": "#f2fbff", "light": "#ffffff", "dark": "#0b2a40", "edge": "#2b5f80",
    "deep": "#103a56", "deeper": "#0c2d45", "sheen": "#1c4d6d", "word": "#e6f6fd", "dim": "#4d86a5", "lit": "#8fe3ff", "held": "#5a9fc0",
}


def streaks(width: int, height: int, x0: int = 0, y0: int = 0) -> np.ndarray:
    """Where the room's window is seen in the pane: a broad slant and a narrow one."""
    y, x = np.mgrid[y0:y0 + height, x0:x0 + width]
    along = x + 0.62 * y
    return ((along > 96) & (along < 150)) | ((along > 160) & (along < 172)) | ((along > 292) & (along < 318))


def whole(book: Book) -> np.ndarray:
    """What is kept of the window: one pixel of two, and all of what a word, an edge or a slot needs."""
    y, x = np.mgrid[:116, :275]
    kept = (x + y) % 2 == 0
    kept |= rounded(275, 116, 5) <= 2
    kept[2:14, NAME[0]:NAME[1]] = True
    kept[13:15] = True
    for left, top, wide, high in WELLS + SLOTS:
        kept[top:top + high, left:left + wide] = True
    for name in (*KEYS, "eject", "shuffle", "repeat", "equaliser", "list"):
        cut = CUTS[name]
        (left, top), wide, high = cut.lands, cut.width - 1, cut.height - (name in (*KEYS, "eject"))
        deep = rounded(wide, high, 3)
        key = ((x[top:top + high, left:left + wide] + y[top:top + high, left:left + wide] * 2) % 4 != 1) | (deep <= 2)
        kept[top:top + high, left:left + wide] = np.where(deep > 0, key, kept[top:top + high, left:left + wide])
        if name in SIGNS:                                           # the sign on it is whole, and so is a word with its ground
            sign = SIGNS[name]
            row, column = top + (high - sign.shape[0]) // 2, left + (cut.width - sign.shape[1]) // 2
            kept[row:row + sign.shape[0], column:column + sign.shape[1]] |= sign
        else:
            kept[top + high // 2 - 4:top + high // 2 + 4, left + 3:left + wide - 3] = True
    for name in "options", "minimise", "shade", "close":
        (left, top), size = CUTS[name].lands, 9
        kept[top:top + size, left:left + size] = True
    return kept & (rounded(275, 116, 5) > 0)


# What is whole besides: the readout, the title, the rates, the strip of letters and our mark, and then the slots, as high as a thumb is.
WELLS = [(20, 20, 86, 42), (108, 23, 162, 13), (108, 40, 162, 13), (9, 21, 9, 45), (250, 90, 16, 14)]
SLOTS = [(107, 58, 66, 11), (177, 58, 38, 11), (15, 72, 250, 10)]
NAME = 86, 189


def pane(cel: Cel, x0: int = 0, y0: int = 0):
    y = np.mgrid[y0:y0 + cel.height, x0:x0 + cel.width][0]
    cel.tones(np.round(1 - y / 200, 1), "tint", "pane")
    cel.stamp(streaks(cel.width, cel.height, x0, y0), 0, 0, "streak")


def smoked(cel: Cel):
    """The ground of a word: the same sheet with nothing let through, and flat, since a letter's cell is."""
    cel.fill("deep")
    cel.edge("dark", "light", "dark", "pane")


def key(cel: Cel, wide: int, high: int, down: bool, on: bool = False):
    deep = rounded(wide, high, 3)
    row = np.arange(high)[:, None]
    # The upper half of the glass has the sky, and ends where the sky does.
    cel.stamp(deep > 0, 0, 0, "held" if on or down else "tint")
    cel.stamp((deep > 0) & (row < high * 0.46), 0, 0, "lit" if on else "pane" if not down else "tint")
    ring = (deep > 1) & (deep <= 2)
    head = np.abs(row - 1) < 1 + high // 2 - 1
    cel.stamp(ring & head, 0, 0, "dark" if down else "light")
    cel.stamp(ring & ~head, 0, 0, "light" if down else "edge")
    cel.stamp((deep > 0) & (deep <= 1), 0, 0, "dark")


def skin() -> Skin:
    book = Book(COLORS)
    main = book.main
    pane(main)
    deep = rounded(275, 116, 5)
    for left, top, wide, high in WELLS:
        smoked(main.part(left, top, wide, high))
    main.rect(21, 41, 84, 20, "deeper")
    smoked(main.part(15, 73, 250, 8))
    main.part(24, 43, 76, 16).stamp(np.add.outer(np.arange(16) % 2, np.arange(76) % 2) == 2, 0, 0, "sheen")
    for y in 30, 35:
        main.rect(73, y, 1, 1, "word")
        main.rect(73, y + 1, 1, 1, "word")
    for words, x in ("kbps", 129), ("khz", 169):
        main.write(words, CAPITALS, x, 43, "dim")
    for place, letter in enumerate("oaidv"):
        main.write(letter, CAPITALS, 11, 24 + 8 * place, "dim")
    main.stamp(SIGNS["wave"], 251, 92, "lit")
    main.rect(1, 13, 273, 1, "dark")
    main.rect(1, 14, 273, 1, "light")
    main.stamp((deep > 1) & (deep <= 2), 0, 0, "light")
    main.stamp((deep > 0) & (deep <= 1), 0, 0, "dark")
    book.ground()

    words = spelled("Chequer Pane", FINE)
    for form, cel in book.forms("bar"):
        ground = cel.part(NAME[0], 2, NAME[1] - NAME[0], 11)
        ground.fill("deep" if form == 0 else "sheen")
        ground.edge("edge", "deeper")
        cel.stamp(words, (275 - words.shape[1]) // 2, 4, "light" if form == 0 else "tint")
    for sign in "options", "minimise", "shade", "close":
        for form, cel in book.forms(sign):
            cel.edge("dark", "dark")
            inner = cel.part(1, 1, 7, 7)
            inner.fill("tint" if form == 0 else "deep")
            inner.edge("light" if form == 0 else "dark", "edge" if form == 0 else "light")
            cel.sign(sign, "dark" if form == 0 else "light")
    main.part(0, 0, 275, 14).pixels[:] = book.piece("bar").pixels
    for form, cel in book.forms("strip"):
        if form:
            cel.write("oaidv"[form - 1], CAPITALS, 1, 2 + 8 * (form - 1), "light")
    for form, sign in enumerate(("playing", "paused", "stopped")):
        cel = book.piece("state", form)
        cel.sign(sign, "lit" if form < 2 else "dim")
    for channel in "mono", "stereo":
        for form, cel in book.forms(channel):
            cel.write(channel, CAPITALS, int(channel == "mono"), 2, "sheen" if form else "lit")

    for level, cel in book.forms("volume"):
        smoked(cel.part(0, 3, 66, 8))
        cel.rect(2, 5, 6 + 2 * level, 4, "dim")
        cel.rect(2, 5, 6 + 2 * level, 1, "lit")
    for level, cel in book.forms("balance"):
        smoked(cel.part(0, 3, 38, 8))
        for step in range(5):                                       # five marks each way, lit as far out as the slider is
            for side in 18 + 3 * step, 18 - 3 * step:
                cel.rect(side, 5, 1, 4, "lit" if 5 * level >= step * (LEVELS - 1) else "dim")

    for sign in *KEYS, "eject":
        for form, cel in book.forms(sign):
            key(cel, cel.width - 1, cel.height - 1, form == PRESSED)
            mask = SIGNS[sign]
            x, y = (cel.width - mask.shape[1]) // 2, (cel.height - 1 - mask.shape[0]) // 2
            cel.stamp(mask, x, y, "light" if form else "dark")
    for switch, words in ("shuffle", "shuffle"), ("repeat", "rep"), ("equaliser", "eq"), ("list", "pl"):
        for form, cel in book.forms(switch):
            down, on = form in (PRESSED, ON_PRESSED), form in (ON, ON_PRESSED)
            key(cel, cel.width - 1, cel.height, down, on)
            letters = spelled(words, CAPITALS)
            cel.stamp(letters, (cel.width - 1 - letters.shape[1]) // 2, (cel.height - 5) // 2, "light" if down else "dark")

    def slide(cel, down):
        """A thumb of glass is whole: a hole of its own would move over those of the window."""
        cel.fill("dark")
        cel.part(1, 0, cel.width - 2, cel.height).fill("dark")
        inner = cel.part(1, 1, cel.width - 2, cel.height - 2)
        inner.fill("held" if down else "tint")
        inner.rect(0, 0, inner.width, inner.height // 2, "tint" if down else "pane")
        inner.edge("dark" if down else "light", "light" if down else "edge")
        cel.rect(cel.width // 2, 3, 1, cel.height - 6, "light" if down else "dark")
    for name in "position", "volume", "balance":
        thumbs(book, name, slide)

    book.letters(CAPITALS, "word", "deep")
    thin = digits(THIN)

    def figure(cel, digit):
        cel.fill("deep")
        cel.stamp(thin[digit], 1, 0, "word")
    book.digits(figure)
    frame(book, sheet_of_glass)
    handles(book, slide)

    bars = ["light"] * 2 + ["word"] * 2 + ["lit"] * 5 + ["held"] * 4 + ["dim"] * 3
    view = ["deeper", "sheen", *bars, "light", "lit", "held", "lit", "light", "light"]
    return book.finished("Chequer Pane", "glass; every second pixel is cut away", view, ("lit", "light", "deeper", "sheen"),
                         ("Tahoma.ttf", "Verdana.ttf", "DejaVuSans.ttf"), whole(book))


def sheet_of_glass(cel: Cel, lit: bool):
    """The list. It had no list of points, so nothing of this window can be cut, and its glass is only paint."""
    cel.fill("sheen")
    cel.part(0, 0, 275, 20).rows(*["held"] * 9, *["dim"] * 11)
    if not lit:
        cel.part(0, 0, 275, 20).turned({"held": "dim", "dim": "edge"})
    cel.stamp(streaks(125, 38, 60, 0), 0, 194, "dim")
    cel.edge("dark", "dark")
    cel.part(1, 1, 273, 230).edge("light", "edge", "light", "edge")
    words = spelled("skins", CAPITALS, 3)
    cel.stamp(words, 138 - words.shape[1] // 2, 7, "light" if lit else "tint")
    for left, top, wide, high in (10, 18, 247, 178), (258, 18, 12, 178), (186, 213, 34, 12):
        part = cel.part(left, top, wide, high)
        part.fill("deep")
        part.edge("dark", "tint", "dark", "tint")
    cel.write("press a name", CAPITALS, 14, 217, "word")
