"""Springs and oscillators: a panel that snaps between two places on a spring
stepped at every step of the clock, a colour that settles, a flash and a wobble for each hit,
three oscillators at one rate, and the three words for stillness.

A spring is a state, not a function of time: a position and a velocity,
stepped toward a target that is allowed to move. Everything else on the
page is read from a time: the oscillators from the clock, the flash and
the wobble from the age of the last hit.

EDIT THESE FIRST
  SNAP, SETTLE — each spring's period in seconds and its damping ratio.
  DWELL — seconds at each place before the target moves.
  WAVES — the three oscillators: a wave, a rate in hertz, and a duty for the square.
"""

from dataclasses import dataclass
from math import cos, exp, floor, radians, sin, sqrt, tau

from sigil import color, kit, motion, sketch
from sigil.compose import Element, Page, column, div, row, text
from sigil.compositor import solid, stack

WIDTH, HEIGHT = 1280, 720
GROUND = "#0f1115"
TRACK_INK = "#22262e"
INK = "#f1efe9"
QUIET = "#8a909a"
COOL = "#4d7cff"
WARM = "#ff8a3d"
STRIKE = "#fff1c2"

TRACK = 980
PANEL = 220
PLACES = (120.0, TRACK - PANEL - 120.0)  # the two places the panel snaps between
DWELL = 3.0
HIT_SPEED = 150.0  # a crossing faster than this, in units a second, is a hit
SNAP = (0.6, 0.45)  # rings, then rests
SETTLE = (0.9, 1.0)  # arrives without crossing
WAVES = [("sine", 0.6, 0.5), ("triangle", 0.6, 0.5), ("square", 0.6, 0.3)]


@dataclass(frozen=True)
class Spring:
    """Where a spring is: its value and the velocity it holds it with."""

    value: float = 0.0
    velocity: float = 0.0

    def step(self, target: float, elapsed: float, period: float, damping: float) -> "Spring":
        """The spring ``elapsed`` seconds later, flying at ``target``.

        ``period`` is how long one ring would take with no damping.
        ``damping`` under one overshoots and rings; one or more arrives as
        fast as it can without crossing. The flight is solved, not
        integrated, so a step of any length lands where many short ones do.
        """
        if elapsed <= 0.0:
            return self
        rate = tau / period
        offset = self.value - target
        if damping < 1.0:
            ringing = rate * sqrt(1.0 - damping * damping)
            fade = exp(-damping * rate * elapsed)
            swing = (self.velocity + damping * rate * offset) / ringing
            along, across = cos(ringing * elapsed), sin(ringing * elapsed)
            moved = fade * (offset * along + swing * across)
            speed = -damping * rate * moved + fade * ringing * (swing * along - offset * across)
        else:
            fade = exp(-rate * elapsed)
            slope = self.velocity + rate * offset
            moved = fade * (offset + slope * elapsed)
            speed = fade * (self.velocity - rate * slope * elapsed)
        return Spring(target + moved, speed)

    def settled(self, target: float, slack: float = 0.5) -> bool:
        """Within ``slack`` of the target and slower than ``slack`` a second."""
        return abs(self.value - target) <= slack and abs(self.velocity) <= slack


def decay(age: float, time_constant: float) -> float:
    """One at the moment something happened, falling toward zero for as long as it is remembered."""
    return exp(-age / time_constant)


def flash(age: float, attack: float, time_constant: float, rest: float = 0.0) -> float:
    """Up to one over ``attack``, then down toward ``rest``; zero before the event."""
    if age < 0.0:
        return 0.0
    if age < attack:
        return age / attack
    return rest + (1.0 - rest) * decay(age - attack, time_constant)


def oscillate(wave: str, t: float, hertz: float, duty: float = 0.5) -> float:
    """A wave between -1 and 1 at ``t``; every wave starts its cycle at the same moment."""
    phase = t * hertz % 1.0
    if wave == "sine":
        return sin(phase * tau)
    if wave == "triangle":
        shifted = phase + 0.75
        return 4.0 * abs(shifted - floor(shifted) - 0.5) - 1.0
    return 1.0 if phase < duty else -1.0


