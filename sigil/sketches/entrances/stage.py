"""The company on a lit stage: turned dolls that rise through the boards by traps, and behind them lanterns let down from over the picture, each row in an order and at a pace of its own. Then all go off, the last on first.

A lantern is one cause that several words are told of. Its paper gives light
off, a lamp in it goes where it goes, and so its pool on the boards widens as
it comes down, the curtain behind it warms, and the back of every doll has an
edge of it.
"""

from math import cos, pi, sin

import numpy as np

from sigil import Graphics, Image, motion
from sigil.elements import box, canvas
from sigil.signals import computed, signal
from sigil.world import (
    camera, cuboid, cylinder, heightfield, instances, lathe, lumens, material, plane, point_light, rect_light, scene, torus,
)

from entrances.drawing import ASH, CURVE, FAINT, INK, OUTLINE, RULE, STILL, WARM, bar, grounded, stroked, words

WIDE, HIGH = 1360, 470
COUNT, APART = 9, 0.86
EACH, LASTS, FROM = 0.11, 0.55, "first"                      # of the dolls: what comes up through the floor
SLOWER, FLIES = 2.0, "edges"                                 # and of the lanterns, twice as slowly, since what is flown drops
QUICKER = 0.5                                                # of either row, on its way off
STAND = 1.0                                                  # seconds that all of them are on
SHOWN = 0.86                                                 # the moment of the still
SPOKEN_OF = 4                                                # the doll in red
HIGH_AS, SUNK = 1.12, 1.2                                    # how high a doll is, and how far under the boards it waits
HANGS, FALLS = 1.78, 2.1                                     # how high a lantern comes to hang, and from how far over that it comes

TURNED = [1.1, 4.4, 2.0, 5.2, 1.6, 4.9, 0.9, 5.0, 1.8]         # each about itself, so that no two show the same side of the grain
ACROSS = [APART * (place - (COUNT - 1) / 2) for place in range(COUNT)]
COMES = [motion.stagger(place, EACH, count=COUNT, origin=FROM) for place in range(COUNT)]
DROPS = [motion.stagger(place, SLOWER * EACH, count=COUNT, origin=FLIES) for place in range(COUNT)]
OVER = max(COMES + DROPS) + SLOWER * LASTS                   # when all are on
EMPTIES = OVER + STAND                                       # when they begin to go
SINKS = [EMPTIES + motion.stagger(place, QUICKER * EACH, count=COUNT, origin="last") for place in range(COUNT)]
FLOWN_OUT = [EMPTIES + motion.stagger(place, QUICKER * SLOWER * EACH, count=COUNT, origin="center") for place in range(COUNT)]
EMPTY = max(FLOWN_OUT) + QUICKER * SLOWER * LASTS            # when nobody is left
ROUND = EMPTY + 0.4

AMBER = "#ffa24a"


def painted(coat: str, bands: str) -> Image:
    """What a doll wears: the wood it is turned from, whose grain lies across the turning, and a coat that was painted on it as it turned.

    The rings of the tree are cylinders that lie along x, so where the lathe
    has cut into them they are seen as ovals, which close at the sides of
    the head. The colour of a place is that of the ring it is in.
    """
    wide, high = 1024, 1024
    out, up = np.array(OUTLINE).T
    along = np.concatenate([[0], np.cumsum(np.hypot(np.diff(out), np.diff(up)))])
    down = (1 - (np.arange(high) + 0.5) / high) * along[-1]
    radius, height = np.interp(down, along, out)[:, None], np.interp(down, along, up)[:, None]
    turn = ((np.arange(wide) + 0.5) / wide - 0.5) * 2 * pi
    x, z = radius * np.sin(turn), radius * np.cos(turn)
    from_heart = np.hypot(height - 0.72 + 0.05 * np.sin(5 * x), z + 0.34) + 0.006 * np.sin(23 * x + 9 * z)
    ring = (from_heart * 38) % 1
    grain = np.clip(ring ** 3 - 0.9 * np.clip(ring - 0.93, 0, 1) / 0.07, 0, 1)[..., None]
    wood = np.array((0.84, 0.62, 0.38)) * (1 - grain) + np.array((0.56, 0.33, 0.15)) * grain
    rgb = lambda said: np.array([int(said[place:place + 2], 16) for place in (1, 3, 5)]) / 255
    under = np.broadcast_to(height[..., None], (high, wide, 1))
    colour = np.where(under < 0.628, rgb(coat) * (1 - 0.03 * grain), wood)
    for low, top in ((0.028, 0.085), (0.105, 0.117), (0.545, 0.557), (0.574, 0.628)):
        colour = np.where((under > low) & (under < top), rgb(bands), colour)
    pixels = np.concatenate([colour, np.ones((high, wide, 1))], axis=2)
    return Image.from_rgba8(wide, high, (255 * np.clip(pixels, 0, 1)).astype(np.uint8).tobytes())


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


