"""An editor's marks, each a function of a text as it was set and of two places in it.

A mark asks the text for the pieces of its phrase and is drawn from those, so it is right wherever the phrase breaks.
Some marks are cut with the phrase and some go by the lines it is on. Where each is hung is a height of the type, its
baseline and how far it reaches, and not the height of the line, which may be opened by anything.
"""

from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import replace
from functools import cache
from itertools import accumulate, groupby, pairwise
from typing import Any, NamedTuple

from sigil import Graphics, Path, brush, glyphs, kit, paths, shapes
from sigil.text import TextLayout, layout

from marked_text.passage import FACE

INK, RED, ROSE, ASH, PAPER, RULE = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash", "background", "rule"))


class Reach(NamedTuple):
    """One piece of a phrase: from its first letter there to its last, as tall as the type, on a baseline."""

    left: float
    right: float
    top: float
    baseline: float
    foot: float
    line: int
    column: int
    #: Whether the phrase goes on before the piece and after it.
    before: bool
    after: bool

    @property
    def width(self) -> float:
        return self.right - self.left


def reached(made: TextLayout, start: int, end: int) -> list[Reach]:
    """The pieces of a phrase in the text's own coordinates.

    A layout answers where its letters are and not where a phrase is, which ``text_rects`` answers of an element, in
    places of the page and as tall as the line. So the letters are gathered here.
    """
    letters = glyphs.split(made)
    first, last = (bisect_left(letters, at, key=lambda piece: piece.glyphs[0].character) for at in (start, end))
    column = columns(made)
    runs = [(made.lines[line], list(run)) for line, run in groupby(letters[first:last], key=lambda piece: piece.glyphs[0].line)]
    return [
        Reach(run[0].bounds.x, run[-1].bounds.x + run[-1].bounds.width, line.baseline - line.ascent, line.baseline, line.baseline + line.descent, run[0].glyphs[0].line, column[run[0].glyphs[0].line],
              number > 0, number < len(runs) - 1)
        for number, (line, run) in enumerate(runs)]


def columns(made: TextLayout) -> list[int]:
    """The column of every line. A line says neither its column nor its row, and there are two at one height in two columns
    and beside a stone alike. But only from one column to the next does a text go back up the page."""
    return list(accumulate((after.baseline < before.baseline - 0.01 for before, after in pairwise(made.lines)), initial=0))


def edges(made: TextLayout, column: int) -> tuple[float, float]:
    """How far the lines of a column reach, to the left and to the right."""
    lines = [line for line, each in zip(made.lines, columns(made)) if each == column]
    return min(line.left for line in lines), max(line.left + line.width for line in lines)


def beside(made: TextLayout, last: Reach) -> float:
    """How far to the right the words reach on a piece's own side of what stands in the way, from its line down."""
    return max(line.left + line.width for line, column in zip(made.lines, columns(made))
               if column == last.column and line.baseline > last.baseline - 0.01 and line.left < last.right)


def caret(made: TextLayout, at: int) -> Reach:
    """The place before a letter, which has no width. It is on the line of that letter and not at the end of the one before."""
    return (lambda place: place._replace(right=place.left))(reached(made, at, at + 1)[0])


# -- The hand ----------------------------------------------------------


#: The same pencil pressed hard, for a mark so short that a light one is lost among the letters.
FIRM = replace(brush.pencil, density=1, flow=1, pressure=(0.75, 1, 1, 0.8))


def pencil(pen: Graphics, path: Path, size: float = 2.4, seed: int | str = 0, color: str = RED, end: float = 1, lead: brush.Brush = brush.pencil) -> None:
    if end > 0:
        brush.paint(pen, path, lead, color=color, size=size, seed=seed, end=end)


@cache
def hand(words: str, size: float, width: float | None = None, line_height: float = 1.2, indent: float = 0) -> TextLayout:
    """What the editor writes: the italic of the passage's own face."""
    return layout(words, font_family=FACE, font_style="italic", font_size=size, width=width, line_height=line_height, text_indent=indent,
                  text_wrap="pretty" if width else "wrap")


def write(pen: Graphics, words: TextLayout, x: float, baseline: float, color: str = RED) -> None:
    pen.no_stroke()
    pen.fill(color)
    pen.text(words, x, baseline)


# -- Marks that are cut with the phrase --------------------------------


def highlight(pen: Graphics, made: TextLayout, start: int, end: int, color: str = ROSE) -> None:
    """As tall as the letters reach, from the first letter of a piece to its last."""
    for number, piece in enumerate(reached(made, start, end)):
        tall = piece.foot - piece.top
        # The tip is as wide as it is tall, and stands half of that past either end of what it is drawn along.
        size = 0.94 * tall
        left, right = (piece.left + end for end in (0.5 * size - 2, piece.width - 0.5 * size + 2))
        middle = (piece.top + piece.foot) / 2 + 0.04 * tall
        brush.paint(pen, Path.line(left, middle + 0.02 * tall, max(right, left + 1), middle - 0.02 * tall), brush.marker, color=color, size=size, seed=number)


