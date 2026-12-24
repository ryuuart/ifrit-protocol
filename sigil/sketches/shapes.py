"""An element's shape, and the steps that paint it.

Every badge is one element. Its shadow, background and border follow its
outline, which is its box until it declares a shape, and its painting is
a list of steps that a badge states for itself where it wants another.

EDIT THESE FIRST
  BADGE — what every badge declares.
  tag() — a shape written as a function of the box's size.
  hatch() — a step of the sketch's own, which asks the element for its outline.
"""

from sigil import Path, kit, shapes, sketch
from sigil.elements import Shadow, Tree, box, paint, row, text

CLAY, BONE, SLATE = "#c8743a", "#f1ead9", "#2a2f3a"
SHADOW = Shadow(0, 9, 14, color="#000000d0")
ROUND = Path.circle(0, 0, 1)
BADGE = dict(width=150, height=150, align_items="center", justify_content="center",
             background=CLAY, border_width=5, border_color=BONE, box_shadow=SHADOW,
             color=BONE, font_size=58, font_weight=700)


def tag(width: float, height: float) -> Path:
    """The box with its corners cut off, by as much however wide or high it is."""
    return shapes.inset(width, height, corner_radius=34, corner_shape="bevel")


def hatch(graphics, placed):
    """Slanted lines over the whole box, cut to whatever the element's outline is."""
    _, _, width, height = placed.bounds
    with graphics.layer(clip=placed.outline):
        graphics.no_fill()
        graphics.stroke(CLAY)
        graphics.stroke_weight(4)
        for along in range(-int(height), int(width) + 13, 13):
            graphics.line(along, 0, along + height, height)


def badge(caption: str, element):
    return box(element, text(caption, font_size=13, color=kit.PALETTE.ash, text_align="center"),
               gap=22, width=150, align_items="center")


@sketch(size=(1140, 330))
class Shapes:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=(40, 45), gap=26, background="#14161b", color=BONE,
                         font_family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("One shape, and the steps that paint it", font_size=24, font_weight=700),
            row(
                badge("nothing said: the box", box(text("7"), border_radius=22, **BADGE)),
                badge("a path, stretched over the box", box(text("7"), border_shape=ROUND, **BADGE)),
                badge("a function of the box's size", box(text("7"), border_shape=tag, **BADGE)),
                badge("one step given another shape", box(text("7"), **{**BADGE, "border_radius": 22}, paint=[
                    paint.shadow(SHADOW), paint.fill(SLATE), paint.fill(CLAY, ROUND), paint.border(BONE),
                    paint.content])),
                badge("a step of the sketch's own", box(border_shape=shapes.star(), **BADGE, paint=[
                    paint.shadow(SHADOW), paint.fill(SLATE), hatch, paint.border(BONE)])),
                badge("what it holds, cut to it", box(text("SIGIL", font_size=84, font_weight=800), border_shape=ROUND,
                                                      overflow="hidden", **BADGE)),
                gap=24,
            ),
        ])
        return self.tree
