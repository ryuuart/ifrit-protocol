"""Flower Moon. A garden in the space between two circles.

The pinpricks in the crescent each claim the ground nearer to them than
to any other. A few have a head start and will bear the largest flowers.
The corners of these plots are seeds in turn. Move each towards the centre
of its own plot to ease apart close turns, keeping the rim fixed.

A vine follows the gentlest turn available at each fork. Its tips seek out
room for flowers, its flanks put out leaves. Each petal feels its way to the
edge of its plot, allowing for the bend of a vine into it. The drawing in
gold that shows the division of the ground fades as the garden fills in.

EDIT THESE FIRST
  SEED gives another planting. SITES sets the number of seeds.
  ROSES is how many of those get extra room. Change the two circles in
  crescent() to give them another moon.
  PETALS and LEAVES hold the colours from root to tip.
"""

from cmath import phase, rect
from collections import defaultdict
from math import pi, sin, sqrt, tau
from random import Random
from typing import NamedTuple

from sigil import Gradient, Graphics, Path, Transform, motion, paths, shapes, sketch

SIZE = 1200
SEED, SITES, ROSES = 18, 120, 13
PERIOD = 14
GOLD, LIGHT, NIGHT = "#e8b865", "#fff1b4", "#071526"
PETALS = [
    ("#9a203b", "#f45244", "#ffac72"),
    ("#ad5335", "#ffa934", "#ffeb97"),
    ("#bc5943", "#ffbf95", "#fff5d8"),
    ("#8c193e", "#e74059", "#ff9581"),
]
LEAVES = [
    ("#0d514e", "#44b6a0", "#b9ebc6"),
    ("#104360", "#359aaa", "#98dcdf"),
    ("#305046", "#a8bb69", "#ffe99c"),
    ("#103956", "#557eb9", "#b4daff"),
]


def crescent():
    return paths.subtract(Path.circle(600, 600, 480), Path.circle(828, 467, 378))


def xy(point):
    return point.real, point.imag


def dot(a, b):
    return (a.conjugate() * b).real


def edges(polygon):
    return zip(polygon, polygon[1:] + polygon[:1])


def centroid(polygon):
    """Centre of area, so a run of short sides along the rim weighs no more than one long side."""
    moment, area = 0j, 0
    for a, b in edges(polygon):
        twice = (a.conjugate() * b).imag
        area += twice
        moment += (a + b) * twice
    return moment / (3 * area)


def cut(polygon, normal, limit):
    """Keep the points whose projection on normal is at most limit.

    The bisector is an infinite line. Only the cut against the moon
    needs the intersection of two closed paths.
    """
    kept = []
    a = polygon[-1]
    before = dot(a, normal) - limit
    for b in polygon:
        after = dot(b, normal) - limit
        if (before > 0) != (after > 0):
            kept.append(a + (b - a) * (before / (before - after)))
        if after <= 0:
            kept.append(b)
        before, a = after, b
    return kept


def voronoi(site, weights):
    """A weight discounts squared distance. Each neighbour cuts the plot along their equal score line."""
    polygon = [0j, SIZE, SIZE + SIZE * 1j, SIZE * 1j]
    allowance = sqrt(max(weights.values()))
    for other in sorted(weights, key=lambda point: abs(point - site)):
        if other == site:
            continue
        normal = other - site
        # Only the first few neighbours can cut a bounded plot, even at the largest discount.
        if not polygon or abs(normal) > 2 * max(abs(point - site) for point in polygon) + allowance:
            break
        limit = (dot(other + site, normal) + weights[site] - weights[other]) / 2
        polygon = cut(polygon, normal, limit)
    return polygon


