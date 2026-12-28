"""The square with no perspective: an elevation, a side, a plan and an axonometric, to one scale, set out as a draughtsman sets them out."""

from functools import cache
from math import radians, sqrt, tan

import numpy as np

from sigil.elements import Element, box, canvas, column, row, text
from sigil.plot import dimension, plot
from sigil.world import Object, camera, material

from scene_through_a_camera.lens import Seen
from scene_through_a_camera.masonry import sheets
from scene_through_a_camera.page import CELL, INK, RED, framed, words
from scene_through_a_camera.square import CARD, CUT_AT, EAST, EAVES, FLOOR, NORTH, SHAFT, SOUTH, TOWER, TOWER_HIGH, TREE, WALL, WEST, WILD, cut, forms, lights, standing
from scene_through_a_camera.stills import modelled, photographed, still

UNIT = 14                                       # units of the page to a metre
LEFT, RIGHT, BACK, FRONT, TOP, FOOT = -21.5, 26.5, -29.5, 18.5, 30.0, -3.0   # how much of the square each sheet takes in
ACROSS, DEEP, UP = RIGHT - LEFT, FRONT - BACK, TOP - FOOT
# Architects have the sun over the left shoulder, as far down and back as across: a shadow is then as wide as what throws it stands out.
CONVENTION = (1, -1, -1)
WHITE_CARD = dict(environment=None, ambient_intensity=430.0, exposure=1.0, tonemap="none")
PAPER_SUN = 3100
SECTION = 7.0                                   # how far east of the middle the side is cut
HEAD, BETWEEN, UNDER = 46, 16, 22               # how high the words over a drawing are, and what is left beside it and below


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
    # The south wall stands before the front, and near goes by it. The east wing stands before the side. What goes by that and keeps the
    # tower goes through the range too, so the side is a section: what it cuts is blacked in, as near= leaves it hollow.
    front = drawing(camera((middle, height, 40), (middle, height, 0), orthographic=UP, near=25), ACROSS * UNIT, UP * UNIT, card())
    side = drawing(camera((60, height, depth), (0, height, depth), orthographic=UP, near=60 - SECTION), DEEP * UNIT, UP * UNIT, card(), (-1, -1, -1))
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
        dimension(f"{EAST - WEST:g} m", on(WEST, 0), on(EAST, 0), anchor="bottom", offset=3, **red),
        dimension(f"{EAVES:g}", on(WEST, 0), on(WEST, EAVES), anchor="left", offset=10, **red), dimension(f"{TOWER_HIGH:g} m", on(TOWER[0] + 2.65, 0), on(TOWER[0] + 2.65, TOWER_HIGH), anchor="right", offset=18, **red), **said), drawn=ground)

    def cut_through(pen):
        ground(pen)
        pen.no_stroke()
        pen.fill("#11110f")
        for z, y, front_, top in ((NORTH - 0.6, 0, NORTH, FLOOR), (NORTH - 0.3, FLOOR, NORTH, EAVES), (NORTH - 5.7, FLOOR, NORTH - 0.6, FLOOR + 0.3), (NORTH - 6.15, 0, NORTH - 5.65, EAVES), (SOUTH, 0, SOUTH + 0.6, WILD + 0.18)):
            (left, high), (right, low) = beside(front_, top), beside(z, y)
            pen.rect(left, high, right - left, low - high)
        pen.polygon([beside(NORTH + 0.62, EAVES + 0.1), beside(NORTH - 6.58, EAVES + 2.0), beside(NORTH - 6.58, EAVES + 1.65), beside(NORTH + 0.62, EAVES - 0.2)])

    side = framed(side, DEEP * UNIT, UP * UNIT, plot(
        dimension("32.9 m", beside(SOUTH + 0.6, 0), beside(NORTH, 0), anchor="bottom", offset=3, **red), dimension(f"{WALL:g}", beside(12.6, 0), beside(12.6, WALL), anchor="left", offset=0, **red), **said), drawn=cut_through)

    def plan_over(pen):
        _bands(pen)
        # Where the section is taken, and the way it is looked along.
        x = under(SECTION, 0)[0]
        pen.stroke(RED)
        pen.stroke_width(1)
        pen.stroke_dasharray((14, 3, 3, 3))
        pen.line(x, 8, x, DEEP * UNIT - 8)
        pen.stroke_dasharray(None)
        pen.no_stroke()
        pen.fill(RED)
        for y in (8, DEEP * UNIT - 8):
            pen.triangle(x, y - 5, x, y + 5, x - 9, y)

    plan = framed(plan, ACROSS * UNIT, DEEP * UNIT, plot(
        dimension("4 m", under(-4, 12.5), under(0, 12.5), offset=0, **red), dimension("3.6", under(-7.2, NORTH), under(-3.6, NORTH), anchor="bottom", offset=4, **red),
        dimension("5 m", under(12.0, NORTH - 5.6), under(12.0, NORTH - 0.6), anchor="right", offset=0, **red), **said), *(words("A", under(SECTION, 0)[0] + 6, y, color=RED, font_weight=700) for y in (2, DEEP * UNIT - 16)), drawn=plan_over)
    wide, high = DEEP * UNIT, DEEP * UNIT

    def tied(pen):
        """The lines a draughtsman carries from one drawing to the next: down from the front to the plan, and across from it to the side."""
        pen.stroke(INK + "66")
        pen.stroke_width(0.75)
        lower = HEAD + UP * UNIT + UNDER + HEAD
        for x, y, z in ((WEST, 0, NORTH), (EAST, 0, NORTH), (TOWER[0] - 2.2, 0, TOWER[1]), (TOWER[0] + 2.2, 0, TOWER[1]), (TREE[0], 0, TREE[1])):
            pen.line(on(x, y)[0], HEAD + on(x, y)[1], under(x, z)[0], lower + under(x, z)[1])
        beyond = ACROSS * UNIT + BETWEEN
        for x, y, z in ((TOWER[0], TOWER_HIGH, TOWER[1]), (TOWER[0] + 2.6, SHAFT, TOWER[1] + 2.6), (EAST, EAVES, NORTH), (EAST, FLOOR, NORTH)):
            pen.line(on(x, y)[0], HEAD + on(x, y)[1], beyond + beside(z, y)[0], HEAD + beside(z, y)[1])

    head = lambda name, code: column(text(name, font_weight=700, font_size=13), text(code, classes="code"), height=HEAD, gap=5)
    isometric, told = axonometric(wide, high)
    sheet = column(
        row(column(head("Front", "camera((2.5, 13.5, 40), (2.5, 13.5, 0), orthographic=33, near=25)"), front, gap=0),
            column(head(f"Section A, {SECTION:g} m east of the middle, seen from the east. What is cut is black", "camera((60, 13.5, \N{MINUS SIGN}5.5), (0, 13.5, \N{MINUS SIGN}5.5), orthographic=33, near=53)"), side, gap=0), gap=BETWEEN),
        row(column(head("Plan, cut at 1.2 m", "camera((2.5, 60, \N{MINUS SIGN}5.5), (2.5, 0, \N{MINUS SIGN}5.5), up=(0, 0, \N{MINUS SIGN}1), orthographic=48, near=58.8)"), plan, gap=0),
            column(head("Axonometric", "camera(aim + (52, 52, 52), aim, orthographic=77)"), isometric, gap=0), gap=BETWEEN), gap=UNDER)
    whole_wide, whole_high = (ACROSS + DEEP) * UNIT + BETWEEN, 2 * HEAD + (UP + DEEP) * UNIT + UNDER
    return column(box(sheet, canvas(tied, position="absolute", left=0, top=0, width=whole_wide, height=whole_high), width=whole_wide, height=whole_high, position="relative"),
                  row(text("The thin lines tie the drawings: each goes down from the front to the same edge in the plan, or across from it to the same height in the section. Under a drawing hand they are how the second and the third are made.", classes="caption", width=ACROSS * UNIT), text(told, classes="caption", width=wide), gap=BETWEEN), gap=10)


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


