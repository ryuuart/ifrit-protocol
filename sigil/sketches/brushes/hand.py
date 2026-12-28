"""What the hand does against what it drives: five things a pen can be told, and the nine settings of a brush that may answer."""

from dataclasses import replace
from math import pi, tau

import numpy as np

from sigil import Graphics, Path, brush, kit, shapes
from sigil.brush import Brush, Drive
from sigil.elements import Element, box, canvas, text
from sigil.motion import smoothstep
from sigil.signals import computed

from brushes.tools import BROWN, GREEN, PETROL, SOOT, VERMILION

ALONG = np.linspace(0, 1, 60)
SWELL = np.sin(ALONG * pi)
UPRIGHT = -pi / 2                               # the way a pen leans that leans away from who holds it

#: One brush for all of the crossing: a small chisel that strays a little, so that there is something for every setting to change.
PLAIN = Brush(size=22, tip=Path.rounded_rect(-0.5, -0.5, 1, 1, 0.15), dab=0.5, spacing=0.3, scatter=0.12, offset=0.7, count=2,
              density=0.9, flow=0.6, roundness=0.4, rotate="-35deg", follow=False)

#: What each setting goes through while the hand goes from the one end of what it does to the other.
RANGE = {
    "size": (0.12, 1.5), "dab": (0.25, 1.7), "spacing": (0.35, 5), "offset": (0, 1), "scatter": (0, 5),
    "density": (0.04, 1), "flow": (0.06, 1.4), "roundness": (0.2, 2.5), "rotate": (0, pi),
}

#: Slow at both ends and quick in the middle: when the hand was at each place, in seconds.
CLOCK = np.concatenate([[0], np.cumsum(1 / (0.12 + SWELL[1:] ** 2))])
CLOCK = CLOCK / CLOCK[-1] * 0.6

HANDS = {
    "pressure": ("How hard it presses", dict(pressure=SWELL), SWELL, (0, 1)),
    "tilt": ("How far it lies down", dict(tilt=ALONG), ALONG, (0, 1)),
    "twist": ("How the barrel is turned", dict(twist=ALONG * tau), ALONG, (0, tau)),
    "azimuth": ("Which way it leans", dict(azimuth=(ALONG - 0.5) * pi), ALONG, (-pi / 2, pi / 2)),
    "speed": ("How fast it goes", dict(time=CLOCK), None, (0, 640)),
}
KNOWN = {
    ("pressure", "size"): "a brush pen", ("pressure", "density"): "a stick of charcoal", ("tilt", "roundness"): "the side of a lead",
    ("twist", "rotate"): "a turned nib", ("azimuth", "offset"): "a leaning pen", ("speed", "flow"): "a quick wet brush",
    ("speed", "spacing"): "a dotting wheel", ("tilt", "size"): "a stick laid down", ("tilt", "scatter"): "a tilted airbrush",
}
WIDE, HIGH, FIRST = 128, 78, 200
LINE = shapes.curve([(10, 46), (40, 32), (86, 52), (118, 36)])


def answering(hand: str, setting: str) -> Brush:
    """The plain brush with one setting that answers one thing the hand does."""
    return replace(PLAIN, **{f"{setting}_by": Drive(hand, RANGE[setting], over=HANDS[hand][3])})


def told(hand: str) -> np.ndarray:
    """What the hand did as a share of what it can, along the stroke."""
    _, _, shape, over = HANDS[hand]
    if shape is not None:
        return shape
    # A width driven by the speed alone answers what speed the brush worked out from the time.
    asked = brush.dabs(LINE, Brush(size=1, spacing="2px", size_by=Drive("speed", (0, 1), over=over)), time=CLOCK)
    return np.interp(ALONG, np.linspace(0, 1, len(asked.scale)), asked.scale[:, 0])


def curve_of(hand: str) -> Element:
    def draw(pen: Graphics):
        level = told(hand)
        pen.stroke(kit.PALETTE.ash)
        pen.stroke_width(0.75)
        pen.line(0, pen.height - 1, pen.width, pen.height - 1)
        pen.stroke(kit.PALETTE.warm)
        pen.stroke_width(2)
        pen.no_fill()
        pen.path(Path.polygon(np.stack([ALONG * (pen.width - 2) + 1, (pen.height - 3) * (1 - level) + 1], 1), closed=False))
    return canvas(draw, width=170, height=26)


