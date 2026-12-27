"""A level meter: the signal it is given, a needle with a mass, a peak reading and a lamp that have none, and the bodies of it.

Levels are in decibels over 0.775 volts, dBu. A needle hangs in a coil
and is turned by a voltage, so its scale is even in volts and its decibels crowd at the left. Everything on the sheet that
shows a level asks the functions here, for any time.
"""

from __future__ import annotations

from math import cos, exp, log, log10, pi, radians, sin, sqrt
from typing import NamedTuple

from sigil import Gradient, Graphics, kit, paths, shapes, solids
from sigil.world import cuboid, group, lumens, material, model, plane, point_light, texture
from .finishes import Skin
from .forms import FACING, block, turned

LOOP = 12.0
#: What is played: from when, for how long, and how loud. Nothing is played between.
SIGNAL = [(0.0, 2.4, 7), (3.0, 0.3, 10), (4.0, 0.1, 10), (5.0, 0.02, 10), (6.0, 0.01, 16), (6.6, 4.6, 10)]
#: Where the range knob stands, from when.
RANGES = [(0.0, 10), (8.6, 20), (10.6, 10)]
STEP_TIME = 0.09                                # the knob takes to go from one detent to the next
HOLD = 1.0                                      # the peak reading looks so far back
OVER = 3.0                                      # what the peak reads, in dB, when the lamp lights

OVERSHOOT, RISE = 0.0125, 0.3                   # how far a needle runs past, and when it has come 99 per cent of the way
DAMPING = -log(OVERSHOOT) / sqrt(pi ** 2 + log(OVERSHOOT) ** 2)


def _answer(phase: float) -> float:
    """How far a needle has come, some radians of its own swing after a step of 1."""
    if phase <= 0:
        return 0.0
    kept = sqrt(1 - DAMPING ** 2)
    return 1 - exp(-DAMPING * phase) * (cos(kept * phase) + DAMPING / kept * sin(kept * phase))


def _rate() -> float:
    low, high = 0.0, pi / sqrt(1 - DAMPING ** 2)
    for _ in range(50):
        middle = (low + high) / 2
        low, high = (middle, high) if _answer(middle) < 0.99 else (low, middle)
    return high / RISE


SWING = _rate()


def volts(level: float) -> float:
    """As a share of what stands the needle at 0."""
    return 10 ** (level / 20)


def played(time: float) -> float | None:
    """The level at a time, or nothing."""
    time %= LOOP
    return next((level for start, long, level in SIGNAL if start <= time < start + long), None)


def range_at(time: float) -> float:
    """Where the knob stands: it leaves one detent slowly, and falls into the next."""
    time %= LOOP
    stands = RANGES[-1][1]
    for start, value in RANGES:
        if time >= start:
            share = min(1.0, (time - start) / STEP_TIME)
            stands = stands + (value - stands) * share * share * (3 - 2 * share)
    return stands


