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

#: What each hand does along a stroke, as a share of what it can: no two of them move alike.
LEANED_ON = np.interp(ALONG, (0, 0.22, 0.45, 1), (0, 1, 0.85, 0))                             # pressed at once, and let go slowly
LAID_DOWN = smoothstep(0.12, 0.42, ALONG) * (1 - smoothstep(0.72, 0.95, ALONG))                # tilted down, along on the side, and up
ROLLED = 0.5 - 0.5 * np.cos(3 * pi * ALONG)                                                    # the barrel to and fro and to again
SWUNG = 0.5 + 0.5 * np.sin(tau * ALONG)                                                        # the wrist out, and in past the middle
UPRIGHT = -pi / 2                               # the way a pen leans that leans away from who holds it

#: One brush for all of the crossing: a small chisel that strays a little, so that there is something for every setting to change.
PLAIN = Brush(size=22, tip=Path.rounded_rect(-0.5, -0.5, 1, 1, 0.15), dab=0.5, spacing=0.3, scatter=0.12, offset=0.7, count=2,
              density=0.9, flow=0.6, roundness=0.4, rotate="-35deg", follow=False)

#: What each setting goes through while the hand goes from the one end of what it does to the other.
RANGE = {
    "size": (0.12, 1.5), "dab": (0.25, 1.7), "spacing": (0.35, 5), "offset": (0, 1), "scatter": (0, 5),
    "density": (0.04, 1), "flow": (0.06, 1.4), "roundness": (0.2, 2.5), "rotate": (0, tau),
}
DOWN = {("speed", "size"), ("speed", "density"), ("speed", "flow")}      # a quicker hand leaves less, so here the range is gone through backward

#: Slow, and quicker to the end, as a stroke is flicked away: when the hand was at each place, in seconds.
CLOCK = np.concatenate([[0], np.cumsum(1 / (0.10 + ALONG[1:] ** 1.6))])
CLOCK = CLOCK / CLOCK[-1] * 0.6

HANDS = {
    "pressure": ("How hard it presses: 0 to 1", dict(pressure=LEANED_ON), LEANED_ON, (0, 1)),
    "tilt": ("How far it lies down: 0 upright, 1 flat", dict(tilt=LAID_DOWN), LAID_DOWN, (0, 1)),
    "twist": ("How the barrel is turned: 0 to 360°", dict(twist=ROLLED * tau), ROLLED, (0, tau)),
    "azimuth": ("Which way it leans: −90° to 90°", dict(azimuth=(SWUNG - 0.5) * pi), SWUNG, (-pi / 2, pi / 2)),
    "speed": ("How fast it goes: 0 to 640 a second", dict(time=CLOCK), None, (0, 640)),
}
KNOWN = {
    ("pressure", "size"): "a brush pen", ("pressure", "density"): "a stick of charcoal", ("tilt", "roundness"): "the side of a lead",
    ("twist", "rotate"): "a turned nib", ("azimuth", "offset"): "a leaning pen", ("speed", "flow"): "a quick dry brush",
    ("speed", "size"): "a flooding pen", ("tilt", "size"): "a stick laid down", ("tilt", "scatter"): "a tilted airbrush",
}
WIDE, HIGH, FIRST = 128, 86, 200
LINE = shapes.curve([(14, 48), (42, 35), (84, 54), (114, 39)])


def answering(hand: str, setting: str) -> Brush:
    """The plain brush with one setting that answers one thing the hand does."""
    factors = RANGE[setting][::-1] if (hand, setting) in DOWN else RANGE[setting]
    return replace(PLAIN, **{f"{setting}_by": Drive(hand, factors, over=HANDS[hand][3])})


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
        pen.stroke(kit.PALETTE.ash)
        pen.stroke_width(0.75)
        for row in range(len(HANDS)):
            pen.line(0, row * HIGH + 0.5, WIDE * len(RANGE), row * HIGH + 0.5)

    def named(hand: str, setting: str) -> Element:
        return text(KNOWN.get((hand, setting), ""), classes="caption", line_height=1.1, padding=(63, 0, 0, 10), height=HIGH, color=kit.PALETTE.warm)

    def ranged(name: str) -> str:
        low, high = RANGE[name]
        return "turned 0° to 360°" if name == "rotate" else f"× {low:g} to {high:.3g}"

    names = [named(hand, setting) for hand in HANDS for setting in RANGE]
    heads = [box(text(name, classes="label"), text(ranged(name), classes="caption"), gap=1, padding=(0, 0, 6, 10)) for name in RANGE]
    sides = [box(text(f'{number}  "{hand}"', classes="label"), text(said, classes="caption", white_space="nowrap"), curve_of(hand), gap=3, height=HIGH, padding=(7, 0, 0, 0))
             for number, (hand, (said, *_)) in enumerate(HANDS.items(), 1)]
    return box(
        box(box(width=FIRST), *heads, display="grid", grid_template_columns=f"{FIRST}px repeat({len(RANGE)}, {WIDE}px)"),
        box(box(sides, width=FIRST),
            box(canvas(draw, width=WIDE * len(RANGE), height=HIGH * len(HANDS), position="absolute", left=0, top=0),
                box(names, display="grid", grid_template_columns=f"repeat({len(RANGE)}, {WIDE}px)"), position="relative"),
            flex_direction="row"),
        text("Each range is what the setting is multiplied by, and for rotate an angle that is added. A quick hand leaves less, so for speed the ranges of size, density and flow run from the greater to the less.",
             classes="caption", padding=(4, 0, 0, FIRST)))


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
    "Speed": ("flow_by=Drive(\"speed\", (1, 0.3)), density_by=Drive(\"speed\", (1, 0.12))", BROWN, dict(time=CLOCK * 2),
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
