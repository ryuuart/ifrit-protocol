"""The company on a lit stage: dolls that grow out of the boards, and behind them lanterns let down from over the picture, each row in an order and at a pace of its own.

A lantern is one cause that several words are told of. Its paper gives light
off, a lamp in it goes where it goes, and so its pool on the boards widens as
it comes down, the curtain behind it warms, and the back of every doll has an
edge of it.
"""

from math import cos, pi, sin

import numpy as np

from sigil import Graphics, motion
from sigil.elements import box, canvas
from sigil.signals import computed, signal
from sigil.world import (
    camera, cuboid, cylinder, heightfield, instances, lathe, lumens, material, plane, point_light, rect_light, scene,
)

from entrances.drawing import ASH, CURVE, INK, OUTLINE, RULE, STILL, WARM, bar, stroked, words

WIDE, HIGH = 1360, 470
COUNT, APART = 9, 0.86
EACH, LASTS, FROM = 0.11, 0.55, "first"                      # of the dolls: what comes out of the floor
SLOWER, FLIES = 2.0, "edges"                                 # and of the lanterns, twice as slowly, since what is flown drops
SHOWN = 0.86                                                 # the moment of the still
SPOKEN_OF = 4                                                # the doll in red
HANGS, FALLS = 1.78, 2.1                                     # how high a lantern comes to hang, and from how far over that it comes

GROWS = [motion.stagger(place, EACH, count=COUNT, origin=FROM) for place in range(COUNT)]
DROPS = [motion.stagger(place, SLOWER * EACH, count=COUNT, origin=FLIES) for place in range(COUNT)]
OVER = max(GROWS + DROPS) + SLOWER * LASTS                   # when all are on
ROUND = OVER + 2.4

AMBER = "#ffa24a"


def painted(coat: str) -> Graphics:
    """What a doll wears, from its foot at the bottom to its crown at the top: a coat up to the neck, and the wood it is turned from."""
    drawn = Graphics(256, 512)
    drawn.no_stroke()
    drawn.fill("#c99a63")
    drawn.rect(0, 0, 256, 512)
    chance = np.random.default_rng(4)
    for x, wide, dark in zip(chance.uniform(0, 256, 60), chance.uniform(0.5, 2.5, 60), chance.uniform(0.05, 0.22, 60)):
        drawn.fill(f"rgb(96 58 24 / {dark})")
        drawn.rect(x, 0, wide, 512)
    drawn.fill(coat)
    drawn.rect(0, 0.40 * 512, 256, 512)
    return drawn


def boards() -> tuple[Graphics, Graphics]:
    """The floor of a stage, boards that run toward the hall, and how rough it is worn."""
    colour, rough = Graphics(1024, 512), Graphics(1024, 512)
    chance = np.random.default_rng(8)
    for drawn in (colour, rough):
        drawn.no_stroke()
        drawn.fill("#1c1512" if drawn is colour else "#8a8a8a")
        drawn.rect(0, 0, 1024, 512)
    wide = 1024 / 46
    for board in range(46):
        ends = np.cumsum([-chance.uniform(0, 200), *chance.uniform(150, 260, 5)])
        for start, end in zip(ends, ends[1:]):
            tone = chance.uniform(0.75, 1.15)
            colour.fill(f"rgb({118 * tone} {92 * tone} {70 * tone})")
            colour.rect(board * wide + 0.6, start + 0.6, wide - 1.2, end - start - 1.2)
            level = chance.uniform(80, 130)
            rough.fill(f"rgb({level} {level} {level})")
            rough.rect(board * wide, start, wide, end - start)
    return colour, rough


#: A paper lantern, turned: ribs of wire that the paper hangs between, and an open top and bottom.
RIBS = 9
PAPER = [(0.11 + 0.125 * sin(pi * (0.07 + 0.86 * share)) ** 0.8 - 0.006 * abs(cos(pi * RIBS * share)), -0.27 + 0.54 * share) for share in np.linspace(0, 1, 91)]


def glowing() -> Graphics:
    """How bright the paper is: most round the flame, less at both ends, and dark along each wire."""
    drawn = Graphics(8, 256)
    drawn.no_stroke()
    for line in range(256):
        share = line / 255
        near = 0.34 + 0.66 * sin(pi * min(max(share * 0.94 + 0.05, 0), 1)) ** 1.5
        wire = 1 - 0.42 * max(0.0, abs(cos(pi * RIBS * share)) - 0.8) / 0.2
        level = near * wire
        drawn.fill((level, level * (0.60 + 0.2 * near), level * (0.26 + 0.24 * near)))
        drawn.rect(0, line, 8, 1.2)
    return drawn


def come(time: float, delay: float, lasts: float) -> float:
    return motion.tween(time, 0, 1, lasts, delay, CURVE)


def lanterns(now, alone: bool = False):
    """The row that is flown in. Alone it is what gives light and nothing else, to be made into the glow."""
    paper = lathe(PAPER, segments=64, material=material("black", specular=0, emissive="white", emissive_texture=glowing(), emissive_strength=1.5, roughness=1, double_sided=True))
    across = [APART * (place - (COUNT - 1) / 2) for place in range(COUNT)]
    height = [computed(lambda delay=delay: HANGS + FALLS * (1 - come(now(), delay, SLOWER * LASTS))) for delay in DROPS]
    places = computed(lambda: [(x, up(), -0.95) for x, up in zip(across, height)])
    if alone:
        return [instances(paper, places)]
    iron = material("#15110e", roughness=0.5, metallic=0.6)
    return [
        instances(paper, places, cast_shadow=False),
        instances(cylinder(0.125, 0.035, material=iron), computed(lambda: [(x, y + side * 0.275, z) for x, y, z in places() for side in (-1, 1)]), cast_shadow=False),
        instances(cuboid(0.012, 4, 0.012, material=iron), computed(lambda: [(x, y + 2.28, z) for x, y, z in places()]), cast_shadow=False),
        *(point_light(computed(lambda x=x, up=up: (x, up(), -0.95)), intensity=lumens(2600, 1), color=AMBER, range=7, shadows=True) for x, up in zip(across, height)),
    ]