def label(content: str, size: float = 12, ink: str = QUIET, **style) -> Element:
    return text(content, font_family=kit.MONO, font_size=size, letter_spacing=2, color=ink, **style)


def answer(word: str, question: str, yes: bool) -> Element:
    return row(
        label(word.upper(), 12, INK, width=110),
        label(question, 12, width=330),
        label("YES" if yes else "NO", 12, WARM if yes else QUIET),
        gap=16,
    )


@sketch(size=(WIDTH, HEIGHT), capture_at=0.3)
class Springs:
    def setup(self) -> None:
        self.page = Page(WIDTH, HEIGHT)
        self.travel = Spring(PLACES[0])  # the place, with its own velocity
        self.warmth = Spring()  # 0 cool, 1 warm
        self.toward = 1
        self.hit_at = -10.0
        self.stepping = False

    def update(self) -> None:
        clock = self.context.clock
        self.toward = 1 - int(clock.time / DWELL) % 2  # which place the panel is sent to
        target = PLACES[self.toward]
        before = self.travel.value - target
        self.travel = self.travel.step(target, clock.delta, *SNAP)
        crossed = before * (self.travel.value - target) < 0
        if crossed and abs(self.travel.velocity) > HIT_SPEED:
            self.hit_at = clock.time
        self.warmth = self.warmth.step(self.toward, clock.delta, *SETTLE)
        self.stepping = True

    def draw(self):
        time = self.context.clock.time
        age = time - self.hit_at
        # The outline of the place the panel lands on flares and cools to a
        # dim rest; the other one stays dim.
        strikes = [0.2, 0.2]
        strikes[self.toward] = flash(age, 0.03, 0.3, rest=0.2)
        shake = 5 * decay(age, 0.2) * sin(age * 40)  # degrees

        marks = [
            div(position="absolute", left=left, top=0, width=PANEL, height=150, border_radius=14,
                border=f"3px solid {STRIKE}", opacity=strike)
            for left, strike in zip(PLACES, strikes)
        ]
        panel = column(
            label("PANEL", 12, INK),
            text("Snap", font_size=34, color=INK),
            gap=8, padding=18, width=PANEL, height=150, border_radius=14,
            background=color.css(color.mix(COOL, WARM, self.warmth.value)),
            position="absolute", left=0, top=0,
            translate=(self.travel.value, 0), rotate=radians(shake),
        )
        stage = div(marks, panel, position="relative", width=TRACK, height=150, border_radius=14,
                    background=TRACK_INK)
        heading = column(
            text("SPRINGS", font_size=40, letter_spacing=6, color=INK),
            label("A POSITION AND A VELOCITY, STEPPED TOWARDS A TARGET"),
            gap=8,
        )
        # Three questions that all sound like "has it stopped?". A place
        # stepped by the clock could always move, and the clock moves it at
        # every step after the first frame; only the spring can say it is at rest.
        stillness = column(
            answer("declared", "could the place move?", True),
            answer("running", "is the clock moving anything?", self.stepping),
            answer("settled", "has the spring come to rest?", self.travel.settled(PLACES[self.toward])),
            gap=10,
        )
        self.page.render(column(
            heading, stage, row(stillness, self.oscillators(time), gap=80),
            width=WIDTH, height=HEIGHT, padding=(56, 150), gap=56, font_family=kit.SANS,
        ))
        return stack(solid(GROUND), self.page)

    def oscillators(self, t: float) -> Element:
        lanes = [
            column(
                div(width=18, height=18, border_radius=9, background=WARM,
                    translate=(0, motion.remap(oscillate(wave, t, hertz, duty), -1, 1, 36, -36))),
                label(wave.upper(), 10),
                gap=48, align_items="center", padding_top=40, width=90,
            )
            for wave, hertz, duty in WAVES
        ]
        return row(lanes, gap=8)
