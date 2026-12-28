"""Rolled Plate: brushed steel, with a small round lamp over the middle of it that was painted in.

A brush went over the plate one way, so a scratch is long one way: each row is
runs of eight to sixty pixels, a tone up or down out of five greys. Every
scratch has its own tilt, and so catches the lamp a little further along or a
little less far; the band of light is those runs a tone or two brighter, and
its two sides are ragged. The plate is cut square and has the ceiling in the
bevel of its head and the floor in that of its foot. Its lamp goes where the
window goes. Beside the steel window, whose lamp stays, one sees which is which.

A key is a cap in a well that was milled for five. Down, it is one pixel lower
and shows a row more of the well over it, and its head has lost the lamp.
What is cut in the steel is dark, with the far wall of the cut lit under it.

The readout is a liquid crystal: shutters in a sheet of glass, with a
grey-green mirror a little way behind. So a shutter that is shut throws a
shadow on the mirror, one pixel right and one down, and one that is open is
not quite clear and can be made out.
"""

import numpy as np

from interface_gloss.letters import CUT, DRIVEN, SIGNS, SQUARE, barred, spelled
from interface_gloss.skeleton import KEYS, LEVELS, ON, ON_PRESSED, PRESSED
from interface_gloss.skin import Book, Cel, Skin, frame, handles, rounded, thumbs

GREYS = "g1", "g2", "g3", "g4", "g5", "g6", "g7"
COLORS = {
    "g1": "#7c8085", "g2": "#8d9196", "g3": "#9b9fa4", "g4": "#a9adb1", "g5": "#babdc1", "g6": "#ced1d4", "g7": "#e4e6e8",
    "white": "#fbfcfc", "cut": "#2b2e33", "wall": "#4c5056", "well": "#15171a", "deep": "#060708",
    "mirror": "#aab693", "open": "#9fab88", "shadow": "#7f8b6c", "shut": "#1c2316", "shade": "#8a9675", "sheen": "#b7c3a0",
}


def brushed(cel: Cel, seed: int, middle: float | None = None, reach: float = 34, base: float = 1.8):
    """Runs of grey along the brush, and the lamp in those of them that lean its way."""
    chance = np.random.default_rng(seed)
    middle = cel.width / 2 if middle is None else middle
    tones = np.zeros((cel.height, cel.width))
    for row in range(cel.height):
        at = -int(chance.integers(0, 30))
        while at < cel.width:
            long = int(chance.integers(8, 61))
            run = np.arange(max(at, 0), min(at + long, cel.width))
            far = np.abs(run - middle - chance.normal(0, 0.16 * reach)) / reach
            tones[row, run] = base + chance.choice([-1.0, 0.0, 0.0, 1.0]) + np.where(far < 0.45, 3.2, np.where(far < 1.0, 1.6, 0.0))
            at += long
    numbers = np.array([cel.numbers[grey] for grey in GREYS], np.uint8)
    cel.pixels[:] = numbers[np.clip(np.round(tones), 0, len(GREYS) - 1).astype(int)]


def milled(cel: Cel, floor: str = "well"):
    """A hole in the plate: its upper wall is in the dark and its lower lip has the lamp."""
    cel.fill(floor)
    cel.rect(0, 0, cel.width, 1, "deep")
    cel.rect(0, cel.height - 1, cel.width, 1, "white")
    cel.rect(cel.width - 1, 0, 1, cel.height - 1, "g6")


def engraved(cel: Cel, sign: np.ndarray, x: int, y: int):
    cel.stamp(sign, x, y + 1, "white")
    cel.stamp(sign, x, y, "cut")


def cap(cel: Cel, down: bool, seed: int):
    """A cap of the same steel in its hole. It is domed a little, so the lamp in it is narrower than in the plate."""
    wide, high = cel.width, cel.height
    cel.fill("well")
    cel.rect(0, 0, wide, 1, "deep")
    top = 2 if down else 1
    steel = cel.part(1, top, wide - 2, high - top - 1)
    brushed(steel, seed, reach=0.34 * wide, base=0.6 if down else 2.0)
    steel.rect(0, 0, steel.width, 1, "g2" if down else "white")
    steel.rect(0, steel.height - 1, steel.width, 1, "wall")
    steel.rect(0, 1, 1, steel.height - 2, "g3" if down else "g6")
    steel.rect(steel.width - 1, 1, 1, steel.height - 2, "g1")