def dolls(now, dark: bool = False):
    """The row that grows. Dark it stands before the glow, and hides what is behind it as it does in the picture."""
    across = [APART * (place - (COUNT - 1) / 2) for place in range(COUNT)]
    size = [computed(lambda delay=delay: 1.12 * come(now(), delay, LASTS)) for delay in GROWS]
    if dark:
        return [instances(lathe(OUTLINE, segments=48, material=material("black", unlit=True)), [(x, 0, 0.55) for x in across], scale=computed(lambda: [each() for each in size]))]
    worn = {coat: material(color_texture=painted(coat), roughness=0.5, clearcoat=0.5, clearcoat_roughness=0.16) for coat in ("#d9d2c2", "#c4051f")}
    return [lathe(OUTLINE, segments=96, position=(x, 0, 0.55), scale=each, material=worn["#c4051f" if place == SPOKEN_OF else "#d9d2c2"]) for place, (x, each) in enumerate(zip(across, size))]


def curtain():
    """Cloth that hangs in folds, no two of one width."""
    def fold(across, down):
        x, y = 16 * across, 6 * down
        return 0.10 * np.sin(7.3 * x + 0.9 * np.sin(1.7 * x)) + 0.035 * np.sin(17 * x + 2 * np.sin(2.3 * x) + 0.3 * y)
    return heightfield(16, 6, fold, width_segments=420, height_segments=6, position=(0, 2.6, -2.7), material=material("#625c58", roughness=0.9, sheen_color="#5a5048", sheen_roughness=0.5))


def view():
    return camera((0, 1.42, 8.4), target=(0, 1.12, 0), fov="20.5deg")


def picture(now):
    colour, rough = boards()
    lit = scene(
        *dolls(now), *lanterns(now), curtain(),
        plane(16, 9, position=(0, 0, 1.2), rotation=(-pi / 2, 0, 0), material=material(color_texture=colour, roughness=0.9, roughness_texture=rough)),
        rect_light((-3.4, 3.6, 5.2), (0, 0.4, 0.4), width=0.8, height=0.8, intensity=lumens(560, 7), color="#dfe8ff", shadows=True),
        view(), ambient_intensity=9, tonemap="neutral", background="#050403", width=WIDE, height=HIGH)
    glow = scene(*lanterns(now, alone=True), *dolls(now, dark=True), view(), ambient_intensity=0, tonemap="neutral", position="absolute", left=0, top=0, width=WIDE, height=HIGH,
                 filter="blur(13px)", mix_blend_mode="plus-lighter", opacity=0.62)
    return box(lit, glow, position="relative", height=HIGH, overflow="hidden", background="#050403")


def ladders(now):
    """Both rows under one another on one axis, with the moment that the picture is at."""
    left, step = 118, 8.5
    second = (WIDE - left - 150) / OVER

    def still(pen: Graphics):
        for part, (name, says, delays, lasts) in enumerate((("Dolls", f"“{FROM}”, each {EACH:g} s", GROWS, LASTS), ("Lanterns", f"“{FLIES}”, each {SLOWER * EACH:g} s", DROPS, SLOWER * LASTS))):
            top = 6 + part * (step * COUNT + 14)
            words(pen, name, 0, top + 10, 12, INK, 700)
            words(pen, says, 0, top + 24, 10.5, ASH)
            words(pen, f"{lasts:g} s long", 0, top + 38, 10.5, ASH)
            for place, delay in enumerate(delays):
                foot = top + step * (place + 1) - 1
                stroked(pen, RULE, 0.7)
                pen.line(left, foot, left + second * delay, foot)
                bar(pen, left + second * delay, foot, second * lasts, step - 2.2, CURVE)
            words(pen, f"all on at {max(delays) + lasts:.2f} s", left + second * (max(delays) + lasts) + 10, top + 0.5 * step * COUNT + 4, 10.5, INK)
        foot = 6 + 2 * step * COUNT + 14 + 8
        stroked(pen, INK, 1)
        pen.line(left, foot, left + second * OVER, foot)
        for tenth in range(int(OVER * 10) + 1):
            pen.line(left + second * tenth / 10, foot, left + second * tenth / 10, foot + (7 if tenth % 10 == 0 else 5 if tenth % 5 == 0 else 3))
        for half in range(int(OVER * 2) + 1):
            words(pen, f"{half / 2:g} s", left + second * half / 2 + 3, foot + 15, 9.5, ASH)

    def line(pen: Graphics):
        at = min(now(), OVER)
        stroked(pen, WARM, 1.6)
        pen.line(left + second * at, 0, left + second * at, 6 + 2 * step * COUNT + 24)
    return box(canvas(still, position="absolute", inset=0), canvas(line, position="absolute", inset=0), position="relative", height=6 + 2 * step * COUNT + 14 + 26)


def section(time):
    began = signal(None)
    now = computed(lambda: (time() - STILL + SHOWN) % ROUND if began() is None else (time() - began()) % ROUND)
    shown = picture(now)
    shown.on_click = lambda: began.set(time())
    return shown, ladders(now)
