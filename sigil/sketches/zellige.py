"""A dado of cut and glazed tile on a plastered wall: three panels of eight-fold strapwork, each built from one angle.

The tiling is Hankin's construction over octagons and squares. Two rays
leave the middle of every edge at the contact angle to it, and run on to
where they meet their neighbours. A strap is laid along each ray, over one
strap and under the next, and what the straps leave open is a cell of the
panel. Every cell and every length of strap is a tessera of its own, cut on
a line, fired a little lighter or darker than the one beside it and set a
little out of true, so each turns another part of the sky back to the eye
as the light goes over. Each angle has a great star of its own: at 30 degrees
one whole tessera, at 45 eight petals round a small white star, and at 60
eight petals round a star of their own glaze, fired darker.

The panels keep their angles, 30, 45 and 60 degrees, which the frieze over
each says in Arabic and the drawing under each sets out. Every few seconds
the wall is laid again from the foot up, each field out from its middle: the
tiles take other sizes, the first two panels trade their glazes, and the last
is turned.

EDIT THESE FIRST
  CONTACT: the angle of each panel, in degrees, and the words of its frieze.
  GLAZES: every colour of the kiln.
  COBALT, TURQUOISE, OCHRE: a panel's name, its star, its strap and what the smaller cells take.
  CUT: how each angle's straps and great star are cut.
  HOLD, SETTING: how many seconds a wall stands, and how many of them it takes to lay.
  FIRING, TILT, CHIPS: how far one tessera differs from the next in colour, how far it is set out of true, and how
    likely it has lost a corner of its glaze for each unit of its edge.
  courses(): the size of each panel's tiles, laying by laying.
"""

from collections import defaultdict
from functools import cache
from math import atan2, cos, hypot, lcm, pi, radians, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, Path, brush, fills, paths, shapes, sketch
from sigil.color import rgba
from sigil.compositor import layer, shader, stack

WIDTH, HEIGHT = 900, 640
CONTACT = {30: "زاوية ثلاثين درجة", 45: "زاوية خمس وأربعين درجة", 60: "زاوية ستين درجة"}
HOLD, SETTING = 3.0, 1.2
FIRING, TILT, CHIPS = 0.24, 0.16, 0.0007
# How wide a strap is in lengths of an edge, how far out of the great star the small one in it goes, and what glaze
# that has: with none the great star is one tessera, and white stays white whatever the glaze round it.
CUT = {30: (0.17, None, None), 45: (0.15, 0.25, "white"), 60: (0.15, 0.50, "honey")}

GLAZES = {"white": "#ece4d0", "black": "#1b1a1f", "cobalt": "#1f479c", "turquoise": "#1b857c", "ochre": "#c4862a",
          "green": "#28674a", "red": "#96392a", "honey": "#8a5216"}
# A panel's name, its star, its strap, and its smaller cells from the least to the largest.
COBALT = ("cobalt", "cobalt", "turquoise", ("black", "white", "ochre"))
TURQUOISE = ("turquoise", "turquoise", "red", ("black", "white", "ochre"))
OCHRE = ("ochre", "ochre", "green", ("black", "black", "cobalt", "white"))

PLASTER, GRIT = "#dfd3bb", "#594d3d38"
MORTAR, BISCUIT = ("#4b3d31", "#75624f"), ("#b89670", "#dcc6a2")  # two tones of each, for its grain
VINE, CLAY = "#a98a66", "#a9714f"
SKY, SUN = "#dfeaf2", "#fff3d6"
INK, SINOPIA, LIME = "#2e211b", "#8f3a22", "#f6eedc"
LATIN, ARABIC = "Cochin, Palatino, serif", "Diwan Thuluth, Geeza Pro"

# The wall from the top down: where each part of it begins and ends.
CREST, FRIEZE, FIELD, FOOT = (66, 88), (92, 150), (154, 518), (522, 536)
PILASTER, JOINT = 20, 0.8
DRAWN = 152  # how far into a panel's width its drawing goes, with the words and the loose tesserae after it
PANEL = (WIDTH - 4 * PILASTER) / 3
SIDE = 1 + sqrt(2)  # from an octagon to the next, where an edge is 1

