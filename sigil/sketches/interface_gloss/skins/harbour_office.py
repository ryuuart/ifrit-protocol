"""Harbour Office: a set for the shelf, in a walnut cabinet with brass on it. The lamp is the room's, above and in front.

Walnut is a board cut through the rings of a trunk. A ring is pale where the
tree grew in spring and dark where it stopped in autumn, and goes from dark to
pale at once and back slowly; a trunk is a cone, so the cut shows the rings as
long tongues, one within the next, that open toward the root. A few short dark
marks in the pale wood are vessels that the saw laid open. Grain is no ground
for a letter of one pixel: the name is cut in a plate of brass and filled with
black, and the plate is pinned to the rail.

The face is a sheet of champagne metal, ruled so finely that a rule is a row
of pixels. The keys are a piano's: one sees their top and, under it, their
front, which has less of the lamp. A key that is down shows less front, and a
wall of the key beside it.

The readout is a vacuum tube behind black glass. It lights in dots, so close
along a row that they run together, with a dark row between that takes a little
of their light. What is not lit is the phosphor itself, a tone off the black.
Volume has no thumb, since its picture ends above it: the grounds are so many
pictures of one knob, and what turns on it is the line. The fan of light that
turned metal throws stays where the lamp is.
"""

import numpy as np

from interface_gloss.letters import CAPITALS, FOOTED, NARROW, ROUND, SIGNS, digits, spelled
from interface_gloss.skeleton import KEYS, LEVELS, ON, ON_PRESSED, PRESSED
from interface_gloss.skin import Book, Cel, Skin, frame, handles, thumbs

COLORS = {
    "pore": "#241208", "autumn": "#40210f", "late": "#5b3219", "summer": "#744525", "spring": "#8e5a33",
    "tarnish": "#5f4314", "brass": "#a87f2c", "bright brass": "#dbb455", "brass light": "#fbeeb2",
    "rule": "#a59271", "shade": "#bfae8d", "face": "#d3c4a3", "pale": "#e4d8bb", "light": "#f8f0dc",
    "ink": "#2b2117", "black": "#050808", "phosphor": "#10201f", "glass": "#22383a",
    "tube": "#2c8d86", "lit": "#6be6d2", "hot": "#d6fff4", "amber": "#ffb347",
}


