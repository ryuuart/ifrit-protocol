"""The sheet the screen and its making lie on: its grid, how a figure is headed, its three sizes of lettering, and how a place
of the screen is marked with the number of the figure that explains it.

Six columns of 364 stand 24 apart between margins of 48, and under a head rows of 92.5 stand 24 apart. The screen is the four
middle columns of the first eight rows. All else is a figure, and has whole cells.
"""

from math import cos, dist, hypot, sin, tau
from typing import NamedTuple

from sigil import Graphics, Path
from sigil.color import mix
from sigil.elements import box, canvas, row, text

from .metal import bar, lit, relief

MARGIN, GUTTER, COLUMN, ROW, HEAD, ROWS = 48, 24, 364, 92.5, 104, 22
WIDTH = 2 * MARGIN + 6 * COLUMN + 5 * GUTTER
HEIGHT = round(HEAD + ROWS * (ROW + GUTTER) - GUTTER + MARGIN)
FACE = "Fontin, 'Iowan Old Style', Palatino, serif"
TITLE, WORDS, NOTE = 24, 17, 15  # the heads of figures, what is read in them, and the least of the lettering
DISPLAY = 36  # the head of the sheet, and the count of points on the screen


class Room(NamedTuple):
    left: float
    top: float
    width: float
    height: float

    @property
    def where(self):
        return {"position": "absolute", "left": self.left, "top": self.top, "width": self.width, "height": self.height}


def cells(column, down, columns=1, rows=1):
    """The room of so many cells of the grid from one on, counted from nought."""
    return Room(MARGIN + column * (COLUMN + GUTTER), HEAD + down * (ROW + GUTTER),
                columns * (COLUMN + GUTTER) - GUTTER, rows * (ROW + GUTTER) - GUTTER)


SCREEN = cells(1, 0, 4, 8)


class Colors(NamedTuple):
    """What each thing on the page is drawn in, as the sketch states it."""
    ground: str
    iron: str
    line: str
    reach: str
    taken: str
    way: str
    first: str
    second: str
    found: str
    cream: str
    ash: str
    gives: str
    saying: str
    struck: str = "#b3a481"  # what is set out with compass and rule
    faint: str = "#5a513f"  # and the circles and edges that only help it
    quiet: str = "#7d725b"  # what is there and not come to yet, in a figure

    @property
    def pale(self):
        """What is worked out, in the colour of what is looked at but light enough to be read."""
        return mix(self.way, "#ffffff", 0.52)


class Showing(NamedTuple):
    """What the figures are drawn from: the round, the view of the screen, and the time as far as the tree is concerned."""
    play: object
    colors: Colors
    hands: dict  # the colour of whoever pays
    scale: float  # of the screen, in pixels to a unit
    middle: tuple  # what of the tree is in the middle of it
    price: int  # what a point costs to give back
    found: list  # every skill of the tree that the search finds
    seconds: object  # of the round, live
    moment: object  # the same, standing while nothing on the tree changes
    hovered: object  # the skill that a real pointer is on, live, or none
    now: object  # what is taken, by how long, live
    told: object  # the skill that is spoken of, live, whether or not its card is up
    way: object  # the skills of the way that is looked at, live
    costs: object  # how many points the skill that is spoken of is away, live
    searching: object  # whether the word is written whole, live
    seen: object  # the piece of the tree that is on the screen, as its middle and its width and height, live

    def color_of(self, one, now, way=(), idle=None):
        """What a skill is dressed in: by whose points it is taken, by being looked at, or as it stands."""
        if one in now:
            return self.hands[self.play.hands[one]]
        return self.colors.way if one in way else idle or self.colors.quiet


NUMERAL = 24


def numeral(number, colors, **style):
    return box(text(str(number), font_size=NOTE, color=colors.cream, line_height=1), width=NUMERAL, height=NUMERAL, border_radius=NUMERAL / 2,
               border=(1, "solid", colors.struck), background=colors.ground, align_items="center", justify_content="center",
               padding="0 0 1px", flex_shrink=0, **style)


UNDER, BESIDE = 68, 44  # how far down in its room a figure begins, with its caption under the title or beside it


def figure(number, title, caption, room, colors, *held, count=None, beside=False):
    """A figure in its cells: a fine rule, its number and title, its count at the other end, one line that says what it is,
    ``beside`` the title where there is width for it, and what it holds, which is placed in what of the room is left."""
    said = text(caption, font_size=NOTE, color=colors.ash, line_height=1.2, white_space="nowrap")
    many = text(count, font_size=NOTE, color=colors.ash, line_height=1.2, white_space="nowrap", flex_shrink=0) if count is not None else None
    head = row(numeral(number, colors), text(title, font_size=TITLE, color=colors.cream, line_height=1.1, white_space="nowrap", flex_shrink=0),
               said if beside else None, box(flex=1), many if beside else None, gap=10, align_items="center", height=28)
    return box(head, None if beside else row(said, box(flex=1), many, gap=8), box(*held, position="absolute", left=0, top=BESIDE if beside else UNDER,
                                                                                    width=room.width, height=within(room, beside)[1]),
               padding="7px 0 0", gap=5, border_top=(1, "solid", "#5b4c31"), **room.where)


def within(room, beside=False):
    """How wide and tall the room of a figure is under its head."""
    return room.width, room.height - (BESIDE if beside else UNDER)


