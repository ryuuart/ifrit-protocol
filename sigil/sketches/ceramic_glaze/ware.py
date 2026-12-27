"""Any glaze on any form of any clay, in either air: each of the four is one word, and what comes out of a glaze goes with its name."""

from collections.abc import Callable
from typing import NamedTuple

from .carved import lotus, petals
from .flow import Coat, fired
from .forms import MALLET, STEPS, TILE, Form
from .nets import cracks, crystals, drawn, grown, spots
from .recipe import GLAZES, OXIDATION, PORCELAIN, REDUCTION, STONEWARE, Glaze
from .worn import glazed, picture

SMALL = 256, 512                                # the places of a drawing that is shown small
CARVED = {TILE: lotus, MALLET: petals}
STEEP = {TILE: 0.35, STEPS: 0.6}                # a slab stands straight up and has no belly to hold a glaze, and is fired for less long


class Fired(NamedTuple):
    """How a glaze is used: how thick it is laid on, how many minutes it runs, on what and in what air, and what comes out of it."""

    coat: float = 0.7
    minutes: float = 8
    clay: str = PORCELAIN
    air: str = REDUCTION
    ash: bool = False
    comes: Callable[[Coat], dict] = lambda coat: {}


def discs(coat: Coat, hold: float = 1.0) -> dict:
    return {"event": grown(picture(crystals(coat, count=22, size=0.17)), hold), "bloom": "#a9bfcf"}


def oil_spots(coat: Coat, long: float = 1) -> dict:
    return {"event": picture(spots(coat, 0.022 if long == 1 else 0.012, long, amount=0.7)),
            "bloom": "rgb(176 160 132 / 0.85)" if long == 1 else "rgb(150 104 52 / 0.7)"}


def crackle(coat: Coat, apart: float = 0.12) -> dict:
    return {"net": drawn(coat, cracks(coat, apart))}


FIRED = {
    "Clear": Fired(0.6, 8, "#cdb99b"),
    "Celadon": Fired(0.9, 8),
    "Honey": Fired(0.8, 10, STONEWARE, OXIDATION),
    "Oxblood": Fired(0.85, 10),
    "Iron black": Fired(0.8, 8, "#6b5546", comes=oil_spots),
    "Jun": Fired(1.3, 5, "#c5b195"),
    "Crystal": Fired(0.8, 8, PORCELAIN, OXIDATION, comes=discs),
    "Ash": Fired(1.6, 9, "#ad8b72", ash=True),
    "Shino": Fired(1.0, 1.5, "#b98a68"),
}


def ware(form: Form, name: str, *, clay: str = "", air: str = "", glaze: Glaze | None = None, coat: float = 0, minutes: float | None = None,
         comes: Callable[[Coat], dict] | None = None, seed: int = 3, fine: tuple[int, int] = SMALL, **said) -> tuple[Form, Callable[..., object]]:
    """A form in a glaze by its name, as a piece for a shelf. What is given takes the place of what goes with the name."""
    how = FIRED[name]
    made = fired(form, coat or how.coat, how.minutes * STEEP.get(form, 1) if minutes is None else minutes, carved=CARVED.get(form),
                 ash=how.ash, seed=seed, uneven=0.5 if how.ash else 0.3, fine=fine)
    if how.ash:
        said = {"flashed": 0.6, "grained": 3, **said}
    said = {**(comes or how.comes)(made), **said}
    return form, lambda **placed: glazed(made, glaze or GLAZES[name], clay or how.clay, air or how.air, **said, **placed)
