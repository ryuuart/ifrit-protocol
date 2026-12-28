"""Lampshell: tangerine plastic with a lamp behind it, cut to its own outline.

Light comes through the sheet from one lamp behind the middle, and there is
less of it with every pixel away from there. Some runs along inside the sheet
and leaves where the sheet ends, so the last two pixels are bright again. A
rib is where there is more plastic to come through, and is darker, with one
side that catches the lamp. All of that is five oranges: what lies between two
of them is a dither.

What is cut away was told as a list of points, and the program cut it with no
soft edge. It can take off only what no rectangle needs, so the outline runs
round the controls: a cap, a waist, and a foot with a scoop in it.

A key is a round boss of the same plastic, thicker, and so redder. Its
rectangle is not round. The corners are the shell again, painted to match,
and do not move when the boss goes down. The one white pixel on it is the
room's lamp, and is gone when the boss leans away from it.
"""

import numpy as np

from interface_gloss.letters import DRIVEN, FAT, NARROW_SMALL, SIGNS, SMALL, barred, spelled
from interface_gloss.skeleton import KEYS, LEVELS, ON, ON_PRESSED, PRESSED
from interface_gloss.skin import Book, Cel, Skin, frame, handles, rounded, thumbs

COLORS = {
    "o1": "#a83408", "o2": "#d4510c", "o3": "#f07316", "o4": "#fb9a35", "o5": "#ffc568", "white": "#fff4dc",
    "burnt": "#6d1e05", "soot": "#1d0d06", "off": "#38190a", "ember": "#a4500f", "amber": "#ffa21f", "hot": "#ffe08a",
}
ORANGES = "o1", "o2", "o3", "o4", "o5"
LAMP_AT = 137, 66                               # behind the window, in its pixels


def shell() -> np.ndarray:
    """What is not cut away: how far in from the outline each pixel is, of three round forms that run into each other."""
    y, x = np.mgrid[:116, :275]

    def box(left, top, right, foot, radius):
        deep = np.full((116, 275), -99.0)
        deep[top:foot, left:right] = rounded(right - left, foot - top, radius)
        return deep

    cap, waist, foot = box(0, 0, 275, 19, 8), box(7, 6, 270, 100, 2), box(0, 67, 275, 116, 23)
    joined = np.maximum(np.maximum(cap, waist), foot)
    # The scoop under the foot: the arc of a wide circle.
    scoop = np.hypot((x + 0.5 - 137.5) / 9.5, y + 0.5 - 118.5) - 8.5
    return np.minimum(joined, np.where(y > 106, scoop * 1.4, 99))


def lit_through(cel: Cel, deep: np.ndarray, x0: int = 0, y0: int = 0, ribs: bool = True):
    """The sheet with the lamp behind it."""
    y, x = np.mgrid[y0:y0 + cel.height, x0:x0 + cel.width]
    far = np.hypot((x - LAMP_AT[0]) / 190, (y - LAMP_AT[1]) / 92)
    level = 1.02 - 0.86 * far
    if ribs:
        side = np.minimum(x, 274 - x)
        rib = (y > 20) & (y < 108) & (side < 10)
        level = level - np.where(rib & (y % 6 < 2), 0.30, 0.0) + np.where(rib & (y % 6 == 2), 0.14, 0.0)
    level = np.where(deep < 2.2, np.maximum(level + 0.42, 0.72), level)
    cel.tones(level, *ORANGES)
    cel.stamp(deep < 1.05, 0, 0, "o1")                              # the edge itself, seen from outside, is cut and not polished


def sunk(cel: Cel, radius: float = 4):
    """A window in the shell, on the dark of the case: its wall is as thick as the sheet, and light leaves by it."""
    deep = rounded(cel.width, cel.height, radius)
    down = np.arange(cel.height)[:, None]
    cel.stamp(deep > 0, 0, 0, "burnt")
    cel.stamp((deep > 0) & (deep <= 1) & (down > cel.height / 2), 0, 0, "o5")
    cel.stamp(deep > 1, 0, 0, "soot")


