"""The status display: what it says, how it is set out, and its bars, belt, buffs and finds."""

from itertools import product
from math import pi, sin

import numpy as np

from sigil.color import mix
from sigil.elements import box, image
from sigil.signals import computed

from .amounts import ROUND
from .country import CHUNK, COUNTRY, ROUNDS
from .fight import foe_health, health, hurt
from .pixels import DIM, GLASS, HAND, INK, SLATE, Plate, centred, letters, level_of, liquid, reading, written

WIDTH, HEIGHT = 900, 640
PLACE, WEATHER, MARKER = "Weldrin Vale", "Level 34 · Clear, light wind", (1204, -388)
LEVEL, MOST_HEALTH = 34, 1030
FOE, FOE_LEVEL, FOE_HEALTH = "Cave Troll", 27, 1840
SLOTS = [("M1", "sword", "#8f2f38"), ("1", "fire", "#6b2a1c"), ("2", "frost", "#234a78"), ("3", "heal", "#1f5a34"), ("4", "dash", "#1d5460"),
         ("5", "shield", "#3b3f55"), ("6", "bomb", "#6a5130"), ("7", None, None), ("8", None, None), ("9", None, None), ("0", None, None),
         ("M2", "bow", "#4d5a2a")]
GAINED, SUFFERED = "#10b01f", "#c9302b"
BUFFS = [("REG", GAINED, 0.72), ("HST", GAINED, 0.35), ("PRT", GAINED, 0.88), ("BRN", SUFFERED, 0.51), ("BLD", SUFFERED, 0.19)]
LOOT = [("Sunsteel Greatsword", "sword", "#ebc200"), ("Cave Spider Silk x4", "silk", "#999999"), ("Velorite Fragment x2", "crystal", "#2e52e6"),
        ("Rugged Hide", "hide", "#10b01f"), ("Glowing Remains", "remains", "#944aed")]

HEALTH, CRITICAL, ENERGY, POISE, TICK = "#54a100", "#c9302b", "#4a9ebf", "#b30099", "#b3e600"
EXPERIENCE, LOST, FOE_BAR = "#9669ab", "#944aed", "#ed1a4a"

# The outside and the inside of the bars, the slots and the map, and the row that each begins at, all in pixels.
HEALTH_BAR, ENERGY_BAR = (484, 24, 480, 18), (323, 16, 319, 10)
SLOT, GAP, MAP, ZOOM = 42, 2, 168, 2  # the last is how many pixels of the map a block is
BELT = len(SLOTS) * SLOT + (len(SLOTS) - 1) * GAP
MIDDLE = WIDTH / 2
ROWS = {"health": 486, "energy": 514, "poise": 534, "belt": 556, "experience": 602}
COOLDOWNS = [2.4, 3.3, 4.2, 5.1]  # seconds, of the slots 1 to 4


def bar(top, measures, color, share, *over, ghost=None, lost=0.0):
    """A bar in the middle of the screen: glass in a hairline, the maximum that is lost, what just went, and what is left."""
    width, height, inner, deep = measures
    left, x, y = round(MIDDLE - width / 2), (width - inner) // 2, (height - deep) // 2
    back = Plate(width, height).rect(1, 1, width - 2, height - 2, GLASS, 0.82).frame(0, 0, width, height, notch=2)
    for corner_x, corner_y in product((1, width - 2), (1, height - 2)):  # the pixel that turns each corner
        back.rect(corner_x, corner_y, 1, 1, SLATE)
    if lost:
        gone = round(inner * lost)
        back.rect(x + inner - gone, y, gone, deep, LOST, 0.45)
        for step in range(0, gone, 4):  # hatched, since it is no level but a part that cannot be filled
            back.rect(x + inner - gone + step, y, 1, deep, LOST, 0.55)
    held = [back.element(0, 0)]
    if ghost:
        held.append(level_of(x, y, inner, deep, "#f3e2a0", ghost))
    return box(*held, level_of(x, y, inner, deep, liquid(color, deep), share), *over, position="absolute", left=left, top=top, width=width, height=height)


