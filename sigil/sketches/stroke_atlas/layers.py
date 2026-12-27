"""A stroke as a list of layers along one line, the first of them on top.

A layer is one of three kinds. A `Line` is stroked, and may stand beside the
line it is given or swing about it. A `Band` is filled, and is wider here than
there. `Marks` are one small drawing put down again and again. What repeats is
fitted: however far apart it was asked to stand, a whole number of repeats
goes from one end of the line to the other, or from each corner of an outline
to the next.

A stroke is laid along the whole of a line or along one ``stretch`` of it, from
one distance to another, and what repeats stands in a stretch where it would
stand in the whole. So a strand laid again where it passes over another is in
step with itself, and `woven` weaves any stroke there is.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
from math import ceil, hypot, inf, pi, sin, tau
from random import Random

from sigil import Gradient, Path, arrange, brush, kit, paths

INK, RED = kit.PALETTE.figure, kit.PALETTE.warm
CUT = "cut"         # a paint that takes away what the layers under it have laid

Stretch = tuple[float, float]           # from one distance along a line to another, past the start of a closed one or its end


@dataclass(frozen=True)
class Line:
    """The line itself, stroked ``width`` wide."""
    width: float = 1
    paint: object = INK
    across: object = 0              # how far to its left: a distance, or how a line of some repeats swings
    dash: Sequence[float] = ()
    dash_offset: float | None = None
    cap: str = "butt"
    over: Callable[[Path], Sequence[tuple[float, float]]] | None = None    # the stretches it is drawn on, not all of it
    glow: float = 0                 # how far its light spreads, which is added to the light beneath

    def lay(self, pen, line: Path, stretch: Stretch | None = None):
        whole = line.length()
        line = moved(line, self.across)
        pen.no_fill()
        pen.stroke(painted(self.paint, line))
        pen.stroke_width(self.width)
        pen.stroke_linecap(self.cap)
        if stretch:
            longer = line.length() / whole
            pen.stroke_dasharray(*drawn_over(self.drawn(line, tuple(end * longer for end in stretch)), line.length()))
        else:
            pen.stroke_dasharray(*self.dashes(line))
        pen.path(line)
        pen.stroke_linecap("butt")
        pen.stroke_dasharray(None)

    def drawn(self, line: Path, stretch: Stretch) -> list[Stretch]:
        """What of a stretch of the line is drawn: all of it, or the dashes that stand in it."""
        dashes, offset = self.dashes(line)
        if not dashes:
            return [stretch]
        start, end = stretch
        found, period = [], sum(dashes)
        at = start - (start + offset) % period
        while at < end:
            for place, length in enumerate(dashes):
                if place % 2 == 0 and at + length > start and at < end:
                    found.append((max(at, start), min(at + length, end)))
                at += length
        return found or [(start, start)]

    def dashes(self, line: Path):
        whole = line.length()
        if self.over is not None:
            return drawn_over(self.over(line), whole)
        if not self.dash:
            return None, 0
        if len(self.dash) == 2 and line.is_closed() and self.dash_offset is None:
            # A dash is laid over each corner, so that it is turned and not cut there.
            return drawn_over([(place - self.dash[0] / 2, place + self.dash[0] / 2)
                               for place in dealt(line, sum(self.dash))], whole)
        fit = fitted(whole, sum(self.dash)) / sum(self.dash) if line.is_closed() else 1
        return [length * fit for length in self.dash], self.dash_offset or 0

    def repeat(self) -> float | None:
        return sum(self.dash) or getattr(self.across, "every", None)

    def reach(self) -> float:
        return abs(getattr(self.across, "swing", self.across)) + self.width / 2


@dataclass(frozen=True)
class Band:
    """The line as an area, as wide as ``widths`` say from its start to its end."""
    widths: object = 8              # a run of widths, or a nib that answers one for the line
    paint: object = INK
    glow: float = 0

    def lay(self, pen, line: Path, stretch: Stretch | None = None):
        pen.no_stroke()
        pen.fill(self.paint)
        area = brush.ribbon(line, self.widths.along(line) if isinstance(self.widths, Nib) else self.widths)
        if stretch:
            # A band is an area, so the part of it that goes with a stretch is what lies within its reach of that.
            area = paths.intersect(area, brush.ribbon(piece(line, stretch), 2 * self.reach() + 1))
        pen.path(area)

    def repeat(self) -> None:
        return None

    def reach(self) -> float:
        return (self.widths.width if isinstance(self.widths, Nib) else max(self.widths)) / 2


@dataclass(frozen=True)
class Marks:
    """One small drawing, put down every so many units, or ``at`` some places alone."""
    mark: Path
    every: float = 12
    at: object = None               # a share of the way, as "100%", or "corners"
    paint: object = INK
    outline: float | None = None    # drawn as a line this wide, and not filled
    bisects: bool = False           # at a corner, faces out of it and not on along the outline
    clear: float = 0                # how far from every corner a run of marks keeps
    stray: float = 0                # how far a mark may stand off the line, and be turned and shrunk with it
    glow: float = 0

    def lay(self, pen, line: Path, stretch: Stretch | None = None):
        if self.outline:
            pen.no_fill()
            pen.stroke(self.paint)
            pen.stroke_width(self.outline)
        else:
            pen.no_stroke()
            pen.fill(self.paint)
        chance = Random(11)
        for distance, place in self.places(line):
            strayed = [chance.uniform(-1, 1) for _ in range(3)] if self.stray else None
            if stretch and not reaches(stretch, distance, line, self.length()):
                continue
            with pen.state():
                pen.apply(place)
                if strayed:
                    pen.translate(0, self.stray * strayed[0])
                    pen.rotate(0.7 * strayed[1])
                    pen.scale(0.75 + 0.25 * strayed[2])
                pen.path(self.mark)

    def places(self, line: Path) -> list:
        """How far along each stands, and what puts it there."""
        if self.at == "corners":
            return [(corner.distance, arrange.Placement(*corner.point, self.faces(corner)).transform)
                    for corner in paths.corners(line)]
        if self.at is not None:
            return [(line.length() if self.at == "100%" else 0, arrange.on_path(line, self.at).transform)]
        return [(distance, arrange.on_path(line, distance).transform) for distance in dealt(line, self.every, self.clear)]

    def length(self) -> float:
        left, _, width, _ = self.mark.bounds()
        return 2 * max(-left, left + width)

    def faces(self, corner: paths.Corner) -> float:
        return corner.before + corner.turn / 2 - pi / 2 if self.bisects else corner.after

    def repeat(self) -> float | None:
        return self.every if self.at is None else None

    def reach(self) -> float:
        _, top, _, height = self.mark.bounds()
        return max(-top, top + height) + self.stray


Layer = Line | Band | Marks


def layered(stroke: Layer | Sequence[Layer]) -> list[Layer]:
    return list(stroke) if isinstance(stroke, Sequence) else [stroke]


def lay(pen, line: Path, stroke: Layer | Sequence[Layer], share: float = 1, stretch: Stretch | None = None):
    """A stroke along a line, or as much of its making as ``share`` says: its layers run along it one after another."""
    layers = layered(stroke)
    if len(layers) == 1 and share >= 1 and not layers[0].glow:
        layers[0].lay(pen, line, stretch)
        return
    reach = 2 * max(layer.reach() for layer in layers) + 8
    with pen.layer():
        for place, layer in enumerate(reversed(layers)):
            made = share * len(layers) - place
            if made <= 0:
                return
            blend = "destination-out" if layer.paint == CUT else "plus-lighter" if layer.glow else "normal"
            with pen.layer(blend_mode=blend, blur=layer.glow or None):
                (replace(layer, paint="black") if layer.paint == CUT else layer).lay(pen, line, stretch)
                if made < 1:
                    # What lies along the first part of the line is kept: one dash, as broad as the whole stroke.
                    with pen.layer(blend_mode="destination-in"):
                        pen.no_fill()
                        pen.stroke("black")
                        pen.stroke_width(reach)
                        pen.stroke_dasharray((made * line.length(), 2 * line.length()))
                        pen.path(line)
                        pen.stroke_dasharray(None)


def woven(pen, strands: Sequence[Path], *strokes: Layer | Sequence[Layer], rule=paths.alternate, gap: float = 1):
    """Strands laid in any stroke, or each in one of its own, passing over and under one another wherever they cross.

    ``paths.weave`` takes a list of paints and widths, so a strand of dashes, of
    marks or with nothing between its lines is woven here: at each crossing what
    the lower strand laid is taken away, with ``gap`` to spare, and the upper
    one is laid again there in step.
    """
    strokes = strokes * len(strands) if len(strokes) == 1 else strokes
    broad = [breadth(stroke) + 2 * gap for stroke in strokes]
    crossed = sorted(paths.crossings(*strands, width=broad, rule=rule), key=lambda crossing: crossing.turn)
    with pen.layer():
        for strand, stroke in zip(strands, strokes):
            lay(pen, strand, stroke)
        for crossing in crossed:
            over, area = crossing.over, crossing.under.area
            half = (over.patch.length() + broad[over.path]) / 2
            with pen.layer(clip=area, blend_mode="destination-out"):
                pen.no_fill()
                pen.stroke("black")
                pen.stroke_width(broad[over.path])
                pen.path(over.patch)
            with pen.layer(clip=area):
                lay(pen, strands[over.path], strokes[over.path], stretch=(over.distance - half, over.distance + half))


# What swings, and what is fitted.


@dataclass(frozen=True)
class Swing:
    """How a line goes from side to side: ``form`` answers how far, from -1 to 1, for how many repeats have gone by."""
    form: Callable[[float], float]
    swing: float
    every: float
    steps: int = 24                 # how many straight lines stand for one repeat: a curve needs fewer than a jump does

    def over(self, line: Path) -> Callable[[float], float]:
        runs, whole = sides(line), line.length()

        def across(distance: float) -> float:
            for start, end in runs:
                for place in (distance, distance + whole):
                    if start <= place <= end:
                        return self.swing * self.form((place - start) / fitted(end - start, self.every))
            return 0

        return across


def wave(swing: float, every: float) -> Swing:
    return Swing(lambda part: sin(tau * part), swing, every)


def zigzag(swing: float, every: float) -> Swing:
    return Swing(lambda part: 1 - abs((part - 0.25) % 1 * 4 - 2), swing, every, steps=80)


def square(swing: float, every: float) -> Swing:
    return Swing(lambda part: 1 if part % 1 < 0.5 else -1, swing, every, steps=100)


def shaken(swing: float, every: float, seed: int) -> Swing:
    """As a hand shakes: straight from one place to the next, each a little off by chance."""
    chance = Random(seed)
    off = [chance.uniform(-1, 1) for _ in range(256)]

    def form(part: float) -> float:
        knot = int(part)
        return off[knot % 256] + (part - knot) * (off[(knot + 1) % 256] - off[knot % 256])

    return Swing(form, swing, every, steps=12)


def moved(line: Path, across) -> Path:
    if isinstance(across, Swing):
        return paths.displace(line, across.over(line), step=across.every / across.steps)
    if not across:
        return line
    # An outline with corners keeps them sharp as it is moved. Any other line is moved as a line: `paths.offset` moves the
    # edge of an area, so of a line that crosses itself only the outermost way round would be left.
    return paths.offset(line, across) if line.is_closed() and paths.corners(line) else paths.displace(line, across)


def fitted(length: float, every: float) -> float:
    """How long a repeat is where a whole number of them, asked to be ``every`` long, fills a length."""
    return length / max(1, round(length / every))


def sides(line: Path) -> list[tuple[float, float]]:
    """The stretches of an outline from each of its corners to the next, and of any other line the whole of it."""
    whole = line.length()
    found = sorted(corner.distance % whole for corner in paths.corners(line)) if line.is_closed() else []
    return list(pairwise([*found, found[0] + whole])) if found else [(0, whole)]


def near_corners(reach: float) -> Callable[[Path], list[tuple[float, float]]]:
    """The stretches of an outline within ``reach`` of a corner."""
    return lambda line: paths.around_corners(line, reach)


def clear_of_corners(distance: float) -> Callable[[Path], list[tuple[float, float]]]:
    """What is left of every side when each of its ends is cut back by ``distance``."""
    return lambda line: [(start + distance, end - distance) for start, end in sides(line)]


def dealt(line: Path, every: float, clear: float = 0) -> list[float]:
    """How far along every repeat stands: from end to end of a line, once round an outline, and evenly on its sides."""
    runs = [(start + clear, end - clear) for start, end in sides(line)]
    counts = [max(1, round((end - start) / every)) for start, end in runs]
    if clear:
        # Between two corner pieces the side pieces lie end to end, so each stands at the middle of its own length.
        return [start + (end - start) * (place + 0.5) / count for (start, end), count in zip(runs, counts)
                for place in range(count)]
    return [start + (end - start) * place / count for (start, end), count in zip(runs, counts)
            for place in range(count + (not line.is_closed()))]


def reaches(stretch: Stretch, distance: float, line: Path, long: float) -> bool:
    """Whether a mark so long, so far along a line, stands in a stretch of it."""
    start, end = stretch
    whole = line.length()
    round_again = (0, whole, -whole) if line.is_closed() else (0,)
    return any(start - long / 2 <= distance + again <= end + long / 2 for again in round_again)


def piece(line: Path, stretch: Stretch) -> Path:
    """A stretch of a line, as a line of its own."""
    start, end = stretch
    whole, steps = line.length(), max(2, ceil((end - start) / 2))
    at = [start + (end - start) * step / steps for step in range(steps + 1)]
    held = [distance % whole if line.is_closed() else min(max(distance, 0), whole) for distance in at]
    return Path.polygon([line.point_at_length(distance)[:2] for distance in held], closed=False)


def drawn_over(stretches: Sequence[tuple[float, float]], whole: float) -> tuple[list[float], float]:
    """The dashes, and how far into them a line begins, that draw it over some stretches of it alone."""
    starts = sorted((start % whole, end - start) for start, end in stretches)
    ends = [start + length for start, length in starts]
    after = [*(start for start, _ in starts[1:]), starts[0][0] + whole]
    dashes = [length for (_, drawn), end, start in zip(starts, ends, after)
              for length in (drawn, max(0, start - end))]
    return dashes, (whole - starts[0][0]) % whole


# How wide, and of what colour.


@dataclass(frozen=True)
class Nib:
    """A broad pen held at one angle: it leaves its whole ``width`` across its edge, and ``thin`` of that along it."""
    width: float
    angle: float
    thin: float

    def along(self, line: Path) -> list[float]:
        headings = [line.point_at_length(line.length() * step / 60)[2] for step in range(61)]
        return [self.width * max(self.thin, abs(sin(heading - self.angle))) for heading in headings]


def graded(*colors) -> Callable[[Path], Gradient]:
    """Colours from one end of a straight line to the other."""
    def gradient(line: Path) -> Gradient:
        start, end = line.points()[0], line.points()[-1]
        return Gradient.linear(*start, *end, [(color, place / (len(colors) - 1)) for place, color in enumerate(colors)])
    return gradient


def painted(paint: object, line: Path) -> object:
    return paint(line) if callable(paint) else paint


# What is measured.


def lands(stroke) -> list[tuple[float, float, object]]:
    """What of a finisher's wheel touches the leather: each land from one distance across to another, and its ink.

    Across goes from the left of the line to its right. A layer lies over those
    after it, and one that cuts is a groove.
    """
    standing = []
    for layer in reversed(layered(stroke)):
        across = getattr(layer, "across", 0)
        middle, half = (0, layer.reach()) if isinstance(across, Swing) or not isinstance(layer, Line) else (-across, layer.width / 2)
        start, end = middle - half, middle + half
        standing = [(left, right, ink) for a, b, ink in standing for left, right in ((a, min(b, start)), (max(a, end), b)) if left < right]
        if layer.paint != CUT:
            standing.append((start, end, layer.paint))
    return sorted(standing, key=lambda land: land[0])


def breadth(stroke) -> float:
    """How wide a stroke is over all, taken as far to one side of its line as to the other."""
    return 2 * max(layer.reach() for layer in layered(stroke))


def repeats(stroke, line: Path) -> tuple[int, float] | None:
    """How many times the first layer that repeats does so on a line, and how long each comes to be."""
    for layer in layered(stroke):
        if every := layer.repeat():
            clear = getattr(layer, "clear", 0)
            runs = [end - start - 2 * clear for start, end in sides(line)]
            count = sum(max(1, round(run / every)) for run in runs)
            return count, sum(runs) / count
    return None


def tightest(line: Path) -> float:
    """The least radius a line bends by."""
    whole, step = line.length(), 3.0
    least = inf
    for place in range(1, int(whole / step) - 1):
        (ax, ay, before), (bx, by, after) = (line.point_at_length(step * (place + end)) for end in (0, 1))
        turn = abs((after - before + pi) % tau - pi)
        if turn > 1e-4:
            least = min(least, hypot(bx - ax, by - ay) / turn)
    return least
