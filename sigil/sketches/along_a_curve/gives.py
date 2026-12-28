"""Where it gives: a bend tighter than the section, a line that stands on end, a closed line whose ends must meet, and a bend that jumps."""

from math import cos, degrees, pi, radians, sin, tau

import numpy as np

from sigil import curves, kit, shapes, solids
from sigil.world import Mesh, camera, material, model

from along_a_curve.hero import lit, paper
from along_a_curve.look import arrows, shown
from along_a_curve.track import INK, RED, WHITE, turned

# A pipe that is bent.

PIPE, RADII = .8, (2.0, 1.2, .8, .5)
GLASS = material("rgb(70 72 76 / 0.30)", alpha_mode="blend", double_sided=True, roughness=.25)
FOLD = material("#d4122b", double_sided=True, roughness=.6)


def elbow(radius):
    """A line that comes straight, goes half round a bend and leaves straight, its points close enough to hold the bend even."""
    straight = [(-1.7 + 1.7 * at / 6, radius, 0) for at in range(6)]
    return curves.curve([*straight, *[(radius * sin(turn), radius * cos(turn), 0) for turn in np.linspace(0, pi, 25)],
                         *[(-1.7 * at / 6, -radius, 0) for at in range(1, 7)]])


def folded(line, radius, around=120, along=600):
    """The walls of a pipe that run backwards, as a mesh of their own, how much of the wall of the round part they are, and how far
    the inside of that goes for each metre of the line.

    Where a straight joins the bend the curve through these points bends more tightly than either, so the two figures are taken from
    the middle of the bend alone.
    """
    places = curves.along(line, along)
    at, ahead, up, right = (np.array([getattr(place, name) for place in places]) for name in ("position", "forward", "up", "right"))
    turn = np.linspace(0, tau, around + 1)
    wall = at[:, None] + 1.004 * PIPE * (np.cos(turn)[:, None] * up[:, None] + np.sin(turn)[:, None] * right[:, None])
    gone = ((wall[1:] - wall[:-1]) * ahead[:-1, None]).sum(2)[:, :-1] / (line.length() / (along - 1))
    back = gone < -.005
    bent = at[:-1, 0] > .5 * radius
    corners = [(ring * (around + 1) + side, (ring + 1) * (around + 1) + side) for ring, side in zip(*np.nonzero(back))]
    made = Mesh.triangles([tuple(point) for point in wall.reshape(-1, 3).tolist()], [index for low, high in corners for index in (low, high, low + 1, low + 1, high, high + 1)]) if corners else None
    return made, back[bent].mean(), np.median(gone[bent].min(1))


def bends():
    figures = []
    for radius in RADII:
        line = elbow(radius)
        fold, share, least = folded(line, radius)
        figures.append(kit.figure(
            shown(lit(model(curves.tube(line, PIPE, open_ended=True, radial_segments=32), material=GLASS), model(fold, material=FOLD) if fold else None,
                      model(curves.tube(line, .035), material=INK), paper(-3.6, .4), camera((2.4, 2.2, 13), (.15, -.05, 0), fov="26deg")), 240),
            label=f"Round a bend of {radius:g} m", code=f"curves.tube(bend, {PIPE})",
            caption=f"{share:.0%} of the wall of the bend runs backwards, in red: its inside goes {-least:.2f} m the other way for each metre of the line. The two straights run through one another as well, which no bend is to blame for."
            if share > .02 else f"The inner wall goes {round(least, 2) + 0:.2f} m for each metre of the line." + (" It turns on the spot, and the two straights touch." if radius == PIPE else "")))
    return kit.comparison(figures)


# A line that stands on end, and an up that is upright.

STEEPEST, LOOPED = (80, 85, 88, 90), 5.0


def tipped(steepest):
    """The first half of a loop whose plane is tipped to a side, so that it is nowhere steeper than so many degrees."""
    tip = radians(90 - steepest)
    return [(LOOPED * sin(turn), LOOPED * (1 - cos(turn)) * cos(tip), LOOPED * (1 - cos(turn)) * sin(tip) - .12 * LOOPED * turn / pi) for turn in np.linspace(-.5, pi + .35, 60)]


def turning_over(points):
    """From where to where along it an upright line turns over: the middle four fifths of what it is rolled past a carried one."""
    many = 1500
    kept, upright = curves.along(curves.curve(points), many), curves.along(curves.curve(points, upright=True), many)
    roll = np.unwrap([np.arctan2(np.dot(one.up, other.right), np.dot(one.up, other.up)) for one, other in zip(upright, kept)])
    gone = np.abs(roll - roll[0]) / abs(roll[-1] - roll[0])
    return [float(np.argmax(gone > share)) / (many - 1) * curves.curve(points).length() for share in (.1, .9)]


