"""Flower Moon. A garden in the space between two circles.

The pinpricks in the crescent each claim the ground nearer to them than
to any other. A few have a head start and will bear the largest flowers.
The corners of these plots are seeds in turn. Move each towards the centre
of its own plot to ease apart close turns, keeping the rim fixed.

The gold seeds fade as vines grow between them. A vine takes the gentlest
turn at a fork and rounds the bend on its way to a flower. Each petal
keeps the curve of its lip as it grows, stopping when any part of it
comes close to a neighbour. Tendrils curl into the gaps beside the leaves.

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

from sigil import Gradient, Graphics, Path, Transform, brush, motion, paths, shapes, sketch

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
    direction: complex
    distance: float


def blooms(plots, routes):
    """Give the most direct approaches to the biggest flowers first.

    A shared plot can only take one tip. The other vine can finish in
    a smaller flower without doubling back on itself.
    """
    choices = []
    for branch in routes:
        tip = branch[-1]
        heading = tip - branch[-2]
        for index, plot in enumerate(plots):
            if tip in plot:
                onward = centroid(plot) - tip
                area = Path.polygon(map(xy, plot)).area()
                alignment = dot(heading, onward) / (abs(heading) * abs(onward))
                choices.append((area * (1 + alignment) ** 2, index, tip))
    flowers = {}
    for _, index, tip in sorted(choices, key=lambda choice: -choice[0]):
        if index not in flowers and tip not in flowers.values():
            flowers[index] = tip
    return flowers


def stems(plots):
    """A uniform cubic B-spline can round a bend without passing through its corner.

    Each side gives two handles at its thirds. Halfway between successive
    handles is the join, which is also where a new branch may take off.
    """
    routes = list(vines(plots))
    flowers = blooms(plots, routes)
    hearts = {tip: centroid(plots[index]) for index, tip in flowers.items()}
    branches, segments, reached = [], {}, {}
    for branch in routes:
        fork = reached.get(branch[0])
        point = fork.root if fork else branch[0]
        start = fork.distance if fork else 0
        curve = Path()
        curve.move_to(*xy(point))
        distance = start
        # Continue the last bend into the flower. A side shoot starts
        # in its parent's direction before turning away.
        beyond = hearts.get(branch[-1], branch[-1])
        for a, b, following in zip(branch, branch[1:], branch[2:] + [beyond]):
            leaving, entering = (2 * a + b) / 3, (a + 2 * b) / 3
            if fork and a == branch[0]:
                direction = fork.direction
                turn = phase((b - point) / direction)
                leaving = point + direction * rect(.37 * abs(b - point), .45 * turn)
            end = (a + 4 * b + following) / 6
            part = Path()
            part.move_to(*xy(point))
            for path in (curve, part):
                path.bezier_curve_to(*xy(leaving), *xy(entering), *xy(end))
            length = part.length()
            for side, share in (((a, b), .39), ((b, a), .61)):
                x, y, angle = part.point_at_length(length * share)
                segments[side] = Segment(part, complex(x, y), rect(1, angle), distance + length * share)
            distance += length
            reached[b] = Segment(part, end, rect(1, phase(end - entering)), distance)
            point = end
        branches.append((curve, start, distance - start))
    return branches, segments, reached, flowers


def inside(plot, segments):
    """Reserve room for the vine only where it bows into the plot.

    Cutting towards the middle at each bend keeps the long sides free
    for leaves. Every cut keeps the bed convex as the plants open.
    """
    centre = centroid(plot)
    bed = [0j, SIZE, SIZE + SIZE * 1j, SIZE * 1j]
    for a, b in edges(plot):
        outward = (b - a) / (1j * abs(b - a))
        bed = cut(bed, outward, dot(a, outward) - 2)
        segment = segments.get((a, b))
        if segment and bed:
            for x, y in segment.curve.points(.25):
                point = complex(x, y)
                normal = point - centre
                bed = cut(bed, normal, dot(normal, point) - 3.6 * abs(normal))
                if not bed:
                    break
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


def leaf(pen, bed, root, chance):
    """A blade across the plot's long dimension, folded about a curved rib."""
    centre = centroid(bed)
    base = centre + .8 * (reach(bed, centre, root - centre) - centre)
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

    tendril(pen, bed, outline, centre, base, across)
    return base


def tendril(pen, bed, outline, centre, base, across):
    """Find an open pocket beside the leaf for a grain of gold and, where it fits, a coil."""
    rim = Path.polygon(map(xy, bed))
    room, spot = 0, None
    for corner in bed:
        for share in (.52, .7, .83):
            point = centre + share * (corner - centre)
            if not outline.contains(*xy(point)) and abs(point - base) > 10:
                gap = min(outline.nearest(*xy(point))[3], rim.nearest(*xy(point))[3])
                if gap > room:
                    room, spot = gap, point
    if spot is None or room <= 2:
        return
    if room > 5.2:
        sign = 1 if dot(spot - base, across) > 0 else -1
        turn = phase(spot - base) + sign * pi / 2
        radius = min(9, room - .9)
        spiral = shapes.spiral(.92 * sign, radius=radius, inner_radius=.17, start=turn - sign * tau * .92,
                               x=spot.real, y=spot.imag).reversed()
        pen.stroke(GOLD)
        pen.stroke_width(1)
        pen.path(spiral)
        root = spot + rect(radius, turn)
        shoot = Path()
        shoot.move_to(*xy(base))
        shoot.quadratic_curve_to(*xy(root + .58 * (base - spot)), *xy(root))
        pen.path(shoot)
    pen.no_stroke()
    pen.fill(GOLD)
    pen.circle(*xy(spot), 1.55)
    pen.fill(LIGHT)
    pen.circle(*xy(spot - .4 - .4j), .78)


