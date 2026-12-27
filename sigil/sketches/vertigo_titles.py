"""The titles of Vertigo: an eye stained red, the title growing from its pupil, and spirals burned in by a point of light.

Saul Bass's sequence of 1958 with John Whitney's figures, half a minute long
and then over again. A grey eye opens and floods with red, which is the same
eye printed in another ink. A pendulum swings in two directions at once over
a plate that turns, and its point of light burns the line it follows into the
plate; where the line crosses itself the light adds up. The display titles
are capitals in outline, which the picture shows through, and the credits
solid ones of the same Clarendon.

EDIT THESE FIRST
  FIGURES — each spiral: its inks, how often it swings across and down, how it dies away and when it is drawn.
  CREDITS — each card: its words, where they stand and when, and how long they take to grow out of the pupil.
  GREY, STAINED — the inks the eye is printed in, for its shadows, its middle tones and its lights.
  LOOP — the seconds after which it all begins again.
"""

from math import pi, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Frame, Gradient, Graphics, Path, arrange, brush, color, motion, sketch, text, use_frame, use_time
from sigil.compositor import layer, stack
from sigil.elements import image
from sigil.fills import grain
from sigil.signals import computed

WIDTH, HEIGHT = 1480, 800
PUPIL = WIDTH / 2, HEIGHT / 2
IRIS_RADIUS, PUPIL_RADIUS = 232, 64
LOOP = 32
FILM = 24                   # frames of film a second, each with a grain of its own
SAMPLES = 900               # places worked out to a turn of the pendulum
STRETCH = 90                # places to a stretch of the line, short enough that none crosses itself
CLARENDON = "Superclarendon, Rockwell, Bodoni 72, serif"

GREY = "#060708", "#6d6f6a", "#e8e6de"
STAINED = "#120003", "#b0121e", "#ff9a7e"


class Figure(NamedTuple):
    """One spiral. The pendulum's own time is an angle, which goes round `turns` times while the figure is drawn."""

    ink: str
    glow: str
    across: int             # swings to a turn
    down: int
    phase: float            # degrees by which the swing across is ahead
    damping: float
    rise: float             # the angle over which the swing builds from rest, or 0 to begin at full swing
    precession: float       # how far the plate turns while the pendulum goes one radian on
    turns: int
    radius: float
    start: float            # seconds
    drawn: float
    end: float


FIGURES = [
    Figure("#ffd6b8", "#ff2a18", 5, 4, 0, 0.012, 3, 0.035, 6, 272, start=4, drawn=5.5, end=12),
    Figure("#6f9dff", "#1c46ff", 2, 1, 45, 0.011, 0, 0.030, 10, 276, start=11, drawn=5, end=18),
    Figure("#b78cff", "#6420ff", 5, 3, 60, 0.013, 0, 0.028, 8, 280, start=16.6, drawn=5.2, end=23.6),
    Figure("#ffa048", "#ff4a00", 3, 2, 90, 0.010, 0, 0.032, 10, 280, start=22.2, drawn=5, end=31.2),
]


class Credit(NamedTuple):
    words: str
    x: float                # the middle of the card
    y: float
    size: float
    ink: str
    start: float
    end: float
    outline: bool = False
    grow: float = 0         # seconds to open out of the pupil, or 0 to fade in where it stands


CREDITS = [
    Credit("JAMES STEWART", 352, 436, 28, "#050403", 0.7, 2.3),
    Credit("KIM NOVAK", 1136, 410, 28, "#050403", 0.9, 2.3),
    Credit("IN ALFRED HITCHCOCK'S", 740, 528, 24, "#050403", 2.2, 8.4),
    Credit("VERTIGO", 740, 404, 156, "#f4eee2", 2.6, 8.6, outline=True, grow=1.7),
    Credit("WITH BARBARA BEL GEDDES      TOM HELMORE", 740, 676, 26, "#ede6d8", 12.2, 15.8),
    Credit("MUSIC BY BERNARD HERRMANN", 740, 676, 26, "#ede6d8", 17.8, 21.6),
    Credit("TITLE DESIGN BY SAUL BASS", 740, 676, 26, "#ede6d8", 23.2, 26.8),
    Credit("DIRECTED BY", 740, 326, 24, "#ede6d8", 27.6, 31.6),
    Credit("ALFRED HITCHCOCK", 740, 408, 92, "#f4eee2", 27.9, 31.6, outline=True),
]

UPPER_LID = Path.from_svg("M150 444 C380 116 1066 86 1330 384")
LOWER_LID = Path.from_svg("M1330 384 C1040 684 420 700 150 444")
OPENING = Path.from_svg("M150 444 C380 116 1066 86 1330 384 C1040 684 420 700 150 444 Z")

POINT = Gradient.radial(0, 0, 32, [("white", 0), ("white", 0.08), ("rgb(255 242 228 / 55%)", 0.22),
                                   ("rgb(255 228 204 / 14%)", 0.5), ("rgb(255 228 204 / 0%)", 1)])


