"""The house's pieces: a stage, a section, a comparison, figures, wells and outputs.

One star stands in three wells, its corners sharp, rounded and bevelled.
Each figure names its setting over the well and lists what was measured
of the path under it. The colours, sizes and distances are all the kit's
sheet's. Nothing moves.

EDIT THESE FIRST
  STARS — the three stars, each a name, its settings and a caption.
"""

from sigil import kit, shapes, sketch
from sigil.elements import Tree

STARS = [
    ("Sharp", {}, "The star as it is made."),
    ("Rounded", {"corner_radius": 0.12}, "One radius on all ten corners."),
    ("Bevelled", {"corner_radius": 0.12, "corner_shape": "bevel"}, "The same radius, cut straight across."),
]


def specimen(label: str, settings: dict, caption: str):
    star = shapes.star(5, **settings)

    def draw(graphics):
        graphics.no_stroke()
        graphics.fill(kit.PALETTE.figure)
        graphics.path(shapes.contain(star)(graphics.width, graphics.height))

    left, top, right, bottom = star.bounds()
    return kit.figure(
        kit.well(draw, height=240, padding=24),
        kit.output({"Outline": f"{star.length():.2f}", "Width": f"{right - left:.2f}", "Height": f"{bottom - top:.2f}"}),
        label=label,
        code=", ".join(f"{name}={value!r}" for name, value in settings.items()) or "star(5)",
        caption=caption,
    )


@sketch(size=(960, 640))
class KitPieces:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=kit.SHEET)

    def draw(self):
        self.tree.render(kit.stage(
            kit.section("One star, three corners", kit.comparison(specimen(*star) for star in STARS),
                        note="Measured on a star whose points lie on a circle of radius 1."),
            title="The house's pieces",
            subtitle="A stage holds sections, a section a comparison, a comparison figures",
            footer="kit.stage, section, comparison, figure, well and output",
        ))
        return self.tree
