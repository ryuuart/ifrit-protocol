"""Live values: one slow wave, followed by a dial, a meter, a peak lamp, a row of steps and three shaped tracks.

The page is described once. ``update`` writes one number, and every mark
reads it through a function of its own: a range with a tremble turns the
needle, a clamp fills the meter, a ramp lights the lamp, thresholds light
the steps, and a fold, a swell and an overshoot carry the pucks.

EDIT THESE FIRST
  RATE, source: how fast the number swings, and between what.
  SWEEP: the needle's travel, in degrees either side of straight up.
  SEGMENTS: how many steps the row has.
  TRACKS: a name and a function of the level for each track, 0 its left end and 1 its right.
"""

from math import radians

from sigil import sketch
from sigil.elements import box, row, rule, text
from sigil.motion import clamp, ease, lerp, noise, ping_pong, remap, sine
from sigil.signals import computed, signal

RATE = 0.17  # swings a second
SWEEP = (-135, 135)
SEGMENTS = 12
TRACKS = {
    "FOLD · ALTERNATE": lambda level: ping_pong(level, 0.5),
    "COSINE · ENVELOPE": lambda level: sine(level, 0, 1, phase=-0.25),
    "OVERSHOOT · EASE": ease("back-out"),
}

DIAL, METER, PUCK = 360, 520, 22

FACE, INK, QUIET = "#1b1f24", "#eceae4", "#8b929b"
NEEDLE, SIGNAL, PEAK = "#ff6a3d", "#7fd1ae", "#ff4d4d"

STYLESHEET = [
    rule(":root", padding=(40, 72), gap=32, background="#101214", color=INK, font_family="Helvetica"),
    rule(".label", font_family="Menlo, SF Mono, monospace", font_size=12, letter_spacing=2, color=QUIET),
    rule(".dial", width=DIAL, height=DIAL, border_radius=DIAL / 2, background=FACE, position="relative"),
    rule(".spoke", position="absolute", inset=0, align_items="center"),
    rule(".meter", width=METER, height=18, border_radius=3, background=FACE),
    rule(".track", width=METER, height=PUCK, position="relative"),
    rule(".rail", position="absolute", top=PUCK / 2, width=METER, height=1, background="#343b44"),
    rule(".puck", position="absolute", width=PUCK, height=PUCK, border_radius=6, background=NEEDLE),
]


def source(time):
    """The one number every mark reads, from empty at 0 to full at 1."""
    return sine(time, 0.04, 0.96, frequency=RATE, phase=0.6)


def label(words, **declared):
    return text(words, classes="label", **declared)


def spoke(mark, angle, **declared):
    """A mark at the top of a layer as large as the dial, turned about the dial's centre by an angle in radians."""
    return box(mark, classes="spoke", rotate=angle, **declared)


def tick(step):
    width, height = (3, 26) if step % 5 == 0 else (2, 14)
    return box(width=width, height=height, border_radius=1, background=PEAK if step >= 8 else INK)


def dial(level):
    trembling = computed(lambda: radians(lerp(*SWEEP, level()) + noise(level(), -1.6, 1.6, frequency=9, seed=4)))
    return box(
        (spoke(tick(step), radians(lerp(*SWEEP, step / 10))) for step in range(11)),
        spoke(box(width=4, height=DIAL / 2 - 30, border_radius=2, background=NEEDLE), trembling, padding_top=30),
        box(width=22, height=22, border_radius=11, background=INK, position="absolute", inset=0, margin="auto"),
        classes="dial",
    )


def meter(level):
    """A bar as long as the level, beside a lamp that comes on near the top of the range."""
    return row(
        box(box(height=18, border_radius=3, background=SIGNAL, transform_origin="left",
                scale_x=computed(lambda: clamp(level()))), classes="meter"),
        box(width=18, height=18, border_radius=9, background=PEAK,
            opacity=computed(lambda: clamp(remap(level(), 0.8, 0.86, 0, 1)))),
        gap=16,
    )


def steps(level):
    """A row of segments, each lit once the level is past its middle."""
    def segment(index):
        return box(width=METER / SEGMENTS - 6, height=30, border_radius=2,
                   background=PEAK if index >= SEGMENTS - 2 else SIGNAL,
                   opacity=computed(lambda: 1 if level() * SEGMENTS >= index + 0.5 else 0.12))

    return row(map(segment, range(SEGMENTS)), gap=6)


def track(name, shape, level):
    """A puck carried along a rail by one function of the level."""
    puck = box(classes="puck", translate_x=computed(lambda: (METER - PUCK) * shape(level())))
    return box(label(name, font_size=10), box(box(classes="rail"), puck, classes="track"), gap=6)


@sketch(size=(1280, 720), capture_at=3.4)
class PythonBindings:
    def setup(self):
        self.level = level = signal(source(0))
        return box(
            box(text("LIVE VALUES", font_size=40, letter_spacing=6), label("SIGNAL → COMPUTED → PROPERTY"), gap=8),
            row(
                dial(level),
                box(
                    box(label("METER · RANGE · CLAMP"), meter(level), gap=12),
                    box(label("STEPPED · TWELVE SEGMENTS"), steps(level), gap=12),
                    box((track(name, shape, level) for name, shape in TRACKS.items()), gap=12),
                    box(label(f"ONE SOURCE · OSCILLATOR {RATE} HZ"),
                        text("Every mark reads the same live number.", font_size=22), gap=12),
                    gap=42,
                ),
                gap=72, align_items="center",
            ),
            stylesheet=STYLESHEET,
        )

    def update(self):
        self.level.set(source(self.context.clock.time))