def flower(pen, bed, centre, colours, chance, rose):
    """Fan the petals towards clear ground. A second, shorter whorl fills the heart of a rose."""
    shade, colour, edge = colours
    count = chance.choice((9, 10, 11) if rose else (5, 6, 7))
    angle = tau / count
    rim = Path.polygon(map(xy, bed))
    radius = rim.nearest(*xy(centre))[3]
    spread = sqrt(rim.area() / pi)
    first = phase(centre) + count
    daisy = colours == PETALS[1]
    # The lower half opens wider. The two lips meet at a shallow notch.
    petal = Path()
    petal.move_to(0, 0)
    petal.bezier_curve_to(.33, -.15, .55, -1.04, .79, -.91)
    cleft = 1 if daisy else .945
    petal.bezier_curve_to(.94, -.84, 1.065, -.36, cleft, 0)
    petal.bezier_curve_to(1.06, .38, .93, .9, .77, .93)
    petal.bezier_curve_to(.56, 1.08, .3, .21, 0, 0)
    petal.close()
    ribs = Path()
    for offset in (-.43, 0, .43):
        ribs.move_to(.2, 0)
        ribs.quadratic_curve_to(.52, offset * .38, .78 if offset else .89, offset)
    outline = petal.points(.008)
    for row in range(2 if rose else 1):
        for index in range(count):
            variation = chance.uniform(-1, 1)
            turn = first + (index + .46 * row + variation * .075) * angle
            axis = rect(1, turn)
            width = sin(angle / 2) * ((.88 if daisy else 1.08) + .10 * variation)
            across = axis * width * 1j
            along = axis + .18 * variation * across

            # Cast rays through the petal's outline. Stop the whole petal
            # at the first contact, preserving its shape and the notch.
            length = spread * (1 + .085 * variation)
            for x, y in outline:
                ray = x * along + y * across
                if ray:
                    length = min(length, abs(reach(bed, centre, ray) - centre) / abs(ray))
            length *= .60 if row else .98
            place = Transform((*xy(along * length), *xy(across * length), *xy(centre)))
            pen.fill(Gradient.linear(*xy(centre), *place.apply(1, 0), [(shade, .14), (colour, .63), (edge, 1)]))
            pen.stroke("#591d32")
            pen.stroke_width(1.1 if rose else .8)
            pen.path(petal.transformed(place))
            pen.no_fill()
            pen.stroke(edge + "ab")
            pen.stroke_width(.72)
            pen.path(ribs.transformed(place))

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
    branches, segments, reached, flowers = stems(plots)
    beds = [inside(plot, segments) for plot in plots]
    plan = Graphics(SIZE, SIZE)
    plan.no_stroke()
    plan.fill(GOLD)

    plants = []
    far = max((junction.distance for junction in reached.values()), default=1)
    for index, (site, plot, bed) in enumerate(zip(seeds, plots, beds)):
        rose = index < ROSES
        plan.circle(*xy(site), 4 if rose else 2)
        if not bed:
            continue
        centre = centroid(bed)
        sides = [segments[pair] for pair in edges(plot) if pair in segments]
        if index in flowers:
            join = reached[flowers[index]]
        elif sides:
            join = max(sides, key=lambda side: max(abs(point - side.root) for point in bed))
        else:
            join = None

        paint = Graphics(SIZE, SIZE)
        paint.stroke_linecap("round")
        paint.stroke_linejoin("round")
        if rose or index in flowers or join is None:
            base = centre
            colours = PETALS[index % len(PETALS)] if rose else chance.choice(PETALS)
            flower(paint, bed, centre, colours, chance, rose)
        else:
            base = leaf(paint, bed, join.root, chance)

        # A flower opens from its heart and a leaf from its foot, both
        # inside the bed, so a half-grown plant fits there too.
        if join:
            root = join.root
            turn = phase((base - root) / join.direction)
            tangent = join.direction if index in flowers else join.direction * rect(1, .35 * turn)
            leaving = root + .41 * abs(base - root) * tangent
            stalk = Path()
            stalk.move_to(*xy(root))
            stalk.quadratic_curve_to(*xy(leaving), *xy(base))
            length = stalk.length()
            branches.append((stalk, join.distance, length))
            distance = join.distance + length
        else:
            distance = far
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
        self.plan, branches, self.plants, self.far = garden(paths.offset(moon, -9))
        # Only a growing tip needs a fresh outline during the loop.
        self.branches = []
        for curve, start, length in branches:
            width = (1.8, 2.9, 1.6, 2.6, 1.2) if length > 72 else (1.4, 2, .65)
            if start == 0:
                width = (0, *width)
            self.branches.append((curve, start, length, width, brush.ribbon(curve, width)))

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
        pen.fill(Gradient.linear(170, 170, 790, 1000, [
            ("#ad8744", 0), ("#f8d080", .25), ("#b5a95e", .52), ("#f0b965", .76), ("#a99f52", 1)]))
        distance = (growth - .8) * self.far / 4
        for curve, start, length, width, outline in self.branches:
            if distance >= start + length:
                pen.path(outline)
            elif distance > start:
                pen.path(brush.ribbon(curve, width, end=(distance - start) / length))
        for plant, base, start, rose in self.plants:
            begins = 1 + 4 * start / self.far
            amount = motion.smoothstep(begins, begins + (1.5 if rose else .85), growth)
            if amount == 1:
                pen.draw(plant)
            elif amount:
                with pen.state():
                    pen.apply(Transform.scale(amount, origin=xy(base)))
                    pen.draw(plant)
