"""Six finishes over six: which of two that cross is seen, and what is left of the other."""

from dataclasses import replace

from sigil import Path
from sigil.elements import box, grid, text
from sigil.finishing import BLIND_EMBOSS, COTTON, DEBOSS, FILMED_FOIL, FOIL, INK, VARNISH, sheet

from gilding_and_foil.flat import lit

LAID = {"ink": replace(INK, color="#7a1f1f"), "foil": FOIL, "varnish": VARNISH, "emboss": BLIND_EMBOSS, "deboss": DEBOSS, "filmed foil": FILMED_FOIL}
CELL, NAMED = 96, 78


def crossed():
    """A row for what is laid first, upright, and a column for what goes over it, across. All of it is one sheet and is printed in that order."""
    stamps = []
    for down, under in enumerate(LAID.values()):
        for across, over in enumerate(LAID.values()):
            x, y = CELL * across, CELL * down
            stamps += [(Path.rect(x + 34, y + 9, 28, 78), under), (Path.rect(x + 9, y + 34, 78, 28), over)]
    size = CELL * len(LAID)
    made = sheet(*stamps, stock=replace(COTTON, color="#d8cbb0", tooth=0.3), width=size, height=size, density=2)
    return grid(
        text("first", classes="tiny"), grid(*(text(name, classes="small") for name in LAID), grid_template_columns=f"repeat({len(LAID)}, {CELL}px)"),
        box(*(box(text(name, classes="small"), height=CELL, padding_top=38) for name in LAID)), lit(made, size, size),
        grid_template_columns=f"{NAMED}px {size}px", row_gap=4)