def boss(cel: Cel, deep: np.ndarray, x: int, y: int, down: bool, on: bool = False, glint: int | None = None):
    """A boss on the shell: a dark seam round it, thick plastic in it, and light at its foot, where the lamp behind gets out."""
    high, wide = deep.shape
    part = cel.part(x, y, wide, high)
    row = (np.arange(high)[:, None] + 0.5) / high
    level = (0.10 + 0.55 * row ** 2) if not on else (0.75 + 0.25 * row)
    if down:
        level = level * 0.55 + 0.45 * row ** 3
    part.tones(level, *ORANGES, "hot", where=deep > 0)
    part.stamp((deep > 0) & (deep <= 1), 0, 0, "burnt")
    if down:
        part.stamp((deep > 1) & (deep <= 2.1) & (row < 0.45), 0, 0, "burnt")        # the shell's own wall, over the edge that went in
    else:
        part.stamp((deep > 1) & (deep <= 2) & (row < 0.4), 0, 0, "o4")
        part.stamp(np.ones((1, 2), bool), max(wide // 4, 2) if glint is None else glint, 3 if high > 9 else 2, "white")


def skin() -> Skin:
    book = Book(COLORS)
    main = book.main
    deep = shell()
    lit_through(main, deep)
    sunk(main.part(20, 20, 86, 43))
    sunk(main.part(108, 23, 160, 14))
    main.part(24, 43, 76, 16).stamp(np.add.outer(np.arange(16) % 2, np.arange(76) % 2) == 2, 0, 0, "off")
    for x in 48, 60, 78, 90:
        main.stamp(leaning("abcdefg"), x, 26, "off")
    for y in 30, 35:
        main.rect(73, y, 2, 2, "amber")
    sunk(main.part(109, 40, 19, 12), 3)
    sunk(main.part(154, 40, 14, 12), 3)
    for words, x in ("kbps", 130), ("khz", 170):
        main.write(words, SMALL, x, 43, "burnt")
    for place, letter in enumerate("oaidv"):
        main.write(letter, SMALL, 12, 24 + 8 * place, "burnt")
    main.stamp(SIGNS["wave"], 251, 93, "o5")
    main.stamp(SIGNS["wave"], 251, 92, "burnt")
    sunk(main.part(16, 73, 248, 7), 3.5)
    # Two pins that hold the shell to the case, seen through it.
    for x, y in (241, 108), (22, 107):
        pin = rounded(7, 7, 3.5)
        main.stamp(pin > 0, x, y - 1, "o1")
        main.stamp(pin > 1.6, x, y - 1, "o3")
    book.ground()

    words = spelled("lampshell", FAT, 2)
    for form, cel in book.forms("bar"):
        left = (275 - words.shape[1]) // 2
        if form:
            cel.turned({"o5": "o4", "o4": "o3", "o3": "o2", "o2": "o1"})
        # Letters that stand up from the shell are thicker than it.
        cel.stamp(words, left, 5, "o5" if form == 0 else "o3")
        cel.stamp(words, left, 4, "burnt")
        cel.stamp(words, left, 3, "o1" if form == 0 else "burnt")
    main.part(0, 0, 275, 14).pixels[:] = book.piece("bar").pixels
    for sign in "options", "minimise", "shade", "close":
        for form, cel in book.forms(sign):
            cel.pixels[:] = book.place(sign).pixels
            boss(cel, rounded(9, 9, 4.5), 0, 0, form == 1)
            cel.sign(sign, "white" if form == 0 else "o5")
    for form, cel in book.forms("strip"):
        if form:
            cel.write("oaidv"[form - 1], SMALL, 2, 2 + 8 * (form - 1), "white")
    for form, sign in enumerate(("playing", "paused", "stopped")):
        cel = book.piece("state", form)
        cel.fill("soot")
        cel.sign(sign, "amber" if form < 2 else "ember")
    for channel, letters in ("mono", SMALL), ("stereo", SMALL | NARROW_SMALL):
        for form, cel in book.forms(channel):
            if not form:                                            # white lies on the shell, and has a shade under it
                cel.write(channel, letters, 1, 3, "burnt")
            cel.write(channel, letters, 1, 2, "o2" if form else "white")

    for level, cel in book.forms("volume"):
        sunk(cel.part(0, 3, 66, 7), 3.5)
        cel.rect(3, 5, 2 * level + 5, 3, "ember")
        cel.rect(3, 6, 2 * level + 5, 1, "amber")
    for level, cel in book.forms("balance"):
        sunk(cel.part(0, 3, 38, 7), 3.5)
        spread = 1 + 15 * level // (LEVELS - 1)                     # light from the middle, as far to both sides as the slider is to one
        cel.rect(19 - spread, 5, 2 * spread, 3, "ember")
        cel.rect(19 - spread, 6, 2 * spread, 1, "amber")

    for sign in *KEYS, "eject":
        for form, cel in book.forms(sign):
            size = min(cel.height, 17)
            left = (cel.width - 1 - size) // 2
            boss(cel, rounded(size, size, size / 2), left, 0, form == PRESSED)
            mask = SIGNS[sign]
            x, y = left + (size - mask.shape[1] + 1) // 2, (size - mask.shape[0]) // 2 + 1
            cel.stamp(mask, x, y, "white" if form == 0 else "o5")
    for switch, words in ("shuffle", "shuffle"), ("repeat", "loop"), ("equaliser", "eq"), ("list", "pl"):
        for form, cel in book.forms(switch):
            down, on = form in (PRESSED, ON_PRESSED), form in (ON, ON_PRESSED)
            boss(cel, rounded(cel.width - 1, cel.height, 6), 0, 0, down, on)
            letters = spelled(words, SMALL)
            cel.stamp(letters, (cel.width - letters.shape[1]) // 2, (cel.height - 6) // 2 + (cel.height > 12), "burnt" if on else "o5" if down else "white")

    def slide(cel, down):
        """A bead on the slot, with the slot under it: nothing of it is round but its ends."""
        cel.fill("burnt")
        cel.rect(0, 0, cel.width, 1, "o3")
        cel.rect(0, cel.height - 1, cel.width, 1, "o3")
        boss(cel, rounded(cel.width, cel.height, 5), 0, 0, down, glint=3)
        cel.rect(cel.width // 2, 3, 1, cel.height - 5, "burnt")
        cel.rect(cel.width // 2 + 1, 3, 1, cel.height - 5, "o3" if down else "o5")
    for name in "position", "volume", "balance":
        thumbs(book, name, slide)

    book.letters(SMALL, "amber", "soot")

    def figure(cel, digit):
        """Seven little lamps under slanted windows. One that is lit is hottest along its middle."""
        cel.fill("soot")
        cel.stamp(leaning("abcdefg"), 0, 0, "off")
        driven = leaning(DRIVEN[digit])
        cel.stamp(driven, 0, 0, "amber")
        core = driven & np.pad(driven, ((0, 0), (1, 0)))[:, :-1] & np.pad(driven, ((0, 0), (0, 1)))[:, 1:]
        cel.stamp(core & (np.arange(13)[:, None] % 6 != 1), 0, 0, "hot")
        for bar in set(DRIVEN[digit]) & set("bcef"):
            upright = leaning(bar)
            cel.stamp(upright & np.pad(upright, ((0, 0), (1, 0)))[:, :-1], 0, 0, "hot")
    book.digits(figure)
    frame(book, box_of_shell)
    handles(book, lambda cel, down: (cel.fill("soot"), boss(cel, rounded(8, 18, 4), 0, 0, down)))

    bars = ["hot"] * 3 + ["amber"] * 6 + ["o3"] * 4 + ["ember"] * 3
    view = ["soot", "off", *bars, "hot", "amber", "o3", "amber", "hot", "white"]
    return book.finished("Lampshell", "plastic, lit from behind and cut out", view, ("amber", "hot", "soot", "off"),
                         ("Trebuchet MS.ttf", "Verdana.ttf", "DejaVuSans.ttf"), deep > 0)


def leaning(bars: str) -> np.ndarray:
    """The bars of a digit with the upper half of it one pixel further right."""
    cell = barred(bars)
    cell[:6] = np.pad(cell[:6], ((0, 0), (1, 0)))[:, :-1]
    return cell


def box_of_shell(cel: Cel, lit: bool):
    """The list. The list of points knew no name for this window, so it is a whole rectangle in every skin."""
    deep = rounded(275, cel.height, 1)
    # Its light is the same from tile to tile, as far as the tiles go: brighter toward the middle rows of the head alone.
    x = np.arange(275)
    level = 0.62 - 0.30 * (np.abs(x - 137) / 137) ** 2
    level[25:250] = 0.52
    cel.tones(np.broadcast_to(np.round(level * 4) / 4, (cel.height, 275)), *ORANGES)

    cel.stamp((deep < 2.2) & (deep > 1), 0, 0, "o5")
    cel.stamp(deep <= 1, 0, 0, "o1")
    for row in range(cel.height):
        if 20 <= row < 194 and (row - 20) % 29 % 6 < 2:
            for left, wide in (2, 7), (270, 3):
                cel.rect(left, row, wide, 1, "o2")
    words = spelled("skins", SMALL, 2)
    cel.stamp(words, 138 - words.shape[1] // 2, 6, "o5")
    cel.stamp(words, 138 - words.shape[1] // 2, 5, "burnt" if lit else "o1")
    for left, top, wide, high in (10, 18, 247, 178), (258, 18, 12, 178), (186, 213, 34, 12):
        part = cel.part(left, top, wide, high)
        part.fill("soot")
        part.edge("burnt", "o5", "burnt", "o5")
    cel.write("press a name", SMALL, 14, 217, "burnt")
