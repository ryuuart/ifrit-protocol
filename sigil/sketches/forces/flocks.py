"""A flock is three weights: what each of them does by itself and with the others, what one bird sees, and a rule of one's own."""

from math import inf

import numpy as np

from sigil import Frame, Graphics, kit, physics, plot, use_frame
from sigil.elements import Element, box, row, text
from sigil.physics import Array, Force, Points
from sigil.signals import signal

from . import pen as pens
from .pen import ASH, CELL, FAINT, INK, RED, arrow, filled, stroked, well, words

PAGE = np.array([320.0, 240.0])                 # the page the birds of the crossing fly over, out at one side and in at the other
BIRDS, SECONDS, REACH, NEAR, FLIGHTS = 110, 8.0, 45.0, 22.0, 8
ALIGNMENTS = (0, 0.3, 1)
BESIDE = ((0.5, 0.3), (0.5, 8), (4, 0.3), (4, 8))       # separation and cohesion


def goes_round(force: Force, page: Array, reach: float, away: Array) -> Force:
    """A force between points of a page that goes round: it is given those that are near a side a second time, past the other side.

    The points themselves are brought back by a remainder, which no force and no neighbors() knows of: two birds on either
    side of the seam are a page apart to them. ``away`` is how far off each bird's own page lies when the force is asked.
    """
    def push(places: Array, speeds: Array) -> Array:
        said, moves = [places + away], [speeds]
        for across in (-1, 0, 1):
            for down in (-1, 0, 1):
                beside = places + (across, down) * page
                near = ((beside > -reach) & (beside < page + reach)).all(axis=1)
                if (across or down) and near.any():
                    said.append((beside + away)[near])
                    moves.append(speeds[near])
        return np.asarray(force(np.concatenate(said), np.concatenate(moves)))[:len(places)]
    return push


def alike(speeds: Array) -> Array:
    """The mean of the ways the birds head: as long as 1 where all head one way, and as nothing where they head every way."""
    return unit(speeds).mean(axis=0)


def nearest(places: Array) -> float:
    """How far off the nearest other is, for the bird in the middle of them by that."""
    apart = places[:, None] - places[None]
    apart -= PAGE * np.round(apart / PAGE)
    far = np.hypot(apart[..., 0], apart[..., 1])
    np.fill_diagonal(far, inf)
    return float(np.median(far.min(axis=1)))


def flown(separation: float, alignment: float, cohesion: float, seeds: tuple[int, ...] = (0,)) -> tuple[Points, Array, float]:
    """Birds from the places a seed gives them after eight seconds, how alike they head and how near they are over the last two.

    Several seeds are as many flights in one body, each over a page of its own that lies far from the others, so that
    no bird knows of another flight.
    """
    birds, flights, away = Points(time_step=1 / 60), len(seeds), np.repeat(np.arange(len(seeds)), BIRDS)[:, None] * (9 * PAGE[0], 0)
    for seed in seeds:
        birds.emit(physics.Emitter(position=((0, PAGE[0]), (0, PAGE[1])), speed=100, lifetime=inf, seed=seed), BIRDS)
    steering = goes_round(physics.flock(separation=separation, alignment=alignment, cohesion=cohesion, radius=REACH, separation_radius=NEAR, max_speed=100), PAGE, REACH, away)
    alikes, nears = [], []
    for step in range(round(SECONDS * 60)):
        birds.step(1 / 60, steering)
        birds.positions %= PAGE
        if step >= (SECONDS - 2) * 60 and step % 12 == 0:
            alikes.append(np.hypot(*unit(birds.velocities).reshape(flights, BIRDS, 2).mean(axis=1).T))
            nears.append(nearest(birds.positions[:BIRDS]))
    return birds, np.mean(alikes, axis=0), float(np.mean(nears))


