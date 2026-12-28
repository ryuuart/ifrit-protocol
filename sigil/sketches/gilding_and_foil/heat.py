"""What heat, dwell and pressure do to one pair of letters: one worked temperature that reaches four words of a finish."""

from dataclasses import replace
from functools import lru_cache
from math import erfc, sqrt

import numpy as np

from sigil import Path, paths
from sigil.elements import Tree, box, grid, text
from sigil.finishing import COTTON, FOIL, sheet
from sigil.text import layout

from gilding_and_foil.artwork import GILT, HAIRLINED, ROMAN
from gilding_and_foil.flat import lit
from gilding_and_foil.look import ASH, RED
from gilding_and_foil.measure import pixels

DIES, DWELLS = (90, 105, 120, 140, 165), (0.05, 0.2, 0.8)      # degrees, and seconds
ROOM_HEAT, THROUGH, SPREADS = 20, 0.040, 0.10                    # degrees, mm of film and size to go through, and mm² a second
CREEPS = 112                                                    # where the size runs


def reached(die: float, dwell: float) -> float:
    """How hot the size gets under a die: what a thick thing comes to that far in, that long after its face was made hot."""
    return ROOM_HEAT + (die - ROOM_HEAT) * erfc(THROUGH / (2 * sqrt(SPREADS * dwell)))


def pressed(hot: float):
    """The foil that a size so hot makes, and by how many units it ran past the die: too cool and it stays on the peaks, too hot and it creeps and dulls."""
    past = max(0.0, hot - CREEPS)
    return replace(FOIL, reach=min(max(0.0, (hot - 72) / 80), 0.5), roughness=0.17 + past / 150, struck=-0.7 - past / 60), past / 26


WIDE, HIGH, CLOSE = 48, 43, 2.48


def lettered(crept: float) -> Tree:
    """The pair of letters as the die has them, and by how many units the foil ran past it."""
    letters = Tree(WIDE, HIGH, font_family=ROMAN, color=GILT, align_items="center", justify_content="center")
    letters.render([text("ea", font_size=37, line_height=1, margin_top=-5, text_stroke=f"{2 * crept}px {GILT}" if crept else "none")])
    return letters


@lru_cache(maxsize=1)
def struck_by_the_die() -> np.ndarray:
    return pixels(sheet((lettered(0), {GILT: replace(FOIL, reach=None)}), stock=COTTON).metallic_texture, WIDE, HIGH, 12) > 0.5


def came_out(made) -> tuple[float, float]:
    """How much of what the die struck has no metal on it, and how much metal lies past the die, each as a share of what it struck."""
    metal, die = pixels(made.metallic_texture, WIDE, HIGH, 12) > 0.5, struck_by_the_die()
    return float((die & ~metal).sum() / die.sum()), float((metal & ~die).sum() / die.sum())


def cell(die: float, dwell: float):
    hot = reached(die, dwell)
    finish, crept = pressed(hot)
    letters = lettered(crept)
    gone, over = came_out(sheet((letters, {GILT: finish}), stock=COTTON))
    clean = gone < 0.01 and over < 0.01
    said = "clean" if clean else f"{gone:.0%} gone" if gone >= 0.01 else f"{over:.0%} over"
    return box(lit(sheet((letters, {GILT: finish}), stock=COTTON, density=4), WIDE, HIGH, CLOSE),
               text(f"{hot:.0f}°, {said}", classes="tiny", color=RED if clean else ASH, font_weight=700 if clean else 400), gap=2)


def trade():
    """A column for how hot the die is and a row for how long it stays. Under each is how hot the size got, and what is read from the metal that came of it."""
    return grid(
        text(""), *(text(f"{die}°", classes="small") for die in DIES),
        *(each for dwell in DWELLS for each in (box(text(f"{dwell:g} s", classes="small"), padding_top=38), *(cell(die, dwell) for die in DIES))),
        grid_template_columns=f"44px repeat({len(DIES)}, {WIDE * CLOSE:g}px)", gap=(6, 4))


SLICES = 36


def uneven(wide: float = 470, high: float = 60, close: float = 1.425):
    """One word under a die that bears harder at its right. A finish is one amount all over, so the word is cut in slices and each is a stamp."""
    set_out = layout("NOT LEVEL", font_family=HAIRLINED, font_size=44, font_weight=700, letter_spacing=14)
    word = set_out.outline().transformed((1, 0, 0, 1, (wide - set_out.width + 14) / 2, 46 - set_out.lines[0].baseline))
    stamps, share = [], wide / SLICES
    for place in range(SLICES):
        weight = place / (SLICES - 1)
        run = 1.5 * max(0.0, weight - 0.55) / 0.45
        piece = paths.intersect(paths.offset(word, run) if run else word, Path.rect(share * place, 0, share, high))
        if piece:
            stamps.append((piece, replace(FOIL, reach=0.24 * weight, roughness=0.17 + 0.06 * run, bowed=0)))
    return lit(sheet(*stamps, stock=COTTON, width=wide, height=high, density=3), wide, high, close)