def _steps(until: float) -> list[tuple[float, float]]:
    """When what the needle is given changes, and to how much, in the last two rounds before a time."""
    first = LOOP * (until // LOOP) - LOOP
    changes = sorted({at for start, long, _ in SIGNAL for at in (start, start + long)} | {start for start, _ in RANGES})
    found = []
    for around in (first, first + LOOP):
        for at in changes:
            level, ranged = played(at + 1e-6), [value for start, value in RANGES if start <= at + 1e-6][-1]
            found.append((around + at, 0.0 if level is None else volts(level - ranged)))
    return found


def needle_at(time: float) -> float:
    """How far the needle stands, 1 being at 0 dB: the sum of its answers to every step it was given."""
    stands, before = 0.0, 0.0
    for at, given in _steps(time):
        if at > time:
            break
        stands += (given - before) * _answer(SWING * (time - at))
        before = given
    return stands


def reading(share: float) -> float:
    """What a needle that stands so far is read as, in dB."""
    return 20 * log10(max(share, 1e-3))


def peak_at(time: float) -> float:
    """The loudest of the last second, over the scale as it stood at that moment: the reading that has no mass, which the lamp goes by.

    A level holds still while it is played and the range goes one way from detent to detent, so the loudest is where one of them begins or ends.
    """
    now = time % LOOP
    turns = [at for start, long, _ in SIGNAL for at in (start, start + long - 1e-6)] + [at for start, _ in RANGES for at in (start, start + STEP_TIME)]
    moments = [now - HOLD, now, *(at for turn in turns for at in (turn, turn - LOOP) if now - HOLD <= at <= now)]
    return max((level - range_at(at) for at in moments if (level := played(at)) is not None), default=-60.0)


def over_at(time: float) -> bool:
    return peak_at(time) >= OVER


def misread(aside: float, meter: Movement) -> tuple[float, float]:
    """Which place of the card a needle hides from an eye that stands ``aside`` of square to it, to the right, and what a needle at 0 dB is
    read as from there. The place is on the other side of the needle, to the left, where the scale is quieter."""
    hidden = -meter.needle * sin(aside) / cos(aside)
    return hidden, reading(1 + hidden / meter.radius / (angle_of(1) - angle_of(0)))


# The scale.

LEFT, RIGHT, LOUDEST = -47.0, 44.0, 10 ** (3 / 20)          # degrees from straight up, with no volts and at +3
MARKED = (-20, -10, -7, -5, -3, -2, -1, 0, 1, 2, 3)


def angle_of(share: float) -> float:
    """Which way a needle points, in radians to the right of straight up: even in volts, with a stop at either end."""
    return radians(max(LEFT - 1.5, min(RIGHT + 4, LEFT + (RIGHT - LEFT) * share / LOUDEST)))


class Movement(NamedTuple):
    """The sizes of a meter. The card is ``wide`` by ``high`` and the needle turns about a place ``below`` the middle of it."""

    wide: float = 72
    high: float = 46
    below: float = 25
    radius: float = 38                          # of the arc that is read
    needle: float = 1.5                         # over the card
    glass: float = 7.5
    mirror: tuple[float, float] = (31.5, 34.5)


CREAM, INK, RED = "#efe6cf", "#191816", "#c8102e"


def card(meter: Movement) -> Graphics:
    """What is printed: decibels over the arc, the share of full modulation under it, red from 0 on."""
    pen = Graphics(meter.wide, meter.high)
    pen.clear(CREAM)
    pen.translate(meter.wide / 2, meter.high / 2 + meter.below)

    def at(angle: float, out: float) -> tuple[float, float]:
        return out * sin(angle), -out * cos(angle)

    def arc(start: float, end: float, radius: float, width: float, color: str):
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(width)
        pen.stroke_linecap("butt")
        pen.path(shapes.sector(radius=radius, inner_radius=1, start=start - pi / 2, end=end - pi / 2))

    def said(words: str, angle: float, out: float, size: float, color: str, weight: int = 600):
        with pen.state():
            pen.translate(*at(angle, out))
            pen.rotate(angle)
            pen.no_stroke()
            pen.fill(color)
            pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight)
            pen.text_align("center")
            pen.text(words, 0, 0)

    zero, low, top = angle_of(1), angle_of(0), angle_of(LOUDEST)
    arc(low, zero, meter.radius, 0.3, INK)
    arc(zero, top, meter.radius + 0.55, 1.4, RED)
    for level in (*MARKED, -40):
        angle, color = angle_of(volts(level)), RED if level >= 0 else INK
        named = level in (-20, -10, -5, -3, 0, 3)
        pen.stroke(color)
        pen.stroke_width(0.42 if named else 0.26)
        pen.line(*at(angle, meter.radius - 0.15), *at(angle, meter.radius + (2.6 if named else 1.7)))
        if named or level in (-7, -1, 1, 2, -2):
            said(f"{abs(level)}", angle, meter.radius + 3.5, 3.1 if named else 2.0, color)
    said("−", angle_of(volts(-20)) - 0.13, meter.radius + 3.5, 3.4, INK)
    said("+", angle_of(LOUDEST) + 0.09, meter.radius + 3.4, 3.4, RED)
    # Even in volts: the same arc, said from inside in hundredths of the volts at 0.
    inside = meter.mirror[0] - 1.4
    arc(low, zero, inside, 0.2, INK)
    for share in range(0, 101, 10):
        angle = angle_of(share / 100)
        pen.stroke(INK)
        pen.stroke_width(0.22)
        pen.line(*at(angle, inside), *at(angle, inside - (1.3 if share % 20 == 0 else 0.8)))
        if share % 20 == 0:
            said(f"{share}", angle, inside - 3.2, 1.8, INK, 500)
    said("dB", 0, 18.5, 5.2, INK, 700)
    said("0 dB = RANGE", 0, 14.8, 1.9, INK, 500)
    return pen


def mirror_strip(meter: Movement):
    """The opening in the card under the scale through which the needle's own image is seen."""
    inner, outer = meter.mirror
    low, top = angle_of(0) - 0.03, angle_of(LOUDEST) + 0.03
    return shapes.sector(radius=outer, inner_radius=inner / outer, start=low - pi / 2, end=top - pi / 2, y=meter.below)


def needle(meter: Movement, color: str = "#141312"):
    """A blade that stands on its edge, as thin as it can be from in front, from under its cover out past the scale."""
    shape = shapes.polygon([(-0.55, -2.2), (-0.16, -(meter.radius + 1.6)), (0.16, -(meter.radius + 1.6)), (0.55, -2.2)])
    return model(solids.extrude(shape, 0.5), material=material(color, roughness=0.55))