def planting(wall, chance):
    """Take the best separated of a handful of darts at a time. Allow the roses an extra radius."""
    left, top, width, height = wall.bounds()
    pitch = sqrt(wall.area() / SITES)
    weights = {}

    def dart():
        while True:
            point = complex(chance.uniform(left, left + width), chance.uniform(top, top + height))
            if wall.contains(*xy(point)):
                return point

    def room(point):
        gap = 2 * wall.nearest(*xy(point))[3]
        return min(gap, min((abs(point - other) - sqrt(weight) for other, weight in weights.items()), default=SIZE))

    for index in range(SITES):
        site = max((dart() for _ in range(36)), key=room)
        weights[site] = (.93 * pitch) ** 2 if index < ROSES else 0

    plots = {}
    for site in weights:
        polygon = voronoi(site, weights)
        if not polygon:
            continue
        cell = paths.intersect(wall, Path.polygon(map(xy, polygon)))
        piece = max(cell.subpaths(), key=lambda part: part.area(), default=None)
        if piece is None:
            continue
        # Independent cuts of a shared edge can differ in their last few decimal places.
        corners = (complex(round(x, 4), round(y, 4)) for x, y in piece.points())
        plots[site] = list(dict.fromkeys(corners))
    return plots


def neighbours(plots):
    """Only a side with ground on both sides can carry a vine."""
    sides = {(a, b) for plot in plots for a, b in edges(plot)}
    graph = defaultdict(list)
    for plot in plots:
        for a, b in edges(plot):
            if (b, a) in sides:
                graph[a].append(b)
    return graph


def relax(plots, wall):
    """Lloyd steps on a second diagram whose sites are the corners. Pin those along the rim."""
    for _ in range(2):
        graph = neighbours(plots)
        weights = dict.fromkeys(graph, 0)
        moved = {}
        for corner, adjacent in graph.items():
            if len(adjacent) == 3:
                target = centroid(voronoi(corner, weights))
                step = corner + .55 * (target - corner)
                if wall.contains(*xy(step)):
                    moved[corner] = step
        plots = [[moved.get(point, point) for point in plot] for plot in plots]
    return plots


def vines(plots):
    """Walk depth first. Resume at the last fork with an unused exit, or start another stem."""
    graph = neighbours(plots)
    # Leave off the short spurs that would run into the rim.
    graph = {a: [b for b in others if len(graph[b]) > 1] for a, others in graph.items() if len(others) > 1}
    seen = set()
    for root in sorted(graph, key=lambda point: -point.imag):
        if root in seen:
            continue
        seen.add(root)
        forks = [root]
        while forks:
            branch = [forks.pop()]
            while True:
                here = branch[-1]
                exits = [point for point in graph[here] if point not in seen]
                if not exits:
                    break
                if len(branch) == 1:
                    following = min(exits, key=lambda point: point.imag)
                else:
                    heading = here - branch[-2]
                    following = min(exits, key=lambda point: abs(phase((point - here) / heading)))
                    if abs(phase((following - here) / heading)) > .63 * pi:
                        break
                if len(exits) > 1:
                    forks.append(here)
                seen.add(following)
                branch.append(following)
            if len(branch) > 1:
                yield branch


class Segment(NamedTuple):
    curve: Path
    root: complex
    distance: float


def stems(plots):
    """Keep each side's own piece of the spline, both to plant on it and to measure its bow."""
    branches, segments, reached, tips = [], {}, {}, {}
    for branch in vines(plots):
        curve = shapes.curve(map(xy, branch))
        start = reached.get(branch[0], 0)
        branches.append((curve, start, curve.length()))
        tips.pop(branch[0], None)
        tips[branch[-1]] = branch[-1] - branch[-2]
        for a, b, (kind, values) in zip(branch, branch[1:], curve.segments()[1:]):
            part = Path()
            part.move_to(*xy(a))
            if kind == "C":
                part.bezier_curve_to(*values)
            else:
                part.line_to(*values)
            length = part.length()
            # Stagger the two stalks when both sides put out a leaf.
            for side, share in (((a, b), .39), ((b, a), .61)):
                x, y, _ = part.point_at_length(length * share)
                segments[side] = Segment(part, complex(x, y), start + length * share)
            start += length
            reached[b] = start
    return branches, segments, reached, tips


