"""The same sea as other offices draw it: hour by hour for a pilot, by what floats have told, by how much goes through, and the land by itself."""

from functools import cache
from math import atan2, cos, sin, tau

import numpy as np

from sigil import Graphics, Path, brush, kit
from sigil.elements import Element

from . import survey
from .contour import along, contours, ways
from .field import FLOW, HEIGHT, MILE, NEAPS, RANGE, WIDTH
from .pen import CELL, ENGRAVED, INK, filled, lines, pictured, stroked, words
from .lettering import Figure, Room, readable
from .plan import called, islands
from .relief import hachures
from .sea import sea
from .streams import followed
from .survey import FRAME, lettered, within
from .symbols import LAND, LAND_INK, PAPER, SHORE, WATER_INK, point
from .tides import HIGH_WATER, SLACK, bearing, is_another, safe, stream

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


REDUCED = 5.1                                   # how many units of the chart go to one of the page in a picture of the atlas
Told = tuple[np.ndarray, np.ndarray | None, float, np.ndarray | None, Figure]       # the place, the arrow of springs, how fast that is, the arrow of neaps where it is another, and the figures of both


@cache
def stations() -> np.ndarray:
    """Places in the water where an arrow would do, those of the straits before the others."""
    chance = np.random.default_rng(3)
    tried = np.vstack([[each.at for each in survey.passages()], chance.uniform((FRAME + 40, FRAME + 40), (WIDTH - FRAME - 40, HEIGHT - FRAME - 40), (4000, 2))])
    tried = tried[(np.arange(len(tried)) < len(survey.passages())) | (sea().depth(tried) > 8)]
    return tried[survey.far_enough(tried, 116)]


def carried(place: np.ndarray, hour: float, share: float, half: int = 9) -> np.ndarray:
    """A short stretch of the stream of an hour through a place, the way the water goes."""
    line = [place]
    for way in (-1, 1):
        at = place
        for _ in range(half):
            step = stream(at[None], hour, share)[0]
            at = at + way * 0.63 * REDUCED * step / max(float(np.hypot(*step)), 1e-6)
            line.insert(0, at) if way == -1 else line.append(at)
    return np.array(line)


