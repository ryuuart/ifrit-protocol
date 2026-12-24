"""The golden angle and the golden rectangle, side by side.

On the left, phyllotaxis: seeds dealt round a centre, each a golden angle
past the one before, at a radius growing with the square root of its
index, so every seed has the same area. It is the arrangement of a
sunflower's head.

On the right, the square spiral: squares whose sides are successive
Fibonacci numbers, each laid against the block the ones before it make,
a quarter turn on each time. The blocks tend to the golden ratio, and the
quarter circles across the squares join into the golden spiral.

EDIT THESE FIRST
  SEEDS — how many seeds the head holds.
  SQUARES — how many squares the spiral lays.
"""

from math import radians, sqrt

from sigil import Path, kit, sketch
from sigil.arrange import Rectangle, on_ring
from sigil.color import mix, with_alpha
from sigil.elements import Tree, rule

SEEDS = 900
SQUARES = 11
GOLDEN_ANGLE = 137.508
SEED = kit.PALETTE.figure
GROUND = "#0a0b0f"

STYLESHEET = [
    kit.STYLESHEET,
    rule(".header", margin_bottom=12.5),
    rule(".content", padding=(12.5, 0), border_width=(1, 0), border_color=kit.PALETTE.rule),
    rule(".footer", margin_top=12.5),
    rule(".well", border_radius=0, background=GROUND),
]


def sunflower(graphics) -> None:
    """A square at every seed, larger and more solid towards the rim."""
    graphics.no_stroke()
    reach = min(graphics.width, graphics.height) / 2
    for index in range(SEEDS):
        share = index / SEEDS
        seed = on_ring(graphics.width / 2, graphics.height / 2, reach * sqrt((index + 0.5) / SEEDS),
                       radians(GOLDEN_ANGLE * index - 90))
        side = 1.5 + 9 * share
        graphics.fill(with_alpha(SEED, (90 + 165 * share) / 255))
        graphics.square(seed.x - side / 2, seed.y - side / 2, side)


def spiral() -> tuple[list[Rectangle], Rectangle, Path]:
    """The squares in units of the first, the block they fill, and the quarter circles across them as one path."""
    block = Rectangle(0, 0, 1, 1)
    squares, arcs = [block], "M 0 0 A 1 1 0 0 0 1 1"
    for index in range(SQUARES - 1):
        x, y, width, height = block
        side = max(width, height)
        # Laid to the right of the block, above it, to its left, below it.
        x, y = ((x + width, y), (x, y - side), (x - side, y), (x, y + height))[index % 4]
        end_x, end_y = ((x + side, y), (x, y), (x, y + side), (x + side, y + side))[index % 4]
        squares.append(Rectangle(x, y, side, side))
        arcs += f" A {side} {side} 0 0 0 {end_x} {end_y}"
        block = block.union(squares[-1])
    return squares, block, Path.from_svg(arcs)


def square_spiral(graphics) -> None:
    """Every square outlined and tinted, lighter as they grow, under the spiral."""
    squares, block, arcs = spiral()
    scale = min((graphics.width - 40) / block.width, (graphics.height - 40) / block.height)
    graphics.translate(graphics.width / 2, graphics.height / 2)
    graphics.scale(scale)
    graphics.translate(-block.center.x, -block.center.y)
    graphics.stroke("#ffffff3c")
    graphics.stroke_weight(1 / scale)
    for index, square in enumerate(squares):
        graphics.fill(mix("black", SEED, 0.12 + 0.5 * index / SQUARES, "srgb"))
        graphics.rect(*square)
    graphics.no_fill()
    graphics.stroke("#f0c878")
    graphics.stroke_weight(2 / scale)
    graphics.path(arcs)


@sketch(size=(1240, 680), tags=("Drawing/Generative", "Patterns/Ornament"))
class Fibonacci:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(sunflower, height=420), label="PHYLLOTAXIS",
                           code="radial · golden angle · square-root growth",
                           caption="Equal area per seed: the spirals a reader counts are consecutive "
                                   "Fibonacci numbers."),
                kit.figure(kit.well(square_spiral, height=420), label="THE SQUARE SPIRAL",
                           code="1, 1, 2, 3, 5, 8 … a quarter turn each",
                           caption="Each square is the sum of the two before; the quarter arcs join into "
                                   "the golden spiral."),
                gap=40,
            ),
            title="Fibonacci",
            subtitle="The golden angle dealt round a centre, and the golden rectangle grown square by square",
            footer="on_ring(x, y, reach * sqrt((index + 0.5) / SEEDS), radians(137.508 * index - 90))",
        ))
        return self.tree
