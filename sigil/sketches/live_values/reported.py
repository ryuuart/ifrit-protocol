"""What is told by the clock and not by a lever: the volts at three relays twice a second, and a wire that the day lengthens."""

from math import cos, pi

from sigil import Graphics, kit, use_frame, use_time
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.motion import stagger, tween
from sigil.signals import Readable, computed, signal

from live_values.works import DROPS, Works

INK, RED, ASH, HAIR, SKY, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "sky", "cell"))
WHERE = {"A": "track circuit, Down", "B": "block, to Moss Road", "C": "track circuit, Up Branch"}
#: How far a wire of 700 yards is too long, in inches, at each half hour of a hot day; an adjuster in the box takes up what is over 3.
SLACK = [round(2.1 - 3.4 * cos(2 * pi * (at / 48 - 0.12)) + 0.35 * cos(2 * pi * at / 11), 2) for at in range(48)]
TAKEN_UP = 3.0

STYLESHEET = [
    rule(".volts", font_size=44, font_weight=700, letter_spacing=-1.6, line_height="44px"),
    rule(".reading-cell", border_top=(2, "solid", INK), padding_top=10, gap=8, flex_grow=1, flex_basis=0),
]


def reading(works: Works, name: str, painted: Readable[int]) -> Element:
    """The volts at one relay. What it was told as it was before it does not paint, and how often it has painted is said beside it."""
    volts, holds = works.read[name], works.relay[name]
    return box(
        row(text(f"Relay {name}", font_weight=700, font_size=12), text(WHERE[name], font_size=11, color=ASH), justify_content="space-between", align_items="baseline"),
        row(text(computed(lambda: volts()), classes="volts"), text("volts", font_size=12, color=ASH), gap=8, align_items="baseline"),
        kit.meter(computed(lambda: float(volts()) / 1.6), bar=computed(lambda: INK if holds() else RED)),
        row(text(computed(lambda: "holds" if holds() else "has dropped"), font_size=11.5, font_weight=600, color=computed(lambda: INK if holds() else RED)),
            text(computed(lambda: f"painted {painted()}\N{MULTIPLICATION SIGN}"), font_family=kit.MONO, font_size=10.5, color=ASH), justify_content="space-between"),
        classes="reading-cell",
    )


def readings(works: Works) -> Element:
    counts = {name: signal(0) for name in WHERE}

    def counter(name: str) -> Element:
        """A drawing that reads what the text does, and so runs as often. It draws the last of the reading as a point on a line."""
        ran = [0]
        seen: list[float] = []

        def draw(pen: Graphics):
            value = float(works.read[name]())
            ran[0] += 1
            seen.append(value)
            y = lambda level: pen.height * (1 - (level - 0.7) / 0.8)
            pen.stroke(HAIR)
            pen.stroke_width(1)
            pen.stroke_dasharray((3, 3))
            pen.line(0, y(DROPS), pen.width, y(DROPS))
            pen.stroke_dasharray(None)
            pen.no_stroke()
            step = pen.width / 16
            for place, level in enumerate(seen[-16:]):
                pen.fill(RED if level <= DROPS else INK)
                pen.circle(step * (place + 0.5), y(level), 2.2)

        # A drawing only reads, so how often it has run is told by the frame after.
        use_frame(lambda _: counts[name].set(ran[0]))
        return canvas(draw, height=44)

    return row(*(box(reading(works, name, counts[name]), counter(name), gap=8, flex_grow=1, flex_basis=0) for name in WHERE), gap=20)


def day() -> Element:
    """48 half hours, which come up one after the other. One tween and one stagger, written once."""
    time = use_time()
    most = max(SLACK)

    def bar(index: int) -> Element:
        grown = computed(lambda: tween(time(), 0.02, 1, 0.7, stagger(index, 0.02, start=0.2), "cubic-out"))
        value = SLACK[index]
        return box(height=8 + 112 * max(value, 0) / most, flex_grow=1, flex_basis=0, background=RED if value > TAKEN_UP else INK, transform_origin="50% 100%", scale_y=grown)

    level = 8 + 112 * TAKEN_UP / most
    return box(
        box(row(*(bar(index) for index in range(48)), height=124, gap=4, align_items="flex-end"),
            box(position="absolute", left=0, right=0, bottom=level, height=1, background=RED),
            text("3 in, and the adjuster is wound", position="absolute", right=0, bottom=level + 4, font_size=10.5, color=RED, font_weight=600), position="relative"),
        row(*(text(at, font_family=kit.MONO, font_size=10, color=ASH) for at in ("00:00", "12:00", "24:00")), justify_content="space-between"),
        gap=6,
    )


def needing() -> int:
    return sum(value > TAKEN_UP for value in SLACK)
