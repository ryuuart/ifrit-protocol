"""The kites that hands are given: a form, a dye and a crest, so that no two in the sky are alike.

A mark is a number, given in the order hands arrive, and its kite follows from
it. The first 36 are every form in every dye, taken along the diagonals so that
two who arrive together differ in both. After those the crests go on by one,
and the same forms and dyes come round again under another.

A form is drawn in a box one unit high about its own middle: the outline of
its paper, the bamboo behind it, where its tails are tied and where its bridle is.
"""

from collections.abc import Callable
from functools import lru_cache
from math import cos, hypot, sin
from typing import NamedTuple

from sigil import Gradient, Graphics, Path, paths
from sigil.color import mix, rgba, with_alpha

CREAM, SOOT = "#f4ead4", "#1d1b22"
DYES = {"shell": "#efe6d2", "gamboge": "#e8ae34", "verdigris": "#3f9a78", "madder": "#b8442f", "indigo": "#2f5aa0", "soot": "#2a2630"}


class Form(NamedTuple):
    """One way to build a kite."""

    paper: Path
    bamboo: Path
    bridle: tuple[tuple[float, float], ...]
    tails: tuple[tuple[float, float], ...] = ()
    fringe: tuple[tuple[float, float], ...] = ()


class Mark(NamedTuple):
    """What a hand is known by."""

    number: int
    form: str
    dye: str
    crest: str


def hollowed(corners: list[tuple[float, float]], hollow: float) -> Path:
    """Straight sides, each drawn a little inward, as an edge of thread draws paper that the wind fills."""
    path, middle = Path(), [sum(each) / len(corners) for each in zip(*corners)]
    path.move_to(*corners[0])
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        path.quadratic_curve_to(*((a + b) / 2 + hollow * (m - (a + b) / 2) for a, b, m in zip((x0, y0), (x1, y1), middle)), x1, y1)
    path.close()
    return path


def sticks(*runs: tuple[float, ...]) -> Path:
    """Bamboo: a run of four numbers is a straight stick, and a fifth is how far its middle is bowed upward."""
    path = Path()
    for x0, y0, x1, y1, *bow in runs:
        path.move_to(x0, y0)
        path.quadratic_curve_to((x0 + x1) / 2, (y0 + y1) / 2 - 2 * (bow[0] if bow else 0), x1, y1)
    return path


FORMS = {
    # Six corners, one spine and two bowed spars, four parts wide to five high.
    "rokkaku": Form(hollowed([(0, -0.5), (0.4, -0.25), (0.4, 0.25), (0, 0.5), (-0.4, 0.25), (-0.4, -0.25)], 0.1),
                    sticks((0, -0.5, 0, 0.5), (-0.4, -0.25, 0.4, -0.25, 0.03), (-0.4, 0.25, 0.4, 0.25, 0.03)),
                    ((0, -0.25), (0, 0.25))),
    # An upright sheet on a lattice, two of its sticks from corner to corner.
    "edo": Form(hollowed([(-0.34, -0.5), (0.34, -0.5), (0.34, 0.5), (-0.34, 0.5)], 0.04),
                sticks((0, -0.5, 0, 0.5), (-0.34, -0.5, 0.34, 0.5), (0.34, -0.5, -0.34, 0.5),
                       *((-0.34, y, 0.34, y, 0.012) for y in (-0.48, -0.16, 0.16))),
                ((-0.24, -0.4), (0.24, -0.4), (0, 0.16))),
    # A square on its corner with one long bowed spar, and a fringe at either end of it.
    "hata": Form(hollowed([(0, -0.5), (0.56, -0.06), (0, 0.5), (-0.56, -0.06)], 0.05),
                 sticks((0, -0.5, 0, 0.5), (-0.56, -0.06, 0.56, -0.06, 0.09)),
                 ((0, -0.2), (0, 0.4)), fringe=((-0.56, -0.06), (0.56, -0.06))),
    # A coat laid flat, held out by a stick through both sleeves.
    "sode": Form(hollowed([(-0.52, -0.46), (0.52, -0.46), (0.52, -0.02), (0.25, -0.02), (0.3, 0.5), (-0.3, 0.5), (-0.25, -0.02), (-0.52, -0.02)], 0.03),
                 sticks((0, -0.46, 0, 0.5), (-0.52, -0.36, 0.52, -0.36, 0.02), (-0.52, -0.08, 0.52, -0.08, 0.01), (-0.28, 0.36, 0.28, 0.36, 0.01)),
                 ((-0.2, -0.36), (0.2, -0.36), (0, 0.3))),
    # Two swept edges, a spreader between them and a keel that the line is tied to.
    "delta": Form(hollowed([(0, -0.46), (0.74, 0.34), (0.3, 0.28), (0, 0.42), (-0.3, 0.28), (-0.74, 0.34)], 0.05),
                  sticks((0, -0.46, 0, 0.42), (0, -0.46, 0.74, 0.34), (0, -0.46, -0.74, 0.34), (-0.36, -0.06, 0.36, -0.06)),
                  ((0, -0.1),), tails=((0, 0.42),)),
    # A hoop on a cross of sticks, steadied by ropes.
    "round": Form(Path.circle(0, 0, 0.46),
                  sticks((0, -0.46, 0, 0.46), (-0.46, 0, 0.46, 0, 0.03), (-0.37, -0.27, 0.37, -0.27, 0.02), (-0.37, 0.27, 0.37, 0.27, 0.02)),
                  ((-0.3, -0.27), (0.3, -0.27), (0, 0.27)), tails=((-0.26, 0.36), (0.26, 0.36))),
}
# The wall's own, which is nobody's: the kite that every child draws, with no crest and one long tail.
HOUSE = "house"
BUILT = {**FORMS, HOUSE: Form(hollowed([(0, -0.5), (0.4, -0.14), (0, 0.5), (-0.4, -0.14)], 0.04),
                              sticks((0, -0.5, 0, 0.5), (-0.4, -0.14, 0.4, -0.14, 0.03)),
                              ((0, -0.14), (0, 0.3)), tails=((0, 0.5),))}