def during(time, start, end, rise, fall):
    """How much there is at a time of what comes at `start` over `rise` seconds and is gone at `end`, after `fall`."""
    return motion.envelope(time - start, end - start - fall, attack=rise, release=fall)


def eye(inks) -> Graphics:
    """The eye in one set of inks: every tone in it is a lightness from 0 to 1, printed in them."""
    shadow, middle, light = inks

    def tone(lightness, alpha=1.0):
        mixed = (color.mix(shadow, middle, lightness * 2, "srgb-linear") if lightness < 0.5 else
                 color.mix(middle, light, lightness * 2 - 1, "srgb-linear"))
        return color.with_alpha(mixed, alpha)

    def glow(radius, *stops, x=PUPIL[0], y=PUPIL[1]):
        return Gradient.radial(x, y, radius, [(tone(*lightness), place) for *lightness, place in stops])

    def shade(line, lightness, alpha, widths, rise=0.0):
        """A soft edge: many see-through strokes, each wider than the last and that much further up."""
        for index, width in enumerate(widths):
            pen.stroke(tone(lightness, alpha))
            pen.stroke_width(width)
            pen.path(line.transformed((1, 0, 0, 1, 0, -rise * index)))

    pen = Graphics(WIDTH, HEIGHT)
    pen.stroke_linecap("round")
    pen.no_stroke()
    pen.fill(glow(820, (0.30, 0), (0.17, 0.55), (0.03, 1)))
    pen.rect(0, 0, WIDTH, HEIGHT)

    # The crease over the lid, in the shadow of the brow.
    pen.no_fill()
    with pen.state():
        pen.translate(0, -112)
        shade(UPPER_LID, 0.05, 0.035, range(10, 130, 6), rise=1.5)
        pen.translate(0, 16)
        shade(UPPER_LID, 0.08, 0.7, [3])

    with pen.layer(clip=OPENING):
        pen.no_stroke()
        pen.fill(glow(640, (0.86, 0), (0.66, 0.6), (0.34, 1)))
        pen.rect(0, 0, WIDTH, HEIGHT)

        # The iris, crossed by its fibres, with a ragged ring where they gather.
        pen.fill(glow(IRIS_RADIUS, (0.04, 0), (0.10, 0.27), (0.62, 0.33), (0.46, 0.55), (0.38, 0.86), (0.12, 1)))
        pen.circle(*PUPIL, IRIS_RADIUS)
        fibres = [0.44 + 0.12 * (fibre % 2) + motion.random(fibre, -0.015, 0.015, seed="fibre") for fibre in range(121)]
        with pen.layer(blend_mode="soft-light"):
            pen.fill(Gradient.conic(*PUPIL, tau / 4, tau / 4 + tau,
                                    [((grey, grey, grey), fibre / 120) for fibre, grey in enumerate(fibres)]))
            pen.circle(*PUPIL, IRIS_RADIUS)
        pen.no_fill()
        reach = motion.random(np.arange(180), 102, 114, seed="ring")
        angle = np.arange(180) / 180 * tau
        shade(Path.polygon(np.stack([PUPIL[0] + reach * np.cos(angle), PUPIL[1] + reach * np.sin(angle)], axis=1)),
              0.12, 0.55, [5])
        shade(Path.circle(*PUPIL, IRIS_RADIUS - 3), 0.05, 0.85, [12])
        pen.no_stroke()
        pen.fill(tone(0))
        pen.circle(*PUPIL, PUPIL_RADIUS)

        # The lid's shadow on the eye, then the window caught in it.
        pen.no_fill()
        shade(UPPER_LID, 0.02, 0.05, range(8, 176, 7))
        pen.no_stroke()
        window = dict(x=PUPIL[0] + 78, y=PUPIL[1] - 70)
        pen.fill(glow(46, (1, 0.95, 0), (1, 0.55, 0.3), (1, 0, 1), **window))
        pen.circle(*window.values(), 46)

    # The rims of the lids and the lashes, which lean toward the temple.
    pen.no_fill()
    shade(UPPER_LID, 0.04, 1, [6])
    shade(LOWER_LID, 0.62, 0.8, [2.5])
    pen.no_stroke()
    pen.fill(tone(0.03, 0.95))
    for index in range(150):
        stray = motion.random(index, -1, 1, seed="upper")
        along = 0.05 + 0.92 * (index + stray) / 150
        length = (26 + 46 * sin(along * pi)) * motion.random(index, 0.6, 1.1, seed="length")
        lash(pen, arrange.on_path(UPPER_LID, f"{along:%}"), ((stray - 0.3) * 14, -length * 0.55),
             (length * 0.7 * (0.2 + 0.8 * along), -length * 0.25), 2.6)
    for index in range(44):
        stray = motion.random(index, -1, 1, seed="lower")
        along = 0.10 + 0.8 * (index + stray) / 44
        length = 18 + 8 * stray
        lash(pen, arrange.on_path(LOWER_LID, f"{along:%}"), (-3, length * 0.8),
             (-length * 0.4 * (1 - along), length * 0.2), 1.5)
    return pen


