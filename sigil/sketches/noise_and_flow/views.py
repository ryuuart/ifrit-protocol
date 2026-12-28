"""Two more things that a chart carries for a danger: the place itself at a larger scale, and the land as it looks from the sea before it."""

from functools import cache

import numpy as np

from sigil import Graphics, Path, kit
from sigil.color import mix
from sigil.elements import Element

from . import survey, symbols
from .contour import area, contours
from .field import ISLANDS, MILE, RANGE, RELIEF, Grid, number
from .pen import ENGRAVED, INK, filled, lines, pictured, stroked, words
from .plan import Sounding, called, islands
from .relief import hachures
from .sea import sea
from .streams import streamlines
from .survey import Rock
from .symbols import DRIES, LAND, LAND_INK, PAPER, SHORE, TINTS, WATER_INK

TIMES, WIDE, HIGH = 4.0, 552.0, 316.0           # how much larger the plan is, and its size in units of the page
MARGIN = 14.0
OFF = 6.0                                       # miles from the front beacon that the ship is, on the leading line
LOOKS, SKY = 66.0, 158.0                       # degrees that she looks over, and how high the picture is
EYE = 5.0                                       # metres: how high she looks from
POLE = 6.0                                      # metres: how high a beacon stands over its ground
LIFTED = 100.0                                  # how much higher than it is wide everything is drawn


@cache
def plan_grid() -> Grid:
    middle = survey.straits()[0].ends.mean(0)
    return Grid(float(middle[0]) - WIDE / TIMES * 0.47, float(middle[1]) - HIGH / TIMES * 0.5, WIDE / TIMES, HIGH / TIMES, 1.0)


@cache
def close_to() -> np.ndarray:
    """The bed of the narrows with all eight octaves in it, that the chart has smoothed down to five."""
    return (number(*plan_grid().places, octaves=8) - ISLANDS) * RELIEF


@cache
def pinnacles() -> list[Rock]:
    """Every top of the fine bed that stands over what is drawn on the chart and comes within six metres of the surface."""
    grid, fine = plan_grid(), close_to()
    x, y = grid.places
    coarse = sea().grid.at(sea().height, np.stack([x, y], axis=-1))
    tops = survey.peaks_of(fine, 3) & (fine - coarse > survey.STANDS) & (fine > -survey.SHOAL) & (fine < RANGE) & (coarse < -1)
    places, high = np.column_stack([x[tops], y[tops]]), fine[tops]
    order = np.argsort(-high)
    return [Rock(tuple(places[order][index].tolist()), float(high[order][index])) for index in survey.far_enough(places[order], 6)]


