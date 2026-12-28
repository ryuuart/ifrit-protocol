"""The pen of the sheet: its inks, a line, a field, a word, a body of points as it is drawn, and cloth with its light and dark."""

from collections.abc import Callable, Sequence

import numpy as np

from sigil import Gradient, Graphics, Path, kit
from sigil.elements import Element, box, canvas

INK, ASH, RED, CELL, ROSE, SKY = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "warm", "cell", "rose", "sky"))
WHITE, FAINT = "#fbfaf6", "#b4ae9f"

#: The greys a weave goes through, from one that is turned away from the eye to one that faces it, and those of its back.
FRONT = [f"rgb({round(level)} {round(level)} {round(level * 0.982)})" for level in np.linspace(84, 252, 18)]
BACK = [f"rgb({round(level)} {round(level)} {round(level * 0.975)})" for level in np.linspace(70, 190, 9)]

DART = Path.polygon([(4.4, 0), (-3, 2.4), (-1.8, 0), (-3, -2.4)])
BALL = Path.circle(0, 0, 1)
#: A soft round of white, 20 units across, for what is too fine to be drawn as points: many of them make mist and smoke.
PUFF = Graphics(24, 24)
PUFF.no_stroke()
PUFF.fill(Gradient.radial(0, 0, 10, [("rgb(255 253 246)", 0), ("rgb(255 253 246 / 0.55)", 0.45), ("rgb(255 253 246 / 0)", 1)]))
PUFF.circle(0, 0, 10)


def stroked(pen: Graphics, color: str = INK, width: float = 1.0, dash: Sequence[float] = (), cap: str = "butt") -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_linecap(cap)
    pen.stroke_linejoin("round")
    pen.stroke_dasharray(list(dash))


