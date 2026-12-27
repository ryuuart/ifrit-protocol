"""Told to go elsewhere on the way: eight things that are sent to one place, and at one moment to another, read at every tick."""

from collections.abc import Callable

import numpy as np

from sigil import Graphics
from sigil.elements import Tree, box, canvas, grid
from sigil.motion import Spring, loop, tween

from timing.drawing import ASH, FAINT, INK, RATE, ROSE, RULE, WARM, filled, stroked, through, words

SPAN, TICK = 2.0, 240                           # the seconds that are read, and how many times in each
TOLD = 0.4                                      # when the new target comes
FIRST, ON, BACK = 0.62, 0.95, 0.0               # where it was going, and where it is sent then
LASTS = 0.9                                     # seconds a move takes that has a duration
UNITS = 100_000                                 # the way as it is laid out. A layout answers in whole units, so it is a long one
TICKS = np.arange(1, round(SPAN * TICK)) / TICK


def flown(name: str, first: str, second: str, easing: str) -> np.ndarray:
    """How far a box is along the way at every tick, whose ``name`` is declared anew at a moment, with a transition on it.

    The box fills the first column of a grid, so that it is as wide as
    whichever is declared, the grid's own width or its first track.
    """
    def described(value: str):
        return grid(box(key="flown"), **{name: value}, transition=f"{name} {LASTS}s {easing}", starting_style={name: "0px"})

    tree = Tree(UNITS, 10)
    tree.render(described(first))
    tree.update(0)
    lane, told = [], False
    for now in TICKS:
        if now >= TOLD - 1e-9 and not told:
            tree.render(described(second))
            told = True
        tree.update(float(now))
        lane.append(tree.bounds("flown")[2] / UNITS)
    return np.array(lane)


EASY = dict(period=1.8, damping_ratio=0.55)      # a spring slow enough to be half way when it is told, and at its fastest


def sprung(second: float) -> np.ndarray:
    spring, lane = Spring(0.0, **EASY), []
    for now in TICKS:
        spring = spring.step(FIRST if now < TOLD - 1e-9 else second, 1 / TICK)
        lane.append(spring.value)
    return np.array(lane)


def tweened(second: float) -> np.ndarray:
    """A tween, and from the moment it is told another that begins where the first is. One that is told nothing new is left alone."""
    first = lambda now: tween(now, 0, FIRST, LASTS, easing="ease-in-out")
    if second == FIRST:
        return np.array([first(now) for now in TICKS.tolist()])
    return np.array([first(now) if now < TOLD - 1e-9 else tween(now, first(TOLD), second, LASTS, delay=TOLD, easing="ease-in-out") for now in TICKS.tolist()])


def handed_on(second: float) -> np.ndarray:
    """The same tween, and from the moment it is told a spring that is given its place and its speed.

    A tween answers where it is and not how fast it goes, so its speed is
    taken from two places of it.
    """
    lane = tweened(FIRST)
    if second == FIRST:
        return lane
    first = lambda now: tween(now, 0, FIRST, LASTS, easing="ease-in-out")
    spring = Spring(first(TOLD), (first(TOLD) - first(TOLD - 1e-4)) / 1e-4, **EASY)
    return np.array([place if now < TOLD - 1e-9 else spring.step(second, now - TOLD).value for now, place in zip(TICKS.tolist(), lane.tolist())])


def length(share: float) -> str:
    return f"{UNITS * share:g}px"


# Four are sent on, and under them four are turned back. A "{}" is given how much of its way the one above had gone, and how long the way back takes.
FLIGHTS: list[tuple[str, str, Callable[[float], np.ndarray], float, str]] = [
    ("A transition sent on", 'transition="width 0.9s ease-in-out"', lambda to: flown("width", length(FIRST), length(to), "ease-in-out"), ON, "It stops dead, and sets out again from rest."),
    ("By another curve", 'transition="width 0.9s quad-out"', lambda to: flown("width", length(FIRST), length(to), "quad-out"), ON, "It is thrown again. This curve begins at its fastest."),
    ("Nothing between", 'transition="grid_template_columns 0.9s"', lambda to: flown("grid_template_columns", length(FIRST), length(to) if to == FIRST else f"{length(ON)} {length(1 - ON)}", "ease-in-out"), ON,
     "One track to two has no half way. It is there."),
    ("A Spring sent on", "spring.step(target, delta)", sprung, ON, "It is told a place, and has a speed of its own. It bends."),
    ("A tween begun again", "tween(time, here, target, 0.9, delay=now)", tweened, BACK, "It stops dead too, and takes the whole 0.9 s for what took 0.4 s."),
    ("A transition turned back", 'transition="width 0.9s ease-in-out"', lambda to: flown("width", length(FIRST), length(to), "ease-in-out"), BACK, "{share:.2f} of the way there, it takes {share:.2f} of its 0.9 s back: {lasts:.2f} s."),
    ("A tween handed to a Spring", "Spring(place, speed).step(target, …)", handed_on, BACK, "Its speed is taken from two places of it. No corner is left."),
    ("A Spring turned back", "spring.step(target, delta)", sprung, BACK, "It goes on the way it was going, and only then turns."),
]
PLACE, SPEED = (46, 104), (166, 84)            # top and height of the two fields in a column
FASTEST, SLOWEST = 1.9, -1.4                    # shares of the way in a second, on the scale of the speeds