CRESTS = {
    "disc": Path.circle(0, -0.03, 0.2),
    "bar": Path.rect(-1, -0.12, 2, 0.24),
    "chevron": Path.polygon([(0, -0.24), (1, 0.36), (1, 0.66), (0, 0.06), (-1, 0.66), (-1, 0.36)]),
    "lines": Path.polygons([[(-1, y), (1, y), (1, y + 0.09), (-1, y + 0.09)] for y in (-0.225, -0.045, 0.135)]),
}
BOTH = len(FORMS) * len(DYES)
HALVES = Path.rect(-1, -1, 1, 2), Path.rect(0, -1, 1, 2)
SAILS = {name: tuple(paths.intersect(form.paper, half) for half in HALVES) for name, form in BUILT.items()}
CUT = {(name, crest): paths.intersect(form.paper, shape) for name, form in FORMS.items() for crest, shape in CRESTS.items()}


# How a number becomes a kite: any function of a number, counted from 0.

def form_and_dye(place: int) -> tuple[int, int, int]:
    """Both differ from those of whoever came before."""
    lap = place // len(FORMS)
    return place % len(FORMS), (place + lap) % len(DYES), (lap + place // BOTH) % len(CRESTS)


def dyes_alone(place: int) -> tuple[int, int, int]:
    """One form for everybody, told apart by dye."""
    return 0, place % len(DYES), 0


def given(number: int, marks: Callable[[int], tuple[int, int, int]] = form_and_dye) -> Mark:
    form, dye, crest = marks(number - 1)
    return Mark(number, [*FORMS][form], [*DYES][dye], [*CRESTS][crest])


# How one is drawn.

def with_no_green(color: object) -> tuple[float, float, float]:
    """A colour as an eye has it that has no green cones (deuteranopia), reckoned in linear light by the matrix of Machado, Oliveira and Fernandes."""
    linear = [each / 12.92 if each <= 0.04045 else ((each + 0.055) / 1.055) ** 2.4 for each in rgba(color)[:3]]
    seen = [sum(share * each for share, each in zip(row, linear)) for row in (
        (0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881))]
    return tuple(min(1, 12.92 * each if each <= 0.0031308 else 1.055 * each ** (1 / 2.4) - 0.055) for each in seen)


def light_of(color: object) -> float:
    red, green, blue = rgba(color)[:3]
    return 0.3 * red + 0.59 * green + 0.11 * blue


def ink(dye: object) -> str:
    """What a crest is printed in, so that it stands out from its paper."""
    return CREAM if light_of(dye) < 0.62 else SOOT


@lru_cache(4096)
def paints(dye: object, glow: object) -> tuple[Gradient, Gradient]:
    """The paper, darker above and lit through from below, and the edge, whose foot catches the light."""
    return (Gradient.linear(0, -0.5, 0, 0.5, [(mix(dye, SOOT, 0.16), 0), (dye, 0.45), (mix(dye, glow, 0.3), 1)]),
            Gradient.linear(0, -0.5, 0, 0.5, [(with_alpha(SOOT, 0.5), 0), (with_alpha(SOOT, 0.35), 0.4), (mix(CREAM, glow, 0.3), 1)]))


@lru_cache(512)
def turned(side: int, lean: float) -> Gradient:
    """What falls on one half as it turns: the spine stands nearest, so each half falls away from it, and the far one goes dark."""
    far = min(1, max(0, 0.16 - 0.55 * side * lean))
    return Gradient.linear(0, 0, 0.55 * side, 0, [(with_alpha(SOOT, 0.45 * far), 0), (with_alpha(SOOT, 0.1 + 0.5 * far), 1)])


def kite(pen: Graphics, mark: Mark, height: float, lean: float = 0, *, glow: object = "#f0a08a", dye: object = None) -> None:
    """A kite about the pen's origin, lit through its paper by ``glow`` from below. ``lean`` turns it, and turns it from us."""
    form, dye = BUILT[mark.form], dye or DYES[mark.dye]
    left, right = SAILS[mark.form]
    paper, edge = paints(dye, glow)
    with pen.state():
        pen.rotate(0.62 * lean)
        pen.scale(height * cos(0.95 * lean), height)
        pen.no_stroke()
        pen.fill(paper)
        pen.path(form.paper)
        if mark.crest:
            pen.fill(ink(dye))
            pen.path(CUT[mark.form, mark.crest])
        for sail, side in ((left, -1), (right, 1)):
            pen.fill(turned(side, round(lean, 2)))
            pen.path(sail)
        pen.no_fill()
        pen.stroke(with_alpha(SOOT, 0.42))
        pen.stroke_width(1.5 / height)
        pen.path(form.bamboo)
        pen.stroke(edge)
        pen.stroke_width(1.6 / height)
        pen.path(form.paper)
        if form.fringe:
            pen.stroke(mix(dye, CREAM, 0.6))
            pen.stroke_width(1.4 / height)
            for x, y in form.fringe:
                for drop in (-0.03, 0, 0.03):
                    pen.line(x + drop, y, x + drop * 1.6 + 0.02 * (x > 0) - 0.01, y + 0.16)


def tied(form: str, x: float, y: float, height: float, lean: float, at: tuple[float, float]) -> tuple[float, float]:
    """Where a place on a kite is on the wall."""
    across, down, turn = at[0] * height * cos(0.95 * lean), at[1] * height, 0.62 * lean
    return x + across * cos(turn) - down * sin(turn), y + across * sin(turn) + down * cos(turn)


def tails(pen: Graphics, mark: Mark, x: float, y: float, height: float, lean: float, wake: tuple[float, float], wind: float, time: float) -> None:
    """Ropes that hang from where they are tied, lean with the wind and trail behind where the kite has been."""
    for side, at in enumerate(BUILT[mark.form].tails):
        x0, y0 = tied(mark.form, x, y, height, lean, at)
        points = [(x0, y0)]
        for knot in range(1, 9):
            along = knot / 8
            sway = 5 * along * sin(3.1 * time - 4.2 * along + side + mark.number)
            points.append((x0 - 0.34 * along * wake[0] + 0.24 * wind * along + sway,
                           y0 + 1.05 * height * along - 0.3 * along * wake[1] - 0.05 * wind * along * along))
        rope = Path()
        rope.move_to(x0, y0)
        for (ax, ay), (bx, by) in zip(points[1:], points[2:] + points[-1:]):
            rope.quadratic_curve_to(ax, ay, (ax + bx) / 2, (ay + by) / 2)
        pen.no_fill()
        pen.stroke_linecap("round")
        pen.stroke([(mix(DYES[mark.dye], CREAM, 0.35), 1.8), (with_alpha(SOOT, 0.35), 3.2)])
        pen.path(rope)
        for ax, ay in points[2::2]:         # bows of paper
            pen.line(ax - 4, ay - 2, ax + 4, ay + 2)


def line_to(pen: Graphics, mark: Mark, x: float, y: float, height: float, lean: float, foot: tuple[float, float], slack: float,
            wind: float, strength: float = 1) -> Path:
    """The bridle, and the string from it down to a hand. It is straight while it is pulled, and hangs downwind where it is not."""
    ends = [tied(mark.form, x, y, height, lean, at) for at in BUILT[mark.form].bridle]
    away = hypot(foot[0] - x, foot[1] - y) or 1
    knot = x + (foot[0] - x) / away * 0.5 * height, y + (foot[1] - y) / away * 0.5 * height
    belly = (0.1 + 0.9 * slack) * (0.16 * away + 0.35 * wind)
    string = Path()
    string.move_to(*knot)
    string.bezier_curve_to(knot[0] + 0.34 * (foot[0] - knot[0]) + 0.5 * belly, knot[1] + 0.34 * (foot[1] - knot[1]) + 0.5 * belly,
                           knot[0] + 0.72 * (foot[0] - knot[0]) + belly, knot[1] + 0.72 * (foot[1] - knot[1]) + 0.7 * belly * slack, *foot)
    pen.no_fill()
    pen.stroke_linecap("round")
    pen.stroke([(with_alpha(CREAM, 0.85 * strength), 1.1), (with_alpha(SOOT, 0.4 * strength), 2.8)])
    pen.path(string)
    pen.stroke([(with_alpha(CREAM, 0.7 * strength), 0.8), (with_alpha(SOOT, 0.3 * strength), 2)])
    for end in ends:
        pen.line(*end, *knot)
    return string