def walnut(width: int, height: int, across: float, first: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A board with its grain along it: how far into a year's wood each pixel is, where a year ends, and where a vessel is laid open.

    ``across`` is how far down the board the middle of the trunk lies, and
    ``first`` where along it the outermost tongue has its tip.
    """
    along, down = np.arange(width) + 0.5, np.arange(-1, height + 1)[:, None] + 0.5
    # The cut lies a little more than half a ring off the middle, and nearer to the root by one ring in every so many pixels.
    ring = np.hypot((down - across - 0.6 * np.sin(along / 52)) / 3.4, 0.6) - 0.6 - (along - first) / 120
    year = np.floor(ring)
    # A year ends in one dark row, on the side that is away from the middle of the trunk.
    outward = np.where(down[1:-1] > across, year[2:], year[:-2])
    ends = year[1:-1] != outward
    ends[:, 1:] |= (year[1:-1, 1:] != year[1:-1, :-1]) & (np.abs(down[1:-1] - across) < 1.5)
    into = (ring - year)[1:-1]
    vessel = np.zeros((height, width), bool)
    for row in range(1, height - 1, 3):
        for start in range((row * 37 + 11) % 83, width - 4, 83):
            if (into[row, start:start + 4] < 0.45).all() and not ends[row, start:start + 4].any():
                vessel[row, start:start + 4] = True
    return into, ends, vessel


def board(cel: Cel, across: float, first: float, upright: bool = False):
    pixels = Cel(cel.pixels.T, cel.numbers) if upright else cel
    into, ends, vessel = walnut(pixels.width, pixels.height, across, first)
    pixels.fill("spring")
    pixels.stamp(into > 0.5, 0, 0, "summer")
    pixels.stamp(ends, 0, 0, "autumn")
    pixels.stamp(vessel, 0, 0, "late")


def ruled(cel: Cel, top: float, foot: float):
    """Champagne metal, from so bright at its head to so bright at its foot, every other row the wall of a rule."""
    level = np.linspace(top, foot, cel.height)[:, None] - 0.24 * (np.arange(cel.height)[:, None] % 2)
    cel.tones(np.round(np.clip(level, 0, 1) * 3) / 3, "shade", "face", "pale", "light")


def engraved(cel: Cel, words: str, x: int, y: int):
    """Cut and filled with ink, with the lower wall of the cut in the light."""
    cel.write(words, CAPITALS, x, y + 1, "light")
    cel.write(words, CAPITALS, x, y, "ink")


def key(cel: Cel, down: bool, sign: str = ""):
    """A key of a piano, with the gap at its right side."""
    wide, high = cel.width, cel.height
    front = 1 if down else 4                    # rows of its front that are seen
    drop = 3 if down else 0
    cel.fill("black")
    ruled(cel.part(0, 1 + drop, wide - 1, high - 2 - drop - front), 0.75 if down else 1.1, 0.35 if down else 0.7)
    cel.rect(0, 1 + drop, wide - 1, 1, "face" if down else "light")
    cel.rect(0, high - 1 - front, wide - 1, front, "rule")
    cel.rect(0, high - 1 - front, wide - 1, 1, "shade" if down else "light")            # the arris, which has the lamp
    if down:
        # The wall of the key at each side, that this one has gone down past.
        cel.rect(0, 1, 1, high - 2, "ink")
        cel.rect(wide - 2, 1, 1, high - 2, "ink")
        cel.rect(0, 1, wide - 1, drop, "tarnish")
        cel.rect(0, 1, wide - 1, 1, "black")
    if sign:
        cel.sign(sign, "light", -1, drop // 2)
        cel.sign(sign, "ink", -1, drop // 2 - 1)


def lamp(cel: Cel, x: int, y: int, on: bool):
    """A little window of the same tube."""
    cel.rect(x, y, 5, 3, "black")
    cel.rect(x + 1, y + 1, 3, 1, "hot" if on else "phosphor")
    if on:
        cel.rect(x + 1, y, 3, 1, "tube")
        cel.rect(x + 1, y + 2, 3, 1, "tube")


def knob(cel: Cel, middle: int, turn: float):
    """A turned knob, thirteen across. Its scratches are rings, so the lamp stands on it as a fan, up and down, whichever way it is turned."""
    x, y = np.arange(cel.width) + 0.5 - middle, np.arange(cel.height)[:, None] + 0.5 - cel.height / 2
    far, way = np.hypot(x, y), np.arctan2(x, -y)
    fan = np.cos(way + 0.35) ** 4
    cel.tones(0.15 + 0.85 * fan, "rule", "shade", "face", "pale", "light", where=far < 6.5)
    rim = (far >= 5.4) & (far < 6.5)
    cel.tones(0.5 - 0.5 * y / 6.5, "tarnish", "brass", "bright brass", "brass light", where=rim)
    # The line on it is cut from near the middle to the rim.
    along = x * np.sin(turn) - y * np.cos(turn)
    aside = x * np.cos(turn) + y * np.sin(turn)
    cel.stamp((np.abs(aside) < 0.72) & (along > 0.8) & (along < 5.6), 0, 0, "ink")


def dots(cel: Cel, x: int, y: int, wide: int, high: int, color: str):
    cel.stamp(np.add.outer(np.arange(high) % 2, np.arange(wide) % 2) == 0, x, y, color)


def tubed(cel: Cel, full: np.ndarray, half: np.ndarray):
    """A digit in rows of dots, each row lit whole and the one between by those at both sides of it."""
    cel.fill("black")
    row = np.arange(13)[:, None] % 2
    cel.part(1, 0, 7, 13).stamp(np.broadcast_to(row == 0, (13, 7)), 0, 0, "phosphor")
    cel.stamp(half, 1, 0, "tube")                                   # a dot at the end of a row, half of it lit
    cel.stamp(full, 1, 0, "lit")
    cel.stamp(full & (row == 0), 1, 0, "hot")


def cabinet(cel: Cel, lit: bool, bar: int):
    """What is common to the two windows: the rail with the name let into it, the strip of brass, the cheeks and the face between."""
    wide, high = cel.width, cel.height
    ruled(cel.part(7, bar, wide - 14, high - bar), 0.95, 0.35)
    board(cel.part(0, bar, 7, high - bar), 2.5, 12.0, upright=True)
    board(cel.part(wide - 7, bar, 7, high - bar), 5.5, -40.0, upright=True)
    cel.rect(0, bar, 1, high - bar, "spring")                       # the round of the edge, which has a little of the lamp
    cel.rect(wide - 1, bar, 1, high - bar, "pore")
    cel.rect(6, bar, 1, high - bar, "pore")
    cel.rect(wide - 7, bar, 1, high - bar, "pore")
    cel.rect(7, bar, 1, high - bar, "rule")                         # the face lies behind the cheeks, and is in their shade
    cel.rect(7, high - 2, wide - 14, 1, "rule")
    cel.rect(0, high - 1, wide, 1, "pore")


def rail(cel: Cel, lit: bool):
    board(cel, 7.0, 24.0)
    cel.rect(0, 0, cel.width, 1, "spring")
    if not lit:
        cel.turned({"spring": "summer", "summer": "late"})


def plate(cel: Cel, letters: np.ndarray, top: int, high: int, lit: bool):
    """A plate of brass in the middle of the rail, its words cut and filled with black. Its upper edge has the lamp, and it throws a shade under it."""
    wide = letters.shape[1] + 22
    x = (cel.width - wide) // 2
    cel.rect(x, top + 1, wide, high, "pore")
    face = cel.part(x, top, wide, high)
    tones = ("brass light", "bright brass", "brass") if lit else ("bright brass", "brass", "tarnish")
    face.fill(tones[1])
    face.edge(tones[0], tones[2])
    for pin in 4, wide - 6:
        face.rect(pin, high // 2 - 1, 2, 2, "tarnish" if lit else "pore")
        face.rect(pin, high // 2 - 1, 1, 1, tones[0])
    at = 11, (high - letters.shape[0]) // 2
    face.stamp(letters, at[0], at[1] + 1, tones[0])                 # the lower wall of a cut, which looks up at the lamp
    face.stamp(letters, *at, "pore")


def button(cel: Cel, sign: str, down: bool):
    """A brass pin with its sign cut in the head."""
    cel.edge("tarnish", "pore")
    inner = cel.part(1, 1, 7, 7)
    inner.rows(*(["brass"] * 7 if down else ["brass light", "bright brass", "bright brass", "bright brass", "brass", "brass", "brass"]))
    cel.sign(sign, "pore", 0, int(down))


def skin() -> Skin:
    book = Book(COLORS)
    main = book.main
    cabinet(main, True, 14)
    main.part(0, 14, 275, 3).rows("brass light", "brass", "tarnish")

    # One black glass, with a step in it where the sliders are.
    glass = np.zeros((44, 248), bool)
    glass[:42, :87], glass[:35] = True, True
    face = main.part(0, 0, 268, 116)
    face.stamp(np.pad(glass, 1), 19, 20, "light")                   # the lower lip of the hole, which has the lamp
    face.stamp(np.pad(glass, ((0, 2), (1, 1))), 19, 20, "rule")
    main.stamp(glass, 20, 20, "black")
    main.rect(21, 21, 246, 1, "glass")                              # the lamp's own image, all along the head of it
    dots(main, 24, 43, 75, 15, "phosphor")
    for x in 48, 60, 78, 90:
        for row in range(26, 39, 2):
            main.rect(x + 1, row, 7, 1, "phosphor")
    for y in 30, 34:
        main.rect(72, y, 2, 1, "hot")
        main.rect(72, y + 1, 2, 1, "lit")
    for words, x in ("kbps", 129), ("khz", 169):
        main.write(words, CAPITALS, x, 43, "tube")
    for place, letter in enumerate("oaidv"):
        engraved(main, letter, 12, 24 + 8 * place)

    # The slot of the slider, with its scale over it, and the well of the keys.
    ticks = main.part(18, 69, 244, 3)
    for tick in range(0, 244, 9):
        ticks.rect(tick, 0 if tick % 45 == 0 else 1, 1, 3, "ink")
    main.rect(16, 75, 248, 4, "black")
    main.rect(16, 79, 248, 1, "light")
    main.rect(16, 76, 248, 1, "tarnish")
    main.rect(15, 87, 115, 20, "black")
    main.rect(15, 107, 116, 1, "light")
    for x, wide, high in (135, 23, 18), (163, 76, 17):
        main.rect(x, 88, wide, high, "black")
        main.rect(x, 88 + high, wide, 1, "light")
    main.stamp(SIGNS["wave"], 252, 93, "light")
    main.stamp(SIGNS["wave"], 252, 92, "tarnish")
    book.ground()

    for form, cel in book.forms("bar"):
        rail(cel, form == 0)
        plate(cel, spelled("harbour office", FOOTED, 2), 1, 11, form == 0)
    for sign in "options", "minimise", "shade", "close":
        for form, cel in book.forms(sign):
            button(cel, sign, form == PRESSED)
    # In the window the pins lie on the lit bar, and are there when the bar is not in use.
    main.part(0, 0, 275, 14).pixels[:] = book.piece("bar").pixels

    for form, cel in book.forms("strip"):
        if form:
            letter, top = "oaidv"[form - 1], (2, 10, 18, 26, 34)[form - 1]
            cel.rect(0, top - 1, 7, 7, "black")
            cel.write(letter, CAPITALS, 2, top, "amber")
    for form, sign in enumerate(("playing", "paused", "stopped")):
        cel = book.piece("state", form)
        cel.fill("black")
        cel.sign(sign, ("lit", "amber", "tube")[form])
    for channel in "mono", "stereo":
        for form, cel in book.forms(channel):
            cel.fill("black")
            letters = spelled(channel, CAPITALS if channel == "mono" else CAPITALS | NARROW)
            cel.stamp(letters, 1, 2, "phosphor" if form else "lit")
            if not form:
                cel.rect(1, 9, letters.shape[1], 1, "tube")

    for level, cel in book.forms("volume"):
        turn = np.radians(-135 + 270 * level / (LEVELS - 1))
        engraved(cel, "vol", 6, 4)
        knob(cel, 34, turn)
        for step in range(5):                                       # the wedge that says which way is more
            cel.rect(46 + 3 * step, 8 - step, 1, 2 + step, "ink")
    for level, cel in book.forms("balance"):
        # A knob cannot be had here. The ground is chosen by how far the slider is from the middle, and is not told to which side.
        cel.rect(1, 5, 36, 4, "black")
        cel.rect(1, 9, 36, 1, "light")
        cel.rect(1, 6, 36, 1, "tarnish")
        for step in range(-4, 5):
            cel.rect(18 + 4 * step, 11, 1, 2 if step else 1, "ink")
        cel.rect(18, 0, 1, 2, "ink")
    book.sheets["volume"] = book.sheets["volume"].part(0, 0, 68, 421)       # its thumb is cropped away

    def pin(cel, down):
        """A brass stud, turned to a ball: it has the lamp in its upper half."""
        ruled(cel, 0.62, 0.48)
        cel.rect(0, 4, 14, 4, "black")
        cel.rect(0, 8, 14, 1, "light")
        cel.rect(0, 5, 14, 1, "tarnish")
        ball = cel.part(2, 0, 11, 11)
        x, y = np.arange(11) - 5.0, np.arange(11)[:, None] - 5.0
        ball.tones(0.9 - np.hypot(x + 1.5, y + (0 if down else 2.5)) / 8, "tarnish", "brass", "bright brass", "brass light", where=np.hypot(x, y) < 5.6)
        ball.stamp((np.hypot(x, y) < 5.6) & (np.hypot(x, y) >= 4.6), 0, 0, "tarnish")
    thumbs(book, "balance", pin)

    for sign in *KEYS, "eject":
        for form, cel in book.forms(sign):
            key(cel, form == PRESSED, sign)
    for switch, words in ("shuffle", "shuffle"), ("repeat", "rep"), ("equaliser", "eq"), ("list", "pl"):
        for form, cel in book.forms(switch):
            down = form in (PRESSED, ON_PRESSED)
            key(cel, down)
            lamp(cel, 2, 4 + 2 * down, form in (ON, ON_PRESSED))
            cel.write(words, CAPITALS, 9, 3 + 2 * down, "ink")

    def slide(cel, down):
        cel.fill("black")
        cel.edge("light", "ink", "light", "rule")
        cel.part(1, 1, 27, 8).rows(*["face"] * 8 if down else ["pale", "pale", "face", "face", "face", "shade", "shade", "rule"])
        for groove in 6, 9, 18, 21:                                 # cut across for the thumb to hold by
            cel.rect(groove, 2, 1, 6, "rule")
            cel.rect(groove + 1, 2, 1, 6, "light")
        cel.rect(14, 1, 1, 8, "amber" if down else "tarnish")
    thumbs(book, "position", slide)

    full, half = digits(ROUND), digits(ROUND, "+")
    book.letters(CAPITALS, "lit", "black")
    book.digits(lambda cel, digit: tubed(cel, full[digit], half[digit]))
    frame(book, shelf)
    handles(book, lambda cel, down: (cel.fill("face"), cel.edge("light", "ink", "light", "rule"), cel.rect(2, 8, 4, 1, "ink"), cel.rect(2, 9, 4, 1, "light")))

    # The tube has one colour, and every other row is dark: a bar is a stack of dots. The highest that was reached is a dot of amber.
    bars = ["hot" if row < 4 else "lit" if row < 10 else "tube" for row in range(16)]
    view = ["black", "phosphor", *(color if row % 2 else "black" for row, color in enumerate(bars)), "hot", "lit", "tube", "lit", "hot", "amber"]
    return book.finished("Harbour Office", "walnut, brass, a tube that lights rows", view, ("lit", "hot", "black", "glass"),
                         ("Times New Roman.ttf", "Georgia.ttf", "LiberationSerif-Regular.ttf"))


def shelf(cel: Cel, lit: bool):
    """The list, in the same cabinet. Its rail is cut along the rings, straight from end to end, since the tiles have to meet."""
    cabinet(cel, lit, 18)
    straight = "spring", "summer", "summer", "late", "autumn", "summer", "summer", "late", "late", "autumn", "spring", "summer", "late", "late", "autumn"
    cel.part(0, 0, 275, 15).rows(*(straight if lit else ("late" if tone == "spring" else tone for tone in straight)))
    for x in 0, 268:
        for side in range(6):
            cel.rect(x + side, 20, 1, 174, ("summer", "late", "autumn", "spring", "summer", "late")[side])
    cel.part(0, 15, 275, 3).rows("brass light", "brass", "tarnish")
    plate(cel, spelled("skins", CAPITALS, 4), 2, 11, lit)
    cel.part(7, 18, 261, 176).fill("face")
    cel.rect(10, 18, 247, 177, "ink")
    cel.rect(10, 195, 248, 1, "light")
    cel.rect(257, 18, 1, 177, "light")
    cel.rect(12, 20, 243, 174, "black")
    cel.rect(260, 18, 8, 176, "ink")
    cel.rect(268, 18, 1, 176, "autumn")
    cel.rect(186, LIST_FOOT, 34, 10, "black")
    cel.rect(186, LIST_FOOT + 10, 34, 1, "light")
    engraved(cel, "press a name", 14, LIST_FOOT + 2)


LIST_FOOT = 215                                 # where the foot has the well for the time
