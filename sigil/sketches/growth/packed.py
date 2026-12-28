"""The rule of cells that press: each grows until it touches another or the wall, and then stops."""

from collections import Counter
from functools import cache
from math import pi, sqrt

import numpy as np

from sigil import Frame, Graphics, Path, Transform, kit, paths, physics, scales, shapes, use_frame
from sigil import text as type_
from sigil.elements import Element, text
from sigil.plot import label as named
from sigil.plot import rules
from sigil.signals import computed, signal

from growth.angle import head, held
from growth.drawing import ASH, CELL, FAINT, GOLDEN, INK, PAPER, RED, SEASON, broken, filled, pictured, stroked

WIDE, HIGH = 325, 236                           # of a wall's field
BIRTHS = 4                                      # how many places are tried for a new circle, a step
RATE = 30                                       # steps a second
SWELLS = 0.42                                   # and how much a circle grows in one
GAP = 0.8                                       # the air between two circles, and between a circle and the wall
LEAST = 1.0                                     # the radius that one is born with


def fitted(path: Path, inset: float = 12) -> Path:
    """An outline in the middle of the field, what overlaps in it made one, so that no line of it lies within the wall."""
    path = paths.union(path)
    left, top, wide, high = path.bounds()
    unit = min((WIDE - 2 * inset) / wide, (HIGH - 2 * inset) / high)
    return path.transformed(Transform.translate(WIDE / 2, HIGH / 2) @ Transform.scale(unit, unit) @ Transform.translate(-left - wide / 2, -top - high / 2))


LEAF = Path.from_svg("M 0 50 C 6 20, 42 2, 78 10 C 104 16, 108 36, 124 38 C 142 40, 150 14, 186 16 C 222 18, 246 44, 330 52 C 248 60, 224 86, 186 86 "
                     "C 150 86, 142 64, 124 64 C 108 64, 104 86, 78 92 C 42 98, 6 80, 0 50 Z")
WALLS = {
    "A rectangle": (shapes.xywh(12, 12, WIDE - 24, HIGH - 24), "shapes.xywh(x, y, width, height)", "Two walls crowd a corner, so it fills last and with the least."),
    "A star": (fitted(shapes.star(5, inner_radius=0.48), 8), "shapes.star(5, inner_radius=0.48)", "Its points pack down to dust."),
    "A leaf with a waist": (fitted(LEAF), "Path.from_svg(…)", "The tip and the waist each hold a row of single circles."),
    "A letter": (fitted(type_.layout("&", font_family="Helvetica Neue", font_size=300, font_weight=700).outline(), 8), 'layout("&").outline()', "Its two holes are walls as well, and its strokes are rooms."),
}


class Packed:
    """One wall and what grew in it."""

    def __init__(self, wall: Path, seed: int):
        self.wall, self.seed = wall, seed
        self.bounds, self.area = wall.bounds(), wall.area()
        self.begin()

    def begin(self) -> None:
        self.chance = np.random.default_rng(self.seed)
        self.centres, self.radii, self.rooms = np.empty((0, 2)), np.empty(0), np.empty(0)
        self.growing = np.empty(0, bool)
        self.born = np.empty(0)
        self.steps = 0

    def step(self) -> None:
        """Try a few places for a new circle, then make every one that is free a little larger."""
        left, top, wide, high = self.bounds
        self.steps += 1
        for x, y in self.chance.uniform((left, top), (left + wide, top + high), (BIRTHS, 2)):
            if not self.wall.contains(x, y):
                continue
            # How far it stands from the wall is the most it may ever be, since its middle never moves.
            room = self.wall.nearest(x, y)[3] - GAP
            if room > LEAST and (np.hypot(*(self.centres - (x, y)).T) > self.radii + LEAST + GAP).all():
                self.centres, self.radii = np.vstack([self.centres, (x, y)]), np.append(self.radii, LEAST)
                self.rooms, self.growing = np.append(self.rooms, room), np.append(self.growing, True)
                self.born = np.append(self.born, self.steps)
        for index in np.flatnonzero(self.growing):
            apart = np.hypot(*(self.centres - self.centres[index]).T) - self.radii
            apart[index] = np.inf
            most = min(self.rooms[index], apart.min() - GAP)
            self.radii[index] = max(self.radii[index], min(self.radii[index] + SWELLS, most))
            self.growing[index] = self.radii[index] < most

    def share(self) -> float:
        return float(pi * (self.radii ** 2).sum() / self.area)

    def draw(self, pen: Graphics) -> None:
        """The first are darkest, and what still grows is red."""
        stroked(pen, INK, 1)
        pen.path(self.wall)
        if len(self.radii):
            shade = np.clip(0.12 + 0.62 * (self.born / max(self.steps, 1)) ** 0.7, 0, 1)
            colors = np.stack([shade, shade * 0.985, shade * 0.94], axis=1)
            colors[self.growing] = (0.894, 0, 0.169)
            pen.no_stroke()
            pen.instances(shapes.circle(), self.centres, scale=self.radii, fill=colors)