def inside(plot, segments):
    """Set each side in past its vine. The half planes leave a convex bed even along the hollow of the moon."""
    bed = [0j, SIZE, SIZE + SIZE * 1j, SIZE * 1j]
    for a, b in edges(plot):
        outward = (b - a) / (1j * abs(b - a))
        segment = segments.get((a, b))
        limit = dot(a, outward) - 2
        if segment:
            limit = min(dot(complex(x, y), outward) for x, y in segment.curve.points()) - 3.4
        bed = cut(bed, outward, limit)
        if not bed:
            break
    return bed


def reach(bed, start, direction):
    """Where a ray from inside the bed first meets a side."""
    far = SIZE * 2
    for a, b in edges(bed):
        normal = (b - a) / 1j
        speed = dot(normal, direction)
        if speed > 0:
            far = min(far, dot(normal, a - start) / speed)
    return start + direction * far


def blooms(plots, beds, tips):
    """Each tip gets first choice of a large plot straight ahead. A rose can also grow off a flank."""
    flowers = {}
    for point, heading in tips.items():
        def score(index):
            bed = beds[index]
            onward = centroid(bed) - point
            area = Path.polygon(map(xy, bed)).area()
            return area * (1 + .7 * dot(heading, onward) / (abs(heading) * abs(onward)))

        vacant = [index for index, plot in enumerate(plots) if point in plot and index not in flowers and beds[index]]
        if vacant:
            flowers[max(vacant, key=score)] = point
    return flowers


def leaf(pen, bed, root, chance):
    """A blade across the plot's long dimension, folded about a curved rib."""
    centre = centroid(bed)
    base = centre + .91 * (reach(bed, centre, root - centre) - centre)
    tip = max(bed, key=lambda corner: abs(corner - base))
    tip = .95 * tip + .05 * centre
    length = abs(tip - base)
    across = 1j * (tip - base) / length
    middle = (base + tip) / 2
    bend = dot(centre - middle, across) + chance.uniform(-.12, .12) * length
    side = across if bend > 0 else -across
    knee = middle + min(abs(bend), .8 * abs(reach(bed, middle, side) - middle)) * side
    shadow, green, gleam = chance.choices(LEAVES, [5, 4, 3, 1])[0]
    outline = Path()

    def rib(t):
        return (1 - t) ** 2 * base + 2 * t * (1 - t) * knee + t ** 2 * tip

    for side in (-1, 1):
        first, second = (reach(bed, base + t * (tip - base), side * across) for t in (.32, .66))
        blade = Path()
        blade.move_to(*xy(base))
        blade.bezier_curve_to(*xy(first), *xy(second), *xy(tip))
        blade.quadratic_curve_to(*xy(knee), *xy(base))
        blade.close()
        outline.extend(blade)
        pen.fill(Gradient.linear(*xy(base), *xy(tip), [(shadow, 0), (green, .65), (gleam, 1)]))
        pen.stroke(green)
        pen.stroke_width(.75)
        pen.path(blade)
        pen.no_stroke()
        if side == 1:
            pen.fill("#06243c52")
            pen.path(blade)
        veins = Path()
        for index in range(1, 6):
            t = .17 + .12 * index
            edge = (1 - t) ** 3 * base + 3 * (1 - t) ** 2 * t * first + 3 * (1 - t) * t ** 2 * second + t ** 3 * tip
            veins.move_to(*xy(rib(t - .19)))
            veins.quadratic_curve_to(*xy(rib(t - .08)), *xy(.87 * edge + .13 * rib(t)))
        pen.no_fill()
        pen.stroke(gleam + "af")
        pen.stroke_width(.65)
        pen.path(veins)
    vein = Path()
    vein.move_to(*xy(base))
    vein.quadratic_curve_to(*xy(knee), *xy(tip))
    pen.stroke(LIGHT)
    pen.stroke_width(1)
    pen.path(vein)

    # A grain of gold in a corner left bare beside the blade.
    bare = [point * .77 + .23 * centre for point in bed]
    spot = max(bare, key=lambda p: outline.nearest(*xy(p))[3] if not outline.contains(*xy(p)) else 0)
    if not outline.contains(*xy(spot)) and outline.nearest(*xy(spot))[3] > 4 and abs(spot - base) > 10:
        pen.no_stroke()
        pen.fill(GOLD)
        pen.circle(*xy(spot), 1.95)
        pen.fill(LIGHT)
        pen.circle(*xy(spot - .5 - .5j), .85)
    return base


