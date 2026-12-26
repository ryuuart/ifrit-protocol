"""The sheet the screen and its making lie on: its grid, how a figure is headed, its few sizes of lettering, and what ties a
figure to the place of the screen that it explains.

Six columns of 364 stand 24 apart between margins of 48, and eight rows of 209 stand 24 apart under a head. The screen is
the four middle columns of the first four rows. All else is a figure, and has whole cells.
"""

from typing import NamedTuple

from sigil.elements import box, canvas, row, text

from sigil import Graphics, Path

from .metal import bar, lit, reach_of, relief
from .tree import SKILLS

MARGIN, GUTTER, COLUMN, ROW, HEAD = 48, 24, 364, 209, 96
WIDTH = 2 * MARGIN + 6 * COLUMN + 5 * GUTTER
HEIGHT = HEAD + 8 * ROW + 7 * GUTTER + MARGIN
FACE = "Fontin, 'Iowan Old Style', Palatino, serif"
TITLE, WORDS, NOTE = 17, 13, 12  # the heads of figures, what is read in them, and the least of the lettering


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


SCREEN = cells(1, 0, 4, 4)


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
    struck: str = "#a99a78"  # what is set out with compass and rule
    faint: str = "#4d4636"  # and the circles and edges that only help it
    pale: str = "#a9bcf5"  # a line between two orbits, and any sum worked in blue


class Showing(NamedTuple):
    """What the figures are drawn from: the round, the view of the screen, and the time as far as the tree is concerned."""
    play: object
    colors: Colors
    hands: dict  # the colour of whoever pays
    scale: float  # of the screen, in pixels to a unit
    middle: tuple  # what of the tree is in the middle of it
    view: tuple  # how wide and tall a piece of the tree it shows
    price: int  # what a point costs to give back
    found: list  # every skill of the tree that the search finds
    seconds: object  # of the round, live
    moment: object  # the same, standing while nothing on the tree changes
    hovered: object  # the skill that a real pointer is on, live, or none
    now: object  # what is taken, by how long, live
    told: object  # the skill that the card is of, live, or none
    way: object  # the skills of the way that is looked at, live
    searching: object  # whether the word is written whole, live


def numeral(number, colors, size=19):
    return box(text(str(number), font_size=NOTE, color=colors.cream, line_height=1), width=size, height=size, border_radius=size / 2,
               border=(1, "solid", colors.struck), background=colors.ground, align_items="center", justify_content="center",
               padding="0 0 1px", flex_shrink=0)


def figure(number, title, caption, room, colors, *held, count=None, beside=False):
    """A figure in its cells: a fine rule, its number and title, its count at the other end, one line that says what it is,
    ``beside`` the title where there is width for it, and what it holds, which is placed in what of the room is left."""
    said = text(caption, font_size=NOTE + 0.5, color=colors.ash, line_height=1.25)
    head = row(numeral(number, colors), text(title, font_size=TITLE, color=colors.cream, line_height=1.1, white_space="nowrap", flex_shrink=0), said if beside else None,
               box(flex=1), text(count, font_size=WORDS, color=colors.ash, white_space="nowrap", flex_shrink=0) if count is not None else None, gap=9, align_items="center", height=20)
    under = 34 if beside else 52
    return box(head, None if beside else said, box(*held, position="absolute", left=0, top=under, width=room.width, height=room.height - under),
               padding="8px 0 0", gap=5, border_top=(1, "solid", "#5b4c31"), **room.where)


def within(room, beside=False):
    """How wide and tall the room of a figure is under its head."""
    return room.width, room.height - (34 if beside else 52)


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


class Tie(NamedTuple):
    """The numbers of the figures that explain a place of the screen, the place, how far from it its line begins, and the side
    of the frame that the line goes to."""
    numbers: tuple
    x: float
    y: float
    clear: float
    side: str


def ties(marks, visible, to_screen, scale, colors):
    """From each place that is explained, a fine line straight to the frame, and there the numbers of its figures.

    The line is laid under the skills: it is broken wherever it would run through the frame of one. `route.wire` finds a
    way about things with bends in it; a line that is to be followed by eye over a crowded field is best without one.

    A place that is not in view has none, and one that is further from its side than half the screen has its numbers beside it
    and no line."""
    marks = [tie for tie in marks if 0 <= tie.x <= SCREEN.width and 0 <= tie.y <= SCREEN.height]

    def is_far(tie):
        return tie.side != "foot" and abs(tie.x - {"left": 0, "right": SCREEN.width}[tie.side]) > SCREEN.width * 0.55

    def draw(pen):
        for tie in marks:
            if is_far(tie):
                continue
            level = tie.side != "foot"
            start, across = (tie.x, tie.y) if level else (tie.y, tie.x)
            end = {"left": 0, "right": SCREEN.width, "foot": SCREEN.height}[tie.side]
            onward = 1 if end > start else -1
            breaks = []
            for one in visible:
                x, y = to_screen(SKILLS[one].at)
                along, off = (x, y - across) if level else (y, x - across)
                reach = reach_of(SKILLS[one].kind) * scale + 3
                if abs(off) < reach:
                    half = (reach * reach - off * off) ** 0.5
                    breaks.append((along - half, along + half))
            at, last = sorted((start + onward * tie.clear, end))
            pieces = []
            for near, far in sorted(breaks):
                if far > at and near < last:
                    pieces.append((at, near))
                    at = max(at, far)
            pieces.append((at, last))
            pen.stroke([(colors.cream + "c0", 1.1), ("#0a0a0bd0", 4)])
            for near, far in pieces:
                if far - near > 1:
                    pen.line(*((near, across, far, across) if level else (across, near, across, far)))
            if last - at < 2 and not pieces[:-1]:
                continue
            pen.no_stroke()
            pen.fill(colors.cream)
            pen.circle(*((start + onward * tie.clear, across) if level else (across, start + onward * tie.clear)), 2.4)
            pen.no_fill()

    def label(tie):
        many = len(tie.numbers)
        side = {"left": {"left": -18, "top": tie.y - 9.5}, "right": {"left": SCREEN.width - 1, "top": tie.y - 9.5},
                "foot": {"left": tie.x - 9.5 * many - 1 * (many - 1), "top": SCREEN.height - 3}}[tie.side]
        if is_far(tie):
            side = {"left": tie.x + tie.clear if tie.side == "right" else tie.x - tie.clear - 19, "top": tie.y - 9.5}
        return row(*[numeral(one, colors) for one in tie.numbers], position="absolute", gap=2,
                   flex_direction="row" if tie.side == "foot" else "column", **side)

    return canvas(draw, position="absolute", inset=0), [label(tie) for tie in marks]

