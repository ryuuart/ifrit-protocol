"""What the solver knows, drawn over what is seen: the sticks by how wrong they are, the cylinders that the world is told of, the
particles, what touches, and where some of them were in each of the last steps."""

from dataclasses import dataclass
from math import tan

import numpy as np

from sigil import Gradient, Path, color
from sigil.motion import ease

from . import raster
from .run import BOMB, CAPSULE, DRAG, HIT, LET_GO, SITE, TARGET
from .solver import HEAD, RIGHT_KNEE, LEFT_KNEE, LEFT_SHOULDER, SIDE

BONE, STEEL, BLUE, RED, INK = "#e8e6e1", "#8a8f9c", "#6fa8dc", "#e2523c", "#0b0c0e"
#: How far a stick is out, as a share of its length, and the colour it is drawn in.
RAMP = [(0.000, "#4fc79e"), (0.004, "#93c866"), (0.010, "#f2a73b"), (0.020, "#e2673a"), (0.035, "#c8402f")]
AT, TINTS = np.array([error for error, _ in RAMP]), np.array([color.rgba(tint)[:3] for _, tint in RAMP])


def tints(errors, darker=1.0):
    """The colour of each of some errors."""
    return np.column_stack([np.interp(errors, AT, TINTS[:, part]) for part in range(3)]) * darker


@dataclass
class Eye:
    """The scene's camera once more, for whole arrays of places."""

    place: tuple
    target: tuple
    height: float                                            # of what is seen, from bottom to top, in radians
    size: tuple                                              # of the picture

    def __post_init__(self):
        ahead = np.subtract(self.target, self.place)
        self.ahead = ahead / np.linalg.norm(ahead)
        self.across = np.cross(self.ahead, (0, 1, 0))
        self.across /= np.linalg.norm(self.across)
        self.up = np.cross(self.across, self.ahead)
        self.focal = self.size[1] / 2 / tan(self.height / 2)

    def seen(self, places):
        """Where places are seen, a row ``(x, y)`` each, and how many units of the page one of the world's is there."""
        way = np.asarray(places, float) - self.place
        large = self.focal / np.maximum(way @ self.ahead, 1)
        return np.column_stack([self.size[0] / 2 + way @ self.across * large, self.size[1] / 2 - way @ self.up * large]), large


def capsules(ends, radii):
    """The outline of a capped cylinder for each stick, all as one path: a circle at either end and what lies between them."""
    turn = np.linspace(-np.pi / 2, np.pi / 2, 9)
    a, b = ends[:, 0], ends[:, 1]
    along = np.arctan2(*(b - a).T[::-1])
    half = lambda middle, radius, start: middle[:, None] + radius[:, None, None] * np.stack([np.cos(start[:, None] + turn), np.sin(start[:, None] + turn)], -1)
    return Path.polygons(np.concatenate([half(b, radii[:, 1], along), half(a, radii[:, 0], along + np.pi)], 1))


def corner_lines():
    """The edges of the cube that are seen: those round its far side, and those that come from it."""
    far = [(0, 0, 0), (SIDE, 0, 0), (SIDE, SIDE, 0), (0, SIDE, 0)]
    return np.array([pair for pair in zip(far, far[1:] + far[:1])] + [((x, y, 0), (x, y, SIDE + 200)) for x, y, _ in far], float)


