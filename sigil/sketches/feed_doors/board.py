"""A board of drums that each turn one way, a card at a time, until they show the letter they are told."""

from functools import cache
from math import pi

import numpy as np

from sigil import Graphics, solids, text as typesetting
from sigil.signals import computed
from sigil.world import Mesh, cuboid, cylinder, group, instances, material, model, sphere, texture

# The letters of a drum in the order they are printed in. It turns toward the later ones alone.
DRUM = " ABCDEFGHIJKLMNOPQRSTUVWXYZØ0123456789:."
FLAPS = 34                              # cards a second. It is this board's own number
WIDE, HIGH = 0.68, 1.16                 # from one letter to the next, and from one row to the next
CARD = 0.62, 1.0
SHEET = 60, 96                          # how large a letter is drawn, in units of its sheet
FIELDS = {"TIME": 0, "FLIGHT": 6, "FROM": 14, "GATE": 25, "STATUS": 28}     # what a row has, and the drum each begins at
ACROSS = 36


def flaps_between(before: str, after: str, drum: str = DRUM) -> int:
    """How many cards fall from one line of letters to another."""
    return sum((drum.index(b) - drum.index(a)) % len(drum) for a, b in zip(before, after, strict=True))


def line(time: str = "", flight: str = "", place: str = "", gate: str = "", status: str = "") -> str:
    return f"{time:5} {flight:7} {place:10} {gate:>2} {status:8}"


class Drums:
    """Where each drum of a board stands: at a letter, or on its way from one to the next."""

    def __init__(self, rows: int) -> None:
        self.at, self.told = np.zeros((rows, ACROSS)), np.zeros((rows, ACROSS), dtype=int)
        self.turned = 0                 # how many cards have fallen, on all of them

    def write(self, row: int, said: str) -> None:
        """Tells a row its letters. A drum that is turning goes on, and stops at the new one."""
        self.told[row] = [DRUM.index(letter) for letter in f"{said:{ACROSS}}"]

    def turn(self, seconds: float) -> None:
        left = (self.told - self.at) % len(DRUM)
        step = np.minimum(left, FLAPS * seconds)
        self.turned += int((np.floor(self.at + step + 1e-9) - np.floor(self.at + 1e-9)).sum())
        self.at = (self.at + step) % len(DRUM)
        settled = np.abs(self.at - np.round(self.at)) < 1e-6
        self.at[settled] = np.round(self.at[settled]) % len(DRUM)

    def standing(self) -> tuple[np.ndarray, np.ndarray]:
        """The letter each shows, and how far the next card has fallen over it."""
        letter = np.floor(self.at).astype(int)
        return letter, self.at - letter

    def shown(self, row: int) -> str:
        return "".join(DRUM[letter] for letter in self.standing()[0][row])


def printed(pen: Graphics, letter: str, x: float, y: float, wide: float, high: float) -> None:
    """A letter in the middle of its card, made narrow where it is wider than the card."""
    pen.text_style(font_family="Helvetica Neue", font_size=0.80 * high, font_weight=500)
    pen.text_align("left", "alphabetic")
    layout = pen.text_layout(letter)
    share = min(1.0, 0.82 * wide / max(layout.width, 1e-6))
    pen.push()
    pen.translate(x + wide / 2, y + 0.785 * high)
    pen.scale(share, 1)
    pen.text(layout, -layout.width / 2, 0)
    pen.pop()


@cache
def sheet(drum: str = DRUM) -> Graphics:
    """All the letters of a drum in a row."""
    wide, high = SHEET
    pen = Graphics(wide * len(drum), high)
    pen.clear("#232326")
    pen.no_stroke()
    pen.fill("#f6efdc")
    for place, letter in enumerate(drum):
        printed(pen, letter, wide * place, 0, wide, high)
    return pen


@cache
def half(place: int, upper: bool, count: int = len(DRUM)) -> Mesh:
    """The upper or the lower half of a card, hung from the axis it falls about."""
    wide, high = CARD
    left, right = (place + 0.02) / count, (place + 0.98) / count
    over, under = (0.02, 0.488) if upper else (0.512, 0.98)
    top, foot = high * (0.5 - over), high * (0.5 - under)
    return Mesh.triangles([(-wide / 2, top, 0), (wide / 2, top, 0), (-wide / 2, foot, 0), (wide / 2, foot, 0)], [0, 2, 1, 1, 2, 3], [(0, 0, 1)] * 4,
                          [(left, over), (right, over), (left, under), (right, under)])