def crossing() -> Element:
    wide, scale = 200, 200 / PAGE[0]
    cells = [box()]
    for separation, cohesion in BESIDE:
        cells.append(text(f"separation={separation:g}, cohesion={cohesion:g}", font_family=kit.MONO, font_size=10.5, letter_spacing=-0.35, white_space="nowrap"))
    for alignment in ALIGNMENTS:
        cells.append(text(f"alignment={alignment:g}", font_family=kit.MONO, font_size=10.5, font_weight=700, letter_spacing=-0.35, color=RED, padding_top=2))
        for separation, cohesion in BESIDE:
            birds, (one_way,), near = flown(separation, alignment, cohesion)

            def paint(pen: Graphics, birds=birds) -> None:
                pen.scale(scale, scale)
                pens.birds(pen, birds.positions, birds.velocities, INK, 1.5)

            def heads(pen: Graphics, birds=birds) -> None:
                stroked(pen, FAINT, 1)
                pen.circle(13, 13, 12)
                filled(pen, INK)
                pen.circle(13, 13, 1.6)
                arrow(pen, (13, 13), alike(birds.velocities) * 12, INK, 2, 6)

            cells.append(box(well(paint, "auto", PAGE[1] * scale), row(
                well(heads, 26, 26, background="transparent"), text(f"{one_way:.2f}", font_size=17, font_weight=700, color=RED if one_way > 0.9 else INK),
                text("alike", classes="caption", flex_grow=1), text(f"{near:.1f}", font_size=17, font_weight=500), text("to the nearest", classes="caption"),
                align_items="center", gap=5), gap=5))
    return box(*cells, display="grid", grid_template_columns=f"84px repeat({len(BESIDE)}, minmax(0px, 1fr))", gap=(12, 12), font_variant_numeric="tabular-nums")


def turning_point() -> Element:
    """How alike the birds head, over the weight of heading alike: every flight, and the mean of them."""
    weights = (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1)
    found = [(weight, flown(1.5, weight, 1, tuple(range(FLIGHTS)))[1]) for weight in weights]
    widest = max(found, key=lambda each: np.ptp(each[1]))
    return kit.figure(
        kit.chart([(weight, float(each.mean())) for weight, each in found], plot.dots([(weight, float(one)) for weight, each in found for one in each], radius=2.2, fill=INK),
                  x=(0, 1), y=(0, 1), marked=True, height=206, x_ticks=(0, 0.2, 0.4, 0.6, 0.8, 1), y_ticks=(0, 0.5, 1)),
        label="Where a flock begins", code="alignment, from 0 to 1",
        caption=f"How alike they head: {FLIGHTS} flights from {FLIGHTS} starts for each weight, and their mean in red. Up to 0.2 none of them flies as one and from 0.8 all do. Between, it goes by the start: "
                f"at {widest[0]:g} one flight comes to {widest[1].min():.2f} and another to {widest[1].max():.2f}.")


# One bird.

def three_ways(places: Array, speeds: Array) -> tuple[Array, Array, Array]:
    """Off those that are too near, along with those in reach, and towards the middle of them: three means, none longer than 1."""
    bird, other = physics.neighbors(places, LOOKS)
    offset, heading = places[other] - places[bird], unit(speeds)
    far = np.hypot(*offset.T)

    def mean(rows: Array, of: Array) -> Array:
        count = np.bincount(bird[of], minlength=len(places))
        total = [np.bincount(bird[of], side, len(places)) for side in rows[of].T]
        return np.column_stack(total) / np.maximum(count, 1)[:, None]

    off = mean(-unit(offset) * (1 - far / KEEPS_OFF)[:, None], of=far < KEEPS_OFF)
    along = mean(heading[other] - heading[bird], of=far < LOOKS) / 2
    return off, along, mean(offset / LOOKS, of=far < LOOKS)


def unit(rows: Array) -> Array:
    """Every row at a length of 1."""
    return rows / np.maximum(np.hypot(*rows.T), 1e-6)[:, None]


LOOKS, KEEPS_OFF = 44.0, 20.0
WEIGHTS = np.array([5.0, 1.6, 0.6])
CRUISE, SLOWS = 90.0, 1.2


def own(places: Array, speeds: Array) -> Array:
    """The three as one push, and another along the way each bird heads, which a drag holds to one speed."""
    ways = np.tensordot(WEIGHTS, three_ways(places, speeds), 1)
    return 260 * ways + CRUISE * unit(speeds)


def flock_of_own() -> Points:
    birds = Points(time_step=1 / 60)
    birds.emit(physics.Emitter(position=((-110, 110), (-75, 75)), speed=70, angle=(-0.9, 0.9), lifetime=inf, seed=2), 90)
    birds.step(3.0, own, physics.drag(SLOWS))
    return birds


def dart(pen: Graphics, x: float, y: float, way: float, color: str, size: float = 1.0) -> None:
    """One bird, by a pen that goes to its place and turns the way it heads."""
    filled(pen, color)
    with pen.state():
        pen.translate(x, y)
        pen.rotate(way)
        pen.scale(size, size)
        pen.triangle(8, 0, -5.5, -4, -5.5, 4)