def overlay(run, eye):
    """The drawing that lies over the scene."""
    lines, large = eye.seen(corner_lines().reshape(-1, 3))
    lines = lines.reshape(-1, 4)
    ticks = eye.seen([(at, 0, 0) for at in range(0, 1001, 100)])[0]

    def body(pen, body, tint, width):
        places, _ = eye.seen(body.now)
        ends = np.array([stick[:2] for stick in body.sticks])
        pen.stroke_width(width)
        pen.stroke(tint)
        pen.lines(places[ends].reshape(-1, 4))
        return places

    def particles(pen, places, pinned):
        pen.no_stroke()
        pen.fill(BONE)
        pen.instances(Path.circle(0, 0, 2.0), np.delete(places, list(pinned), 0))
        for x, y in places[list(pinned)]:
            pen.fill(RED)
            pen.circle(x, y, 3.4)
            pen.fill(BONE)
            pen.circle(x, y, 1.6)

    def draw(pen):
        pen.stroke_linecap("round")
        pen.no_fill()
        pen.stroke(color.with_alpha(BLUE, 0.35))
        pen.stroke_width(1)
        pen.lines(lines)
        for index, (x, y) in enumerate(ticks):
            pen.line(x, y, x, y + (7 if index % 5 == 0 else 4))

        particles(pen, body(pen, run.cloth, color.with_alpha(BONE, 0.45), 0.8), run.cloth.pinned)
        for plant in run.plants:
            particles(pen, body(pen, plant, color.with_alpha(BONE, 0.30), 0.7), plant.pinned)

        # Where three of the particles were, a dot to a step. How fast one goes is said by nothing but how far apart its dots lie.
        if len(run.trail) > 1:
            past = np.array(run.trail)
            places, _ = eye.seen(past.reshape(-1, 3))
            age = np.repeat(np.linspace(0.05, 0.9, len(past)), past.shape[1])
            pen.no_stroke()
            pen.instances(Path.circle(0, 0, 1.7), places, fill=np.column_stack([np.ones((len(age), 3)) * (0.98, 0.93, 0.74), age * run.shown]))

        corpse(pen)
        marks(pen)
        burst(pen)
        words(pen)

    def corpse(pen):
        body, shown = run.corpse, run.shown
        places, large = eye.seen(body.now)
        ends = np.array([stick[:2] for stick in body.sticks])
        outline = capsules(places[ends], (large * CAPSULE)[ends])
        pen.no_stroke()
        pen.fill(color.with_alpha(BLUE, 0.13 * shown))
        pen.path(outline)
        pen.no_fill()
        pen.stroke(color.with_alpha(BLUE, 0.34 * shown))
        pen.stroke_width(0.7)
        pen.path(outline)
        pen.stroke(color.with_alpha(INK, 0.55 * shown))
        pen.stroke_width(5.0)
        pen.lines(places[ends].reshape(-1, 4))
        pen.stroke_width(3.0)
        pen.lines(places[ends].reshape(-1, 4), stroke=np.column_stack([tints(body.errors()), np.full(len(ends), shown)]))
        pen.stroke(color.with_alpha(RED, 0.9 * shown))
        pen.stroke_width(1.4)
        pen.stroke_dasharray([2.5, 4])
        pen.line(*places[RIGHT_KNEE], *places[LEFT_KNEE])
        pen.stroke_dasharray(None)
        pen.no_stroke()
        pen.fill(color.with_alpha(INK, 0.6 * shown))
        pen.instances(Path.circle(0, 0, 4.4), places)
        pen.fill(color.with_alpha(BONE, shown))
        pen.instances(Path.circle(0, 0, 3.2), places)

    def marks(pen):
        pen.no_fill()
        if run.corpse.contacts and run.time >= HIT:
            touch = np.array(run.corpse.contacts)
            foot, _ = eye.seen(touch[:, 0] - touch[:, 1] * CAPSULE)
            tip, _ = eye.seen(touch[:, 0] + touch[:, 1] * 26)
            pen.stroke(color.with_alpha(RED, run.shown))
            pen.stroke_width(1.6)
            pen.lines(np.hstack([foot, tip]))
            pen.instances(Path.circle(0, 0, 6), foot)
        (x, y), = eye.seen([(SITE[0], 0, SITE[2])])[0]       # where the bomb lies under the floor
        pen.stroke(color.with_alpha(RED, 0.9))
        pen.stroke_width(1.2)
        pen.circle(x, y, 8)
        pen.line(x - 13, y, x + 13, y)
        pen.line(x, y - 13, x, y + 13)
        if HIT <= run.time < HIT + 0.5:
            x, y = eye.seen(run.corpse.now)[0][LEFT_SHOULDER]
            pen.stroke_width(2.4)
            pen.lines([(x + 12, y, x + 26, y - 11), (x + 12, y, x + 26, y + 11), (x + 12, y, x + 54, y)])
        if run.held and run.taken:                           # the hand is where it is told to be, so the pull is shown from where it was taken
            (x0, y0), (x1, y1), (x2, y2) = eye.seen([run.taken, run.held, TARGET])[0]
            pen.stroke([(BLUE, 1.8), (INK, 3.6)])
            pen.stroke_dasharray([5, 6], -run.steps)
            pen.line(x0, y0, x1, y1)
            pen.stroke_dasharray(None)
            pen.stroke(color.with_alpha(BLUE, 0.5))
            pen.stroke_width(1)
            pen.line(x1, y1, x2, y2)
            pen.stroke(RED)
            pen.stroke_width(1.8)
            pen.circle(x1, y1, 11)

    def burst(pen):
        lit = ease("quad-out")(run.flash)
        if lit > 0:
            (x, y), = eye.seen([(SITE[0] + 40, 10, SITE[2] + 40)])[0]
            pen.no_stroke()
            with pen.layer(blend_mode="plus-lighter"):
                pen.fill(Gradient.radial(x, y, 230, [(color.with_alpha("#fff3e2", lit), 0), (color.with_alpha("#ffc98a", 0.55 * lit), 0.3), (color.with_alpha("#c8402f", 0), 1)]))
                pen.circle(x, y, 230)

    def words(pen):
        for index, (step, line) in enumerate(run.log):
            raster.write(pen, f"{step:5} {line}", 18, 16 + 18 * index, BONE)
        errors = run.corpse.errors()
        worst = max(errors)
        right = eye.size[0] - 18
        raster.write(pen, f"step {run.steps}", right, 16, BONE, align=1)
        raster.write(pen, f"max e {100 * worst:5.2f}%", right, 34, tuple(tints([worst])[0]), align=1)
        raster.write(pen, f"contacts {len(run.corpse.contacts) if run.time >= HIT else 0}", right, 52, BONE, align=1)
        near, _ = eye.seen([(0, 0, 0), (SIDE, SIDE, 0), (*SITE[:1], 0, SITE[2]), run.corpse.now[HEAD]])
        raster.write(pen, "0 0 0", near[0][0] + 4, near[0][1] + 12, BLUE, 1)
        raster.write(pen, "1000 1000 1000", near[1][0] - 6, max(near[1][1], 6), BLUE, 1, align=1)
        raster.write(pen, "bomb", near[2][0] + 14, near[2][1] + 8, RED, 1)
        x, now = 18, phase(run.time)
        for name in PHASES:
            raster.write(pen, name, x, eye.size[1] - 26, RED if name == now else color.with_alpha(BONE, 0.4))
            x += 12 * (len(name) + 1)
    return draw


PHASES = ("spawn", "hit", "bomb", "settle", "drag")


def phase(time):
    """What is being done to him."""
    return "spawn" if time < HIT else "hit" if time < BOMB else "bomb" if time < BOMB + 0.5 else "drag" if DRAG <= time < LET_GO else "settle"
