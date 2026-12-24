"""Six wet ribbons of colour that drift over ruled paper, with rings and a star showing through and gold sprayed on top.

A ribbon is a line of discs that swell towards the middle, each disc
screened over those before it, so the colour lights up where many lie on
one another and again where two ribbons cross. Hairs of a wet brush run
along it. The gold is a can of paint pressed at fourteen places round an
ellipse. Chance is drawn from one seed in every frame, so only the lines move
and the grain of the paint goes with them.

EDIT THESE FIRST
  PIGMENTS — the colours the ribbons take by turns.
  PRESSURE — how hard the brush is pressed along a ribbon, which is how wide it is there.
  ribbon() — the line a ribbon follows at a time.
  BLOOM — the can of gold.
"""

from dataclasses import replace
from math import sin, tau

from sigil import Gradient, Graphics, Path, arrange, brush, shapes, sketch
from sigil.brush import Brush, Drive
from sigil.color import with_alpha
from sigil.compositor import solid, stack
from sigil.fills import stripes

WIDTH, HEIGHT = 720, 560
MIDDLE = (WIDTH / 2, HEIGHT / 2)

RIBBONS = 6
PIGMENTS = ["rgb(20 209 224)", "rgb(143 46 240)", "rgb(255 92 41)", "rgb(245 184 36)"]
SIZES = [68, 78, 87]
PRESSURE = (0.015, 0.12, 0.31, 0.53, 0.81, 1, 0.82, 0.54, 0.31, 0.12, 0.02)

BODY = Brush(spacing="6px", pressure=PRESSURE, size_by=Drive("pressure"))
HAIRS = Brush(tip=Path.rect(-0.5, -0.5, 1, 1), dab=0.3, roundness=0.25, bristles=10, spacing=0.5, density=0.95,
              streak=0.6, flow=0.07, pressure=PRESSURE, size_by=Drive("pressure"),
              roundness_by=Drive("bristle", (0.6, 1.2)), flow_by=Drive("bristle", (0.5, 1.1)), blend_mode="screen")
BLOOM = Brush(size=52, dab=0.12, spacing="2px", count=26, scatter=1, scatter_over="area", flow=0.1,
              pressure=(0.5, 1, 0.38), density_by=Drive("pressure", (1, 0.38), over=(0.38, 1)),
              dab_by=(Drive("pressure"), Drive("random", (0.72, 1.18))), flow_by=Drive("random", (0.45, 1)),
              blend_mode="plus-lighter")


def disc_of(pigment):
    """One thin coat of a pigment: a disc a unit across whose rim fades a little."""
    disc = Graphics(1, 1)
    disc.no_stroke()
    disc.fill(Gradient.radial(0, 0, 0.5, [(with_alpha(pigment, 0.19), 0.88), (with_alpha(pigment, 0), 1)]))
    disc.path(Path.circle(0, 0, 0.5))
    return disc


def ruled(color, width, pitch):
    """Lines across and lines down, one every `pitch` units."""
    return [stripes((color, width), ("transparent", pitch - width), angle=angle) for angle in ("180deg", "90deg")]


PAPER = stack(solid("rgb(5 9 18)"),
              *ruled("rgb(46 117 148 / 34%)", 1.15, 34), *ruled("rgb(179 209 224 / 22%)", 2.2, 136))


def ribbon(index, time):
    """The line of one ribbon: a long wave that starts and ends beyond the frame, each ribbon a little quicker."""
    level = HEIGHT * (index + 1) / (RIBBONS + 1)
    swing, bob = HEIGHT * 0.105, HEIGHT * 0.032
    return shapes.curve([(WIDTH * (point / 5 * 1.2 - 0.1),
                          level + swing * sin(point / 5 * tau * 1.35 + index * 0.8 + time * (0.34 + index * 0.018))
                          + bob * sin(time * 0.53 + point + index)) for point in range(6)], tension=0.26)


@sketch(size=(WIDTH, HEIGHT), capture_at=0.05, tags=("Drawing/Brushes", "Drawing/Generative"))
class LiquidLayers:
    def setup(self):
        self.coats = [disc_of(pigment) for pigment in PIGMENTS]

    def draw(self):
        canvas, time = self.context.canvas, self.context.clock.time
        canvas.image(PAPER, 0, 0, WIDTH, HEIGHT)

        canvas.no_fill()
        canvas.stroke("rgb(218 235 242 / 36%)")
        canvas.stroke_width(2)
        canvas.stroke_linejoin("round")
        for ring in range(7):
            canvas.path(Path.circle(*MIDDLE, 38 + ring * 30.5))
        canvas.path(shapes.star(6, radius=234, inner_radius=0.35, start=time * 0.08, x=MIDDLE[0], y=MIDDLE[1]))

        canvas.no_stroke()
        for index in range(RIBBONS):
            line, size = ribbon(index, time), SIZES[index % 3]
            discs = brush.dabs(line, replace(BODY, size=size))
            # Every fifteenth disc at a time: these stand clear of one another and are blended together,
            # where discs that overlap are blended one by one. In a screen the order makes no difference.
            for first in range(15):
                each = slice(first, None, 15)
                canvas.instances(self.coats[index % 4], discs.position[each], scale=discs.scale[each],
                                 blend_mode="screen")
            brush.paint(canvas, line, HAIRS, color=PIGMENTS[index % 4], size=size, seed=index)

        spokes = arrange.ring(*MIDDLE, (168, 130), 14, start=time * 0.12, offset_rotate="auto -90deg")
        brush.paint(canvas, Path.lines([(*spoke[:2], *spoke.transform.apply(8, 0)) for spoke in spokes]), BLOOM,
                    color="rgb(255 173 61)")