# `input0` and `input1` are the wall being laid, its glazes and how each tessera is set; the others are the wall before.
GLAZE = """
fn chance(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
fn bell(p: vec2<f32>, wide: f32) -> f32 { return exp(-dot(p, p) / (wide * wide)); }
// When a tessera is set, as a share of the work.
fn turn_of(placed: vec4<f32>) -> f32 { return placed.b / max(placed.a, 0.01); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let p = uv / unit;
    let right = vec2<f32>(unit.x, 0.0);
    let down = vec2<f32>(0.0, unit.y);
    let work = (frame.time - params.begun) / params.setting * 1.3;

    // The new wall where its tesserae are set, and ahead of them a strip of bare mortar between it and the old one.
    let set_now = sample(input1, uv);
    let set_before = sample(input3, uv);
    let fresh = select(0.0, clamp((work - turn_of(set_now)) * 25.0, 0.0, 1.0), set_now.a > 0.12);
    // What has no turn, the border, is in both walls and never comes off.
    let stands = select(clamp((turn_of(set_before) - work - 0.1) * 25.0, 0.0, 1.0), 1.0, turn_of(set_before) < 0.012);
    var glaze = vec4<f32>(0.0);
    var placed = vec4<f32>(0.0);
    var slope = vec2<f32>(0.0);
    if fresh > 0.0 {
        glaze = sample(input0, uv) * fresh;
        placed = set_now;
        slope = vec2<f32>(sample(input0, uv + right).a - sample(input0, uv - right).a,
                          sample(input0, uv + down).a - sample(input0, uv - down).a);
    } else if stands > 0.0 {
        glaze = sample(input2, uv) * stands;
        placed = set_before;
        slope = vec2<f32>(sample(input2, uv + right).a - sample(input2, uv - right).a,
                          sample(input2, uv + down).a - sample(input2, uv - down).a);
    }
    if glaze.a < 0.004 { return vec4<f32>(0.0); }
    var color = glaze.rgb / glaze.a;

    // The glaze lies a little thick and thin over the clay.
    let pool = noise(p * 0.21) * 0.6 + noise(p * 0.53) * 0.4;
    color *= 0.94 + 0.12 * pool;

    // A tessera's face is flat, and leans as it was set. Only its arris, no wider than a nick, turns away.
    let tilt = (placed.rg / max(placed.a, 0.01) - 0.5) * 2.0;
    let facing = tilt * 0.62;
    let sun = vec2<f32>(-0.55 + 0.35 * sin(frame.time * 0.4), -0.6 + 0.12 * cos(frame.time * 0.31));
    let toward = normalize(sun);
    color *= 1.0 + 0.30 * dot(facing, toward) - 0.20 * dot(slope, toward);

    // What it turns back to the eye: the open sky over the court, and in the middle of that the sun.
    let looks = facing * 1.5 + (uv - vec2<f32>(0.5, 0.45)) * vec2<f32>(0.9, 0.7);
    let sky = bell((looks - sun * vec2<f32>(0.8, 0.7)) * vec2<f32>(1.0, 1.2), 0.36);
    let glint = bell(looks - sun * vec2<f32>(0.8, 0.7), 0.13);
    color += (1.0 - color) * (sky * params.sky.rgb * 0.18 + glint * params.sun.rgb * 0.26);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)) * glaze.a, glaze.a);
}
"""


# The strapwork, in lengths of an octagon's edge. ``paths.weave`` draws straps that go over and under, in one picture;
# here each length of strap and each cell between them is wanted as an outline of its own, so the network is walked.


def meeting(sides, apothem, first, contact, edge, on):
    """Where the ray of an edge meets that of the edge ``2 * on`` further round; 0 is the edge's own middle."""
    turn = tau / sides
    radius, angle = apothem * cos(contact) / cos(contact - on * turn), first + (edge + on) * turn
    return radius * cos(angle), radius * sin(angle)


def way_on(sides, contact):
    """The meetings a strap comes to from the middle of an edge, each as how many edges on and which meeting there."""
    # It runs on through its crossing with the next to the next edge but one, or turns there to the next.
    onward = [(0, 1), (1, 0.5), (2, 0)] if contact > pi / sides + 1e-6 else [(1, 0)]
    return [(0, 0), (0, 0.5), *onward]


def heading(start, end):
    return atan2(end[1] - start[1], end[0] - start[0])


