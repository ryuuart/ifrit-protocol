"""Sweetwater: blue resin on a ribbed sheet. One panel of light hangs straight above.

The gel of the window beside it asks a program for every place of a key. Here
a key is eighteen rows, and what the lamp does to each was decided once and
drawn. The first is dark, where one looks along the resin. Then comes the
panel's image, in two flat tones; it ends in a hard line, because the panel
does. Under it the resin is at its thickest and bluest, and from there down
the light that went in gathers, and leaves at the foot. What leaves is blue,
so the sheet under the key is, a little.

Five keys are one capsule, poured across five rectangles that the program
will press one at a time. Its round ends have no soft edge: there is a tone
between the blue and the rib that each lies on, picked by eye.
"""

import numpy as np

from interface_gloss.letters import ROUND, SMALL, SOFT, digits, spelled
from interface_gloss.skeleton import KEYS, ON, ON_PRESSED, PRESSED
from interface_gloss.skin import Book, Cel, Skin, frame, handles, rounded, thumbs

COLORS = {
    "sheet": "#fdfdfe", "rib": "#eceff3", "line": "#c5ccd5", "grey": "#8d97a5", "slate": "#5d6878", "ink": "#122a55", "soft": "#93a5c6",
    "rim": "#173a8c", "deep": "#1b5cc9", "blue": "#3884ea", "pale": "#8dc1f7", "lamp": "#cbe5fd", "foot": "#86dcff", "skirt": "#a9bfe0", "cast": "#c9dbf2",
    "clear": "#cfd6de", "clearer": "#e1e6eb",
}
# What a resin is, from the row at its head down: its rim, the two tones of the panel, its depth and what gathers at the foot.
BLUE = {"rim": "rim", "far": "lamp", "near": "pale", "deep": "deep", "body": "blue", "foot": "foot", "skirt": "skirt"}
THIN = BLUE | {"deep": "blue", "body": "pale"}   # a switch has little of it, which takes less of the light, and so its word is seen
CLEAR = {"rim": "grey", "far": "sheet", "near": "sheet", "deep": "clear", "body": "clearer", "foot": "sheet", "skirt": "line"}
HELD = {"rim": "ink", "far": "pale", "near": "blue", "deep": "rim", "body": "deep", "foot": "foot", "skirt": "skirt"}


def poured(cel: Cel, deep: np.ndarray, resin: dict, x: int = 0, y: int = 0):
    """Resin in a form, ``deep`` being how far in from its edge each pixel is."""
    high, wide = deep.shape
    whole = cel.part(x, y, wide, high)
    row = np.arange(high)[:, None] + 0.5
    ends = round(0.47 * high)                                       # the row at which the panel's image ends
    inner = deep > 1.0
    below = np.clip((row - ends) / (high - 1.5 - ends), 0, 1)
    whole.tones(below ** 1.5, resin["deep"], resin["body"], resin["foot"], where=inner & (row > ends))
    whole.stamp(inner & (row < ends), 0, 0, resin["body"])
    # The panel is narrower than the resin: where the round turns away to the sides it shows the dark of the room.
    panel = (deep > 1.6) & (row < ends)
    whole.stamp(panel, 0, 0, resin["near"])
    whole.stamp(panel & (row < 0.6 * ends), 0, 0, resin["far"])
    whole.stamp(inner & (row > ends) & (row < ends + 1), 0, 0, resin["deep"])
    whole.stamp((deep > 0) & (deep <= 1), 0, 0, resin["rim"])
    whole.stamp((deep > -0.62) & (deep <= 0), 0, 0, resin["skirt"])


def capsule(cel: Cel, resin: dict, radius: float = 8.5):
    """A capsule over all of a piece but its last row, where the light that came through lies on the sheet."""
    wide, high = cel.width, cel.height
    cel.part(0, high - 1, wide, 1).tones(0.55 if resin is not CLEAR else 0.0, "rib", "cast", "skirt", where=(np.abs(np.arange(wide) - wide / 2) < wide / 2 - radius / 2)[None])
    poured(cel, rounded(wide, high - 1, radius), resin)


def ribbed(cel: Cel, top: int = 0):
    """The sheet: two rows, and two that are a tone darker, since a rib is round and one half of it leans from the lamp."""
    for row in range(cel.height):
        cel.rect(0, row, cel.width, 1, "sheet" if (row + top) % 4 < 2 else "rib")


