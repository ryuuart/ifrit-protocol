"""How a stroke is shown: laid on a line that fits its room, over its call, with what is measured of it."""

from collections.abc import Callable

from sigil import Graphics, Path, kit, paths
from sigil.elements import box, canvas, text
from sigil.signals import untrack
from stroke_atlas.drawings import knot
from stroke_atlas.layers import RED, lay, piece, repeats, room, tightest, woven


def laid(outline: Callable[[float, float], Path], call: Callable, over: Callable | None = None, **declared):
    """A stroke on a line that fits its room, woven where the line crosses itself, and what else is drawn over it."""
    def draw(pen: Graphics):
        path = outline(pen.width, pen.height)
        woven(pen, [path], call()) if outline is knot else lay(pen, path, call())
        if over:
            over(pen, path, call())
    return canvas(draw, **declared)


def code_of(words: str):
    return text(words, classes="code")


def code(call: Callable):
    return code_of(kit.source(call))


def fine(*said, **declared):
    return text(*said, classes="fine", **declared)


def headed(name: str, said: object = ""):
    """A name, and at its far edge what is measured of the thing."""
    return box(text(name, classes="label"), text(said, classes="fine", margin_left="auto"), classes="over")


def specimen(name: str, outline, call, said: object = "", **declared):
    return box(headed(name, said), laid(outline, call, **declared), code(call), classes="specimen")


def counted(outline, width: float, height: float, call) -> str:
    """How many repeats a stroke came to on its line, and how long each of them is, or how long the line is."""
    line = outline(width, height)
    found = repeats(untrack(call), line)
    return f"{found[0]} × {found[1]:.1f}" if found else f"{line.length():.0f} long"


def bend_of(line: Path, stroke) -> str:
    """By how little a line bends, and how far to a side the stroke on it reaches. Where the second is more, its inner edge folds."""
    return f"bends {tightest(line):.1f}, reaches {room(stroke) / 2:.1f}"


def folded(pen: Graphics, line: Path, stroke, width: float = 0.8, edges: bool = False):
    """In red, what of the edge of a stroke has turned through itself, wherever it reaches farther than the line bends."""
    reach = room(stroke) / 2
    pen.no_fill()
    pen.stroke(RED)
    for side in (-1, 1):
        edge = paths.displace(line, side * reach)
        if edges:
            pen.stroke_width(width / 2)
            pen.path(edge)
        pen.stroke_width(width)
        for crossing in paths.crossings(edge, width=1):
            if abs(crossing.second.distance - crossing.first.distance) < 8 * reach:
                pen.path(piece(edge, (crossing.first.distance, crossing.second.distance), every=0.3))
