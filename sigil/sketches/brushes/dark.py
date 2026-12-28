"""On a dark ground a covering ink hides and a light one adds: wet ribbons that light up where they cross, and what each way to blend makes."""

from dataclasses import replace
from math import sin

import numpy as np

from sigil import Gradient, Graphics, Path, arrange, brush, kit, shapes
from sigil.brush import Brush, Drive
from sigil.color import with_alpha
from sigil.compositor import solid, stack
from sigil.elements import Element, box, canvas, image, text
from sigil.fills import stripes

from brushes import paper
from brushes.forms import Line, Still, pear, table_at
from brushes.paper import NIGHT, Sheet
from brushes.pears import stalk
from brushes.tools import CHALK, STICK, drawn, lighter

BROAD, TALL = 899, 440
RIBBONS = 7
PIGMENTS = "#14d1e0", "#8f2ef0", "#ff5c29", "#f5b824"
SIZES = 46, 56, 66
ENDS = 3, 5, 0, 6, 1, 4, 2                       # at which level each comes out that went in at its own, so that all of them cross
PRESSURE = (0.015, 0.12, 0.31, 0.53, 0.81, 1, 0.82, 0.54, 0.31, 0.12, 0.02)

BODY = Brush(spacing=0.105, pressure=PRESSURE, size_by=Drive("pressure", (0.08, 1)))      # each disc by its own width from the next, however thin the ribbon runs
HAIRS = Brush(tip=Path.rect(-0.5, -0.5, 1, 1), dab=0.3, roundness=0.25, bristles=10, spacing=0.5, density=0.95,
              streak=0.6, flow=0.07, pressure=PRESSURE, size_by=Drive("pressure"),
              roundness_by=Drive("bristle", (0.6, 1.2)), flow_by=Drive("bristle", (0.5, 1.1)), blend_mode="screen")
BLOOM = Brush(size=58, dab=0.12, spacing="2px", count=26, scatter=1, scatter_over="area", flow=0.1,
              pressure=(0.5, 1, 0.38), density_by=Drive("pressure", (1, 0.38), over=(0.38, 1)),
              dab_by=(Drive("pressure"), Drive("random", (0.72, 1.18))), flow_by=Drive("random", (0.45, 1)),
              blend_mode="plus-lighter")


def disc_of(pigment: str):
    """One thin coat of a pigment: a disc a unit across whose rim fades a little."""
    disc = Graphics(1, 1)
    disc.no_stroke()
    disc.fill(Gradient.radial(0, 0, 0.5, [(with_alpha(pigment, 0.12), 0.88), (with_alpha(pigment, 0), 1)]))
    disc.path(Path.circle(0, 0, 0.5))
    return disc


def ruled(color: str, width: float, pitch: float) -> list:
    """Lines across and lines down, one every ``pitch`` units."""
    return [stripes((color, width), ("transparent", pitch - width), angle=angle) for angle in ("180deg", "90deg")]


PAPER = stack(solid("#050912"), *ruled("rgb(46 117 148 / 30%)", 1.15, 34), *ruled("rgb(179 209 224 / 20%)", 2, 136))


def ribbon(number: int, seconds: float) -> Path:
    """The line of one at a time: a slow wave from its own level at the left to that of another at the right."""
    start, end = ((0.08 + 0.84 * level / (RIBBONS - 1)) * TALL for level in (number, ENDS[number]))
    return shapes.curve([(BROAD * (point / 5 * 1.16 - 0.08),
                          start + (end - start) * (3 - 2 * point / 5) * (point / 5) ** 2 + 0.10 * TALL * sin(point * 1.7 + number * 0.8 + seconds * (0.34 + number * 0.018)))
                         for point in range(6)], tension=0.26)


def liquid(time) -> Element:
    coats = [disc_of(pigment) for pigment in PIGMENTS]
    middle = BROAD / 2, TALL / 2

    def draw(pen: Graphics):
        seconds = time()
        pen.image(PAPER, 0, 0, BROAD, TALL)
        pen.no_fill()
        pen.stroke("rgb(218 235 242 / 30%)")
        pen.stroke_width(1.5)
        pen.stroke_linejoin("round")
        for ring in range(8):
            pen.path(Path.circle(*middle, 30 + ring * 24))
        pen.path(shapes.star(6, radius=196, inner_radius=0.35, start=seconds * 0.08, x=middle[0], y=middle[1]))
        pen.no_stroke()
        for number in range(RIBBONS):
            line, size = ribbon(number, seconds), SIZES[number % 3]
            discs = brush.dabs(line, replace(BODY, size=size))
            # Every nineteenth disc at a time: these stand clear of one another and are blended together, where discs that
            # overlap are blended one by one. In a screen the order makes no difference.
            for first in range(19):
                each = slice(first, None, 19)
                pen.instances(coats[number % 4], discs.position[each], scale=discs.scale[each], blend_mode="screen")
            brush.paint(pen, line, HAIRS, color=PIGMENTS[number % 4], size=size, seed=number)
        spokes = arrange.ring(*middle, (270, 146), 16, start=seconds * 0.12, offset_rotate="auto -90deg")
        brush.paint(pen, Path.lines([(*spoke[:2], *spoke.transform.apply(8, 0)) for spoke in spokes]), BLOOM, color="#ffad3d")
    return kit.figure(kit.well(draw, padding=0, height=TALL), label="Seven wet ribbons", code='pen.instances(coat, discs.position, blend_mode="screen")',
                      caption="Thin discs of one light, screened over one another. Ten of them lie at every place of a ribbon, thick or thin, so it is as bright all along, and only a crossing is brighter. The gold is sprayed on, and only adds.")