def flower(pen, bed, centre, colours, chance, rose):
    """Fan the petals towards clear ground. A second, shorter whorl fills the heart of a rose."""
    shade, colour, edge = colours
    count = chance.choice((9, 10, 11) if rose else (5, 6, 7))
    angle = tau / count
    radius = Path.polygon(map(xy, bed)).nearest(*xy(centre))[3]
    first = phase(max(bed, key=lambda point: abs(point - centre)) - centre)
    for row in range(2 if rose else 1):
        for index in range(count):
            turn = first + (index + .46 * row + chance.uniform(-.035, .035)) * angle

            def ray(offset, share):
                direction = rect(1, turn + offset * angle)
                end = reach(bed, centre, direction)
                return centre + (end - centre) * share * (.60 if row else 1)

            left, tip, right = ray(-.39, .94), ray(0, .94), ray(.39, .94)
            petal = Path()
            petal.move_to(*xy(centre))
            petal.bezier_curve_to(*xy(ray(-.24, .35)), *xy(ray(-.67, .73)), *xy(left))
            petal.quadratic_curve_to(*xy(ray(-.18, 1)), *xy(tip))
            petal.quadratic_curve_to(*xy(ray(.18, 1)), *xy(right))
            petal.bezier_curve_to(*xy(ray(.67, .73)), *xy(ray(.24, .35)), *xy(centre))
            petal.close()
            pen.fill(Gradient.linear(*xy(centre), *xy(tip), [(shade, .14), (colour, .68), (edge, 1)]))
            pen.stroke("#591d32")
            pen.stroke_width(1.1 if rose else .8)
            pen.path(petal)
            ribs = Path()
            for offset in (-.22, 0, .22):
                ribs.move_to(*xy(ray(offset / 2, .27)))
                ribs.quadratic_curve_to(*xy(ray(offset + .08, .56)), *xy(ray(offset, .80 if offset else .9)))
            pen.no_fill()
            pen.stroke(edge + "ab")
            pen.stroke_width(.72)
            pen.path(ribs)

    pen.fill("#561f31")
    pen.stroke(LIGHT)
    pen.stroke_width(.9)
    pen.circle(*xy(centre), radius * .285)
    pen.no_stroke()
    pen.fill(GOLD)
    pen.circle(*xy(centre), radius * .15)
    pen.fill(LIGHT)
    for index in range(count * 2):
        point = centre + rect(radius * (.36 if index % 2 else .23), index * angle / 2)
        pen.circle(*xy(point), radius * .036)
    pen.circle(*xy(centre), radius * .068)