def underline(pen: Graphics, made: TextLayout, start: int, end: int, size: float = 2.4, come: float = 1) -> None:
    """Under the baseline, by the depth of the type. A line of it is drawn as one stroke, a little bowed."""
    for number, piece in enumerate(reached(made, start, end)):
        y = piece.baseline + 0.62 * (piece.foot - piece.baseline)
        pencil(pen, shapes.curve([(piece.left - 1, y + 0.6), (piece.left + 0.45 * piece.width, y + 1.6), (piece.right + 1, y - 0.6)]), size, number, end=come)


def strike(pen: Graphics, made: TextLayout, start: int, end: int, size: float = 2.4) -> None:
    """Through the small letters, which stand about two fifths of the size over the baseline."""
    for number, piece in enumerate(reached(made, start, end)):
        over = piece.baseline - piece.top
        y = piece.baseline - 0.27 * over
        # A letter or two are struck out with a slash, since a level stroke so short is lost in them.
        few = piece.width < 2 * over
        lean = 0.5 * over if few else 1.5
        pencil(pen, Path.line(piece.left - 1, y + lean, piece.right + 1, y - lean), 1.2 * size if few else size, number, lead=FIRM if few else brush.pencil)


#: The proofreader's sign for what is to be taken out: a loop, and a tail that comes back through it.
DELETE = Path.from_svg("M9.6,-12.4 C7.4,-14.6 3.6,-13 4,-9.8 C4.3,-7.4 9.4,-7 8.8,-2.6 C8.3,1.2 1.6,1.6 1,-2.2 C0.5,-5.6 5.6,-6.6 8.2,-4 C10.4,-1.8 9.8,2.4 6.6,4.6")


def ring(pen: Graphics, made: TextLayout, start: int, end: int, size: float = 2.0) -> None:
    """Round the phrase, and open on the side where it goes on, as a proofreader draws it."""
    for number, piece in enumerate(reached(made, start, end)):
        tall = piece.foot - piece.top
        left, right, top, foot = piece.left - 0.22 * tall, piece.right + 0.22 * tall, piece.top - 0.02 * tall, piece.foot + 0.1 * tall
        round_ = 0.5 * (foot - top)
        path = Path()
        if piece.before and piece.after:
            path.move_to(piece.left, top)
            path.line_to(piece.right, top)
            path.move_to(piece.left, foot)
            path.line_to(piece.right, foot)
        elif piece.after:
            path.move_to(piece.right, top)
            path.line_to(left + round_, top)
            path.bezier_curve_to(left - 0.3 * round_, top, left - 0.3 * round_, foot, left + round_, foot)
            path.line_to(piece.right, foot)
        elif piece.before:
            path.move_to(piece.left, top)
            path.line_to(right - round_, top)
            path.bezier_curve_to(right + 0.3 * round_, top, right + 0.3 * round_, foot, right - round_, foot)
            path.line_to(piece.left, foot)
        else:
            # The hand sets out over the last letters, goes round and runs past where it began.
            path.move_to(right - 0.9 * round_, top + 1.5)
            path.line_to(left + round_, top)
            path.bezier_curve_to(left - 0.3 * round_, top, left - 0.3 * round_, foot, left + round_, foot)
            path.line_to(right - round_, foot)
            path.bezier_curve_to(right + 0.4 * round_, foot, right + 0.5 * round_, top + 2, right - 1.6 * round_, top - 2)
        pencil(pen, path, size, number)


# -- Marks that stay whole ---------------------------------------------


def brace(pen: Graphics, pieces: Sequence[Reach], x: float = -16, wide: float = 14, size: float = 2.4) -> tuple[float, float]:
    """Before the lines that some pieces are on, from the top of the first to the foot of the last. Answers where its point is."""
    top, foot = pieces[0].top, pieces[-1].foot
    middle, out, turn = (top + foot) / 2, x - wide, min(wide, (foot - top) / 5)
    path = Path()
    path.move_to(x, top)
    path.quadratic_curve_to(x - wide / 2, top, x - wide / 2, top + turn)
    path.line_to(x - wide / 2, middle - turn)
    path.quadratic_curve_to(x - wide / 2, middle, out, middle)
    path.quadratic_curve_to(x - wide / 2, middle, x - wide / 2, middle + turn)
    path.line_to(x - wide / 2, foot - turn)
    path.quadratic_curve_to(x - wide / 2, foot, x, foot)
    pencil(pen, path, size)
    return out, middle


def key(pen: Graphics, made: TextLayout, start: int, end: int, number: int, size: float = 10.5) -> None:
    """A small figure raised at the end of the phrase and of the stop after it. It has no room of its own but the white of a space."""
    last = keyed(made, start, end)
    pen.no_stroke()
    pen.fill(RED)
    pen.text(figure(number, size), last.right + 0.4, last.baseline - 0.6 * (last.baseline - last.top))


@cache
def figure(number: int, size: float) -> TextLayout:
    return layout(f"{number}", font_family=kit.SANS, font_size=size, font_weight=700)


