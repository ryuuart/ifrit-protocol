"""The same sea as other offices draw it: hour by hour for a pilot, by what floats have told, by how much goes through, and the land by itself."""

from functools import cache
from math import atan2, cos, pi, sin, tau

import numpy as np

from sigil import Graphics, Path, brush, kit
from sigil.elements import Element

from . import survey
from .contour import along, contours, ways
from .field import FLOW, HEIGHT, MILE, NEAPS, RANGE, WIDTH
from .pen import CELL, ENGRAVED, INK, filled, lines, pictured, stroked, words
from .plan import called, islands
from .relief import hachures
from .sea import sea
from .streams import followed
from .survey import FRAME, lettered, within
from .symbols import LAND, LAND_INK, PAPER, SHORE, WATER_INK, point
from .tides import HIGH_WATER, bearing, stream

DEEP_LAND = "#d9d2bd"


def whole_sea(pen: Graphics) -> float:
    """Lays the chart's own units over the width of a well, and answers how much smaller they are."""
    smaller = pen.width / (WIDTH - 2 * FRAME)
    pen.scale(smaller)
    pen.translate(-FRAME, -FRAME)
    return smaller


def shores(pen: Graphics, ground: object, width: float) -> None:
    filled(pen, ground, "evenodd")
    lines(pen, survey.high_water(), closed=True)
    stroked(pen, SHORE, width)
    lines(pen, survey.high_water(), closed=True)


# A tidal atlas: the stream at an hour, as heavy as it is fast.


@cache
def stations() -> np.ndarray:
    """Places in the water for arrows, as near each other as there is room, those of the straits before the others."""
    chance = np.random.default_rng(3)
    middles = [gap.ends.mean(0) for gap in survey.straits()]
    tried = np.vstack([middles, chance.uniform((FRAME + 20, FRAME + 20), (WIDTH - FRAME - 20, HEIGHT - FRAME - 20), (4000, 2))])
    tried = tried[(sea().depth(tried) > 4) & (np.arange(len(tried)) < 4) | (sea().depth(tried) > 8)]
    return tried[survey.far_enough(tried, 96)]


def at_hour(after: int) -> Element:
    def draw(pen: Graphics) -> None:
        larger = 1 / whole_sea(pen)
        hour = HIGH_WATER + after
        shores(pen, DEEP_LAND, 1.0 * larger)
        told: list[np.ndarray] = []
        for index, place in enumerate(stations()):
            springs, neaps = (float(np.hypot(*stream(place[None], hour, share)[0])) for share in (1.0, NEAPS))
            if springs < 0.05:
                told.append(place)
                words(pen, "slack", *place, 7.5 * larger, WATER_INK, 400, "center", ENGRAVED, font_style="italic")
                continue
            line = [place]
            for way in (-1, 1):
                at = place
                for _ in range(9):
                    step = stream(at[None], hour)[0]
                    at = at + way * 3.2 * step / max(float(np.hypot(*step)), 1e-6)
                    line.insert(0, at) if way == -1 else line.append(at)
            line = np.array(line)
            heavy = 0.55 + 1.5 * np.sqrt(springs / 2)
            stroked(pen, WATER_INK, heavy * larger, cap="butt")
            lines(pen, [line[:-1]])
            point(pen, line[-1], ways(line)[-1], (0.42 + 0.32 * heavy) * larger)
            side = ways(line)[9]
            beside = np.array([-side[1], side[0]]) * (0.9 + 1.3 * abs(side[1])) * larger       # a figure is wide, so it stands farther off from an arrow that goes up or down
            others = np.delete(stations(), index, 0)
            for off in (-8 * beside, 8 * beside, -12 * beside, 12 * beside):
                spot = place + off
                round_it = spot + np.array([(across, down) for across in (-13, -6, 0, 6, 13) for down in (-5, 0, 5)]) * larger
                away = np.abs(others - spot) / larger
                is_open = sea().depth(round_it).min() > -RANGE and within(*round_it.T).all()
                if is_open and not ((away[:, 0] < 17) & (away[:, 1] < 8)).any() and all(np.hypot(*(spot - other)) > 34 * larger for other in told):
                    break
            else:
                # The narrows have no room for a figure, so theirs is on the land beside them.
                if index:
                    continue
                spot = place + np.array([12, 26]) * larger
            told.append(spot)
            words(pen, f"{int(neaps * 10):02d},{int(springs * 10):02d}", *(spot + (0, 2.4 * larger)), 7.5 * larger, WATER_INK, 600, "center", ENGRAVED)
    name = f"{abs(after)} h {'before' if after < 0 else 'after'} high water"
    return kit.figure(pictured(draw, 156, background=PAPER, overflow="hidden"), label=name, gap=4)