def lash(pen, root, lean, curl, weight):
    """A hair that sets out the way it leans, curls off it and thins to its tip."""
    hair = Path()
    hair.move_to(root.x, root.y)
    hair.quadratic_curve_to(root.x + lean[0] / 2, root.y + lean[1] / 2,
                            root.x + lean[0] + curl[0], root.y + lean[1] + curl[1])
    pen.path(brush.ribbon(hair, (weight, weight * 0.1)))


class Spiral:
    """A figure with its whole line worked out: where the light hangs, and where it falls on the plate turning under it."""

    def __init__(self, figure: Figure):
        self.figure = figure
        angle = np.linspace(0, figure.turns * tau, figure.turns * SAMPLES + 1)
        swing = figure.radius * np.exp(-figure.damping * angle)
        if figure.rise:
            swing *= 1 - np.exp(-angle / figure.rise)
        hangs = swing * (np.sin(figure.across * angle + np.radians(figure.phase)) + 1j * np.sin(figure.down * angle))
        falls = hangs * np.exp(-1j * figure.precession * angle)
        self.hangs = np.stack([hangs.real, hangs.imag], axis=1)
        self.falls = np.stack([falls.real, falls.imag], axis=1)

    def draw(self, canvas, time):
        figure = self.figure
        there = during(time, figure.start, figure.end, 0.3, 1.6)
        if not there:
            return
        # The plate turns on at its own pace after the light has gone out.
        progress = (time - figure.start) / figure.drawn
        reached = int(min(progress, 1) * (len(self.falls) - 1))
        with canvas.state(), canvas.layer(opacity=there):
            canvas.rotate(figure.precession * figure.turns * tau * progress)
            canvas.no_fill()
            for first in range(0, reached, STRETCH):
                burned = Path.polygon(self.falls[first:min(first + STRETCH, reached) + 1], closed=False)
                for ink, alpha, width in ((figure.glow, 0.14, 9), (figure.ink, 0.9, 1.3)):
                    with canvas.layer(blend_mode="plus-lighter"):
                        canvas.stroke(color.with_alpha(ink, alpha))
                        canvas.stroke_width(width)
                        canvas.path(burned)
        if progress < 1:
            with canvas.state(), canvas.layer(opacity=min(1, progress / 0.02, (1 - progress) / 0.04)):
                canvas.translate(*self.hangs[reached])
                canvas.no_stroke()
                canvas.fill(POINT)
                canvas.circle(0, 0, 32)


class Card:
    """A credit with its words set."""

    def __init__(self, credit: Credit):
        self.credit = credit
        self.words = text.layout(credit.words, font_family=CLARENDON, font_size=credit.size, color=credit.ink,
                                 font_weight=700 if credit.outline else 400,
                                 letter_spacing=credit.size * (0.03 if credit.outline else 0.16))

    def draw(self, canvas, time):
        credit = self.credit
        there = during(time, credit.start, credit.end, 0.25 if credit.grow else 0.4, 0.6)
        if not there:
            return
        with canvas.state(), canvas.layer(opacity=there):
            canvas.translate(credit.x, credit.y)
            if credit.grow:
                canvas.scale(motion.tween(time, 0.02, 1, credit.grow, credit.start, "cubic-out"))
            place = -self.words.width / 2, self.words.lines[0].baseline - self.words.height / 2
            canvas.no_fill()
            if not credit.outline:
                canvas.fill(credit.ink)
                canvas.text(self.words, *place)
                return
            width = max(1.4, credit.size / 70)
            with canvas.layer(blur=3):                  # a soft dark under the line holds it over a bright field
                canvas.stroke("rgb(0 0 0 / 44%)")
                canvas.stroke_width(width + 3)
                canvas.text(self.words, *place)
            canvas.stroke(credit.ink)
            canvas.stroke_width(width)
            canvas.text(self.words, *place)


@sketch(size=(WIDTH, HEIGHT), capture_at=5.2, tags=("Studies/Motion", "Motion/Trajectories"))
def vertigo_titles():
    grey, stained = eye(GREY), eye(STAINED)
    spirals = [Spiral(figure) for figure in FIGURES]
    cards = [Card(credit) for credit in CREDITS]
    canvas, clock = Graphics(WIDTH, HEIGHT), use_time()

    @use_frame
    def draw(frame: Frame):
        time = frame.time % LOOP
        canvas.clear("black")
        canvas.image(grey, opacity=during(time, 0, 2.4, 0.8, 0.1))
        canvas.image(stained, opacity=during(time, 2, 9, 0.2, 1.4))
        with canvas.state():
            canvas.translate(*PUPIL)
            for spiral in spirals:
                spiral.draw(canvas, time)
        for card in cards:
            card.draw(canvas, time)

    def printed():
        film = grain("#808080", amount=0.4, size=1.4, seed=int(clock() * FILM))
        return stack(canvas, layer(film, opacity=0.06))

    return image(computed(printed), width=WIDTH, height=HEIGHT)
