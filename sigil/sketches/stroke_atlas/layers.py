"""A stroke as a list of layers along one line, the first of them on top.

A layer is one of three kinds. A `Line` is stroked, and may stand beside the
line it is given or swing about it. A `Band` is filled, and is wider here than
there. `Marks` are one small drawing put down again and again.

What repeats is fitted: however long a repeat was asked to be, a whole number
of them goes from one end of the line to the other, or from each corner of an
outline to the next, and a run of dashes ends on a dash. A layer may be told to
keep ``clear`` of the corners, and layers that repeat together are told the
same, since each is fitted by itself: `repeats` refuses a stroke whose layers
came to different lengths.

A stroke is laid along the whole of a line or along one ``stretch`` of it, from
one distance to another, and what repeats stands in a stretch where it would
stand in the whole. So what is laid again of a strand is in step with it, and
`woven` weaves any stroke there is.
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
                               for place, _ in dealt(line, sum(self.dash))], whole)
        period = sum(self.dash)
        fit = fitted(whole, period) / period if line.is_closed() else whole / (self.whole_dashes(whole) * period - self.dash[-1])
        return [length * fit for length in self.dash], (self.dash_offset or 0) * fit

    def whole_dashes(self, length: float) -> int:
        """How many runs of the dashes an open line takes, the last of them without the gap that would follow it."""
        return max(1, round((length + self.dash[-1]) / sum(self.dash)))

    def comes_to(self, line: Path) -> tuple[int, float] | None:
        if self.dash and not line.is_closed():
            count = self.whole_dashes(line.length())
            return count, sum(self.dash) * line.length() / (count * sum(self.dash) - self.dash[-1])
        if self.dash:
            return came_to(line, sum(self.dash))
        return came_to(line, self.across.every, self.across.clear) if isinstance(self.across, Swing) else None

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
        pen.path(self.area(line, stretch))

    def area(self, line: Path, stretch: Stretch | None = None, wider: float = 0) -> Path:
        """The band, or the part of it that goes with a stretch of its line, ``wider`` by so much over all."""
        run = self.widths.along(line) if isinstance(self.widths, Nib) else self.widths
        if stretch is None:
            return brush.ribbon(line, [width + wider for width in run])
        whole, last = line.length(), len(run) - 1

        def width_at(distance: float) -> float:
            place = last * distance / whole
            before = min(int(place), last - 1)
            return run[before] + (place - before) * (run[before + 1] - run[before])

        return brush.ribbon(piece(line, stretch, 0.5), [width_at(distance) + wider for distance in stations(line, stretch, 0.5)])

    def comes_to(self, line: Path) -> None:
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
    clear: float | None = None      # how far from every corner a run of marks keeps, each at the middle of its repeat, not its start
    stretched: bool = False         # as much longer than drawn as its repeat came to be than was asked
    stray: float = 0                # how far a mark may stand off the line, and be turned and shrunk with it
    without: Sequence[Stretch] = ()    # where a strand goes under: a mark with room about it stands nowhere in these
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
        left, _, width, _ = self.mark.bounds()
        for distance, long, place in self.places(line):
            strayed = [chance.uniform(-1, 1) for _ in range(3)] if self.stray else None
            if stretch and not reaches(stretch, distance, line, self.length()):
                continue
            if width < long and any(reaches(each, distance + left + width / 2, line, 0) for each in self.without):
                continue
            with pen.state():
                pen.apply(place)
                if strayed:
                    pen.translate(0, self.stray * strayed[0])
                    pen.rotate(0.7 * strayed[1])
                    pen.scale(0.75 + 0.25 * strayed[2])
                if self.stretched:
                    pen.scale(long / self.every, 1)
                pen.path(self.mark)

    def places(self, line: Path) -> list:
        """How far along each stands, how long its repeat is, and what puts it there."""
        if self.at == "corners":
            return [(corner.distance, self.every, arrange.Placement(*corner.point, self.faces(corner)).transform)
                    for corner in paths.corners(line)]
        if self.at is not None:
            return [(line.length() if self.at == "100%" else 0, self.every, arrange.on_path(line, self.at).transform)]
        return [(distance, long, arrange.on_path(line, distance).transform) for distance, long in dealt(line, self.every, self.clear)]

    def length(self) -> float:
        left, _, width, _ = self.mark.bounds()
        return 2 * max(-left, left + width)

    def faces(self, corner: paths.Corner) -> float:
        return corner.before + corner.turn / 2 - pi / 2 if self.bisects else corner.after

    def comes_to(self, line: Path) -> tuple[int, float] | None:
        return came_to(line, self.every, self.clear or 0) if self.at is None else None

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
    marks or with nothing between its lines is woven here. Each is laid on a
    sheet of its own, and wherever it goes under, what it laid there is taken
    away with ``gap`` to spare, so nothing has to be laid twice. A mark that
    stands apart from the next, and whose middle would be taken away, is not
    laid and leaves no scrap; a link or a strand of rope is cut. Only where a
    strand goes under itself is the part that goes over laid again, in step
    and a little longer than what was taken, which would else be seen as a cut.
    """
    strokes = strokes * len(strands) if len(strokes) == 1 else strokes
    wide = [room(stroke) + 2 * gap for stroke in strokes]
    crossed = paths.crossings(*strands, width=wide, rule=rule)
    for sheet, (strand, stroke) in enumerate(zip(strands, strokes)):
        under = [crossing for crossing in crossed if crossing.under.path == sheet]
        gone = [(crossing.under.distance - crossing.under.patch.length() / 2, crossing.under.distance + crossing.under.patch.length() / 2)
                for crossing in under]
        stroke = [replace(layer, without=gone) if isinstance(layer, Marks) else layer for layer in layered(stroke)]
        with pen.layer():
            lay(pen, strand, stroke)
            for crossing in sorted(under, key=lambda crossing: (crossing.over.path != sheet, crossing.turn)):
                over, area = crossing.over, crossing.under.area
                half = (over.patch.length() + wide[over.path]) / 2
                above, laid = strands[over.path], strokes[over.path]
                stretch = over.distance - half, over.distance + half
                with pen.layer(clip=area, blend_mode="destination-out"):
                    pen.no_stroke()
                    pen.fill("black")
                    pen.path(laid.area(above, stretch, wider=2 * gap) if isinstance(laid, Band) else
                             brush.ribbon(piece(above, stretch), wide[over.path]))
                if over.path == sheet:
                    with pen.layer(clip=paths.offset(area, 1)):
                        lay(pen, above, laid, stretch=(stretch[0] - 2, stretch[1] + 2))


