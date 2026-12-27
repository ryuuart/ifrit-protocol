"""After a hit: a bell that swings and flares and is quiet again, the four curves of an age, and what a second hit does to the first."""

from math import radians

import numpy as np

from sigil import Frame, Graphics, Path, use_frame
from sigil.elements import box, canvas
from sigil.motion import decay, envelope, sine
from sigil.signals import signal

from timing.drawing import ASH, FAINT, INK, PAPER, ROSE, RULE, WARM, filled, stroked, through, words

FADES = 0.5                                     # seconds: the time constant, the one number of a decay
EVERY = 3.0                                     # seconds from one strike to the next, while nobody clicks
SWING = 22                                      # degrees


def swung(age: float) -> float:
    """How far it is turned, so long after it was struck from the left: its lip goes to the right first, which is a turn below nothing."""
    return -SWING * sine(age, frequency=1.45) * decay(age, FADES) if age > 0 else 0.0


LAGS = 0.11                                     # seconds the clapper is behind the bell


def clapper(age: float) -> float:
    """How far the clapper is turned from the middle of the bell: it hangs from the crown and does later what the bell does now."""
    return swung(age - LAGS) - swung(age)


def flash(age: float) -> float:
    """Up at once, and down to a dim rest."""
    return envelope(age, attack=0.03, decay=1.5, sustain=0.2, easing="expo-out")


def _bell() -> Path:
    """Half of it from the crown to the lip, about its yoke, and the same half the other way."""
    return Path.from_svg("M-20 30 C-20 18 20 18 20 30 C44 44 46 96 54 132 C60 158 74 168 88 184 C92 194 86 200 78 200 H-78 C-86 200 -92 194 -88 184 C-74 168 -60 158 -54 132 C-46 96 -44 44 -20 30 Z")


BELL = _bell()
BANDS = [Path.from_svg(f"M{-x} {y} Q0 {y + 5} {x} {y}") for x, y in ((41, 66), (43, 71), (60, 150), (80, 177))]


LARGE = 1.42                                    # units of the page to one of the bell's own


def bell(pen: Graphics, turn: float, ink=INK, width: float = 1.2, fill=None, inside: float | None = None):
    """The bell at a turn, with its bands and with its clapper at a turn ``inside`` it, or its outline alone."""
    whole = inside is not None
    with pen.state():
        pen.rotate(radians(turn))
        stroked(pen, ink, width)
        if whole:                               # it hangs behind, and is seen under the lip
            with pen.state():
                pen.translate(0, 40)
                pen.rotate(radians(inside))
                pen.line(0, 0, 0, 166)
                pen.circle(0, 174, 9)
        if fill:
            pen.fill(fill)
        pen.path(BELL)
        pen.no_fill()
        if whole:
            for band in BANDS:
                pen.path(band)
            pen.line(0, 0, -10, 22)
            pen.line(0, 0, 10, 22)


def hanging(pen: Graphics):
    """The beam, and the bell at every 1/12 of a second after a strike, fainter as what is left of it is less."""
    pen.translate(pen.width / 2 + 18, 34)
    pen.scale(LARGE)
    for step in reversed(range(1, 15)):
        age = step / 12
        with pen.layer(opacity=0.16 + 0.84 * decay(age, FADES)):
            bell(pen, swung(age), INK, 0.9)
    filled(pen, INK)
    pen.rect(-120, -14, 240, 7)
    pen.rect(-9, -8, 18, 9)


AXIS = 5                                        # time constants along every field
CURVES = {
    "Decay": ("decay(age, 0.5)", lambda age: decay(age, FADES), "By a share, not an amount. It has no end."),
    "Flash": ("envelope(age, …, sustain=0.2)", flash, "Up in 30 ms, then down to a dim rest."),
    "Wobble": ("sine(age, …) * decay(age, 0.5)", lambda age: 0.5 + 0.5 * sine(age, frequency=1.45) * decay(age, FADES), "The bell. A swing times what is left."),
    "Envelope": ("envelope(age, 1.4, release=0.7)", lambda age: envelope(age, 1.4, attack=0.42, decay=0.42, sustain=0.6, release=0.7), "It is let go, and has an end."),
}


def field(pen: Graphics):
    """The axis every one of these stands on, marked in time constants."""
    wide, foot = pen.width - 8, pen.height - 16
    stroked(pen, RULE, 1)
    for step in range(AXIS + 1):
        x = wide * step / AXIS
        pen.line(x, 4, x, foot + 4)
        words(pen, "0" if not step else f"{step} τ" if step == 1 else step, x if step else x, foot + 15, 9.5, ASH)
        stroked(pen, RULE, 1)
    stroked(pen, INK, 1)
    pen.line(0, foot, wide, foot)
    return lambda age: wide * age / (AXIS * FADES), lambda level: foot - (foot - 18) * level


def aged(pen: Graphics, name: str):
    x_of, y_of = field(pen)
    curve = CURVES[name][1]
    at = np.linspace(0, AXIS * FADES, 900)
    stroked(pen, INK, 1.7)
    through(pen, [(x_of(age), y_of(curve(age))) for age in at.tolist()])
    if name == "Decay":
        for step in range(1, AXIS + 1):
            left = decay(step * FADES, FADES)
            filled(pen, INK)
            pen.circle(x_of(step * FADES), y_of(left), 2.6)
            words(pen, f"{100 * left:.1f}%" if left < 0.01 else f"{100 * left:.0f}%", x_of(step * FADES) + (3 if step < 3 else 2), y_of(left) - 6, 10, INK, 700, "left" if step < 3 else "center" if step < AXIS else "right")
    if name == "Flash":
        words(pen, "rests at 0.2", x_of(2.4), y_of(0.2) - 6, 10, ASH, align="right")
    if name == "Wobble":
        stroked(pen, FAINT, 1, (3, 3))
        for side in (0.5, -0.5):
            through(pen, [(x_of(age), y_of(0.5 + side * decay(age, FADES))) for age in at[::20].tolist()])
    if name == "Envelope":
        stroked(pen, ASH, 1, (3, 3))
        expo = lambda age: envelope(age, 1.4, attack=0.42, decay=0.42, sustain=0.6, release=0.7, easing="expo-out")
        through(pen, [(x_of(age), y_of(expo(age))) for age in at.tolist()])
        for said, age, up in (("attack", 0.0, 1.05), ("decay", 0.46, 1.05), ("sustain", 0.92, 0.65), ("release", 1.68, 0.5), ("expo-out", 1.02, 0.07)):
            words(pen, said, x_of(age), y_of(up), 9.5, ASH if said == "expo-out" else INK)


