"""Three makers, each using what the one before it made, and a compositor over all of them.

The pen draws a dial. A lit scene wears that drawing as the face of a
slab and is rendered to a flat image. A page lays that image out in a
figure beside its captions. The compositor then stacks the page over a
backdrop the pen drew, and knows nothing about how any of it was made:
each maker hands over a picture and takes the pictures it uses the same
way.

EDIT THESE FIRST
  dial() — what the pen draws; the scene wears it and the backdrop repeats it.
  staged() — the slab, its lights and how it turns.
  sheet() — the page the scene's image is laid out in.
  compose() — how the layers are stacked.
"""

from math import cos, pi, radians, sin, tau

from sigil import Pen, kit, sketch
from sigil.compose import Element, column, div, image, row, text
from sigil.compositor import layer, solid, source, stack
from sigil.world import box, camera, group, render, scene, sheet as face, sun, texture

WIDTH, HEIGHT = 1100, 660
FACE = 512
VIEW = (500, 400)
GROUND, ENAMEL, INK, BRASS, SIGNAL = "#0d1117", "#f1ead9", "#1c2530", "#c79a4b", "#d9503f"


def dial(pen: Pen, size: float, time: float) -> None:
    """A dial with sixty ticks, three arcs and one hand, on a square of ``size``."""
    centre, radius = size / 2, size * 0.42
    pen.no_fill()
    pen.stroke_cap("round")
    for tick in range(60):
        angle = tick * tau / 60
        long = tick % 5 == 0
        inner = radius * (0.86 if long else 0.93)
        pen.stroke(INK if long else BRASS)
        pen.stroke_weight(size * (0.012 if long else 0.005))
        pen.line(centre + cos(angle) * inner, centre + sin(angle) * inner,
                 centre + cos(angle) * radius, centre + sin(angle) * radius)
    for ring, (colour, sweep) in enumerate(((BRASS, 0.62), (INK, 0.38), (SIGNAL, 0.2))):
        span = radius * (0.72 - ring * 0.14)
        start = time * (0.5 + ring * 0.35) + ring
        pen.stroke(colour)
        pen.stroke_weight(size * 0.022)
        pen.arc(centre, centre, span * 2, span * 2, start, start + sweep * tau)
    hand = time * tau / 6 - pi / 2
    pen.stroke(SIGNAL)
    pen.stroke_weight(size * 0.016)
    pen.line(centre, centre, centre + cos(hand) * radius * 0.8, centre + sin(hand) * radius * 0.8)
    pen.no_stroke()
    pen.fill(INK)
    pen.circle(centre, centre, size * 0.06)


def staged(worn, time: float):
    """The slab that wears the dial, turning under two suns."""
    side, depth = 2.0, 0.16
    slab = group(
        box(side, side, depth, color=INK, roughness=0.55, metallic=0.3, key="slab"),
        face(side * 0.94, side * 0.94, at=(0, 0, depth / 2 + 0.001), texture=worn, roughness=0.45, key="face"),
        rotate=(radians(-14), radians(34) * sin(time * tau / 9), radians(4)), key="dial",
    )
    return scene(
        slab,
        sun((-0.5, -0.8, -0.6), illuminance=9000, shadows=True),
        sun((0.7, 0.2, -1.0), color="#9db4d0", illuminance=2200),
        camera((0, 0.5, 4.1), fov=radians(34)),
        background="#161d27", ambient=140,
    )


def step(number: str, maker: str, note: str) -> Element:
    return column(
        text(number, font_family=kit.MONO, font_size=13, color=BRASS, letter_spacing=2),
        text(maker, font_size=22, font_weight=650, color=ENAMEL),
        text(note, font_size=15, line_height=1.45, color="#9aa7b6"),
        gap=4, padding_left=16, border_left=f"2px solid {BRASS}",
    )


def sheet(view) -> Element:
    return row(
        div(image(view, width=VIEW[0], height=VIEW[1], border_radius=10, overflow="hidden"),
            padding=10, border_radius=18, background="#0a0d12cc", border="1px solid #2a3442"),
        column(
            text("PIPELINE", font_family=kit.MONO, font_size=14, letter_spacing=5, color=SIGNAL),
            text("Each maker takes a picture and hands one on.", font_size=36, font_weight=700,
                 line_height=1.12, color=ENAMEL),
            step("01", "The pen draws the dial", "Curves and strokes, sharp at any size."),
            step("02", "The scene wears it", "The drawing is the face of a lit slab."),
            step("03", "The page lays the scene out", "The rendered scene is one flat figure in a layout."),
            step("04", "The compositor stacks them", "This page, over a backdrop the pen drew."),
            gap=20, width=430,
        ),
        gap=44, padding=44, align_items="center", justify_content="center",
        width=WIDTH, height=HEIGHT, font_family=kit.SANS,
    )


@sketch(size=(WIDTH, HEIGHT), background=GROUND, capture_at=1.5)
class Pipeline:
    def update(self, ctx) -> None:
        self.time = ctx.time
        plate = ctx.pen(FACE, FACE)
        plate.background(ENAMEL)
        dial(plate, FACE, ctx.time)
        self.view = render(staged(texture(plate, density=2), ctx.time), None, *VIEW, scale=2.0)

    def draw(self, pen: Pen) -> None:
        # The same dial, large and faint, behind everything.
        size = pen.height * 1.5
        pen.translate(pen.width * 0.62, (pen.height - size) / 2)
        dial(pen, size, self.time)

    def describe(self, ctx) -> Element:
        return sheet(self.view)

    def compose(self, ctx):
        return stack(solid(GROUND), layer(source("canvas"), opacity=0.16), source("page"))

