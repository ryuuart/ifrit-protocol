"""A gilded ground for an initial, in the five stages it goes through, each the one before with one thing more."""

from dataclasses import replace
from math import pi, radians

from sigil import Path, paths
from sigil.elements import box, grid, text
from sigil.finishing import BURNISHED_LEAF, CLAY, INK, MATT_LEAF, SMOOTH, sheet
from sigil.text import layout

from gilding_and_foil.artwork import ROMAN
from gilding_and_foil.die import pomegranate, turned
from gilding_and_foil.flat import lamp, lit, low, room

STAGE, HIGH, SIDE = 272, 252, 212
SQUARE = 90                             # how wide a leaf is: a book of them is 80 mm, and these are cut
GESSO = replace(CLAY, color="#f3eee0", roughness=0.85)
# Rubbing draws the room out across its strokes, and the edge of the window with it, so there is next to none of that here. With
# none at all the leaf would be taken for leaf that was never rubbed, and stand higher where two squares lap.
GILDED = replace(BURNISHED_LEAF, leaf=SQUARE, seed=21, anisotropy=0.01)
#: A window in four, so that there is something with an edge for the burnished gold to hold.
WINDOW = room(((3, 6, 9, 14), (14, 6, 9, 14), (3, 22, 9, 14), (14, 22, 9, 14)), light=1700, soft=2)
TOLD = [("Gesso", "plaster and glue, built up in coats: this is what makes the gold look thick"), ("Red clay", "soft under the stone, and warm where it is seen through a tear"),
        ("Leaf, laid", "in squares that lap, torn where they were short, and dull with creases"), ("Burnished", "rubbed with a smooth stone until it holds the window"),
        ("Tooled and painted", "points struck in the gold, and the letter in blue laid over it")]


def points(x: float, y: float) -> Path:
    """What is struck into the gold by hand, a point at a time: a border of them, and the fruit in each corner."""
    struck, near = Path(), SIDE / 2 - 11
    steps = 26
    for step in range(steps):
        along = -near + 2 * near * (step + 0.5) / steps
        for a, b in ((along, -near), (near, along), (-along, near), (-near, -along)):
            struck.extend(Path.circle(x + a, y + b, 1.9))
    for corner in range(4):
        across, down = (1 if corner in (0, 3) else -1), (1 if corner in (0, 1) else -1)
        fruit = pomegranate(0, 0, 21)
        struck.extend(turned(fruit.transformed((0, 1, -1, 0, 0, 0)), x + across * (near - 26), y + down * (near - 26), 45 if across * down < 0 else -45))
    return struck


def stages():
    stamps = []
    for place, finish in enumerate((GESSO, CLAY, replace(MATT_LEAF, leaf=SQUARE, seed=21), GILDED, GILDED)):
        x, y = STAGE * (place + 0.5), HIGH / 2
        stamps.append((Path.rounded_rect(x - SIDE / 2, y - SIDE / 2, SIDE, SIDE, 7), finish))
        if place == 4:
            stamps.append((points(x, y), replace(BURNISHED_LEAF, leaf=None, struck=-1.8, raised=0, bowed=0)))
            initial = layout("C", font_family=ROMAN, font_size=158, font_weight=700)
            outline = initial.outline()
            left, top, wide, high = outline.bounds()
            letter = outline.transformed((1, 0, 0, 1, x - left - wide / 2, y - top - high / 2))
            stamps += [(paths.offset(letter, 3), replace(INK, color="#f3eee0", roughness=0.7)), (letter, replace(INK, color="#1f3f86", roughness=0.55))]
    wide = STAGE * 5
    made = sheet(*stamps, stock=replace(SMOOTH, color="#efe5cf"), width=wide, height=HIGH, density=2)
    return box(lit(made, wide, HIGH, turned=radians(4), lamps=(lamp(pi / 6, light=300), low(2700)), around=WINDOW),
               grid(*(box(text(name, classes="small"), text(said, classes="caption"), gap=1, padding=(0, 24, 0, 30)) for name, said in TOLD), grid_template_columns="repeat(5, 1fr)"), gap=7)
