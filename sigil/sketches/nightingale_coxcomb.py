"""Florence Nightingale's diagram of 1858, two wheels of wedges whose areas are the dead of the army in the East.

A folded lithograph, bound into a book. The title is written on, the first
year grows clockwise out of July 1854, the second out of July 1855, a
dashed line leads from the one to the other, and a round hand writes how they
are read. Then a brass needle goes once round each wheel and rings every
month it passes, and the sheet lies still.

Each month has a wedge for each cause, all of them measured from the middle
and the smallest laid on top, so a wedge of twice the area is twice the
deaths, on both wheels alike. Every month is lettered at the rim of its own
wedge with its head outward, so that December stands upside down. A tint is
one stone printed through the wedges and the lines are another, laid down a
hair beside it. The sheet was shut before the ink was dry, so each half has a
faint print of the other.

Beside this file, `deaths.csv` holds each month's deaths to a thousand men, as
the rate of a year, in the order of the wheel, which begins at the top with
July; `legend.txt` is the passage in the round hand.

EDIT THESE FIRST
  RADIUS — how far from the middle a rate of one in a thousand stands.
  STONES — the paper, the grain and the enclosing line of each cause.
  FIRST, SECOND — where each wheel stands, how it is lettered, and when it is drawn.
"""

import csv
import math
import pathlib
from dataclasses import dataclass

from sigil import Graphics, Path, fills, motion, shapes, sketch, use_time
from sigil.compositor import layer, stack
from sigil.elements import Shadow, box, canvas, linear_gradient, radial_gradient, rule, text
from sigil.glyphs import Move, enter
from sigil.signals import computed

WIDTH, HEIGHT = 1900, 1032
FOLD, HUBS = WIDTH / 2, 396
DATA = pathlib.Path(__file__).with_suffix("")

PAPER, INK, FAINT = "#f2e9d9", "#241c15", "#241c15a6"
BRASS, FLASH = "#b98f2e", "#c8a24a"
RADIUS = 17
#: The wash, the ink of the grain in it, and the line round a wedge of each cause.
STONES = {
    "disease": ("#ccd9de", "#5d7f8c", "#34525f"),
    "wounds": ("#ecd0c6", "#b26a59", "#8c3527"),
    "other": ("#c6bcb2", "#241f19", INK),
}
REGISTRATION = 0.9, -0.6            # how far the stone of the lines lies off those of the tints

ENGRAVED = "'Academy Engraved LET', 'Bodoni 72', serif"
CAPITALS = "Copperplate, 'Helvetica Neue', sans-serif"
ROUND_HAND = "'Snell Roundhand', 'Apple Chancery', cursive"
LEADING = 30.5
STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family=CAPITALS, font_size=20),
    rule(".title", font_family=ENGRAVED, font_size=40, letter_spacing=0.6, text_stroke=0.7),
    rule(".subtitle", font_weight=700, font_size=27, letter_spacing=0.4, text_stroke=0.5),
    rule(".numeral", font_weight=700, font_size=24),
    rule(".caption", font_weight=700, font_size=21, letter_spacing=0.4),
    rule(".legend", font_family=ROUND_HAND, font_size=26, line_height=f"{LEADING}px",
         text_indent="22px hanging each-line"),
    rule(".imprint", font_family=ROUND_HAND, font_size=20, color=FAINT),
    rule(".verso", font_family=ENGRAVED, font_size=20, letter_spacing=1, opacity=0.12),
    rule(".arrives", transition="opacity 320ms", starting_style=dict(opacity=0)),
    rule(".ruled", transition="scale 420ms quint-out", starting_style=dict(scale_x=0)),
]


@dataclass(frozen=True)
class Diagram:
    """One of the two wheels: its year, its middle, its lettering, and the second at which each part of it begins."""

    year: str
    x: float
    type_size: float
    type_weight: int
    label_gap: float                # from the rim of a wedge to its month
    label_floor: float              # no month stands nearer to the middle than this
    begins: float
    step: float                     # from one month's wedges to the next one's
    letters: float
    needle: tuple[float, float]


FIRST = Diagram("1", 1397, type_size=20, type_weight=700, label_gap=26, label_floor=172,
                begins=1.35, step=0.115, letters=3.1, needle=(9.4, 11.4))
