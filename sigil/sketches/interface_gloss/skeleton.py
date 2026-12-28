"""The skeleton of the player: which picture each piece is cut from, where in it, and where the piece lands in the window.

This is all that the program knew of a skin. The rectangles are its own and no
skin could move, add or resize one, so whatever is painted inside a rectangle
of a picture is what stands at one place of the window. Every number is a
whole pixel. There is no colour here and no material.

The window with the keys is 275 by 116 and never anything else. The list is as
wide, and grows downward by the height of one tile of its sides.
"""

from typing import NamedTuple

WIDTH, HEIGHT = 275, 116
LIST_HEIGHT = 2 * HEIGHT                        # a head of 20, a foot of 38 and six tiles of 29 between them

# The pictures of a skin, and how large each is. A picture of volume or of balance that ends above its thumb has none.
FILES = {"main": (WIDTH, HEIGHT), "titlebar": (344, 87), "cbuttons": (136, 36), "numbers": (99, 13), "text": (155, 18), "posbar": (307, 10),
         "volume": (68, 433), "balance": (68, 433), "shufrep": (92, 85), "monoster": (56, 24), "playpaus": (42, 9), "pledit": (276, 111)}


class Cut(NamedTuple):
    """A piece: its picture, its size, where it lands, and the corner of each of its forms in the picture."""
    file: str
    width: int
    height: int
    lands: tuple[int, int]
    forms: tuple


REST, PRESSED, ON, ON_PRESSED = 0, 1, 2, 3      # the forms of a key, and of a switch, which has two more
LIT, UNLIT = 0, 1                               # those of the title bar, and of the two words for the channels
LEVELS = 28                                     # how many grounds volume and balance have, one for each step of the slider

CUTS = {
    "bar": Cut("titlebar", WIDTH, 14, (0, 0), ((27, 0), (27, 15))),
    "options": Cut("titlebar", 9, 9, (6, 3), ((0, 0), (0, 9))),
    "minimise": Cut("titlebar", 9, 9, (244, 3), ((9, 0), (9, 9))),
    "shade": Cut("titlebar", 9, 9, (254, 3), ((0, 18), (9, 18))),
    "close": Cut("titlebar", 9, 9, (264, 3), ((18, 0), (18, 9))),
    # The strip of five letters: at rest, and once for each letter that may be held.
    "strip": Cut("titlebar", 8, 43, (10, 22), ((304, 0), *((304 + 8 * letter, 44) for letter in range(5)))),
    "state": Cut("playpaus", 9, 9, (26, 28), ((0, 0), (9, 0), (18, 0))),
    "mono": Cut("monoster", 27, 12, (212, 41), ((29, 0), (29, 12))),
    "stereo": Cut("monoster", 29, 12, (239, 41), ((0, 0), (0, 12))),
    "volume": Cut("volume", 68, 13, (107, 57), tuple((0, 15 * level) for level in range(LEVELS))),
    "balance": Cut("balance", 38, 13, (177, 57), tuple((9, 15 * level) for level in range(LEVELS))),
    "equaliser": Cut("shufrep", 23, 12, (219, 58), ((0, 61), (46, 61), (0, 73), (46, 73))),
    "list": Cut("shufrep", 23, 12, (242, 58), ((23, 61), (69, 61), (23, 73), (69, 73))),
    "position": Cut("posbar", 248, 10, (16, 72), ((0, 0),)),
    "previous": Cut("cbuttons", 23, 18, (16, 88), ((0, 0), (0, 18))),
    "play": Cut("cbuttons", 23, 18, (39, 88), ((23, 0), (23, 18))),
    "pause": Cut("cbuttons", 23, 18, (62, 88), ((46, 0), (46, 18))),
    "stop": Cut("cbuttons", 23, 18, (85, 88), ((69, 0), (69, 18))),
    "next": Cut("cbuttons", 22, 18, (108, 88), ((92, 0), (92, 18))),
    "eject": Cut("cbuttons", 22, 16, (136, 89), ((114, 0), (114, 16))),
    "shuffle": Cut("shufrep", 47, 15, (164, 89), ((28, 0), (28, 15), (28, 30), (28, 45))),
    "repeat": Cut("shufrep", 28, 15, (210, 89), ((0, 0), (0, 15), (0, 30), (0, 45))),
}
KEYS = "previous", "play", "pause", "stop", "next"

# The thumbs of the three sliders. Each lands at the left end of its run, and is moved along it by up to so many pixels.
THUMBS = {
    "position": Cut("posbar", 29, 10, (16, 72), ((248, 0), (278, 0))),
    "volume": Cut("volume", 14, 11, (107, 58), ((15, 422), (0, 422))),
    "balance": Cut("balance", 14, 11, (177, 58), ((15, 422), (0, 422))),
}
RUNS = {"position": 219, "volume": 51, "balance": 24}

# What the program writes by itself, a cell at a time, and where the bars are drawn.
DIGIT, DIGITS = (9, 13), ((48, 26), (60, 26), (78, 26), (90, 26))
LETTER, TITLE, RATE, CLOCK = (5, 6), (111, 27, 31), (111, 43), (156, 43)      # the title has room for so many letters
VIEW = 24, 43, 76, 16
LETTERS = ("abcdefghijklmnopqrstuvwxyz\"@   ", "0123456789….:()-'!_+\\/[]^&%,=$#", "   ?*")
CELLS = {letter: (LETTER[0] * column, LETTER[1] * line) for line, letters in enumerate(LETTERS) for column, letter in enumerate(letters) if letter != " "}
CELLS[" "] = 150, 0
STRIP = {"O": (3, 8), "A": (11, 7), "I": (18, 7), "D": (25, 8), "V": (33, 7)}     # how far down the strip each letter is, and how high

# The list: its corners, and the tiles that fill what is between them. Lit and unlit are one above the other, where there are two.
FRAME = {
    "left": Cut("pledit", 25, 20, (0, 0), ((0, 0), (0, 21))),
    "title": Cut("pledit", 100, 20, (87, 0), ((26, 0), (26, 21))),
    "right": Cut("pledit", 25, 20, (250, 0), ((153, 0), (153, 21))),
    "over": Cut("pledit", 25, 20, (25, 0), ((127, 0), (127, 21))),
    "before": Cut("pledit", 12, 29, (0, 20), ((0, 42),)),
    "after": Cut("pledit", 20, 29, (255, 20), ((31, 42),)),
    "foot": Cut("pledit", 125, 38, (0, LIST_HEIGHT - 38), ((0, 72),)),
    "end": Cut("pledit", 150, 38, (125, LIST_HEIGHT - 38), ((126, 72),)),
}
HANDLE = Cut("pledit", 8, 18, (260, 20), ((52, 53), (61, 53)))
PAGE = 12, 20, 243, LIST_HEIGHT - 58            # where the list itself is written
RUNNING = 191, LIST_HEIGHT - 15                 # where its foot has the time


def rectangles() -> int:
    """How many rectangles the program cuts out of the pictures of one skin."""
    pieces = sum(len(cut.forms) for cuts in (CUTS, THUMBS, FRAME) for cut in cuts.values())
    return 1 + pieces + len(HANDLE.forms) + 10 + len(CELLS)
