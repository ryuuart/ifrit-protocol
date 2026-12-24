"""The house's pieces: what frames a sheet, over what shows a value.

One star stands in three wells, its corners sharp, rounded and bevelled.
Each figure names its setting over the well and lists what was measured
of the path under it. Below, three panels show one level as bars and
dials, as places along a scale, and as lines. The colours, sizes and
distances are all the kit's stylesheet's; the level swings and the strip runs.

EDIT THESE FIRST
  STARS — the three stars, each a name, its settings and a caption.
  STYLESHEET — kit.STYLESHEET or kit.PLAIN_STYLESHEET, the look of all of it.
"""

from sigil import kit, motion, shapes, sketch
from sigil.elements import Tree, row

STARS = [
    ("Sharp", {}, "The star as it is made."),
    ("Rounded", {"corner_radius": 0.12}, "One radius on all ten corners."),
    ("Bevelled", {"corner_radius": 0.12, "corner_shape": "bevel"}, "The same radius, cut straight across."),
]
STYLESHEET = kit.STYLESHEET


def specimen(label: str, settings: dict, caption: str):
    star = shapes.star(5, **settings)

    def draw(graphics):
        graphics.no_stroke()
        graphics.fill(kit.PALETTE.figure)
        graphics.path(shapes.contain(star)(graphics.width, graphics.height))

    left, top, right, bottom = star.bounds()
    return kit.figure(
        kit.well(draw, height=200, padding=24),
        kit.output({"Outline": f"{star.length():.2f}", "Width": f"{right - left:.2f}", "Height": f"{bottom - top:.2f}"}),
        label=label,
        code=", ".join(f"{name}={value!r}" for name, value in settings.items()) or "star(5)",
        caption=caption,
    )


def readings(level: float, time: float):
    reading = f"{level:.0%}"
    return [
        kit.panel(
            kit.meter(level, "Level", reading),
            row(kit.gauge(level, reading), kit.gauge(level, reading, start="-180deg", end="0deg", inner_radius=0.5),
                kit.legend([(kit.PALETTE.figure, "level"), (kit.PALETTE.rule, "the rest")]), gap=16, align_items="center"),
            eyebrow="METER, GAUGE, LEGEND"),
        kit.panel(
            kit.timeline([(0, "start"), 0.125, (0.25, "cue"), 0.375, 0.5, 0.625, 0.75, 0.875, (1, "end")],
                         margin=(0, 12)),
            kit.scrollbar(view=12, content=48, at=level, orientation="horizontal"),
            kit.ticker("a strip", "runs past", "with no seam", scrolled=30 * time, gap=16),
            eyebrow="TIMELINE, SCROLLBAR, TICKER", gap=16),
        kit.console(["door open", ("one arrival was no cue", "warn"), ("schema missing", "fail"), f"level {reading}"]),
    ]


@sketch(size=(960, 820), capture_at=1.0)
class KitPieces:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        time = self.context.clock.time
        level = motion.sine(time, period=6, low=0.1, high=0.9)
        self.tree.render(kit.stage(
            kit.section("One star, three corners", kit.comparison(specimen(*star) for star in STARS),
                        note="Measured on a star whose points lie on a circle of radius 1."),
            kit.section("One level, shown", kit.comparison(readings(level, time), align_items="stretch")),
            title="The house's pieces",
            subtitle="A stage holds sections, a section a comparison, a comparison figures",
            footer="Every piece is a function of sigil.kit, styled by class in one sheet",
            ruled=True,
        ))
        return self.tree
