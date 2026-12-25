"""The house's pieces: what frames a sheet and what shows a value, each in a field over the call that made it.

One star stands in three wells, its corners sharp, rounded and bevelled, on
the circle its points lie on and with its width and height drawn beside it.
Under it one level swings, and every piece that shows a value shows that
one: as a figure, over its last six seconds, in bars, along a rail, round a
dial, in words. The body runs once, and each piece follows the signals it was
given.
The words under a piece are read from its call, so the two never part. The
one piece not here is the studio, a room for bodies: the sketch of solids
stands in it.

EDIT THESE FIRST
  STARS — the three stars, each a name, its settings and a caption.
  the pieces, in pieces() — each a name, what it is for and its call. Change one and its words change.
"""

from math import sin, tau
from re import findall

from sigil import Graphics, kit, shapes, sketch, use_time
from sigil.elements import box, row, rule, text
from sigil.signals import computed

INK, RED, GREY, HAIR = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule
LOG = ["door open", ("one arrival was no cue", "warn"), ("schema missing", "fail")]
KEY = [(RED, "live"), (INK, "drawn"), (HAIR, "the rest")]
AGO = {-6: "\N{MINUS SIGN}6 s", -3: "\N{MINUS SIGN}3 s", 0: "now"}
MARKS = [(0, "start"), 0.125, (0.25, "cue"), 0.5, 0.75, (1, "end")]
STRIP = ("a strip", "runs past", "with no seam")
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
        unit = 88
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
        kit.well(draw, height=276), index=f"{index}", label=label, caption=caption,
        code=["shapes.star(5)", *(f"{name}={value!r}" for name, value in settings.items())][-1],
    ), (label, *(f"{measure:.2f}" for measure in (star.length(), width, height)))


def level_at(time: float) -> float:
    return 0.5 + 0.4 * sin(tau * time / 6)


def pieces(time, lately, level, reading):
    """Every piece that shows a value or holds others, under what it does."""
    angle, moved = computed(lambda: tau * level()), computed(lambda: 30 * time())
    rest, words = computed(lambda: 1 - level()), computed(lambda: f"{1 - level():.0%}")
    seconds = computed(lambda: {f"\N{MINUS SIGN}{ago} s" if ago else "now": level_at(time() - ago) for ago in (4, 3, 2, 1, 0)})
    marks = computed(lambda: [(RED if step == 35 else INK, level_at(time() - 6 + step / 6 + 1 / 6)) for step in range(36)])
    disc = kit.thumbnail(box(width=90, height=90, margin="auto", border_radius=45, background=RED), size=(200, 110), width=80, background=HAIR)
    return {
        ("Shows a value", "field"): [
            ("How much of a whole.", lambda: kit.meter(level, "Level", reading)),
            ("The same, round a dial.", lambda: row(kit.gauge(level, reading), kit.gauge(level, start="-180deg", end="0deg"), gap=20)),
            ("Which way something points.", lambda: kit.dial(angle)),
            ("Where it stands among marks.", lambda: kit.timeline(MARKS, at=level)),
            ("Readings, each with its name.", lambda: kit.output({"level": reading, "period": "6 s"})),
        ],
        ("Shows many", "field"): [
            ("A curve, and where it stands now.", lambda: kit.chart(lately, at=0, x=(-6, 0), y=(0, 1), x_ticks=AGO, y_ticks=2, y_tick_format=".0%")),
            ("A bar for each value.", lambda: kit.chart(seconds, kind="bar", marked="now", y=(0, 1), y_tick_format=".0%")),
            ("Parts of one whole.", lambda: kit.meter((level, rest), "Level, and the rest")),
            ("A mark for each of many.", lambda: kit.strip(marks)),
            ("Numbers under one another.", lambda: kit.table([("level", reading), ("rest", words)], marked=0)),
        ],
        ("Runs, and lists", "field"): [
            ("How much is in view, and where.", lambda: kit.scrollbar(view=12, content=48, at=level, orientation="horizontal")),
            ("A strip that runs past with no seam.", lambda: kit.ticker(*STRIP, scrolled=moved)),
            ("What each colour stands for.", lambda: kit.legend(KEY)),
            ("The last lines of a log.", lambda: kit.console([*LOG, reading], visible=3)),
            ("Lines of code, some words of them in red.", lambda: kit.listing("level = signal(0.5)", "level.set(1)", marked="set")),
        ],
        ("Holds others", "field open"): [
            ("A field with lines of its own.", lambda: kit.panel("What it holds.", eyebrow="Region", title="Panel")),
            ("A title between its lines.", lambda: kit.title_card("Card", eyebrow="Plate 9", notes=[reading])),
            ("A picture, and what is read from it.", lambda: kit.instrument(disc, reading)),
            ("A field for what gives off light.", lambda: kit.well(kit.meter(level, "Lamp", width="100%"), dark=True, padding=14)),
            ("What it holds, under its name.", lambda: kit.figure(kit.well(height=36), index=1, label="Figure")),
        ],
    }


def shown(piece, said: str, field: str):
    """A piece in a field, over its call with its own name in red and what it is for. What fills a field of its own stands in an open one."""
    name = findall(r"kit\.(\w+)", kit.source(piece))[0]
    return box(
        box(piece(), classes=field),
        kit.listing(kit.source(piece).replace("kit.", ""), marked=name, font_size=11, line_height=1.3, min_height=43, white_space="normal"),
        text(said, classes="caption"), gap=6)


@sketch(size=(1200, 1541), capture_at=1.0)
def kit_pieces():
    time = use_time()
    level = computed(lambda: level_at(time()))
    reading = computed(lambda: f"{level():.0%}")
    lately = computed(lambda: lambda seconds, now=time(): level_at(now + seconds))
    figures, measured = zip(*(specimen(index + 1, *star) for index, star in enumerate(STARS)))
    return kit.stage(
        kit.columns(
            kit.section("One star, three corners", kit.comparison(figures), code="kit.comparison(kit.figure(kit.well(draw), …), …)",
                        note="Its points lie on the red circle, of radius 1."),
            kit.section("One level", kit.numeral(reading, caption="of the way, there and back in six seconds"), kit.chart(
                            lately, at=0, x=(-6, 0), y=(0, 1), x_ticks=(), y_ticks=(0, 0.5, 1), y_tick_format=".0%", height=52),
                        kit.table(measured, heads=("Measured", "outline", "width", "height")),
                        code="kit.numeral(reading)", gap=14),
            spans=(8, 4)),
        kit.section("That level, and what holds it",
                    [box(kit.section(name, minor=True), kit.comparison(shown(piece, said, field) for said, piece in group), gap=8)
                     for (name, field), group in pieces(time, lately, level, reading).items()],
                    note="Each is a function of sigil.kit, given the signal once.", gap=16),
        title="The house's pieces",
        subtitle="A stage holds columns, the columns sections, a section a comparison, and that figures.",
        footer="Each piece carries a class, and one stylesheet says what a class looks like", stylesheet=[
            kit.STYLESHEET, rule(".field", background=kit.PALETTE.cell, height=110, padding=14, justify_content="center", overflow="hidden"),
            rule(".field.open", background="transparent", border=(1, "solid", HAIR))],
    )