def narrows() -> Element:
    grid, fine = plan_grid(), close_to()
    chance = np.random.default_rng(4)
    tried = chance.uniform((grid.left + 2, grid.top + 2), (grid.left + grid.width - 2, grid.top + grid.height - 2), (6000, 2))
    depth = -grid.at(fine, tried)
    kept: list[Sounding] = []
    shut = [np.array(rock.at) for rock in pinnacles()] + [np.array(survey.diamonds()[0])]
    for index in np.argsort(depth):
        place, deep = tried[index], float(depth[index])
        if deep > 0.3 and all(np.hypot(*(place - other)) > 4.6 for other in shut) and all(np.hypot(*(place - other.at)) > (4.4 if deep < 8 else 6.4) for other in kept):
            kept.append(Sounding(tuple(place.tolist()), deep))

    # A hollow on the land that is too small to letter round is left out, and a rock of that size is not.
    coast = [each for each in contours(grid, fine, RANGE, least=3) if abs(area(each)) > 30 or grid.at(fine, each.mean(0)[None])[0] > RANGE]

    def draw(pen: Graphics) -> None:
        small = 1 / TIMES
        with pen.state(), pen.layer(clip=Path.rect(0, 0, WIDE, HIGH)):
            pen.scale(TIMES)
            pen.translate(-grid.left, -grid.top)
            filled(pen, PAPER)
            pen.rect(grid.left, grid.top, grid.width, grid.height)
            for level, tint in TINTS:
                filled(pen, tint, "evenodd")
                lines(pen, contours(grid, fine, level, least=4), closed=True)
            with pen.state(), pen.layer():
                filled(pen, symbols.STREAM)
                x, y = grid.places
                here = np.stack([x, y], axis=-1)
                way = sea().grid.at(sea().ways[0], here)
                for line in streamlines(grid, way, 5.0, step=1.0, slowest=0.02, shortest=14):
                    pen.path(symbols.ribbon(line, 1.5 * small * symbols.wide(np.hypot(*grid.at(way, line).T) / MILE)))
                for level in (-2.0, -5.0, -10.0, -20.0):
                    dash, wide = symbols.PATTERNS[level]
                    stroked(pen, symbols.LINE, wide * small * 1.2, [each * small * 1.2 for each in dash])
                    lines(pen, contours(grid, fine, level, least=6), closed=True)
                with pen.layer(blend_mode="destination-out"):
                    filled(pen, "black")
                    for each in kept:
                        pen.rect(each.at[0] - 1.9, each.at[1] - 1.3, 3.8, 2.7, 0.6)
                    for each in pinnacles():
                        pen.circle(*each.at, 2.1)
            filled(pen, DRIES, "evenodd")
            lines(pen, contours(grid, fine, 0, least=3), closed=True)
            filled(pen, LAND, "evenodd")
            lines(pen, coast, closed=True)
            filled(pen, LAND_INK)
            pen.path(Path.polygons(hachures(grid, sea().grid.at(sea().height, here), apart=0.85, wide=0.72, rows=(RANGE + 0.8, 5.2, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27))))
            stroked(pen, SHORE, 0.24, (symbols.ON, 0.6))
            lines(pen, contours(grid, fine, 0, least=3), closed=True)
            stroked(pen, SHORE, 0.46)
            lines(pen, coast, closed=True)
        # The signs are as large here as on the chart, so they are drawn in the units of the page.
        on_plan = lambda at: ((at[0] - grid.left) * TIMES, (at[1] - grid.top) * TIMES)
        with pen.layer(clip=Path.rect(0, 0, WIDE, HIGH)):
            for each in kept:
                symbols.sounding(pen, Sounding(on_plan(each.at), each.depth), 11.0)
            for each in pinnacles():
                stroked(pen, SHORE, 1.1, (symbols.ON, 2.5))
                pen.circle(*on_plan(each.at), 8.0)
                symbols.rock(pen, Rock(on_plan(each.at), each.height))
            symbols.diamond(pen, *on_plan(survey.diamonds()[0]), "A", 9.0)
            for island, half in zip(survey.straits()[0].islands, (0, 1)):
                x, y = driest(called()[island], half)
                words(pen, called()[island], x, y + 4, 13, SHORE, 600, "center", ENGRAVED)
        frame(pen, grid)
    return kit.figure(pictured(draw, HIGH, background=PAPER), label="The narrows, four times as large", code="number(x, y, octaves=8)",
                      caption=f"The chart is drawn from five octaves, as a coast is smoothed at a small scale. With three more there are {len(pinnacles())} rocks here within six metres of the surface, where the chart has room for "
                              f"{sum(grid.left < rock.at[0] < grid.left + grid.width and grid.top < rock.at[1] < grid.top + grid.height for rock in survey.rocks())}. A sounding stands on the shoalest place about it.")


def driest(name: str, half: int) -> tuple[float, float]:
    """Where in the upper half of the plan or the lower a name has the highest ground under the whole of it."""
    grid, wide = plan_grid(), 3.6 * len(name)
    x, y = np.meshgrid(np.arange(wide + 8, WIDE - wide - 8, 4), np.arange(12, HIGH / 2 - 12, 4) + half * HIGH / 2)
    under = np.stack([np.stack([x + across * wide, y + down * 7], axis=-1) for across in np.linspace(-1, 1, 7) for down in (-1, 0, 1)])
    least = grid.at(close_to(), under / TIMES + (grid.left, grid.top)).min(0)
    best = np.unravel_index(least.argmax(), least.shape)
    return float(x[best]), float(y[best])


def frame(pen: Graphics, grid: Grid) -> None:
    """The scale of the plan down both its sides: a tenth of a mile to a part."""
    tenth = MILE * TIMES / 10
    filled(pen, INK)
    for index in range(int(HIGH / tenth) + 1):
        for x in (0.0, WIDE - 5):
            pen.rect(x + 2.5 * (index % 2), index * tenth, 2.5, min(tenth, HIGH - index * tenth))
    stroked(pen, INK, 0.8, cap="butt")
    pen.rect(0.5, 0.5, WIDE - 1, HIGH - 1)
    pen.lines(np.array([(5, 0, 5, HIGH), (WIDE - 5, 0, WIDE - 5, HIGH)]))


# From the sea.


@cache
def ship() -> tuple[np.ndarray, float]:
    """Where she is, so many miles out on the leading line, and the bearing of the beacons from there."""
    lead = survey.lead()
    out = np.asarray(lead.sea_end) - lead.front
    return np.asarray(lead.front) + out / np.hypot(*out) * OFF * MILE, float(survey.bearing(-out))


