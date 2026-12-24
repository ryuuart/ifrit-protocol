"""Digital rain on an operator's tube: katakana and digits stand in columns, and light falls down them at three depths.

Nothing on the screen falls but the light. Every cell keeps its place and
goes on changing for another glyph of its own kind, the half-width katakana
mirrored and the digits not. One drop falls down each column at a pace of
its own. The glyph under its head is near white and changes fast, a bloom
rides along with it, and the cells it has left fade through the phosphor's
green. The far plane is small, slow and hazed toward cyan and the near one
large and quick, and they sway apart as a camera held by hand would see
them. The title comes out of churning letters, holds and goes back, and a
trace types itself along the top.

EDIT THESE FIRST
  PLANES — for each depth, how large its glyphs are, how its drops fall and trail, and how far it sways.
  KANA, DIGITS, DIGIT_SHARE — what the rain is made of, and how much of it is digits.
  HEAD, PHOSPHOR, DECAYED — the colour under a drop's head, just behind it, and where the tail goes dark.
  TITLE, TITLE_PERIOD — the word that comes out of the rain, and how often.
"""

from dataclasses import dataclass

import numpy as np

from sigil import Gradient, Path, color, glyphs, motion, sketch
from sigil.elements import box, canvas, row, rule, text
from sigil.text import layout

WIDTH, HEIGHT = 1280, 780
KANA = "ｦｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝｰ｢｣･ｧｨｩｪｫｬｭｮｯ"
DIGITS = "012356789#"
DIGIT_SHARE = 1 / 7

HEAD, HAZED = (0.93, 1, 0.95), (0.50, 0.92, 0.86)
# What the colour of a head is multiplied by where its tail begins and where it ends, and in a settled trace.
PHOSPHOR, DECAYED, SETTLED = (0.30, 1, 0.46), (0.02, 0.26, 0.07), (0.34, 0.93, 0.50)

TITLE, TITLE_INK = "THE MATRIX", (0.90, 1, 0.93)
TITLE_PERIOD = 16
TRACE = "TRACE ▸ OPERATOR 04 ▸ CARRIER HELD ▸ 02·19·98 13:24:18 ▸ SIGNAL FOUND █"
TRACE_EACH, TRACE_LASTS, TRACE_PERIOD = 0.046, 11.8, 15.5  # From one letter to the next, one letter's stay, the whole.


@dataclass(frozen=True)
class Plane:
    """One depth of the rain. Its lengths down a column are in cells."""

    name: str
    size: float
    pace: tuple[float, float]  # The slowest drop and the fastest, in cells a second.
    tail: float  # How far behind the head the light has fallen to a third.
    rest: tuple[float, float]  # The least and the most dark between one drop and the next.
    sway: float
    bloom: float = 0  # How wide the bloom about a head is, in cells.
    head: tuple = HEAD
    opacity: float = 1


PLANES = [
    Plane("far", 15, pace=(4, 8), tail=7, rest=(8, 70), sway=4, head=HAZED, opacity=0.62),
    Plane("mid", 22, pace=(6.5, 11), tail=11, rest=(12, 60), sway=11, bloom=2, opacity=0.86),
    Plane("near", 34, pace=(9, 15), tail=13, rest=(14, 50), sway=24, bloom=2.4),
]

BLOOM = Gradient.radial(0, 0, 1, [
    ((0.62, 1, 0.72, 0.66), 0), ((0.26, 0.95, 0.45, 0.40), 0.18), ((0.05, 0.50, 0.18, 0.13), 0.50),
    ((0, 0.2, 0.06, 0), 1),
])


def lit(ink, light, opacity=1.0):
    """A colour as light of another shows it: the two multiplied."""
    return *(own * other for own, other in zip(ink, light)), opacity


