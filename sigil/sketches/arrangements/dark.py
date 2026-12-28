"""One plan of the house by day and in the dark: a function of the colours it is handed, remembered, whose drawing reads them as variables."""

from functools import cache

from sigil import Graphics, Path, kit, paths
from sigil.arrange import along
from sigil.elements import Element, Placed, box, paint, row, text, var

from arrangements import house
from arrangements.pen import Map, arrow, chairs, filled, stroked, words
from arrangements.plan import wall_pieces, ways_out

WIDE, HIGH = 670, 550
SHEET = Map(WIDE / 2, 134, 12.5)


def _drawn(pen: Graphics, placed: Placed) -> None:
    """The seats, the walls and the ways out, in the variables that are in force where this stands."""
    ink = placed.inherited["variables"]
    wall, door, ground = ink["wall"], ink["door"], ink["ground"]
    prices = {3: ink["third"], 2: ink["second"], 1: ink["first"]}

    def seated(is_above: bool) -> None:
        for price, color in prices.items():
            chairs(pen, [each.place for each in house.seats().values() if house.price(each) == price and (each.row in "XY") == is_above], 0.52, color)

    with pen.state():
        pen.apply(SHEET.transform)
        filled(pen, ink["stage"])
        pen.path(house.STAGE)
        pen.path(house.FRONT)
        ways_out(pen, "", ink["clear"], ink["people"], least=0.08)
        seated(False)
        # The balcony is over all of that, and hides what goes by under it.
        filled(pen, ink["balcony"])
        rail, back = paths.displace(house.BALCONY, 0.5), paths.displace(house.BALCONY, -1.45)
        for _, low, high in house.balcony_runs():
            pen.polygon([place[:2] for line, start, end in ((rail, low, high), (back, high, low)) for place in along(line, 40, start=f"{100 * start}%", end=f"{100 * end}%")])
        seated(True)
        stroked(pen, wall, 0.32, wall_pieces())
        pen.path(house.WALL)
        stroked(pen, wall, 0.32)
        left, right = (house.WALL.point_at_length(length)[:2] for length in (0, house.WALL.length()))
        for (x, y), side in ((left, -1), (right, 1)):
            pen.polygon([(x, y), (x, 0), (side * 6.4, 0), (side * 6.4, -7.4), (0, -7.4)], closed=False)
    for each in house.doors():
        x, y = SHEET.at(*each.place[:2])
        outside = each.place.transform.apply(1.25, 0)
        ahead = each.place.transform.apply(2.5, 0)
        arrow(pen, Path.line(x, y, *SHEET.at(*outside)), door, 3, size=13)
        filled(pen, ground)
        words(pen, each.name, *SHEET.at(*ahead), 14, door, 700, "center", "middle")


@cache
def plan(title: str, said: str, colors: tuple[tuple[str, str], ...]) -> Element:
    """One element for each set of colours it is asked for, made the first time. It is a description, so it may stand in many places."""
    names = [name for name, _ in colors]
    return box(
        row(text(title, font_size=22, font_weight=700, color=var("door")), text(said, font_size=12, color=var("said")), justify_content="space-between", align_items="baseline"),
        row((row(box(width=14, height=12, background=var(name)), text(name, font_size=10.5, color=var("said")), gap=5, align_items="center") for name in names if name != "ground"),
            gap=12, margin_top="auto"),
        paint=[paint.box, _drawn], background=var("ground"), height=HIGH, padding=(16, 18), flex_grow=1, flex_basis=0, variables=dict(colors))


# Pairs and no dictionary, since what a remembered function is asked for has to be hashable.
DAY = (("ground", kit.PALETTE.cell), ("first", kit.PALETTE.figure), ("second", "#6d675b"), ("third", "#aba390"), ("people", "#5f5a4e"), ("clear", "#c3bba7"),
       ("balcony", "#d6d0c0"), ("wall", kit.PALETTE.figure), ("door", kit.PALETTE.figure), ("stage", kit.PALETTE.background), ("said", kit.PALETTE.ash))
NIGHT = (("ground", kit.DARK.background), ("first", "#2a2924"), ("second", "#2a2924"), ("third", "#2a2924"), ("people", kit.DARK.figure), ("clear", "#8d897d"),
         ("balcony", "#141411"), ("wall", kit.DARK.rule), ("door", kit.DARK.warm), ("stage", "#161614"), ("said", kit.DARK.ash))
