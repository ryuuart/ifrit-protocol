"""A spring by its period and its damping: a grid of needles that each fly to one mark, and a panel that is sent to and fro."""

from math import cos, radians, sin

import numpy as np

from sigil import Frame, Graphics, color, kit, use_frame
from sigil.elements import box, text
from sigil.motion import Spring, decay, envelope, lerp, loop, spring
from sigil.signals import computed, signal

from timing.drawing import ASH, FAINT, INK, PAPER, RATE, RULE, WARM, filled, stroked, through, words

RATIOS, PERIODS = (0.2, 0.4, 0.6, 0.81, 1.0, 1.4), (0.3, 0.6, 1.2, 2.4)
METER = 0.81, 0.3                               # about how the needle of a level meter is made to go
AXIS = 3.0                                      # seconds, the same in every cell
NEAR = 0.01                                     # how near its mark a needle is taken to have arrived


def overshoot(**tuned) -> float:
    """How far past its mark a spring goes, as a share of the way to it."""
    return max(0.0, max(spring(at, 0, 1, **tuned) for at in np.linspace(0, 6, 4000).tolist()) - 1)


def arrives(**tuned) -> float:
    """The last moment at which it is farther from its mark than ``NEAR``. No word of the library answers it, so it is looked for."""
    at = np.linspace(0, 12, 12001)
    off = np.array([abs(spring(seconds, 0, 1, **tuned) - 1) for seconds in at.tolist()]) > NEAR
    return float(at[np.flatnonzero(off)[-1]])


ROW, HEAD, SIDE = 78, 20, 84                    # how high a row is, the room over them and at their left
REACH = -52, 14                                 # degrees from upright, where a needle rests and where its mark is


def needle(pen: Graphics, x: float, y: float, long: float, share: float):
    turn = radians(lerp(*REACH, share))
    pen.line(x + 0.18 * long * sin(turn), y - 0.18 * long * cos(turn), x + long * sin(turn), y - long * cos(turn))


def cells(pen: Graphics):
    """Each cell with its place, the damping ratio down and the period across."""
    wide = (pen.width - SIDE) / len(PERIODS)
    for row, ratio in enumerate(RATIOS):
        for column, period in enumerate(PERIODS):
            yield SIDE + wide * column, HEAD + ROW * row, wide, ratio, period


def springs_grid(pen: Graphics):
    says = {0.2: "rings", 0.4: "bounces", 0.6: "gives", 0.81: "just past", 1.0: "straight in", 1.4: "creeps"}
    words(pen, "Damping ratio", 0, 10, 10.5, ASH)
    for row, ratio in enumerate(RATIOS):
        top = HEAD + ROW * row
        stroked(pen, RULE, 1)
        pen.line(0, top, pen.width, top)
        words(pen, f"{ratio:g}", 0, top + 28, 20, INK, 700)
        words(pen, says[ratio], 0, top + 43, 10.5, ASH)
        words(pen, f"{100 * overshoot(period=1, damping_ratio=ratio):.0f}% past", 0, top + 57, 10.5, INK)
    for x, top, wide, ratio, period in cells(pen):
        if top == HEAD:
            words(pen, f"Period {period:g} s", x, 10, 10.5, INK, 700)
        tuned = dict(period=period, damping_ratio=ratio)
        pivot = x + 36, top + 60
        stroked(pen, FAINT, 1)
        pen.arc(*pivot, 46, 46, radians(REACH[0] - 90), radians(REACH[1] + 26 - 90))
        for frame in range(0, 15):
            stroked(pen, INK, 1.8 if frame == 0 else 0.7)
            needle(pen, *pivot, 44, spring(frame / RATE, 0, 1, **tuned))
        stroked(pen, INK, 1.8)
        needle(pen, *pivot, 50, 1)
        filled(pen, INK)
        pen.circle(*pivot, 2.5)
        left, room, foot, high = x + 84, wide - 98, top + 62, 32
        stroked(pen, RULE, 1)
        pen.line(left, foot, left + room, foot)
        pen.line(left, foot - high, left + room, foot - high)
        still = arrives(**tuned)
        stroked(pen, INK, 1.4)
        at = np.linspace(0, AXIS, 700)
        through(pen, [(left + room * seconds / AXIS, foot - high * spring(seconds, 0, 1, **tuned)) for seconds in at.tolist()])
        if still < AXIS:
            stroked(pen, INK, 1)
            pen.line(left + room * still / AXIS, foot - high - 5, left + room * still / AXIS, foot + 4)
        words(pen, f"{still:.2f} s", left + room, foot + 13, 9.5, INK if still < AXIS else ASH, 400, "right")
        if (ratio, period) == METER:
            stroked(pen, INK, 1)
            words(pen, "a level meter", left, foot + 13, 9.5, INK, 700)