def crossing() -> Element:
    """Every hand by every setting: one brush, one line, one ink, and one word another in each."""
    def draw(pen: Graphics):
        for row, (hand, (_, given, _, _)) in enumerate(HANDS.items()):
            for column, setting in enumerate(RANGE):
                at = (1, 0, 0, 1, column * WIDE, row * HIGH)
                ink = VERMILION if (hand, setting) in KNOWN else SOOT
                brush.paint(pen, LINE.transformed(at), answering(hand, setting), color=ink, seed=2, **{"azimuth": UPRIGHT, **given})

    names = [text(KNOWN.get((hand, setting), ""), classes="caption", padding=(HIGH - 15, 0, 0, 10), height=HIGH, color=kit.PALETTE.warm)
             for hand in HANDS for setting in RANGE]
    heads = [box(text(name, classes="label"), text(f"{low:g} to {high:.3g}", classes="caption"), gap=1, padding=(0, 0, 6, 10)) for name, (low, high) in RANGE.items()]
    sides = [box(text(f'{number}  "{hand}"', classes="label"), text(said, classes="caption"), curve_of(hand), gap=3, height=HIGH)
             for number, (hand, (said, *_)) in enumerate(HANDS.items(), 1)]
    return box(
        box(box(width=FIRST), *heads, display="grid", grid_template_columns=f"{FIRST}px repeat({len(RANGE)}, {WIDE}px)"),
        box(box(sides, width=FIRST),
            box(canvas(draw, width=WIDE * len(RANGE), height=HIGH * len(HANDS), position="absolute", left=0, top=0),
                box(names, display="grid", grid_template_columns=f"repeat({len(RANGE)}, {WIDE}px)"), position="relative"),
            flex_direction="row"))


# The four hands once more, as long as an arm: each in the setting that a real tool has for it.

LONG = 1360 / 4 - 18
WAVE = shapes.curve([(22 + (LONG - 44) * step / 12, 56 + 11 * np.sin(step / 12 * tau * 1.5)) for step in range(13)])
UNEVEN = Drive("random", (0.9, 1.1))
LANES = {
    "Pressure": ("size_by=Drive(\"pressure\", (0.1, 1.1))", PETROL, dict(pressure=SWELL),
                 lambda: Brush(size=34, spacing="1.6px", flow=0.8, size_by=(Drive("pressure", (0.1, 1.1)), UNEVEN))),
    "Tilt, and the way it leans": ("roundness_by=Drive(\"tilt\"), offset_by=Drive(\"tilt\"), rotate_by=Drive(\"azimuth\")", VERMILION,
             dict(tilt=0.15 + 0.85 * SWELL, azimuth=(ALONG - 0.5) * pi),
             lambda: Brush(size=30, spacing="5px", flow=0.55, roundness=0.18, follow=False, offset=0.55, roundness_by=Drive("tilt", (0.7, 2.8)),
                           offset_by=Drive("tilt"), size_by=UNEVEN, rotate_by=Drive("azimuth", (-pi / 2, pi / 2), over=(-pi / 2, pi / 2)))),
    "The barrel": ("rotate_by=Drive(\"twist\")", GREEN, dict(twist=(0, 2 * tau)),
                   lambda: Brush(size=36, spacing="5px", flow=0.6, roundness=0.10, follow=False, size_by=UNEVEN,
                                 rotate_by=Drive("twist", (0, 2 * tau), over=(0, 2 * tau)))),
    "Speed": ("flow_by=Drive(\"speed\"), density_by=Drive(\"speed\")", BROWN, dict(time=CLOCK * 2),
              lambda: Brush(size=40, dab=0.075, spacing="1.2px", count=22, scatter=0.5, scatter_over="area", flow=0.8,
                            dab_by=Drive("random", (0.5, 1.4)), flow_by=Drive("speed", (1, 0.3), over=(0, 1500)),
                            density_by=Drive("speed", (1, 0.12), over=(0, 1500)))),
}


def lanes(time) -> Element:
    written = computed(lambda: float(smoothstep(0, 5, time() % 8.5)))

    def lane(name: str) -> Element:
        said, ink, given, call = LANES[name]
        made = call()
        return kit.figure(kit.well(lambda pen: brush.paint(pen, WAVE, made, color=ink, end=written(), seed=5, **given), height=112, padding=0, background="#f3ecdb"),
                          label=name, code=said)
    return kit.comparison([lane(name) for name in LANES], columns=4)


def part(time) -> Element:
    return box(lanes(time), crossing(), gap=26)
