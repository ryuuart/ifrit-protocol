"""How far apart: the same company of 5, of 12 and of 40, by the time between two and by the time for all."""

from math import ceil

from sigil import Graphics, kit, motion
from sigil.elements import box, canvas, text
from sigil.signals import computed

from entrances.drawing import ASH, CURVE, INK, LASTS, RATE, STILL, WARM, bar, doll, filled, present, stroked, words

SIZES = {5: "principals", 12: "a jury", 40: "a chorus"}
WAYS = {"each": dict(each="60ms"), "total": dict(total="0.6s")}

WIDE = 406
LADDER, STANDS, COUNTED = 104, 40, 40            # how high the ladder is, the company under it, and the count of each frame
SPAN = 40 * 0.06 + LASTS                        # seconds: all six are on one axis
SECOND = (WIDE - 4) / SPAN
MOST = 4                                        # of them on one frame, at the most
AT = 0.4                                        # seconds, in the still
LEAVE = SPAN + 0.1                              # when they go again, the last on first
ROUND = LEAVE + 1.6
DEEP = LADDER + STANDS + 8 + COUNTED


def delays(count: int, way: str) -> list[float]:
    return [motion.stagger(place, count=count, **WAYS[way]) for place in range(count)]


def frames(cues: list[float]) -> list[int]:
    """How many are first seen on each frame. One that sets out between two frames is seen on the later."""
    counted = [0] * (ceil(max(cues) * RATE - 1e-6) + 1)
    for cue in cues:
        counted[ceil(cue * RATE - 1e-6)] += 1
    return counted


def spread(count: int, way: str):
    cues = delays(count, way)
    counted, step = frames(cues), LADDER / count

    def draw(pen: Graphics):
        for place, cue in enumerate(cues):
            foot = step * (place + 1)
            bar(pen, SECOND * cue, foot - min(0.15 * step, 1.5), SECOND * LASTS, step - min(0.3 * step, 3), CURVE)
        foot = DEEP
        for frame, together in enumerate(counted):
            filled(pen, INK if together < 2 else ASH)
            for one in range(together):
                pen.rect(SECOND * frame / RATE + 0.6, foot - 1 - (COUNTED - 6) / MOST * (one + 1), SECOND / RATE - 1.4, (COUNTED - 6) / MOST - 1)
        stroked(pen, INK, 1)
        pen.line(0, LADDER + STANDS + 0.5, WIDE, LADDER + STANDS + 0.5)
        pen.line(0, foot, WIDE, foot)
        for frame in range(int(SPAN * RATE) + 1):
            pen.line(SECOND * frame / RATE, foot, SECOND * frame / RATE, foot + (6 if frame % RATE == 0 else 3))
            if frame % RATE == 0:
                words(pen, f"{frame // RATE} s", SECOND * frame / RATE + 3, foot + 13, 9.5, ASH)
    return draw


def section(time):
    now = computed(lambda: (time() - STILL + AT) % ROUND)

    def line(pen: Graphics):
        x = SECOND * min(now(), SPAN)
        stroked(pen, WARM, 1.4)
        pen.line(x, -2, x, LADDER)
        pen.line(x, DEEP - COUNTED + 4, x, DEEP)

    def one(count: int, way: str):
        cues = delays(count, way)
        counted, gap = frames(cues), cues[1] - cues[0]
        together = sorted({each for each in counted if each})
        many = f"{together[0]}" if len(together) == 1 else f"{together[0]} to {together[-1]}"
        facts = (("Apart", f"{1000 * gap:.0f} ms"), ("Last sets out", f"{cues[-1]:.2f} s"), ("All on", f"{cues[-1] + LASTS:.2f} s"), ("On a frame", many))

        def company(pen: Graphics):
            for place, cue in enumerate(cues):
                doll(pen, WIDE / count * (place + 0.5), LADDER + STANDS, 24 * present(now(), cue, cues[-1], LEAVE))
        return box(
            box(canvas(company, position="absolute", inset=0), canvas(spread(count, way), position="absolute", inset=0), canvas(line, position="absolute", inset=0), position="relative", height=DEEP + 16),
            box(*(box(text(name, classes="caption"), text(value, font_size=14, font_weight=700, font_variant_numeric="tabular-nums")) for name, value in facts), display="grid", grid_template_columns="repeat(4, 1fr)"), gap=6)

    heads = [box(text(f"{count}", font_size=22, font_weight=700, letter_spacing="-0.02em"), text(says, font_size=12, color=ASH), flex_direction="row", align_items="baseline", gap=7) for count, says in SIZES.items()]
    lines = []
    for way, says in (("each", "The time between two. More of them take longer."), ("total", "The time from the first to the last. More of them are closer.")):
        code = ", ".join(f'{word}="{value}"' for word, value in WAYS[way].items())
        lines += [box(text(code, font_family=kit.MONO, font_size=11, font_weight=700), text(says, classes="caption"), gap=5), *(one(count, way) for count in SIZES)]
    return box(box(), *heads, *lines, display="grid", grid_template_columns=f"minmax(0px, 1fr) repeat(3, {WIDE}px)", column_gap=20, row_gap=16)
