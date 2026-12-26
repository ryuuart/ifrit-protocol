"""Minard's map of 1869, the French army's Russian campaign of 1812 as a band as wide as its men, run as time.

A lithograph lies on a dark cloth. All that is on it was written by one hand
in greasy ink, and the band is set out as a draughtsman does it: a pencil
runs ahead from station to station and marks across each the width of the
men there, one millimetre to ten thousand; the pen joins the marks; and the
wash follows, red for those who go in. Where two legs meet both are cut on
the line that halves the angle between them, so every loss is a step. The
red grows east from the Niemen day by day, waits five weeks at Moscow, and
comes back black and thin, while the cold of the retreat is drawn beneath
it, each reading hung from the band by a line that drops on the day it was
taken.

In one corner the date runs, with how many the army still has in all its
parts and how wide a band they would make, against a rule in millimetres of
the sheet; in the other a table fills with the same count as the army comes to
each place. A ring marks the Berezina, and figure A beside its note sets out
the crossing larger, the band hatched on its axis. These four and the
centigrade scale of the graph are the sketch's own, worked out from the same
numbers, and so are the pencil, the wash laid by hand, the wandering of the
rivers and the folds the sheet has from a binding. The sheet then stands
whole, fades to its printed part, and begins again.

Beside this file, `march.csv` holds the strength each part of the army
carried on from each place, `temperatures.csv` the readings in degrees
Réaumur, `rivers.csv` where the rivers run, `cities.csv` the places, and
`legend.csv` the words over the map. All of these are Minard's but how far
each name stands from its place and the `day` columns, counted from 24 June
1812, which are the campaign's own dates where the sheet gives none.

EDIT THESE FIRST
  CAMPAIGN, PENCIL: which day of the campaign the ink and the pencil have come to at each second of the loop.
  MILLIMETRE: how many units of the sheet are one of its millimetres, and with it how wide a man is.
  ROUGE, NOIR, GRAPHITE: how much the wash, the ink and the pencil take of red, green and blue light.
  STAGES: the lines of the table, each on its day.
  MOVED: the numbers that stand clear of what would cross them; for a name, its `dx` and `dy` in cities.csv.
"""

import csv
import datetime
import math
import pathlib
import zlib
from bisect import bisect_right
from functools import cache
from itertools import groupby, pairwise

import numpy as np

from sigil import Graphics, Path, brush, motion, paths, shapes, sketch
from sigil.compositor import shader, stack
from sigil.text import layout

WIDTH, HEIGHT = 2560, 1240
DATA = pathlib.Path(__file__).with_suffix("")

MILLIMETRE = 4.2
MEN = MILLIMETRE / 10_000
LEAGUE = 160 / (25 * math.cos(math.radians(55)))  # of twenty-five to a degree, along the parallel of Smolensk

CAMPAIGN = motion.keyframes([(0, -1.5), (1.5, 0), (13.5, 82), (16, 117), (30, 173)])
PENCIL = motion.keyframes([(0.1, 0), (6, 82), (13.3, 117), (17, 173)])
FADE, LOOP = 36.8, 38
STRENGTH = 24  # how large the numbers of men are written

BOARD, PAPER = "#29231c", "#f0e6d1"
ROUGE, NOIR, GRAPHITE = (0.13, 0.36, 0.54), (1.95, 2.05, 2.12), (0.62, 0.60, 0.56)
FOLDS = 640, 1280, 1920

HAND = "'Snell Roundhand', 'Apple Chancery', cursive"
CAPITALS = "Didot, 'Bodoni 72', serif"
MONTHS = {6: "Juin", 7: "Juillet", 8: "Août", 9: "7bre", 10: "8bre", 11: "9bre", 12: "Xbre"}

BEREZINA = 155
RING, DETAIL = (917, 703, 36), (1590, 792, 84)      # the crossing on the map, and the figure that sets it out larger
STAGES = {0: "au Niémen", 54: "à Smolensk", 82: "à Moscou", 155: "à la Bérézina", 157: "la Bérézina passée",
          173: "au Niémen, repassé"}
RULE, TABLE = (84, 252), (2098, 142)                # the rule of widths, and the table with where its columns end
COLUMNS = 2326, 2400, 2480
# How far from its end a river's name is written.
RIVER_NAMES = {"Niémen R.": (14, 14), "Moskowa R.": (-226, -124), "Dniéper R.": (-55, 24), "Bérézina R.": (-55, 24)}
# How far a number is moved, by its men and the day they set out: one across the red along itself, off the black that
# comes back over it, and one beside the black along the band.
MOVED = {(145_000, 54): 14, (140_000, 61): -17, (127_100, 70): 24, (22_000, 5): 48, (422_000, 0): -12,
         (14_000, 164): -52, (20_000, 160): -44}
