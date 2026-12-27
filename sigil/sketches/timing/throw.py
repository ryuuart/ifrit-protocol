"""The head of the sheet: a rubber ball is thrown, meets the ground twice and is caught, with every frame of it standing at once.

It is worked out in metres and seconds, x along the ground and y up from it.
"""

from math import atan2, hypot, pi
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, motion, use_frame
from sigil.elements import box, canvas, row, text
from sigil.motion import lerp, smoothstep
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


def exposed(frame: int) -> Ball:
    """The ball as it is drawn on a frame. A contact has a drawing of its own."""
    ball = ball_at(frame / RATE)
    return ball._replace(flat=True, y=RADIUS * FLAT) if frame in (LAND, AGAIN) else ball


FRAMES = [exposed(frame) for frame in range(CATCH + SETTLES + 1)]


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
    past = [float(np.subtract((ball.x, ball.y), (held.x, held.y)) @ way / (way @ way)) for ball in FRAMES[CATCH:]]
    far = int(np.argmax(past))                  # the frame it is carried farthest on, and the one from which it goes on again
    near = far + int(np.argmin(past[far:]))
    high = 150 / past[far]
    timing_chart(pen, 1092, 170, 150, [share / past[far] for share in past[1:far]], CATCH, CATCH + far, "gives way")
    timing_chart(pen, 1168, 170 + high * past[near], high * (past[far] - past[near]), [(share - past[near]) / (past[far] - past[near]) for share in past[far + 1:near]], CATCH + near, CATCH + far, "back")
    stroked(pen, ASH, 0.9, (3, 3))
    pen.line(1074, 170 + high, 1198, 170 + high)
    words(pen, "rest", 1202, 170 + high + 3.5, 10.5, ASH)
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


# What is live over it. All of it stands on a frame, as the drawings do.

ROUND = 106                                     # frames from one throw to the next, while nobody clicks
WAITS = 120                                     # and after a click
JOURNEY = dict(period=1.2, damping_ratio=0.6)   # how a ball that is sent on is drawn to the cup
REACH = 0.15                                    # metres: how near the cup it is when it is taken
PARTS = 8                                       # of a frame, in which a meeting is looked for


class Shown(NamedTuple):
    frame: int                                  # since the ball was let go, or sent on
    ball: Ball                                  # on this frame, and on the next
    after: Ball
    cup: tuple[float, float]                    # where the cup stands when nothing is in it
    held: bool = False                          # whether the ball is in it
    kept: float | None = None                   # the speed the ball had when it was sent on, where it was
    trail: tuple[tuple[float, float], ...] = ()


def in_cup(ball: Ball, cup_at) -> bool:
    return hypot(ball.x - cup_at[0], ball.y - cup_at[1]) < REACH


def onward(ball: Ball, cup_at, held: bool) -> tuple[Ball, bool]:
    """A ball that was sent on, a frame later, and whether the cup has it.

    One spring draws it to the cup and another holds it there. Each is begun
    with the place and the speed that the ball has, and so is what comes after
    the ground, which ends the frame that it is met in.
    """
    (x, y), (across, up) = (ball.x, max(ball.y, RADIUS)), (ball.across, ball.up)
    for _ in range(PARTS):
        spring = motion.Spring(np.array([x, y]), np.array([across, up]), **(CUP if held else JOURNEY)).step(np.array(cup_at), 1 / RATE / PARTS)
        (x, y), (across, up) = map(float, spring.value), map(float, spring.velocity)
        if y < RADIUS and up < 0 and not held:
            return Ball(x, RADIUS * FLAT, 5 / 7 * across, -KEPT * up, ball.turned, True), False
        held = held or in_cup(Ball(x, y, 0, 0), cup_at)
    return Ball(x, y, across, up, ball.turned), held


def thrown(frame: int) -> Shown:
    return Shown(frame, exposed(frame), exposed(frame + 1), REST, frame >= CATCH)


def sent(ball: Ball, cup_at: tuple[float, float]) -> Shown:
    held = in_cup(ball, cup_at)
    return Shown(0, ball, onward(ball, cup_at, held)[0], cup_at, held, ball.speed, ((ball.x, ball.y),))


