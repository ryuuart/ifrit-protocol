"""Even distances beside even steps: ties, a lettered band and a train, each set along one line by both."""

from math import cos, pi

import numpy as np

from sigil import curves, kit, shapes
from sigil.world import Mesh, camera, material, model, texture

from along_a_curve.hero import LIT_FROM, ground, lettered, lit, paper
from along_a_curve.look import PALETTE, shown
from along_a_curve.ride import AHEAD_BY, AT, LENGTH, RIDE, TIMES, beside, distance_at
from along_a_curve.track import DOWN, GAUGE, INK, RAIL, RED, SPINE, STEEL, UNDER, WHITE, car, columns, seated, ties, track

# A hill as someone clicks it in: close together where it turns, and far apart where it does not.
CLICKED = [(x, 3.1 * (1 + cos(pi * x / 16)), 0) for x in (-16, -14.6, -12.8, -7.4, -4.2, -2.6, -1, .6, 6.4, 11.8, 13.8, 16)]
LINE = curves.curve(CLICKED, upright=True)
PER = 3                                 # steps from one point to the next
LETTERS = "ONE LINE, ONE LENGTH, ONE CLOTH"
CLOTH = 1.7


def stepped():
    """The distance of each step along the line: every share of the way from one of its points to the next.

    A curve answers for a distance and not for a point of it, so the distance of each point is looked for along the line.
    """
    many = np.array([place.position for place in curves.along(LINE, 6000)])
    knots = [np.linalg.norm(many - point, axis=1).argmin() / 5999 * LINE.length() for point in CLICKED]
    return np.interp(np.arange((len(CLICKED) - 1) * PER + 1) / PER, np.arange(len(CLICKED)), knots)


STEPS = stepped()
COUNT = len(STEPS)
SETS = {"steps": [curves.on_curve(LINE, float(at)) for at in STEPS], "distances": curves.along(LINE, COUNT)}


def cloth(by):
    """The lettered band under the hill, laid a step at a time, or as a ribbon lays it, by distance."""
    worn = material(color_texture=texture(lettered(LETTERS, LINE.length(), CLOTH), density=1), double_sided=True, roughness=.8)
    top = UNDER + SPINE + .35
    if by == "steps":
        return model(Mesh.grid([[beside(at, up=-drop) for at in SETS[by]] for drop in (top, top + CLOTH)]), material=worn)
    # A ribbon has its curve down its middle, so the band has a lower curve of its own.
    under = [beside(place, up=-top - CLOTH / 2) for place in curves.along(LINE, 60)]
    return model(curves.ribbon(curves.curve(under, upright=True), CLOTH, segments=3), material=worn)


def hill(by):
    rails = [model(curves.sweep(LINE, shapes.circle(x=side * GAUGE / 2, y=DOWN, radius=RAIL)), material=STEEL) for side in (-1, 1)]
    spine = model(curves.sweep(LINE, shapes.circle(y=UNDER, radius=SPINE)), material=WHITE)
    return shown(lit(*rails, spine, ties(SETS[by], RED), cloth(by), paper(-4.6, .8), camera((-4.5, 5.2, 42), (0, .4, 0), fov="18.6deg")), 340)


def gaps(by):
    """How far it is from each tie to the next, as a bar for each."""
    at = STEPS if by == "steps" else np.linspace(0, LINE.length(), COUNT)
    apart = np.diff(at)
    return kit.strip([(PALETTE.warm if by == "distances" else PALETTE.figure, gap / np.diff(STEPS).max()) for gap in apart], height=34), apart


def ties_and_cloth():
    figures = []
    for by, name, code, said in (
            ("steps", "By even steps", "Mesh.grid([[beside(place, up) for place in steps] for up in (top, foot)])", "A step is as long as its points are far apart. They were set closely up to the top and at both feet, and far apart just past it, so ties and words crowd in the one and are drawn out in the other."),
            ("distances", "By even distances", f"curves.along(line, {COUNT})   curves.ribbon(line, {CLOTH})", "As many ties, all as far from one another as the last. The words keep their shape, up the hill and down it.")):
        bars, apart = gaps(by)
        figures.append(kit.figure(hill(by), kit.section(f"{apart.min():.2f} to {apart.max():.2f} m from a tie to the next" if by == "steps" else f"{apart.max():.2f} m from every tie to the next", bars, minor=True), label=name, code=code, caption=said))
    return kit.comparison(*figures)


CARS, COUPLED, LATER = 5, 2.75, .5
HEAD = 72.0                             # where the first car is


def trains():
    """Five cars over the top of the lift: each so many seconds behind the one before, and each so many metres."""
    when = float(np.interp(HEAD - AHEAD_BY, np.append(AT, LENGTH), TIMES))
    behind = {"time": [distance_at(when - LATER * index) for index in range(CARS)], "distance": [HEAD - COUPLED * index for index in range(CARS)]}

    def view(at):
        stood = [seated(distance) for distance in at]
        return shown(lit(*track(RIDE, WHITE), *columns(RIDE), *ground(), [car(INK if index else RED, position=place.position, rotation=place.rotation) for index, place in enumerate(stood)],
                         camera((-55, 28, 12), (-29, 17.4, -11), fov="21deg"), turned=LIT_FROM), 300)

    apart = -np.diff(behind["time"])
    return kit.comparison(
        kit.figure(view(behind["time"]), label=f"Each {LATER} s behind the last", caption=f"The cars are {apart.min():.1f} to {apart.max():.1f} m apart: they run into one another on top, where they are slow, and part as they fall."),
        kit.figure(view(behind["distance"]), label=f"Each {COUPLED} m behind the last", caption="They are coupled, so all are as fast as one another at any moment, wherever on the hill each is."))