def keyed(made: TextLayout, start: int, end: int) -> Reach:
    """The last piece of a phrase with the stop after it, which its figure stands behind."""
    return reached(made, start, end + (made.text[end:end + 1] in tuple(",;:.")))[-1]


def insertion(pen: Graphics, made: TextLayout, at: int, words: str, size: float = 17, stroke: float = 2.6, after: bool = False) -> tuple[float, float]:
    """A caret at a place between two letters, and over the line what goes in there. Answers where the written words end.

    Where a line ends at the place it is two, and the caret goes before the letter that follows or, told so, after the word that leads.
    """
    place = reached(made, at - 2, at - 1)[0] if after else caret(made, at)
    down = 1.8 * (place.foot - place.baseline)
    # The white it stands in is on the left of the letter that follows and on the right of the one that leads.
    x, y = (place.right if after else place.left) + 0.13 * (place.baseline - place.top) * (1 if after else -1), place.baseline + 1.5
    path = Path()
    path.move_to(x - 0.62 * down, y + down)
    path.line_to(x, y)
    path.line_to(x + 0.62 * down, y + down)
    pencil(pen, path, stroke, lead=FIRM)
    said = hand(words, size)
    left = max(min(x - 0.35 * said.width, edges(made, place.column)[1] - said.width), made.lines[place.line].left)
    # Its tails, where it has any, end over the tallest letters of the line.
    foot = place.top - (0.24 * size if set(words) & set("gjpqy") else 0.05 * size)
    write(pen, said, left, foot)
    return left + said.width, foot - 0.22 * size


# -- Leaders -----------------------------------------------------------


class Leader(NamedTuple):
    """The way from a phrase to its note: as far as it runs by the words, and from their edge on."""

    by: Path
    past: Path

    @property
    def whole(self) -> Path:
        points = self.by.points() + self.past.points()[1:]
        return Path.polygon(points, closed=False)


def led(begins: Sequence[tuple[float, float]], edge: float, to: tuple[float, float]) -> Leader:
    """From where it begins to the level of its last place, along that to the edge of the words, and in one turn to the note."""
    (x, y), (along, level) = begins[0], begins[-1]
    by, past = Path(), Path()
    by.move_to(x, y)
    if y != level:
        by.quadratic_curve_to(x, level, along, level)
    by.line_to(edge, level)
    past.move_to(edge, level)
    past.bezier_curve_to(edge + 0.5 * (to[0] - edge), level, edge + 0.45 * (to[0] - edge), to[1], *to)
    return Leader(by, past)


def leader(made: TextLayout, start: int, end: int, edge: float, to: tuple[float, float], level: float = 0, over: bool = True, clear: float = 0) -> Leader:
    """From the end of a phrase to a note at its right, by the white over its line or by the white under it.

    Where two leave one line for notes in the order of their phrases, over it the first runs the higher and they never meet. Under
    it they always do, since the second comes down through the first. ``level`` is how much farther from the letters it runs, and
    ``clear`` how far after the phrase it begins, where a figure stands there.
    """
    last = keyed(made, start, end)
    x = last.right + 1 + clear
    foot, y = (last.top + 4, last.top - 2.5 - level) if over else (last.baseline + 3, last.foot + 1.5 + level)
    return led([(x, foot), (x + abs(foot - y), y)], edge, to)


def leader_back(made: TextLayout, start: int, end: int, to: tuple[float, float]) -> Leader:
    """From the first letter of the piece nearest to the left edge to a note at the left."""
    first = min(reached(made, start, end), key=lambda piece: piece.left)
    if first.left < 4:
        return led([(-3, first.baseline - 0.3 * (first.baseline - first.top))], -3, to)
    y = first.top - 2.5
    return led([(first.left + 1, first.top + 4), (first.left - 5, y)], -3, to)


def lead(pen: Graphics, way: Leader, width: float = 0.8, color: Any = RED) -> None:
    """In dots by the words, so that none of them is taken to be underlined, and as a hair from their edge to the note."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(1.25 * width)
    pen.stroke_linecap("round")
    pen.stroke_dasharray((0.01, 4 * width))
    pen.path(way.by)
    pen.stroke_dasharray(None)
    pen.stroke_width(width)
    pen.path(way.past)


def crossed(ways: Sequence[Leader]) -> int:
    """How many times leaders cross one another, counted from the paths that are drawn."""
    return len(paths.crossings(*(way.whole for way in ways), width=0.5))


# -- Notes that would stand on one another -----------------------------


def apart(wanted: Sequence[float], tall: Sequence[float], gap: float = 8) -> list[float]:
    """Where notes stand that may not overlap, in the order given, so that all together they move the least.

    Two that press on one another become one block, which stands where the mean of what they want is.
    """
    before = [sum(tall[:index]) + gap * index for index in range(len(tall))]
    blocks: list[list[float]] = []
    for want, offset in zip(wanted, before):
        blocks.append([want - offset])
        while len(blocks) > 1 and mean(blocks[-2]) > mean(blocks[-1]):
            blocks[-2:] = [blocks[-2] + blocks[-1]]
    level = [mean(block) for block in blocks for _ in block]
    return [each + offset for each, offset in zip(level, before)]


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)
