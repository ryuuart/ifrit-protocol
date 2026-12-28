"""The pen of the sheet: its inks, a line, a field, a word, a body of points as it is drawn, and cloth with its light and dark."""

from collections.abc import Callable, Sequence

import numpy as np

from sigil import Gradient, Graphics, Path, kit
from sigil.elements import Element, box, canvas

INK, ASH, RED, CELL, ROSE, SKY = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "warm", "cell", "rose", "sky"))
WHITE, FAINT = "#fbfaf6", "#b4ae9f"

#: The greys a weave goes through, from its darkest to its lightest, and those of its back. Those near white lie closest.
FRONT = [f"rgb({level:.1f} {level * 0.994:.1f} {level * 0.965:.1f})" for level in 253 - 177 * np.linspace(1, 0, 44) ** 1.35]
BACK = [f"rgb({level:.1f} {level * 0.988:.1f} {level * 0.945:.1f})" for level in 176 - 112 * np.linspace(1, 0, 22) ** 1.2]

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


def puffs(pen: Graphics, positions: np.ndarray, scale: np.ndarray, opacity: np.ndarray, level: float = 1.0) -> None:
    """Mist or smoke: a soft round at every place, as large and as thick as is said for each, white or as dark as ``level`` makes it."""
    pen.instances(PUFF, positions, scale=scale, tint=np.column_stack([np.full((len(positions), 3), level), opacity]))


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


def rim(corners: np.ndarray, of: np.ndarray, beside: np.ndarray, columns: int) -> np.ndarray:
    """The sides of some cells that have none of ``beside`` beyond them: a hem, both edges of a cut, or a fold."""
    of, beside = of.reshape(-1, columns), np.pad(beside.reshape(-1, columns), 1)
    sides = ((beside[:-2, 1:-1], 0, 1), (beside[1:-1, 2:], 1, 2), (beside[2:, 1:-1], 2, 3), (beside[1:-1, :-2], 3, 0))
    return np.concatenate([corners[(of & ~beyond).ravel()][:, [first, second]] for beyond, first, second in sides])


def finer(rows: np.ndarray, across: int, down: int, is_between: bool = False) -> np.ndarray:
    """Values that stand at the crossings of a weave, or in the middle of its cells, read at places that lie closer."""
    for axis, times in ((0, down), (1, across)):
        last = rows.shape[axis] - 1
        at = np.clip((np.arange((last + 1) * times) + 0.5) / times - 0.5, 0, last) if is_between else np.linspace(0, last, last * times + 1)
        low = np.minimum(at.astype(int), max(last - 1, 0))
        share = (at - low).reshape([-1 if each == axis else 1 for each in range(rows.ndim)])
        rows = np.take(rows, low, axis) * (1 - share) + np.take(rows, np.minimum(low + 1, last), axis) * share
    return rows


def lit(faces: np.ndarray, whole: np.ndarray) -> np.ndarray:
    """How light each cell of a cloth is, from the share of itself that it shows, in a light that comes from the left.

    What is seen flat tells how far a cell has turned and not to which side. A fold bellies out between two places where it is
    seen edge on, so a cell that shows less than the one to the right of it is on the left flank, and has turned to the light.
    """
    def spread(rows: np.ndarray, taps: tuple[int, ...], axis: int) -> np.ndarray:
        reach = len(taps) // 2
        padded = np.pad(rows, [(reach, reach) if each == axis else (0, 0) for each in (0, 1)])
        return sum(tap * np.take(padded, np.arange(rows.shape[axis]) + place, axis) for place, tap in enumerate(taps))

    # Far along the threads that hang and little across them, as a fold runs down a cloth.
    weight, total = whole.astype(float), faces * whole
    for taps, axis in (((1, 2, 3, 4, 3, 2, 1), 0), ((1, 2, 1), 1)):
        weight, total = spread(weight, taps, axis), spread(total, taps, axis)
    shown = np.minimum(np.abs(total / np.maximum(weight, 1e-9)), 1.0)
    side = np.tanh(9 * np.gradient(shown, axis=1)) if shown.shape[1] > 1 else 0.0
    return np.clip(0.86 * shown + 0.52 * side * np.sqrt(1 - shown * shown) + 0.07, 0, 1)


def cloth(pen: Graphics, grid: np.ndarray, cell: float, hem: float = 1.1, color: str = INK, whole: np.ndarray | None = None, closer: tuple[int, int] = (2, 2)) -> None:
    """A cloth with its folds: a cell that covers less than it was woven at has turned away from the eye, and is as dark as it has turned.

    What shows its back lies behind, and is laid down with its own hem before what shows its front. The light is worked out
    for every cell and drawn at ``closer`` places in it, across and down. The cells of one grey are one path, so no seam shows
    between them; those that show the back are wound the other way and are turned round first, since two of one path that lie
    over each other the opposite ways would cut a hole. ``whole`` is which cells have all their threads, where some were cut.
    """
    corners, twice = cells(grid)
    rows, columns = grid.shape[0] - 1, grid.shape[1] - 1
    whole = np.ones(rows * columns, dtype=bool) if whole is None else whole
    light = finer(lit((twice / (2 * cell * cell)).reshape(rows, columns), whole.reshape(rows, columns)), *closer, is_between=True).ravel()
    parts, area = cells(finer(grid, *closer))
    are_whole = whole.reshape(rows, columns).repeat(closer[1], 0).repeat(closer[0], 1).ravel()
    parts = np.where((area < 0)[:, None, None], parts[:, ::-1], parts)
    back, front = (twice < 0) & whole, (twice >= 0) & whole
    for greys, which, cells_of in ((BACK, (area < 0) & are_whole, back), (FRONT, (area >= 0) & are_whole, front)):
        step = np.minimum((light * len(greys)).astype(int), len(greys) - 1)
        if which.any():
            # One field under them all, so that nothing shows between two greys.
            stroked(pen, greys[len(greys) // 2], 0.8)
            pen.fill(greys[len(greys) // 2])
            pen.path(Path.polygons(parts[which]))
        for place in np.unique(step[which]):
            pen.stroke(greys[place])
            pen.stroke_width(0.4)
            pen.fill(greys[place])
            pen.path(Path.polygons(parts[which & (step == place)]))
        if hem:
            stroked(pen, "#5d584d", 0.6 * hem, cap="round")
            pen.lines(rim(corners, cells_of, cells_of, columns))
            stroked(pen, color, hem, cap="round")
            pen.lines(rim(corners, cells_of, whole, columns))


def well(draw: Callable[[Graphics], None], width: float | str, height: float, **declared: object) -> Element:
    """A field of a stated size that a pen draws all over, cut off at its sides: a canvas cuts what is in it and not what it draws."""
    return box(canvas(draw, position="absolute", inset=0), width=width, height=height,
               **{"background": CELL, "overflow": "hidden", "position": "relative", **declared})