@cache
def settled(name: str, steps: int = 900, seed: int = 9) -> Packed:
    """A wall that was left alone for a while."""
    packed = Packed(WALLS[name][0], seed)
    for _ in range(steps):
        packed.step()
    return packed


def cell(at: np.ndarray, weight: float, others: np.ndarray, weights: np.ndarray, start: list) -> tuple[list, int]:
    """All that is nearer to one place than to any other, each less its weight, and how many sides others gave it."""
    corners, owners = start, [-1] * len(start)
    for index in np.argsort(np.hypot(*(others - at).T)):
        way = others[index] - at
        limit = (way @ way + weight - weights[index]) / 2
        far = [(corner - at) @ way - limit for corner in corners]
        if max(far) <= 0:
            continue
        kept, kept_owners = [], []
        for here in range(len(corners)):
            there = (here + 1) % len(corners)
            if far[here] <= 0:
                kept.append(corners[here])
                kept_owners.append(owners[here])
            if (far[here] <= 0) != (far[there] <= 0):
                kept.append(corners[here] + (corners[there] - corners[here]) * far[here] / (far[here] - far[there]))
                # The side that starts where the edge is left is the new one; the one that comes back is what it was.
                kept_owners.append(index if far[here] <= 0 else owners[here])
        corners, owners = kept, kept_owners
        if not corners:
            break
    return corners, len({owner for owner in owners if owner >= 0})