def atlas() -> Element:
    return kit.figure(kit.comparison(*(at_hour(after) for after in (-5, -3, -1)), gap=10), kit.comparison(*(at_hour(after) for after in (1, 3, 5)), gap=10),
                      label="A tidal atlas", code="stream(places, hour)", caption="One picture to an hour. An arrow is as heavy as the water is fast. The figures are tenths of a knot, at neaps and at springs: 02,03 is two tenths and three.")


# A pilot chart: what floats have told of each square.


SQUARES = (8, 5)
POINTS = 16


@cache
def logs() -> tuple[np.ndarray, np.ndarray]:
    """What each of three thousand floats wrote down every half an hour for two tides: where it was, and how it went."""
    chance = np.random.default_rng(8)
    places = chance.uniform((FRAME, FRAME), (WIDTH - FRAME, HEIGHT - FRAME), (3400, 2))
    places = places[sea().depth(places) > 1][:3000]
    way = followed(sea().velocity, places, 0.0, 24.84, 200, every=4)
    went = np.stack([sea().velocity(at, 24.84 * index / 50) for index, at in enumerate(way)]) / MILE
    return way.reshape(-1, 2), went.reshape(-1, 2)


def pilot_chart() -> Element:
    size = np.array([(WIDTH - 2 * FRAME) / SQUARES[0], (HEIGHT - 2 * FRAME) / SQUARES[1]])
    places, went = logs()
    told = within(*places.T) & (sea().depth(places) > 0)
    places, went = places[told], went[told]
    square = ((places - FRAME) // size).astype(int)
    point_of = np.round(bearing(went) / 360 * POINTS).astype(int) % POINTS
    fast = np.hypot(*went.T)
    longest = 0.4
    off_land = sea().grid.at(survey.from_land(), places)
    fewest = min(int((np.all(square == (column, row), axis=1)).sum()) for column in range(SQUARES[0]) for row in range(SQUARES[1]))

    def draw(pen: Graphics) -> None:
        larger = 1 / whole_sea(pen)
        shores(pen, "#e2dbc6", 0.7 * larger)
        stroked(pen, "#b5ae9c", 0.5 * larger)
        pen.lines(np.array([(FRAME + size[0] * index, 0, FRAME + size[0] * index, HEIGHT) for index in range(1, SQUARES[0])] + [(0, FRAME + size[1] * index, WIDTH, FRAME + size[1] * index) for index in range(1, SQUARES[1])]))
        for column in range(SQUARES[0]):
            for row in range(SQUARES[1]):
                x, y = (np.array([column, row]) + 0.5) * size + FRAME
                here = (square[:, 0] == column) & (square[:, 1] == row)
                many = int(here.sum())
                if many:
                    # The rose stands amid the water that it tells of, and off the land.
                    open_water = places[here][off_land[here] > min(24.0, float(off_land[here].max()) * 0.8)]
                    x, y = open_water[np.hypot(*(open_water - places[here].mean(0)).T).argmin()]
                if many < 60:
                    words(pen, "no word" if many == 0 else f"only {many}", x, y + 3, 7 * larger, WATER_INK, 400, "center", ENGRAVED, font_style="italic")
                    continue
                share = np.bincount(point_of[here], minlength=POINTS) / many
                speed = np.bincount(point_of[here], fast[here], minlength=POINTS) / np.maximum(np.bincount(point_of[here], minlength=POINTS), 1)
                filled(pen, "#2d5663")
                for each in np.flatnonzero(share > 0.012):
                    turn = tau * each / POINTS
                    way = np.array([sin(turn), -cos(turn)])
                    root, tip = np.array([x, y]) + 11 * way, np.array([x, y]) + (11 + 62 * min(1.0, share[each] / longest)) * way
                    half = np.array([-way[1], way[0]]) * (1.2 + 4.6 * np.sqrt(speed[each] / 2))
                    pen.polygon([root - half, tip - half, tip + half, root + half])
                filled(pen, PAPER)
                stroked(pen, "#2d5663", 0.7 * larger)
                pen.fill(PAPER)
                pen.circle(x, y, 11)
                words(pen, round(many / 100), x, y + 4.4, 12.5, INK, 600, "center", ENGRAVED)
        for island, _, (x, y, reach) in islands():
            if reach > 40:
                words(pen, lettered(island), x + 2, y - 0.62 * reach, 9 * larger, LAND_INK, 600, "center", ENGRAVED)
    return kit.figure(pictured(draw, 398, background=PAPER, overflow="hidden"), label="A pilot chart", code="histogram(bearing(went), square)",
                      caption=f"What {len(went):,} notes in the logs of 3,000 floats say, over two tides. A ray goes the way they went: its length is how many did, four in ten of them at the longest, and its thickness is their speed. "
                              "In the ring is how many hundreds of notes there are" + (". Where few came by, it says so." if fewest < 60 else ", and there is no square that none came by."))


# A map of how much flows.


BANDS = ("#7ba0a6", "#c4a97a", "#5d8a93", "#a9b9a7", "#b58a68", "#8d877a", "#6e99a0", "#c9b98f", "#93a89a", "#76858a", "#a7a08e")


def flowing() -> Element:
    here = sea()
    number = here.steps[0]
    shown = [gap for gap in survey.straits()]
    known = sorted({round(here.numbers[0][island], 4) for island, _, _ in islands()})
    inner = number[int(FRAME / 4):-int(FRAME / 4), int(FRAME / 4):-int(FRAME / 4)]
    edges = [float(inner.min()), *known, float(inner.max())]
    # The scale is the greatest that lets every strait hold what goes through it.
    room = min(float(np.hypot(*(gap.ends[1] - gap.ends[0]))) / abs(here.numbers[0][gap.islands[0]] - here.numbers[0][gap.islands[1]]) for gap in shown)
    scale = 0.86 * room

    def draw(pen: Graphics) -> None:
        larger = 1 / whole_sea(pen)
        labels = []
        for index, (low, high) in enumerate(zip(edges, edges[1:])):
            wide = (high - low) * scale
            if (high - low) * FLOW < 1:
                continue
            for outline in contours(here.grid, number, (low + high) / 2, least=0, rounded=1):
                inside = within(*outline.T, -14)
                if inside.all() or not inside.any():
                    continue
                turned = -int(np.argmin(inside))
                outline, inside = np.roll(outline, turned, 0), np.roll(inside, turned)
                at = np.flatnonzero(inside)
                for run in np.split(at, np.flatnonzero(np.diff(at) > 1) + 1):
                    if len(run) < 30:
                        continue
                    line = along(outline[run], 8, closed=False)
                    line = np.column_stack([np.convolve(np.pad(line[:, each], 4, "edge"), np.ones(9) / 9, "valid") for each in (0, 1)])
                    filled(pen, BANDS[index % len(BANDS)])
                    pen.path(brush.ribbon(Path.polygon(line, closed=False), wide))
                    labels.append((line, wide, (high - low) * FLOW))
        shores(pen, LAND, 1.0 * larger)
        for island, _, (x, y, reach) in islands():
            if reach > 18:
                words(pen, lettered(island), x, y + 3 * larger, 9 * larger, SHORE, 600, "center", ENGRAVED)
        for line, wide, much in labels:
            size = float(np.clip(0.72 * wide, 7.5 * larger, 13 * larger))
            clear = here.depth(line) > 6
            clear &= within(*line.T, 40)
            if not clear.any():
                continue
            place = np.flatnonzero(clear)[int(clear.sum() * 0.3)]
            way = ways(line)[place]
            turn = (atan2(way[1], way[0]) + pi / 2) % pi - pi / 2
            with pen.state():
                pen.translate(*line[place])
                pen.rotate(turn)
                if size > wide:
                    filled(pen, PAPER)
                    pen.rect(-0.36 * size * len(f"{much:.0f}"), -0.55 * size, 0.72 * size * len(f"{much:.0f}"), 1.1 * size, 2)
                words(pen, f"{much:.0f}", 0, 0.34 * size, size, INK, 700, "center")
    return kit.figure(pictured(draw, 322, background=PAPER, overflow="hidden"), label="A map of how much goes by", code="ribbon(level line, difference)",
                      caption="Between two islands next to each other in number goes one band, as wide as what flows in it: the figure is thousands of cubic metres a second. It is the steady stream alone. "
                              "As wide as they may be with every strait still open, and none is wider at one end.")


# The land by itself.


def land_sheet(island: int = 2) -> Element:
    here = sea()
    outline = next(each for own, each, _ in islands() if own == island)
    low, high = outline.min(0) - 12, outline.max(0) + 12
    size = high - low
    tops = [(x, y, top) for x, y, top in survey.summits() if low[0] < x < high[0] and low[1] < y < high[1]]
    levels = np.arange(RANGE, 60, 4.0)

    def island_of(draw) -> Element:
        def drawn(pen: Graphics) -> None:
            larger = min(pen.width / size[0], pen.height / size[1])
            pen.translate((pen.width - larger * size[0]) / 2, (pen.height - larger * size[1]) / 2)
            pen.scale(larger)
            pen.translate(*(-low))
            filled(pen, LAND)
            pen.polygon(outline)
            with pen.state(), pen.layer(clip=Path.polygon(outline)):
                draw(pen)
            stroked(pen, SHORE, 1.2)
            pen.polygon(outline)
            for x, y, top in tops:
                filled(pen, SHORE)
                pen.circle(x, y, 1.1)
                filled(pen, LAND)
                pen.rect(x + 2.5, y - 4.4, 5.0 * len(str(top)) + 1, 8.6)
                words(pen, top, x + 3, y + 2.9, 8.5, SHORE, 400, "left", ENGRAVED)
        return pictured(drawn, 246, background=CELL, overflow="hidden")

    def strokes(pen: Graphics) -> None:
        filled(pen, LAND_INK)
        pen.path(Path.polygons(hachures(here.grid, here.height)))

    def level_lines(pen: Graphics) -> None:
        for index, level in enumerate(levels):
            stroked(pen, "#8a5a2e", 1.15 if index % 5 == 0 else 0.55)
            lines(pen, contours(here.grid, here.height, level, least=12), closed=True)

    def form_lines(pen: Graphics) -> None:
        stroked(pen, "#8a5a2e", 0.75, (8, 2.2), "butt")
        # No height is known but at the tops, so the lines only follow the shape and stand where that turns: the closer, the steeper.
        for level in np.quantile(here.height[here.height > RANGE + 1], np.linspace(0, 0.97, 9)):
            lines(pen, contours(here.grid, here.height, float(level), least=30), closed=True)

    def cut(pen: Graphics) -> None:
        x, y, top = max(tops, key=lambda each: each[2])
        across = np.linspace(low[0], high[0], 300)
        ground = here.grid.at(here.height, np.column_stack([across, np.full(300, y)])) - RANGE
        larger, foot, tall = pen.width / size[0], pen.height - 14, (pen.height - 26) / top
        for index, level in enumerate(levels):
            stroked(pen, "#c9b79b", 0.9 if index % 5 == 0 else 0.4)
            if level - RANGE < top:
                pen.line(0, foot - (level - RANGE) * tall, pen.width, foot - (level - RANGE) * tall)
        dry = ground > 0
        line = np.column_stack([(across[dry] - low[0]) * larger, foot - ground[dry] * tall])
        filled(pen, LAND)
        pen.polygon([(line[0, 0], foot), *line, (line[-1, 0], foot)])
        stroked(pen, SHORE, 1.3)
        pen.polygon(line, closed=False)
        stroked(pen, WATER_INK, 0.9)
        pen.line(0, foot, pen.width, foot)
        words(pen, f"{top} m", (x - low[0]) * larger, foot - top * tall - 3, 9, SHORE, 400, "center", ENGRAVED)
        words(pen, f"through the top, west to east; heights {tall / larger * 1852 / MILE:.0f} times what they are", 4, pen.height - 3, 9, WATER_INK, 400, "left", ENGRAVED, font_style="italic")
    name = called()[island]
    return kit.figure(
        kit.comparison(kit.figure(island_of(strokes), label="Strokes", caption="Down the slope. They show it, and measure nothing."),
                       kit.figure(island_of(level_lines), label="Level lines", caption="Every four metres, the fifth of them heavy. They are counted."),
                       kit.figure(island_of(form_lines), label="Form lines", caption="Where nobody has measured: broken, and with no figure."), gap=12),
        pictured(cut, 96, background=CELL),
        label=f"The land of {name}, by three hands", code="hachures(height)   contours(height, level)",
        caption="One height and the same two figures. Only the way of drawing it is another.")


def section() -> list[Element]:
    return [kit.columns(atlas(), flowing(), spans=(7, 5)), kit.columns(pilot_chart(), land_sheet(), spans=(6, 6))]