def strapwork(contact):
    """The points the straps join, each with those joined to it, and at each crossing a way out between two straps."""
    joined, between = defaultdict(set), {}
    for column, line in np.ndindex(5, 5):
        for sides, apothem, first, middle in (8, SIDE / 2, 0, 0.5), (4, 0.5, pi / 4, 0):
            for edge in range(sides):
                strap = []
                for step, on in way_on(sides, contact):
                    x, y = meeting(sides, apothem, first, contact, edge + step, on)
                    point = round(x + (column - 2 + middle) * SIDE, 6), round(y + (line - 2 + middle) * SIDE, 6)
                    strap.append(point)
                    if on != 1:
                        between[point] = first + (edge + step + on) * tau / sides + (0 if on else pi / 2)
                for start, end in zip(strap, strap[1:]):
                    joined[start].add(end)
                    joined[end].add(start)
    # Rays that meet in line are one straight strap, with no corner between them.
    for point in [point for point, ends in joined.items() if len(ends) == 2]:
        start, end = joined[point]
        if abs(sin(heading(start, point) - heading(point, end))) < 1e-4:
            joined[start] ^= {point, end}
            joined[end] ^= {point, start}
            del joined[point]
    return joined, between


def repeats(points):
    """Whether a tessera is the one of its kind that the tiling is made of, and not one a whole step away."""
    return all(0 <= along + 1e-4 < SIDE for along in np.mean(points, 0))


def cells(joined):
    """The corners of every cell the straps close off, each once, by always turning the same way."""
    walked = set()
    for start in list(joined):
        for step in joined[start]:
            cell, here, after = [], start, step
            while (here, after) not in walked and len(joined[after]) > 1:
                walked.add((here, after))
                cell.append(here)
                back = heading(after, here)
                here, after = after, min(joined[after] - {here}, key=lambda end: (back - heading(after, end)) % tau)
            if cell and here == start and repeats(cell) and area(cell) > 0:
                yield cell


def area(corners):
    x, y = np.transpose(corners)
    return float(np.sum(x * np.roll(y, -1) - y * np.roll(x, -1))) / 2


def lengths(joined, between):
    """Every length of strap from where it goes under to where it goes under again, and what lies over either end."""
    for crossing, ends in joined.items():
        if len(ends) != 4 or not repeats([crossing]):
            continue
        # The strap on top is the one first come to from the way between them, which is over and under by turns.
        ways = sorted(ends, key=lambda end: (between[crossing] - heading(crossing, end)) % pi)[:2]
        line = [crossing]
        for way in ways:
            line = [*reversed(line), way]
            while len(joined[line[-1]]) == 2:
                line += joined[line[-1]] - {line[-2]}
        over = []
        for end, inner in (line[0], line[1]), (line[-1], line[-2]):
            along = heading(end, inner)
            over.append(max((heading(end, other) for other in joined[end]), key=lambda way: abs(sin(way - along))))
        line.remove(crossing)
        yield line, over


def mitred(line, over, half, joint):
    """The outline of a length of strap: a band whose corners are mitred, cut off along the straps over its ends."""
    def beside(point, way, away):
        return point[0] - sin(way) * away, point[1] + cos(way) * away, way

    runs = [(point, heading(point, end)) for point, end in zip(line, line[1:])]
    outline = [beside(point, way, joint / 2 - half) for point, way in runs]
    outline += [beside(point, way, half - joint / 2) for point, way in reversed(runs)]
    for place, end, inner, way in (len(runs), line[-1], line[-2], over[1]), (0, line[0], line[1], over[0]):
        inward = (inner[1] - end[1]) * cos(way) - (inner[0] - end[0]) * sin(way)
        outline.insert(place, beside(end, way, np.copysign(half + joint / 2, inward)))
    corners = []
    for (x0, y0, first), (x1, y1, second) in zip(outline[-1:] + outline[:-1], outline):
        along = ((x1 - x0) * sin(second) - (y1 - y0) * cos(second)) / sin(second - first)
        corners.append((x0 + along * cos(first), y0 + along * sin(first)))
    return Path.polygon(corners)


def cut_again(star, heart):
    """The great star as a small star, ``heart`` of the way out, and eight petals that part on lines to its crossings."""
    middle = np.mean(star, 0)
    out = np.array(star) - middle
    turns = np.arctan2(out[:, 1], out[:, 0]) % (pi / 4)
    first = int(np.argmin(np.abs(turns - pi / 8)))
    out = np.roll(out, -first, 0)
    each = len(out) // 8
    reach = np.linalg.norm(out[0]) * heart
    tips = [(reach * cos(angle), reach * sin(angle)) for angle in np.arange(9) * pi / 4 + atan2(out[0][1], out[0][0])]
    notch = reach * cos(pi / 4) / cos(pi / 8)
    between = np.arange(8) * pi / 4 + heading((0, 0), tips[0]) + pi / 8
    notches = [(notch * cos(angle), notch * sin(angle)) for angle in between]
    yield "heart", middle + [corner for pair in zip(tips, notches) for corner in pair]
    for petal in range(8):
        outer = [out[(petal * each + corner) % len(out)] for corner in range(each + 1)]
        yield "star", middle + [tips[petal], *outer, tips[petal + 1], notches[petal]]