def well(cel: Cel):
    """Sunk in the sheet and lined with white: its head is in shade, its foot has the lamp."""
    deep = rounded(cel.width, cel.height, 4)
    cel.stamp(deep > 0, 0, 0, "sheet")
    cel.stamp((deep > 0) & (deep <= 1), 0, 0, "line")
    cel.stamp((deep > 0) & (deep <= 1) & (np.arange(cel.height)[:, None] < 2), 0, 0, "grey")
    cel.stamp((deep > 1) & (np.arange(cel.height)[:, None] == 1), 0, 0, "rib")


def groove(cel: Cel, x: int, y: int, wide: int, high: int, filled: int = 0):
    """A round groove, and so much of it as is filled with resin."""
    deep = rounded(wide, high, high / 2)
    cel.stamp(deep > 0, x, y, "clear")
    cel.stamp((deep > 0) & (np.arange(high)[:, None] == 0), x, y, "grey")
    cel.stamp((deep > 0) & (np.arange(high)[:, None] == high - 1), x, y, "sheet")
    if filled > 1:
        full = (deep > 0) & (np.arange(wide) < filled)
        for row, tone in enumerate(["rim", "lamp", *["deep"] * (high - 4), "blue", "foot"][:high]):
            cel.stamp(full & (np.arange(high)[:, None] == row), x, y, tone)


def title(cel: Cel, words: np.ndarray, lit: bool):
    ribbed(cel)
    cel.rect(0, 0, cel.width, 1, "sheet")
    cel.rect(0, 13, cel.width, 1, "grey" if lit else "line")
    if lit:
        cel.rect(0, 12, cel.width, 1, "line")
    x = (cel.width - words.shape[1]) // 2
    cel.stamp(words, x, 3, "sheet")
    cel.stamp(words, x, 2, "ink" if lit else "grey")


