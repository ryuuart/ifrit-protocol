"""An instrument board: three readings reported at an instrument's cadence,
over a signal envelope whose 48 bars enter on one stagger.

Twice a second the board reports all three readings again. The tree is
handed the whole board every frame and paints again only what changed, so a
report leaves the well of COHERENCE, whose reading never moves, as it was.
The wells fade and rise one after another as the board opens, and the
envelope's bars grow in order.

EDIT THESE FIRST
  CADENCE — reports a second.
  report() — what each reading says at a report.
  ENVELOPE — the 48 samples the bars stand at.
"""

from math import sin

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, text
from sigil.motion import stagger, tween

CADENCE = 2
ENVELOPE = [0.26 + 0.52 * sin(index * 0.15 + 0.3) ** 2 + 0.13 * sin(index * 0.8) ** 2 for index in range(48)]
MINT, AMBER, SKY = "#8bd0bd", "#edbb83", "#92b4e4"
STYLESHEET = [
    kit.stylesheet(plain=True),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=24),
    rule(".well", border_radius=6),
    rule(".track", height=4, background=kit.PALETTE.cell),
    rule(".heading, .code", font_family="Menlo"),
    rule(".readout", font_size=46, letter_spacing=0.5, color=kit.PALETTE.figure),
]


def report(count: int):
    """The three readings at the count-th report: a name, a value out of 100, a remark and a colour."""
    return [
        ("RESONANCE", 72 + round(8 * sin(count * 0.5)), "Within the expected range", AMBER),
        ("COHERENCE", 94, "Stable across all channels", MINT),
        ("AMPLITUDE", 40 + round(14 * sin(count * 0.3)), "A gentle rise over baseline", SKY),
    ]


def instrument(name: str, value: int, detail: str, accent: str, *, time: float, delay: float):
    return kit.well(
        row(box(width=7, height=7, border_radius=3.5, background=accent), text(name, classes="label"),
            gap=8, align_items="center"),
        row(text(f"{value:02d}", classes="readout"), text("/ 100", classes="code"), gap=12, align_items="baseline"),
        kit.meter(value / 100, bar=accent),
        text(detail, classes="caption"),
        padding=23, gap=15, flex_grow=1, flex_basis=0,
        opacity=tween(time, 0, 1, 0.6, delay, "quad-out"),
        translate_y=tween(time, 12, 0, 0.6, delay, "cubic-out"),
    )


def envelope(time: float):
    bars = (
        box(height=124 * sample + 8, flex_grow=1, border_radius=3, background=MINT if index < 32 else AMBER,
            transform_origin=("50%", "100%"),
            scale_y=tween(time, 0.03, 1, 0.7, stagger(index, 0.01, start=0.2), "cubic-out"))
        for index, sample in enumerate(ENVELOPE)
    )
    return kit.well(
        row(box(text("Signal envelope", classes="heading"),
                text("A composed view of 48 observations", classes="caption"), gap=6),
            text("NORMALIZED  /  0—1", classes="code"), justify_content="space-between", align_items="center"),
        row(bars, height=136, gap=7, align_items="flex-end"),
        row((text(at, classes="code") for at in ("00:00", "00:24", "00:48")), justify_content="space-between"),
        padding=25, gap=22,
    )


@sketch(size=(1100, 680), capture_at=2.4)
class PythonInstrumentBoard:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET, font_family="system-ui", font_size=11)

    def draw(self):
        time = self.context.clock.time
        readings = report(int(time * CADENCE + 1e-9))
        self.tree.render(kit.stage(
            row((instrument(*reading, time=time, delay=stagger(index, 0.1)) for index, reading in enumerate(readings)),
                gap=18),
            envelope(time),
            title="A quiet instrument",
            subtitle="Three readings reported twice a second / a signal envelope entering on one stagger",
            footer="kit.well · kit.meter · motion.stagger · motion.tween",
            ruled=True,
        ))
        return self.tree
