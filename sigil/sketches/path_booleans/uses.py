"""What each thing is for, asked of whatever a job has made of it: whether it still does that, and in a few words what it does."""

from collections.abc import Sequence
from math import pi, tau

import numpy as np

from path_booleans import gears, lock
from path_booleans.parts import BOLTS, BORES, FIRST_BIT, WATER
from path_booleans.workshop import grown, holes, pieces, placed
from sigil import Path, paths

Answer = tuple[bool, str]
ROOM = 0.1                                      # how much wider a keyhole is than its key, all round


def unlocks(key: Path, depths: Sequence[int]) -> Answer:
    if not lock.opened(depths, key):
        return False, "turns no lock"
    return holes(key) == 1, "turns its lock" if holes(key) == 1 else "turns, but hangs on no ring"


def seals(gasket: Path) -> Answer:
    ways = BORES + BOLTS + WATER
    shut = sum(paths.intersect(gasket, way).area() > 0.01 for way in ways)
    return shut == 0 and len(pieces(gasket)) == 1, f"{shut} of {len(ways)} holes obstructed" if shut else "seals"


def runs(pinion: Path, shaft: Path, first: int, second: int, module: float) -> Answer:
    """A gear with a gap at the top: on its shaft, and against another gear while it turns by one tooth."""
    if paths.intersect(pinion, shaft).area() > 0.1:
        return False, "does not go on its shaft"
    clash = max(paths.intersect(placed(pinion, turn=pi / 2 + turn), gears.meshed(first, second, module, turn)[1]).area()
                for turn in np.linspace(0, tau / first, 5))
    return clash < 0.1, "runs with its wheel" if clash < 0.1 else "jams in its wheel"


def sprays(plate: Path, letters: Path) -> Answer:
    if len(pieces(plate)) > 1:
        return False, f"falls into {len(pieces(plate))}"
    left = 1 - paths.intersect(plate, letters).area() / letters.area()
    return left > 0.8, f"sprays {left:.0%} of its word"


def enters(bit: Path) -> Answer:
    if len(pieces(bit)) > 1:
        return False, f"falls into {len(pieces(bit))}"
    goes = paths.subtract(bit, grown(FIRST_BIT, ROOM)).area() < 0.01
    return goes, "goes into its keyhole" if goes else "is stopped at its keyhole"


def reads(letter: Path) -> Answer:
    good = len(pieces(letter)) == 1 and holes(letter) == 1
    return good, "reads as it did" if good else "is another letter"
