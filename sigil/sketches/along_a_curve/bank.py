"""How much a bend is banked: the push drawn at six places, one bend at four speeds, and a roll about the heart and about the rail."""

from math import atan2, cos, degrees, sin

import numpy as np

from sigil import Graphics, curves, kit
from sigil.world import camera, model

from along_a_curve.hero import lit, paper
from along_a_curve.look import PALETTE, dart, pen, shown
from along_a_curve.ride import AT, BEND, ENDS, GRAVITY, LEVEL, LENGTH, PUSH, RIDE, SIDE, SPEED, STARTS, Run, lean
from along_a_curve.track import DOWN, GAUGE, INK, RAIL, RED, SPINE, UNDER, WHITE, car, rods, seated, track

LOOP = (AT > STARTS["Loop"]) & (AT < ENDS["Loop"])
HILL = (AT > STARTS["Hill"]) & (AT < ENDS["Hill"])
SEAT = (PUSH * RIDE.ups).sum(1)         # what comes through the seat


def _worst(within, values, most=True):
    picked = np.flatnonzero(within)
    return float(AT[picked[(values[picked].argmax if most else values[picked].argmin)()]])


STATIONS = [
    ("In the station", 8.0, "Nothing is asked but that it be held up."),
    ("In the drop", STARTS["Drop"] + 32, "A turn to the left pushes to the left, and the track leans until the push comes through the seat."),
    ("At the foot of the loop", _worst(LOOP, SEAT), "The line bends upward, and so is the push, on top of the weight."),
    ("On top of the loop", _worst(LOOP, RIDE.points[:, 1]), "It bends down faster than things fall, so up is down, and the rider is held in."),
    ("On the crest of the hill", _worst(HILL, SEAT, False), "It pushes down here too, but briefly. The rule would turn the train over, so the hill is held upright."),
    ("In the helix", STARTS["Helix"] + 40, "Nearly on its side, and nobody in it feels that it is."),
]
UNIT = 29                               # units of the drawing to one g, and to the half of a metre of track


def pushed(distance):
    """The push at a place, seen along the line: the weight held up, the turn, and their sum, over the track that stands square to it."""
    at = int(distance / LENGTH * len(AT))
    held = LEVEL[at, 1]                 # how much of the weight is held square to the line
    turn = SPEED[at] ** 2 * BEND[at] / GRAVITY
    aside, over = turn @ SIDE[at], turn @ LEVEL[at]
    leans = np.radians(lean(RIDE.ups)[at])

    def draw(graphics: Graphics):
        # The heart, its push and the track under it are set in the middle of the field together.
        total, scale = held + over, 38
        foot = -UNDER * scale * sin(leans), UNDER * scale * cos(leans)
        extents = [(0, 0), (aside * UNIT, -total * UNIT), (0, -held * UNIT), foot]
        x, y = (room / 2 - (min(each) + max(each)) / 2 for room, each in zip((graphics.width, graphics.height), zip(*extents)))
        pen(graphics, PALETTE.rule)
        graphics.line(0, y, graphics.width, y)
        graphics.push()
        graphics.translate(x, y)
        graphics.rotate(leans)
        pen(graphics, PALETTE.foreground, 1.5)
        graphics.fill(PALETTE.background)
        graphics.triangle(-GAUGE / 2 * scale, DOWN * scale, GAUGE / 2 * scale, DOWN * scale, 0, UNDER * scale)
        graphics.fill(PALETTE.foreground)
        for side in (-1, 1):
            graphics.circle(side * GAUGE / 2 * scale, DOWN * scale, RAIL * scale)
        graphics.circle(0, UNDER * scale, SPINE * scale)
        graphics.pop()
        dart(graphics, x, y, 0, -held * UNIT, PALETTE.foreground, 2)
        dart(graphics, x, y - held * UNIT, aside * UNIT, -over * UNIT, PALETTE.sky, 2)
        dart(graphics, x + .01, y, aside * UNIT, -total * UNIT, PALETTE.warm, 3)
        graphics.no_stroke()
        graphics.fill(PALETTE.foreground)
        graphics.circle(x, y, 4)

    size = (held + over) ** 2 + aside ** 2
    radius = 1 / np.linalg.norm(BEND[at])
    return draw, (("push", f"{size ** .5:.1f} g"), ("speed", f"{SPEED[at]:.1f} m/s"), ("bend", f"{radius:.0f} m" if radius < 200 else "none"), ("lean", f"{abs(degrees(leans)):.0f}°"))


def places():
    figures = []
    for name, distance, said in STATIONS:
        draw, read = pushed(distance)
        figures.append(kit.figure(kit.well(draw, height=236), kit.output(dict(read)), label=name, caption=said))
    return kit.comparison(*figures)


RADIUS, SPEEDS = 9.0, (6, 10, 14, 18)


def bank(speed) -> float:
    """How far a level bend is leaned, so that the push at this speed comes through the seat."""
    return atan2(speed ** 2 / RADIUS, GRAVITY)


def turning(speed) -> Run:
    """A piece of a level bend to the left that is banked for one speed."""
    around = np.linspace(-.42, .75, 40)
    out = np.stack([np.sin(around), 0 * around, np.cos(around)], 1)
    ups = cos(bank(speed)) * np.array([0, 1, 0]) - sin(bank(speed)) * out
    return Run(RADIUS * out - (0, 0, RADIUS), ups)


def bend(speed):
    """One car in the bend, from behind it."""
    run = turning(speed)
    at = seated(run.length * .46, run)
    return shown(lit(*track(run, WHITE), car(RED, position=at.position, rotation=at.rotation), paper(-2.9, .8),
                     camera((-10, 2.1, 2.7), (1.1, -.65, .1), fov="24deg")), 270)


def speeds():
    return kit.comparison(kit.figure(bend(speed), label=f"{speed} m/s, {degrees(bank(speed)):.0f}°", code=f"atan2({speed}**2 / {RADIUS:g}, {GRAVITY})") for speed in SPEEDS)


FULL = np.radians(70)


def rolling(about):
    """A straight that rolls 70 degrees, about the heart or about the middle between the rails, and the way the heart goes."""
    along = np.linspace(0, 20, 80)
    share = np.clip((along - 4) / 12, 0, 1)
    angle = FULL * share ** 2 * (3 - 2 * share)
    ups = np.stack([0 * along, np.cos(angle), np.sin(angle)], 1)
    line = np.stack([along, 0 * along, 0 * along], 1)
    if about == "rail":
        # The rail stays where it is, and the heart goes round it.
        line = line + (0, -DOWN, 0) + DOWN * ups
    return Run(line, ups)


def thrown() -> float:
    """How far to a side the heart is thrown where the roll is about the rail."""
    return DOWN * sin(FULL)


def rolled(about):
    run = rolling(about)
    heart = model(curves.tube(run.curve, .07, radial_segments=10), material=RED)
    return shown(lit(*track(run, WHITE), heart, rods([(at, tuple(np.subtract(at, DOWN * up))) for at, up in zip(run.points[4::5].tolist(), run.ups[4::5])], .035, INK),
                     paper(-2.6, .4), camera((-3.4, 6.4, 12), (8.3, -.85, -.5), fov="26deg")), 250)


def rolls():
    return kit.comparison(
        kit.figure(rolled("heart"), label="Rolled about the heart", caption="The line is laid out by the heart, in red. It runs straight on, and the rails swing round it."),
        kit.figure(rolled("rail"), label="Rolled about the rails", caption=f"The rails run straight on, and whoever rides is thrown {thrown():.1f} m to a side and let down {DOWN * (1 - cos(FULL)):.1f} m."))