def tray(meter: Movement):
    """What the movement is built into: a box behind its card, open in front, seen from outside and from within."""
    outline, deep = block(meter.wide + 0.6, meter.high + 0.6, 3), meter.glass + 4
    dull = {"roughness": 0.6, "specular": 0.4}
    return group(model(solids.extrude(outline, deep, parts="sides"), position=(0, 0, -deep / 2), material=material("#232220", double_sided=True, **dull)),
                 model(solids.extrude(outline, 0.4), position=(0, 0, -deep), material=material("#232220", **dull)))


def hung(meter: Movement, turn, z: float, color: str = "#141312", **said):
    """A needle at its place over the card, turned by an angle to the right of straight up."""
    return group(group(needle(meter, color), rotation=(0, 0, turn)), position=(0, -meter.below, z), **said)


def movement(turn, meter: Movement = Movement(), *, glass: bool = True, lamp: float = 1.0, cover: Skin | None = None):
    """The whole of it behind z = 0, where its glass would be flush: ``turn`` is the angle of the needle, a number or a signal.

    A mirror here has the room in it and nothing that stands near, so the strip under the scale is an opening, and what is seen in it
    is a second needle, as far behind the card as the first is before it.
    """
    floor = -meter.glass
    face = paths.subtract(block(meter.wide, meter.high), mirror_strip(meter))
    parts = [
        model(solids.extrude(face, 0.2, parts=("front", "sides")), position=(0, 0, floor - 0.1),
              material=material(color_texture=texture(card(meter), density=8), roughness=0.85, specular=0.4)),
        plane(meter.wide, meter.high, position=(0, 0, floor - 3.2), material=material("#aab0b3", metallic=1, roughness=0.16)),
        hung(meter, turn, floor + meter.needle),
        hung(meter, turn, floor - meter.needle, "#2b2d2e", cast_shadow=False),
        # The cover over the coil, and the screw that sets the needle to nothing.
        model(solids.extrude(paths.intersect(shapes.circle(radius=10.5, y=meter.below), block(meter.wide, meter.high)), 1.4,
                             bevel_size=0.3), position=(0, 0, floor + 3.4), material=material("#1a1a1b", roughness=0.5)),
    ]
    if glass:
        parts += [plane(meter.wide, meter.high, position=(0, 0, -0.4), cast_shadow=False,
                        material=material(roughness=0.01, transmission=1, thickness=0.05, ior=1.5)),
                  # Its edge is ground, so it is seen: a line of the green that a sheet of glass has along itself.
                  model(solids.extrude(paths.subtract(block(meter.wide, meter.high, 3), block(meter.wide - 1.5, meter.high - 1.5, 2.3)), 0.3, bevel_size=0.12),
                        position=(0, 0, -0.35), cast_shadow=False, material=material("#8fa79c", roughness=0.25, specular=1))]
    if lamp:
        parts += [point_light((x, meter.high / 2 - 3, floor + 5.5), color="#ffd9a0", intensity=lumens(2300 * lamp, 20), range=90, radius=1.5)
                  for x in (-20, 20)]
    return group(*parts)


# Lamps.

def lens(color: str, glow: str, dim: str, lit, *, radius: float = 2.3, ring: Skin | None = None):
    """A dome of glass in a turned ring, whose light falls on what is round it. ``lit`` answers which of two values holds, that of a lamp
    that is lit or that of one that is not, or a signal of it.

    What shines is a drawing that is pale in the middle alone, so its rim keeps its colour. A surface that shines lights nothing else,
    and so a small lamp stands over it.
    """
    pen = Graphics(8, 64)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 64, [("#fff4e6", 0), (glow, 0.34), (color, 0.78), (dim, 1)]))
    pen.rect(0, 0, 8, 64)
    dome = [(0.0, 1.25), *((radius * sin(at * pi / 16), 1.25 * cos(at * pi / 16)) for at in range(1, 8)), (radius, 0.0), (radius, -1.5)]
    said = [model(solids.lathe(dome, segments=64), rotation=FACING, position=(0, 0, 0.3), cast_shadow=False,
                  material=material(dim, emissive_texture=pen,
                                    emissive_strength=lit(1.0, 0.05), roughness=0.12)),
            point_light((0, 0, 3.6), color=glow, intensity=lit(lumens(900, 4), 0.0), range=26, radius=1.0)]
    if ring:
        said.append(turned([(radius + 0.1, 0.2), (radius + 0.75, 1.15), (radius + 1.35, 1.15), (radius + 1.6, 0.9), (radius + 1.6, -1)], ring))
    return group(*said)


def display(page, wide: float, high: float, deep: float = 0):
    """Black glass with a page alight behind it, or with none, and the box of it so far ``deep`` behind."""
    dull = material("#26251f", roughness=0.6)
    lit = {"emissive_texture": page, "emissive_strength": 1} if page else {}
    return group(plane(wide, high, material=material("#020203", roughness=0.05, specular=0.6, **lit)),
                 cuboid(wide - 0.1, high - 0.1, deep, position=(0, 0, -deep / 2 - 0.02), material=dull), cuboid(wide + 2, high + 2, 5, position=(0, 0, -deep - 2.6), material=dull))