SECOND = Diagram("2", 430, type_size=12.5, type_weight=400, label_gap=11, label_floor=160,
                 begins=4.05, step=0.1, letters=5.45, needle=(11.5, 13.1))
LEADER, LEGEND, IMPRINT, STILL = 6.0, 6.4, 8.9, 13.6        # when the rest begins, and when all is done


def read_months() -> dict[str, list[dict]]:
    """The twelve months of each wheel, clockwise from the top."""
    with open(DATA / "deaths.csv", encoding="utf-8", newline="") as rows:
        months = list(csv.DictReader(rows))
    return {wheel: [month for month in months if month["wheel"] == wheel] for wheel in ("1", "2")}


MONTHS = read_months()


def reach(month: dict, cause: str) -> float:
    """How far from the middle a wedge reaches: by the root of the rate, so that the rate is its area."""
    return RADIUS * math.sqrt(float(month[cause]))


def rim(month: dict) -> float:
    return max(reach(month, cause) for cause in STONES)


def wedge(diagram: Diagram, index: float, radius: float, gap: float = 0, inner_radius: float = 0) -> Path:
    """A month's twelfth of a disc, less a gap in degrees, or with an `inner_radius` of 1 its arc alone."""
    start = 30 * index - 90
    return shapes.sector(start=f"{start + gap / 2}deg", end=f"{start + 30 - gap / 2}deg", radius=radius,
                         inner_radius=inner_radius, x=diagram.x, y=HUBS)


def stone(wash: str, ink: str, seed: int):
    """A tint as chalk on a grained stone gives it: ink on the tips of the grain, more of it here than there."""
    return stack(
        fills.turbulence((ink, 0.3), (wash, 0.66), type="fractalNoise", base_frequency=(0.62, 0.5), num_octaves=3,
                         angle="33deg", seed=seed),
        layer(fills.turbulence(("#dcdfdf", 0.32), ("#ffffff", 0.58), type="fractalNoise", base_frequency=0.014,
                               num_octaves=6, seed=seed + 1), blend_mode="multiply"))


TINTS = {cause: stone(wash, ink, seed) for seed, (cause, (wash, ink, _)) in enumerate(STONES.items(), 11)}


def draw_wedges(pen: Graphics, diagram: Diagram, time: float):
    """Twelve hairlines out of the middle, then the wedges, the largest of a month first, each on its month's beat."""
    months = MONTHS[diagram.year]
    pen.stroke(FAINT)
    pen.stroke_width(0.7)
    for index, month in enumerate(months):
        drawn = motion.tween(time, 0, 0.98, 0.22, delay=diagram.begins - 0.2 + index * 0.016)
        length = drawn * min(rim(months[index - 1]), rim(month), 0.24 * max(map(rim, months)))
        pen.path(shapes.ticks(1, start=f"{30 * index - 90}deg", inner_radius=0, radius=length, x=diagram.x, y=HUBS))
    for index, month in enumerate(months):
        grown = motion.tween(time, 0, 1, 0.62, delay=diagram.begins + index * diagram.step, easing="expo-out")
        for cause in sorted(STONES, key=lambda cause: -reach(month, cause)):
            radius = reach(month, cause) * grown
            if not radius:
                continue
            shape = wedge(diagram, index, radius, gap=0.9 if cause == "disease" else 0)
            line = STONES[cause][2]
            pen.no_stroke()
            pen.fill(TINTS[cause])
            pen.path(shape)
            pen.no_fill()
            with pen.layer(clip=shape, opacity=0.4), pen.layer(blur=2.5):       # the ink gathers at the edge
                pen.stroke(line)
                pen.stroke_width(5)
                pen.path(shape)
            with pen.state():
                pen.translate(*REGISTRATION)
                pen.stroke(line)
                pen.stroke_width(0.8 if cause == "disease" else 1.1)
                pen.path(shape)