def speeds(lane: np.ndarray) -> np.ndarray:
    return np.diff(lane, prepend=0.0) * TICK


def around(lane: np.ndarray) -> tuple[float, float]:
    """The speed over the tick before it is told, and over the one after."""
    at = int(np.searchsorted(TICKS, TOLD - 1e-9))
    speed = speeds(lane)
    return float(speed[at - 1]), float(speed[at + 1])


def flight(pen: Graphics, lane: np.ndarray, alone: np.ndarray, jumps: bool):
    wide = pen.width - 14
    x_of = lambda time: wide * time / SPAN
    ball_at = lambda share: 22 + (pen.width - 48) * share      # with room at both ends for one that passes them
    # Its frames, and the same frames had it been left alone.
    for row, (went, color) in enumerate(((alone, FAINT), (lane, INK))):
        y = 11 if row else 31
        for frame in range(0, round(SPAN * RATE)):
            at = went[min(len(went) - 1, max(0, round(frame / RATE * TICK) - 1))] if frame else 0
            stroked(pen, color, 0.9)
            pen.circle(ball_at(at), 13 if row else 32, 8 if row else 4)
    (top, high), (over, tall) = PLACE, SPEED
    level = lambda share: top + high * (1 - share / 1.08)
    pace = lambda speed: over + tall * (FASTEST - max(min(speed, FASTEST), SLOWEST)) / (FASTEST - SLOWEST)
    stroked(pen, RULE, 1)
    for y in (level(0), pace(0)):
        pen.line(0, y, wide, y)
    stroked(pen, WARM, 1)
    pen.line(x_of(TOLD), top, x_of(TOLD), over + tall)
    for went, color, width in ((alone, FAINT, 1.2), (lane, INK, 1.8)):
        stroked(pen, color, width)
        through(pen, zip(x_of(TICKS), map(level, went)))
        speed = speeds(went)
        if jumps and went is lane:              # it has no speed as it goes: the tick in which it is elsewhere is left out
            at = int(np.argmax(np.abs(speed)))
            through(pen, zip(x_of(TICKS[:at]), map(pace, speed[:at])))
            through(pen, zip(x_of(TICKS[at + 1:]), map(pace, speed[at + 1:])))
        else:
            through(pen, zip(x_of(TICKS), map(pace, speed)))
    words(pen, "Place", 0, top + 4, 10, ASH)
    words(pen, "Speed", 0, over + 2, 10, ASH)
    before, after = around(lane)
    foot = over + tall + 26
    words(pen, "before", 0, foot, 10, ASH)
    words(pen, f"{before:.2f}", 38, foot, 17, INK, 700)
    words(pen, "after", 92, foot, 10, ASH)
    words(pen, "none" if jumps else f"{round(after, 2) + 0.0:.2f}".replace("-", "−"), 122, foot, 17, WARM if jumps or abs(after - before) > 0.1 else INK, 700)


