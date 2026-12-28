"""The square with no perspective: an elevation, a side, a plan and an axonometric, to one scale, set out as a draughtsman sets them out."""

from functools import cache
from math import radians, sqrt, tan

import numpy as np

from sigil import kit
from sigil.elements import Element, column, row
from sigil.plot import dimension, plot
from sigil.world import Object, camera, material

from scene_through_a_camera.lens import Seen
from scene_through_a_camera.masonry import sheets
from scene_through_a_camera.page import CELL, INK, RED, framed
from scene_through_a_camera.square import CARD, CUT_AT, EAST, EAVES, NORTH, TOWER, TOWER_HIGH, WEST, cut, forms, lights, standing
from scene_through_a_camera.stills import modelled, photographed, still

UNIT = 14                                       # units of the page to a metre
LEFT, RIGHT, BACK, FRONT, TOP, FOOT = -21.5, 26.5, -29.5, 18.5, 30.0, -3.0   # how much of the square each sheet takes in
ACROSS, DEEP, UP = RIGHT - LEFT, FRONT - BACK, TOP - FOOT
# Architects have the sun over the left shoulder, as far down and back as across: a shadow is then as wide as what throws it stands out.
CONVENTION = (1, -1, -1)
WHITE_CARD = dict(environment=None, ambient_intensity=430.0, exposure=1.0, tonemap="none")
PAPER_SUN = 3100


@cache
def card() -> tuple[Object, ...]:
    return tuple(standing(still, CARD, ground=None, land=False, wire=False))


@cache
def paper_ground() -> tuple[Object, ...]:
    """A floor of card for the plan's shadows, and the walls blacked in where the plan is cut."""
    floor = sheets([(LEFT, 0, FRONT), (RIGHT, 0, FRONT), (RIGHT, 0, BACK), (LEFT, 0, BACK)])
    black = sheets([[(x, CUT_AT - 0.005, front), (right, CUT_AT - 0.005, front), (right, CUT_AT - 0.005, z), (x, CUT_AT - 0.005, z)] for x, z, right, front in cut()])
    return (Object(floor.mesh(), CARD["ochre"]), Object(black.mesh(), material("#11110f", unlit=True)))


def drawing(view, wide: float, high: float, things, sun=CONVENTION) -> object:
    return photographed(view, wide, high, things, moved=False, lit=lights(sun, PAPER_SUN, lantern=False, color="#ffffff"), background=CELL, **WHITE_CARD)


def elevations() -> Element:
    middle, height, depth = (LEFT + RIGHT) / 2, (TOP + FOOT) / 2, (BACK + FRONT) / 2
    # The south wall stands before the front, and near goes by it. The east wing stands before the side, and what goes by that and
    # keeps the tower goes through the range too, which is seen cut open and hollow.
    front = drawing(camera((middle, height, 40), (middle, height, 0), orthographic=UP, near=25), ACROSS * UNIT, UP * UNIT, card())
    side = drawing(camera((60, height, depth), (0, height, depth), orthographic=UP, near=60 - 7), DEEP * UNIT, UP * UNIT, card(), (-1, -1, -1))
    plan = drawing(camera((middle, 60, depth), (middle, 0, depth), up=(0, 0, -1), orthographic=DEEP, near=60 - CUT_AT), ACROSS * UNIT, DEEP * UNIT, (*card(), *paper_ground()))

    def on(x: float, y: float) -> tuple[float, float]:
        return (x - LEFT) * UNIT, (TOP - y) * UNIT

    def under(x: float, z: float) -> tuple[float, float]:
        return (x - LEFT) * UNIT, (z - BACK) * UNIT

    def beside(z: float, y: float) -> tuple[float, float]:
        # Seen from the east, north lies at the right.
        return (FRONT - z) * UNIT, (TOP - y) * UNIT

    said = dict(origin=(0, 0), position="absolute", inset=0, font_size=11)
    red = dict(color=RED, font_weight=700)
    ground = lambda pen: _ground_line(pen, UNIT * -FOOT)
    front = framed(front, ACROSS * UNIT, UP * UNIT, plot(
        dimension("36 m", on(WEST, 0), on(EAST, 0), anchor="bottom", offset=3, **red), dimension("3.6", on(-7.2, 5.1), on(-3.6, 5.1), offset=0, **red),
        dimension("9.4", on(WEST, 0), on(WEST, EAVES), anchor="left", offset=10, **red), dimension("28 m", on(TOWER[0] + 2.65, 0), on(TOWER[0] + 2.65, TOWER_HIGH), anchor="right", offset=18, **red), **said), drawn=ground)
    side = framed(side, DEEP * UNIT, UP * UNIT, plot(
        dimension("32.3 m", beside(16.3, 0), beside(NORTH, 0), anchor="bottom", offset=3, **red), dimension("6.4", beside(16.2, 0), beside(16.2, 6.4), anchor="left", offset=2, **red), **said), drawn=ground)
    plan = framed(plan, ACROSS * UNIT, DEEP * UNIT, plot(
        dimension("4 m", under(-4, 12.5), under(0, 12.5), offset=0, **red), dimension("3.6", under(-7.2, NORTH), under(-3.6, NORTH), anchor="bottom", offset=4, **red),
        dimension("5 m", under(8.3, NORTH - 5.6), under(8.3, NORTH - 0.6), anchor="right", offset=0, **red), **said), drawn=_bands)
    wide, high = DEEP * UNIT, DEEP * UNIT
    return column(
        row(kit.figure(front, label="Front", code="camera((2.5, 13.5, 40), (2.5, 13.5, 0), orthographic=33, near=25)"),
            kit.figure(side, label="Side from the east, cut at 7 m", code="camera((60, 13.5, -5.5), (0, 13.5, -5.5), orthographic=33, near=53)"), gap=16),
        row(kit.figure(plan, label="Plan, cut at 1.2 m", code="camera((2.5, 60, -5.5), (2.5, 0, -5.5), up=(0, 0, -1), orthographic=48, near=58.8)", flex_shrink=0, width=ACROSS * UNIT),
            axonometric(wide, high), gap=16), gap=22)