def on_end():
    figures = []
    plank = shapes.xywh(-.75, -.09, 1.5, .18)
    for steepest in STEEPEST:
        points = tipped(steepest)
        line = curves.curve(points, upright=True)
        start, end = turning_over(points)
        bodies = [model(curves.sweep(line, plank, start=low, end=high, segments=24), material=made) for low, high, made in ((0, start, WHITE), (start, end, RED), (end, line.length(), WHITE))]
        figures.append(kit.figure(
            shown(lit(*bodies, paper(-1.4, .5), camera((-9, 9, 25), (.4, 4.6, 0), fov="27deg")), 270),
            label=f"{steepest}° at its steepest", code="upright=True", caption=f"Four fifths of the turn are done in {end - start:.1f} m." + (" Within 6° of the vertical there is no up to go by, and the turn is spread over that." if steepest == 90 else "")))
    return kit.comparison(figures)


# A closed line.

RING = [(3.4 * cos(turn), .95 * sin(2 * turn + .5) + .3 * cos(turn), 2.6 * sin(turn)) for turn in np.linspace(1.3, 1.3 + tau, 36, endpoint=False)]
BEAM = shapes.xywh(-.42, -.16, .84, .32)
LATER = 31                              # how many points later the same ring is begun


def between(one, other, about) -> float:
    """The angle from one way to another about a third, in degrees."""
    return degrees(np.arctan2(np.dot(np.cross(one, other), about), np.dot(one, other)))


def closing():
    laid, closed = curves.curve([*RING, RING[0]]), curves.curve(RING, closed=True)
    first, last = curves.on_curve(laid, 0), curves.on_curve(laid, "100%")
    gap = between(first.up, last.up, first.forward)
    cuts = [model(solids.extrude(BEAM, .03), material=RED, position=place.position, rotation=turned(place.right, place.up)) for place in (curves.on_curve(laid, .0), curves.on_curve(laid, laid.length() * .97))]
    eye = {"position": (5.6, 5.2, 10.5), "target": (.1, -.15, 0), "fov": "31deg"}
    later = curves.curve(RING[LATER:] + RING[:LATER], closed=True)
    shift = float(np.linalg.norm([np.subtract(place.position, RING[LATER]) for place in curves.along(closed, 4000)], axis=1).argmin()) / 4000
    places = [(share, curves.on_curve(closed, share * closed.length()), curves.on_curve(later, (share - shift) * closed.length())) for share in np.arange(24) / 24]
    apart = np.mean([abs(between(one.up, other.up, one.forward)) for _, one, other in places])
    ups = [arrows([place[index].position for place in places], [place[index].up for place in places], 1.05, made, .028) for index, made in ((1, INK), (2, RED))]
    return kit.comparison(
        kit.figure(shown(lit(model(curves.sweep(laid, BEAM, end="97%"), material=WHITE), cuts, paper(-2.4, .4), camera(**eye)), 300), label="Laid open",
                   code="curves.curve([*points, points[0]])", caption=f"Carried once round, the up comes back turned by {abs(gap):.0f}°. Nobody rolled it: it is what the bends of a round trip come to."),
        kit.figure(shown(lit(model(curves.sweep(closed, BEAM), material=WHITE), paper(-2.4, .4), camera(**eye)), 300), label="Closed",
                   code="curves.curve(points, closed=True)", caption=f"The ends meet, because {abs(gap) / closed.length():.1f}° are taken up in every metre, on the straight as in a bend."),
        kit.figure(shown(lit(model(curves.tube(closed, .05), material=WHITE), ups, paper(-2.4, .4), camera(**eye)), 300), label="The same, begun at another of its points",
                   code=f"curves.curve(points[{LATER}:] + points[:{LATER}], closed=True)", caption=f"The first point settles which way is up for all of it. In red begun {LATER} points later: {apart:.0f}° from the ups in ink, all the way round."))


# How tightly a circle bends that is given by a few points.

GIVEN = (6, 8, 12, 24)


def bent(count, many=720):
    """How tightly the smooth line through some points of a circle of radius 1 bends, all the way round."""
    line = curves.curve([(cos(tau * at / count), 0, sin(tau * at / count)) for at in range(count)], closed=True)
    ahead = np.array([place.forward for place in curves.along(line, many)])
    return np.linalg.norm(np.roll(ahead, -1, 0) - np.roll(ahead, 1, 0), axis=1) / (2 * line.length() / many)


def tightness():
    runs = {count: bent(count) for count in GIVEN}
    third = 240
    series = {f"{count} points": [(360 * at / 720, float(run[at])) for at in range(third + 1)] for count, run in runs.items()}
    return (kit.chart(series, marked=f"{GIVEN[0]} points", x_ticks={0: "0°", 30: "30°", 60: "60°", 90: "90°", 120: "120° of the circle"}, y_ticks=(.5, 1, 1.5, 2), height=190),
            kit.table([(f"{count} points", f"{run.min():.2f}", f"{run.max():.2f}") for count, run in runs.items()], heads=("a circle of radius 1 through", "bends at least", "and at most"), marked=0))