def flights(time):
    """The eight with their pictures, and by how much a track differs from a length that is sent the same way."""
    shown = []
    for name, code, told, second, says in FLIGHTS:
        lane, alone = told(second), told(FIRST)
        shown.append((name, code, says.format(share=lane[TICKS < TOLD - 1e-9][-1] / FIRST, lasts=TICKS[np.flatnonzero(lane > 1e-4)[-1]] - TOLD), lane, alone))

    def live(pen: Graphics, lane: np.ndarray):
        seconds = 3 * loop(time(), 3)
        at = min(len(lane) - 1, max(0, round(seconds * TICK) - 1))
        place, wide = float(lane[at]), pen.width - 14
        stroked(pen, WARM, 2)
        pen.fill(ROSE)
        pen.circle(22 + (pen.width - 48) * place, 13, 8)
        if seconds < SPAN:
            filled(pen, WARM)
            pen.circle(wide * seconds / SPAN, PLACE[0] + PLACE[1] * (1 - place / 1.08), 3)

    same = flown("grid_template_columns", length(FIRST), length(ON), "ease-in-out")
    most = float(np.abs(same - shown[0][3]).max())
    figures = [(name, code, says, box(
        canvas(lambda pen, lane=lane, alone=alone, name=name: flight(pen, lane, alone, name == "Nothing between"), position="absolute", inset=0),
        canvas(lambda pen, lane=lane: live(pen, lane), position="absolute", inset=0), position="relative", height=SPEED[0] + SPEED[1] + 32)) for name, code, says, lane, alone in shown]
    return figures, most


# A target that does not stand still.

CHASED = 0.4                                    # seconds: of the transition, and of the spring's period
GOES, WATCHED = 1.4, 2.4                        # how long the target is on its way, and how long the picture is


def target(seconds: float) -> float:
    return tween(seconds, 0, 1, GOES, delay=0.1, easing="sine-in-out")


def chase(rate: int, sprung: bool) -> list[tuple[float, float]]:
    """What goes after a target that is another in every frame, at so many frames a second."""
    lane = []
    if sprung:
        spring = Spring(0.0, period=CHASED, damping_ratio=1)
        for frame in range(1, round(WATCHED * rate) + 1):
            spring = spring.step(target(frame / rate), 1 / rate)
            lane.append((frame / rate, spring.value))
        return lane
    described = lambda share: grid(box(key="flown"), width=length(round(share, 5)), transition=f"width {CHASED}s ease-in-out")
    tree = Tree(UNITS, 10)
    tree.render(described(0))
    tree.update(0)
    for frame in range(1, round(WATCHED * rate) + 1):
        tree.render(described(target(frame / rate)))
        tree.update(frame / rate)
        lane.append((frame / rate, tree.bounds("flown")[2] / UNITS))
    return lane


def chases(time):
    """The target, a spring and a transition that go after it, at two rates of frames."""
    lanes = {(rate, sprung): [(0.0, 0.0), *chase(rate, sprung)] for sprung in (True, False) for rate in (30, 120)}
    at = GOES / 2 + 0.1
    behind = {key: next(value for seconds, value in lane if seconds >= at - 1e-6) for key, lane in lanes.items()}

    def places(pen: Graphics):
        wide, foot = pen.width - 4, pen.height - 16
        return lambda seconds: wide * seconds / WATCHED, lambda share: foot - (foot - 8) * share

    def still(pen: Graphics):
        x_of, y_of = places(pen)
        stroked(pen, RULE, 1)
        pen.line(0, y_of(0), x_of(WATCHED), y_of(0))
        pen.line(0, y_of(1), x_of(WATCHED), y_of(1))
        for (rate, sprung), lane in lanes.items():
            stroked(pen, INK if rate == 120 else ASH, 1.8 if rate == 120 else 1.3, () if rate == 120 else (5, 3))
            through(pen, [(x_of(seconds), y_of(value)) for seconds, value in lane])
        stroked(pen, FAINT, 4)
        through(pen, [(x_of(seconds), y_of(target(seconds))) for seconds in np.linspace(0, WATCHED, 300).tolist()])
        words(pen, "the target", x_of(0.60) - 6, y_of(target(0.60)) - 6, 11, ASH, 700, "right")
        words(pen, "Spring", x_of(1.02), y_of(0.50), 11, INK, 700)
        words(pen, "transition", x_of(1.72), y_of(0.36), 11, INK, 700)
        for seconds in (0, 1, 2):
            words(pen, f"{seconds} s" if seconds else "0", x_of(seconds), pen.height - 2, 9.5, ASH)

    def live(pen: Graphics):
        x_of, y_of = places(pen)
        seconds = 3.4 * loop(time(), 3.4)
        if seconds <= WATCHED:
            for value in (target(seconds), *(float(np.interp(seconds, *zip(*lanes[120, sprung]))) for sprung in (True, False))):
                filled(pen, WARM)
                pen.circle(x_of(seconds), y_of(value), 3.4)

    return box(canvas(still, position="absolute", inset=0), canvas(live, position="absolute", inset=0), position="relative", height=170), behind