def _ground_line(pen, above: float) -> None:
    pen.no_stroke()
    pen.fill(INK)
    pen.rect(0, pen.height - above, pen.width, 1.5)


def _bands(pen) -> None:
    """The white bands of the paving, four metres apart, which card does not show."""
    pen.stroke(INK + "40")
    pen.stroke_width(0.75)
    x, z = [(at - LEFT) * UNIT for at in range(-16, 17, 4)], [(at - BACK) * UNIT for at in range(-16, 17, 4)]
    pen.lines([(at, z[0], at, z[-1] + 3.6) for at in x] + [(x[0] - 20, at, x[-1] + 20, at) for at in z])


def axonometric(wide: float, high: float) -> Element:
    """The three directions of the square at one scale, so that a metre is as long along each."""
    tall = 62.0
    way = np.array([1, 1, 1]) / sqrt(3)
    aim = np.array([0.0, 5.0, -3.0])
    view = camera(tuple(aim + way * 90), tuple(aim), orthographic=tall, near=1)
    flat, seen = photographed(view, wide, high, modelled(), background=CELL), Seen(view, wide, high)
    metres = [np.linalg.norm(np.subtract(*seen([(0, 0, 0), step]))) for step in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    # The same from a long way off through a long lens, and how far apart the two put the farthest point of the square.
    away = tall / 2 / tan(radians(6) / 2)
    far = Seen(camera(tuple(aim + way * away), tuple(aim), fov="6deg"), wide, high)
    points = np.concatenate([forms()[name].points for name in ("ochre", "rose", "salmon", "brick", "roof", "wild")])
    apart = np.linalg.norm(far(points) - seen(points), axis=1).max()
    corner = np.array([20.0, 0, 26.0])
    ends = [(corner - (10, 0, 0), corner), (corner - (10, 0, 0), corner + (-10, 10, 0)), (corner, corner - (0, 0, 10))]
    bars = [tuple(map(tuple, seen(end))) for end in ends]
    over = plot(*(dimension("10 m", *bar, anchor=anchor, offset=2, color=RED, font_weight=700) for bar, anchor in zip(bars, ("bottom", "left", "bottom"))), origin=(0, 0), position="absolute", inset=0, font_size=11)
    return kit.figure(framed(flat, wide, high, over), label="Axonometric", width=wide, flex_shrink=0, code="camera(aim + (52, 52, 52), aim, orthographic=62)",
                      caption=f"A metre comes out {metres[0]:.2f}, {metres[1]:.2f} and {metres[2]:.2f} units long, across, up and back. Through fov=\"6deg\" from {away:.0f} m the same picture is nowhere more than {apart:.0f} units off this one.")