@cache
def tesserae(contact, edge):
    """What one step of the tiling is cut into, at its size on the wall: a part's name, its outline and its middle."""
    joined, between = strapwork(radians(contact))
    strap, heart, _ = CUT[contact]
    joint, half = JOINT / edge, strap / 2
    found = sorted(cells(joined), key=area)
    sizes = sorted({round(area(cell), 3) for cell in found})
    pieces = []
    for cell in found:
        size = sizes.index(round(area(cell), 3))
        whole = paths.offset(Path.polygon(cell), -half - joint / 2, linejoin="miter", miterlimit=20)
        great = size == len(sizes) - 1
        if not great or heart is None:
            pieces.append(("star" if great else size, whole))
            continue
        for part, corners in cut_again(cell, heart):
            share = paths.offset(Path.polygon(corners), -joint / 2, linejoin="miter", miterlimit=20)
            pieces.append((part, paths.intersect(whole, share)))
    pieces += [("strap", mitred(line, over, half, joint)) for line, over in lengths(joined, between)]
    cut = []
    for part, piece in pieces:
        left, top, across, down = piece.bounds()
        if across:
            middle = np.array([left + across / 2, top + down / 2]) * edge
            cut.append((part, piece.transformed((edge, 0, 0, edge, *-middle)), middle))
    return cut


# Laying: each piece is drawn twice, once in its glaze and once in how it is set.


class Laid:
    """Glazed pieces as two drawings, what each is glazed with and how it leans and when it is set, and what is said."""

    def __init__(self, seed):
        self.glaze, self.setting = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        self.chance = np.random.default_rng(seed)
        self.words = Graphics(WIDTH, HEIGHT)
        for pen in (self.glaze, self.setting, self.words):
            pen.no_stroke()

    def lay(self, piece, places, glaze, turn=0.0, loose=0.0, in_turn=False):
        """Sets a piece at every place, fired and tilted by chance, ``in_turn`` from the foot of the field up."""
        places = np.atleast_2d(places)
        count = len(places)
        # A glaze lets less light through the thicker it lies, by a power of what it lets through at one.
        fired = np.array(rgba(GLAZES[glaze])[:3]) ** self.chance.lognormal(0, FIRING, (count, 1))
        fired += self.chance.normal(0, FIRING / 30, (count, 3))
        leans = 0.5 + self.chance.normal(0, TILT, (count, 2)) / 2
        when = np.zeros(count)
        if in_turn:
            up = (FIELD[1] - places[:, 1]) / (FIELD[1] - FIELD[0])
            when = 0.03 + 0.8 * np.clip(up, 0, 1) + self.chance.uniform(0, 0.15, count)
        turns = turn + self.chance.normal(0, 0.012, count)
        places = places + self.chance.normal(0, loose, (count, 2))
        self.glaze.instances(piece, places, rotate=turns, fill=np.clip(fired, 0.02, 1))
        self.setting.instances(piece, places, rotate=turns, fill=np.clip(np.column_stack([leans, when]), 0, 1))
        self.chip(piece, places, turns)

    def chip(self, piece, places, turns):
        """Takes the glaze off a corner of a few of the pieces, the likelier the longer their edges are."""
        corners = np.array(piece.points())
        for place in np.flatnonzero(self.chance.random(len(places)) < CHIPS * piece.length()):
            around = np.sort(self.chance.uniform(0, tau, 9))
            reach = self.chance.uniform(1.6, 3.4) * self.chance.uniform(0.6, 1, 9)
            blow = reach[:, None] * np.column_stack([np.cos(around), np.sin(around)])
            lost = paths.intersect(piece, Path.polygon(self.chance.choice(corners) + blow))
            with self.glaze.state():
                self.glaze.translate(*places[place])
                self.glaze.rotate(turns[place])
                self.glaze.fill(CLAY)
                self.glaze.path(lost)