RULED = "#ff0000"  # ink that a ruling pen drew: the print keeps it apart from what was written by its colour

# `input0` is the wash, `input1` the wash blurred, `input2` what never changes of the ink, `input3` the pencil and
# `input4` the ink of the march. In both inks red is what was ruled and black what was written.
PRINT = """
fn chance(p: vec2<f32>) -> f32 {
    var q = fract(vec3<f32>(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
fn clouds(p: vec2<f32>) -> f32 {
    return noise(p) * 0.5 + noise(p * 2.1 + 7.0) * 0.3 + noise(p * 4.3 + 19.0) * 0.2;
}
// Outside the sheet above 0: it was cut in one go along a rule that gave a little, its corners are worn round, and it
// has a nick wherever a fold comes to the edge.
fn off_sheet(p: vec2<f32>) -> f32 {
    let half = params.size / 2.0 - 15.0;
    let q = abs(p - params.size / 2.0) - half + 5.0;
    var gave = (noise(p * 0.0031) - 0.5) * 5.0 + (noise(p * 0.017 + 9.0) - 0.5) * 1.1;
    for (var fold = 0u; fold < 3u; fold++) {
        let across = (p.x - params.folds[fold].x) / 2.6;
        gave += (3.0 + 4.0 * chance(vec2<f32>(f32(fold), step(params.size.y / 2.0, p.y)))) * exp(-abs(across));
    }
    return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - 5.0 + gave;
}
fn cloth(p: vec2<f32>) -> vec3<f32> {
    let shadow = off_sheet(p - vec2<f32>(3.0, 8.0));
    let weave = 1.0 + 0.22 * (noise(p * vec2<f32>(0.9, 0.12)) + noise(p * vec2<f32>(0.12, 0.9)) - 1.0);
    return params.board.rgb * weave * (0.35 + 0.65 * smoothstep(0.0, 22.0, shadow));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let edge = off_sheet(p);
    if edge > 1.0 { return vec4<f32>(cloth(p), 1.0); }

    // Wove paper: a tooth, a cloudy felt, a browning that comes in from the edges, and a few rusty spots.
    let tooth = noise(p * 0.8) * 0.55 + noise(p * 0.37 + 5.0) * 0.45 - 0.5;
    var light = 1.0 + tooth * 0.045 + (clouds(p * 0.011) - 0.5) * 0.05;
    var density = vec3<f32>(0.02, 0.045, 0.10) * smoothstep(-130.0, 0.0, edge + 90.0 * (clouds(p * 0.006) - 0.5));
    density += vec3<f32>(0.03, 0.08, 0.18) * smoothstep(-20.0, 0.0, edge) * (0.5 + noise(p * 0.02));
    density += vec3<f32>(0.01, 0.03, 0.06) * smoothstep(0.55, 0.75, clouds(p * 0.0042 + 31.0));
    for (var layer = 0.0; layer < 2.0; layer += 1.0) {
        let wide = 90.0 + 150.0 * layer;
        let cell = floor(p / wide);
        let which = chance(cell + layer * 17.0);
        if which > 0.72 {
            let at = (cell + 0.2 + 0.6 * vec2<f32>(chance(cell + 3.1), chance(cell + 8.7))) * wide;
            let reach = 1.2 + 5.0 * chance(cell + 5.5) * chance(cell + 9.5);
            let spot = 1.0 - smoothstep(0.2, 1.0, distance(p, at) / reach + 0.5 * (noise(p * 0.5) - 0.5));
            density += vec3<f32>(0.05, 0.15, 0.28) * spot * (0.35 + 0.5 * chance(cell + 1.7));
        }
    }

    // It was folded to go into a binding: once down the middle, and lightly twice more. What was folded has worn, and has
    // rubbed off some of the ink that lay across it.
    var worn = 0.0;
    for (var fold = 0u; fold < 3u; fold++) {
        let middle = fold == 1u;
        let across = p.x - params.folds[fold].x - 1.5 * (noise(vec2<f32>(p.y * 0.01, f32(fold))) - 0.5);
        light += select(-0.013, 0.038, middle) * sign(across) * exp(-abs(across) / 22.0);
        let crease = noise(vec2<f32>(p.y * 0.05, f32(fold) + 5.0));
        light += select(0.045, 0.06, middle) * exp(-across * across / 1.2) * (0.5 + crease);
        let rubbed = smoothstep(0.30, 0.75, noise(p * vec2<f32>(0.5, 0.22)) + 0.35 * exp(-across * across / 3.0));
        worn = max(worn, exp(-across * across / select(2.6, 5.0, middle)) * (0.25 + 0.75 * rubbed));
    }

    // The wash, laid by hand with a wide brush between lines already printed: streaked, and dark where it dried last.
    let hand = (vec2<f32>(noise(p * 0.03), noise(p * 0.03 + 40.0)) - 0.5) * 2.4;
    let laid = sample(input0, (p + hand) / params.size).a;
    if laid > 0.003 {
        let within = sample(input1, (p + hand) / params.size).a;
        let rim = clamp(1.0 - within, 0.0, 1.0);
        let streak = noise(p * vec2<f32>(0.018, 0.11)) * 0.6 + noise(p * vec2<f32>(0.03, 0.23) + 11.0) * 0.4 - 0.5;
        let pool = clouds(p * 0.013 + 70.0) - 0.5;
        density += params.rouge * laid * (0.92 + 0.75 * rim * rim + 0.24 * streak + 0.36 * pool + 0.5 * tooth)
            * params.live;
    }

    // Graphite rubs off on the tops of the paper's tooth and misses its hollows.
    let lead = sample(input3, uv).a * params.live;
    density += params.graphite * lead * smoothstep(-0.28, 0.16, tooth + 0.35 * (noise(p * 0.05) - 0.5));

    // Greasy ink, off the stone: what was written swells a hair past the pen's line and lies thin in a few places, and what
    // was ruled keeps its edge.
    let creep = (vec2<f32>(noise(p * 0.55), noise(p * 0.55 + 23.0)) - 0.5) * 0.4;
    let stone = sample(input2, (p + creep) / params.size);
    let march = sample(input4, (p + creep) / params.size) * params.live;
    let written = 1.0 - (1.0 - max(stone.a - stone.r, 0.0)) * (1.0 - max(march.a - march.r, 0.0));
    let ruled = 1.0 - (1.0 - sample(input2, uv).r) * (1.0 - sample(input4, uv).r * params.live);
    if max(written, ruled) > 0.003 {
        let slow = 0.5 * (clouds(p * 0.022) - 0.5);
        let thin = slow + smoothstep(0.80, 0.93, noise(p * 0.7 + 3.0)) * 0.36 + 0.26 * (noise(p * 0.85 + 60.0) - 0.4);
        density += params.noir * max(pow(written, 0.9) * (1.0 - thin), ruled * (1.0 - slow)) * (1.0 - 0.75 * worn);
    }
    let color = params.paper.rgb * light * exp(-density) * (1.0 - 0.2 * smoothstep(-1.6, 0.2, edge));
    return vec4<f32>(mix(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), cloth(p), smoothstep(0.0, 1.0, edge)), 1.0);
}
"""