def belt(time):
    """The slots: an icon on the ground of its kind, a cover that draws up as it is ready again, and its key."""
    held = []
    for index, (key, icon, ground) in enumerate(SLOTS):
        plate, x = Plate(SLOT, SLOT), index * (SLOT + GAP)
        plate.rect(1, 1, SLOT - 2, SLOT - 2, GLASS, 0.62)
        if icon:
            plate.rect(3, 3, 36, 36, ground)
            rows, columns = np.indices((18, 18))
            rays = (np.floor(np.arctan2(rows - 18, columns) * 14 / pi) % 2 == 0) & (np.hypot(rows - 18, columns) > 6)
            plate.mark(np.kron(rays, np.ones((2, 2), bool)), 3, 3, "#ffffff", 0.13)
            drawn = HAND["icons"][icon].split()
            plate.icon(icon, 21 - len(drawn[0]), 21 - len(drawn), 2, edge="#12100f")
        plate.frame(0, 0, SLOT, SLOT, alpha=0.95 if icon else 0.6, notch=2)
        held.append(plate.element(x, 0))
        if 1 <= index <= len(COOLDOWNS):
            period = COOLDOWNS[index - 1]
            held.append(box(position="absolute", left=x + 3, top=3, width=36, height=36, background="#0b1420d8", border_bottom=(2, "solid", SLATE),
                            transform_origin="50% 0%",
                            scale_y=computed(lambda period=period: round(18 * (1 - time() % period / period)) / 18)))
        if key[0] != "M":
            held.append(written(key, x + SLOT - 3 - letters("small", key).shape[1], 4, INK if icon else DIM))
    return box(*held, position="absolute", left=round(MIDDLE - BELT / 2), top=ROWS["belt"], width=BELT, height=SLOT)


