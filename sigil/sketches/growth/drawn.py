"""Curves that a rule draws and no thing grows: two swings at once, a petal that goes round, and a circle that rolls."""

from fractions import Fraction
from math import cos, exp, radians, sin, sqrt, tau

import numpy as np

from sigil import Graphics, Path, kit, shapes, use_time
from sigil.elements import Element, box, text

from growth.angle import head
from growth.drawing import FAINT, INK, PHI, RED, broken, filled, line, pictured, stroked

SWINGS = (1, 2, 3, 4, 5)                        # how often it swings, across and down
PHASES = (0, 20, 45, 70, 90)                   # by how many degrees the swing across is ahead
DAMPINGS = (0.0, 0.02, 0.06)
PETALS = (2, 3, 4, 5, 6, 7, 5 / 3)
FIXED, ROLLING = 5.0, 3.0
PENS = {"inside its rim": 1.5, "on its rim": 3.0, "beyond its rim": 5.0}


def laid(pen: Graphics, curve: Path, inset: float = 9, color=INK, width: float = 1.3) -> float:
    """Draw a curve of the unit frame as large as the well lets it be and never stretched. Its radius there is the answer."""
    radius = min(pen.width, pen.height) / 2 - inset
    pen.translate(pen.width / 2, pen.height / 2)
    stroked(pen, color, width)
    pen.path(curve.transformed(lambda x, y: (radius * x, radius * y)))
    return radius


def crossing(time) -> Element:
    """Every count of swings across by every count down, the phase turned by the clock."""
    size = 53
    cells = [text("", classes="tiny"), *(text(f"{across} across", classes="tiny") for across in SWINGS)]
    for down in SWINGS:
        cells.append(text(f"{down} down", classes="tiny", align_self="center"))
        for across in SWINGS:
            def draw(pen: Graphics, across=across, down=down) -> None:
                laid(pen, shapes.lissajous(across, down, phase=0.36 * time()), 6, RED if (across, down) == (3, 2) else INK, 1.1)
            cells.append(pictured(draw, size))
    return kit.figure(box(*cells, display="grid", grid_template_columns=f"44px repeat({len(SWINGS)}, 1fr)", gap=5), label="Two swings at once", code="shapes.lissajous(across, down, phase=…)",
                      caption="x = sin(a·t + δ) and y = sin(b·t). The ratio of the two is the family, and the clock turns δ, which is the member. Along the diagonal all are one, since 2 to 2 is 1 to 1.")


def phases() -> Element:
    def shown(curve: Path, said: str, color=INK) -> Element:
        # The circle that a curve is written about is what the box is fitted to, so a slim one stays slim.
        return box(kit.well(box(border_shape=shapes.inscribed(curve), stroke=color, stroke_width=1.3, flex_grow=1), height=84, padding=8, place="stretch"), text(said, classes="tiny"), gap=4)
    figures = [shown(shapes.lissajous(3, 2, phase=radians(phase)), f"3 to 2, {phase}°", RED if phase == 90 else INK) for phase in PHASES]
    figures += [shown(shapes.lissajous(5, 4, phase=radians(45)), "5 to 4, 45°")]
    return kit.figure(box(*figures, display="grid", grid_template_columns="repeat(3, 1fr)", gap=8), label="One ratio, five phases", code="border_shape=shapes.inscribed(curve)",
                      caption="At 45° the pen comes to rest at an end and goes back the way it came. The sixth is of another ratio at the same 45°. Each is of one unit frame, −1 to 1 each way, and a well may change its size but not its shape.")


def pendulums(time) -> Element:
    """Two pendulums over a table that turns, by how fast they die away."""
    turns = 14

    def shown(damping: float) -> Element:
        curve = shapes.harmonograph(3, 2, phase=radians(90), damping=damping, precession=0.012, turns=turns)
        length = curve.length()

        def draw(pen: Graphics) -> None:
            radius = laid(pen, curve, 29, INK, 0.7)
            x, y = curve.point_at_length((time() / 40 % 1) * length)[:2]
            filled(pen, RED)
            pen.circle(radius * x, radius * y, 3.4)
        return box(pictured(draw, 150), text(f"damping {damping:g}", classes="tiny"), gap=4)
    swings = np.linspace(0, turns, 80)
    return kit.figure(kit.comparison(*(shown(damping) for damping in DAMPINGS), gap=8),
                      kit.chart({f"{damping:g}": [(turn, exp(-damping * tau * turn)) for turn in swings] for damping in DAMPINGS}, marked="0.02", x=(0, turns), y=(0, 1), y_ticks=(0, 0.5, 1),
                                x_ticks={0: "0", 7: "7 turns", 14: "14"}, height=84),
                      label="And they die away", code="shapes.harmonograph(3, 2, damping=…, precession=0.012)",
                      caption="A real pendulum loses the same part of its swing in every turn. The chart is how much is left. The table turns a little below them, so no line falls on the last.")