def enlarged(birds: Points) -> Element:
    places, speeds = birds.positions, birds.velocities
    ways = three_ways(places, speeds)
    lengths = np.array([weight * np.hypot(*way.T) for weight, way in zip(WEIGHTS, ways)])
    total = np.hypot(*np.tensordot(WEIGHTS, ways, 1).T)
    bird, other = physics.neighbors(places, LOOKS)
    count = np.bincount(bird, minlength=len(places))
    # One whose three are all to be seen and come to something, among those with enough about them.
    chosen = int(np.argmax(np.where((count > 7) & (count < 18), lengths.min(axis=0) * total, -1)))
    wide, high, scale = 670, 372, 4.0
    middle = np.array([wide * 0.42, high * 0.52])
    at = (places - places[chosen]) * scale + middle
    turned = np.arctan2(speeds[:, 1], speeds[:, 0])
    seen = set(other[bird == chosen].tolist())
    near = {each for each in seen if np.hypot(*(places[each] - places[chosen])) < KEEPS_OFF}

    def paint(pen: Graphics) -> None:
        for radius in (LOOKS, KEEPS_OFF):
            stroked(pen, "#a49e8d", 1.2, (4, 4))
            pen.circle(*middle, radius * scale)
        for each in range(len(places)):
            if each != chosen:
                dart(pen, *at[each], turned[each], INK if each in near else "#6f6a5e" if each in seen else "#c1bbaa", 1.7)
        said_at = []
        start, long = middle.copy(), 150 / lengths[:, chosen].max()
        for weight, way, said in zip(WEIGHTS, ways, ("off the near", "along with them", "towards the middle")):
            step = weight * way[chosen] * long
            arrow(pen, start, step, INK, 2.6, 11)
            side = np.array([-step[1], step[0]]) / max(np.hypot(*step), 1e-6)
            word = start + step / 2 + side * 10
            said_at.append((said, word, "left" if side[0] > 0 else "right"))
            start = start + step
        arrow(pen, middle, start - middle, RED, 4, 15)
        for said, (x, y), align in said_at:
            words(pen, said, x, y + 4, 12, INK, 700, align)
        flight = CRUISE / 260 * unit(speeds)[chosen] * long
        arrow(pen, middle, flight, "#a49e8d", 4, 15)
        words(pen, "its own flight", middle[0] + flight[0] + 8, middle[1] + flight[1] + 5, 12, ASH, 700, ground=CELL)
        dart(pen, *middle, turned[chosen], RED, 2.3)
        for radius, said in ((LOOKS, "within reach"), (KEEPS_OFF, "too near")):
            words(pen, f"{said}, {radius:g}", middle[0], middle[1] - radius * scale + (16 if radius == LOOKS else -7), 11.5, INK, 500, "center", ground=CELL)

    return kit.figure(well(paint, "auto", high), label="One bird, and what it goes by",
                      caption=f"It has {len(seen)} others within reach, of which {len(near)} are too near. The three black arrows are laid end to end, and the red one is their sum: what the others make it do. The pale one is what it does by itself, against a drag.")


# Whom a bird heeds.

def seven(places: Array, count: int = 7) -> Array:
    """The nearest others of every bird, however far they are: it is measured between every two of them."""
    apart = places[:, None] - places[None]
    far = np.hypot(apart[..., 0], apart[..., 1])
    np.fill_diagonal(far, inf)
    return np.argpartition(far, count, axis=1)[:, :count]