def course(laid, x, contact, edge, glazes, turn):
    """One panel of the wall, its tiling turned about a great star in its middle, and how many tesserae it took."""
    top, bottom = FIELD
    down = bottom - top
    reach = int(hypot(PANEL, down) / (SIDE * edge)) + 2
    steps = np.mgrid[-reach:reach, -reach:reach].reshape(2, -1).T * SIDE * edge
    way = np.array([[cos(turn), sin(turn)], [-sin(turn), cos(turn)]])
    first = np.array([PANEL, down]) / 2 - np.full(2, SIDE * edge / 2) @ way
    count = 0
    panel = Path.rect(x, top, PANEL, down)
    with laid.glaze.layer(clip=panel), laid.setting.layer(clip=panel):
        for part, piece, middle in tesserae(contact, edge):
            places = (steps + middle) @ way + first
            shown = np.all((places > -1.5 * edge) & (places < (PANEL + 1.5 * edge, down + 1.5 * edge)), 1)
            laid.lay(piece, places[shown] + (x, top), glazes[part], turn, 0.12, in_turn=True)
            count += int(np.all((places > 0) & (places < (PANEL, down)), 1).sum())
    return count


def courses(laying):
    """Each panel's tile size, glaze and turn in degrees."""
    first, second = (TURQUOISE, COBALT) if laying % 2 else (COBALT, TURQUOISE)
    return ((11 + 3 * (laying % 3), first, 0), (30 + 6 * ((laying + 1) % 2), second, 0),
            (20 + 3 * (laying % 4), OCHRE, laying % 8 * 22.5))


def slip(length, thick):
    return Path.rect(-length / 2 + JOINT / 2, -thick / 2 + JOINT / 2, length - JOINT, thick - JOINT)


def fillet(laid, y, glaze="black", length=30):
    laid.lay(slip(length, 4), [(x, y) for x in np.arange(length / 2, WIDTH + length, length)], glaze)


def chain(laid, start, end, thick, glaze):
    """White squares on their points along a line, and between them the glaze they are set in."""
    start, end = np.array(start, float), np.array(end, float)
    long = np.linalg.norm(end - start)
    way = (end - start) / long
    turn = atan2(way[1], way[0])
    half = thick / 2
    count = round(long / thick)
    step = long / count
    middles = start + way * step * (np.arange(count)[:, None] + 0.5)
    joint = JOINT * 0.7
    diamond = Path.polygon([(-step / 2 + joint, 0), (0, joint - half), (step / 2 - joint, 0), (0, half - joint)])
    wedge = Path.polygon([(joint - step / 2, -half), (step / 2 - joint, -half), (0, -joint)])
    laid.lay(diamond, middles, "white", turn)
    ends = start + way * step * np.arange(count + 1)[:, None]
    for side in (0, pi):
        laid.lay(wedge, ends, glaze, turn + side)


def merlons(laid):
    """The stepped battlement along the top of the dado, each merlon with a small one in it."""
    top, bottom = CREST
    count, tall = 45, bottom - top
    step = WIDTH / count
    outline = [(0.5, 0), (0.5, 0.28), (0.34, 0.28), (0.34, 0.56), (0.18, 0.56), (0.18, 0.82), (0, 1)]
    corners = np.array(outline + [(-x, y) for x, y in reversed(outline[:-1])])
    whole = Path.polygon(corners * (step - JOINT, -tall))
    inner = Path.polygon(corners * (step * 0.42, -tall * 0.5) + (0, -tall * 0.13))
    places = np.column_stack([(np.arange(count) + 0.5) * step, np.full(count, bottom)])
    laid.lay(paths.subtract(whole, paths.offset(inner, JOINT)), places, "black")
    laid.lay(inner, places[::2], "turquoise")
    laid.lay(inner, places[1::2], "ochre")


def frieze(laid):
    """Black tiles whose glaze is chipped away to the clay round the letters that say each panel's angle."""
    top, bottom = FRIEZE
    middle, tall, tiles = (top + bottom) / 2, bottom - top, 6
    for index, words in enumerate(CONTACT.values()):
        left, across = PILASTER + index * (PANEL + PILASTER), PANEL / tiles
        for tile in range(tiles):
            leans = np.clip(0.5 + laid.chance.normal(0, TILT / 3, 2) / 2, 0, 1)
            clip = Path.rect(left + tile * across + JOINT / 2, top, across - JOINT, tall)
            for pen, color in (laid.glaze, GLAZES["black"]), (laid.setting, (*leans, 0)):
                with pen.layer(clip=clip), pen.state():
                    pen.text_align("center", "middle")
                    pen.fill(color)
                    pen.text(words, left + PANEL / 2, middle - 2, font_size=62, font_family=ARABIC)
                    pen.no_fill()
                    pen.stroke(color)
                    pen.stroke_width(0.9)
                    pen.text(words, left + PANEL / 2, middle - 2, font_size=62, font_family=ARABIC)