def axonometric(wide: float, high: float) -> tuple[Element, str]:
    """The three directions of the square at one scale, so that a metre is as long along each, and what may be said of it."""
    tall = 77.0
    way = np.array([1, 1, 1]) / sqrt(3)
    aim = np.array([2.0, 7.0, -6.0])
    view = camera(tuple(aim + way * 90), tuple(aim), orthographic=tall, near=1)
    flat, seen = photographed(view, wide, high, modelled(), background=CELL), Seen(view, wide, high)
    metres = [np.linalg.norm(np.subtract(*seen([(0, 0, 0), step]))) for step in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    # The same from a long way off through a long lens, and how far apart the two put the farthest point of the square.
    away = tall / 2 / tan(radians(6) / 2)
    far = Seen(camera(tuple(aim + way * away), tuple(aim), fov="6deg"), wide, high)
    points = np.concatenate([forms()[name].points for name in ("ochre", "rose", "salmon", "brick", "roof", "wild")])
    apart = np.linalg.norm(far(points) - seen(points), axis=1).max()
    # Along the slab's two near edges, and up from its corner at the left.
    near, left = np.array([28.0, -1.4, 20.0]), np.array([-24.0, 0, 20.0])
    ends = [(near - (10, 0, 0), near), (left, left + (0, 10, 0)), (near, near - (0, 0, 10))]
    bars = [tuple(map(tuple, seen(end))) for end in ends]
    over = plot(*(dimension("10 m", *bar, anchor=anchor, offset=8, color=RED, font_weight=700) for bar, anchor in zip(bars, ("bottom", "right", "bottom"))), origin=(0, 0), position="absolute", inset=0, font_size=11)
    return framed(flat, wide, high, over), (f"A metre comes out {metres[0]:.2f}, {metres[1]:.2f} and {metres[2]:.2f} units long, across, up and back. "
                                            f"Through fov=\"6deg\" from {away:.0f} m the same picture is nowhere more than {apart:.0f} units off this one.")