# What swings, and what is fitted.


@dataclass(frozen=True)
class Swing:
    """How a line goes from side to side: ``form`` answers how far, from -1 to 1, for how many repeats have gone by."""
    form: Callable[[float], float]
    swing: float
    every: float
    steps: int = 40                 # how many straight lines stand for one repeat: a curve needs fewer than a jump does
    clear: float = 0                # how far from every corner it begins and ends, and goes straight between

    def over(self, line: Path) -> Callable[[float], float]:
        runs, whole = clear_of_corners(self.clear)(line), line.length()

        def across(distance: float) -> float:
            for start, end in runs:
                for place in (distance, distance + whole):
                    if start <= place <= end:
                        return self.swing * self.form((place - start) / fitted(end - start, self.every))
            return 0

        return across


def wave(swing: float, every: float, clear: float = 0) -> Swing:
    return Swing(lambda part: sin(tau * part), swing, every, clear=clear)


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
    """What is left of every side when each of its ends is cut back by ``distance``. A ring has no corner to be clear of."""
    def left(line: Path) -> list[tuple[float, float]]:
        cut = 0 if line.is_closed() and not paths.corners(line) else distance
        return [(start + cut, end - cut) for start, end in sides(line)]
    return left


def dealt(line: Path, every: float, clear: float | None = None) -> list[tuple[float, float]]:
    """How far along every repeat stands, and how long it is: from end to end of a line, and evenly on an outline's sides.

    One stands on each corner, or on each end, and with ``clear`` the repeats
    lie end to end between them, each of them told by its middle.
    """
    found = []
    for start, end in clear_of_corners(clear or 0)(line):
        long = fitted(end - start, every)
        count = round((end - start) / long)
        places = range(count + (not line.is_closed())) if clear is None else [place + 0.5 for place in range(count)]
        found += [(start + long * place, long) for place in places]
    return found


def came_to(line: Path, every: float, clear: float = 0) -> tuple[int, float]:
    """How many repeats go on a line so far clear of its corners, and how long each is, or is on the whole where sides differ."""
    runs = [end - start for start, end in clear_of_corners(clear)(line)]
    count = sum(max(1, round(run / every)) for run in runs)
    return count, sum(runs) / count


def reaches(stretch: Stretch, distance: float, line: Path, long: float) -> bool:
    """Whether a mark so long, so far along a line, stands in a stretch of it."""
    start, end = stretch
    whole = line.length()
    round_again = (0, whole, -whole) if line.is_closed() else (0,)
    return any(start - long / 2 <= distance + again <= end + long / 2 for again in round_again)


def stations(line: Path, stretch: Stretch, every: float = 2) -> list[float]:
    """Distances from one end of a stretch to the other, near enough for a curve to be drawn through them."""
    start, end = stretch
    whole, steps = line.length(), max(2, ceil((end - start) / every))
    at = [start + (end - start) * step / steps for step in range(steps + 1)]
    return [distance % whole if line.is_closed() else min(max(distance, 0), whole) for distance in at]


def piece(line: Path, stretch: Stretch, every: float = 2) -> Path:
    """A stretch of a line, as a line of its own."""
    return Path.polygon([line.point_at_length(distance)[:2] for distance in stations(line, stretch, every)], closed=False)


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


def broad(stroke) -> float:
    """How broad a stroke is, from its first edge to its last."""
    found = lands(stroke)
    return found[-1][1] - found[0][0]


def room(stroke) -> float:
    """How much room a stroke takes about its line, as much to one side of it as to the other: what a strand it crosses gives way to."""
    return 2 * max(layer.reach() for layer in layered(stroke))


def repeats(stroke, line: Path) -> tuple[int, float] | None:
    """How many times what repeats in a stroke does so on a line, and how long each comes to be.

    Layers that came to different numbers would drift past one another along
    the line, so a stroke with two such is refused.
    """
    found = {came for layer in layered(stroke) if (came := layer.comes_to(line))}
    if len(found) > 1:
        said = " and to ".join(f"{count} of {long:.2f}" for count, long in found)
        raise ValueError(f"the layers of a stroke repeat together, and these came to {said}: give them one 'every' and one 'clear'")
    return found.pop() if found else None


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