# The sheet and its measures.


def read(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8", newline="") as rows:
        return list(csv.DictReader(rows))


def place(row: dict) -> tuple[float, float]:
    """Where a longitude and a latitude lie on the sheet, pressed a little together from north to south."""
    return across(float(row["lon"])), down(float(row["lat"]))


def across(longitude: float) -> float:
    return 150 + (longitude - 23.6) * 160


def down(latitude: float) -> float:
    return 300 + (56 - latitude) * 232


def cold(reaumur: float) -> float:
    """How far down the graph a temperature stands."""
    return 942 - reaumur * 6.6


def french(men: int) -> str:
    return f"{men:,}".replace(",", ".")


def millimetres(men: int) -> str:
    return f"{men / 10_000:.1f}".replace(".", ",")


def dated(day: float) -> str:
    """A day of the campaign as Minard writes his dates."""
    date = datetime.date(1812, 6, 24) + datetime.timedelta(days=max(0, math.floor(day)))
    return f"{date.day} {MONTHS[date.month]} 1812"


@cache
def set_word(word, size, family, weight, spacing):
    return layout(word, font_family=family, font_size=size, font_weight=weight, letter_spacing=spacing)


def write(pen, words, x, y, size, align="left", family=HAND, weight=400, spacing=0, ink=1.0):
    """A line on its baseline, and the corners of what it covers.

    Every word is as the hand gave it, a hair higher or lower than the last,
    more or less slanted and with more or less ink. A pen cut for small
    letters has less spring in it, so the smaller they are the more its thin
    strokes are thickened.
    """
    words = words.split(" ")
    laid = [set_word(word, size, family, weight, spacing) for word in words]
    gap = size * 0.27
    wide = sum(word.width for word in laid) + gap * (len(laid) - 1)
    x -= wide * {"left": 0, "center": 0.5, "right": 1}[align]
    corners = [(x, y - size * 0.72), (x + wide, y - size * 0.72), (x + wide, y + size * 0.22), (x, y + size * 0.22)]
    for index, (word, line) in enumerate(zip(words, laid)):
        rise, lean, full = np.frombuffer(zlib.crc32(f"{word}{index}{y:.0f}".encode()).to_bytes(4), np.uint8)[:3] / 255 - 0.5
        ink_here = (0, 0, 0, ink * (0.93 + 0.14 * full))
        with pen.state():
            pen.apply((1, 0.012 * lean, -0.05 * lean, 1, x, y + 0.045 * size * rise))
            pen.fill(ink_here)
            pen.text(line, 0, 0)
            pen.no_fill()
            pen.stroke(ink_here)
            pen.stroke_width(max(0.55 - size * 0.011, 0.06))
            pen.text(line, 0, 0)
        x += line.width + gap
    return corners


def rule(pen, width, *ends, share=1.0):
    """A line of the ruling pen through some points, or the first part of it.

    It is pressed a little more and a little less along the way, and leaves a
    blot where it is set down and where it is lifted.
    """
    line = Path.polygon(ends, closed=False)
    long = line.length()
    if share <= 0 or long == 0:
        return
    pen.fill(RULED)
    pressed = np.random.default_rng(int(ends[0][0] * 7 + ends[0][1] * 13)).uniform(0.72, 1.28, 4 + int(long / 110))
    pen.path(brush.ribbon(line, width * pressed, end=share))
    if long > 60:
        for along in 0, long * share:
            pen.circle(*line.point_at_length(along)[:2], width * 0.5 + 0.45)
    pen.fill("black")


def broken(x, top, bottom, covered):
    """The parts of an upright line that are left when it stops short of every name and number that is in its way."""
    gaps = []
    for corners in covered:
        crossed = [upper + (lower - upper) * (x - left) / (right - left)
                   for (left, upper), (right, lower) in pairwise([*corners, corners[0]])
                   if left != right and min(left, right) <= x <= max(left, right)]
        if crossed:
            gaps.append((min(crossed) - 4, max(crossed) + 4))
    start = top
    for gap_top, gap_bottom in sorted(gaps):
        if gap_top > start + 6:
            yield start, min(gap_top, bottom)
        start = max(start, gap_bottom)
        if start >= bottom:
            return
    yield start, bottom


# The band.


class Zone:
    """One part of the army as a band: each leg from one station to the next as wide as the men it carried on.

    `brush.ribbon` goes round a corner in an arc and swells from one width to
    the next. Here both legs at a station end on the line that halves the
    angle between them, so the band turns in a corner and narrows in a step.
    """

    def __init__(self, name: str, rows: list[dict]):
        self.black = name.startswith("retreat")
        self.stations = np.array([place(row) for row in rows])
        self.days = [float(row["day"]) for row in rows]
        self.men = [int(row["men"]) for row in rows]
        ways = np.diff(self.stations, axis=0)
        self.lengths = np.hypot(*ways.T)
        self.ways = ways / self.lengths[:, None]
        normals = np.stack([-self.ways[:, 1], self.ways[:, 0]], 1)
        halving = np.vstack([normals[:1], normals[1:] + normals[:-1], normals[-1:]])
        halving /= np.hypot(*halving.T)[:, None]
        # Along the halving line a corner is further out than across the leg, by the cosine of half the turn.
        half_turn = np.einsum("ij,ij->i", halving, np.vstack([normals, normals[-1:]]))
        self.mitres = halving / np.maximum(half_turn, 0.35)[:, None]
        self.legs = [self.leg(index) for index in range(len(ways))]
        self.margins = [self.leg(index, more=3) for index in range(len(ways))]

    def leg(self, index: int, more: float = 0, share: float = 1):
        """The four corners of a leg, or of the first part of it, cut off square."""
        half = self.men[index] * MEN / 2 + more
        start, end, way = self.stations[index], self.stations[index + 1], self.ways[index]
        sides = []
        for side in (1, -1):
            begun, ended = start + self.mitres[index] * half * side, end + self.mitres[index + 1] * half * side
            reached = (self.lengths[index] * share - (begun - start) @ way) / ((ended - begun) @ way)
            sides.append((begun, begun + (ended - begun) * (motion.clamp(reached) if share < 1 else 1)))
        (left, left_end), (right, right_end) = sides
        return [left, left_end, right_end, right]

    def until(self, day: float, more: float = 0):
        """The legs behind the head of the column on a day."""
        index = bisect_right(self.days, day) - 1
        if index < 0:
            return []
        done = (self.margins if more else self.legs)[:index]
        if index < len(self.legs) and day > self.days[index]:
            share = (day - self.days[index]) / (self.days[index + 1] - self.days[index])
            done = [*done, self.leg(index, more, share)]
        return done

    def axis(self, day: float):
        """The line through the stations as far as a day."""
        head = [np.interp(day, self.days, line) for line in self.stations.T]
        return [*self.stations[:bisect_right(self.days, day)], head]

    def strengths(self):
        """Every number of men once, in the longest leg that has it: across a red band, and beside a black one."""
        legs = range(len(self.legs))
        for men, run in groupby(legs, key=lambda index: self.men[index]):
            index = max(run, key=lambda index: self.lengths[index])
            way_x, way_y = self.ways[index]
            turn = math.atan2(way_y, way_x) - math.pi / 2
            turn += math.pi if turn < math.radians(-125) else -math.pi if turn > math.radians(55) else 0
            upright = turn > -math.pi / 4              # so a number that lies across, beside a leg that stands
            moved = MOVED.get((men, int(self.days[index])), 0)
            beside = (men * MEN / 2 + 43) * (1 if upright else -1) if self.black else moved
            along = self.lengths[index] * (0.68 if self.black and upright else 0.5) + (moved if self.black else 0)
            x, y = self.stations[index] + self.ways[index] * along
            x, y = x + math.cos(turn) * beside, y + math.sin(turn) * beside
            if self.black and self.lengths[index] < men * MEN and index == 0:
                # The first leg out of Moscow is shorter than it is wide: its number stands before it.
                x, y, turn = self.stations[0][0] + 52, self.stations[0][1], 0
            yield french(men), x, y, turn, (self.days[index] + self.days[index + 1]) / 2


# What is on the stone and never changes.


def heading(pen):
    middle = WIDTH / 2
    write(pen, "Carte Figurative des pertes successives en hommes de l’Armée Française dans la campagne de Russie "
               "1812–1813.", middle, 108, 47, "center", weight=700)
    write(pen, "Dressée par M. Minard, Inspecteur Général des Ponts et Chaussées en retraite.", middle - 130, 146,
          25, "center")
    write(pen, "Paris, le 20 Novembre 1869.", middle + 550, 146, 25, "center")
    rows = [row["text"].replace("'", "’") for row in read("legend.csv")]
    top = 178
    for words in " ".join(rows[:3]), " ".join(rows[3:]):
        lines = layout(words, width=1420, text_wrap="pretty", font_family=HAND, font_size=21)
        for line in lines.lines:
            write(pen, words[line.start:line.end].strip(), middle, top, 21, "center")
            top += 24


def rivers():
    """Each river with its name: a line that wanders as water does and widens to its mouth, which the name is by."""
    for name, rows in groupby(read("rivers.csv"), key=lambda row: row["river"]):
        points = [place(row) for row in rows]
        if name in ("Niémen R.", "Dniéper R."):
            points.reverse()                          # these two are listed from the mouth up
        course = Path()
        course.move_to(*points[0])
        for (x, y), (next_x, next_y) in pairwise(points[1:]):
            course.quadratic_curve_to(x, y, (x + next_x) / 2, (y + next_y) / 2)
        course.line_to(*points[-1])
        yield name, brush.ribbon(paths.displace(course, wandering(course.length(), int(points[0][0])), step=1),
                                 (0.5, 0.6, 0.75, 1.1, 2.1)), points[-1]


def wandering(length, seed):
    """How far a river is off its course along the way: bends of every size one after another, and straight reaches."""
    chance, side, bends = np.random.default_rng(seed), 1, []
    while sum(map(len, bends)) < length + 20:
        if chance.random() < 0.28:
            bends.append(np.zeros(int(chance.uniform(20, 60))))
        else:
            long = int(8 + 38 * chance.random() ** 1.7)
            bends.append(side * long * chance.uniform(0.14, 0.32) * np.sin(np.linspace(0, math.pi, long, endpoint=False)))
            side = -side
    smooth = np.convolve(np.concatenate(bends), np.hanning(9) / np.hanning(9).sum(), "same")
    return lambda along: float(np.interp(along, np.arange(len(smooth)), smooth))


def map_of_places(pen):
    """The rivers and the places with their names; answers what the names cover."""
    covered = []
    for name, water, (x, y) in rivers():
        pen.path(water)
        away_x, away_y = RIVER_NAMES[name]
        covered.append(write(pen, name, x + away_x, y + away_y, 21))
    for row in read("cities.csv"):
        name, (x, y) = row["name"], place(row)
        pen.circle(x, y, 2.4)
        x, y = x + float(row["dx"]), y + float(row["dy"])
        if name == "Moscou":
            covered.append(write(pen, name.upper(), x, y, 29, family=CAPITALS, spacing=7))
        elif name == "Malo-jarosewli":
            covered += write(pen, "Malo-", x, y, 25), write(pen, "jarosewli", x + 8, y + 22, 25)
        else:
            covered.append(write(pen, name, x, y, 25))
    return covered


def scale_of_leagues(pen):
    """Fifty leagues, by one and by five as far as they are needed; answers what it covers."""
    x, y = 1888, 702
    end = x + 50 * LEAGUE
    write(pen, "Lieues communes de France", x, y - 20, 21)
    write(pen, "(Carte de M. de Fezensac)", end, y - 20, 18, "right")
    rule(pen, 1.0, (x, y), (end, y))
    rule(pen, 0.5, (x, y + 4), (end, y + 4))
    for leagues in *range(6), *range(10, 26, 5), 50:
        at = x + leagues * LEAGUE
        rule(pen, 0.8, (at, y - (8 if leagues % 5 == 0 else 4)), (at, y + 4))
        if leagues % 5 == 0:
            write(pen, str(leagues), at, y + 22, 18, "center")
    return [[(x - 6, y - 38), (end + 6, y - 38), (end + 6, y + 26), (x - 6, y + 26)]]


def graph(pen):
    """The lines of the graph, in Réaumur on the right and centigrade on the left; answers what its name covers."""
    left, right = across(24.4), 2432
    caption = 300, 905
    covered = [write(pen, "TABLEAU GRAPHIQUE", *caption, 18, family=CAPITALS, spacing=1.6),
               write(pen, "de la température en degrés du thermomètre de Réaumur au dessous de zéro.", caption[0] + 252,
                     caption[1], 25)]
    for degrees in range(0, 31, 5):
        y = cold(-degrees)
        rule(pen, 0.45 if degrees % 10 else 0.8, (left, y), (right, y))
        write(pen, str(degrees) if degrees else "Zéro", right + 10, y + 5, 17)
        write(pen, f"{degrees * 1.25:g}".replace(".", ","), left - 8, y + 5, 16, "right")
    write(pen, "Réaumur", right + 10, cold(0) - 18, 15)
    write(pen, "centigr.", left - 8, cold(0) - 18, 15, "right")
    write(pen, "7bre Septembre,  8bre Octobre,  9bre Novembre,  Xbre Décembre.", right, cold(-30) + 32, 16, "right")
    for line, words in enumerate(("Les Cosaques", "passent au galop", "le Niémen gelé.")):
        write(pen, words, 68, cold(-26) - 20 + line * 20, 18)
    return covered


def rule_of_widths(pen):
    """A rule in millimetres of the sheet, which the band of the day is laid against."""
    x, y = RULE
    for mark in range(43):
        long = 13 if mark % 10 == 0 else 9 if mark % 5 == 0 else 5
        rule(pen, 0.8 if mark % 5 == 0 else 0.5, (x + mark * MILLIMETRE, y), (x + mark * MILLIMETRE, y + long))
        if mark % 10 == 0:
            write(pen, str(mark), x + mark * MILLIMETRE, y + 29, 16, "center")
    rule(pen, 1, (x, y), (x + 42 * MILLIMETRE, y))
    write(pen, "millimètres", x + 42 * MILLIMETRE + 12, y + 12, 17)


def head_of_table(pen):
    x, y = TABLE
    for words, right in ("hommes", COLUMNS[0]), ("millim.", COLUMNS[1]), ("sur cent", COLUMNS[2]):
        write(pen, words, right, y, 16, "right")
    write(pen, "Restent en tout", x, y, 16)
    rule(pen, 0.7, (x, y + 6), (COLUMNS[2], y + 6))


def stone():
    """All the ink that is there before the first day, and what of it a line may not cross."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    pen.fill("black")
    for inset, width in (38, 2), (45, 0.6):
        right, bottom = WIDTH - inset, HEIGHT - inset
        for ends in (((inset, inset), (right, inset)), ((right, inset), (right, bottom)),
                     ((inset, bottom), (right, bottom)), ((inset, inset), (inset, bottom))):
            rule(pen, width, *ends)
    for part in heading, rule_of_widths, head_of_table:
        part(pen)
    covered = map_of_places(pen) + scale_of_leagues(pen) + graph(pen)
    write(pen, "Autog. par Regnier, 8. Pas. Sᵗᵉ Marie Sᵗ Gᵃᵉᵐ à Paris.", 60, HEIGHT - 22, 15)
    write(pen, "Imp. Lith. Regnier et Dourdet", WIDTH - 60, HEIGHT - 22, 15, "right")
    return pen, covered


def crossing(zone: Zone):
    """The Berezina: a ring on the map, and the same place larger, the band hatched on its axis, with a note."""
    pen = Graphics(WIDTH, HEIGHT)
    (ring_x, ring_y, ring), (x, y, radius) = RING, DETAIL
    larger = radius / ring
    pen.no_fill()
    pen.stroke(RULED)
    pen.stroke_width(1)
    pen.circle(ring_x, ring_y, ring)
    pen.circle(x, y, radius)
    pen.stroke_width(0.5)
    pen.circle(x, y, radius + 4)
    enlarge = (larger, 0, 0, larger, x - ring_x * larger, y - ring_y * larger)

    def enlarged(point):
        return x + (point[0] - ring_x) * larger, y + (point[1] - ring_y) * larger

    with pen.layer(clip=shapes.circle(radius=radius - 1, x=x, y=y)):
        water = next(water for name, water, mouth in rivers() if name.startswith("Bérézina"))
        pen.stroke_width(0.6)
        pen.path(water.transformed(enlarge))
        area = paths.union(*(Path.polygon([enlarged(corner) for corner in leg]) for leg in zone.legs[:3]))
        pen.stroke_width(0.55)
        pen.path(brush.hatch(area, 4.2, angle="-60deg"))
        pen.stroke_width(1.3)
        pen.path(area)
        pen.stroke_width(0.8)
        pen.stroke_dasharray([12, 3, 2, 3])
        pen.path(Path.polygon([enlarged(point) for point in zone.stations], closed=False))
        pen.stroke_dasharray([])
        for station, mitre, men in zip(zone.stations, zone.mitres, zone.men):
            half = mitre * (men * MEN / 2 + 5)
            pen.line(*enlarged(station - half), *enlarged(station + half))
    note_x, note_y = x + radius + 22, y - 18
    arrive, pass_over = zone.men[1:3]
    pen.no_stroke()
    pen.fill("black")
    for at_x, at_y in (ring_x + ring - 2, ring_y - 24), (x - radius - 2, y - radius + 18):
        write(pen, "A", at_x, at_y, 17, family=CAPITALS)
    write(pen, "Passage de la Bérézina", note_x, note_y, 32)
    write(pen, "du 26 au 28 9bre 1812.", note_x, note_y + 28, 20)
    write(pen, f"{french(arrive)} hommes y arrivent, {french(pass_over)} la passent:", note_x, note_y + 53, 20)
    write(pen, f"la zône tombe de {millimetres(arrive)} à {millimetres(pass_over)} millimètres.", note_x,
          note_y + 76, 20)
    return pen


# What the days bring.


@sketch(size=(WIDTH, HEIGHT), capture_at=33, duration=LOOP, tags=("data", "history"))
class Minard1869:
    def setup(self):
        groups = groupby(read("march.csv"), key=lambda row: row["group"])
        parts = {name: Zone(name, list(rows)) for name, rows in groups}
        self.red = [zone for zone in parts.values() if not zone.black]
        self.black = [zone for zone in parts.values() if zone.black]
        self.main = [parts[name] for name in ("advance trunk", "retreat east", "retreat west")]
        self.apart = [(parts["advance polotzk"], parts["retreat polotzk"]), (parts["advance north"], parts["retreat north"])]
        self.outline = paths.union(*(Path.polygon(leg) for zone in self.red for leg in zone.legs))
        self.strengths = [number for zone in parts.values() for number in zone.strengths()]
        back = np.vstack([zone.stations for zone in self.main[1:]])[::-1]
        self.readings = [(row["label"], x, np.interp(x, *back.T), cold(float(row["reaumur"])), float(row["day"]))
                         for row in read("temperatures.csv") for x in [across(float(row["lon"]))]]
        self.stone, covered = stone()
        for words, x, y, turn, _ in self.strengths:
            along, tall = np.array((math.cos(turn), math.sin(turn))), np.array((-math.sin(turn), math.cos(turn)))
            wide = set_word(words, STRENGTH, HAND, 400, 0).width / 2
            covered.append([(x, y) + along * wide * right + tall * 11 * low
                            for right, low in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        self.hung = [list(broken(x, hung, y, covered)) for _, x, hung, y, _ in self.readings]
        self.crossing = crossing(parts["retreat west"])
        self.wash, self.pencil, self.march = (Graphics(WIDTH, HEIGHT) for _ in range(3))
        self.shown = self.planned = None

    def draw(self):
        seconds = self.context.clock.time % LOOP
        day, planned = CAMPAIGN(seconds), PENCIL(seconds)
        if planned != self.planned:
            self.planned = planned
            self.set_out(self.pencil, planned)
        if day != self.shown:
            self.shown = day
            self.lay(self.wash, day)
            self.ink(self.march, day)
        return shader(PRINT, self.wash, stack(self.wash).blurred(5), self.stone, self.pencil, self.march,
                      size=(WIDTH, HEIGHT), live=1 - motion.clamp((seconds - FADE) / (LOOP - FADE)), board=BOARD,
                      paper=PAPER, rouge=ROUGE, noir=NOIR, graphite=GRAPHITE, folds=[(fold,) for fold in FOLDS])

    def men(self, day: float) -> int:
        """All the men the army has on a day: those at its head, and those of every part that is out on its own."""
        day, last = max(day, 0), self.main[-1].days[-1]
        started = [zone for zone in self.main if zone.days[0] <= day][-1:]
        for part in self.apart:
            # A part has the strength it was left with until it is back with the others.
            if part[0].days[0] <= day and (day < part[-1].days[-1] or part[-1].days[-1] == last):
                started += [zone for zone in part if zone.days[0] <= day][-1:]
        return sum(zone.men[bisect_right(zone.days, day) - 1] for zone in started)

    def set_out(self, pen, day: float):
        """The pencil: the axis from station to station, and across each the width of the men who go on from it."""
        pen.clear()
        pen.no_fill()
        pen.stroke("black")
        for zone in self.red + self.black:
            if day < zone.days[0]:
                continue
            pen.stroke_width(0.9)
            pen.path(Path.polygon(zone.axis(day), closed=False))
            for station, mitre, men, reached in zip(zone.stations, zone.mitres, zone.men, zone.days):
                if reached <= day:
                    half = mitre * (men * MEN / 2 + 8)
                    pen.line(*(station - half), *(station + half))

    def lay(self, pen, day: float):
        """The wash, and a stroke of it as long as the band is wide, against the rule."""
        pen.clear()
        pen.no_stroke()
        pen.fill("black")
        legs = [leg for zone in self.red for leg in zone.until(day)]
        if legs:
            pen.path(Path.polygons(legs))
        if day < self.main[1].days[0]:
            pen.rect(RULE[0], RULE[1] - 15, self.men(day) * MEN, 13)

    def ink(self, pen, day: float):
        """The outline of the red as far as it has come, the black, the numbers, the cold and the words of the day."""
        pen.clear()
        margins = [leg for zone in self.red for leg in zone.until(day, more=3)]
        if margins:
            pen.no_fill()
            pen.stroke(RULED)
            pen.stroke_width(0.8)
            with pen.layer(clip=Path.polygons(margins)):
                pen.path(self.outline)
        pen.no_stroke()
        pen.fill("black")
        legs = [leg for zone in self.black for leg in zone.until(day)]
        if legs:
            pen.path(Path.polygons(legs))
        for words, x, y, turn, passed in self.strengths:
            if day > passed:
                with pen.state():
                    pen.translate(x, y)
                    pen.rotate(turn)
                    write(pen, words, 0, 7, STRENGTH, "center", ink=motion.clamp((day - passed) / 2))
        self.thermometer(pen, day)
        if day > BEREZINA:
            with pen.layer(opacity=motion.clamp((day - BEREZINA) / 3)):
                pen.draw(self.crossing)
        self.almanac(pen, day)

    def thermometer(self, pen, day: float):
        """The curve as the readings come in, each hung from the retreat. A reading at zero stands above the line."""
        east = cold(0)
        for (words, x, hung, y, taken), parts in zip(self.readings, self.hung):
            if day > taken - 1:
                fallen = hung + (y - hung) * motion.clamp((day - taken + 1) / 3)
                for top, bottom in parts:
                    rule(pen, 0.55, (x, top), (x, bottom), share=min((fallen - top) / (bottom - top), 1))
                ink = motion.clamp((day - taken - 1) / 2)
                if y == cold(0):
                    write(pen, words, x - 10, y - 8, 20, "right", ink=ink)
                else:                                 # over the curve where that falls away to the east
                    write(pen, words, x + 8, y - 9 if east > y else y + 20, 20, ink=ink)
            east = y
        for (_, x, _, y, taken), (_, next_x, _, next_y, next_taken) in pairwise(self.readings):
            if day > taken:
                rule(pen, 1.8, (x, y), (next_x, next_y), share=min((day - taken) / (next_taken - taken), 1))

    def almanac(self, pen, day: float):
        """The date, the men there are and the band they would make, and the table as far as it is filled."""
        x, y = RULE
        men = self.men(day)
        write(pen, dated(day), x - 6, y - 76, 41)
        write(pen, f"{french(men)} hommes en tout, {millimetres(men)} mill.", x - 4, y - 33, 25)
        if day >= self.main[1].days[0]:
            pen.rect(x, y - 15, men * MEN, 13)
        for line, (reached, words) in enumerate(STAGES.items()):
            if day >= reached:
                left = self.men(reached)
                y = TABLE[1] + 25 + line * 20.5
                write(pen, words, TABLE[0], y, 20)
                for number, right in zip((french(left), millimetres(left), f"{100 * left / self.men(0):.0f}"), COLUMNS):
                    write(pen, number, right, y, 20, "right")
