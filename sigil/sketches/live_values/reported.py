"""What is told by the clock and not by a lever: the volts at three relays twice a second, and a wire that the day lengthens."""

from math import cos, pi

from sigil import Graphics, kit, use_frame, use_time
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.motion import stagger, tween
from sigil.signals import Readable, computed, signal

from live_values.works import DROPS, TRACKS, Works

INK, RED, ASH, HAIR, SKY, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "sky", "cell"))

# A wire of steel through a day that is made up: its length is worked out from the temperature, and that from two hours and what they have.
YARDS, STEEL, CUT_AT = 700, 11.7e-6, 14         # how long it is, what a degree adds to each inch of it, and the degrees it was cut to length at
COLDEST, WARMEST = (4.5, 7.0), (15.0, 31.0)     # the hour and the degrees
TAKEN_UP, LET_OUT = 3.0, -1.5                   # the inches past which an adjuster in the box is wound one way or the other

STYLESHEET = [
    rule(".volts", font_size=44, font_weight=700, letter_spacing=-1.6, line_height="44px"),
    rule(".reading-cell", border_top=(2, "solid", INK), padding_top=10, gap=8, flex_grow=1, flex_basis=0),
]


def reading(works: Works, name: str, painted: Readable[int]) -> Element:
    """The volts at one relay. What it was told as it was before it does not paint, and how often it has painted is said beside it."""
    volts, holds = works.read[name], works.relay[name]
    return box(
        row(text(f"Relay {name}", font_weight=700, font_size=12), text(TRACKS[name], font_size=11, color=ASH), justify_content="space-between", align_items="baseline"),
        row(text(computed(lambda: volts()), classes="volts"), text("volts", font_size=12, color=ASH), gap=8, align_items="baseline"),
        kit.meter(computed(lambda: float(volts()) / 1.6), bar=computed(lambda: INK if holds() else RED)),
        row(text(computed(lambda: "holds" if holds() else "has dropped"), font_size=11.5, font_weight=600, color=computed(lambda: INK if holds() else RED)),
            text(computed(lambda: f"painted {painted()}\N{MULTIPLICATION SIGN}"), font_family=kit.MONO, font_size=10.5, color=ASH), justify_content="space-between"),
        classes="reading-cell",
    )


def readings(works: Works) -> Element:
    counts = {name: signal(0) for name in TRACKS}

    def counter(name: str) -> Element:
        """A drawing that reads what the text does, and so runs as often. It draws the last of the reading as a point on a line."""
        ran = [0]
        seen: list[float] = []

        def draw(pen: Graphics):
            value = float(works.read[name]())
            ran[0] += 1
            seen.append(value)
            y = lambda level: 3 + (pen.height - 6) * (1 - level / 1.4)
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

    return row(*(box(reading(works, name, counts[name]), counter(name), gap=8, flex_grow=1, flex_basis=0) for name in TRACKS), gap=20)


def temperature(hour: float) -> float:
    """The degrees of the air through the day: coldest at half past four, warmest at three, and half a cosine from the one to the other."""
    since = (hour - COLDEST[0]) % 24
    warming = WARMEST[0] - COLDEST[0]
    share = since / warming if since < warming else 1 - (since - warming) / (24 - warming)
    return COLDEST[1] + (WARMEST[1] - COLDEST[1]) * (1 - cos(pi * share)) / 2


def day() -> Element:
    """48 half hours, each a bar from nought up or down, which come up one after the other. One tween and one stagger, written once."""
    time = use_time()
    inch, zero = 24.0, 122.0            # how tall one is, and how far down the wire is as long as it was cut

    def bar(index: int) -> Element:
        grown = computed(lambda: tween(time(), 0.02, 1, 0.7, stagger(index, 0.02, start=0.2), "cubic-out"))
        value = LONGER[index]
        return box(position="absolute", left=f"{100 * index / 48:.3f}%", width=f"{100 / 48 - 0.35:.3f}%", top=zero - inch * max(value, 0), height=max(inch * abs(value), 0.5),
                   background=RED if needs(value) else INK, transform_origin="50% 100%" if value > 0 else "50% 0%", scale_y=grown)

    def level(value: float, words: str) -> list[Element]:
        y = zero - inch * value
        return [box(position="absolute", left=0, right=0, top=y, height=1, background=RED if value else INK),
                text(words, position="absolute", **({"right": 0} if value else {"left": 0}), top=y - 16 if value >= 0 else y + 4, font_size=10.5, color=RED if value else INK, font_weight=600)]

    return box(
        box(*(bar(index) for index in range(48)), *level(TAKEN_UP, f"+{TAKEN_UP:g} in: the arm comes up too little"), *level(0, f"as cut, at {CUT_AT} \N{DEGREE SIGN}C"),
            *level(LET_OUT, f"\N{MINUS SIGN}{-LET_OUT:g} in: the wire alone may draw the arm up"), position="relative", height=zero - inch * LET_OUT + 22),
        row(*(text(f"{hour:02}:00  {temperature(hour):.0f} \N{DEGREE SIGN}C", font_family=kit.MONO, font_size=10, color=ASH) for hour in (0, 6, 12, 18, 24)), justify_content="space-between"),
        gap=6,
    )


def needs(value: float) -> bool:
    return value > TAKEN_UP or value < LET_OUT


def needing() -> int:
    return sum(map(needs, LONGER))


#: How much longer than it was cut the wire is, in inches, at each half hour.
LONGER = [round(YARDS * 36 * STEEL * (temperature(at / 2) - CUT_AT), 2) for at in range(48)]
