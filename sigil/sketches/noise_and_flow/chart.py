"""The head of the sheet: a chart of an archipelago that is one number, and floats that are let go on it by the clock."""

from functools import cache
from math import floor

import numpy as np

from sigil import Frame, Graphics, Path, use_frame, use_time
from sigil.elements import Element, box, canvas
from sigil.events import PointerEvent
from sigil.signals import Readable, signal

from . import survey, symbols
from .contour import area, contours
from .field import HEIGHT, HOURS, MILE, RANGE, WIDTH
from .frame import border, gauge, graticule, on_gauge, rose, title, title_lines
from .lettering import Box, halo, lettered_in
from .pen import DOT, ENGRAVED, RED, filled, lines, stroked, words
from .plan import GAUGE, LEVELS, ROSE, TITLE, Plan, plan
from .relief import hachures
from .sea import sea
from .streams import followed
from .survey import FRAME, lettered
from .symbols import LAND, LAND_INK, MAGENTA, PAPER, SHORE, STREAM, TINTS, UNDER, WATER_INK, DRIES
from .tides import from_high_water, rise, told

TURN = 14.0                                     # seconds that a tide takes to go round
FLOATS = 24
KEEPS = 3 * HOURS                               # hours of its way that a float shows
COVERS = 12                                     # how many heights of the tide have the edge of the water found beforehand
WINDOW = Path.rect(FRAME, FRAME, WIDTH - 2 * FRAME, HEIGHT - 2 * FRAME)


# What stands still. A layer is one function, and the wells that show how the chart is made draw the same ones.


def tinted(pen: Graphics) -> None:
    """The depth as a colour, darker toward the shoal, and the ground that the tide covers and leaves."""
    here = sea()
    filled(pen, PAPER)
    pen.rect(0, 0, WIDTH, HEIGHT)
    for level, tint in TINTS:
        filled(pen, tint, "evenodd")
        lines(pen, contours(here.grid, here.height, level, least=160), closed=True)
    filled(pen, DRIES, "evenodd")
    lines(pen, survey.low_water(), closed=True)


def depths(pen: Graphics) -> None:
    here = sea()
    for level in LEVELS:
        found = contours(here.grid, here.height, level, least=260)
        symbols.depth_line(pen, level, found)
        if level <= -50:
            symbols.falls_inward(pen, [each for each in found if is_hollow(each, level)])