def mouse(key, slot):
    """A mouse hung from its slot, with the button lit that uses it."""
    signs = np.array([[sign == "#" for sign in line] for line in HAND["icons"]["mouse"].split()])
    plate, outer = Plate(13, 14), np.pad(signs, 2)
    for down, right in ROUND:
        plate.mark(np.roll(outer, (down, right), (0, 1)), 1, 0, "#000000")
    plate.rect(4, 3, 5, 7, GLASS).mark(signs, 3, 2, INK).rect(4 if key == "M1" else 7, 3, 2, 3, INK)
    return plate.element(round(MIDDLE - BELT / 2) + slot * (SLOT + GAP) + SLOT // 2 - 6, ROWS["belt"] + SLOT - 8)


def buff(name, color, share, index):
    """What the hero is under: its sign, its name, and round it a line that runs out clockwise from the top."""
    side = 30
    steps = [*((x, 0) for x in range(side // 2, side)), *((side - 1, y) for y in range(1, side)), *((x, side - 1) for x in range(side - 2, -1, -1)),
             *((0, y) for y in range(side - 2, -1, -1)), *((x, 0) for x in range(1, side // 2))]
    pale = mix(color, "white", 0.35, space="srgb")
    left = computed(lambda: round(len(steps) * share()))

    def shown():
        plate = Plate(side, side).rect(0, 0, side, side, GLASS, 0.72).rect(0, 0, side, side, color, 0.16)
        for x, y in steps[:left()]:
            inward = min(max(x, 1), side - 2), min(max(y, 1), side - 2)
            plate.rect(x, y, 1, 1, color).rect(*inward, 1, 1, color)
        for x, y in steps[left():]:
            plate.rect(x, y, 1, 1, color, 0.3)
        spent = round((side - 4) * (1 - left() / len(steps)))
        plate.icon(name, 8, 4, 2, tone=color)
        return plate.rect(2, side - 2 - spent, side - 4, spent, "#000000", 0.42).write(name, (side - letters("small", name).shape[1]) // 2 + 1, 20, pale).image()

    return image(computed(shown), position="absolute", left=28 + 36 * index, top=28, width=side, height=side, **entering(0.07 * index, "0 -10"))


def entering(delay, away):
    """How a part of the display comes in when the sketch begins."""
    x, y = map(float, away.split())
    return dict(starting_style=dict(opacity=0, translate_x=x, translate_y=y), transition=f"opacity 320ms {delay}s, translate 420ms ease-out {delay}s")


def found(words, icon, color, index):
    pale, deep = mix(color, "white", 0.28, space="srgb"), mix(color, "black", 0.7, space="srgb")
    plate = Plate(168, 18)
    for x in range(168):
        plate.rect(x, 0, 1, 18, GLASS, 0.6 * float(np.clip((168 - x) / 60, 0, 1)))
    drawn = HAND["icons"][icon].split()
    plate.pixels[1:17, 1:17] = Plate(16, 16).rect(0, 0, 16, 16, deep).icon(icon, 8 - len(drawn[0]) // 2, 8 - len(drawn) // 2).pixels
    plate.frame(0, 0, 18, 18, color, notch=0).write(words, 24, 5, pale)
    return plate.element(28, 475 + 19 * index, **entering(0.09 * index, "-24 0"))


def rulers():
    """How the display is set out: everything in the middle hangs on one line, and each width is centred on it."""
    plate, line, middle = Plate(WIDTH, HEIGHT), "#ffd23c", round(MIDDLE)
    for y in range(470, HEIGHT, 6):
        plate.rect(middle, y, 1, 3, line)
    for name, (top, width) in dict(health=(ROWS["health"], HEALTH_BAR[0]), energy=(ROWS["energy"], ENERGY_BAR[0]), poise=(ROWS["poise"], ENERGY_BAR[0]),
                                   belt=(ROWS["belt"], BELT)).items():
        left, high = round(MIDDLE - width / 2), {"health": HEALTH_BAR[1], "belt": SLOT}.get(name, ENERGY_BAR[1])
        plate.frame(left, top, width, high, line, notch=0)
        if name != "belt":  # whose width is worked out under it
            plate.write(f"{width} × {high}", left + width + 6, top + high // 2 - 4, line)
        plate.write(f"{top}", left - 6 - letters("small", str(top)).shape[1], top + high // 2 - 4, line)
    for index in range(len(SLOTS)):
        plate.rect(round(MIDDLE - BELT / 2) + index * (SLOT + GAP) + SLOT, ROWS["belt"], GAP, SLOT, line, 0.7)
    plate.write(f"{len(SLOTS)} × {SLOT} + {len(SLOTS) - 1} × {GAP} = {BELT}", round(MIDDLE - BELT / 2), 612, line)
    return plate


def told(made, faces, rectangles, land):
    """What the developers' display says, all of it counted from what was made."""
    lines = [f"Country {COUNTRY} × {COUNTRY} chunks, {ROUNDS} rounds of rain", f"Loaded {len(made)} chunks of {CHUNK} × {CHUNK} blocks",
             f"Blocks {int(land.solid.sum()):,} in memory", f"Bare faces {faces:,}", f"Rectangles {rectangles:,}, {faces / rectangles:.1f} faces each"]
    plate = Plate(252, 13 * len(lines) + 9).rect(0, 0, 252, 13 * len(lines) + 9, GLASS, 0.62)
    for index, words in enumerate(lines):
        plate.write(words, 8, 7 + 13 * index, "#ffd23c" if index == 4 else INK)
    return plate


def nameplate(time):
    """What stands over the troll's head: its name, its level and how much of it is left."""
    name, level = Plate(220, 18), f"Lv {FOE_LEVEL}"
    name.write(FOE.upper(), 110 - letters("small", FOE.upper()).shape[1], 2, scale=2, edged=True)
    return box(name.element(0, 0), Plate(40, 12).write(level, 20 - letters("small", level).shape[1] // 2, 1, edged=True).element(90, 20),
               Plate(170, 11).rect(1, 1, 168, 9, GLASS, 0.85).frame(0, 0, 170, 11, notch=1).element(25, 33),
               level_of(27, 35, 166, 7, liquid(FOE_BAR, 7), lambda: foe_health(time())), position="absolute", left=0, top=0, width=220, height=46)


def status(time):
    """All that stands still on the screen but the map."""
    wash = box(position="absolute", inset=2, background=CRITICAL, mix_blend_mode="plus-lighter",
               opacity=computed(lambda: 0.55 * (0.5 + 0.5 * sin(9 * time())) if health(time()) < 0.25 else 0))
    buffs = [buff(name, color, lambda share=share, index=index: (share - (time() - 5) / (60 + 17 * index)) % 1, index)
             for index, (name, color, share) in enumerate(BUFFS)]
    return [
        *buffs, written(PLACE, 28, 70, face="broken", scale=2), written(WEATHER, 29, 106, INK),
        *(found(*one, index) for index, one in enumerate(LOOT)),
        bar(ROWS["health"], HEALTH_BAR, HEALTH, lambda: health(time()), wash,
            reading(lambda: f"{round(MOST_HEALTH * health(time()))} / {MOST_HEALTH}", 192, 8, 100), ghost=lambda: hurt(time()), lost=0.14),
        bar(ROWS["energy"], ENERGY_BAR, ENERGY, lambda: 0.35 + 0.45 * (0.5 + 0.5 * sin(0.9 * time()))),
        bar(ROWS["poise"], ENERGY_BAR, POISE, lambda: 0.30 + 0.60 * (0.5 + 0.5 * sin(0.55 * time() + 1.7)),
            *(box(position="absolute", left=2 + round(step * ENERGY_BAR[2] / 6), top=3, width=3, height=10, background=TICK) for step in range(1, 6))),
        belt(time),
        Plate(34, 42).rect(0, 0, 34, 42, GLASS, 0.72).frame(0, 0, 34, 42, notch=2).write("Lv", 13, 6, DIM).write(str(LEVEL), 8, 18, "#ffd23c", scale=2).element(
            MIDDLE + BELT / 2 + 3, ROWS["belt"]),
        Plate(BELT, 8).rect(1, 1, BELT - 2, 6, GLASS, 0.82).frame(0, 0, BELT, 8, notch=1).element(MIDDLE - BELT / 2, ROWS["experience"]),
        level_of(MIDDLE - BELT / 2 + 2, ROWS["experience"] + 2, BELT - 4, 4, liquid(EXPERIENCE, 4), lambda: 0.11 * time() % 1),
        mouse("M1", 0), mouse("M2", len(SLOTS) - 1),
    ]
