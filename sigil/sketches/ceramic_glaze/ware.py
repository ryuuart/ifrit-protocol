"""Any glaze on any form of any clay, in either air: each of the four is one word, and what comes out of a glaze goes with its name."""

from collections.abc import Callable
from typing import NamedTuple

from .ash import ashed
from .carved import lotus, petals
from .coat import Coat
from .flow import fired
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
    ash: bool = False                           # it was not laid on by hand, but came with the fire
    comes: Callable[[Coat, Glaze], dict] = lambda coat, glaze: {}
    fine: tuple[int, int] = SMALL


CRYSTAL = {"bloom": "#a9c2d6", "turned": "#6f97bd", "spent": 0.8}
SILVER = {"bloom": "rgb(170 176 178 / 0.92)", "turned": "rgb(146 78 34 / 0.92)", "metal": 0.55}
DUST = {"bloom": "rgb(168 152 122 / 0.92)", "turned": "rgb(112 98 58 / 0.92)", "flashed": 0.75, "grained": 4}


def discs(coat: Coat, glaze: Glaze, hold: float = 3) -> dict:
    """Crystals after so many hours. The more zinc there is, the more seeds they start from."""
    return {"event": grown(picture(crystals(coat, count=round(0.9 * glaze.zinc), size=0.17)), hold), **CRYSTAL} if glaze.zinc else {}


def oil_spots(coat: Coat, glaze: Glaze) -> dict:
    return {"event": picture(spots(coat, 0.02, amount=0.55)), **SILVER}


def crackle(coat: Coat, apart: float = 0.12) -> dict:
    return {"net": drawn(coat, cracks(coat, apart))}


FIRED = {
    "Clear": Fired(0.6, 6, "#cdb99b"),
    "Celadon": Fired(0.85, 3.5),
    "Honey": Fired(0.8, 5, STONEWARE, OXIDATION),
    "Oxblood": Fired(0.85, 5),
    "Iron black": Fired(0.8, 0.5, "#6b5546", OXIDATION, comes=oil_spots, fine=(512, 1024)),
    "Jun": Fired(1.05, 2, "#c5b195"),
    "Crystal": Fired(0.8, 6, PORCELAIN, OXIDATION, comes=discs),
    "Ash": Fired(1.2, 3, "#ad8b72", ash=True, fine=(384, 768)),
    "Shino": Fired(1.0, 1.5, "#b98a68", OXIDATION),
}


def ware(form: Form, name: str, *, clay: str = "", air: str = "", glaze: Glaze | None = None, coat: float = 0, minutes: float | None = None,
         comes: Callable[[Coat, Glaze], dict] | None = None, seed: int = 3, fine: tuple[int, int] | None = None,
         **said) -> tuple[Form, Callable[..., object]]:
    """A form in a glaze by its name, as a piece for a shelf. What is given takes the place of what goes with the name."""
    how = FIRED[name]
    recipe, long = glaze or GLAZES[name], how.minutes * STEEP.get(form, 1) if minutes is None else minutes
    if how.ash:
        made, crust = ashed(form, coat or how.coat, long, seed=seed, fine=fine or how.fine)
        said = {"event": picture(crust), **DUST, **said}
    else:
        made = fired(form, coat or how.coat, long, carved=CARVED.get(form), seed=seed, uneven=0.3, fine=fine or how.fine)
    said = {**(comes or how.comes)(made, recipe), **said}
    return form, lambda **placed: glazed(made, recipe, clay or how.clay, air or how.air, **said, **placed)