AGAIN = 0.18                                    # seconds after the first hit, the second


def twice(pen: Graphics, first, answer, says: float | None):
    """Two hits and what comes of them, the first alone in grey."""
    wide, foot, room = pen.width - 8, pen.height - 6, pen.height - 26
    x_of, y_of = lambda seconds: wide * seconds / 1.2, lambda level: foot - room * level / 1.5
    stroked(pen, INK, 1)
    pen.line(0, foot, wide, foot)
    stroked(pen, RULE, 1)
    pen.line(0, y_of(1), wide, y_of(1))
    at = np.linspace(0, 1.2, 1201).tolist()
    stroked(pen, FAINT, 1.2)
    through(pen, [(x_of(time), y_of(first(time))) for time in at])
    before = first(AGAIN - 1e-6)
    stroked(pen, INK, 1.8)
    through(pen, [(x_of(time), y_of(first(time))) for time in at if time < AGAIN])
    through(pen, [(x_of(time), y_of(answer(time))) for time in at if time >= AGAIN])
    after = answer(AGAIN + (1e-6 if says is None else 0))
    falls = after < before - 0.01
    stroked(pen, WARM if falls else INK, 2.4 if falls else 1.4)
    pen.line(x_of(AGAIN), y_of(before), x_of(AGAIN), y_of(after))
    words(pen, f"{before:.2f} to {after:.2f}", wide, 14, 15, WARM if falls else INK, 700, "right")


WEAKER = 0.4                                    # how strong the second is, of the first
blow = lambda age: decay(age, 0.25)
soft = lambda age: envelope(age, 0.12, attack=0.12, release=0.5)
TWICE = [
    ("Begun again", "0.4 * decay(since_last, 0.25)", blow, lambda time: WEAKER * blow(time - AGAIN), "The last one counts, weaker or not."),
    ("The greatest", "max(first, second)", blow, lambda time: max(blow(time), WEAKER * blow(time - AGAIN)), "The stronger hides the other."),
    ("Added", "first + second", blow, lambda time: blow(time) + WEAKER * blow(time - AGAIN), "Blows heap up. It needs a ceiling."),
    ("Begun again, with an attack", "envelope(since_last, …)", soft, lambda time: soft(time - AGAIN), "It is hit, and falls silent first."),
]


def struck():
    """When it was last struck: every ``EVERY`` seconds, and at each click. It answers the age of that and what a click calls."""
    last, age = [0.0], signal(0.0)
    clicked = [False]

    @use_frame
    def follow(frame: Frame):
        if clicked[0] or frame.time - last[0] >= EVERY - 1e-9:
            last[0], clicked[0] = (frame.time if clicked[0] else last[0] + EVERY * int((frame.time - last[0]) / EVERY + 1e-9)), False
        age.set(frame.time - last[0])

    def strike():
        clicked[0] = True

    return age, strike


def live_bell(age):
    def draw(pen: Graphics):
        now = age()
        pen.translate(pen.width / 2 + 18, 34)
        pen.scale(LARGE)
        flare = flash(now) if now > 0 else 0.2
        bell(pen, swung(now), WARM, 1.4 + 5 * max(0.0, flare - 0.2), ROSE if now < 2.4 else PAPER, clapper(now))
        # The hammer comes to it, and is back before the bell is.
        away = 22 * min(1.0, max(0.0, now / 0.35)) if now < EVERY - 0.12 else 22 * max(0.0, (EVERY - now) / 0.12)
        with pen.state():
            pen.translate(-151, 176)
            stroked(pen, WARM, 2.2)
            pen.line(34 - away, -64, 47 - away, 0)
            pen.fill(PAPER)
            pen.rect(38 - away, -9, 20, 18, 4)
    return draw


def dot(age, name: str):
    def draw(pen: Graphics):
        now = age()
        if now <= AXIS * FADES:
            wide, foot = pen.width - 8, pen.height - 16
            filled(pen, WARM)
            pen.circle(wide * now / (AXIS * FADES), foot - (foot - 18) * CURVES[name][1](now), 3.6)
    return draw


def bell_and_curves():
    """The bell as one element, the four curves as figures, and the four answers to a second hit."""
    age, strike = struck()
    hung = box(canvas(hanging, position="absolute", inset=0), canvas(live_bell(age), position="absolute", inset=0),
               position="relative", height=410, on_click=strike)
    curves = [(name, code, box(canvas(lambda pen, name=name: aged(pen, name), position="absolute", inset=0), canvas(dot(age, name), position="absolute", inset=0), position="relative", height=136), says)
              for name, (code, _, says) in CURVES.items()]
    hits = [(name, code, canvas(lambda pen, first=first, answer=answer, name=name: twice(pen, first, answer, None if name.endswith("attack") else 0), height=112), says) for name, code, first, answer, says in TWICE]
    return hung, curves, hits