def draw_letters(pen: Graphics, diagram: Diagram, time: float):
    """The months, each outside the rim of its own wedge, a year on a second line within it."""
    pen.fill(INK)
    pen.no_stroke()
    leading = 1.15 * diagram.type_size
    pen.text_style(CAPITALS, diagram.type_size, font_weight=diagram.type_weight, letter_spacing=0.4,
                   line_height=f"{leading}px")
    for index, month in enumerate(MONTHS[diagram.year]):
        lines = month["label"].count("\n")
        radius = max(rim(month) + diagram.label_gap, diagram.label_floor) + lines * leading
        with pen.layer(opacity=motion.tween(time, 0, 1, 0.26, delay=diagram.letters + index * 0.028)):
            pen.text_on_path(month["label"], wedge(diagram, index, radius, inner_radius=1), "50%", text_anchor="middle")


def draw_notes(pen: Graphics, time: float):
    """The two campaigns, each along the spoke its first month begins at, and the year the small wheel turns into."""
    pen.fill(INK)
    pen.no_stroke()
    pen.text_style(CAPITALS, 16, font_weight=400, letter_spacing=1.9)
    for words, spoke, radius, delay in (("BULGARIA", -92.5, 106, 3.48), ("CRIMEA", 1.8, 344, 3.56)):
        along = shapes.ticks(1, start=f"{spoke}deg", inner_radius=0, radius=2 * radius, x=FIRST.x, y=HUBS)
        with pen.layer(opacity=motion.tween(time, 0, 1, 0.26, delay=delay)):
            pen.text_on_path(words, along, "50%", text_anchor="middle")
    pen.text_style(CAPITALS, SECOND.type_size, letter_spacing=0.4)
    with pen.layer(opacity=motion.tween(time, 0, 1, 0.26, delay=5.75)):
        pen.text_on_path("1856", wedge(SECOND, 5.5, 134, inner_radius=1), "50%", text_anchor="middle")


def draw_leader(pen: Graphics, time: float):
    """The dashed line from the end of the first year to the beginning of the second, broken for the words it meets."""
    march, april = MONTHS["1"][8], MONTHS["2"][9]
    start, end = (SECOND.x - rim(april), HUBS), (FIRST.x - rim(march), HUBS)
    course = Path.polygon([start, ((start[0] + end[0]) / 2, HUBS + 138), end], closed=False)
    drawn = motion.tween(time, 0, course.length(), 0.62, delay=LEADER, easing="quad-out")
    pen.stroke(INK)
    pen.stroke_width(1.1)
    for along in range(0, int(drawn), 12):
        (x, y, _), (end_x, end_y, _) = course.point_at_length(along), course.point_at_length(along + 7)
        if abs(math.dist((x, y), (SECOND.x, HUBS)) - SECOND.label_floor - 5) > 14:
            pen.line(x, y, end_x, end_y)


def draw_needle(pen: Graphics, diagram: Diagram, time: float):
    """A brass needle that reads the wheel once round, and the ring of the month it is passing."""
    start, end = diagram.needle
    if not start < time < end + 0.45:
        return
    turned = motion.clamp((time - start) / (end - start)) * 12
    months = MONTHS[diagram.year]
    pen.no_fill()
    pen.stroke_width(2.4)
    pen.stroke(FLASH)
    for index, month in enumerate(months):
        with pen.layer(opacity=max(0, 1 - abs(turned - index - 0.5) / 0.87)):
            pen.path(wedge(diagram, index, rim(month) + 10, gap=2, inner_radius=1))
    with pen.state(), pen.layer(opacity=min(1, (time - start) / 0.15, (end + 0.45 - time) / 0.45),
                                shadow=(1.5, 3, 5, "#3a2a2080")):
        pen.translate(diagram.x, HUBS)
        pen.rotate(math.tau * turned / 12)
        pen.no_stroke()
        pen.fill(BRASS)
        length = max(map(rim, months)) + 10
        pen.polygon([(-1.8, 34), (-1.8, 0), (-0.4, -length), (0.4, -length), (1.8, 0), (1.8, 34)])
        pen.circle(0, 0, 6)
        pen.circle(0, 34, 4)


def centred(words: str, x: float, y: float, classes: str, **declared):
    return text(words, classes=classes, position="absolute", left=x, top=y, translate_x="-50%", translate_y="-50%",
                white_space="nowrap", **declared)


def ruled(x: float, y: float, width: float, delay: float, ink: str = INK):
    return box(classes="ruled", position="absolute", left=x - width / 2, top=y, width=width, height=1, background=ink,
               transition_delay=delay)