def say(pen, words, x, y, color, size=NOTE, align="left", **style):
    """A label in a drawing, its baseline at ``y``."""
    with pen.state():
        pen.no_stroke()
        pen.fill(color)
        pen.text_style(FACE, size, font_variant_numeric="lining-nums tabular-nums", **style)
        pen.text_align(align)
        pen.text(words, x, y)


def number(value):
    """A number as it is set: in thousands, and with a minus and not a hyphen."""
    return f"{value:,}".replace("-", "\u2212")


def points(many):
    return f"{many} point{'s' * (many != 1)}"


class Bench:
    """A drawing that is struck and lit: its colours, its heights, and what of it is dressed in light and how that glows."""

    def __init__(self, width, height):
        self.size = width, height
        self.pens = self.cold, self.stands, self.dress, self.glow = [Graphics(width, height) for _ in range(4)]
        for pen, color in (self.cold, "#0a0a0b"), (self.stands, "#000000"):
            pen.no_stroke()
            pen.fill(color)
            pen.rect(0, 0, width, height)

    def at(self, x, y, scale):
        return _Moved(self.pens, x, y, scale)

    def shown(self):
        return lit(self.cold, relief(self.stands), self.stands, self.dress, self.glow, self.size)


class _Moved:
    def __init__(self, pens, x, y, scale):
        self.pens, self.place = pens, (x, y, scale)

    def __enter__(self):
        for pen in self.pens:
            pen.push()
            pen.translate(*self.place[:2])
            pen.scale(self.place[2])
        return self.pens

    def __exit__(self, *_):
        for pen in self.pens:
            pen.pop()


FRAME = 12  # how much of the gutter the moulding round the screen takes


def moulding():
    """Two fine bars of brass round the screen, in the gutter, so that nothing of the tree is under them."""
    width, height = SCREEN.width + 2 * FRAME, SCREEN.height + 2 * FRAME
    bench = Bench(width, height)
    for inset, wide, high in ((4.5, 5, 0.85), (10, 1.6, 0.4)):
        path = Path.rect(inset, inset, width - 2 * inset, height - 2 * inset)
        bench.cold.no_fill()
        bench.cold.stroke("#6d5b3c")
        bench.cold.stroke_width(wide)
        bench.cold.path(path)
        bar(bench.stands, path, wide, 0.1, high, 8)
    return box(position="absolute", left=SCREEN.left - FRAME, top=SCREEN.top - FRAME, width=width, height=height, background=bench.shown())


class Mark(NamedTuple):
    """A place of the screen that figures explain: their numbers, its middle, and half the width and the height of it."""
    numbers: tuple
    x: float
    y: float
    wide: float
    tall: float


def mark(place, crowd, colors):
    """Four fine corners about a place, and beside them the numbers of its figures where they lie over least.

    ``crowd`` is what else is about: places, each with how far it reaches."""
    x, y, wide, tall = place[1:]
    long = min(7, wide * 0.6, tall * 0.6)
    across = NUMERAL * len(place.numbers) + 3 * (len(place.numbers) - 1)

    def hides(at):
        cx, cy = at
        if not (across / 2 + 6 < cx < SCREEN.width - across / 2 - 6 and 18 < cy < SCREEN.height - 18):
            return 1e6
        return sum(max(0, reach + 12 - hypot(max(abs(px - cx) - across / 2 + 12, 0), py - cy)) for px, py, reach in crowd if dist((px, py), at) < 160)

    spots = [(x + (wide + across / 2 + 2 + off) * (sin(turn) if abs(sin(turn)) < 0.9 else (1 if sin(turn) > 0 else -1)), y - (tall + NUMERAL / 2 + 2 + off) * cos(turn))
             for off in (0, 7, 16) for turn in (tau * at / 16 for at in range(16))]
    cx, cy = min(spots, key=hides)

    def corners(pen):
        for paint, weight in (("#0a0a0bc0", 3.6), (colors.cream, 1.3)):
            pen.no_fill()
            pen.stroke(paint)
            pen.stroke_width(weight)
            for right in (-1, 1):
                for down in (-1, 1):
                    px, py = x + right * wide, y + down * tall
                    pen.path(Path.polygon([(px - right * long, py), (px, py), (px, py - down * long)], closed=False))

    return [canvas(corners, position="absolute", inset=0),
            row(*[numeral(one, colors) for one in place.numbers], position="absolute", left=cx - across / 2, top=cy - NUMERAL / 2, gap=3)]


def on_frame(numbers, side, along, colors):
    """The numbers of figures on the frame of the screen, on the side where they stand, each with a short tick inward."""
    held = [numeral(one, colors) for one in numbers]
    tick = box(width=1.2 if side == "foot" else 9, height=9 if side == "foot" else 1.2, background=colors.cream)
    if side == "foot":
        across = NUMERAL * len(numbers) + 3 * (len(numbers) - 1)
        return box(tick, row(*held, gap=3), position="absolute", left=along - across / 2, top=SCREEN.height - 9, width=across, align_items="center")
    parts = [*held, tick] if side == "left" else [tick, *held]
    return row(*parts, position="absolute", top=along - NUMERAL / 2, align_items="center", gap=0, **({"left": -NUMERAL} if side == "left" else {"left": SCREEN.width - 9}))