def on(time: float, comes: float, goes: float, lasts: float) -> float:
    """How far one of either row is on, from 0 to 1: it comes, and goes off by the way it came."""
    return motion.tween(time, 0, 1, lasts, comes, CURVE) - motion.tween(time, 0, 1, QUICKER * lasts, goes, "quad-in")


def lanterns(now, alone: bool = False):
    """The row that is flown in. Alone it is what gives light and nothing else, to be made into the glow."""
    paper = lathe(PAPER, segments=64, material=material("black", specular=0, emissive="white", emissive_texture=glowing(), emissive_strength=1.5, roughness=1, double_sided=True))
    height = [computed(lambda comes=comes, goes=goes: HANGS + FALLS * (1 - on(now(), comes, goes, SLOWER * LASTS))) for comes, goes in zip(DROPS, FLOWN_OUT)]
    places = computed(lambda: [(x, up(), -0.95) for x, up in zip(ACROSS, height)])
    if alone:
        return [instances(paper, places)]
    iron = material("#15110e", roughness=0.5, metallic=0.6)
    return [
        instances(paper, places, cast_shadow=False),
        instances(cylinder(0.125, 0.035, material=iron), computed(lambda: [(x, y + side * 0.275, z) for x, y, z in places() for side in (-1, 1)]), cast_shadow=False),
        instances(cuboid(0.012, 4, 0.012, material=iron), computed(lambda: [(x, y + 2.28, z) for x, y, z in places()]), cast_shadow=False),
        *(point_light(computed(lambda x=x, up=up: (x, up(), -0.95)), intensity=lumens(5200, 1), color=AMBER, range=7, shadows=True) for x, up in zip(ACROSS, height)),
    ]


def dolls(now, dark: bool = False):
    """The row that rises, each on the lid of its trap. Dark it stands before the glow, and hides what is behind it as it does in the picture."""
    level = [computed(lambda comes=comes, goes=goes: -SUNK * (1 - on(now(), comes, goes, LASTS))) for comes, goes in zip(COMES, SINKS)]
    if dark:
        black = material("black", unlit=True)
        return [instances(lathe(OUTLINE, segments=48, material=black), computed(lambda: [(x, each(), 0.55) for x, each in zip(ACROSS, level)]), scale=HIGH_AS),
                plane(16, 6, position=(0, 0, 2.6), rotation=(-pi / 2, 0, 0), material=black)]
    worn = {coat: material(color_texture=painted(coat, bands), roughness=0.46, clearcoat=0.55, clearcoat_roughness=0.14) for coat, bands in (("#ddd3bd", "#1d2a33"), ("#c4051f", "#ddd3bd"))}
    lid, hole = 0.292, (-pi / 2, 0, 0)
    return [
        *(lathe(OUTLINE, segments=96, position=computed(lambda x=x, each=each: (x, each(), 0.55)), rotation=(0, TURNED[place], 0), scale=HIGH_AS, material=worn["#c4051f" if place == SPOKEN_OF else "#ddd3bd"])
          for place, (x, each) in enumerate(zip(ACROSS, level))),
        # A trap: a hole in the boards, its brass rim, and the lid, which goes down with whoever stands on it and shuts the hole when it is up.
        instances(cylinder(lid, 0.004, material=material("#030202", roughness=1, specular=0)), [(x, 0, 0.55) for x in ACROSS], cast_shadow=False),
        instances(torus(lid + 0.008, 0.009, material=material("#a5813f", metallic=1, roughness=0.34)), [(x, 0, 0.55) for x in ACROSS], cast_shadow=False),
        instances(cylinder(lid - 0.004, 0.02, material=material("#6b513a", roughness=0.8)), computed(lambda: [(x, each() - 0.006, 0.55) for x, each in zip(ACROSS, level)]), cast_shadow=False),
    ]


