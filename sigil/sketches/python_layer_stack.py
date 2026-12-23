"""A picture built from layers: gilt rings, squashed words, and a disc that erases what is beneath it as it circles.

A hatching between the words and the disc shows only inside the words.
Each layer is a drawing made once in `setup`, with how it meets the layers
beneath it: a blend, an opacity, a placement and the layer that masks it.
`update` moves two placements and `draw` lays the four down, bottom to top.
The panel at the left reads each layer's settings back, top first.

EDIT THESE FIRST
  RADII — the gilt rings, in units from the centre.
  WORDS — what the field layer says.
  SQUASH — the field's placement: its width and height factors.
  ORBIT — how far from the centre the erasing disc circles.
"""

from dataclasses import dataclass
from math import cos, pi, radians, sin

from sigil import Gradient, Graphics, sketch
from sigil.geometry import IDENTITY, Transform

WIDTH, HEIGHT = 1200, 800
CENTER = (WIDTH / 2, HEIGHT / 2)
GROUND = "#0c0e13"

RADII = (120, 180, 240)
GOLD, UMBER, TICK = "#f3d27a", "#a8752a", "#c9a24a"

WORDS = "666 666 666"
FIELD_INK = "#7fd1c7"
FIELD_FACE = "Avenir Next, Avenir, Helvetica Neue, sans-serif"
SQUASH = (0.85, 1.0)

HATCH_INK = "#ff7a6b"
HATCH_SPACING, HATCH_SPEED = 11, 14

CUT_DIAMETER = 210
ORBIT, ORBIT_SECONDS = 150, 16

PANEL_INK, PANEL_QUIET = "#d9dee8", "#7d8697"
BLENDS = {"normal": "blend", "destination-out": "remove"}


@dataclass
class Layer:
    """A drawing and how it meets what is beneath it, shown only where the layer that masks it has ink."""

    name: str
    drawing: Graphics
    blend: str = "normal"
    opacity: float = 1.0
    transform: Transform = IDENTITY
    mask: "Layer | None" = None

    def show(self, canvas: Graphics) -> None:
        with canvas.layer(blend=self.blend, opacity=self.opacity):
            self.place(canvas)
            if self.mask is not None:
                with canvas.layer(blend="destination-in"):
                    self.mask.place(canvas)

    def place(self, canvas: Graphics) -> None:
        with canvas.state():
            canvas.apply(self.transform)
            canvas.draw(self.drawing)

    def describe(self) -> str:
        parts = [BLENDS.get(self.blend, self.blend)]
        if self.opacity < 1:
            parts.append(f"{self.opacity:.1f}")
        if self.mask is not None:
            parts.append(f"mask {self.mask.name}")
        return " · ".join(parts)


def draw_rings() -> Graphics:
    """The gilt rings, swept by one gradient round the centre, inside a dial of ticks."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.translate(*CENTER)
    pen.no_fill()
    with pen.state():
        pen.rotate(radians(-130))
        pen.stroke(Gradient.sweep(0, 0, 0, 2 * pi, [(0, GOLD), (0.5, UMBER), (1, GOLD)]))
        pen.stroke_weight(10)
        for radius in RADII:
            pen.circle(0, 0, 2 * radius)
    pen.stroke(TICK)
    pen.stroke_cap("round")
    for index in range(120):
        tenth = index % 10 == 0
        pen.stroke_weight(3 if tenth else 1.5)
        pen.line(262, 0, 292 if tenth else 276, 0)
        pen.rotate(2 * pi / 120)
    return pen


def draw_field() -> Graphics:
    pen = Graphics(WIDTH, HEIGHT)
    pen.fill(FIELD_INK)
    pen.text_align("center", "center")
    pen.text(WORDS, *CENTER, family=FIELD_FACE, size=150, weight=900)
    return pen


def draw_hatching() -> Graphics:
    """Slanted lines across the whole canvas, one spacing wider on each side
    so the layer can slide by a spacing without showing its edge."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.stroke(HATCH_INK)
    pen.stroke_weight(3.5)
    slant = round(HEIGHT * 0.45)
    pen.lines([(x, 0, x + slant, HEIGHT) for x in range(-slant - HATCH_SPACING, WIDTH + HATCH_SPACING, HATCH_SPACING)])
    return pen


def draw_cut() -> Graphics:
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    pen.circle(*CENTER, CUT_DIAMETER)
    return pen


@sketch(size=(WIDTH, HEIGHT), capture_at=2.5)
class PythonLayerStack:
    def setup(self):
        field = Layer("field", draw_field(), blend="screen", opacity=0.8,
                      transform=Transform.scale(*SQUASH, about=CENTER))
        self.hatch = Layer("hatch", draw_hatching(), mask=field)
        self.cut = Layer("cut", draw_cut(), blend="destination-out")
        self.layers = [Layer("rings", draw_rings()), field, self.hatch, self.cut]

    def update(self):
        time = self.context.clock.time
        turn = 2 * pi * time / ORBIT_SECONDS
        self.cut.transform = Transform.translate(ORBIT * cos(turn), ORBIT * sin(turn))
        self.hatch.transform = Transform.translate(time * HATCH_SPEED % HATCH_SPACING, 0)

    def draw(self):
        canvas = self.context.canvas
        canvas.clear(GROUND)
        with canvas.layer():
            for layer in self.layers:
                layer.show(canvas)

        canvas.text_font("Menlo", 13)
        canvas.fill(PANEL_QUIET)
        canvas.text("LAYERS, TOP FIRST", 48, 620)
        for row, layer in enumerate(reversed(self.layers)):
            baseline = 650 + row * 24
            canvas.fill(PANEL_INK)
            canvas.text(layer.name, 48, baseline)
            canvas.fill(PANEL_QUIET)
            canvas.text(layer.describe(), 120, baseline)