def told_at(hour: float) -> list[Told | Figure]:
    """What an hour's picture has room for: an arrow is there with its figures or it is not there."""
    room, found, size = Room(), [], 7.5 * REDUCED
    for index, place in enumerate(stations()):
        springs, neaps = (stream(place[None], hour, share)[0] for share in (1.0, NEAPS))
        fast, slow = float(np.hypot(*springs)), float(np.hypot(*neaps))
        if fast < SLACK and slow < SLACK:
            found += filter(None, [room.first([Figure("slack", tuple(place.tolist()), 0.0, size)], top=0)])
            continue
        before, line, other = room.taken.copy(), carried(place, hour, 1.0), None
        side = ways(line)[len(line) // 2]
        side = np.array([-side[1], side[0]])
        if is_another(springs, neaps) or fast < SLACK:
            other = carried(place + 5.0 * REDUCED * side * (fast >= SLACK), hour, NEAPS)
        line = line if fast >= SLACK else None
        arrows = [(*at, 3.6 * REDUCED, 3.6 * REDUCED, 0.0) for each in (line, other) if each is not None for at in each[::3]]
        if index >= len(survey.straits()) and not room.is_free(arrows, high=0):
            continue
        room.take(arrows)
        said = ",".join("00" if each < SLACK else f"{safe(each, 'rate', 0.1) * 10:02.0f}" for each in (slow, fast))
        # A figure is wide, so it stands farther off from an arrow that goes up or down. That of a strait may stand on the land beside it.
        spots = [Figure(said, tuple((place + hand * (far + 7 * abs(side[0])) * REDUCED * side).tolist()), 0.0, size) for far in (7, 10, 13) for hand in (-1, 1)]
        figure = room.first(spots, top=0)
        if index < len(survey.straits()) and not figure:
            round_it = sorted(((across, down) for across in range(-40, 41, 4) for down in range(-36, 37, 4)), key=lambda off: np.hypot(*off))
            figure = room.first((Figure(said, tuple((place + REDUCED * np.array(off)).tolist()), 0.0, size) for off in round_it), low=RANGE)
        if figure:
            found.append((place, line, fast, other, figure))
        else:
            room.taken = before
    return found


def at_hour(after: int) -> Element:
    found = told_at(HIGH_WATER + after)

    def draw(pen: Graphics) -> None:
        larger = 1 / whole_sea(pen)
        shores(pen, DEEP_LAND, 1.0 * larger)
        for each in found:
            if isinstance(each, Figure):
                words(pen, each.said, each.at[0], each.at[1] + 0.3 * each.size, each.size, WATER_INK, 400, "center", ENGRAVED, font_style="italic")
                continue
            place, line, fast, other, figure = each
            heavy = 0.55 + 1.5 * np.sqrt(fast / 2)
            if line is not None:
                stroked(pen, WATER_INK, heavy * larger, cap="butt")
                lines(pen, [line[:-1]])
                point(pen, line[-1], ways(line)[-1], (0.42 + 0.32 * heavy) * larger)
            if other is not None:
                stroked(pen, WATER_INK, 0.7 * larger, (2.2 * larger, 1.4 * larger), "butt")
                lines(pen, [other[:-1]])
                point(pen, other[-1], ways(other)[-1], 0.6 * larger)
            way = place - figure.at
            far = float(np.hypot(*way)) / REDUCED
            if far > 18:
                stroked(pen, WATER_INK, 0.6 * larger)
                pen.line(*(figure.at + way * 7 / far * max(1.0, 1.5 * abs(way[0]) / np.hypot(*way))), *(place - way * 3.5 / far))
            words(pen, figure.said, figure.at[0], figure.at[1] + 0.3 * figure.size, figure.size, WATER_INK, 600, "center", ENGRAVED)
    name = f"{abs(after)} h {'before' if after < 0 else 'after'} high water"
    return kit.figure(pictured(draw, 157, background=PAPER, overflow="hidden"), label=name, gap=4)


def atlas() -> Element:
    return kit.figure(kit.comparison(*(at_hour(after) for after in (-5, -3, -1)), gap=10), kit.comparison(*(at_hour(after) for after in (1, 3, 5)), gap=10),
                      label="A tidal atlas", code="stream(places, hour)",
                      caption="One picture to an hour. An arrow is as heavy as the water is fast. The figures are tenths of a knot, at neaps and at springs: 02,03 is two tenths and three. "
                              "Where neaps go another way they have a broken arrow of their own, and nothing between the two can be told. Slack, or 00, is no stream at that hour.")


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


BAND, FINE = "#6f9aa3", "#a9bfc0"
CHEVRON = Path.polygon([(-0.34, -0.36), (-0.02, -0.36), (0.34, 0), (-0.02, 0.36), (-0.34, 0.36), (0.02, 0)])


def smoothed(line: np.ndarray) -> np.ndarray:
    line = along(line, 8, closed=False)
    return np.column_stack([np.convolve(np.pad(line[:, each], 4, "edge"), np.ones(9) / 9, "valid") for each in (0, 1)])


def flowing() -> Element:
    here = sea()
    number = here.steps[0]
    of = {island: here.numbers[0][island] for island, _, _ in islands()}
    known = sorted({round(each, 4) for each in of.values()})
    inner = number[int(FRAME / 4):-int(FRAME / 4), int(FRAME / 4):-int(FRAME / 4)]
    edges = [float(inner.min()), *known, float(inner.max())]
    # The scale is the greatest that lets every strait hold what goes through it.
    scale = 0.86 * min(float(np.hypot(*(gap.ends[1] - gap.ends[0]))) / abs(of[gap.islands[0]] - of[gap.islands[1]]) for gap in survey.straits())
    bands: list[tuple[np.ndarray, float, float, bool]] = []
    for index, (low, high) in enumerate(zip(edges, edges[1:])):
        for outline in contours(here.grid, number, (low + high) / 2, least=0, rounded=1) if (high - low) * FLOW >= 1 else ():
            inside = within(*outline.T, -14)
            if inside.all() or not inside.any():
                continue
            turned = -int(np.argmin(inside))
            outline, inside = np.roll(outline, turned, 0), np.roll(inside, turned)
            at = np.flatnonzero(inside)
            for run in np.split(at, np.flatnonzero(np.diff(at) > 1) + 1):
                if len(run) >= 30:
                    line = smoothed(outline[run])
                    middle = len(line) // 2
                    with_it = float(here.grid.at(here.ways[0], line[middle:middle + 1])[0] @ ways(line)[middle]) > 0
                    bands.append((line if with_it else line[::-1], (high - low) * scale, (high - low) * FLOW, 0 < index < len(edges) - 2))
    gap = survey.straits()[0]
    one, other = sorted(gap.islands, key=of.get)
    passing = sorted(round((high - low) * FLOW) for low, high in zip(known, known[1:]) if of[one] - 1e-3 <= low and high <= of[other] + 1e-3)

    def draw(pen: Graphics) -> None:
        foot = 20.0
        with pen.state(), pen.layer(clip=Path.rect(0, 0, pen.width, pen.height - foot)):
            larger = 1 / whole_sea(pen)
            stroked(pen, FINE, 0.45 * larger)
            for level in np.arange(-120, 125, 5):
                lines(pen, contours(here.grid, number, level / FLOW, least=20), closed=True)
            for line, wide, _, is_between in bands:
                shape = brush.ribbon(Path.polygon(line, closed=False), wide)
                if is_between:
                    filled(pen, BAND)
                    pen.path(shape)
                else:
                    filled(pen, PAPER)
                    pen.path(shape)
                    stroked(pen, BAND, 1.1 * larger, (3 * larger, 2 * larger), "butt")
                    pen.path(shape)
                at = np.arange(9, len(line) - 4, 17)
                filled(pen, PAPER if is_between and wide > 2.4 * larger else INK)
                pen.instances(CHEVRON, line[at], rotate=np.arctan2(*ways(line)[at].T[::-1]), scale=max(0.8 * wide, 4.6 * larger))
            shores(pen, LAND, 1.0 * larger)
            for line, wide, much, is_between in bands:
                size = float(np.clip(0.72 * wide, 7.5 * larger, 13 * larger))
                clear = (here.depth(line) > 6) & within(*line.T, 40)
                clear &= np.abs((np.arange(len(line)) - 9) % 17 - 8.5) < 3
                if not clear.any():
                    continue
                place = np.flatnonzero(clear)[int(clear.sum() * 0.3)]
                way = ways(line)[place]
                with pen.state():
                    pen.translate(*line[place])
                    pen.rotate(readable(atan2(way[1], way[0])))
                    said = f"{much:.0f}"
                    filled(pen, BAND if size < wide and is_between else PAPER)
                    pen.rect(-0.34 * size * len(said) - 3, -0.5 * min(size, wide) if size < wide else -0.55 * size, 0.68 * size * len(said) + 6, min(size, wide) if size < wide else 1.1 * size, 2)
                    words(pen, said, 0, 0.34 * size, size, INK, 700, "center")
            for island, _, (x, y, reach) in islands():
                if reach > 18:
                    words(pen, lettered(island), x, y - 1 * larger, 9 * larger, SHORE, 700, "center", ENGRAVED)
                    words(pen, f"{of[island] * FLOW:.0f}".replace("-", "\u2212"), x, y + 7.5 * larger, 7.5 * larger, SHORE, 400, "center")
            middle, spot = gap.ends.mean(0), np.array([690.0, 742.0])
            stroked(pen, INK, 0.7 * larger)
            pen.line(*(spot + (0, -8 * larger)), *(middle - (8, -4)))
            said = f"{' + '.join(map(str, passing))} = {round((of[other] - of[one]) * FLOW)}"
            filled(pen, PAPER)
            pen.rect(spot[0] - 33 * larger, spot[1] - 9 * larger, 66 * larger, 12.5 * larger, 2 * larger)
            words(pen, said, *spot, 9.5 * larger, INK, 700, "center")

        # What a width is, on the scale of the map.
        at, down = 8.0, pen.height - foot / 2
        for much in (5, 25, 50):
            wide = much / FLOW * scale * pen.width / (WIDTH - 2 * FRAME)
            filled(pen, BAND)
            pen.rect(at, down - wide / 2, 26, wide)
            at += 30 + words(pen, much, at + 30, down + 3.2, 9, INK) + 12
        words(pen, "thousand cubic metres a second", at - 4, down + 3.2, 9, INK)
        shape = Path.rect(pen.width - 218, down - 4, 26, 8)
        stroked(pen, BAND, 1.1, (3, 2), "butt")
        pen.path(shape)
        words(pen, "goes round, and between no two islands", pen.width - 187, down + 3.2, 9, INK)
    names = f"{lettered(one)} and {lettered(other)}"
    return kit.figure(pictured(draw, 360, background=PAPER, overflow="hidden"), label="A map of how much goes by", code="ribbon(level line, difference)",
                      caption=f"The steady stream alone. Each island has its number under its letter, and between two next to each other in number goes one filled band, as wide as their difference. Two go through the strait between {names}, and make up the difference of its islands. "
                              "The broken band, the great eddy, lies past the last island's number: it goes round and never through. A fine line stands at every fifth thousand.")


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