class Rain:
    """A plane's cells, each with its glyph, and the drop that falls down each of its columns."""

    def __init__(self, plane):
        self.plane, size, seed = plane, plane.size, plane.name
        width, height = WIDTH + 2 * plane.sway, HEIGHT + 2 * plane.sway
        columns, rows = int(width / (1.5 * size)), int(height / size)
        self.column, self.row = np.meshgrid(np.arange(columns), np.arange(rows))
        # Columns stack from the right, as Japanese is set.
        self.across = width - size / 2 - 1.5 * size * np.arange(columns)
        self.at = np.stack([self.across[self.column], (self.row + 0.5) * size], axis=-1)

        drops = np.arange(columns)
        self.pace = motion.random(drops, *plane.pace, seed=f"{seed} pace")
        self.lap = rows + 3 * plane.tail + motion.random(drops, *plane.rest, seed=f"{seed} rest")
        self.start = self.lap * motion.random(drops, seed=f"{seed} start")

        cell = self.column, self.row
        self.digit = motion.random(cell, seed=f"{seed} digit") < DIGIT_SHARE
        self.rate = motion.random(cell, 0.25, 2.4, seed=f"{seed} rate")
        self.phase = motion.random(cell, seed=f"{seed} phase")

        # The colour of a cell by how much light is left in it, and last the head's own.
        self.colors = np.array([
            lit(plane.head, color.mix(DECAYED, PHOSPHOR, light, space="srgb-linear"), light * plane.opacity)
            for light in np.linspace(0, 1, 256)
        ] + [(*plane.head, plane.opacity)])
        self.marks = [self.mark(character) for character in KANA + DIGITS]

    def mark(self, character):
        """A glyph's outline about the middle of its cell, a kana's mirrored."""
        line = layout(character, font_family="Hiragino Kaku Gothic ProN, Hiragino Sans, Osaka, sans-serif",
                      font_size=self.plane.size, line_height=1)
        hand = -1 if character in KANA else 1
        return line.outline().transformed((hand, 0, 0, 1, -hand * line.width / 2, -line.height / 2))

    def draw(self, graphics, time):
        plane, seed = self.plane, self.plane.name
        head = (self.start + self.pace * time) % self.lap
        since = (head - self.row) % self.lap  # How many cells ago the head passed.
        light = np.exp(-np.maximum(since - 1, 0) / plane.tail)

        # Now and then a cell that is still lit flares as white as the head.
        flare = motion.random((self.column, self.row, int(time * 6)), seed=f"{seed} flare") > 0.99
        colors = self.colors[np.where((since < 1) | flare & (light > 0.25), 256, light * 255).astype(int)]

        turn = np.where(since < 2, time * 14, time * self.rate + self.phase).astype(int)
        chance = motion.random((self.column, self.row, turn), seed=f"{seed} glyph")
        shown = np.where(self.digit, len(KANA) + chance * len(DIGITS), chance * len(KANA)).astype(int)

        with graphics.state():
            graphics.no_stroke()
            graphics.translate(*(motion.noise(time, -2 * plane.sway, 0, frequency=0.06, num_octaves=2,
                                              seed=f"{seed} {way}")
                                 for way in ("across", "down")))
            for index, mark in enumerate(self.marks):
                here = (shown == index) & (light > 0.004)
                graphics.instances(mark, self.at[here], fill=colors[here])
            if plane.bloom:
                graphics.fill(BLOOM)
                reach = plane.bloom / 2 * plane.size
                heads = np.column_stack([self.across, head * plane.size])
                graphics.instances(Path.circle(0, 0, 1), heads, scale=np.full(heads.shape, (reach, 1.35 * reach)),
                                   blend_mode="plus-lighter")


# A letter of the trace, by how far it is through its stay: struck white, held in green, wiped.
STRUCK = motion.keyframes([(0, (1, 1, 1, 0)), (0.004, (1, 1, 1, 1)), (0.045, (*SETTLED, 1)), (0.9, (*SETTLED, 1)),
                           (0.925, (*SETTLED, 0))])
ARRIVAL = motion.keyframes([(0, lit(TITLE_INK, PHOSPHOR, 0)), (0.35, lit(TITLE_INK, PHOSPHOR)), (1, (*TITLE_INK, 1))])


