"""Three courses of glazed eight-fold tiling, each built from one angle, on a plastered wall.

The tiling is Hankin's construction over octagons and squares. Two rays
leave the middle of every edge at the contact angle to it. Where the rays
of neighbouring edges first meet is an inner corner of the star, and the
strap laid along a ray runs on through its crossing with the next. The
courses keep their angles, 30, 45 and 60 degrees, and every few seconds the
wall is laid again: the tiles take other sizes, the first two courses trade
their glazes, and the last is turned.

EDIT THESE FIRST
  CONTACT — the angle of each course, in degrees.
  COBALT, TURQUOISE, OCHRE — a course's name, its star and its strap.
  HOLD — how many seconds the wall stands before it is laid again.
  courses() — the size of each course's tiles, laying by laying.
"""

from functools import partial
from math import cos, hypot, pi, radians, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, Path, fills, sketch
from sigil.elements import Shadow, Tree, box, paint, row, text

CONTACT = (30, 45, 60)
HOLD = 3.0
INK, FADED = "#2e211b", "#6b5c4d"
PLASTER, GRIT = "#e2d9c6", "#594d3d40"
WHITE, JOINT = "#f2efe7", "#1a1714"
COBALT = ("cobalt", "#1e4fa0", "#1e8e86")
TURQUOISE = ("turquoise", "#1e8e86", "#a5402b")
OCHRE = ("ochre", "#c98a2e", "#2e6e4a")
GLAZE = Gradient.linear(0, 0, 180, 260, [(0, "#ffffff33"), (0.42, "#ffffff0d"), (0.58, "#00000008"), (1, "#0000001a")])


def meeting(sides: int, apothem: float, first: float, contact: float, edge: int, on: float):
    """Where the ray of an edge meets that of the edge ``2 * on`` further round; 0 is the edge's own middle."""
    turn = tau / sides
    radius, angle = apothem * cos(contact) / cos(contact - on * turn), first + (edge + on) * turn
    return radius * cos(angle), radius * sin(angle)


def straps(sides: int, at, crossing: bool) -> list[Path]:
    """A strap from each edge: on through the crossing to the next edge but one, or to the next at the first meeting."""
    onward = [(0, 1), (1, 0.5), (2, 0)] if crossing else [(1, 0)]
    return [Path.polygon([at(edge + step, on) for step, on in [(0, 0), (0, 0.5), *onward]], closed=False)
            for edge in range(sides)]


def ribbon(pen, width: float, color: str, lay):
    """What ``lay`` draws, as a dark joint and the strap over it."""
    pen.no_fill()
    for shade, across in ((JOINT, 1.5 * width), (color, width)):
        pen.stroke(shade)
        pen.stroke_weight(across)
        lay()


def girih(edge: float, contact: float, turn: float, star: str, strap: str):
    """A paint step: the tiling over an element's box, from its corner, turned about it."""
    side, width = edge * (1 + sqrt(2)), 0.12 * edge
    octagon = partial(meeting, 8, side / 2, 0.0, contact)
    square = partial(meeting, 4, edge / 2, pi / 4, contact)

    def step(pen, placed):
        _, _, across, down = placed.bounds
        count = int(hypot(across, down) / side) + 2
        corners = np.mgrid[-count:count, -count:count].reshape(2, -1).T[:, ::-1] * side
        middles = corners + side / 2
        with pen.layer(clip=placed.outline):
            pen.no_stroke()
            pen.fill(WHITE)
            pen.rect(0, 0, across, down)
            pen.rotate(turn)
            pen.fill(star)
            pen.instances(Path.polygon([octagon(k, on) for k in range(8) for on in (0, 0.5)]), middles)
            if contact == pi / 4:
                # Rays that meet in line are whole squares, two in the octagon and one in the square between.
                whole = [(Path.polygon([octagon(k, 0) for k in range(first, 8, 2)]), middles) for first in (0, 1)]
                for shape, places in [*whole, (Path.polygon([square(k, 0) for k in range(4)]), corners)]:
                    ribbon(pen, width, strap, partial(pen.instances, shape, places))
            else:
                for sides, at, places in ((8, octagon, middles), (4, square, corners)):
                    mark = Graphics(side, side)
                    for path in straps(sides, at, contact >= pi / sides):
                        ribbon(mark, width, strap, partial(mark.path, path))
                    pen.instances(mark, places)
    return step


def courses(laying: int):
    """Each course's tile size, glaze and turn in degrees."""
    first, second = (TURQUOISE, COBALT) if laying % 2 else (COBALT, TURQUOISE)
    return ((11 + 3 * (laying % 3), first, 0), (30 + 6 * ((laying + 1) % 2), second, 0),
            (20 + 3 * (laying % 4), OCHRE, laying % 8 * 22.5))


def course(contact: int, edge: int, glaze: tuple[str, str, str], turn: float):
    name, star, strap = glaze
    return box(
        box(flex_grow=1, border_radius=3, stroke=INK, stroke_width=2.5, paint=[
            girih(edge, radians(contact), radians(turn), star, strap),
            paint.shadow(Shadow(0, 0, 2, color="#ffffff42", inset=True)), paint.fill(GLAZE)]),
        text(f"θ = {contact}° · {name} · a={edge}" + (" · rotated" if turn else ""), size=12, letter_spacing=0.3),
        flex_grow=1, gap=8)


def wall(laying: int):
    return [
        box(text("ZELLIJE", size=34, letter_spacing=3),
            text("Three glazed wall courses · contact angles of 30°, 45° and 60°", size=13, ink=FADED,
                 letter_spacing=0.2), gap=5),
        row([course(contact, *laid) for contact, laid in zip(CONTACT, courses(laying))], flex_grow=1, gap=22),
    ]


@sketch(size=(900, 640), capture_at=1.5)
class Zellige:
    def setup(self):
        grit = fills.dots(GRIT, spacing=96 / sqrt(60), radius=(0.4, 1.1), jitter=1)
        self.tree = Tree(*self.context.size, padding=(44, 50), gap=14, fill=[grit, PLASTER], ink=INK,
                         family="Helvetica, sans-serif")
        self.laying = None

    def draw(self):
        laying = int(self.context.clock.time / HOLD)
        if laying != self.laying:
            self.tree.render(wall(laying))
            self.laying = laying
        return self.tree