def garden(wall):
    chance = Random(SEED)
    seeds = planting(wall, chance)
    plots = relax(list(seeds.values()), wall)
    branches, segments, reached, tips = stems(plots)
    beds = [inside(plot, segments) for plot in plots]
    flowers = blooms(plots, beds, tips)
    plan = Graphics(SIZE, SIZE)
    plan.no_fill()
    plan.stroke("#cfac77")
    plan.stroke_width(.85)
    plan.path(Path.polygons([list(map(xy, plot)) for plot in plots]))
    plan.no_stroke()
    plan.fill(LIGHT)

    plants = []
    far = max(reached.values(), default=1)
    for index, (site, plot, bed) in enumerate(zip(seeds, plots, beds)):
        rose = index < ROSES
        plan.circle(*xy(site), 4 if rose else 2)
        if not bed:
            continue
        centre = centroid(bed)
        sides = [segments[pair] for pair in edges(plot) if pair in segments]
        if index in flowers:
            root = flowers[index]
            distance = reached[root]
        elif sides:
            side = max(sides, key=lambda side: max(abs(point - side.root) for point in bed))
            root, distance = side.root, side.distance
        else:
            root, distance = centre, far

        paint = Graphics(SIZE, SIZE)
        paint.stroke_linecap("round")
        paint.stroke_linejoin("round")
        stalk = None
        if rose or index in flowers or not sides:
            base = centre
            if root != centre:
                neck = reach(bed, centre, root - centre)
                stalk = Path()
                stalk.move_to(*xy(root))
                stalk.bezier_curve_to(*xy(neck), *xy((neck + centre) / 2 + .22j * (neck - centre)), *xy(centre))
            colours = PETALS[index % len(PETALS)] if rose else chance.choice(PETALS)
            flower(paint, bed, centre, colours, chance, rose)
        else:
            base = leaf(paint, bed, root, chance)
            stalk = Path.line(*xy(root), *xy(base))

        # The stalk reaches inside the bed before the leaf or flower opens.
        # Growing about that point keeps even a half-open blossom inside its bed.
        if stalk is not None:
            length = stalk.length()
            branches.append((stalk, distance, length))
            distance += length
        plants.append((paint.picture, base, distance, rose))
    return plan, branches, plants, far


def star(pen):
    """A compass rose in the open part of the moon. The two facets of each point catch different light."""
    pen.no_fill()
    pen.stroke("#dba4579c")
    pen.stroke_width(.85)
    pen.circle(0, 0, 119)
    pen.circle(0, 0, 89)
    pen.stroke(LIGHT)
    pen.stroke_linecap("round")
    pen.stroke_dasharray([.1, tau * 111 / 112 - .1])
    pen.stroke_width(2)
    pen.circle(0, 0, 111)
    pen.stroke_dasharray(None)
    for index in range(8):
        with pen.state():
            pen.rotate(index * pi / 4)
            for angle, reach in ((.23, 72), (pi / 8, 102), (.56, 72)):
                pen.stroke(GOLD)
                pen.stroke_width(1)
                pen.line(*xy(rect(40, angle)), *xy(rect(reach, angle)))
                pen.no_stroke()
                pen.fill(LIGHT)
                pen.circle(*xy(rect(reach + 5, angle)), 1.5)
            length = 162 if index % 2 == 0 else 97
            for side, metal in ((1, "#b67335"), (-1, LIGHT)):
                pen.fill(metal)
                pen.stroke(GOLD)
                pen.stroke_width(.8)
                pen.triangle(0, 0, 34, 14 * side, length, 0)
            pen.stroke(NIGHT)
            pen.fill("#e2a84d")
            pen.quad(21, 0, 43, -6, length * .74, 0, 43, 6)
            pen.no_stroke()
            pen.fill(LIGHT)
            pen.circle(43, 0, 2.6)
            if not index % 2:
                pen.circle(length + 8, 0, 2.6)
                pen.circle(length + 17, 0, 1.4)
    pen.stroke([(GOLD, 1.4), (NIGHT, 4)])
    pen.fill(NIGHT)
    pen.circle(0, 0, 35)
    flower(pen, [rect(32, index * tau / 40) for index in range(40)], 0j, PETALS[0], Random(6), False)