def is_hollow(outline: np.ndarray, level: float) -> bool:
    """Whether a closed line of the bed lies in the chart whole and has deeper water inside it."""
    if not survey.within(*outline.T, 2).all() or abs(area(outline)) > 24_000:
        return False
    step = outline[len(outline) // 7:][:9]
    way = step[-1] - step[0]
    inside = step[4] + 3 * np.sign(area(outline)) * np.array([-way[1], way[0]]) / max(float(np.hypot(*way)), 1e-6)
    return bool(-sea().depth(inside[None])[0] < level)


def streamed(pen: Graphics, wider: float = 1.0) -> None:
    """The steady stream, each line of it drawn out to nothing at both ends, and none given over ground that dries."""
    here = sea()
    filled(pen, STREAM)
    for line in survey.streams():
        afloat_there = here.depth(line) > 0.4
        for run in np.split(np.arange(len(line)), np.flatnonzero(np.diff(afloat_there)) + 1):
            if not afloat_there[run[0]] or len(run) < 16:
                continue
            part = line[run]
            fast = np.hypot(*here.grid.at(here.ways[0], part).T) / MILE
            gone = np.arange(len(part)) * 2.5
            is_closed = len(part) == len(line) and np.hypot(*(part[0] - part[-1])) < 4
            ends = 1 if is_closed else np.minimum(1, np.minimum(gone, gone[-1] - gone) / 46 + 0.1)
            pen.path(symbols.ribbon(part, wider * symbols.wide(fast) * ends))


def cut(pen: Graphics, boxes: list[Box], corner: float = 2.5) -> None:
    """Holes for figures, in a layer that is to be broken round them."""
    filled(pen, "black")
    for x, y, wide, high, turned in boxes:
        with pen.state():
            pen.translate(x, y)
            pen.rotate(turned)
            pen.rect(-wide / 2, -high / 2, wide, high, corner)


def figures(made: Plan) -> list[Box]:
    """The room that every figure in the water takes from the lines under it."""
    found = []
    for each in made.soundings:
        wide = 5.2 * len(str(each.whole)) + (4.2 if each.tenth is not None else 0) + 2.4
        found.append((*each.at, wide, 9.5, 0.0))
        if each.bottom:
            found.append((each.at[0], each.at[1] + 9.2, 5.2 * len(each.bottom) + 1.5, 6.5, 0.0))
    found += [(*at, 5.2 * len(name) + 3, 8.0, angle) for at, angle, name in made.numbers]
    found += [(*each.at, 15.0, 15.0, 0.0) for each in survey.rocks()]
    found += [(*each.line[8] + np.array([0.0, 0.0]), 9.0, 9.0, 0.0) for each in made.turnings]
    found += [box for _, _, box in made.lights if box]
    for line, _ in made.currents:
        found += [(*place, 9.0, 9.0, 0.0) for place in line[::2]]
    for each in made.turnings:
        found += [(*place, 9.0, 9.0, 0.0) for place in each.line[::2]]
    found += [(x, y, 13.0, 13.0, 0.0) for x, y, _ in made.eddies]
    found += [(x, y, 9.0, 7.0, 0.0) for each in made.overfalls for x, y, _, _ in each]
    found += [(*each.at, 15.0, 17.0, 0.0) for each in survey.anchorages()]
    found += [(each.at[0], each.at[1] - 7, 9.0, 20.0, 0.0) for each in made.buoys]
    return found


def the_land(pen: Graphics, made: Plan) -> None:
    """The land over the ends of everything that comes up to it, its strokes cut by whatever is lettered on it."""
    here = sea()
    filled(pen, LAND, "evenodd")
    lines(pen, survey.high_water(), closed=True)
    with pen.state(), pen.layer():
        filled(pen, LAND_INK)
        pen.path(Path.polygons(hachures(here.grid, here.height)))
        with pen.layer(blend_mode="destination-out"):
            halo(pen, made.names, 4.5)
            cut(pen, [box for *_, box in made.summits if box] + [(*at, 13.0, 13.0, 0.0) for _, at in made.letters])
    stroked(pen, SHORE, 0.75, (symbols.ON, 1.9))
    lines(pen, survey.low_water(), closed=True)
    for each in survey.cliffs():
        way = each[-1] - each[0]
        inland = 1 if here.depth((each[len(each) // 2] + 4 * np.array([-way[1], way[0]]) / np.hypot(*way))[None])[0] < here.depth(each[len(each) // 2][None])[0] else -1
        symbols.cliff(pen, each, inland)
    stroked(pen, SHORE, 1.5)
    lines(pen, survey.high_water(), closed=True)
    for x, y, high, box in made.summits:
        filled(pen, SHORE)
        pen.circle(x, y, 1.1)
        if box:
            words(pen, high, box[0], box[1] + 2.9, 8.5, SHORE, 400, "center", ENGRAVED)
    for island, (x, y) in made.letters:
        stroked(pen, LAND_INK, 0.6)
        pen.circle(x, y, 5.2)
        words(pen, lettered(island), x, y + 2.8, 8, SHORE, 600, "center", ENGRAVED)


def marked(pen: Graphics, made: Plan) -> None:
    """Every sign and every figure that stands in the water."""
    start, end, _, _ = survey.clearing()
    way, _ = survey.way_through()
    lead = survey.lead()
    x, y = survey.slack()
    here = sea()
    near = [line[np.hypot(*(line - (x, y)).T) < 96] for line in open_lines(contours(here.grid, here.steps[0], float(here.grid.at(here.steps[0], np.array([[x, y]]))[0]), least=0), (x, y), 96)]
    symbols.parting(pen, [line for line in near if len(line) > 6])
    symbols.track(pen, way)
    symbols.leading_line(pen, lead.front, lead.rear, lead.sea_end)
    symbols.clearing_line(pen, start, end)
    symbols.danger(pen, survey.danger_lines())
    for each in survey.rocks():
        symbols.rock(pen, each)
    for each in made.overfalls:
        symbols.overfalls(pen, each)
    for each in made.eddies:
        symbols.eddy(pen, *each)
    for each in made.turnings:
        turning(pen, each)
    for line, fast in made.currents:
        symbols.current_arrow(pen, line)
        symbols.rate_beside(pen, line[7], line[8] - line[6], fast, 7.5, 7.5)
    for at, angle, name in made.numbers:
        with pen.state():
            pen.translate(*at)
            pen.rotate(angle)
            words(pen, name, 0, 2.9, 8, symbols.LINE, 600, "center", ENGRAVED)
    for each in (*made.soundings, *made.drying):
        symbols.sounding(pen, each)
    for each in survey.anchorages():
        symbols.anchor(pen, *each.at)
    for each in made.buoys:
        symbols.buoy(pen, each)
    for index, (x, y) in enumerate(survey.diamonds()):
        symbols.diamond(pen, x, y, "ABCD"[index])
    if made.slack:
        words(pen, "slack", made.slack[0], made.slack[1] + 2.6, 9.5, WATER_INK, 400, "center", ENGRAVED, font_style="italic")
    for each, said, box in made.lights:
        symbols.sector_arcs(pen, each)
        symbols.light(pen, *each.at, each.faces)
        if box:
            words(pen, said, box[0], box[1] + 2.6, 7.8, SHORE, 600, "center", ENGRAVED)


def turning(pen: Graphics, each: survey.Turning) -> None:
    """The flood and the ebb of one place side by side, each with its rate at springs."""
    line = each.line
    side = symbols.ways(line)[8]
    off = np.array([-side[1], side[0]]) * 3.4
    symbols.tidal_arrow(pen, line - off, True)
    symbols.tidal_arrow(pen, line[::-1] + off, False)
    # Each rate stands on its own side of the two, where there is water under it and no rock.
    across, rocks = off / 3.4, np.array([rock.at for rock in survey.rocks()])
    for hand, rate in ((-1, each.flood), (1, each.ebb)):
        places = [line[index] + hand * far * across for far in (9.5, 12.0) for index in (8, 4, 12, 0, 16)]
        fits = [place for place in places if sea().depth(place + np.outer((-10, 0, 10), side)).min() > 0 and np.hypot(*(rocks - place).T).min() > 14]
        symbols.rate_beside(pen, fits[0] if fits else places[0], side, rate, 7.0, 0.8)


def open_lines(outlines: list[np.ndarray], middle: tuple[float, float], reach: float) -> list[np.ndarray]:
    """The parts of closed lines that lie within a round, each whole and by itself."""
    found = []
    for line in outlines:
        inside = np.hypot(*(line - middle).T) < reach
        if not inside.any():
            continue
        if not inside.all():
            line, inside = np.roll(line, -int(np.argmin(inside)), 0), np.roll(inside, -int(np.argmin(inside)))
        at = np.flatnonzero(inside)
        found += [line[run] for run in np.split(at, np.flatnonzero(np.diff(at) > 1) + 1)]
    return found


@cache
def ground() -> Graphics:
    pen = Graphics(WIDTH, HEIGHT)
    with pen.layer(clip=WINDOW):
        tinted(pen)
    return pen


@cache
def engraved() -> Graphics:
    """All that is printed over the tints: the lines, broken round every figure and every name, then the land, the signs and the names, and the border."""
    made, pen = plan(), Graphics(WIDTH, HEIGHT)
    x_rose, y_rose = survey.eye()
    with pen.layer(clip=WINDOW):
        with pen.state(), pen.layer():
            graticule(pen)
            streamed(pen)
            depths(pen)
            with pen.layer(blend_mode="destination-out"):
                cut(pen, figures(made))
                halo(pen, [*made.names, *made.courses])
                filled(pen, "black")
                pen.circle(x_rose, y_rose, ROSE + 14)
                cut(pen, title_lines(), 5)
        with pen.state():
            the_land(pen, made)
            marked(pen, made)
        lettered_in(pen, made.names, SHORE, WATER_INK)
        lettered_in(pen, made.courses, MAGENTA, MAGENTA)
        rose(pen, x_rose, y_rose)
        title(pen)
        gauge(pen)
    border(pen)
    return pen


# What moves.


class Floats:
    """Things that drift on the chart: where each is and the way it came, so many places to an hour."""

    EACH = 6                                    # places kept to an hour

    def __init__(self, places: np.ndarray, before: float = KEEPS):
        self.sea = sea()
        self.hour = 0.0
        self.trail = followed(self.sea.velocity, places, -before, 0.0, round(before * self.EACH))
        self.begun = np.zeros(len(places), dtype=int)       # the first of the kept places that is each one's own
        self.count = 0

    def step(self, hours: float) -> None:
        """Goes on by some hours in whole steps, and by what is left over from the last whole one."""
        self.hour += hours
        while self.count < floor(self.hour * self.EACH):
            start = self.count / self.EACH
            self.count += 1
            self.trail = np.concatenate([self.trail[1:], followed(self.sea.velocity, self.trail[-1], start, start + 1 / self.EACH, 1)[1:]])
            self.begun = np.maximum(self.begun - 1, 0)
            self.renew()

    def renew(self) -> None:
        """What has gone off the chart with all its way behind it, or has run aground, is let go again somewhere else."""
        x, y = self.trail[self.begun, np.arange(len(self.begun))].T
        now = self.trail[-1]
        off = lambda x, y: (x < 0) | (x > WIDTH) | (y < 0) | (y > HEIGHT)
        gone = off(x, y) & off(*now.T) & off(*self.trail[len(self.trail) // 2].T)
        for index in np.flatnonzero(gone | (self.sea.depth(now) < 0)):
            self.drop(index, afloat(1, seed=self.count * 100 + int(index))[0])

    def drop(self, index: int, place: np.ndarray) -> None:
        self.trail[:, index] = place
        self.begun[index] = len(self.trail) - 1

    def add(self, place: np.ndarray) -> None:
        self.trail = np.concatenate([self.trail, np.broadcast_to(place, (len(self.trail), 1, 2))], axis=1)
        self.begun = np.append(self.begun, len(self.trail) - 1)

    def now(self) -> np.ndarray:
        """Where each is at this moment, which is a part of a step past the last place kept."""
        return followed(self.sea.velocity, self.trail[-1], self.count / self.EACH, self.hour, 1)[-1]

    def bands(self, now: np.ndarray) -> list[Path]:
        """The way each came, from nothing at its oldest to its thickest where the float is now."""
        found = []
        for index, begun in enumerate(self.begun):
            line = np.vstack([self.trail[begun:, index], now[index]])
            moved = np.concatenate([[True], np.hypot(*np.diff(line, axis=0).T) > 1e-3])
            line = line[moved]
            if len(line) > 3:
                young = np.linspace(max(0, 1 - len(line) / len(self.trail)), 1, len(line))
                found.append(symbols.ribbon(line, 0.2 + 1.7 * young ** 1.5))
        return found


def afloat(count: int, seed: int = 5) -> np.ndarray:
    """Places in water of 15 metres or more, that chance picks, no two of them near and none on what is written."""
    chance, kept = np.random.default_rng(seed), []
    tried = chance.uniform((40, 40), (WIDTH - 40, HEIGHT - 40), (900, 2))
    for place in tried[sea().depth(tried) > 15]:
        if not is_written(place) and all(np.hypot(*(place - other)) > 110 for other in kept):
            kept.append(place)
        if len(kept) == count:
            break
    return np.array(kept)


def is_written(place: np.ndarray) -> bool:
    """Whether a place is under the title, the table of the tide or the compass."""
    in_box = any(left < place[0] < left + wide and top < place[1] < top + high for left, top, wide, high in (TITLE, GAUGE))
    return in_box or np.hypot(*(place - survey.eye())) < ROSE + 14


@cache
def edges() -> list[Path]:
    """The ground between low water and so many heights of the tide, each to be filled where the water has come to."""
    here = sea()
    low = survey.low_water()
    return [Path.polygons([*low, *contours(here.grid, here.height, RANGE * step / COVERS, least=60)]) for step in range(COVERS + 1)]


def is_lit(light: survey.Light, seconds: float) -> bool:
    """Whether a light shows at a moment: so many flashes of half a second, two seconds apart, and then dark until its round is over."""
    count, period = light.flashes
    since = seconds % period
    return since < 2 * count and since % 2 < 0.5


def chart(hour: Readable[float]) -> Element:
    """The chart, with its floats going on by the clock. A press lets one more go where the pointer is.

    The drawings over the lowest are passed over by the pointer: a box hears a press once for each thing in it that lies under the pointer.
    """
    floats, shown, time = Floats(afloat(FLOATS)), signal(0), use_time()

    @use_frame
    def go(frame: Frame) -> None:
        floats.step(frame.delta * HOURS / TURN)
        shown.set(shown.peek() + 1)

    def risen(pen: Graphics) -> None:
        with pen.layer(clip=WINDOW):
            filled(pen, UNDER, "evenodd")
            pen.path(edges()[round(rise(hour()) / RANGE * COVERS)])

    def moving(pen: Graphics) -> None:
        shown()
        now, seconds, made = hour(), time(), plan()
        with pen.layer(clip=WINDOW):
            at = floats.now()
            with pen.layer():
                filled(pen, RED)
                for band in floats.bands(at):
                    pen.path(band)
                with pen.layer(blend_mode="destination-out"):
                    pen.draw(kept_clear())
            filled(pen, RED)
            pen.instances(DOT, np.array([each for each in at if not is_written(each)]), scale=2.9)
            for light, _, _ in made.lights:
                if is_lit(light, seconds):
                    filled(pen, symbols.FLARE)
                    pen.circle(*light.at, 4.6)
                    stroked(pen, SHORE, 0.8)
                    pen.circle(*light.at, 4.6)
        after = from_high_water(now)
        x, y = on_gauge(after, rise(now))
        stroked(pen, RED, 1.2, cap="butt")
        pen.line(x, on_gauge(0, RANGE)[1], x, on_gauge(0, 0)[1])
        filled(pen, RED)
        pen.circle(x, y, 3)
        left, top, wide, high = GAUGE
        words(pen, f"{told(now)}, {rise(now):.1f} m", left + 10, top + high - 8, 8.5, RED, 600, "left", ENGRAVED, font_style="italic")

    def drop(event: PointerEvent) -> None:
        place = np.array(field.to_local(event.x, event.y), dtype=float)
        if sea().depth(place[None])[0] > 0 and not is_written(place):
            floats.add(place)

    over = {"position": "absolute", "inset": 0, "pointer_events": "none"}
    field = box(canvas(lambda pen: pen.draw(ground()), position="absolute", inset=0), canvas(risen, **over), canvas(lambda pen: pen.draw(engraved()), **over), canvas(moving, **over),
                position="relative", width=WIDTH, height=HEIGHT, flex_shrink=0, overflow="hidden", on_pointer_down=drop)
    return field


@cache
def kept_clear() -> Graphics:
    """What the red tracks are broken round: the figures, the names, the land that is written on, the title and the compass."""
    pen, made = Graphics(WIDTH, HEIGHT), plan()
    cut(pen, figures(made))
    halo(pen, [*made.names, *made.courses], 3.0)
    filled(pen, "black")
    pen.circle(*survey.eye(), ROSE + 14)
    pen.rect(*TITLE, 26)
    pen.rect(*GAUGE)
    return pen