def vine(pen, left, middle, radius, curls):
    """A stem that waves along the frieze, and out of each wave a tendril that winds in on itself, in leaf."""
    leaf = Path.from_svg("M0 0C1.5 -3 5 -3.6 8.5 0C5 1.6 2 1.6 0 0Z")
    for curl in range(curls):
        side = -1 if curl % 2 else 1
        x = left + (2 * curl + 1) * radius
        angles = np.linspace(pi, -1.35 * tau, 90)
        shrunk = radius * np.where(angles > 0, 1, np.exp(angles / tau * 1.15))
        winding = np.column_stack([x + shrunk * np.cos(angles), middle - side * shrunk * np.sin(angles)])
        pen.no_fill()
        pen.path(shapes.curve(winding))
        pen.no_stroke()
        pen.fill(VINE)
        pen.circle(*winding[-1], 2)
        for place in range(12, 80, 9):
            away = winding[place + 1] - winding[place - 1]
            for way in (0.75, -0.75) if place < 40 else (0.75 * side,):
                with pen.state():
                    pen.translate(*winding[place])
                    pen.rotate(atan2(away[1], away[0]) + way)
                    pen.scale(0.8, 0.8 if way > 0 else -0.8)
                    pen.path(leaf)
        pen.stroke(VINE)


def border():
    """What is not laid again: the battlement, the frieze, the slips and the chains by the panels and at the foot."""
    laid = Laid(0)
    merlons(laid)
    frieze(laid)
    for y in (CREST[1] + 2, FRIEZE[1] + 2, FIELD[1] + 2, FOOT[1] + 2):
        fillet(laid, y)
    for index in range(4):
        x = index * (PANEL + PILASTER) + PILASTER / 2
        for beside in (2 - PILASTER / 2, PILASTER / 2 - 2):
            laid.lay(slip(4, 30), [(x + beside, y) for y in np.arange(FIELD[0] + 15, FIELD[1], 30)], "black")
        chain(laid, (x, FIELD[0]), (x, FIELD[1]), PILASTER - 8, "green")
        y, tall = sum(FRIEZE) / 2, FRIEZE[1] - FRIEZE[0]
        star = shapes.star(8, inner_radius=0.77, radius=8)
        tile = Path.rect(JOINT / 2 - PILASTER / 2, -tall / 2, PILASTER - JOINT, tall)
        laid.lay(paths.subtract(tile, paths.offset(star, JOINT)), [(x, y)], "green")
        laid.lay(star, [(x, y)], "ochre")
    chain(laid, (0, sum(FOOT) / 2), (WIDTH, sum(FOOT) / 2), FOOT[1] - FOOT[0], "black")
    return laid