def live_needles(time):
    """Every needle now, all sent at one moment and all let back at another."""
    def draw(pen: Graphics):
        seconds = 6 * loop(time(), 6)
        for x, top, _, ratio, period in cells(pen):
            share = spring(seconds, 0, 1, period=period, damping_ratio=ratio) if seconds < 3 else Spring(
                spring(3.0, 0, 1, period=period, damping_ratio=ratio), period=period, damping_ratio=ratio).step(0.0, seconds - 3).value
            stroked(pen, WARM, 2)
            needle(pen, x + 36, top + 60, 44, share)
    return draw


# A spring that is said the other way, and one that is pushed.

def three(pen: Graphics, moves, names, high: float, low: float):
    """Three flights on one axis of seconds, under their names."""
    wide, foot = pen.width - 6, pen.height - 14
    y_of = lambda value: foot - (foot - 22) * (value - low) / (high - low)
    stroked(pen, RULE, 1)
    for value in (0, 1):
        pen.line(0, y_of(value), wide, y_of(value))
    for seconds in range(4):
        words(pen, f"{seconds} s" if seconds else "0", wide * seconds / 3 + (0 if seconds < 3 else -14), pen.height - 1, 9.5, ASH)
    for place, (move, name, ink, width) in enumerate(zip(moves, names, (INK, FAINT, INK), (1.2, 2.2, 3))):
        stroked(pen, ink, width)
        through(pen, [(wide * at_ / 3, y_of(move(at_))) for at_ in np.linspace(0, 3, 600).tolist()])
        pen.line(140 * place, 6, 140 * place + 18, 6)
        words(pen, name, 140 * place + 24, 10, 10.5, INK)


def by_mass(pen: Graphics):
    past = [100 * overshoot(stiffness=170, damping=26, mass=mass) for mass in (1, 4, 16)]
    three(pen, [lambda t, mass=mass: spring(t, 0, 1, stiffness=170, damping=26, mass=mass) for mass in (1, 4, 16)],
          [f"{mass}, {far:.0f}% past" for mass, far in zip((1, 4, 16), past)], 1.5, 0)


def by_push(pen: Graphics):
    three(pen, [lambda t, push=push: spring(t, 0, 1, period=1.1, damping_ratio=0.5, velocity=push) for push in (0, -4, 8)],
          ["0, from rest", "-4, the other way".replace("-", "−"), "8, toward it"], 1.65, -0.35)


# The panel, and what is asked of it.

SNAP, SETTLE = (0.6, 0.45), (0.9, 1.0)          # a period and a damping ratio: its place, and its colour, which must not pass its end
PLACES, DWELL = (14.0, 296.0), 3.0              # where it is sent, and for how long
STRIKES = 150.0                                 # units a second over which a crossing of its place is a hit


def panel():
    """A panel that is sent between two places. Its place, its colour and the frame it lands in are three answers to one change."""
    place, tint = Spring(PLACES[0], period=SNAP[0], damping_ratio=SNAP[1]), Spring(0.0, period=SETTLE[0], damping_ratio=SETTLE[1])
    now = signal((place, tint, 1, -10.0, 0.0, False))      # with where it is sent, when it last hit, the time, and whether it moved

    @use_frame
    def step(frame: Frame):
        place, tint, _, hit, _, _ = now.peek()
        toward = 1 - int(frame.time / DWELL) % 2
        target = PLACES[toward]
        after = place.step(target, frame.delta)
        if (place.value - target) * (after.value - target) < 0 and abs(after.velocity) > STRIKES:
            hit = frame.time
        now.set((after, tint.step(toward, frame.delta), toward, hit, frame.time, after.value != place.value))

    def struck(side: int):
        _, _, toward, hit, time, _ = now()
        return envelope(time - hit, attack=0.03, decay=1.5, sustain=0.2, easing="expo-out") if side == toward and time >= hit else 0.2

    def settled() -> bool:
        place, _, toward, *_ = now()
        return abs(place.value - PLACES[toward]) < 0.5 and abs(place.velocity) < 0.5

    outlines = [box(position="absolute", left=left, top=12, width=132, height=76, border=(3, "solid", INK), opacity=computed(lambda side=side: struck(side))) for side, left in enumerate(PLACES)]
    body = box(text("Snap", font_size=22, font_weight=700, color=PAPER, line_height=1), text(computed(lambda: f"{now()[0].velocity:,.0f} units a second".replace("-", "−")), font_size=10, color=PAPER),
               position="absolute", left=0, top=12, width=132, height=76, padding=11, justify_content="space-between",
               translate_x=computed(lambda: now()[0].value), background=computed(lambda: color.css(color.mix(INK, WARM, min(1, max(0, now()[1].value))))))
    answer = lambda said: text(computed(lambda: "yes" if said() else "no"), font_weight=700, color=computed(lambda: WARM if said() else ASH))
    return (
        box(*outlines, body, position="relative", height=100, background=kit.PALETTE.cell),
        kit.table([
            ("Declared: could it move?", text("yes", font_weight=700)),
            ("Running: is anything moving it?", answer(lambda: now()[5])),
            ("Settled: has it come to rest?", answer(settled)),
        ]),
    )
