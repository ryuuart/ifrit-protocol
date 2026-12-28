"""Ten finishes on six stocks, and under each the twelve amounts it is made of, read from the finish."""

from dataclasses import replace

from sigil import Gradient, Graphics, Path
from sigil.elements import box, grid, image, text
from sigil.finishing import (BLIND_EMBOSS, BURNISHED_LEAF, COTTON, DEBOSS, FILMED_FOIL, FOIL, INK, MATT_LEAF, METALLIC_INK, RAISED_FOIL, SMOOTH,
                             VARNISH, Finish, sheet)

from gilding_and_foil.artwork import NIGHT
from gilding_and_foil.die import pomegranate
from gilding_and_foil.flat import lit
from gilding_and_foil.stocks import STOCKS

NAMES = 150
CELL = (1360 - NAMES) / 10              # how wide a column is
TALL, REACH = 114, 51                   # how tall a row of dies is, and the radius of the die
ROW = 28
FINISHES: dict[str, Finish] = {
    "Ink": INK, "Metallic ink": METALLIC_INK, "Foil": FOIL, "Foil, raised": RAISED_FOIL, "Leaf, matt": MATT_LEAF, "Leaf, burnished": BURNISHED_LEAF,
    "Varnish": VARNISH, "Blind emboss": BLIND_EMBOSS, "Deboss": DEBOSS, "Foil with a film": FILMED_FOIL,
}
SAID = {"smooth": "calendered between rolls: no grain to speak of", "cotton": "dried on a felt, and keeps its grain", "laid": "ribbed by the wires it was lifted on: foil parts down the lines between them",
        "laid, chained": "wires across, sewn to chains that run down: foil bridges them",
        "cloth": "threads: foil sits on their crowns, with a hole where four of them meet", "goatskin": "pebbles, and foil parts at each crease"}


def strip(stock: str):
    """The one die in every finish, side by side on one sheet of a stock."""
    stamps, wide = [], CELL * len(FINISHES)
    for place, finish in enumerate(FINISHES.values()):
        x, y = CELL * (place + 0.5), 0.50 * TALL
        if finish.clearcoat and stock in ("smooth", "cotton", "laid", "laid, chained"):       # a gloss is hardly seen on a pale sheet, so half of it lies over ink
            stamps.append((Path.rect(x, 5, 0.5 * CELL - 5, TALL - 10), replace(INK, color=NIGHT)))
        # Leaf comes in squares, so it is given squares that a die of this size can show.
        stamps.append((pomegranate(x, y, REACH, solid=True), replace(finish, leaf=22, seed=place) if finish.leaf else finish))
    return sheet(*stamps, stock=STOCKS[stock](wide, TALL), width=wide, height=TALL, density=2)


def grey(share: float) -> str:
    light = 255 * min(max(share, 0), 1)
    return f"rgb({light:.2f} {light:.2f} {light:.2f})"


def level(units: float) -> str:
    """A height over the sheet, which is a middle grey, white being 4 units up."""
    return grey(0.5 + units / 8)


def running(first: float, last: float, down: int = 0):
    """A grey that runs across what it fills, or across and down it."""
    def over(shape: Path):
        left, top, wide, high = shape.bounds()
        return Gradient.linear(left, top, left + wide, top + down * high, [(grey(first), 0), (grey(last), 1)])

    return over


def signed(units: float) -> str:
    return f"{units:+g}".replace("-", "−")


def nothing_or(value: float) -> str:
    return "–" if value == 0 else f"{value:g}"