def cards(places: np.ndarray, standing, worn, count: int = len(DRUM)) -> list:
    """The cards that are seen of many drums: ``standing`` answers the letter each shows and how far its next card has fallen.

    A drum at rest shows two halves of one letter. As it turns, the upper half is of the next already and the lower still of the last,
    and between them falls a card with the last on its face and the next on its back. A sheet of letters is worn by a mesh for each
    half of each letter, since every place of `instances` wears the same part of a picture.
    """
    def held(place: int, upper: bool):
        def found():
            letter, fallen = (np.ravel(each) for each in standing())
            turning = fallen > 1e-6
            following = np.where(turning, (letter + 1) % count, letter)
            rests = np.flatnonzero((following if upper else letter) == place)
            falls = np.flatnonzero(turning & (letter == place) & (fallen < 0.5)) if upper else np.flatnonzero(turning & (following == place) & (fallen >= 0.5))
            angle = pi * fallen[falls] - (0 if upper else pi)
            turns = np.zeros((len(rests) + len(falls), 3))
            turns[len(rests):, 0] = angle
            at = places[np.concatenate([rests, falls])].copy()
            at[len(rests):, 2] += 0.03
            return at, turns
        return computed(found)

    made = []
    for place in range(count):
        for upper in (True, False):
            where = held(place, upper)
            made.append(instances(model(half(place, upper, count), material=worn), computed(lambda where=where: where()[0]),
                                  rotation=computed(lambda where=where: where()[1]), cast_shadow=False))
    return made


def raised(words: str, high: float, x: float, y: float, z: float, worn, *, middle: bool = False):
    """Words cut out and set on the case, their foot at ``y``."""
    laid = typesetting.layout(words, font_family="Helvetica Neue", font_weight=600, font_size=100)
    share = high / 72
    return model(solids.extrude(laid.outline(), 5, bevel_size=0.6), scale=share, material=worn, cast_shadow=False,
                 position=(x - (laid.width * share / 2 if middle else 0), y + share * laid.baseline, z))


def board(drums: Drums, moved, lamps, *, rods: float, **placed):
    """The board in its case, hung from two rods. ``moved`` is read so that the cards follow it, and ``lamps`` is a colour for each row."""
    rows = len(drums.at)
    wide, high = ACROSS * WIDE, rows * HIGH
    middles = np.array([[((column - ACROSS / 2 + 0.5) * WIDE, (rows / 2 - row - 0.5) * HIGH, 0) for column in range(ACROSS)] for row in range(rows)]).reshape(-1, 3)
    worn = material(color_texture=texture(sheet(), density=1.5), roughness=0.55)

    def standing():
        moved()
        return drums.standing()

    case, iron, cream = material("#1f2022", roughness=0.42), material("#2f3033", roughness=0.5), material("#efe7d2", roughness=0.6)
    top, foot, side = high / 2 + 2.05, -high / 2 - 0.45, wide / 2 + 0.75
    left = side + 0.95
    parts = [cuboid(left + side, top - foot, 0.5, position=((side - left) / 2, (top + foot) / 2, -0.55), material=case),      # the back, and the lip round it
             cuboid(left + side, 0.24, 1.3, position=((side - left) / 2, top, -0.2), radius=0.08, material=case),
             cuboid(left + side, 0.24, 1.3, position=((side - left) / 2, foot, -0.2), radius=0.08, material=case),
             cuboid(0.24, top - foot + 0.24, 1.3, position=(-left, (top + foot) / 2, -0.2), radius=0.08, material=case),
             cuboid(0.24, top - foot + 0.24, 1.3, position=(side, (top + foot) / 2, -0.2), radius=0.08, material=case)]
    parts += [cuboid(wide + 0.1, HIGH - CARD[1] - 0.02, 0.3, position=(0, (rows / 2 - row) * HIGH, -0.06), radius=0.03, material=iron) for row in range(rows + 1)]
    parts += [raised(name, 0.42, (at - ACROSS / 2) * WIDE + 0.06, high / 2 + 0.33, -0.24, cream) for name, at in FIELDS.items()]
    parts.append(raised("ARRIVALS", 0.62, (0 - ACROSS / 2) * WIDE + 0.06, high / 2 + 1.1, -0.24, cream))
    parts += [cylinder(0.11, rods, position=(x, top + rods / 2, -0.3), material=material("#8e8d88", metallic=1, roughness=0.35)) for x in (-0.36 * wide, 0.36 * wide)]
    lens = instances(sphere(0.17, material=material(unlit=True)), np.array([(-wide / 2 - 0.62, (rows / 2 - row - 0.5) * HIGH, -0.12) for row in range(rows)]), color=lamps, cast_shadow=False)
    return group(*parts, lens, *cards(middles, standing, worn), **placed)