def title(time):
    """The word on a dark of its own: hidden for a while, then out of churning letters, held, and back."""
    shown = motion.clamp(motion.triangle(time + 1, -0.5, 1.7, period=TITLE_PERIOD, phase=-0.25), 0, 1)
    letters = glyphs.scramble(TITLE, shown, each=0, duration=1, frequency=18, settle=(0.35, 0.95))
    return box(box(classes="cover dark", opacity=shown), text(letters, classes="word", color=ARRIVAL(shown)),
               classes="title")


def trace(time):
    """The operator's line, struck letter by letter and wiped in the order it was struck; its cursor blinks."""
    def struck(piece):
        *green, opacity = STRUCK((time % TRACE_PERIOD - motion.stagger(piece.index, TRACE_EACH)) / TRACE_LASTS)
        blink = motion.square(time, 0, 1, period=1.1, duty=0.55) if piece.index == piece.count - 1 else 1
        return dict(tint=(*green, opacity * blink))

    return text(TRACE, classes="trace", move=struck)


STYLESHEET = [
    rule(":root", background="#010302", color=(0.22, 0.40, 0.27),
         font_family="Helvetica Neue, Arial, sans-serif", font_size=10.5, font_weight=500, letter_spacing=2.4),
    rule(".cover", position="absolute", inset=0),
    rule(".tube", border_radius=34, overflow="hidden"),
    rule(".rain", background=Gradient.radial(640, 359, 749, [("#040d07", 0), ("#020503", 0.55), ("#010302", 1)])),
    rule(".title", position="absolute", inset="300px 0", align_items="center", justify_content="center"),
    rule(".dark", background="radial-gradient(#010302f0, #010302b3 30%, #01030200 50%)"),
    rule(".word", font_family="Menlo, SF Mono, monospace", font_weight=700, font_size=68, letter_spacing=22,
         filter="drop-shadow(0 0 9px rgb(41 255 97 / 0.85))"),
    # The glass, from the top: raster lines, a dark at each end for the words, the room's light and the falloff.
    rule(".lines", background="repeating-linear-gradient(#00000029 0 1px, #00000000 1px 3px)"),
    rule(".glass", background=[
        "linear-gradient(#010302eb, #010302b3 29px, #01030200 58px)",
        "linear-gradient(to top, #010302eb, #010302b3 37px, #01030200 74px)",
        Gradient.linear(0, 0, 704, 585, [("#ccffe00f", 0), ("#ccffe003", 0.45), ("#ccffe000", 1)]),
        "radial-gradient(#01030200 39.6%, #010302d9 72%)",
    ]),
    rule(".credits", position="absolute", inset="auto 30px 17px", justify_content="space-between",
         align_items="flex-end"),
    rule(".credit", font_weight=700, color=(0.34, 0.62, 0.40)),
    rule(".trace", position="absolute", left=30, top=22, font_family="Menlo, SF Mono, monospace", font_size=12,
         font_weight=400, letter_spacing=1.1, color=HEAD),
]

CREDITS = row(
    box(text("DIGITAL RAIN · SIMON WHITELEY, ANIMAL LOGIC, 1999", classes="credit"),
        text("THREE DEPTHS OF HALF-WIDTH KATAKANA AND DIGITS · MIRRORED PER GLYPH · THE LIGHT FALLS, THE TYPE STANDS"),
        gap=5),
    text("WAKE UP"),
    classes="credits",
)


@sketch(size=(WIDTH, HEIGHT), capture_at=7)
class MatrixRain:
    def setup(self):
        self.planes = [Rain(plane) for plane in PLANES]

    def draw(self):
        time = self.context.clock.time

        def rain(graphics):
            for plane in self.planes:
                plane.draw(graphics, time)

        return box(
            box(
                canvas(rain, classes="cover rain"),
                title(time),
                box(classes="cover glass"),
                CREDITS,
                box(classes="cover lines"),
                trace(time),
                classes="cover tube",
            ),
            stylesheet=STYLESHEET,
        )
