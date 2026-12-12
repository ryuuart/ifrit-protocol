"""An element's shape, and the steps that paint it.

Every badge is one element. Its shadow, fill and border follow its
outline, which is its box until it declares a shape, and its painting is
a list of steps that a badge states for itself where it wants another.

EDIT THESE FIRST
  BADGE — what every badge declares.
  star() — a shape written as a function of the box's size.
  hatch() — a step of the sketch's own, which asks the element for its outline.
"""

import math

from sigil import Path, kit, sketch
from sigil.elements import Shadow, Tree, box, paint, row, text

CLAY, BONE, SLATE = "#c8743a", "#f1ead9", "#2a2f3a"
SHADOW = Shadow(0, 9, 14, color="#000000d0")
ROUND = Path.circle(0, 0, 1)
BADGE = dict(width=150, height=150, align_items="center", justify_content="center",
             fill=CLAY, border_width=5, border_color=BONE, box_shadow=SHADOW,
             ink=BONE, size=58, weight=700)


def star(width: float, height: float) -> Path:
    """A five-pointed star that touches every side of its box."""
    across, down = width * 0.5257, height * 0.5528
    corners = []
    for step in range(10):
        reach = 1.0 if step % 2 == 0 else 0.5
        angle = -math.pi / 2 + step * math.pi / 5
        corners.append((width / 2 + math.cos(angle) * reach * across, down + math.sin(angle) * reach * down))
    return Path.polygon(corners)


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
    return box(element, text(caption, size=13, ink=kit.PALETTE.ash, align="center"),
               gap=22, width=150, align_items="center")


@sketch(size=(1140, 330))
class Shapes:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=(40, 45), gap=26, fill="#14161b", ink=BONE, family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("One shape, and the steps that paint it", size=24, weight=700),
            row(
                badge("nothing said: the box", box(text("7"), border_radius=22, **BADGE)),
                badge("a path, stretched over the box", box(text("7"), shape=ROUND, **BADGE)),
                badge("a function of the box's size", box(text("7", size=30, margin_top=14), shape=star, **BADGE)),
                badge("one step given another shape", box(text("7"), **{**BADGE, "border_radius": 22}, paint=[
                    paint.shadow(SHADOW), paint.fill(SLATE), paint.fill(CLAY, ROUND), paint.border(BONE),
                    paint.content])),
                badge("a step of the sketch's own", box(shape=star, **BADGE, paint=[
                    paint.shadow(SHADOW), paint.fill(SLATE), hatch, paint.border(BONE)])),
                badge("what it holds, cut to it", box(text("SIGIL", size=84, weight=800), shape=ROUND,
                                                      overflow="hidden", **BADGE)),
                gap=24,
            ),
        ])
        return self.tree
