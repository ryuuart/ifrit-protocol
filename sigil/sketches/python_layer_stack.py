"""A picture built from layers: gilt rings, squashed words, and a disc that erases what is beneath it as it circles.

A hatching between the words and the disc shows only inside the words.
Each layer is a drawing made once in `setup`. `update` moves two placements
and `draw` stacks the four, bottom to top, saying how each meets the layers
beneath it: a blend, an opacity, a placement and the layer that masks it.
The panel at the left reads each layer's settings back, top first.

EDIT THESE FIRST
  RADII — the gilt rings, in units from the centre.
  WORDS — what the field layer says.
  SQUASH — the field's placement: its width and height factors.
  ORBIT — how far from the centre the erasing disc circles.
"""

from math import cos, pi, radians, sin

from sigil import Gradient, Graphics, sketch
from sigil.compositor import layer, solid, stack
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
MASKS = {"hatch": "field"}


def describe(name, shown) -> str:
    """A layer's settings in words: its blend, its opacity where it is seen through, and what masks it."""
    opacity = f"{shown.opacity:.1f}" if shown.opacity < 1 else None
    mask = f"mask {MASKS[name]}" if name in MASKS else None
    return " · ".join(filter(None, (BLENDS.get(shown.blend, shown.blend), opacity, mask)))


def placed(drawing: Graphics, transform: Transform) -> Graphics:
    """A drawing made again where the transform puts it, so its edges stay as sharp as they were drawn."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.apply(transform)
    pen.draw(drawing)
    return pen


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
        self.rings, self.hatching, self.disc = draw_rings(), draw_hatching(), draw_cut()
        self.field = placed(draw_field(), Transform.scale(*SQUASH, about=CENTER))
        self.slide = self.circling = IDENTITY

    def update(self):
        time = self.context.clock.time
        turn = 2 * pi * time / ORBIT_SECONDS
        self.slide = Transform.translate(time * HATCH_SPEED % HATCH_SPACING, 0)
        self.circling = Transform.translate(ORBIT * cos(turn), ORBIT * sin(turn))

    def draw(self):
        layers = {
            "rings": layer(self.rings),
            "field": layer(self.field, blend="screen", opacity=0.8),
            "hatch": layer(stack(placed(self.hatching, self.slide), layer(self.field, blend="destination-in"))),
            "cut": layer(placed(self.disc, self.circling), blend="destination-out"),
        }

        panel = self.context.canvas
        panel.text_font("Menlo", 13)
        panel.fill(PANEL_QUIET)
        panel.text("LAYERS, TOP FIRST", 48, 620)
        for row, (name, shown) in enumerate(reversed(layers.items())):
            baseline = 650 + row * 24
            panel.fill(PANEL_INK)
            panel.text(name, 48, baseline)
            panel.fill(PANEL_QUIET)
            panel.text(describe(name, shown), 120, baseline)
        return stack(solid(GROUND), stack(*layers.values()), panel)
