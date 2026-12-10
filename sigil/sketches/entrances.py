"""Entrances and staggers: a grid arriving from its centre, a wipe by columns,
a seeded scatter, a queue arriving row by row and leaving in reverse, a
cursor that eases to each new stop, and a title whose letters rise.

Every entrance is a tween read at the page's time with a delay of its own;
a stagger is only where that delay comes from. The cursor is the one thing
that is not a function of time: its place changes and a CSS transition
carries it there.

EDIT THESE FIRST
  COLUMNS, ROWS — the card grid.
  from_centre() — how the cards' delays spread from the middle.
  QUEUE — the rows that arrive and leave.
  TURN, STOP — seconds between the queue's turns and between the cursor's stops.
"""

import random
from math import hypot

from sigil import color, kit, motion, sketch
from sigil.compose import Element, Page, canvas, column, div, row, text
from sigil.compositor import solid, stack

WIDTH, HEIGHT = 1280, 720
GROUND = "#0d1016"
PANEL = "#161b24"
RULE = "#2a3342"
INK = "#eef1f5"
QUIET = "#8a96a8"
ACCENTS = ["#f2b35e", "#e8806b", "#c77dba", "#7e9de0", "#5fc3c0", "#9ccf6f"]

COLUMNS, ROWS = 6, 4
QUEUE = ["intake", "sorting", "review", "approval", "dispatch", "archive"]
TURN = 3.5
STOP = 0.7
SEED = 11

# The whole of the queue's entrance: the last row's delay and its own tween.
ROW_EACH, ROW_START, ROW_LASTS = 0.12, 0.2, 0.45
QUEUE_SPAN = ROW_START + ROW_EACH * (len(QUEUE) - 1) + ROW_LASTS


def label(content: str, size: float = 12, ink: str = QUIET) -> Element:
    return text(content, font_family=kit.MONO, font_size=size, color=ink)


def title(graphics, t: float) -> None:
    """The title set once, each letter rising into place a beat after the one before."""
    graphics.text_font(kit.SANS, 44)
    graphics.text_style(letter_spacing=8)
    line = graphics.text_layout("ARRIVALS")
    for index, glyph in enumerate(line.glyphs):
        local = (t - motion.stagger(index, "30ms")) / 0.45
        rise = motion.tween(local, 30.0, 0.0, 1.0, easing="expo-out")
        # A letter is opaque well before it lands, so it is seen moving.
        graphics.glyph(line, glyph, 0, rise, paint=color.with_alpha(INK, motion.clamp(local / 0.35)))


def from_centre(index: int) -> float:
    """A card's delay by its distance across the grid from the middle, the middle crowded together."""
    across = index % COLUMNS - (COLUMNS - 1) / 2
    down = index // COLUMNS - (ROWS - 1) / 2
    farthest = hypot((COLUMNS - 1) / 2, (ROWS - 1) / 2)
    return 0.2 + 0.12 * farthest * motion.ease("quad-in")(hypot(across, down) / farthest)


def card(index: int, t: float) -> Element:
    delay = from_centre(index)
    return div(
        label(f"{index + 1:02d}", 11, INK),
        width=104, height=72, padding=10, border_radius=8,
        background=ACCENTS[(index % COLUMNS + index // COLUMNS) % len(ACCENTS)],
        opacity=motion.tween(t, 0.0, 1.0, 0.6, delay, "quad-out"),
        scale=motion.tween(t, 0.4, 1.0, 0.8, delay, "back-out"),
    )


def card_grid(t: float) -> Element:
    return row((card(index, t) for index in range(COLUMNS * ROWS)), flex_wrap="wrap", gap=12,
               width=COLUMNS * 104 + (COLUMNS - 1) * 12)


def wipe(t: float) -> Element:
    """Cells that share a column share a delay, so the block wipes in as one edge."""
    cells = [
        div(width=32, height=12, border_radius=2, background=ACCENTS[4],
            opacity=motion.tween(t, 0.0, 1.0, 0.3, motion.stagger(index % 16, 0.05, 0.25), "quad-out"))
        for index in range(16 * 3)
    ]
    return row(cells, flex_wrap="wrap", gap=4, width=16 * 36 - 4)


def scatter(t: float) -> Element:
    """Dots that land in an order dealt from a seed: the same order at every time."""
    count = 24
    order = random.Random(SEED).sample(range(count), count)
    dots = []
    for place in order:
        delay = motion.stagger(place, 0.04, 0.35)
        dots.append(div(width=14, height=14, border_radius=7, background=ACCENTS[0],
                        translate=(0, motion.tween(t, -18.0, 0.0, 0.4, delay, "quad-out")),
                        opacity=motion.tween(t, 0.0, 1.0, 0.25, delay, "quad-out")))
    return row(dots, gap=10)


def queue_time(t: float) -> float:
    """Seconds into the queue's entrance: forwards on one turn, backwards from its end on the next."""
    turn, since = divmod(t, TURN)
    return since if turn % 2 == 0 else QUEUE_SPAN - since


def queue_row(name: str, index: int, t: float) -> Element:
    delay = motion.stagger(index, ROW_EACH, ROW_START)
    entered = motion.tween(queue_time(t), 0.0, 1.0, ROW_LASTS, delay, "cubic-out")
    return row(
        div(width=6, height=28, border_radius=3, background=ACCENTS[index]),
        label(f"{index + 1}", 12, QUIET),
        text(name, font_size=17, color=INK),
        key=name, gap=14, align_items="center", padding=(10, 14), border_radius=6, background=PANEL,
        opacity=entered, translate=(48 * (1 - entered), 0),
    )


def queue(t: float) -> Element:
    # The column keeps the rows' height, so what is under it stays put
    # while the queue is empty.
    return column((queue_row(name, index, t) for index, name in enumerate(QUEUE)), gap=10,
                  height=len(QUEUE) * 48 + (len(QUEUE) - 1) * 10)


def cursor(stop: int) -> Element:
    stops = [div(width=8, height=8, border_radius=4, background=RULE) for _ in QUEUE]
    # The pill is told only where it stands. It keeps its identity by key,
    # so when the stop changes the transition eases it from where it is.
    pill = div(key="pill", width=24, height=8, border_radius=4, background=INK,
               position="absolute", left=0, top=0, translate=(stop * 56, 0),
               transition="translate 400ms cubic-bezier(0.33, 1, 0.68, 1)")
    return row(stops, pill, position="relative", gap=48, padding=(0, 8))


@sketch(size=(WIDTH, HEIGHT), capture_at=0.8)
class Entrances:
    def setup(self):
        self.page = Page(WIDTH, HEIGHT)

    def draw(self):
        t = self.context.clock.time
        left = column(
            label("GRID · FROM THE CENTRE · EASED"),
            card_grid(t),
            label("WIPE · BY COLUMNS"),
            wipe(t),
            label("SCATTER · SEED 11"),
            scatter(t),
            gap=14,
        )
        right = column(
            label("QUEUE · IN, THEN OUT IN REVERSE"),
            queue(t),
            div(height=18),
            label("CURSOR · EASES ON CHANGE"),
            cursor(int(t / STOP) % len(QUEUE)),
            gap=10, width=340,
        )
        self.page.render(column(
            canvas(lambda graphics: title(graphics, t), height=54),
            div(width="100%", height=1, background=RULE),
            row(left, right, gap=56),
            width=WIDTH, height=HEIGHT, padding=(40, 56), gap=22, font_family=kit.SANS,
        ))
        return stack(solid(GROUND), self.page)