def bed():
    """What the glaze is laid over and round: plaster, the mortar of the dado and the bare clay of the frieze."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    pen.fill(PLASTER)
    pen.rect(0, 0, WIDTH, HEIGHT)
    plaster(pen)
    # The dado stands out of the plaster by the thickness of a tessera, and throws a shadow on it.
    with pen.layer(blur=2.5, opacity=0.5):
        pen.fill(INK)
        pen.rect(-9, CREST[0] + 14, WIDTH + 18, FOOT[1] + 6 - CREST[0] - 14)
        pen.path(Path.polygons([[(x + 4, CREST[0] + 5), (x + 12, CREST[1]), (x - 4, CREST[1])]
                                for x in range(10, WIDTH, 20)]))
    pen.fill(fills.turbulence(*MORTAR, type="fractalNoise", base_frequency=(0.05, 0.16), num_octaves=4, angle="8deg"))
    pen.rect(0, CREST[1], WIDTH, FOOT[1] + 4 - CREST[1])
    top, bottom = FRIEZE
    for index in range(3):
        left = PILASTER + index * (PANEL + PILASTER)
        pen.no_stroke()
        pen.fill(fills.turbulence(*BISCUIT, type="fractalNoise", base_frequency=0.09, num_octaves=4, seed=2))
        for tile in range(6):
            pen.rect(left + tile * PANEL / 6 + JOINT / 2, top, PANEL / 6 - JOINT, bottom - top)
        pen.stroke(VINE)
        pen.stroke_width(0.8)
        with pen.layer(clip=Path.rect(left, top, PANEL, bottom - top)):
            vine(pen, left, (top + bottom) / 2, PANEL / 14, 7)
    pen.no_stroke()
    lettering(pen)
    return pen


def plaster(pen):
    """Lime put on with a trowel: the arcs of its passes, sand in the skin, a crack, and damp under the tile."""
    chance = np.random.default_rng(11)
    pen.no_fill()
    pen.stroke_linecap("butt")
    passes = [(*chance.uniform((-60, -40, 50), (WIDTH + 60, HEIGHT + 40, 150)), chance.uniform(-2.7, -0.9),
               chance.uniform(0.35, 0.8), chance.uniform(8, 22)) for _ in range(150)]
    # The trowel leaves each pass smooth, and a ridge along its lower edge.
    for away, color, width, blur in (0, "#fffaf028", None, 4), (11, "#75604326", 0.7, 0), (12, "#fffdf638", 0.7, 0):
        with pen.layer(blur=blur):
            pen.stroke(color)
            for x, y, reach, begin, turn, wide in passes:
                pen.stroke_width(width or wide)
                pen.arc(x, y + reach, reach + away, (reach + away) * 0.7, begin, begin + turn)
    pen.no_stroke()
    pen.fill(fills.dots(GRIT, spacing=19, radius=(0.2, 0.7), jitter=1))
    pen.rect(0, 0, WIDTH, HEIGHT)
    # Water runs down the joint under the dado and leaves what it carried where it dried.
    for _ in range(26):
        x, wide, long = chance.uniform((0, 5, 12), (WIDTH, 34, 74))
        with pen.layer(blur=5, opacity=0.5):
            pen.fill(Gradient.linear(0, FOOT[1], 0, FOOT[1] + long, [("#8b6b4270", 0), ("#8b6b4200", 1)]))
            pen.rect(x - wide / 2, FOOT[1], wide, long)
    pen.no_fill()
    for (x, y), steps, way in (((610, 0), 24, (-1.1, 2.9)), ((303, 640), 18, (0.2, -3.1)), ((646, 41), 12, (3.2, 0.7))):
        line = np.cumsum([(x, y), *(np.array(way) + chance.normal(0, 1.9, (steps, 2)))], 0)
        for away, color, width in (0.7, "#fffdf6c0", 0.7), (0, "#5b4a38d0", 0.55):
            pen.stroke(color)
            pen.stroke_width(width)
            pen.polygon(line + (away, away * 0.6), closed=False)
    pen.no_stroke()


def lettering(pen):
    """What is cut into the plaster over the dado, its lower lips in the light."""
    for away, color in (0.9, LIME), (0, INK):
        pen.fill(color)
        pen.text("ZELLIJE", 20 + away, 40 + away, font_size=36, letter_spacing=7, font_family=LATIN)
        pen.text("Three panels of cut and glazed tile, set out by contact angles of 30°, 45° and 60°", 21 + away,
                 57 + away, font_size=14, font_style="italic", font_family=LATIN)
        pen.text_align("right", "alphabetic")
        pen.text("زليج", WIDTH - 24 + away, 40 + away, font_size=56, font_family=ARABIC)
        pen.text_align("left", "alphabetic")


def setting_out(pen, x, contact):
    """An octagon as rule and compass give it, in black, and in red earth the rays that leave its edges at the angle."""
    edge, sides = 32, 8
    middle = np.array([x + 45, (FOOT[1] + 4 + HEIGHT) / 2 + 1])
    apothem = SIDE / 2 * edge
    angle = radians(contact)
    pen.no_fill()
    pen.stroke(INK)
    corner = apothem / cos(pi / sides)
    pen.stroke_width(0.5)
    pen.circle(*middle, corner)
    pen.circle(*middle, apothem)
    for spoke in np.arange(sides) * pi / 8:
        reach = np.array([cos(spoke), sin(spoke)]) * corner
        pen.line(*(middle - reach), *(middle + reach))
    pen.stroke_width(1.2)
    pen.polygon([middle + corner * np.array([cos(turn), sin(turn)]) for turn in np.arange(sides) * pi / 4 + pi / 8])
    for ray in range(sides):
        points = [meeting(sides, apothem, 0, angle, ray + step, on) for step, on in way_on(sides, angle)]
        brush.paint(pen, Path.polygon(middle + points, closed=False), brush.pencil, color=SINOPIA, size=2.2, pressure=1)
    # The angle itself, between the edge that is drawn on past its corner and a ray that is drawn on past its meeting.
    foot = middle + (apothem, 0)
    out = np.array([sin(angle), cos(angle)])
    pen.stroke_width(0.8)
    pen.line(*foot, *(foot + (0, 47)))
    pen.no_stroke()
    pen.fill(SINOPIA + "2c")
    pen.path(shapes.sector(start=pi / 2 - angle, end=pi / 2, inner_radius=0, radius=36, x=foot[0], y=foot[1]))
    pen.no_fill()
    pen.stroke(SINOPIA)
    pen.stroke_width(1)
    pen.arc(*foot, 36, 36, pi / 2 - angle, pi / 2)
    brush.paint(pen, Path.line(*foot, *(foot + out * 50)), brush.pencil, color=SINOPIA, size=2.6, pressure=1)


def caption(pen, x, contact, edge, name, turn, count):
    """What a panel is, and how many tesserae have their middle in it."""
    pen.fill(INK)
    left, top = x + DRAWN, FOOT[1]
    pen.text(f"θ = {contact}°", left, top + 30, font_size=26, font_family=LATIN)
    for down, words in (47, f"{name}, a = {edge}" + (", rotated" if turn else "")), (61, f"{count:,} tesserae"):
        pen.text(words, left, top + down, font_size=14, font_style="italic", font_family=LATIN)


def spread(laid, x, contact, glazes):
    """One of every kind of tessera a panel is cut into, on the plaster beside its drawing, as large as it has room."""
    kinds = {}
    for part, piece, _ in tesserae(contact, 1000):
        _, _, across, down = piece.bounds()
        # Of each kind the one that lies flattest.
        if part not in kinds or across - down > kinds[part][0] + 1:
            kinds[part] = across - down, across, piece
    left, gap, order = x + DRAWN, 5, sorted(kinds, key=str)
    room = PANEL - DRAWN - gap * (len(kinds) - 1)
    tall = max(piece.bounds()[3] for *_, piece in kinds.values())
    share = min(room / sum(across for _, across, _ in kinds.values()), 32 / tall)
    for part in order:
        _, across, piece = kinds[part]
        place = left + across * share / 2, FOOT[1] + 82
        with laid.words.layer(blur=1.2, opacity=0.6):
            laid.words.instances(piece, [(place[0] + 1, place[1] + 1.8)], scale=share)
        laid.lay(piece.transformed((share, 0, 0, share, 0, 0)), place, glazes[part], in_turn=True)
        left += across * share + gap


def wall(laying, border):
    """The border with three panels laid in it, their captions, and one of each of their tesserae beside those."""
    laid = Laid(laying + 1)
    laid.glaze.draw(border.glaze)
    laid.setting.draw(border.setting)
    for index, (contact, (edge, glaze, turn)) in enumerate(zip(CONTACT, courses(laying))):
        x = PILASTER + index * (PANEL + PILASTER)
        name, star, strap, smaller = glaze
        glazes = {"star": star, "heart": CUT[contact][2], "strap": strap, **dict(enumerate(smaller))}
        count = course(laid, x, contact, edge, glazes, radians(turn))
        caption(laid.words, x, contact, edge, name, turn, count)
        spread(laid, x, contact, glazes)
    return laid


@sketch(size=(WIDTH, HEIGHT), capture_at=1.5, pixel_ratio=2)
class Zellige:
    def setup(self):
        self.bed, self.border, self.walls = bed(), border(), {}
        for index, contact in enumerate(CONTACT):
            setting_out(self.bed, PILASTER + index * (PANEL + PILASTER), contact)
            # Every size a panel comes in is cut before the wall is begun.
            for laying in range(lcm(3, 2, 4)):
                tesserae(contact, courses(laying)[index][0])

    def draw(self):
        time = self.context.clock.time
        # A wall is drawn as soon as the one before it is set, long before its own turn.
        laying = int(max(time - SETTING, 0) / HOLD) + 1
        if laying not in self.walls:
            self.walls = {each: self.walls.get(each) or wall(each, self.border) for each in (laying - 1, laying)}
        before, now = self.walls[laying - 1], self.walls[laying]
        # The words of the old wall go as it comes down, and those of the new one come as it rises to its top.
        done = (time - laying * HOLD) / SETTING * 2 - 1
        words = [layer(each.words, opacity=opacity) for each, opacity in ((before, -done), (now, done)) if opacity > 0]
        return stack(self.bed, words, shader(GLAZE, now.glaze, now.setting, before.glaze, before.setting,
                                             begun=laying * HOLD, setting=SETTING, sky=SKY, sun=SUN))
