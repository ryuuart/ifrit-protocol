"""The house's pieces: what frames a sheet and what shows a value, each over the call that made it.

One star stands in three wells, its corners sharp, rounded and bevelled, on
the circle its points lie on and with its width and height drawn beside it.
Under it one level swings, and every piece that shows a value shows that
one: as a figure, along a rail, round a dial, in a table. The body runs
once, and each piece follows the signals it was given. The words over a
piece are read from its call, so the two never part.

EDIT THESE FIRST
  STARS — the three stars, each a name, its settings and a caption.
  the pieces, in pieces() — each a name, what it is for and its call. Change one and its words change.
"""

from math import sin, tau

from sigil import Graphics, kit, shapes, sketch, use_time
from sigil.elements import box, row
from sigil.signals import computed

INK, RED, GREY, HAIR = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule
STARS = [
    ("Sharp", {}, "The star as it is made."),
    ("Rounded", {"corner_radius": 0.12}, "One radius on all ten corners."),
    ("Bevelled", {"corner_radius": 0.12, "corner_shape": "bevel"}, "The same radius, cut straight across."),
]


def specimen(index: int, label: str, settings: dict, caption: str):
    star = shapes.star(5, **settings)
    left, top, width, height = star.bounds()

    def draw(pen: Graphics):
        """The star, the circle of radius 1 it is made on, and how wide and how high it came out."""
        unit = 82
        pen.translate(pen.width / 2 - 8, pen.height / 2 - 6)
        pen.no_stroke()
        pen.fill(INK)
        with pen.state():
            pen.scale(unit)
            pen.path(star)
        pen.no_fill()
        pen.stroke(RED)
        pen.circle(0, 0, unit)
        below, beside = 1.13 * unit, 1.16 * unit
        pen.stroke(GREY)
        for start, end in (((left, None), (left + width, None)), ((None, top), (None, top + height))):
            (x, y), (across, down) = ((beside if a is None else a * unit, below if b is None else b * unit)
                                      for a, b in (start, end))
            pen.line(x, y, across, down)
            for end_x, end_y in ((x, y), (across, down)):
                pen.line(end_x - 3, end_y - 3, end_x + 3, end_y + 3)

    return kit.figure(
        kit.well(draw, height=218), index=f"{index}", label=label, caption=caption,
        code=["shapes.star(5)", *(f"{name}={value!r}" for name, value in settings.items())][-1],
    ), (label, *(f"{measure:.2f}" for measure in (star.length(), width, height)))


def pieces(time, level, reading):
    """Every piece that shows a value or holds others, with what it is for."""
    log = ["door open", ("one arrival was no cue", "warn"), ("schema missing", "fail")]
    disc = box(width=80, height=80, margin="auto", border_radius=40, background=RED)
    return [
        ("meter", "How much of a whole.", lambda: kit.meter(level, "Level", reading)),
        ("gauge", "The same, round a dial.",
         lambda: row(kit.gauge(level, reading), kit.gauge(level, start="-180deg", end="0deg", inner_radius=0.5), gap=20)),
        ("dial", "Which way something points.", lambda: kit.dial(computed(lambda: tau * level()))),
        ("timeline", "Marks along a rail, and where it stands.",
         lambda: kit.timeline([(0, "start"), 0.125, (0.25, "cue"), 0.5, 0.75, (1, "end")], at=level, margin=(0, 12))),
        ("scrollbar", "How much is in view, and where.",
         lambda: kit.scrollbar(view=12, content=48, at=level, orientation="horizontal")),
        ("ticker", "A strip that runs past with no seam.",
         lambda: kit.ticker("a strip", "runs past", "with no seam", scrolled=computed(lambda: 30 * time()))),
        ("legend", "What each colour stands for.", lambda: kit.legend([(RED, "live"), (INK, "drawn"), (HAIR, "the rest")])),
        ("console", "The last lines of a log.", lambda: kit.console([*log, reading], visible=3)),
        ("panel", "A field with lines of its own.",
         lambda: kit.panel("What it holds.", eyebrow="Region", title="Panel", note="a note")),
        ("title_card", "A title between its lines.",
         lambda: kit.title_card("Card", eyebrow="Plate 9", subtitle="one sheet", notes=["a note", reading])),
        ("instrument", "A picture, and what is read from it.",
         lambda: kit.instrument(kit.thumbnail(disc, size=(200, 160), width=100, background=HAIR), reading)),
        ("well, dark", "A field for what gives off light.",
         lambda: kit.well(kit.meter(level, "Lamp", reading, width="100%"), dark=True, padding=16)),
    ]


@sketch(size=(1200, 1150), capture_at=1.0)
def kit_pieces():
    time = use_time()
    level = computed(lambda: 0.5 + 0.4 * sin(tau * time() / 6))
    reading = computed(lambda: f"{level():.0%}")
    figures, measured = zip(*(specimen(index + 1, *star) for index, star in enumerate(STARS)))
    return kit.stage(
        kit.columns(
            kit.section("One star, three corners", kit.comparison(figures), code="kit.comparison(kit.figure(kit.well(draw), …), …)",
                        note="Its points lie on the red circle, of radius 1."),
            kit.section("One level", kit.numeral(reading, caption="of the way, there and back in six seconds"),
                        kit.table(measured, heads=("What was measured above", "outline", "width", "height")),
                        code="kit.numeral(reading)", gap=26),
            spans=(8, 4)),
        kit.section("That level, and what holds it", kit.comparison(
            (kit.figure(piece(), label=name, code=kit.source(piece).replace("kit.", ""), caption=said)
             for name, said, piece in pieces(time, level, reading)),
            grid_auto_flow="row", grid_template_columns="repeat(4, 1fr)", row_gap=30,
        ), note="Each is a function of sigil.kit, given the signal once.", gap=16),
        title="The house's pieces",
        subtitle="A stage holds columns, the columns sections, a section a comparison, and that figures.",
        footer="Each piece carries a class, and one stylesheet says what a class looks like", stylesheet=kit.STYLESHEET,
    )
