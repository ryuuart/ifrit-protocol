"""The table all of the sheet is drawn from: what goes round what, how far off, how long it takes, how large and how heavy it is.

`worlds.csv` holds what the Jet Propulsion Laboratory and NASA's fact sheets give, and an empty cell where they give nothing. Proteus has
none for its mass, as the one there is may be wrong by all of itself. A density is worked out here from the mass and the radius, for all alike.
"""

import csv
from math import pi
from pathlib import Path

from sigil import kit

INK, ASH, RULE, WARM, PAPER, CELL, ROSE, SKY = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell", "rose", "sky"))
FAINT = "#b4ae9f"                               # what is said wrongly, and what is only there to be compared with

FOLLOWED = "Titan"                              # in red wherever it stands, and nothing else is
FILE = Path(__file__).with_name("worlds.csv")
NUMBERS = "distance_km", "period_d", "radius_km", "mass_kg", "turn_d", "temperature_c", "found"
SUN_KG = 1.98841e30                             # it goes round nothing here, so it has no row


def read(lines) -> list[dict]:
    """The rows of a table in CSV, its numbers as numbers, and `None` where a cell is empty."""
    return [{name: (float(cell) if name in NUMBERS else cell) if cell else None for name, cell in row.items()} for row in csv.DictReader(lines)]


with FILE.open(encoding="utf-8", newline="") as opened:
    WORLDS = read(opened)
for each in WORLDS:
    each["density"] = None if each["mass_kg"] is None else each["mass_kg"] / (4 / 3 * pi * (each["radius_km"] * 1e3) ** 3) / 1e3

NAMED = {row["body"]: row for row in WORLDS}
ROUND = list(dict.fromkeys(row["about"] for row in WORLDS))     # what is gone round, from the Sun outward
PLANETS = "Mercury", "Venus", "Earth", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"
SHORT = dict(zip(PLANETS, ("Me", "V", "E", "Ma", "J", "S", "U", "N", "P")))
LARGE_MOONS = "Moon", "Io", "Europa", "Ganymede", "Callisto", "Titan", "Triton"


def family(about: str) -> list[dict]:
    """What goes round one body, the nearest first."""
    return sorted((row for row in WORLDS if row["about"] == about), key=lambda row: row["distance_km"])


def ink(row: dict, otherwise=INK):
    """The colour of a body: red for the one that is followed."""
    return WARM if row["body"] == FOLLOWED else otherwise


def tens(value: float, places: int = 3) -> str:
    """A number as so much times a power of ten, the power in raised figures. A nought at its end is not written, as the table may not give one."""
    share, power = f"{value:.{places}e}".split("e")
    return f"{share.rstrip('0').rstrip('.')} × 10{str(int(power)).translate(str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))}"