def roses() -> Element:
    """The reach is the cosine of so many times the angle, the first half turn black and the second red."""
    def shown(frequency: float) -> Element:
        ratio = Fraction(frequency).limit_denominator(9)
        # A rose of a fraction goes round more than once before it closes.
        turns = 1 if ratio.denominator == 1 else ratio.denominator / 2
        angle = np.linspace(0, tau * turns, 1600)
        reach = np.cos(frequency * angle)
        points = np.stack([reach * np.sin(angle), -reach * np.cos(angle)], axis=1)
        # The reach is 1 either way at every so many half turns, and one below zero is a petal on the other side.
        petals = len({(each / ratio + each % 2) % 2 for each in range(4 * ratio.numerator)})

        def draw(pen: Graphics) -> None:
            radius = min(pen.width, pen.height) / 2 - 10
            half = len(points) // 2
            at = points * radius + (pen.width / 2, pen.height / 2)
            stroked(pen, INK, 3.2 if frequency % 2 == 1 else 1.4)
            line(pen, at if turns > 1 else at[:half + 1])
            if turns == 1:
                stroked(pen, RED, 1.2)
                line(pen, at[half:])
        name = "5 / 3" if turns > 1 else f"{frequency:g}"
        return box(pictured(draw, 150), text(f"k = {name}", classes="label"), text(f"{petals} petals" + (", in a turn and a half" if turns > 1 else ", twice over" if frequency % 2 else ""), classes="tiny"), gap=4)
    return kit.figure(kit.comparison(*(shown(frequency) for frequency in PETALS), gap=12), label="An even rose has twice its number", code="r = cos(k · angle), shapes.rose(k)",
                      caption="Black is the first half turn, red the second. Where k is odd the second half lies on the first, so 5 makes five. Where it is even it falls between, so 4 makes eight.")


def rolled(time) -> Element:
    """A circle rolls on another, outside it and inside it, with the pen at three places on its arm."""
    cells = [text("", classes="tiny"), *(text(f"The pen {name}", classes="label") for name in PENS)]
    for inside in (False, True):
        way = -1 if inside else 1
        cells.append(text("inside" if inside else "outside", classes="label", align_self="center"))
        for reach in PENS.values():
            curve = shapes.trochoid(FIXED, ROLLING, reach, inside=inside)

            def draw(pen: Graphics, curve=curve, reach=reach, way=way) -> None:
                middle = FIXED + way * ROLLING
                # The curve comes as large as its pen's furthest reach, whatever that is. The circles are laid to the same measure by hand.
                unit = (min(pen.width, pen.height) / 2 - 9) / max(FIXED, middle + reach)
                laid(pen, curve, min(pen.width, pen.height) / 2 - unit * (middle + reach), INK, 1.4)
                turned = 0.62 * time()
                centre = np.array([sin(turned), -cos(turned)]) * middle * unit
                spun = way * middle / ROLLING * turned
                at = centre - way * reach * unit * np.array([sin(spun), -cos(spun)])
                stroked(pen, FAINT, 1)
                pen.circle(0, 0, FIXED * unit)
                stroked(pen, RED, 1)
                pen.circle(*centre, ROLLING * unit)
                pen.line(*centre, *at)
                filled(pen, RED)
                pen.circle(*at, 3)
            cells.append(pictured(draw, 208))
    return kit.figure(box(*cells, display="grid", grid_template_columns="46px repeat(3, 1fr)", gap=8), label="A circle rolls on a circle", code="shapes.trochoid(5, 3, pen, inside=…)",
                      caption="Five round and three across make five points, whether it rolls outside or inside. On the rim the pen comes to a stop at each of them. Within it or beyond it never does, and every turn is round.")


def two_orbits(time) -> Element:
    """One orbit carried on another."""
    turned = np.linspace(0, tau, 720)
    large, small, times = 0.62, 0.34, 7
    points = np.stack([large * np.cos(turned) + small * np.cos(times * turned), large * np.sin(turned) + small * np.sin(times * turned)], axis=1)

    def draw(pen: Graphics) -> None:
        radius = min(pen.width, pen.height) / 2 - 8
        pen.translate(pen.width / 2, pen.height / 2)
        now = 0.3 * time()
        stroked(pen, FAINT, 1)
        pen.circle(0, 0, large * radius)
        stroked(pen, INK, 1.4)
        line(pen, points * radius)
        centre = large * radius * np.array([cos(now), sin(now)])
        at = centre + small * radius * np.array([cos(times * now), sin(times * now)])
        stroked(pen, RED, 1)
        pen.circle(*centre, small * radius)
        pen.line(*centre, *at)
        filled(pen, RED)
        pen.circle(*at, 3)
    return kit.figure(pictured(draw, 172), label="An orbit on an orbit", code="0.62 at 1, 0.34 at 7", caption="It goes round seven times while it is carried round once, and shows six loops: the seventh is the carrying.")


def never_closed() -> Element:
    """A rose of a number that is no fraction, beside the seeds that the same number places."""
    def rose(pen: Graphics) -> None:
        angle = np.linspace(0, tau * 34, 9000)
        reach = np.cos(PHI * angle)
        radius = min(pen.width, pen.height) / 2 - 8
        stroked(pen, INK, 0.5)
        line(pen, np.stack([pen.width / 2 + radius * reach * np.sin(angle), pen.height / 2 - radius * reach * np.cos(angle)], axis=1))

    def seeds(pen: Graphics) -> None:
        count = 500
        radius = min(pen.width, pen.height) / 2 - 10
        filled(pen, INK)
        pen.instances(shapes.circle(), head(count) / sqrt(count) * radius + (pen.width / 2, pen.height / 2), scale=0.6 * radius / sqrt(count))
    return broken(kit.comparison(pictured(rose, 172), pictured(seeds, 172), gap=8), label="It never closes", code="k = 1.618…",
                  caption="No count of turns brings it home, and it goes on until the disc is full. That is a fault in a drawn curve, and it is the whole merit of a seed head.")


def section() -> list[Element]:
    time = use_time()
    return [kit.columns(crossing(time), phases(), pendulums(time), spans=(4, 3, 5)), roses(),
            kit.columns(rolled(time), box(two_orbits(time), never_closed(), gap=18), spans=(8, 4))]