def skin() -> Skin:
    book = Book(COLORS)
    main = book.main
    ribbed(main)
    main.edge("line", "grey", "line", "grey")
    well(main.part(21, 20, 84, 42))
    well(main.part(108, 23, 159, 14))
    for x, wide in (109, 20), (154, 15):
        well(main.part(x, 40, wide, 12))
    for words, x in ("kbps", 131), ("khz", 171):
        main.write(words, SMALL, x, 43, "slate")
    for y in 30, 35:                                                # the two dots of the clock, each a drop of ink
        main.rect(73, y, 2, 2, "ink")
    for place, letter in enumerate("oaidv"):
        main.write(letter, SMALL, 12, 24 + 8 * place, "grey")
    groove(main, 16, 74, 248, 6)
    wave = spelled("w", {"w": np.array([[abs(row - round(3 + 2.4 * np.sin(column / 2.1))) < 1 for column in range(14)] for row in range(7)])})
    for y, tone in (90, "pale"), (96, "blue"):
        main.stamp(wave, 251, y, tone)
    book.ground()

    words = spelled("sweetwater", SOFT)
    for form, cel in book.forms("bar"):
        title(cel, words, form == 0)
    for sign in "options", "minimise", "shade", "close":
        for form, cel in book.forms(sign):
            # A drop of the resin, which says what it is for only once it is pressed.
            cel.pixels[:] = book.piece("bar").part(*{"options": (6, 3), "minimise": (244, 3), "shade": (254, 3), "close": (264, 3)}[sign], 9, 9).pixels
            poured(cel, rounded(9, 9, 4.5), HELD if form else CLEAR if sign == "options" else BLUE)
            if form:
                cel.sign(sign, "lamp")
    main.part(0, 0, 275, 14).pixels[:] = book.piece("bar").pixels
    for form, cel in book.forms("strip"):
        if form:
            top, letter = (2, 10, 17, 24, 32)[form - 1], "oaidv"[form - 1]
            cel.write(letter, SMALL, 2, 2 + 8 * (form - 1), "deep")
            cel.rect(1, top + 7, 6, 1, "blue")
    for form, sign in enumerate(("playing", "paused", "stopped")):
        cel = book.piece("state", form)
        cel.fill("sheet")
        cel.sign(sign, "blue" if form < 2 else "soft")
    for channel in "mono", "stereo":
        for form, cel in book.forms(channel):
            cel.write(channel, SMALL, int(channel == "mono"), 2, "line" if form else "deep")

    for level, cel in book.forms("volume"):
        groove(cel, 1, 4, 64, 6, 7 + 2 * level)
    for level, cel in book.forms("balance"):
        groove(cel, 1, 4, 36, 6)
        for side in 2, 33:                                          # a bead at each end, that fills as the slider nears either
            cel.rect(side, 6, 3, 2, "blue" if level > 20 else "pale" if level > 8 else "line")

    for form in 0, 1:
        with book.spread(KEYS, form) as five:
            capsule(five, BLUE)
            for name in KEYS:
                x, wide = book.across(KEYS, name)
                if form:
                    held = Cel(five.pixels.copy(), five.numbers)
                    capsule(held, HELD)
                    five.part(x, 0, wide, 18).pixels[:] = held.part(x, 0, wide, 18).pixels
                if name != "next":                                  # a wall of the mould, that parts the resin
                    five.rect(x + wide - 1, 2, 1, 14, "rim")
                five.part(x, 0, wide, 17).sign(name, "ink" if not form else "lamp")
    for form, cel in book.forms("eject"):
        capsule(cel, HELD if form else CLEAR, 7.5)
        cel.part(0, 0, 22, 15).sign("eject", "lamp" if form else "slate")
    for switch, words in ("shuffle", "shuffle"), ("repeat", "loop"), ("equaliser", "eq"), ("list", "pl"):
        for form, cel in book.forms(switch):
            capsule(cel.part(0, 0, cel.width - 1, cel.height), {ON: THIN, ON_PRESSED: HELD, PRESSED: HELD}.get(form, CLEAR), 5.5)
            letters = spelled(words, SMALL)
            cel.stamp(letters, (cel.width - 1 - letters.shape[1]) // 2, (cel.height - 6) // 2 - (cel.height > 12), "lamp" if form in (PRESSED, ON_PRESSED) else "ink")

    def drop(cel, down):
        """A drop of resin on the groove, on the piece of groove that it stands on."""
        ribbed(cel, 2)
        cel.rect(0, 3 if cel.width == 14 else 2, cel.width, 6, "clear")
        cel.rect(0, 3 if cel.width == 14 else 2, cel.width, 1, "grey")
        cel.rect(0, 8 if cel.width == 14 else 7, cel.width, 1, "sheet")
        poured(cel, rounded(cel.width, cel.height, 5), HELD if down else BLUE)
    for name in "position", "volume", "balance":
        thumbs(book, name, drop)
    slot = book.piece("position")
    groove(slot, 0, 2, 248, 6)

    book.letters(SMALL, "ink", "sheet")
    full, half = digits(ROUND), digits(ROUND, "+")
    book.digits(lambda cel, digit: (cel.fill("sheet"), cel.stamp(half[digit], 1, 0, "soft"), cel.stamp(full[digit], 1, 0, "ink")))
    frame(book, sheet)
    handles(book, lambda cel, down: (cel.fill("clearer"), poured(cel, rounded(8, 18, 4), HELD if down else BLUE)))

    # The bars are filled as a glass is: pale where the light is let in, at the top.
    bars = ["lamp", "lamp", "pale", "pale", "pale", "blue", "blue", "blue", "blue", "blue", "deep", "deep", "deep", "deep", "deep", "deep"]
    view = ["sheet", "rib", *bars, "rim", "deep", "blue", "deep", "rim", "rim"]
    return book.finished("Sweetwater", "resin, poured across five rectangles", view, ("ink", "deep", "sheet", "cast"),
                         ("Geneva.ttf", "Verdana.ttf", "DejaVuSans.ttf"), rounded(275, 116, 4) > 0)


def sheet(cel: Cel, lit: bool):
    ribbed(cel)
    title(cel.part(0, 0, 275, 14), spelled("skins", SMALL, 2), lit)
    cel.rect(0, 14, 1, 218, "line")
    cel.rect(274, 14, 1, 218, "grey")
    cel.rect(0, 231, 275, 1, "grey")
    cel.rect(11, 19, 245, 176, "grey")
    cel.rect(12, 20, 243, 175, "sheet")
    cel.rect(12, 20, 243, 174, "sheet")
    for x, tone in enumerate(("grey", "clear", "clearer", "clearer", "clearer", "clearer", "clearer", "clearer", "clearer", "line"), 259):
        cel.rect(x, 19, 1, 176, tone)
    cel.write("press a name", SMALL, 14, 217, "slate")
    well(cel.part(186, 214, 34, 13))