def cells(at: np.ndarray, radii: np.ndarray, reach: float, near: float) -> list[tuple[list, int, bool]]:
    """The cell of every place: its corners, how many others it meets, and whether it is shut in by them all round."""
    one, other = physics.neighbors(at, near)
    order = np.argsort(one, kind="stable")
    one, other = one[order], other[order]
    begins = np.searchsorted(one, np.arange(len(at) + 1))
    found = []
    for index, place in enumerate(at):
        around = other[begins[index]:begins[index + 1]]
        square = [place + reach * np.array(corner) for corner in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        corners, sides = cell(place, radii[index] ** 2, at[around], radii[around] ** 2, square)
        shut = bool(corners) and max(np.abs(np.array(corners) - place).max(axis=1)) < reach * 0.999
        found.append((corners, sides, shut))
    return found


SIDES = {5: INK, 6: "#d3cdbe", 7: RED}


def painted(pen: Graphics, outlines: list[Path], sides: list[int]) -> None:
    for outline, count in zip(outlines, sides):
        pen.fill(SIDES.get(count, "#8f897b"))
        pen.stroke(PAPER)
        pen.stroke_width(0.8)
        pen.path(outline)


def flattened() -> Element:
    """The leaf's circles, gone on growing until nothing is between them."""
    packed = settled("A leaf with a waist")
    found = cells(packed.centres, packed.radii, 90, 90)
    outlines, sides, shut = [], [], []
    for corners, count, closed in found:
        if len(corners) > 2:
            outlines.append(paths.intersect(Path.polygon(corners), packed.wall))
            sides.append(count)
            shut.append(closed)
    mean = np.mean(sides)

    def draw(pen: Graphics) -> None:
        painted(pen, outlines, sides)
        stroked(pen, INK, 1.2)
        pen.path(packed.wall)
    return kit.figure(pictured(draw, HIGH), label="And then they flatten", code="paths.intersect(cell, wall)",
                      caption=f"The leaf's circles have gone on growing after they touched, each up to where the next pushes as hard. Five sides are black, six pale, seven red, any other grey. On the mean each meets {mean:.1f} others.")


def of_seeds(count: int = 700) -> Element:
    """The same of a seed head, whose places come of an angle."""
    seeds = head(count, GOLDEN)
    found = cells(seeds, np.zeros(count), 6, 6)
    unit = (HIGH - 18) / 2 / sqrt(count)
    kept = [(Path.polygon([(WIDE / 2 + unit * x, HIGH / 2 + unit * y) for x, y in corners]), sides) for corners, sides, shut in found if shut]
    kept = [each for each, place in zip(kept, [seed for seed, (_, _, shut) in zip(seeds, found) if shut]) if np.hypot(*place) < sqrt(count) - 3]
    tally = Counter(sides for _, sides in kept)
    return kit.figure(pictured(lambda pen: painted(pen, *zip(*kept)), HIGH), label="A seed head, given all its room", code=f"{tally[5]} of 5 sides, {tally[6]} of 6, {tally[7]} of 7",
                      caption="Six sides nearly everywhere. Fives and sevens stand in rings, and at each ring one pair of spirals, such as 34 and 55, gives way to the next.")


def dropped(radius: float = 6.2) -> Element:
    """Equal discs that come down by chance and never move, until there is room for none."""
    chance = np.random.default_rng(3)
    left, top, wide, high = 12, 12, WIDE - 24, HIGH - 24
    at = np.empty((0, 2))
    # Their middles may be anywhere in the field, so the share is counted as if it had no edge.
    for x, y in chance.uniform((left, top), (left + wide, top + high), (30000, 2)):
        if not len(at) or (np.hypot(*(at - (x, y)).T) > 2 * radius).all():
            at = np.vstack([at, (x, y)])
    inside = (at > (left + 3 * radius, top + 3 * radius)).all(axis=1) & (at < (left + wide - 3 * radius, top + high - 3 * radius)).all(axis=1)
    share = inside.sum() * pi * radius ** 2 / ((wide - 6 * radius) * (high - 6 * radius))

    def draw(pen: Graphics) -> None:
        filled(pen, INK)
        with pen.layer(clip=shapes.xywh(left, top, wide, high)):
            pen.instances(shapes.circle(), at, scale=radius)
        stroked(pen, INK, 1)
        pen.rect(left, top, wide, high)
    return broken(pictured(draw, HIGH), label="They do not grow", code=f"{share:.2f} held",
                  caption="All of one size from the first. They come down by chance until there is room for no other, and nearly half stays bare.")


def nobody_stops() -> Element:
    packed = settled("A rectangle", 420, 1)
    ages = (packed.steps - packed.born) * SWELLS * 0.2
    early = np.argsort(packed.born)[:150]

    def draw(pen: Graphics) -> None:
        with pen.layer(clip=shapes.xywh(0, 0, WIDE, HIGH)):
            pen.fill(CELL)
            pen.stroke(INK)
            pen.stroke_width(1)
            for index in early:
                pen.circle(*packed.centres[index], ages[index])
        stroked(pen, RED, 1.2)
        pen.path(packed.wall)
    return broken(pictured(draw, HIGH), label="Nobody stops", code="circle.growing = True", caption="The same births in the same places. The last lies over the first, and the wall is nothing to them.")


def section() -> list[Element]:
    walls = {name: Packed(wall, seed) for seed, (name, (wall, _, _)) in enumerate(WALLS.items(), 1)}
    shares = {name: [(0.0, 0.0)] for name in walls}
    history, tick, sizes, season = signal(shares, equals=lambda one, other: False), signal(0), signal([(1, 1), (2, 1)]), [0]

    @use_frame(time_step=1 / RATE)
    def grow(frame: Frame) -> None:
        if int(frame.time // SEASON) != season[0]:
            season[0] = int(frame.time // SEASON)
            for name, packed in walls.items():
                packed.begin()
                shares[name][:] = [(0.0, 0.0)]
        for name, packed in walls.items():
            packed.step()
            if packed.steps % 5 == 0:
                shares[name].append((packed.steps / RATE, packed.share()))
        if packed.steps % 15 == 0:
            history.set({name: list(line) for name, line in shares.items()})
            radii = np.sort(walls["A rectangle"].radii)[::-1]
            if len(radii) > 12:
                sizes.set([(float(np.quantile(radii, share)), float((radii >= np.quantile(radii, share)).sum())) for share in np.linspace(0, 1, 24)])
        tick.set(tick.peek() + 1)

    def shown(packed: Packed):
        def draw(pen: Graphics) -> None:
            tick()
            packed.draw(pen)
        return draw

    def corner(pen: Graphics) -> None:
        tick()
        with pen.layer(clip=shapes.xywh(0, 0, pen.width, pen.height)):
            pen.scale(4)
            pen.translate(-7, -7)
            walls["A rectangle"].draw(pen)
    marks = ((0.547, "equal discs by chance"), (float(held([GOLDEN], 1000)[0]), "a seed head"), (pi / sqrt(12), "hexagons"))
    return [
        kit.comparison(*(kit.figure(pictured(shown(walls[name]), HIGH), text(computed(lambda name=name: f"{(tick(), walls[name].share())[1]:.0%} filled, by {len(walls[name].radii)}"), classes="label"),
                                    label=name, code=code, caption=said) for name, (_, code, said) in WALLS.items())),
        kit.columns(
            kit.figure(kit.chart(history, rules(y=[share for share, _ in marks], stroke=FAINT, stroke_dasharray=(3, 3)),
                                 *(named(f"{name}, {share:.3f}", at, share, text_align=side, offset=(0, -6), color=ASH, font_size=10) for (share, name), at, side in zip(marks, (0.15, 19.9, 0.15), ("left", "right", "left"))),
                                 marked="A letter", names_at={"A letter": 11, "A rectangle": 11}, x=(0, 20), y=(0, 1), y_ticks=(0, 0.25, 0.5, 0.75, 1), x_ticks={0: "0", 5: "5 s", 10: "10 s", 15: "15 s", 20: "20 s"}, height=HIGH - 4),
                       label="How much is filled", caption="Fast, and then hardly at all: each new one finds a smaller place. The star and the leaf come between. Dashed, what equal discs come to by chance, in a seed head and in a honeycomb."),
            kit.figure(kit.chart(sizes, marked=True, x=scales.log((1, 30)), y=scales.log((1, 600)), x_ticks={1: "1", 3: "3", 10: "10", 30: "30"}, y_ticks=(1, 10, 100), height=HIGH - 4),
                       label="How many are how large", caption="In the rectangle: how many have at least such a radius, both by tens. Few are large and most are small, since a place that is left is always a smaller one."),
            kit.figure(pictured(corner, HIGH), label="A corner, four times as large", caption="The rectangle's. Between any two that touch there is room for a third."), spans=(6, 3, 3)),
        kit.comparison(flattened(), of_seeds(), nobody_stops(), dropped()),
    ]