# One crossing, asked. The same two strokes with the blend given to the stroke, and given to each dab of it.

SIDE, LOW = 200, 132
TWO = [("#d8452c", Path.line(28, 38, 172, 94)), ("#1f7fa6", Path.line(28, 94, 172, 38))]
# workaround: a stroke meets the ground once and whole, so what blends dab by dab is laid at the places that ``dabs`` gives.
COATED = Brush(size=40, spacing="5px", tip=Path.circle(0, 0, 0.5), flow=0.22)


def crossed(blend: str, by_dab: bool) -> tuple:
    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(NIGHT)
        pen.rect(0, 0, SIDE, LOW)
        for ink, line in TWO:
            if by_dab:
                dabs = brush.dabs(line, COATED)
                pen.fill(with_alpha(ink, COATED.flow))
                for place, scale in zip(dabs.position, dabs.scale):
                    pen.instances(COATED.tip, [place], scale=[scale], blend_mode=blend)
            else:
                brush.paint(pen, line, replace(COATED, blend_mode=blend), color=ink)
    found = paper.baked(draw, SIDE, LOW)
    pixels = np.frombuffer(found.rgba8(), np.uint8).reshape(found.height, found.width, 4)
    return found, pixels[2 * 66, 2 * 100, :3], pixels[2 * 43, 2 * 42, :3], pixels[2 * 89, 2 * 42, :3]


def asked() -> Element:
    figures = []
    for by_dab in (False, True):
        for blend in ("normal", "screen", "plus-lighter"):
            found, both, first, second = crossed(blend, by_dab)

            def swatches(pen: Graphics, colors=(first, second, both)):
                pen.no_stroke()
                for number, color in enumerate(colors):
                    pen.fill("#%02x%02x%02x" % tuple(color))
                    pen.rect(number * pen.width / 3, 0, pen.width / 3 + 0.5, pen.height)
            alone, crossing = max(paper.luminance(np.array([first, second]) / 255)), float(paper.luminance(both / 255))
            burnt = [name for name, color in (("one", first), ("the other", second), ("the crossing", both)) if color.max() == 255]
            said = f"{alone:.2f} of white alone, {crossing:.2f} where they cross: {crossing / alone:.1f} times."
            if (both == 255).all():
                said += " Burnt out: nothing is left to add."
            elif burnt:
                said += f" A light is full in {burnt[0]}."
            figures.append(kit.figure(image(found, width="100%"), canvas(swatches, width="100%", height=12), label=f"{blend}, by the {'dab' if by_dab else 'stroke'}",
                                      code=f"rgb({both[0]}, {both[1]}, {both[2]})", caption=said))
    return box(kit.comparison(figures, columns=6, gap=14),
               text("The bands are the one, the other and both. How bright is the luminance an eye would have of it, where white is 1.", classes="caption"), gap=8)


ALONE = Still({"pear": pear(0, 0)}, table_at((-0.85, 0.95), (-1.35, 1.6)), 190, (178, 366), window=(-0.72, 0.02, 0.84))


def by_lights_alone() -> tuple[Sheet, float]:
    """A pear on black paper that is made of nothing but its lights, and how much of it is left to the paper."""
    wide, high = 437, 440
    sheet, chalk = Sheet(wide, high, NIGHT), replace(STICK, size=17)

    def farther(line: Line) -> Line:
        """A line of the table, less lit the farther it is from the window, which is at the left."""
        return Line(line.at, line.light * np.exp(-np.clip(line.at[:, 0] / wide, 0, None) * 1.1))
    # The table is as light as the window makes it, and what the pear keeps from it stays paper.
    sheet.passage("dry", CHALK, 0.8).lay(lambda pen: drawn(pen, [farther(line) for line in ALONE.lengths("table", 46)], replace(chalk, size=12), lambda light: lighter(light, 0.12, 0.72)))
    sheet.passage("dry", CHALK).lay(lambda pen: drawn(pen, ALONE.rounds("pear", 58), chalk, lambda light: lighter(light, 0.24, 0.95)))
    sheet.lay(lambda pen: brush.paint(pen, stalk(ALONE).path(), STICK, color="white", size=5, pressure=(0.8, 0.5)))
    inside = paper.inside(ALONE.outline("pear"), wide, high) > 0.5
    return sheet, float((sheet.changed()[inside] < 0.12).mean())


def lights() -> Element:
    sheet, bare = by_lights_alone()
    return kit.figure(image(sheet.image(), width="100%", height=440), label="By its lights alone", code='sheet.passage("dry", CHALK)',
                      caption=f"White chalk on black paper, and no line round anything. {bare:.0%} of the pear is bare paper, and so is the shadow that it cuts out of the lit table.")


def part(time) -> Element:
    return box(kit.columns(liquid(time), lights(), spans=(8, 4)), asked(), gap=22)
