"""One body, or its letters: two published moves, run by the letters in turn, by all of them at once, and by the word as one thing.

The tables are animate.css's, rubberBand and jello, stop for stop, crossed from one to the next with CSS's ease.
"""

from math import radians

from sigil import Gradient, glyphs, kit, motion
from sigil.elements import box, text
from sigil.plot import dots
from sigil.signals import Readable, computed

from moving_type.drawing import FACE, FAINT, INK, PAINT, RATE, lettering, looped

# When, then how wide, how tall and how many degrees leant both ways.
RUBBER_BAND = [(0, (1, 1, 0)), (0.3, (1.25, 0.75, 0)), (0.4, (0.75, 1.25, 0)), (0.5, (1.15, 0.85, 0)),
               (0.65, (0.95, 1.05, 0)), (0.75, (1.05, 0.95, 0)), (1, (1, 1, 0))]
JELLO = [(0, (1, 1, 0)), (0.111, (1, 1, 0)), *((0.111 * step, (1, 1, -12.5 * (-0.5) ** (step - 2)))
                                              for step in range(2, 9)), (1, (1, 1, 0))]
RUBBER, SHEAR = motion.keyframes(RUBBER_BAND, "ease"), motion.keyframes(JELLO, "ease")
EACH = 0.062                                    # seconds from one letter to the next
ROUND = 60
COLUMN = (1360 - 40) / 3
# What the letters are painted with. A tint multiplies, so it can take the pale down to ink at rest and let it out in a letter under strain.
FACE_PAINT = Gradient.linear(0, 0, 0, 90, [("#c2bba9", 0), (PAINT, 0.6), ("#6b665a", 1)])
RESTING = 0.13, 0.13, 0.12


def tint(wide: float, tall: float, lean: float) -> tuple[float, ...]:
    strain = min(max(abs(wide - 1), abs(tall - 1)) / 0.25 + abs(lean) / 12.5, 1)
    return motion.lerp(RESTING, (1, 1, 1), strain)


def word(said: str, size: float, table, frame: Readable[int], way: str):
    """The word in its pose over its outline at rest. As one body it is the element that is scaled and leant, and otherwise each letter."""
    line = lettering(said, size)
    time = computed(lambda: frame() / RATE)

    def posed(piece: glyphs.Piece) -> dict:
        wide, tall, lean = table(time() - (EACH * piece.index if way == "turn" else 0))
        shape = glyphs.Move() if way == "body" else glyphs.Move(scale=(wide, tall), skew_x=radians(lean), skew_y=radians(lean))
        return dict(move=shape, tint=tint(wide, tall, lean), transform_origin="baseline")
    body = computed(lambda: table(time()) if way == "body" else (1, 1, 0))
    part = lambda at: computed(lambda: body()[at])
    degrees = computed(lambda: f"{body()[2]}deg")
    return box(
        text(said, color="transparent", text_stroke=(0.9, FAINT), font_size=size, **FACE),
        text(said, color=FACE_PAINT, move=posed, font_size=size, **FACE, position="absolute", left=0, top=0,
             scale_x=part(0), scale_y=part(1), skew_x=degrees, skew_y=degrees, transform_origin=f"50% {line.baseline}px"),
        position="relative")


WAYS = {"turn": ("Letters in turn", f"table(time - {EACH} * piece.index)"), "together": ("Letters at once", "table(time)"), "body": ("One body", "text(…, scale_x=…, skew_x=…)")}
PULLED = "The pull runs through the word.", "Each is pulled about its own middle, and the room between them is not.", "The room between them is pulled too: nothing touches."
LEANT = "The lean runs through the word.", "Each leans where it stands, and the line stays level.", "The line itself leans: what was level climbs."


def chart(name: str, table: list, value, frame: Readable[int], ticks: tuple, written=None):
    stops = [at for at, _ in table]
    now = computed(lambda: motion.clamp(frame() / RATE))
    return kit.figure(
        kit.chart(value, dots([(at, value(at)) for at in stops], radius=2.6, fill=INK), x=(0, 1), y=(min(ticks) * 1.2 if min(ticks) < 0 else 0.68, max(ticks) * 1.2 if min(ticks) < 0 else 1.32),
                  at=now, x_ticks={at: f"{at * 100:.0f}%" for at in stops}, y_ticks=ticks, y_tick_format=written, height=112),
        label=name)


def section(film: Readable[int]):
    band, jello = looped(film, ROUND, 12), looped(film, ROUND, 5)

    def row(said: str, size: float, table, frame, captions):
        return kit.comparison(
            kit.figure(kit.well(word(said, size, table, frame, way), height=150, padding=0), label=label, code=code, caption=caption)
            for (way, (label, code)), caption in zip(WAYS.items(), captions))
    return kit.section(
        "One body, or its letters",
        kit.section("rubberBand", row("AIRSHIP", 82, RUBBER, band, PULLED), minor=True, note="Seven stops on two scales, in one second."),
        kit.section("jello", row("COME TAKE A", 54, SHEAR, jello, LEANT), minor=True, note="A lean on both axes at once, half as far each time."),
        kit.comparison(
            chart("rubberBand, how wide", RUBBER_BAND, lambda at: RUBBER(at)[0], band, (0.75, 1, 1.25)),
            chart("rubberBand, how tall", RUBBER_BAND, lambda at: RUBBER(at)[1], band, (0.75, 1, 1.25)),
            chart("jello, degrees leant", JELLO, lambda at: SHEAR(at)[2], jello, (-12.5, 0, 12.5))),
        index=6, note="animate.css’s tables, stop for stop. The outline is the word at rest, and a letter goes from ink to pale as it is pulled out of shape.",
        code='tint=…, transform_origin="baseline"', gap=18)