# A property, what of the material takes it, how a bare sheet is painted, how much each finish has, how that is painted and said.
ROWS = [
    ("Colour", "color_texture", COTTON.color, lambda finish: finish.color, str, str),
    ("Metal", "metallic_texture", "black", lambda finish: finish.metallic if finish.color else None, grey, "{:g}".format),
    ("Roughness", "roughness_texture", grey(0.95), lambda finish: finish.roughness if finish.color else None, grey, "{:g}".format),
    ("Reach into the grain", "in the three above", "white", lambda finish: (finish.reach or 1) if finish.color else None, grey,
     lambda reach: "all the way" if reach == 1 else f"{reach:g}"),
    ("Grain pressed flat", "normal_texture", "black", lambda finish: finish.pressed, grey, nothing_or),
    ("Struck, sharp", "normal_texture", level(0), lambda finish: finish.struck or None, level, signed),
    ("Raised, round", "normal_texture", level(0), lambda finish: finish.raised or None, level, signed),
    ("Bowed face", "normal_texture", grey(0.5), lambda finish: finish.bowed or None, lambda bowed: running(0.5 - bowed / 0.6, 0.5 + bowed / 0.6), signed),
    ("Face of the film", "normal_texture", grey(0.5), lambda finish: finish.skin, None, str),
    ("Drawn out", "anisotropy_texture", "black", lambda finish: finish.anisotropy or None, grey, "{:g}".format),
    ("Varnish", "clearcoat_texture", "black", lambda finish: finish.clearcoat or None, grey, "{:g}".format),
    ("Clear film, nm", "iridescence_thickness_texture", "black", lambda finish: finish.film,
     lambda film: running(film[0] / film[1], 1, 1), lambda film: f"{film[0]}–{film[1]}"),
]


def fillings() -> Graphics:
    """The die again for every number of the table, filled with that amount: what the material is handed for that property."""
    pen = Graphics(CELL * len(FINISHES), ROW * len(ROWS))
    pen.no_stroke()
    for down, (_, _, bare, read, paint, _) in enumerate(ROWS):
        for across, finish in enumerate(FINISHES.values()):
            left, top = CELL * across, ROW * down + 2
            pen.fill(bare)
            pen.rect(left, top, 26, 24)
            if (value := read(finish)) is None:
                continue
            die = pomegranate(left + 13, top + 12, 11.5, solid=True)
            if paint is None:           # what a face is shaped as is seen in the drawing the sheet has of it
                worn = sheet((Path.rect(0, 0, 26, 24), Finish("#ffd679", skin=value)), stock=SMOOTH, width=26, height=24, density=2)
                pen.image(worn.normal_texture.source, left, top, 26, 24)
                continue
            filled = paint(value)
            pen.fill(filled(die) if callable(filled) else filled)
            pen.path(die)
    return pen


def table():
    made = {stock: strip(stock) for stock in STOCKS}
    pictures = [cell for stock, worn in made.items() for cell in (
        box(text(stock.capitalize(), font_weight=700, font_size=13), text(SAID[stock], classes="tiny"), gap=3, padding=(2, 14, 0, 0)),
        lit(worn, CELL * len(FINISHES), TALL))]
    cells = []
    for title, word, _, read, _, says in ROWS:
        cells.append(box(text(title, font_weight=500, line_height=1.1), text(word, classes="code", font_size=8.4, letter_spacing=-0.1), classes="property"))
        for finish in FINISHES.values():
            value = read(finish)
            said = "–" if value is None else says(value)
            cells.append(box(text(said), classes=["property", "amount", *(["bare"] if said == "–" else [])]))
    names = box(text(""), *(text(name, classes="named") for name in FINISHES), classes="finishes")
    return box(
        names,
        grid(*pictures, grid_template_columns=f"{NAMES}px 1fr", row_gap=4),
        box(box(*cells, classes="finishes"),
            image(fillings(), position="absolute", left=NAMES, top=0, width=CELL * len(FINISHES), height=ROW * len(ROWS)), position="relative", margin_top=8),
        gap=6), made["cotton"]


WORN = ("color_texture", "metallic_texture", "roughness_texture", "normal_texture", "anisotropy_texture", "clearcoat_texture",
        "clearcoat_normal_texture", "iridescence_thickness_texture")


def worn(made):
    """The eight drawings the row on cotton is made of, each of the whole row."""
    wide, whole = 668, CELL * len(FINISHES)
    high = wide * TALL / whole

    def shown(name: str) -> Graphics:
        pen = Graphics(wide, high)
        pen.scale(wide / whole)
        pen.image(getattr(made, name).source, 0, 0, whole, TALL)
        return pen

    return grid(*(box(image(shown(name), width=wide, height=high), text(name, classes="code", font_size=10.5), gap=3) for name in WORN),
                grid_template_columns=f"repeat(2, {wide}px)", gap=(10, 1360 - 2 * wide))
