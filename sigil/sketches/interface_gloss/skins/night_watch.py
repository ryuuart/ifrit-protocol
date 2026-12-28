"""Night Watch: the screen of a terminal. There is no lamp on it: it is a lamp, and has one colour.

A beam draws the picture on green phosphor. Where it passes the phosphor is
nearly white, and the light of it goes a little way sideways in the glass, so
every stroke lies in a dark green of its own, one pixel wide. The beam draws
rows and leaves a gap under each, so every other row is a tone darker, in the
letters as in the rest. The screen is a bulb and curves away at its corners,
where less of it is seen.

There is nothing to make a key of but light. So a key is an outline, and a key
that is held is the same picture the other way about.
"""

import numpy as np

from interface_gloss.letters import BEAM, SIGNS, SQUARE, STEERED, digits, spelled
from interface_gloss.skeleton import CUTS, DIGITS, KEYS, LEVELS, ON, ON_PRESSED, PRESSED, TITLE
from interface_gloss.skin import Book, Cel, Skin, frame, handles, rounded, thumbs

COLORS = {"dark": "#010603", "still": "#04140a", "halo": "#0a3a1b", "dim": "#138441", "lit": "#2fd96b", "core": "#b4ffc6"}
DARKER = {"core": "lit", "lit": "dim", "dim": "halo", "halo": "still", "still": "dark"}      # what a tone is in the gap under a row


def glow(cel: Cel, stroke: np.ndarray, x: int, y: int, color: str = "core"):
    """A stroke of the beam, and round it the light that went astray in the glass."""
    around = np.pad(stroke, 1)
    far = around.copy()
    far[1:] |= around[:-1]
    far[:-1] |= around[1:]
    far[:, 1:] |= around[:, :-1]
    far[:, :-1] |= around[:, 1:]
    under = Cel(cel.pixels.copy(), cel.numbers)
    under.stamp(far, x - 1, y - 1, "halo")
    # It adds nothing where something brighter is already.
    faint = np.isin(cel.pixels, [cel.numbers["dark"], cel.numbers["still"]])
    cel.pixels[faint] = under.pixels[faint]
    cel.stamp(stroke, x, y, color)


def outline(wide: int, high: int, radius: float = 3) -> np.ndarray:
    deep = rounded(wide, high, radius)
    return (deep > 0) & (deep <= 1)


def bare(mask_: np.ndarray) -> np.ndarray:
    """A sign as the beam draws it: the outline of it, and not what is in it."""
    full = np.pad(mask_, 1)
    inner = full[1:-1, 1:-1] & full[:-2, 1:-1] & full[2:, 1:-1] & full[1:-1, :-2] & full[1:-1, 2:]
    return mask_ & ~inner


def bulb(cel: Cel):
    """The ground: phosphor that is not lit, which is not quite black, and less of it to be seen toward the corners."""
    wide, high = cel.width, cel.height
    x, y = (np.arange(wide) + 0.5) / wide * 2 - 1, ((np.arange(high) + 0.5) / high * 2 - 1)[:, None]
    cel.tones(1.5 - 1.05 * (np.abs(x) ** 3 + np.abs(y) ** 3), "dark", "still")


def key(cel: Cel, sign: np.ndarray, down: bool, on: bool = False, right: int = 1):
    """An outline with a sign in it, or the same with light and dark changed over."""
    wide, high = cel.width - right, cel.height
    x, y = (wide - sign.shape[1]) // 2, (high - sign.shape[0]) // 2
    if down:
        cel.stamp(rounded(wide, high, 3) > 0, 0, 0, "core" if on else "lit")
        cel.stamp(sign, x, y, "dark")
    else:
        glow(cel, outline(wide, high), 0, 0, "lit" if on else "dim")
        glow(cel, sign, x, y, "core" if on else "lit")


def scanned(book: Book):
    """The gaps between the rows, over all there is: which rows of a piece are dark depends on the row of the window it lands on."""
    def comb(cel: Cel, top: int):
        for row in range((top + 1) % 2, cel.height, 2):
            cel.part(0, row, cel.width, 1).turned(DARKER)

    comb(book.main, 0)
    for name, cut in CUTS.items():
        for _, cel in book.forms(name):
            comb(cel, cut.lands[1])
    for name, top in ("position", 72), ("volume", 58), ("balance", 58):
        thumbs(book, name, lambda cel, down, top=top: comb(cel, top))
    for row in range(3):
        comb(book.sheets["text"].part(0, 6 * row, 155, 6), TITLE[1])
    comb(book.sheets["numbers"], DIGITS[0][1])
    handles(book, lambda cel, down: comb(cel, 0))


