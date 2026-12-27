"""The head of the sheet: a rubber ball is thrown, meets the ground twice and is caught, with every frame of it standing at once.

It is worked out in metres and seconds, x along the ground and y up from it.
"""

from math import atan2, hypot, pi
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, motion, use_frame
from sigil.elements import box, canvas, row, text
from sigil.signals import computed, signal

from timing.drawing import ASH, FAINT, INK, PAPER, RATE, ROSE, RULE, WARM, filled, stroked, through, timing_chart, words

GRAVITY = 9.81
RADIUS, AWAY = 0.045, 2.02                      # metres, and metres a second along the ground as it is let go
RISE, FALL = 5, 12                              # frames up to the top, and from there to the ground
KEPT = 0.75                                     # of its speed upright, at the ground. 2 × 12 × 0.75 is a whole number, so each contact falls on a frame
CATCH = 44                                      # the frame it is caught on
SETTLES = 28                                    # the frames after that which are drawn
CUP = dict(period=0.55, damping_ratio=0.28)     # how the cup gives way

LAND, AGAIN = RISE + FALL, RISE + FALL + round(2 * FALL * KEPT)
TOPS = RISE, LAND + round(FALL * KEPT)
KEYS = {0: "let go", TOPS[0]: "top", LAND: "ground", TOPS[1]: "top", AGAIN: "ground", CATCH: "caught"}
BREAKDOWNS = {(RISE + LAND) // 2, (LAND + TOPS[1]) // 2, (TOPS[1] + AGAIN) // 2 + 1}

WIDE, HIGH, SCALE = 1360, 552, 360              # the stage, and the units of the page a metre is
LEFT, GROUND = 58, HIGH - 48


class Ball(NamedTuple):
    """Where it is, how fast it goes, how far it has turned, and whether it is flat on the ground."""

    x: float
    y: float
    across: float
    up: float
    turned: float = 0.0
    flat: bool = False

    @property
    def speed(self) -> float:
        return hypot(self.across, self.up)


def flown(seconds: float) -> Ball:
    """The ball in the air, from the top it falls from and from what each contact left it."""
    rolls = 5 / 7 * AWAY                        # a solid ball that does not turn, and grips: a part of its way goes into its turning
    gone = seconds - LAND / RATE
    if gone < 0:
        since = seconds - RISE / RATE
        return Ball(AWAY * seconds, RADIUS + GRAVITY / 2 * ((FALL / RATE) ** 2 - since * since), AWAY, -GRAVITY * since)
    met = 1 if seconds < AGAIN / RATE else 2
    since = seconds - (LAND, AGAIN)[met - 1] / RATE
    up = GRAVITY * FALL / RATE * KEPT ** met
    return Ball(AWAY * LAND / RATE + rolls * gone, RADIUS + up * since - GRAVITY / 2 * since * since, rolls, up - GRAVITY * since, rolls * gone / RADIUS)


CAUGHT = flown(CATCH / RATE)
REST = CAUGHT.x + 0.055, CAUGHT.y - 0.02        # where the cup stands when nothing is in it


def caught(age: float) -> Ball:
    """The ball in the cup: one spring, let go with the place and the speed that it came with."""
    held = motion.Spring(np.array([CAUGHT.x, CAUGHT.y]), np.array([CAUGHT.across, CAUGHT.up]), **CUP).step(np.array(REST), age)
    return Ball(*map(float, held.value), *map(float, held.velocity), CAUGHT.turned)


def ball_at(seconds: float) -> Ball:
    return flown(seconds) if seconds * RATE < CATCH else caught(seconds - CATCH / RATE)


FLAT = 0.7                                      # how high it is on the ground, of how high it is. It is wider by as much


def exposed(seconds: float) -> Ball:
    """The ball as it is drawn: the contact has a drawing of its own, that stands for as long as a frame does."""
    ball = ball_at(seconds)
    met = any(abs(seconds * RATE - frame) < 0.5 - 1e-6 for frame in (LAND, AGAIN))
    return ball._replace(flat=True, y=RADIUS * FLAT) if met else ball


FRAMES = [exposed(frame / RATE) for frame in range(CATCH + SETTLES + 1)]


def on_page(x: float, y: float) -> tuple[float, float]:
    return LEFT + SCALE * x, GROUND - SCALE * y


def drawn(pen: Graphics, ball: Ball, color=INK, width: float = 1.0, fill=None, at=None, radius: float = SCALE * RADIUS):
    """The ball with a seam, longer along its way the faster it goes and as much thinner, or flat."""
    long = 1 / FLAT if ball.flat else 1 + 0.036 * ball.speed if ball.y > RADIUS else 1
    lean = 0.0 if ball.flat else -atan2(ball.up, ball.across)
    with pen.state():
        pen.translate(*(at or on_page(ball.x, ball.y)))
        pen.rotate(lean)
        pen.scale(long, 1 / long)
        stroked(pen, color, width)
        if fill:
            pen.fill(fill)
        pen.circle(0, 0, radius)
        pen.no_fill()
        pen.rotate(ball.turned - lean)
        pen.stroke_width(0.8 * width)
        pen.bezier(-0.98 * radius, -0.12 * radius, -0.3 * radius, 0.42 * radius, 0.3 * radius, -0.42 * radius, 0.98 * radius, 0.12 * radius)


def cup(pen: Graphics, x: float, y: float, rest, color=INK, width: float = 2.2):
    """The cup round a place, on a rod that bends from where it stands."""
    (x, y), (foot, _) = on_page(x, y), on_page(rest[0] + 0.02, 0)
    stroked(pen, color, width)
    pen.stroke_linecap("round")
    pen.arc(x, y, SCALE * RADIUS + 3.5, SCALE * RADIUS + 3.5, -0.35, pi + 0.1)
    under = y + SCALE * RADIUS + 3.5
    pen.stroke_width(0.7 * width)
    pen.bezier(foot, GROUND, foot, GROUND - 0.5 * (GROUND - under), x, under + 0.4 * (GROUND - under), x, under)
    pen.line(foot - 9, GROUND, foot + 9, GROUND)
    pen.stroke_linecap("butt")


def light_table(pen: Graphics):
    """All that stands still: the ground, every frame, the charts, and the frames after the catch one below another."""
    stroked(pen, INK, 1.4)
    pen.line(0, GROUND, 1216, GROUND)
    for metre in range(0, 13):
        x = LEFT + SCALE * metre / 4
        stroked(pen, INK, 0.8)
        pen.line(x, GROUND + 26, x, GROUND + (33 if metre % 4 == 0 else 30))
        if metre % 4 == 0:
            words(pen, f"{metre // 4} m", x + 4, GROUND + 38, 9.5, ASH)
    for frame, ball in enumerate(FRAMES[:CATCH + 1]):
        key, between = frame in KEYS, frame in BREAKDOWNS
        drawn(pen, ball, INK if key or between else "#77736a", 2 if key else 1.25 if between else 0.75, PAPER if key else None)
        words(pen, frame, on_page(ball.x, 0)[0], GROUND + 15, 9.5 if key else 8.5, INK if key else ASH, 700 if key else 400, "center")
    held = FRAMES[CATCH]
    cup(pen, *REST, REST, ASH, 1.4)
    for frame in (CATCH + 2, CATCH + 7):          # as far as it is carried, and back
        cup(pen, FRAMES[frame].x, FRAMES[frame].y, REST, FAINT, 1)
        drawn(pen, FRAMES[frame], FAINT, 0.8)
    cup(pen, held.x, held.y, REST)

    down = lambda first, last: [(FRAMES[first].y - ball.y) / (FRAMES[first].y - RADIUS) for ball in FRAMES[first + 1:last]]
    timing_chart(pen, 262, 236, 206, down(TOPS[0], LAND), TOPS[0], LAND, "slow at\nthe top")
    timing_chart(pen, 760, 330, 130, down(TOPS[1], AGAIN), TOPS[1], AGAIN)
    way = np.subtract(REST, (held.x, held.y))
    past = [float(np.subtract((ball.x, ball.y), (held.x, held.y)) @ way / (way @ way)) for ball in FRAMES[CATCH + 1:CATCH + 12]]
    timing_chart(pen, 1150, 170, 64, past, CATCH, "rest", "past it\nand back")
    settling(pen)


def settling(pen: Graphics):
    """The frames after the catch, one below another, each as far aside from its rest as it is."""
    x, top, step = 1292, 26, 16.6
    words(pen, "caught", x - 58, top - 10, 10.5, INK, 700)
    stroked(pen, FAINT, 0.8, (3, 3))
    pen.line(x, top - 4, x, top + step * SETTLES + 8)
    aside = [(x + 0.8 * SCALE * (ball.x - REST[0]), top + step * row) for row, ball in enumerate(FRAMES[CATCH:])]
    stroked(pen, FAINT, 0.8)
    through(pen, aside)
    for row_, (at, y) in enumerate(aside):
        stroked(pen, INK, 1.6 if row_ == 0 else 0.9)
        pen.fill(PAPER)
        pen.circle(at, y, 6.4)
        words(pen, CATCH + row_, WIDE, y + 3, 8.5, INK if row_ == 0 else ASH, 700 if row_ == 0 else 400, "right")


def exposure_sheet(pen: Graphics):
    """A cell for each frame: what is drawn on it, then how high the ball is and how fast, over the same cells."""
    left, cell = 74, (WIDE - 74) / len(FRAMES)
    middle = lambda frame: left + cell * (frame + 0.5)
    for y in (16, 34, 52):
        stroked(pen, RULE, 1)
        pen.line(0, y, WIDE, y)
    for name, y in (("Action", 11), ("Frame", 29), ("Drawing", 47)):
        words(pen, name, 0, y, 10.5, ASH)
    for frame, name in KEYS.items():
        words(pen, name, middle(frame) - 4, 11, 10.5, INK, 700)
        stroked(pen, RULE, 1)
        pen.line(middle(frame), 52, middle(frame), 142)
    words(pen, "settles", middle(CATCH + 4), 11, 10.5, ASH)
    for frame in range(len(FRAMES)):
        key, x = frame in KEYS, middle(frame)
        words(pen, frame, x, 29, 8.5, INK if key else ASH, 700 if key else 400, "center")
        if key:
            filled(pen, INK)
            pen.circle(x, 43, 4.5)
        elif frame in BREAKDOWNS:
            stroked(pen, INK, 1.2)
            pen.circle(x, 43, 3.6)
        else:
            filled(pen, ASH)
            pen.circle(x, 43, 1.4)
    foot, room = 140, 78
    stroked(pen, INK, 1)
    pen.line(left, foot, WIDE, foot)
    times = np.linspace(0, (len(FRAMES) - 1) / RATE, 1700)
    highest, quickest = FRAMES[RISE].y, max(ball_at(at).speed for at in times)
    x_of = lambda at: left + cell * (at * RATE + 0.5)
    stroked(pen, INK, 1.4)
    through(pen, [(x_of(at), foot - room * (ball.y - RADIUS) / highest) for at, ball in zip(times, map(ball_at, times))])
    stroked(pen, ASH, 1.1, (4, 2.5))
    # At a contact the speed is another at once, so its line is broken there.
    for start, end in ((0, LAND), (LAND, AGAIN), (AGAIN, CATCH), (CATCH, len(FRAMES) - 1)):
        inside = [(x_of(at), foot - room * ball_at(at).speed / quickest) for at in np.linspace(start / RATE + 1e-6, end / RATE - 1e-6, 300)]
        through(pen, inside)
    words(pen, "Height", 0, 76, 10.5, INK, 700)
    words(pen, f"{highest:.2f} m", 0, 89, 10.5, INK)
    words(pen, "Speed", 0, 112, 10.5, ASH, 700)
    words(pen, f"{quickest:.1f} m/s", 0, 125, 10.5, ASH)


# What is live over it.

ROUND = 4.4                                     # seconds from one throw to the next, while nobody clicks
WAITS = 5.0                                     # and after a click


class Shown(NamedTuple):
    ball: Ball
    cup: tuple[float, float]                    # where it stands
    seconds: float | None                       # since the ball was let go, or none where it was sent on by a click
    trail: tuple[tuple[float, float], ...]
    kept: float | None                          # the speed it had at the click


def stage():
    """The picture, the live ball in it, and what is read of that. A click stands the cup there and sends the ball on to it."""
    since = [0.0]                               # when it was let go
    sent: list = [None, 0.0]                    # the spring it goes by once a click has sent it, and when that was
    asked: list = [None]
    shown = signal(Shown(FRAMES[0], REST, 0.0, (), None))

    @use_frame
    def follow(frame: Frame):
        before = shown.peek()
        if asked[0] is not None:
            ball, cup_at = before.ball, asked[0]
            # The same line as the catch: a spring that is handed the place and the speed.
            sent[:] = motion.Spring(np.array([ball.x, ball.y]), np.array([ball.across, ball.up]), **CUP), frame.time
            asked[0] = None
            before = before._replace(cup=cup_at, kept=ball.speed, trail=((ball.x, ball.y),))
        if sent[0] is not None and frame.time - sent[1] > WAITS:
            sent[0], since[0] = None, frame.time
        if sent[0] is None:
            seconds = motion.loop(frame.time - since[0], ROUND) * ROUND
            shown.set(Shown(exposed(seconds), REST, seconds, (), None))
            return
        sent[0] = sent[0].step(np.array(before.cup), frame.delta)
        ball = Ball(*map(float, sent[0].value), *map(float, sent[0].velocity), before.ball.turned)
        shown.set(Shown(ball, before.cup, None, (*before.trail[-39:], (ball.x, ball.y)), before.kept))

    def live(pen: Graphics):
        now = shown()
        for at in now.trail:
            stroked(pen, WARM + "66", 0.9)
            pen.circle(*on_page(*at), SCALE * RADIUS)
        held = now.seconds is None or now.seconds * RATE >= CATCH
        cup(pen, *((now.ball.x, now.ball.y) if held and now.seconds is not None else now.cup), now.cup, WARM)
        drawn(pen, now.ball, WARM, 2.2, ROSE)
        if now.seconds is not None and now.seconds * RATE >= CATCH:
            place = min(now.seconds * RATE - CATCH, SETTLES)
            filled(pen, WARM)
            pen.circle(1292 + 0.8 * SCALE * (now.ball.x - REST[0]), 26 + 16.6 * place, 5)

    def head(pen: Graphics):
        now = shown()
        if now.seconds is not None and now.seconds * RATE < len(FRAMES):
            cell = (WIDE - 74) / len(FRAMES)
            filled(pen, WARM)
            pen.rect(74 + cell * (now.seconds * RATE + 0.5) - 1, 18, 2, 124)

    def aim(event):
        x, y = over.to_local(event.x, event.y)
        asked[0] = min(max((x - LEFT) / SCALE, 0.05), 3.15), min(max((GROUND - y) / SCALE, 0.16), 1.25)

    over = canvas(live, position="absolute", inset=0)
    read = lambda said: computed(lambda: said(shown()))
    cells = [
        ("Frame", read(lambda now: "sent on" if now.seconds is None else f"{int(now.seconds * RATE + 1e-6)}")),
        ("Metres a second", read(lambda now: f"{now.ball.speed:.2f}")),
        ("To the next frame", read(lambda now: f"{100 * now.ball.speed / RATE:.1f} cm")),
        ("Speed kept at the click", read(lambda now: "–" if now.kept is None else f"{now.kept:.2f}")),
    ]
    said = row(*(box(text(name, font_size=11, color=ASH), text(value, font_size=22, font_weight=700, letter_spacing="-0.02em", font_variant_numeric="tabular-nums"), gap=1, width=138)
                 for name, value in cells), position="absolute", left=560, top=4)
    return (
        box(canvas(light_table, position="absolute", inset=0), over, said,
            text("Click anywhere: the cup stands there, and the ball goes on to it with the speed it has.", position="absolute", left=560, top=52, font_size=12, color=ASH),
            position="relative", width=WIDE, height=HIGH, flex="none", on_click=aim),
        box(canvas(exposure_sheet, position="absolute", inset=0), canvas(head, position="absolute", inset=0), position="relative", height=144, flex="none"),
    )
