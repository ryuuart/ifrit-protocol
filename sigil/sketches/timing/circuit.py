"""Along a path: a car on a circuit with a straight, a hairpin and one square corner, told how far along it is and which way to face."""

from math import atan2, cos, sin

import numpy as np

from sigil import Frame, Graphics, Path, use_frame
from sigil.elements import box, canvas
from sigil.motion import lerp, loop
from sigil.signals import computed

from timing.drawing import ASH, CELL, FAINT, INK, PAPER, WARM, stroked, through, words

# It is gone round from its lower left, along the straight and into the hairpin. The corner is at the far right.
CIRCUIT = Path.from_svg("M44 160 H184 A26 26 0 0 0 184 108 H128 C96 108 96 74 128 74 H226 V44 Q226 20 202 20 H48 Q20 20 20 48 V136 Q20 160 44 160 Z")
OPEN = Path.from_svg("M16 150 H78 C140 150 90 34 150 34 C196 34 176 128 232 128")
WIDE, HIGH, ROAD = 250, 182, 17                 # the plan of it, and how wide the road is
LAP = 6.0                                       # seconds
LENGTH, BREADTH = 23, 11                        # of the car


def _car() -> Path:
    """An open car from above, its nose to the right: a body, four wheels, and a wing at each end."""
    wheel = lambda x, y: f"M{x} {y} h5.2 v2.9 h-5.2 Z"
    return Path.from_svg("M3 4.5 H9 L12 3.4 H15 L23 4.7 V6.3 L15 7.6 H12 L9 6.5 H3 Z M0 1.6 H2.6 V9.4 H0 Z M21 1.4 H23 V9.6 H21 Z"
                         + wheel(3.6, 0) + wheel(3.6, 8.1) + wheel(15, 0.3) + wheel(15, 7.8))


CAR = _car()


def road(pen: Graphics, way: Path, width: float = ROAD):
    """The road as it lies, its edges, its middle, and the line that it begins at."""
    pen.stroke_linejoin("miter")
    pen.no_fill()
    pen.stroke_dasharray([])
    pen.stroke([(CELL, width), (FAINT, width + 1.6)])
    pen.path(way)
    stroked(pen, PAPER, 1, (5, 5))
    pen.path(way)


def begins(pen: Graphics, x: float, y: float):
    stroked(pen, INK, 1.6)
    pen.line(x, y - ROAD / 2, x, y + ROAD / 2)


def car(way: Path, distance, turn: object = "auto", ink=INK, size: float = 1.0, **declared):
    return box(position="absolute", width=LENGTH * size, height=BREADTH * size, background=ink, border_shape=CAR, offset_path=way, offset_distance=distance, offset_rotate=turn, **declared)


def share(value: float) -> str:
    return f"{100 * value:.3f}%"


#: How each of the five is told: how far, from and to, which way to face by the share that has gone, and on which road.
TOLD = [
    ("Its place alone", "offset_rotate=0", (0, 1), lambda gone: 0, CIRCUIT, "It is carried round, and never turns."),
    ("By the way it goes", 'offset_rotate="auto"', (0, 1), lambda gone: "auto", CIRCUIT, "Along the tangent. At the corner it snaps."),
    ("And a spin added", 'offset_rotate=f"auto {2 * share}turn"', (0, 1), lambda gone: f"auto {2 * gone:.4f}turn", CIRCUIT, "Two turns to a lap, over those of the road."),
    ("Two laps", 'offset_distance="200%"', (0, 2), lambda gone: "auto", CIRCUIT, "A closed road goes on: 125% is 25%."),
    ("An open road", '"-30%" to "130%"', (-0.3, 1.3), lambda gone: "auto", OPEN, "It has two ends, and past either it waits."),
]
SEEN = 17                                       # cars along each: an odd number, so that those of a second lap stand between those of the first


def laps(time):
    """The five on their roads, in still cars at equal shares and in one that goes."""
    gone = computed(lambda: loop(time(), LAP))
    made = []
    for name, code, (start, end), turn, way, says in TOLD:
        def plan(pen: Graphics, way=way):
            road(pen, way)
            begins(pen, *((44, 160) if way is CIRCUIT else (16, 150)))
            if way is OPEN:
                begins(pen, 232, 128)

        still = [car(way, share(lerp(start, end, at / SEEN)), turn(at / SEEN), INK if end < 2 or at < SEEN / 2 else ASH) for at in range(SEEN + (way is OPEN))]
        live = car(way, computed(lambda start=start, end=end: share(lerp(start, end, gone()))), computed(lambda turn=turn: turn(gone())), WARM, 1.25)
        made.append((name, code, box(canvas(plan, position="absolute", inset=0), *still, live, position="relative", width=WIDE, height=HIGH), says))
    return made


# The corner, large.

SHARP, ROUND = Path.from_svg("M16 122 H262 V20"), Path.from_svg("M16 122 H214 A48 48 0 0 0 262 74 V20")


def corner(way: Path, time):
    """Cars at equal shares of a way with one corner, and one that goes along it."""
    count = 9
    return box(canvas(lambda pen: road(pen, way, 34), position="absolute", inset=0), *(car(way, share(at / (count - 1)), "auto", INK, 1.35) for at in range(count)),
               car(way, computed(lambda: share(loop(time(), 3))), "auto", WARM, 1.6), position="relative", height=HIGH - 30)


# Two ways to one place.

SENT = 0.2                                      # seconds before the car sets out


def two_ways(end: str):
    """A car that a transition takes from 90 % of a lap to a place that has two names, there and back every four seconds. It is sent when the first frame has been seen."""
    moved = car(CIRCUIT, "90%", "auto", WARM, 1.25, transition="offset_distance 1.4s ease-in-out")

    @use_frame
    def send(frame: Frame):
        moved.offset_distance = end if SENT <= frame.time % 4 < SENT + 2 else "90%"

    last = float(end[:-1]) / 100

    def plan(pen: Graphics):
        road(pen, CIRCUIT)
        begins(pen, 44, 160)
        for at, said in ((0.9, "90%"), (last, end)):
            x, y, _ = CIRCUIT.point_at_length(CIRCUIT.length() * (at % 1))
            stroked(pen, INK, 1.2)
            pen.circle(x, y, 14)
            words(pen, said, x + (20 if at == 0.9 else -10), y + (4 if at == 0.9 else -19), 10.5, INK, 700)
        # The way it sets out, beside the road on its inner side, with a head at its end.
        toward = 1 if last > 0.9 else -1
        beside = []
        for at in np.linspace(0.9 + 0.035 * toward, 0.9 + (last - 0.9 if last > 0.9 else -0.29) - 0.035 * toward, 90).tolist():
            x, y, angle = CIRCUIT.point_at_length(CIRCUIT.length() * (at % 1))
            beside.append((x + 15 * sin(angle), y - 15 * cos(angle)))
        stroked(pen, WARM, 1.4)
        through(pen, beside)
        (x, y), (was_x, was_y) = beside[-1], beside[-4]
        heading = atan2(y - was_y, x - was_x)
        through(pen, [(x + 7 * cos(heading + turn), y + 7 * sin(heading + turn)) if turn else (x, y) for turn in (2.6, 0, -2.6)])

    still = [car(CIRCUIT, share(lerp(0.9, last, at / 6)), "auto", ASH) for at in range(7)]
    return box(canvas(plan, position="absolute", inset=0), *still, moved, position="relative", width=WIDE, height=HIGH)