def sky(moon):
    pen = Graphics(SIZE, SIZE)
    pen.no_stroke()
    pen.fill(Gradient.radial(770, 498, 820, [("#183653", 0), ("#0e2037", .53), ("#060e20", 1)]))
    pen.rect(0, 0, SIZE, SIZE)
    chance = Random(11)
    for _ in range(720):
        pen.fill(chance.choice(("#ffe49796", "#91c5d560", "#ffefca4a")))
        pen.circle(chance.random() * SIZE, chance.random() * SIZE, chance.uniform(.45, 1.8))
    pen.no_fill()
    pen.stroke("#eec1759c")
    pen.stroke_width(1)
    pen.circle(600, 600, 522)
    pen.stroke_dasharray([.2, tau * 510 / 320 - .2])
    pen.stroke_width(2.2)
    pen.stroke_linecap("round")
    pen.circle(600, 600, 510)
    pen.stroke_dasharray(None)
    for index in range(16):
        with pen.state():
            pen.translate(600, 600)
            pen.rotate(tau * index / 16)
            pen.translate(522, 0)
            pen.stroke(GOLD)
            pen.stroke_width(1)
            pen.fill(NIGHT)
            if index % 2:
                pen.circle(0, 0, 3.3)
            else:
                pen.scale(1 if index % 4 else 1.45)
                pen.quad(-15, 0, 0, -9, 15, 0, 0, 9)
                pen.no_stroke()
                pen.fill(LIGHT)
                pen.quad(-9, 0, 0, -4, 9, 0, 0, 4)
                for side in (-1, 1):
                    pen.circle(side * 20, 0, 2.2)
                    pen.circle(side * 27, 0, 1.1)
                    pen.circle(0, side * 15, 2)
    pen.fill(NIGHT)
    pen.stroke([(LIGHT, 1), ("#b27235", 3.5)])
    pen.path(moon)
    pen.no_fill()
    pen.stroke("#dfaa62")
    pen.stroke_width(.9)
    pen.path(paths.offset(moon, -6))
    return pen


SPARKS = [
    (583, 351, 23), (615, 379, 8), (688, 243, 12), (749, 202, 7), (915, 280, 22),
    (972, 396, 10), (1003, 420, 6), (1024, 569, 17), (908, 693, 26), (941, 664, 9),
    (820, 747, 9), (706, 690, 12), (573, 575, 24), (614, 607, 7), (523, 469, 9),
    (125, 160, 14), (1033, 1042, 15), (1064, 1014, 6), (143, 1004, 12), (1031, 154, 20),
]


@sketch(size=(SIZE, SIZE), duration=PERIOD, capture_at=8, fps=30)
class FlowerMoon:
    def setup(self):
        moon = crescent()
        self.sky = sky(moon)
        self.star = Graphics(SIZE, SIZE)
        star(self.star)
        self.spark = Path.from_svg("M 0 -1 Q .06 -.1 .72 0 Q .06 .1 0 1 Q -.06 .1 -.72 0 Q -.06 -.1 0 -1 Z")
        self.plan, self.branches, self.plants, self.far = garden(paths.offset(moon, -9))

    def draw(self):
        pen = self.context.canvas
        time = self.context.clock.time % PERIOD
        growth = min(time, (PERIOD - time) * 3)
        pen.draw(self.sky)
        turn = tau * time / PERIOD
        with pen.state():
            pen.translate(804, 479)
            pen.rotate(.085 * sin(turn))
            pen.draw(self.star)
        pen.no_stroke()
        pen.fill(LIGHT)
        for index, (x, y, radius) in enumerate(SPARKS):
            with pen.state():
                pen.translate(x, y)
                pen.scale(radius * (.84 + .25 * sin(3 * turn + index)))
                pen.path(self.spark)
        fade = 1 - motion.smoothstep(1.5, 4, growth)
        if fade:
            with pen.layer(opacity=fade * .78):
                pen.draw(self.plan)
        pen.no_fill()
        pen.stroke_linecap("round")
        pen.stroke([(LIGHT, .85), ("#ba823f", 2.9)])
        distance = (growth - .8) * self.far / 4
        for curve, start, length in self.branches:
            if distance > start:
                pen.stroke_dasharray([distance - start, length] if distance < start + length else None)
                pen.path(curve)
        pen.stroke_dasharray(None)
        for plant, base, start, rose in self.plants:
            begins = 1 + 4 * start / self.far
            amount = motion.smoothstep(begins, begins + (1.5 if rose else .85), growth)
            if amount == 1:
                pen.draw(plant)
            elif amount:
                with pen.state():
                    pen.apply(Transform.scale(amount, origin=xy(base)))
                    pen.draw(plant)