def heeded(birds: Points) -> Element:
    places, speeds = birds.positions, birds.velocities
    bird, other = physics.neighbors(places, LOOKS)
    count = np.bincount(bird, minlength=len(places))
    middle, edge = int(np.argmax(count)), int(np.argmin(np.where(count > 0, count, 999)))
    by_number = seven(places)
    low, high = places.min(axis=0) - 8, places.max(axis=0) + 8

    def shown(whom: dict[int, np.ndarray], ring: bool):
        def paint(pen: Graphics) -> None:
            scale = min(pen.width / (high - low)[0], pen.height / (high - low)[1])
            at = (places - (low + high) / 2) * scale + (pen.width / 2, pen.height / 2)
            pens.birds(pen, at, speeds, "#a39d8c", 1.3)
            for each, others in whom.items():
                if ring:
                    stroked(pen, FAINT, 1.2, (3, 3))
                    pen.circle(*at[each], LOOKS * scale)
                stroked(pen, INK, 1.1)
                pen.lines(np.stack([np.repeat(at[each][None], len(others), axis=0), at[others]], axis=1))
                pens.birds(pen, at[others], speeds[others], INK, 1.3)
                pens.birds(pen, at[[each]], speeds[[each]], RED, 2.2)
                # The number stands clear of the lines: past the farthest of them, and on the side where there is room.
                reach = np.hypot(*(at[others] - at[each]).T).max() + 12
                words(pen, f"{len(others)}", at[each][0] + 0.72 * reach, at[each][1] + (0.72 if at[each][1] < 90 else -0.72) * reach + 5, 15, RED, 700)
        return paint

    within = {each: other[bird == each] for each in (middle, edge)}
    return kit.figure(
        kit.comparison(
            kit.figure(well(shown(within, True), "auto", 336), code="neighbors(places, 44)", caption=f"All that are within a distance. In the middle that is {len(within[middle])} and at the edge {len(within[edge])}."),
            kit.figure(well(shown({each: by_number[each] for each in (middle, edge)}, False), "auto", 336), code="seven(places)",
                       caption="The nearest seven, wherever they are, as starlings are found to do. There is no word for this, so it is measured between every two.")),
        label="Whom a bird heeds")


def alone() -> Element:
    """What a bird does that has nobody near it."""
    curves = {}
    for name, forces in (("flock()", (physics.flock(max_speed=120),)), ("a cruise and a drag", (lambda places, speeds: CRUISE * unit(speeds), physics.drag(SLOWS)))):
        bird, found = Points([(0, 0)], (1, 0), time_step=1 / 60), []
        for step in range(181):
            if step % 6 == 0:
                found.append((step / 60, float(np.hypot(*bird.velocities[0]))))
            bird.step(1 / 60, *forces)
        curves[name] = found
    return kit.figure(kit.chart(curves, marked="flock()", height=150, x=(0, 3), y=(0, 125), x_ticks={0: "0", 1: "1", 2: "2", 3: "3 s"}, y_ticks=(0, 60, 120), names_at={"flock()": 1.7, "a cruise and a drag": 1.9}), label="With nobody near it",
                      caption="A bird that is all but still, in units a second. flock() is the three steerings and flight too: it brings a lone bird to max_speed, so a flock cannot sit. In a rule of one's own the flight is a second line.")


def followed(birds: Points) -> Element:
    """The flock of a rule of one's own as it goes on, seen from beside it: the middle of it is the middle of the picture."""
    flock, drawn = Points(birds.positions, birds.velocities, time_step=1 / 60), signal(0)

    @use_frame
    def go(frame: Frame) -> None:
        flock.step(frame.delta, own, physics.drag(SLOWS))
        drawn.set(drawn.peek() + 1)

    def paint(pen: Graphics) -> None:
        drawn()
        middle = flock.positions.mean(axis=0)
        # Marks on the ground, so that it is seen to go.
        first = np.floor((middle - (pen.width / 2, 96)) / 48).astype(int)
        filled(pen, FAINT)
        for row in range(6):
            for column in range(int(pen.width / 48) + 2):
                x, y = (first + (column, row)) * 48 - middle + (pen.width / 2, 96)
                pen.rect(x - 0.7, y - 0.7, 1.4, 1.4)
        pens.birds(pen, flock.positions - middle + (pen.width / 2, 96), flock.velocities, INK, 1.25)

    return well(paint, "auto", 210)


def flocks() -> list[Element]:
    birds = flock_of_own()
    return [
        kit.columns(crossing(), box(turning_point(), alone(), gap=20), spans=(9, 3)),
        kit.columns(enlarged(birds), heeded(birds), spans=(6, 6)),
        kit.columns(kit.figure(kit.listing(kit.source(three_ways), marked=("neighbors", "off", "along", "mean"), font_size=11.5), label="A rule of one's own", caption="The three black arrows, for every bird at once. neighbors() answers each pair both ways round, and bincount adds up over a bird's own."),
                    kit.figure(kit.listing(kit.source(own), "", "birds.step(delta, own, drag(1.2))", marked=("three_ways", "own", "CRUISE"), font_size=11.5), followed(birds),
                               caption="Three means and none longer than 1, so that the weights say a balance. In flock() alignment is always as long as 1, cohesion a share of the reach, and separation a sum that grows with how many are near."), spans=(6, 6)),
    ]
