"""The cloth round a pattern piece: each side has an amount of its own, and what is asked is what happens where two of them meet."""

from collections.abc import Mapping
from math import cos, dist, sin
from typing import NamedTuple

from path_booleans.workshop import stretch
from sigil import Path, Transform, paths


def _line(*places) -> Path:
    return Path.polygon(places, closed=False)


def _curve(start, first, second, end) -> Path:
    line = Path()
    line.move_to(*start)
    line.bezier_curve_to(*first, *second, *end)
    return line


# Half of the front of a bodice, clockwise from the pit of the neck. It narrows to its hem.
SIDES: Mapping[str, Path] = {
    "Neck": _curve((0, 78), (42, 78), (72, 46), (76, 0)),
    "Shoulder": _line((76, 0), (188, 38)),
    "Armhole": _curve((188, 38), (166, 104), (176, 170), (252, 190)),
    "Side": _line((252, 190), (206, 420)),
    "Hem": _line((206, 420), (0, 420)),
    "Fold": _line((0, 420), (0, 78)),
}


def joined(lines) -> Path:
    """Lines end to end, as the one closed outline they go round."""
    return Path.polygon([place for line in lines for place in line.points(0.05)])


PIECE = joined(SIDES.values())


def prolonged(line: Path, by: float) -> Path:
    """A line that goes straight on past both its ends."""
    (x0, y0, first), (x1, y1, last) = line.point_at_length(0), line.point_at_length(line.length())
    return _line((x0 - by * cos(first), y0 - by * sin(first)), *line.points(0.05), (x1 + by * cos(last), y1 + by * sin(last)))


def turned_up(outline: Path) -> Path:
    """What lies under the hem folded up over it."""
    y = SIDES["Hem"].points()[0][1]
    return outline.transformed((1, 0, 0, -1, 0, 2 * y))


class Allowed(NamedTuple):
    """The line that is cut, by the side it belongs to, and the corners it turns."""

    lines: dict[str, Path]

    @property
    def outline(self) -> Path:
        return joined(self.lines.values())


def allowed(amounts: Mapping[str, float], mirrored: bool = True) -> Allowed:
    """A line round the piece as far from each side as that side is allowed.

    No offset takes an amount for each side. So each side is moved by itself and prolonged, and is cut off where it
    crosses the one before it and the one after. The cloth under the hem has two ends more. Straight on from what is beside
    it, or ``mirrored``: they run as the sides over the hem do, folded down, so that the cloth fits when it is turned up.
    """
    moved = {name: paths.displace(line, amounts[name]) if amounts[name] else line for name, line in SIDES.items()}
    names = [*moved]
    if mirrored:
        for name in ("Side", "Fold"):
            moved[f"{name} under"] = turned_up(moved[name])
        names = ["Neck", "Shoulder", "Armhole", "Side", "Side under", "Hem", "Fold under", "Fold"]
    room = 2 * max(amounts.values()) + 20
    longer = {name: prolonged(moved[name], room) for name in names}

    def meet(name: str, after: str) -> tuple[float, float]:
        """Where one crosses the next, as far along the one and along the other: of several places the nearest to where they are sewn."""
        near = moved[name].points()[-1]
        met = min(paths.crossings(longer[name], longer[after], width=0.1), key=lambda each: dist(each.point, near), default=None)
        x, y = met.point if met else near       # one that goes straight on as the other crosses it nowhere
        return longer[name].nearest(x, y)[2], longer[after].nearest(x, y)[2]

    if mirrored:                                # what is folded runs the other way, so that it comes after the one it is folded from
        for name in ("Side under", "Fold under"):
            longer[name], moved[name] = longer[name].reversed(), moved[name].reversed()
    ends = {pair: meet(*pair) for pair in zip(names, names[1:] + names[:1])}
    return Allowed({name: stretch(longer[name], ends[before, name][1], ends[name, after][0], 4)
                    for before, name, after in zip(names[-1:] + names[:-1], names, names[1:] + names[:1])})


def notched(outline: Path, lines: Mapping[str, Path], marks: Mapping[str, float], deep: float = 5) -> Path:
    """The cut outline with a small V taken out of it for each mark: a side, and how far along it as a share."""
    vees = []
    for name, share in marks.items():
        line = lines[name]
        x, y, angle = line.point_at_length(share * line.length())
        vees.append(Path.polygon([(-3.4, -1), (3.4, -1), (0, deep)]).transformed(Transform.translate(x, y) @ Transform.rotate(angle)))
    return paths.subtract(outline, *vees)