@cache
def skyline() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each way that is looked in, how high the ground stands over the horizon at each distance.

    What is far off has sunk by the roundness of the sea.
    """
    standing, middle = ship()
    turns = np.radians(np.linspace(middle - LOOKS / 2, middle + LOOKS / 2, 900))
    out = np.arange(6.0, 420.0, 1.5)
    places = standing + out[None, :, None] * np.stack([np.sin(turns), -np.cos(turns)], axis=-1)[:, None]
    ground = sea().grid.at(sea().height, places) - RANGE
    ground[~survey.within(places[..., 0], places[..., 1], -28)] = -9
    miles = out / MILE
    sunk = np.maximum(miles / 2.08 - np.sqrt(EYE), 0) ** 2
    return np.degrees(turns), out, np.where(ground > 0, np.degrees(np.arctan((ground - sunk) / (miles * 1852))), 0).clip(0)


@cache
def skyline_islands() -> np.ndarray:
    """Which island is the highest thing seen each way, or -1 where it is the sea."""
    turns, out, over = skyline()
    standing, _ = ship()
    top = over.argmax(1)
    places = standing + out[top, None] * np.stack([np.sin(np.radians(turns)), -np.cos(np.radians(turns))], axis=-1)
    away = np.stack([np.hypot(places[:, None, 0] - outline[None, :, 0], places[:, None, 1] - outline[None, :, 1]).min(1) for _, outline, _ in islands()])
    return np.where(over.max(1) > 0.001, np.array([island for island, _, _ in islands()])[away.argmin(0)], -1)


def seen_over(high: float, far: float) -> float:
    """How many degrees over the horizon something stands that is so high, so far off."""
    miles = far / MILE
    return float(np.degrees(np.arctan((high - max(miles / 2.08 - EYE ** 0.5, 0) ** 2) / (miles * 1852))))


def from_seaward() -> Element:
    turns, out, over = skyline()
    standing, middle = ship()
    ranges = [(start, start + 13) for start in range(0, 420, 13)]
    shade = [mix(LAND, PAPER, min(0.85, (near / 330) ** 0.8), "srgb") for near, _ in ranges]

    def draw(pen: Graphics) -> None:
        wide = pen.width
        step = wide / LOOKS
        horizon = SKY - 26
        across, tall = (turns - turns[0]) * step, step * LIFTED
        crests = np.stack([over[:, (out >= near) & (out < far)].max(1) for near, far in ranges]) * tall
        # A crest has a line where it stands over all that is nearer, and the ground falls behind it.
        nearer = np.vstack([np.zeros(len(turns)), np.maximum.accumulate(crests)[:-1]])
        behind = np.vstack([crests[1:], np.zeros(len(turns))])
        edge = (crests > nearer + 0.3) & ((crests >= behind) | (crests >= crests.max(0) - 0.01))
        whole = crests.max(0)
        for high, tint, seen in reversed(list(zip(crests, shade, edge))):
            if high.max() < 0.4:
                continue
            filled(pen, tint)
            pen.polygon(np.vstack([np.column_stack([across, horizon - high]), [(wide, horizon), (0, horizon)]]))
            for run in np.split(np.arange(len(turns)), np.flatnonzero(np.diff(seen)) + 1):
                if not seen[run[0]] or len(run) < 4:
                    continue
                line = np.column_stack([across[run], horizon - high[run]])
                stroked(pen, SHORE, 0.8)
                pen.polygon(line, closed=False)
        # Strokes fall down the hills in rows, each leaning the way the ground falls and thicker where that is out of the light, which comes from the left.
        slope, rows = np.gradient(np.convolve(np.pad(whole, 6, "edge"), np.ones(13) / 13, "valid"), across), 6
        filled(pen, LAND_INK)
        for row in range(rows):
            at = np.arange(row % 2 * 2, len(turns), 4)
            at = at[whole[at] > 1.4 * rows]
            long, lean = whole[at] / rows, np.clip(slope[at], -1.6, 1.6)
            top = np.column_stack([across[at] - lean * long * row * 0.45, horizon - whole[at] + long * row])
            foot = top + np.column_stack([-lean * long * 0.4, long * 0.84])
            half = np.column_stack([0.1 + 0.5 * np.clip(0.6 - 0.55 * slope[at], 0.25, 1), 0 * long])
            pen.path(Path.polygons(np.stack([top - half, top + half, foot], axis=1)))
        stroked(pen, SHORE, 1.2)
        for run in np.split(np.arange(len(turns)), np.flatnonzero(np.diff(whole > 0.4)) + 1):
            if whole[run[0]] > 0.4 and len(run) > 2:
                pen.polygon(np.column_stack([across[run], horizon - whole[run]]), closed=False)
        stroked(pen, INK, 1.0, cap="butt")
        pen.line(0, horizon, wide, horizon)
        stroked(pen, WATER_INK, 0.5)
        chance = np.random.default_rng(2)
        starts, down = chance.uniform(0, wide, 90), chance.uniform(2.5, 9, 90)
        pen.lines(np.column_stack([starts, horizon + down, starts + 5 + 2.2 * down, horizon + down]))
        for true in range(int(turns[0]) // 10 * 10 + 10, int(turns[-1]) + 1, 10):
            x = (true - turns[0]) * step
            if 14 < x < wide - 14:
                stroked(pen, INK, 0.7, cap="butt")
                pen.line(x, SKY - 15, x, SKY - 11)
                words(pen, f"{true % 360:03d}°", x, SKY - 2, 9, INK, 400, "center", ENGRAVED)

        def at_sight(place) -> tuple[float, int, float]:
            """How far across a place is seen, in which of the directions, and how far off."""
            way = np.asarray(place) - standing
            true = (float(survey.bearing(way)) - turns[0]) % 360
            return true * step, min(int(true / LOOKS * len(turns)), len(turns) - 1), float(np.hypot(*way))
        # Each stretch of the skyline has the name of the island it belongs to, over the highest of it.
        owners, named = skyline_islands(), set()
        for run in sorted(np.split(np.arange(len(turns)), np.flatnonzero(np.diff(owners)) + 1), key=lambda run: -float(whole[run].max())):
            island, top = int(owners[run[0]]), int(run[whole[run].argmax()])
            if island >= 0 and island not in named and whole[top] > 3 and len(run) > 24:
                named.add(island)
                half = 4.4 * len(called()[island]) + 4
                words(pen, called()[island], min(max(across[top], half), wide - half), horizon - whole[max(0, top - 60):top + 60].max() - 7, 11, SHORE, 600, "center", ENGRAVED)
        for each in survey.lights():
            x, index, far = at_sight(each.at)
            up = seen_over(each.height, far) * tall
            if 6 < x < wide - 6 and up > 0 and up >= float(crests[[near < far - 8 for near, _ in ranges], index].max(initial=0)):
                filled(pen, SHORE)
                foot = max(0.0, seen_over(max(0.0, float(sea().grid.at(sea().height, np.asarray(each.at)[None])[0]) - RANGE), far)) * tall
                pen.polygon([(x - 1.7, horizon - foot), (x + 1.7, horizon - foot), (x + 0.9, horizon - up), (x - 0.9, horizon - up)])
                filled(pen, symbols.MAGENTA)
                pen.polygon([(x + 1.5, horizon - up - 1), (x + 9, horizon - up - 7.5), (x + 11, horizon - up - 3)])

        # The two marks, one over the other as they are on the line.
        lead = survey.lead()
        for at in (lead.rear, lead.front):
            x, _, far = at_sight(at)
            ground = float(sea().grid.at(sea().height, np.asarray(at)[None])[0]) - RANGE
            foot, top = (horizon - max(0.0, seen_over(high, far)) * tall for high in (max(0.0, ground), ground + POLE))
            stroked(pen, SHORE, 1.4, cap="butt")
            pen.line(x, foot, x, top)
            filled(pen, PAPER)
            pen.circle(x, top, 3.4)
            stroked(pen, SHORE, 1.2)
            pen.circle(x, top, 3.4)
            words(pen, f"{ground + POLE:.0f} m", x + 7, top + 3, 9, SHORE, 400, "left", ENGRAVED)
        x = LOOKS / 2 * step
        stroked(pen, symbols.MAGENTA, 0.8, (3, 2), "butt")
        pen.line(x, 14, x, top - 6)
        words(pen, f"beacons in line, {round(middle):03d}°", x + 5, 20, 9.5, symbols.MAGENTA, 400, "left", ENGRAVED, font_style="italic")
    return kit.figure(pictured(draw, SKY, background=PAPER), label="The land as it opens from seaward, on the leading line", code="arctan((height - sunk) / distance)",
                      caption=f"The skyline by bearing at high water, from an eye {EYE:.0f} metres over the sea and {OFF:.0f} miles from the front beacon. The two marks are one over the other, with what each stands over the water. A nearer crest hides a farther one, and what is far has sunk under the round of the sea. Heights are drawn {LIFTED:.0f} times what they are.")