def skin() -> Skin:
    book = Book(COLORS)
    main = book.main
    bulb(main)
    glow(main, outline(275, 116, 7), 0, 0, "dim")
    # A rule under the name, and one round the readout, broken where the two sides of it are named.
    glow(main, np.ones((1, 255), bool), 10, 17, "dim")
    box = outline(85, 43, 2)
    glow(main, box, 20, 21, "dim")
    title = outline(160, 14, 2)
    glow(main, title, 108, 23, "dim")
    for words, x in ("kbps", 129), ("khz", 169):
        main.write(words, SQUARE, x, 43, "lit")
    glow(main, np.ones((2, 1), bool), 73, 29)
    glow(main, np.ones((2, 1), bool), 73, 34)
    main.part(24, 43, 76, 16).stamp(np.add.outer(np.arange(16) % 2, np.arange(76) % 2) == 2, 0, 0, "halo")
    for place, letter in enumerate("oaidv"):
        main.write(letter, SQUARE, 12, 24 + 8 * place - (place > 1), "lit")
    glow(main, SIGNS["wave"], 252, 92, "dim")
    # Where nothing plays there is still the line that the position runs along.
    main.stamp((np.arange(248) % 4 < 2)[None], 16, 77, "halo")
    book.ground()

    for form, cel in book.forms("bar"):
        words = spelled("night watch", BEAM, 4)
        left = (275 - words.shape[1]) // 2
        glow(cel, words, left, 4, "core" if form == 0 else "dim")
        for row in 6, 9:                                            # the two rules that a name of those screens stood between
            if form == 0:
                glow(cel, np.ones((1, left - 28), bool), 20, row, "dim")
                glow(cel, np.ones((1, 236 - left - words.shape[1] - 6), bool), left + words.shape[1] + 7, row, "dim")
    # What the bar has under its buttons is what it has there itself.
    main.part(0, 0, 275, 14).pixels[:] = book.piece("bar").pixels
    for sign in "options", "minimise", "shade", "close":
        for form, cel in book.forms(sign):
            cel.pixels[:] = book.place(sign).pixels
            if form:
                cel.rect(0, 0, 9, 9, "lit")
            cel.sign(sign, "dark" if form else "lit")
    for form, cel in book.forms("strip"):
        if form:
            top, letter = (2, 10, 17, 24, 32)[form - 1], "oaidv"[form - 1]
            cel.rect(1, top - 1, 6, 8, "lit")
            cel.write(letter, SQUARE, 2, top, "dark")
    for form, sign in enumerate(("playing", "paused", "stopped")):
        glow(book.piece("state", form), bare(SIGNS[sign]), 2, 1, "core" if form < 2 else "lit")
    for channel in "mono", "stereo":
        for form, cel in book.forms(channel):
            cel.write(channel, SQUARE, int(channel == "mono"), 2, "halo" if form else "core")

    for level, cel in book.forms("volume"):
        # A bar of the letters' own height, a stroke for each step, those that are passed bright.
        for step in range(LEVELS):
            cel.rect(3 + 2 * step + step // 4, 9 - step // 4 - 1, 1, 2 + step // 4, "lit" if step <= level else "halo")
    for level, cel in book.forms("balance"):
        for step in range(-7, 8):                                   # the same strokes, highest at the two ends
            high = 1 + abs(step) // 2
            cel.rect(18 + 2 * step, 9 - high, 1, 1 + high, "lit" if abs(step) * (LEVELS - 1) <= 7 * level else "halo")
    slot = book.piece("position")
    slot.stamp((np.arange(248) % 4 < 2)[None], 0, 5, "dim")

    for sign in *KEYS, "eject":
        for form, cel in book.forms(sign):
            key(cel, SIGNS[sign] if form else bare(SIGNS[sign]), form == PRESSED)
    for switch, words in ("shuffle", "shuffle"), ("repeat", "rep"), ("equaliser", "eq"), ("list", "pl"):
        for form, cel in book.forms(switch):
            key(cel, spelled(words, SQUARE), form in (PRESSED, ON_PRESSED), form in (ON, ON_PRESSED))

    def slide(cel, down):
        """The mark on a line: two brackets, with the light between them while they are held."""
        cel.fill("still")
        wide, high = cel.width, cel.height
        glow(cel, outline(wide, high, 3), 0, 0, "lit")
        if down:
            cel.rect(2, 2, wide - 4, high - 4, "lit")
        cel.rect(wide // 2, 2, 1, high - 4, "dark" if down else "core")
    for name in "position", "volume", "balance":
        thumbs(book, name, slide)

    book.letters(SQUARE, "core", "still")
    strokes = digits(STEERED)
    book.digits(lambda cel, digit: (cel.fill("still"), glow(cel, strokes[digit], 1, 0)))
    frame(book, screen)
    handles(book, slide)
    scanned(book)

    bars = ["core"] * 3 + ["lit"] * 7 + ["dim"] * 6
    view = ["still", "halo", *bars, "core", "core", "lit", "lit", "dim", "core"]
    return book.finished("Night Watch", "phosphor; it makes its own light", view, ("lit", "core", "still", "halo"),
                         ("Courier New Bold.ttf", "Menlo.ttc", "DejaVuSansMono.ttf"), rounded(275, 116, 7) > 0)


def screen(cel: Cel, lit: bool):
    cel.fill("still")
    line = "dim"
    for box in (0, 0, 275, 232), (10, 18, 247, 178), (258, 18, 12, 178):
        glow(cel, outline(box[2], box[3], 2), box[0], box[1], line)
    words = spelled("skins", SQUARE, 4)
    glow(cel, words, 138 - words.shape[1] // 2, 6, "core" if lit else "dim")
    for left, wide in (8, 80), (187, 80):
        glow(cel, np.ones((1, wide), bool), left, 9, "dim")
    cel.write("press a name", SQUARE, 14, 217, "lit")
    for row in range(1, 232, 2):
        cel.part(0, row, 275, 1).turned(DARKER)
