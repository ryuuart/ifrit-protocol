"""Three makers, each showing the one before it, and a compositor over all of them.

A graphics draws a dial. A world wears that graphics as the face of a lit
slab. A page shows the world as a figure beside its captions. draw()
returns the page stacked over a backdrop drawn on the canvas, and the
compositor knows nothing about how any of it was made: each maker is
handed to the next as itself, and whoever paints the frame asks each for
its picture at the clock's time.

EDIT THESE FIRST
  dial() — what the dial graphics shows; the world wears it and the backdrop repeats it.
  staged() — the slab, its lights and how it turns.
  sheet() — the page the world is laid out in.
  draw() — how the layers are stacked.
"""

from math import cos, pi, radians, sin, tau

from sigil import Graphics, kit, sketch
from sigil.page import Element, Page, column, div, image, row, text
from sigil.compositor import layer, solid, stack
from sigil.world import World, box, camera, directional_light, group, material, plane, scene, texture

WIDTH, HEIGHT = 1100, 660
FACE = 512
VIEW = (500, 400)
GROUND, ENAMEL, INK, BRASS, SIGNAL = "#0d1117", "#f1ead9", "#1c2530", "#c79a4b", "#d9503f"


def dial(graphics: Graphics, size: float, time: float) -> None:
    """A dial with sixty ticks, three arcs and one hand, on a square of ``size``."""
    centre, radius = size / 2, size * 0.42
    graphics.no_fill()
    graphics.stroke_linecap("round")
    for tick in range(60):
        angle = tick * tau / 60
        long = tick % 5 == 0
        inner = radius * (0.86 if long else 0.93)
        graphics.stroke(INK if long else BRASS)
        graphics.stroke_width(size * (0.012 if long else 0.005))
        graphics.line(centre + cos(angle) * inner, centre + sin(angle) * inner,
                      centre + cos(angle) * radius, centre + sin(angle) * radius)
    for ring, (colour, sweep) in enumerate(((BRASS, 0.62), (INK, 0.38), (SIGNAL, 0.2))):
        span = radius * (0.72 - ring * 0.14)
        start = time * (0.5 + ring * 0.35) + ring
        graphics.stroke(colour)
        graphics.stroke_width(size * 0.022)
        graphics.arc(centre, centre, span * 2, span * 2, start, start + sweep * tau)
    hand = time * tau / 6 - pi / 2
    graphics.stroke(SIGNAL)
    graphics.stroke_width(size * 0.016)
    graphics.line(centre, centre, centre + cos(hand) * radius * 0.8, centre + sin(hand) * radius * 0.8)
    graphics.no_stroke()
    graphics.fill(INK)
    graphics.circle(centre, centre, size * 0.06)


def staged(worn, time: float):
    """The slab that wears the dial, turning under two suns."""
    side, depth = 2.0, 0.16
    slab = group(
        box(side, side, depth, key="slab", material=material(INK, roughness=0.55, metallic=0.3)),
        plane(side * 0.94, side * 0.94, position=(0, 0, depth / 2 + 0.001), key="face",
             material=material(color_texture=worn, roughness=0.45)),
        rotation=(radians(-14), radians(34) * sin(time * tau / 9), radians(4)), key="dial",
    )
    return scene(
        slab,
        directional_light((-0.5, -0.8, -0.6), intensity=9000, shadows=True),
        directional_light((0.7, 0.2, -1.0), color="#9db4d0", intensity=2200),
        camera((0, 0.5, 4.1), fov=radians(34)),
        background="#161d27", ambient_intensity=140,
    )


def step(number: str, maker: str, note: str) -> Element:
    return column(
        text(number, font_family=kit.MONO, font_size=13, color=BRASS, letter_spacing=2),
        text(maker, font_size=22, font_weight=650, color=ENAMEL),
        text(note, font_size=15, line_height=1.45, color="#9aa7b6"),
        gap=4, padding_left=16, border_left=f"2px solid {BRASS}",
    )


def sheet(view: World) -> Element:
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


@sketch(size=(WIDTH, HEIGHT), capture_at=1.5)
class Pipeline:
    def setup(self) -> None:
        self.plate = Graphics(FACE, FACE)
        self.view = World(*VIEW, scale=2.0)
        self.page = Page(WIDTH, HEIGHT)

    def draw(self):
        time = self.context.clock.time
        self.plate.clear(ENAMEL)
        dial(self.plate, FACE, time)
        self.view.render(staged(texture(self.plate, density=2), time))
        self.page.render(sheet(self.view))

        # The same dial, large and faint, behind everything.
        backdrop = self.context.canvas
        size = backdrop.height * 1.5
        backdrop.translate(backdrop.width * 0.62, (backdrop.height - size) / 2)
        dial(backdrop, size, time)
        return stack(solid(GROUND), layer(backdrop, opacity=0.16), self.page)