def filled(pen: Graphics, color: object = INK) -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color: str = INK, weight: int = 400, align: str = "left",
          ground: str | None = None, face: str = kit.SANS) -> None:
    """Words by the foot of their line, on a slip of the ground where one is given."""
    pen.text_align("left", "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    layout = pen.text_layout(kit_minus(str(said)))
    left = x - {"left": 0.0, "center": layout.width / 2, "right": layout.width}[align]
    if ground is not None:
        filled(pen, ground)
        pen.rect(left - 4, y - size - 1, layout.width + 8, size + 5)
    filled(pen, color)
    pen.text(layout, left, y)


def kit_minus(said: str) -> str:
    """A hyphen before a digit as a minus, as wide as a figure."""
    return "".join("\N{MINUS SIGN}" if each == "-" and said[place + 1:place + 2].isdigit() and not said[max(place - 1, 0):place].strip() else each
                   for place, each in enumerate(said))


def through(pen: Graphics, places: object) -> None:
    """One line through some places, where there are two or more."""
    places = np.asarray(places, dtype=float).reshape(-1, 2)
    if len(places) > 1:
        pen.path(Path.polygon(places, closed=False))


def arrow(pen: Graphics, start: Sequence[float], way: Sequence[float], color: str = INK, width: float = 1.6, head: float = 6.0) -> None:
    """A line from a place, as long as what it stands for, with a head on it where it is long enough for one."""
    (x, y), (across, down) = start, way
    long = float(np.hypot(across, down))
    if long < 1:
        return
    head = min(head, 0.6 * long)
    ahead, side = np.array((across, down)) / long, np.array((-down, across)) / long
    tip = np.array((x + across, y + down))
    stroked(pen, color, width)
    pen.line(x, y, *(tip - ahead * head * 0.8))
    filled(pen, color)
    pen.polygon([tip, tip - ahead * head + side * head * 0.45, tip - ahead * head - side * head * 0.45])


def puffs(pen: Graphics, positions: np.ndarray, scale: np.ndarray, opacity: np.ndarray) -> None:
    """Mist or smoke: a soft round at every place, as large and as thick as is said for each."""
    pen.instances(PUFF, positions, scale=scale, tint=np.column_stack([np.ones((len(positions), 3)), opacity]))


def birds(pen: Graphics, positions: np.ndarray, velocities: np.ndarray, color: str = INK, size: float = 1.0) -> None:
    """Every bird at once: one dart at all their places, turned the way each flies."""
    filled(pen, color)
    pen.instances(DART, positions, rotate=np.arctan2(velocities[:, 1], velocities[:, 0]), scale=size)


def edge(grid: np.ndarray) -> np.ndarray:
    """The hem of a cloth of rows x columns places, all the way round."""
    return np.concatenate([grid[0], grid[1:, -1], grid[-1, -2::-1], grid[-2:0:-1, 0]])


def cells(grid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The four corners of every cell of a cloth, and twice the area it covers, below nothing where its back is seen."""
    corners = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], axis=2).reshape(-1, 4, 2)
    one, other = corners[:, 2] - corners[:, 0], corners[:, 3] - corners[:, 1]
    return corners, one[:, 0] * other[:, 1] - one[:, 1] * other[:, 0]


def rim(corners: np.ndarray, whole: np.ndarray, columns: int) -> np.ndarray:
    """The sides of cells that have no whole cell beyond them: the hem, and both edges of whatever is cut."""
    whole = np.pad(whole.reshape(-1, columns), 1)
    here = whole[1:-1, 1:-1]
    sides = ((whole[:-2, 1:-1], 0, 1), (whole[1:-1, 2:], 1, 2), (whole[2:, 1:-1], 2, 3), (whole[1:-1, :-2], 3, 0))
    return np.concatenate([corners[(here & ~beyond).ravel()][:, [first, second]] for beyond, first, second in sides])


def cloth(pen: Graphics, grid: np.ndarray, cell: float, hem: float = 1.1, color: str = INK, whole: np.ndarray | None = None) -> None:
    """A cloth with its folds: a cell that covers less than it was woven at has turned away from the eye, and is as dark as it has turned.

    The cells of one grey are one path, so no seam shows between them. Those that show the back are wound the other way,
    and are turned round first: two cells of one path that lie over each other the opposite ways would cut a hole.
    ``whole`` is which cells have all their threads, where some were cut.
    """
    corners, twice = cells(grid)
    over = twice < 0
    around = corners
    corners = np.where(over[:, None, None], corners[:, ::-1], corners)
    if whole is not None:
        over, front = over & whole, ~over & whole
    else:
        whole, front = np.ones(len(over), dtype=bool), ~over
    rows, columns = grid.shape[0] - 1, grid.shape[1] - 1
    turned = np.pad((np.abs(twice) / (2 * cell * cell)).reshape(rows, columns), 1, mode="edge")
    # A cell is shaded with those round it, as a weave does not break at a thread.
    turned = (2 * turned[1:-1, 1:-1] + turned[:-2, 1:-1] + turned[2:, 1:-1] + turned[1:-1, :-2] + turned[1:-1, 2:]).ravel() / 6
    faces = np.minimum(turned, 1.0) ** 0.8
    stroked(pen, FRONT[5], 1.0)
    pen.fill(FRONT[5])
    pen.path(Path.polygons(corners[whole]))
    for greys, which in ((BACK, over), (FRONT, front)):
        step = np.minimum((faces * len(greys)).astype(int), len(greys) - 1)
        for place, grey in enumerate(greys):
            if (which & (step == place)).any():
                pen.stroke(grey)
                pen.stroke_width(0.4)
                pen.fill(grey)
                pen.path(Path.polygons(corners[which & (step == place)]))
    if hem:
        stroked(pen, color, hem, cap="round")
        pen.lines(rim(around, whole, columns))


def well(draw: Callable[[Graphics], None], width: float | str, height: float, **declared: object) -> Element:
    """A field of a stated size that a pen draws all over, cut off at its sides: a canvas cuts what is in it and not what it draws."""
    return box(canvas(draw, position="absolute", inset=0), width=width, height=height,
               **{"background": CELL, "overflow": "hidden", "position": "relative", **declared})