def shut(cel: Cel, shutters: np.ndarray, x: int, y: int):
    """Shutters that are driven, over the shadow of each on the mirror."""
    cel.stamp(shutters, x + 1, y + 1, "shadow")
    cel.stamp(shutters, x, y, "shut")


def crystal(cel: Cel):
    """The mirror behind the glass, with the wall of the plate shading its head."""
    milled(cel, "mirror")
    cel.rect(0, 1, 1, cel.height - 2, "deep")
    cel.rect(1, 1, cel.width - 2, 1, "shadow")
    cel.rect(1, 2, cel.width - 2, 1, "shade")
    cel.rect(1, 1, 1, cel.height - 2, "shade")


def skin() -> Skin:
    book = Book(COLORS)
    main = book.main
    brushed(main, 7)
    main.edge("white", "wall", "g7", "g1")
    main.rect(1, 1, 273, 1, "g7")
    main.rect(1, 114, 273, 1, "g1")
    crystal(main.part(20, 20, 86, 42))
    crystal(main.part(108, 23, 162, 13))
    crystal(main.part(108, 40, 162, 13))
    for x in 48, 60, 78, 90:
        main.stamp(barred("abcdefg"), x, 26, "open")
    for y in 29, 34:
        shut(main, np.ones((2, 2), bool), 72, y)
    for words, x in ("kbps", 128), ("khz", 168):
        main.write(words, SQUARE, x, 43, "shut")
    for place, letter in enumerate("oaidv"):
        engraved(main, spelled(letter, SQUARE), 12, 23 + 8 * place)
    milled(main.part(15, 74, 250, 6))
    main.rect(15, 77, 250, 1, "wall")                               # the rod that the slider rides on, round and in the dark
    main.rect(15, 76, 250, 1, "g3")
    milled(main.part(15, 87, 116, 20))
    milled(main.part(135, 88, 24, 18))
    milled(main.part(163, 88, 76, 17))
    milled(main.part(218, 57, 48, 14))
    engraved(main, SIGNS["wave"], 252, 92)
    # Two screws, whose slots were left where the driver stopped.
    for x, turn in (5, "...#. ..#.. .#..."), (265, "..... .###. ....."):
        head = rounded(7, 7, 3.5)
        main.stamp(head > -0.6, x - 1, 105, "wall")
        main.stamp(head > 0.4, x - 1, 105, "g5")
        main.stamp((head > 0.4) & (np.arange(7)[:, None] < 3), x - 1, 105, "g7")
        main.stamp(np.array([[letter == "#" for letter in row] for row in turn.split()]), x, 107, "cut")
    book.ground()

    words = spelled("rolled plate", CUT, 2)
    for form, cel in book.forms("bar"):
        left = (275 - words.shape[1]) // 2
        cel.pixels[:] = main.part(0, 0, 275, 14).pixels
        if form:
            cel.turned({"white": "g7", "g7": "g6", "g6": "g5", "g5": "g4"})
        cel.rect(1, 13, 273, 1, "wall")
        cel.rect(1, 12, 273, 1, "g5")
        if form:
            cel.stamp(words, left, 3, "wall")
        else:
            engraved(cel, words, left, 3)
        for row in 4, 7:                                            # louvres, pressed out from behind
            for x, wide in (20, left - 30), (left + words.shape[1] + 10, 230 - left - words.shape[1]):
                cel.rect(x, row, wide, 1, "cut" if not form else "wall")
                cel.rect(x, row + 1, wide, 1, "white" if not form else "g6")
    for sign in "options", "minimise", "shade", "close":
        for form, cel in book.forms(sign):
            cap(cel, form == 1, 5)
            cel.sign(sign, "cut", 0, form)
    main.part(0, 0, 275, 14).pixels[:] = book.piece("bar").pixels
    for form, cel in book.forms("strip"):
        if form:
            letter = spelled("oaidv"[form - 1], SQUARE)
            cel.rect(1, 8 * (form - 1), 6, 8, "cut")
            cel.stamp(letter, 2, 8 * (form - 1) + 1, "white")
    for form, sign in enumerate(("playing", "paused", "stopped")):
        cel = book.piece("state", form)
        cel.fill("mirror")
        for other in "playing", "stopped":
            cel.sign(other, "open")
        mask = SIGNS[sign]
        shut(cel, mask, (9 - mask.shape[1]) // 2, (9 - mask.shape[0]) // 2)
    for channel in "mono", "stereo":
        for form, cel in book.forms(channel):
            cel.part(0, 1, cel.width, 10).fill("mirror")
            cel.rect(0, 1, cel.width, 1, "shade")
            cel.write(channel, SQUARE, int(channel == "mono"), 2, "open" if form else "shut")

    for level, cel in book.forms("volume"):
        # The slot, and under it a shutter for each step.
        milled(cel.part(0, 2, 66, 5))
        cel.rect(1, 4, 64, 1, "g3")
        for step in range(LEVELS):
            cel.rect(5 + 2 * step, 10, 1, 2, "cut" if step <= level else "g5")
    for level, cel in book.forms("balance"):
        milled(cel.part(0, 2, 38, 5))
        cel.rect(1, 4, 36, 1, "g3")
        for step in range(-4, 5):
            cel.rect(18 + 4 * step, 10, 1, 2 if step else 3, "cut" if abs(step) * (LEVELS - 1) <= 4 * level else "g5")

    for seed, sign in enumerate((*KEYS, "eject")):
        for form, cel in book.forms(sign):
            cap(cel, form == PRESSED, 20 + seed)
            mask = SIGNS[sign]
            engraved(cel, mask, (cel.width - mask.shape[1]) // 2, (cel.height - mask.shape[0]) // 2 - 1 + form)
    for seed, (switch, words) in enumerate((("shuffle", "shuffle"), ("repeat", "rep"), ("equaliser", "eq"), ("list", "pl"))):
        for form, cel in book.forms(switch):
            down = form in (PRESSED, ON_PRESSED)
            # A switch that is on stays down, and its window is a shutter that is shut.
            cap(cel, down, 40 + seed)
            letters, high = spelled(words, SQUARE), cel.height
            engraved(cel, letters, cel.width - 3 - letters.shape[1], (high - 6) // 2 + down)
            cel.rect(3, high // 2 - 2 + down, 3, 4, "cut")
            cel.rect(3, high // 2 + 1 + down, 3, 1, "white")
            cel.rect(3, high // 2 - 2 + down, 3, 3, "shut" if form in (ON, ON_PRESSED) else "mirror")

    def slide(cel, down):
        cap(cel, down, 60)
        cel.rect(cel.width // 2 - 1, 2 + down, 1, cel.height - 4, "cut")
        cel.rect(cel.width // 2, 2 + down, 1, cel.height - 4, "white")
    for name in "position", "volume", "balance":
        thumbs(book, name, slide)

    book.letters(SQUARE, "shut", "mirror")

    def figure(cel, digit):
        cel.fill("mirror")
        cel.stamp(barred("abcdefg"), 0, 0, "open")
        driven = barred(DRIVEN[digit])
        cel.stamp(np.pad(driven, ((1, 0), (1, 0)))[:13, :9], 0, 0, "shadow")
        cel.stamp(driven, 0, 0, "shut")
    book.digits(figure)
    frame(book, plate)
    handles(book, lambda cel, down: cap(cel, down, 70))

    # A shutter has one dark, and there is a wall of glass between it and the next.
    bars = ["shut" if row % 2 else "mirror" for row in range(16)]
    view = ["mirror", "open", *bars, *["shut"] * 5, "shut"]
    return book.finished("Rolled Plate", "steel, brushed; its lamp is painted in", view, ("shut", "deep", "mirror", "shade"),
                         ("Arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"))


def plate(cel: Cel, lit: bool):
    """The list. A tile of a brushed plate cannot meet itself, since a scratch would have to, so here every scratch runs all the way."""
    chance = np.random.default_rng(3)
    for row in range(cel.height):
        cel.rect(0, row, 275, 1, GREYS[int(chance.choice([1, 2, 2, 3]))] if row < 20 or row > 193 else "g3")
    if not lit:
        cel.part(0, 0, 275, 20).turned({"g4": "g3", "g3": "g2"})
    cel.edge("white", "wall", "g7", "g1")
    words = spelled("skins", SQUARE, 4)
    engraved(cel, words, 138 - words.shape[1] // 2, 6)
    for x, wide in (10, 76), (188, 76):
        for row in 7, 10:
            cel.rect(x, row, wide, 1, "cut")
            cel.rect(x, row + 1, wide, 1, "white")
    crystal(cel.part(10, 18, 247, 178))
    milled(cel.part(259, 18, 10, 178))
    engraved(cel, spelled("press a name", SQUARE), 14, 216)
    crystal(cel.part(186, 214, 34, 12))
