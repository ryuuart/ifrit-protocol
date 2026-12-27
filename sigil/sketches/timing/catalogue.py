"""Every curve and every wave there is in ``sigil.motion``, each under the words that make it."""

from collections.abc import Callable

import numpy as np

from sigil import Graphics, kit
from sigil.elements import box, canvas, grid, row, text
from sigil.motion import (EASINGS, clamp, decay, ease, envelope, hold, keyframes, lerp, loop, noise, ping_pong, random, random_item, remap, sawtooth, sine,
                          smoothstep, spring, square, step_index, triangle)
from sigil.signals import computed

from timing.drawing import ASH, INK, RULE, WARM, stroked, through

FAMILIES = [name[:-3] for name in EASINGS if name.endswith("-in") and f"{name[:-3]}-in-out" in EASINGS and name != "ease-in"]
STOCK = [name for name in EASINGS if name.rsplit("-in", 1)[0].removesuffix("-out") not in FAMILIES]
WRITTEN = ["cubic-bezier(.3, 1.6, .6, 1)", "steps(4)", "steps(4, jump-none)", "steps(4, jump-both)", "linear(0, .25 75%, 1)"]
FRAMES = keyframes([(0, 0), (0.6, 1, "ease-out"), (1.2, 0.4), (2, 1, "back-out")])          # the easing is of the stretch that arrives there
KEYED = 'keyframes([(0, 0), (0.6, 1, "ease-out"), …])' 
NOTES = 0, 0.4, 0.7, 1

# Of the seconds, two of them.
WAVES: list[Callable[[float], float]] = [
    lambda t: spring(t, 0, 1, damping=9),
    lambda t: FRAMES(t),
    lambda t: sine(t, 0, 1),
    lambda t: triangle(t, 0, 1),
    lambda t: sawtooth(t, 0, 1),
    lambda t: square(t, 0, 1),
    lambda t: square(t, 0, 1, duty=0.2),
    lambda t: sine(t, 0, 1, phase=-0.25),
    lambda t: loop(t, 0.5),
    lambda t: ping_pong(t, 1),
    lambda t: hold(t, frequency=4),
    lambda t: step_index(t, frequency=4),
    lambda t: envelope(t, 1, attack=0.4, release=0.8),
    lambda t: envelope(t, decay=2, sustain=0, easing="sine-in"),
    lambda t: sine(t, frequency=6) * envelope(t, 1, attack=1),
    lambda t: decay(t, 0.4),
    lambda t: random(step_index(t, frequency=8)),
    lambda t: random_item(int(t * 8), NOTES),
    lambda t: noise(t, 0, 1, frequency=4),
    lambda t: noise(t, 0, 1, num_octaves=4),
    lambda t: clamp(t, 0.5, 1.5),
    lambda t: remap(t, 0, 2, 1, -1),
    lambda t: smoothstep(0.5, 1.5, t),
    lambda t: lerp(-1, 1, t / 2),
]
CURVE, WAVE, HIGH = 108, 152, 52                # how wide the plot of the one and of the other is, and how high both
LASTS = 4.0                                     # seconds the dots take to cross


ENDS = {"-in-out": (ASH, (4, 2.5)), "-in": (ASH, ()), "-out": (INK, ())}      # how each end of a family is drawn


def plotted(name, curves, spans: float, now, wide: float):
    """Some curves, each with its ink and its dashes, over one another in a range that holds all of them, under their words, with how far they go past their ends."""
    at = np.linspace(0, 1, 641).tolist()
    values = [[float(curve(share * spans)) for share in at] for curve, *_ in curves]
    low, high = min(0.0, *map(min, values)), max(1.0, *map(max, values))
    y_of = lambda value: HIGH - (HIGH - 2) * (value - low) / (high - low) - 1

    def still(pen: Graphics):
        stroked(pen, RULE, 1)
        for level in (0, 1):
            pen.line(0, y_of(level), wide, y_of(level))
        for lane, (_, ink, dash) in zip(values, curves):
            stroked(pen, ink, 1.5, dash)
            line = [(wide * share, y_of(value)) for share, value in zip(at, lane)]
            # An easing goes from 0 to 1, so one that is elsewhere at its first or its last moment is there by a jump.
            through(pen, [(0, y_of(0)), *line, (wide, y_of(1))] if spans == 1 else line)

    curve = curves[-1][0]
    mark = box(position="absolute", left=-3, top=-3, width=6, height=6, border_radius=3, background=WARM,
               translate_x=computed(lambda: wide * now()), translate_y=computed(lambda: y_of(float(curve(now() * spans)))))
    said = "" if high < 1.004 and low > -0.004 else f"{min(map(min, values)):.3g} to {max(map(max, values)):.3g}".replace("-", "−") if spans != 1 else f"past an end by {100 * max(high - 1, -low):.0f}%"
    code = dict(font_family=kit.MONO, font_size=9.5, line_height="12px")
    if isinstance(name, str):
        words_ = text(name, color=INK, **code)
    else:
        words_ = box(text(name[0], color=INK, font_weight=700, **code), row(*(text(end, color=ink, **code, border_width=(0, 0, 1, 0), border_style="dashed" if dash else "solid", border_color=ink if dash else "transparent") for end, (_, ink, dash) in zip(name[1:], curves)), gap=5))
    return box(box(words_, height=24, justify_content="flex-end"),
               box(canvas(still, position="absolute", inset=0), mark, position="relative", width=wide, height=HIGH), text(said, font_size=9.5, color=ASH, height=11), gap=5)


def shelf(time):
    """The easings, eleven to a row, and the functions of the seconds, eight to a row."""
    now = computed(lambda: loop(time(), LASTS))
    curves = [plotted(name, [(ease(name), INK, ())], 1, now, CURVE) for name in (*STOCK, *WRITTEN)]
    curves += [plotted((name, *ENDS), [(ease(name + end), *drawn) for end, drawn in ENDS.items()], 1, now, CURVE) for name in FAMILIES]
    waves = [plotted(KEYED if at == 1 else kit.source(wave), [(wave, INK, ())], 2, now, WAVE) for at, wave in enumerate(WAVES)]
    shelved = lambda parts, across, wide: grid(*parts, grid_template_columns=f"repeat({across}, {wide}px)", justify_content="space-between", row_gap=20)
    return shelved(curves, 11, CURVE), shelved(waves, 8, WAVE)