def next_frame(now: Shown) -> Shown:
    if now.kept is None:
        return thrown((now.frame + 1) % ROUND)
    if now.frame == WAITS:
        return thrown(0)
    ball, held = onward(now.ball, now.cup, now.held)
    return Shown(now.frame + 1, ball, onward(ball, now.cup, held)[0], now.cup, held, now.kept, (*now.trail[-39:], (ball.x, ball.y)))


def reached(now: Shown):
    """Where the cup is: at the ball once it has it, and before that it goes some of the way to meet it."""
    if now.held:
        return now.ball.x, now.ball.y
    taken = REACH if now.kept is not None else hypot(CAUGHT.x - REST[0], CAUGHT.y - REST[1])
    away = hypot(now.ball.x - now.cup[0], now.ball.y - now.cup[1])
    return lerp(now.cup, (now.ball.x, now.ball.y), 1 - smoothstep(taken, 3 * taken, away))


def stage():
    """The picture, the live ball in it, and what is read of that. A click stands the cup there and sends the ball on to it."""
    seen = [0]                                  # the frame of the clock that is shown
    asked: list = [None]
    shown = signal(thrown(0))

    @use_frame
    def follow(frame: Frame):
        now, count = shown.peek(), motion.step_index(frame.time, frequency=RATE)
        for _ in range(count - seen[0]):
            now = next_frame(now)
        seen[0] = count
        if asked[0] is not None:
            now, asked[0] = sent(now.ball, asked[0]), None
        if now is not shown.peek():
            shown.set(now)

    def live(pen: Graphics):
        now = shown()
        stroked(pen, WARM + "77", 0.9)
        for at in now.trail:
            pen.circle(*on_page(*at), SCALE * RADIUS)
        cup(pen, *reached(now), now.cup, WARM)
        drawn(pen, now.ball, WARM, 2.2, ROSE)
        if now.kept is None and now.frame >= CATCH:
            filled(pen, WARM)
            pen.circle(1292 + 0.8 * SCALE * (now.ball.x - REST[0]), 26 + 16.6 * min(now.frame - CATCH, SETTLES), 5)

    def head(pen: Graphics):
        now = shown()
        if now.kept is None and now.frame < len(FRAMES):
            cell = (WIDE - 74) / len(FRAMES)
            stroked(pen, WARM, 1.6)
            pen.rect(74 + cell * now.frame, 17, cell, 123)

    def aim(event):
        x, y = over.to_local(event.x, event.y)
        asked[0] = min(max((x - LEFT) / SCALE, 0.1), 3.1), min(max((GROUND - y) / SCALE, 0.34), 1.15)

    over = canvas(live, position="absolute", inset=0)
    read = lambda said: computed(lambda: said(shown()))
    cells = [
        ("Frame", read(lambda now: f"{now.frame}" if now.kept is None else f"click + {now.frame}")),
        ("Metres a second", read(lambda now: f"{now.ball.speed:.2f}")),
        ("To the next frame", read(lambda now: f"{100 * hypot(now.after.x - now.ball.x, now.after.y - now.ball.y):.1f} cm")),
        ("Speed kept at the click", read(lambda now: "–" if now.kept is None else f"{now.kept:.2f}")),
    ]
    said = row(*(box(text(name, font_size=11, color=ASH), text(value, font_size=22, font_weight=700, letter_spacing="-0.02em", font_variant_numeric="tabular-nums"), gap=1, width=138)
                 for name, value in cells), position="absolute", left=560, top=4)
    return (
        box(canvas(light_table, position="absolute", inset=0), over, said,
            text("Click anywhere: the cup stands there, and the ball goes on to it with the speed it has, by the ground if need be.", position="absolute", left=560, top=52, font_size=12, color=ASH),
            position="relative", width=WIDE, height=HIGH, flex="none", on_click=aim),
        box(canvas(exposure_sheet, position="absolute", inset=0), canvas(head, position="absolute", inset=0), position="relative", height=144, flex="none"),
    )