def curtain():
    """Cloth that hangs in folds, no two of one width."""
    def fold(across, down):
        x, y = 16 * across, 6 * down
        return 0.10 * np.sin(7.3 * x + 0.9 * np.sin(1.7 * x)) + 0.035 * np.sin(17 * x + 2 * np.sin(2.3 * x) + 0.3 * y)
    return heightfield(16, 6, fold, width_segments=420, height_segments=6, position=(0, 2.6, -2.7), material=material("#47302b", roughness=0.9, sheen_color="#4a3a32", sheen_roughness=0.5))


def view():
    return camera((0, 1.42, 8.4), target=(0, 1.12, 0), fov="20.5deg")


def picture(now):
    colour, rough = boards()
    lit = scene(
        *dolls(now), *lanterns(now), curtain(),
        plane(16, 9, position=(0, 0, 1.2), rotation=(-pi / 2, 0, 0), material=material(color_texture=colour, roughness=0.9, roughness_texture=rough)),
        rect_light((-5.6, 5.2, 2.6), (0, 0.3, 0.4), width=1.0, height=1.0, intensity=lumens(5600, 7.6, width=1.0, height=1.0), color="#e9eeff", shadows=True),
        view(), ambient_intensity=9, tonemap="neutral", background="#050403", width=WIDE, height=HIGH)
    glow = scene(*lanterns(now, alone=True), *dolls(now, dark=True), view(), ambient_intensity=0, tonemap="neutral", position="absolute", left=0, top=0, width=WIDE, height=HIGH,
                 filter="blur(13px)", mix_blend_mode="plus-lighter", opacity=0.62)
    return box(lit, glow, position="relative", height=HIGH, overflow="hidden", background="#050403")


def ladders(now):
    """Both rows under one another on one axis, on and off, with the moment that the picture is at."""
    left, step = 118, 8.5
    second = (WIDE - left - 30) / EMPTY

    def still(pen: Graphics):
        for part, (name, says, comes, goes, lasts) in enumerate((("Dolls", f"“{FROM}”, each {EACH:g} s", COMES, SINKS, LASTS), ("Lanterns", f"“{FLIES}”, each {SLOWER * EACH:g} s", DROPS, FLOWN_OUT, SLOWER * LASTS))):
            top = 6 + part * (step * COUNT + 14)
            words(pen, name, 0, top + 10, 12, INK, 700)
            words(pen, says, 0, top + 24, 10.5, ASH)
            words(pen, f"{lasts:g} s long", 0, top + 38, 10.5, ASH)
            words(pen, "off twice as fast", 0, top + 52, 10.5, ASH)
            for place, (delay, off) in enumerate(zip(comes, goes)):
                foot = top + step * (place + 1) - 1
                stroked(pen, RULE, 0.7)
                pen.line(left, foot, left + second * delay, foot)
                stroked(pen, FAINT, 1)
                pen.line(left + second * (delay + lasts), foot - 0.5, left + second * off, foot - 0.5)
                bar(pen, left + second * delay, foot, second * lasts, step - 2.2, CURVE)
                bar(pen, left + second * off, foot, second * QUICKER * lasts, step - 2.2, "quad-in")
            last = max(range(COUNT), key=lambda place: comes[place])
            grounded(pen, f"all on at {comes[last] + lasts:.2f} s", left + second * (comes[last] + lasts) + 8, top + step * (last + 0.5) + 3.5, 10.5)
        foot = 6 + 2 * step * COUNT + 14 + 8
        stroked(pen, INK, 1)
        pen.line(left, foot, left + second * EMPTY, foot)
        for tenth in range(int(EMPTY * 10) + 1):
            pen.line(left + second * tenth / 10, foot, left + second * tenth / 10, foot + (7 if tenth % 10 == 0 else 5 if tenth % 5 == 0 else 3))
        for half in range(int(EMPTY * 2) + 1):
            words(pen, f"{half / 2:g} s", left + second * half / 2 + 3, foot + 15, 9.5, ASH)

    def line(pen: Graphics):
        at = min(now(), EMPTY)
        stroked(pen, WARM, 1.6)
        pen.line(left + second * at, 0, left + second * at, 6 + 2 * step * COUNT + 24)
    return box(canvas(still, position="absolute", inset=0), canvas(line, position="absolute", inset=0), position="relative", height=6 + 2 * step * COUNT + 14 + 26)


def section(time):
    began = signal(None)
    now = computed(lambda: (time() - STILL + SHOWN) % ROUND if began() is None else (time() - began()) % ROUND)
    shown = picture(now)
    shown.on_click = lambda: began.set(time())
    return shown, ladders(now)