def heading(diagram: Diagram, number: str, words: str):
    """A wheel's number and its year over a hairline, which come just before its wedges."""
    delay = diagram.begins - 0.35
    return [centred(number, diagram.x, 56, "numeral arrives", transition_delay=delay),
            centred(words, diagram.x, 94, "caption arrives", transition_delay=delay + 0.09),
            ruled(diagram.x, 110, 292, delay + 0.2, FAINT)]


def paper():
    """The sheet as it lies in the book: its tooth and its foxing, a light across it, the fold, the printed field."""
    blotches = [("#c9a68800", 0.62), ("#c9a68830", 0.76)]
    return [
        box(position="absolute", inset=0, background_blend_mode=["normal", "normal", "multiply", "multiply", "normal"],
            background=[
                linear_gradient("119deg", "#fff8e830", ("#fff8e800", 0.45), "#5a3f2a18"),
                fills.turbulence(*blotches, type="fractalNoise", base_frequency=0.02, num_octaves=4, seed=91),
                radial_gradient(("#ffffff", 0.6), "#eadfca"),
                fills.turbulence("#f4f0e9", "#ffffff", type="fractalNoise", base_frequency=(0.25, 0.09), num_octaves=3),
                PAPER]),
        box(position="absolute", inset=22, background="#fffaf02e",
            box_shadow=[Shadow(0, 0, 0, 1, "#8a706038"), Shadow(0, 0, 0, 2.5, "#ffffff59")]),
        box(position="absolute", left=FOLD - 90, top=0, width=180, height=HEIGHT, background=linear_gradient(
            "to right", "#3a2a2000", ("#3a2a201a", 0.38), ("#3a2a2040", 0.492), ("#fffaf060", 0.508),
            ("#3a2a2014", 0.6), "#3a2a2000")),
        centred("ENGLAND AND HER SOLDIERS.", 770, 190, "verso", scale_x=-1),
    ]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STILL, duration=16, tags=("data", "history"))
def nightingale_coxcomb():
    clock = use_time()
    time = computed(lambda: min(clock(), STILL))        # nothing is drawn again once the sheet lies still

    def print_plate(pen: Graphics):
        draw_leader(pen, time())
        for diagram in (SECOND, FIRST):
            draw_wedges(pen, diagram, time())
            draw_letters(pen, diagram, time())
        draw_notes(pen, time())

    def read_round(pen: Graphics):
        for diagram in (FIRST, SECOND):
            draw_needle(pen, diagram, time())

    def typed(start: float, total: float):
        return lambda piece: enter(piece.index, time() - start, Move(), duration=0.04, total=total, count=piece.count)

    def written(piece):
        """The round hand, each line a fifth of a second behind the one above and two thirds of one from end to end."""
        x, y, *_ = piece.bounds
        return Move(opacity=motion.clamp((time() - LEGEND - 0.2 * (y // LEADING) - 0.62 * x / 700) / 0.05))

    west = SECOND.x - rim(MONTHS["2"][9])
    return box(
        paper(),
        canvas(print_plate, position="absolute", inset=0, scale_x=-1, opacity=0.08, filter="blur(1px)"),
        canvas(print_plate, position="absolute", inset=0),
        centred("DIAGRAM of the CAUSES of MORTALITY", FOLD, 56, "title", move=typed(0, 0.62)),
        centred("in the ARMY in the EAST.", FOLD, 98, "subtitle", move=typed(0.9, 0.34)),
        ruled(FOLD, 119, 368, 1.12), ruled(FOLD, 123, 368, 1.12),
        heading(FIRST, "1.", "APRIL 1854 to MARCH 1855."),
        heading(SECOND, "2.", "APRIL 1855 to MARCH 1856."),
        text((DATA / "legend.txt").read_text(encoding="utf-8").strip(), classes="legend", move=written,
             position="absolute", left=west, top=616, width=890 - west),
        text("Harrison & Sons, St. Martin's Lane.", classes="imprint arrives", position="absolute", right=62, bottom=44,
             transition_delay=IMPRINT),
        canvas(read_round, position="absolute", inset=0),
        stylesheet=STYLESHEET)
