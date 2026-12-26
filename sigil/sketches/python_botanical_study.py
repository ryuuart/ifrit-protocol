"""A botanical painter's field sheet: a sprig drawn in pencil, noted in numbers, and painted from the numbers in thin colour.

A painter who could carry no colours drew in pencil, and wrote at every part the number of its colour on a card painted at
home. Here that is done. A number is a cake and how strong it is: 127 is cake 1, 27 parts in a hundred, and on the card a
pencil tick stands at every strength that the sheet asks for. The dividers take a leaf, the sprig is drawn, the branch is laid
in with charcoal, the numbers are written, the card is mixed, and then the leaves are painted from their numbers: edit one and
both the figure and the leaf are another.

Seven leaves are wet and have three numbers, for the light half, for the half in shade and for the colour let in at the tip.
A wash goes on from foot to tip, a second colour is let into it while it is wet, and once it is dry a second wash over the half
in shade brings that up to its number. Three are dry and have two: a nearly dry stick of colour is drawn across, and touches
only the hills of the paper. The leaves at the foot show each stage alone.

Colour is what light it takes away, so where two washes lie over one another they are their sum: the berries are seen through
to the leaves behind them, and the pencil through everything.

EDIT THESE FIRST
  LEAVES: where each leaf leaves the branch, its size, the way it points, how far it bows, and its numbers.
  CAKES: the colours, and how coarsely each is ground.
  BRANCH: the way of the charcoal, and how hard it is pressed.
  STATIONS: where the side veins leave the midrib.
  DROPS: where a drop of water fell on a wash.
  MAKING, STANDS: how many seconds the sheet takes to make, and how long it then stands.
  HAND: the letters, each as the strokes of a pen.
"""

from dataclasses import dataclass, replace
from math import cos, hypot, log, pi, sin, tau

import numpy as np

from sigil import Graphics, Path, brush, shapes, sketch, use_time
from sigil.compositor import shader
from sigil.elements import canvas

WIDTH, HEIGHT = 1100, 780
MILLIMETRE = 2.0                                    # units to one, so that the sheet is 550 by 390 and the sprig as large as life
MAKING, STANDS, FADES = 40.0, 24.0, 2.0
DRYING = 2.6

# A leaf: where it leaves the branch, how long it is, how broad from its midrib, the way it points, how far it bows, and its
# numbers: of the light half, the half in shade and, where it is wet, what is let in at the tip.
LEAVES = [
    ((286, 626), 184, 48, -2.45, -0.10, (127, 143, 424)),
    ((354, 584), 196, 54, 0.34, 0.13, (224, 238)),
    ((434, 536), 205, 57, -2.48, 0.09, (324, 338, 218)),
    ((503, 487), 192, 51, 0.12, -0.11, (438, 457, 226)),
    ((584, 431), 211, 61, -2.57, -0.08, (528, 542)),
    ((650, 373), 185, 47, -0.06, 0.12, (125, 140, 322)),
    ((720, 310), 180, 50, -2.62, 0.10, (232, 249, 430)),
    ((779, 248), 157, 43, -0.46, -0.08, (322, 336)),
    ((829, 190), 139, 39, -2.68, 0.06, (440, 458, 528)),
    ((865, 147), 115, 33, -0.63, -0.06, (534, 552, 424)),
]
# The cakes of colour, five for the leaves and one for the fruit: a name, the colour at its strongest, and how coarse it is
# ground, which is how it settles in the hollows of the paper.
CAKES = [
    ("SAP GREEN", (0.10, 0.31, 0.17), 0.4), ("GREEN BICE", (0.20, 0.47, 0.31), 0.9), ("VERDIGRIS", (0.05, 0.40, 0.42), 0.6),
    ("YELLOW LAKE", (0.47, 0.53, 0.13), 0.2), ("RAW SIENNA", (0.73, 0.42, 0.10), 0.7), ("CARMINE", (0.74, 0.12, 0.10), 0.3),
]
FRUIT = 634                                         # the number of the berries
# Where the charcoal goes, and how hard it is pressed there.
BRANCH = [(145, 718, 0.24), (292, 624, 1), (452, 526, 0.72), (624, 407, 0.96), (778, 258, 0.54), (906, 102, 0.10)]
BERRIES = [(903, 111), (936, 128), (918, 151), (957, 160), (888, 166), (934, 190), (971, 119)]
CUT = (468, 140, 43)                                # the middle and the radius of the fruit that is cut across
FLESH, SKIN, STONE = 616, 640, 552                  # and its numbers
CARD = (892, 104, 16)                               # where the card's colours begin, how wide each is and how tall
# How far along the blade each pair of side veins leaves the midrib.
STATIONS = [0.14 + 0.12 * index for index in range(7)]
# A place and a size. On a wash that is nearly dry a drop drives the colour before it, and at the edge it runs over the line.
DROPS = [(196, 578, 21), (147, 512, 9), (391, 478, 17), (590, 510, 19), (692, 512, 8), (760, 402, 20), (833, 364, 11),
         (639, 254, 23), (780, 158, 12), (919, 156, 8), (935, 185, 10)]

# How the paper takes colour. Its hills and hollows are finer than what a wash does over them.
PAPER = """
fn tooth(at: vec2<f32>) -> f32 {
    let turned = vec2<f32>(0.8 * at.x - 0.6 * at.y, 0.6 * at.x + 0.8 * at.y);
    return noise(turned * 0.8) * 0.5 + noise(turned * 1.7 + 7.0) * 0.32 + noise(at * 0.37 + 3.0) * 0.18;
}
fn hills(at: vec2<f32>) -> f32 {
    return 0.6 * noise(vec2<f32>(0.8 * at.x - 0.6 * at.y, 0.6 * at.x + 0.8 * at.y) * 1.9) + 0.4 * noise(at * 1.05 + 5.0);
}
"""

# What is wet. Every wash is an outline, a colour where the brush began and another where it ended, and the second it began.
# How far inside the outline a place is says the rest: that is all an edge that dries dark goes by.
WASH = """
fn inside(wash: u32, at: vec2<f32>) -> f32 {
    let first = wash * u32(params.points);
    var before = params.outlines[first + u32(params.points) - 1u].xy;
    var nearest = 1e9;
    var within = false;
    for (var index = first; index < first + u32(params.points); index++) {
        let after = params.outlines[index].xy;
        let line = after - before;
        let away = at - before;
        let apart = away - line * clamp(dot(away, line) / max(dot(line, line), 1e-6), 0.0, 1.0);
        nearest = min(nearest, dot(apart, apart));
        if (before.y <= at.y) != (after.y <= at.y) && (away.y * line.x / line.y > away.x) { within = !within; }
        before = after;
    }
    return select(-sqrt(nearest), sqrt(nearest), within);
}

struct Wet { colour: vec3<f32>, water: f32 }

fn washed(wash: u32, at: vec2<f32>) -> Wet {
    let box = params.boxes[wash];
    if any(at < box.xy - 12.0) || any(at > box.zw + 12.0) { return Wet(vec3<f32>(0.0), 0.0); }
    let when = params.times[wash];                       // when it begins, how long it takes, and how unevenly colours meet
    let seed = f32(wash);
    let run = params.runs[wash];
    let u = dot(at - run.xy, run.zw - run.xy) / dot(run.zw - run.xy, run.zw - run.xy);
    let age = params.now - when.x - when.y * (u + 0.12 * noise(at / 9.0 + seed));
    let dried = smoothstep(params.drying * 0.3, params.drying, age);
    if age <= 0.0 { return Wet(vec3<f32>(0.0), 0.0); }

    // The hand keeps to the pencil line only nearly.
    var front = inside(wash, at) + (noise(at / 6.0 + seed * 7.0) - 0.5) * 1.2 + (noise(at / 27.0 + seed * 13.0) - 0.5) * 2.6;
    var driven = 0.0;
    for (var index = 0u; index < params.drops_count; index++) {
        let drop = params.drops[index];
        let far = length(at - drop.xy);
        if far < drop.z * 2.5 {
            front += drop.z * exp(-far * far / (drop.z * drop.z * 1.6)) * (0.1 + 0.8 * noise(at / 9.0 + 5.0)) * dried;
            // Inside the drop the colour is thinned, and all that is driven out stands in a crinkled line at its rim.
            let rim = drop.z * (0.75 + 0.5 * noise(at / 8.0 + 3.0) + 0.16 * noise(at / 2.3)) - far;
            driven += (0.7 * exp(-abs(rim) / 0.8) - 0.32 * smoothstep(0.0, drop.z * 0.6, rim)) * dried;
        }
    }
    if front < -0.6 { return Wet(vec3<f32>(0.0), 0.0); }

    // It goes on level. Then water runs to the edge and takes colour along, and what is coarse sinks into the hollows.
    let rim = 0.5 * exp(-max(front, 0.0) / 0.8) + 0.16 * exp(-max(front, 0.0) / 5.0);
    let cloud = 0.34 * (noise(at / 23.0 + seed) - 0.5) + 0.22 * (noise(at / 8.0 + 11.0) - 0.5);
    let grain = (0.3 + 1.1 * params.first[wash].w) * (0.5 - tooth(at));
    let level = mix(1.0, max(1.0 + rim + cloud + grain + driven, 0.0), dried)
              * smoothstep(-0.5, 0.5, front) * min(age * 8.0, 1.0);

    // The second colour comes to meet the first from the far end.
    let from_far = params.last[wash].w;
    let met = clamp((u - from_far + when.z * (noise(at / 17.0 + seed) - 0.5)) / (1.0 - from_far), 0.0, 1.0);
    return Wet(mix(params.first[wash].rgb, params.last[wash].rgb, met) * level, step(0.0, front) * (1.0 - dried));
}
"""

# The sheet. What a point drew, and the dry stick, come as two drawings, and in each the colour of a mark is no colour but what
# is known of it, the second it was made first of all, so that one drawing holds the whole making. A drawing has eight bits a
# channel, multiplied by how much is covered, so where a mark covers next to nothing its second cannot be read: such a trace
# would come at any time, and is cut off.
SHEET = """
fn come(mark: vec4<f32>) -> f32 {
    let second = mark.r / max(mark.a, 0.004) * params.making;
    return clamp((params.now - second) * 6.0, 0.0, 1.0) * smoothstep(0.03, 0.12, mark.a);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let edge = min(min(at.x, params.size.x - at.x), min(at.y, params.size.y - at.y)) - params.margin;
    let deckle = edge + 2.4 * (noise(at / 17.0) - 0.5) + 0.8 * (noise(at / 3.1) - 0.5);
    if deckle < 0.0 { return vec4<f32>(params.mount.rgb * (1.0 - 0.28 * exp(deckle / 2.6)), 1.0); }
    let slope = tooth(at) - tooth(at + vec2<f32>(0.7, 0.9));
    var sheet = params.paper.rgb * (1.0 + 0.05 * slope + 0.012 * (noise(at / 70.0) - 0.5)) * (1.0 - 0.04 * exp(-deckle / 2.0));

    // Colour is what it takes away of the light, and one over another take away both.
    var taken = vec3<f32>(0.0);
    var water = 0.0;
    for (var wash = 0u; wash < params.times_count; wash++) {
        let one = washed(wash, at);
        taken += one.colour;
        water = max(water, one.water);
    }
    // A damp brush lifts colour out along the veins.
    let lifted = sample(input2, uv);
    taken *= 1.0 - 0.55 * lifted.a * come(lifted);

    // The stick leaves colour on the hills alone, and on more of them the harder it is pressed. A hill has the more for it, so
    // that the paper has on the whole what the number says.
    let dry = sample(input1, uv);
    let stick = params.cakes[u32(round(dry.g / max(dry.a, 0.004) * 16.0)) % params.cakes_count].rgb;
    let touched = smoothstep(0.62 - 0.45 * dry.a, 0.86 - 0.45 * dry.a, hills(at));
    taken += stick * dry.b / max(dry.a, 0.004) * 2.1 * touched * come(dry);

    let drawn = sample(input0, uv);
    let share = drawn.gb / max(drawn.a, 0.004);          // how far it is ink, and how far charcoal; the rest is lead
    let held = mix(0.4 + 0.9 * smoothstep(0.3, 0.6, tooth(at)), 0.9, share.x);
    let point = mix(mix(params.lead.rgb, params.ink.rgb, share.x), params.charcoal.rgb, share.y);
    taken += point * drawn.a * held * come(drawn);

    sheet *= exp(-taken);
    // Standing water gives back the window.
    let swell = noise(at / 33.0 + 2.0) - noise((at + 5.0) / 33.0 + 2.0);
    sheet += 0.12 * water * smoothstep(0.56, 0.74, noise(at * vec2<f32>(0.03, 0.07) + 9.0) + 0.12 * swell);
    return vec4<f32>(sheet, 1.0);
}
"""


# The colours, and the washes that are painted from their numbers.


def taken(cake, strength=100):
    """What a cake takes of red, green and blue light, at a strength in hundredths."""
    return [-log(part) * strength / 100 for part in CAKES[cake][1]]


def read(number):
    """The cake that a number says, counted from 0 as its row is, and its strength in hundredths."""
    return number // 100 - 1, number % 100


POINTS = 64                                         # to every outline, so that a program finds the first of any


class Washes:
    """The rows of numbers that the program paints from, one of each to a wash."""

    def __init__(self):
        self.outlines, self.boxes, self.runs, self.first, self.last, self.times = [], [], [], [], [], []

    def add(self, outline, run, first, begins, last=None, takes=1.0, met=1.0, ragged=0.0):
        """A wash inside an outline, laid along ``run`` in the number ``first``, with ``last`` let in from ``met`` on."""
        points = np.asarray(outline, float)
        points = np.vstack([points, points[:1]])
        along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
        places = np.arange(POINTS) / POINTS * along[-1]
        ring = np.stack([np.interp(places, along, side) for side in points.T], 1)
        self.outlines.extend(ring)
        self.boxes.append((*ring.min(0), *ring.max(0)))
        self.runs.append((*run[0], *run[1]))
        self.first.append((*taken(*read(first)), CAKES[read(first)[0]][2]))
        self.last.append((*taken(*read(first if last is None else last)), min(met, 0.99)))
        self.times.append((begins, takes, ragged))


# A leaf, on its own axes.


@dataclass(frozen=True)
class Leaf:
    """A blade on its own axes: ``along`` it from 0 at its foot to 1 at its tip, and ``out`` from its midrib to its margin."""

    base: tuple
    length: float
    width: float
    angle: float
    bend: float
    numbers: tuple
    index: int
    begins: float
    stalk: float = 0.11
    lean: float = 0.10

    @property
    def dry(self):
        return len(self.numbers) == 2

    @property
    def lit(self):
        """The half that is turned to the light, which comes over the left shoulder: 1 or -1."""
        return 1 if -sin(self.angle) * 0.5 + cos(self.angle) * 0.85 > 0 else -1

    def at(self, along, out=0.0, side=1):
        """A place on the sheet for each place on the blade."""
        along, out = np.broadcast_arrays(np.asarray(along, float), out)
        within = np.clip(along, 0, 1)
        form = within ** 0.75 * (1 - within) ** 1.05 / 0.2885
        wave = 1 + 0.03 * np.sin(within * 11 + self.index * 2.4 + side) + 0.016 * np.sin(within * 29 + self.index * 5 + side)
        breadth = self.width * form * (1 + side * self.lean * np.sin(pi * within)) * wave
        share = self.stalk + (1 - self.stalk) * along
        across = np.sin(pi * np.clip(share, 0, 1)) * self.bend * self.length + side * out * breadth
        axis, normal = np.array([cos(self.angle), sin(self.angle)]), np.array([-sin(self.angle), cos(self.angle)])
        return self.base + share[..., None] * self.length * axis + across[..., None] * normal

    def margin(self, side, out=1.0, start=0.0, end=1.0):
        return self.at(np.linspace(start, end, 48), out, side)

    @property
    def outline(self):
        return np.vstack([self.margin(1), self.margin(-1)[::-1]])

    @property
    def shaded(self):
        """The half in shade, from close by the midrib to close by the margin."""
        return np.vstack([self.margin(-self.lit, 0.97, 0.02, 0.96), self.margin(-self.lit, 0.03, 0.02, 0.96)[::-1]])

    @property
    def midrib(self):
        return self.at(np.linspace(-self.stalk / (1 - self.stalk), 1, 40))

    def vein(self, station, side, end=0.93):
        """A side vein leaves the midrib at a station, and leans over toward the tip as it goes out."""
        out = np.linspace(0, end, 12)
        rise = 0.3 * (0.6 * out + 0.4 * out ** 3)
        return self.at((station + 0.015 * side + rise) / (1 + rise), out, side)


# The hand that letters the sheet, in the capitals of a drawing office: every letter as the strokes a pen makes, upward from
# the line, a letter 100 high, with its waist above the middle. A stroke through more than two places is a curve.
HAND = {
    "A": (.80, "0,0 36,100", "36,100 72,0", "19,54 53,54"),
    "B": (.72, "4,0 4,100", "4,98 48,96 50,64 4,60", "4,60 62,50 56,4 4,2"),
    "C": (.78, "68,84 42,100 6,70 6,28 38,0 68,14"), "D": (.80, "4,0 4,100", "4,98 56,88 70,48 52,8 4,2"),
    "E": (.68, "4,0 4,100", "4,100 58,100", "4,60 50,60", "4,0 60,0"), "F": (.64, "4,0 4,100", "4,100 58,100", "4,60 48,60"),
    "G": (.84, "70,86 42,100 6,70 6,28 40,0 72,22", "72,22 72,48", "72,48 44,48"),
    "H": (.80, "4,0 4,100", "66,0 66,100", "4,60 66,60"), "I": (.26, "8,0 8,100"), "J": (.56, "42,100 42,30 20,0 0,16"),
    "K": (.74, "4,0 4,100", "62,100 6,52", "22,64 66,0"), "L": (.62, "4,100 4,0", "4,0 56,0"),
    "M": (.98, "4,0 10,100", "10,100 44,30", "44,30 78,100", "78,100 86,0"), "N": (.84, "4,0 4,100", "4,100 70,0", "70,0 70,100"),
    "O": (.88, "40,100 6,72 8,24 42,0 76,30 72,80 40,100"), "P": (.70, "4,0 4,100", "4,98 56,92 54,54 4,48"),
    "Q": (.88, "40,100 6,72 8,24 42,0 76,30 72,80 40,100", "50,24 80,-6"),
    "R": (.74, "4,0 4,100", "4,98 56,92 54,54 4,48", "28,48 64,0"), "S": (.68, "56,88 32,100 8,82 28,56 56,34 40,2 4,12"),
    "T": (.72, "0,100 66,100", "33,100 33,0"),
    "U": (.80, "4,100 6,26 36,0 64,26 66,100"), "V": (.76, "0,100 34,0", "34,0 68,100"),
    "W": (1.06, "0,100 24,0", "24,0 48,84", "48,84 72,0", "72,0 98,100"), "X": (.76, "0,100 66,0", "64,100 2,0"),
    "Y": (.74, "0,100 34,54", "68,100 34,54", "34,54 34,0"), "Z": (.72, "4,100 62,100", "62,100 2,0", "2,0 64,0"),
    "0": (.72, "32,100 6,70 8,24 32,0 56,30 54,78 32,100"), "1": (.40, "4,78 24,100", "24,100 24,0"),
    "2": (.70, "6,78 30,100 54,78 38,42 2,0", "2,0 58,0"), "3": (.68, "6,90 32,100 50,78 20,56", "20,56 56,46 50,6 4,8"),
    "4": (.72, "44,100 2,32", "2,32 60,32", "44,64 44,0"), "5": (.68, "14,100 8,56", "8,56 42,62 54,30 32,0 4,8", "14,100 52,100"),
    "6": (.70, "48,98 14,62 8,20 32,0 56,24 40,54 10,34"), "7": (.64, "4,100 54,100", "54,100 18,0"),
    "8": (.70, "32,100 12,80 30,56 54,28 32,0 8,26 32,56 50,80 32,100"), "9": (.70, "54,66 26,42 8,74 30,100 54,78 46,30 18,0"),
    "/": (.76, "2,-14 54,114"), "+": (.86, "8,48 66,48", "37,78 37,18"), "×": (.72, "8,20 54,74", "8,74 54,20"),
    ",": (.36, "12,8 2,-22"), ".": (.32, "8,0 10,6"), ":": (.36, "10,14 12,20", "10,64 12,70"), " ": (.46,),
}
LETTERS = {letter: (wide, [np.array([mark.split(",") for mark in stroke.split()], float) / 100 for stroke in strokes])
           for letter, (wide, *strokes) in HAND.items()}
LEAD = replace(brush.pencil, size=1.2, dab=0.75, spacing=0.34, bristles=2, scatter=0.08, density=0.94, density_by=(),
               flow_by=brush.Drive("random", (0.7, 1)))
CHARCOAL = replace(brush.charcoal, size=12,
                   size_by=(brush.Drive("pressure", (0.12, 1)), brush.Drive("random", (0.4, 1, 2.2))))
STICK = brush.Brush(size=12, hardness=0.1, spacing=0.12, pressure=(0.5, 1, 0.8, 0.5),
                    flow_by=brush.Drive("pressure", (0.3, 1)))


class Sheet:
    """What is put on the paper dry, each mark in a colour that says what is known of it: see where the program reads it."""

    def __init__(self):
        self.drawn, self.dried, self.lifted = (Graphics(WIDTH, HEIGHT) for _ in range(3))
        self.drawn.no_stroke()
        self.lifted.no_stroke()

    def pencil(self, path, begins, takes=0.5, strength=0.75, size=1.5, pressure=None, seed=0):
        # As much as each touch leaves, and not as an alpha of the stroke, which would have a layer made for every one.
        self._draw(path, replace(LEAD, size=size, flow=strength), begins, takes, (0, 0), pressure, seed)

    def charcoal(self, path, begins, takes, pressure):
        self._draw(path, CHARCOAL, begins, takes, (0, 1), pressure, 7)

    def _draw(self, path, tool, begins, takes, known, pressure, seed):
        """A mark that is long in the making is laid in pieces, each with its own second."""
        pieces = max(1, min(12, round(takes / 0.15)))
        for piece in range(pieces):
            brush.paint(self.drawn, path, tool, color=((begins + takes * piece / pieces) / MAKING, *known),
                        pressure=pressure, seed=seed, start=piece / pieces, end=(piece + 1) / pieces)

    def rule(self, start, end, begins, strength=0.45, size=1.1):
        self.pencil(Path.line(*start, *end), begins, 0.2, strength, size, seed=int(start[0] * 7 + start[1]))

    def write(self, words, x, y, size, begins, tool="lead", align="left", pace=0.06):
        """A line of words, letter by letter, with a pen that draws an even line or with the pencil."""
        wide = sum(LETTERS[letter][0] for letter in words) * size
        x -= {"left": 0, "right": wide, "center": wide / 2}[align]
        chance = np.random.default_rng(int(x * 31 + y))
        for index, letter in enumerate(words):
            advance, strokes = LETTERS[letter]
            rise, second = chance.normal(0, 0.02), begins + index * pace
            lines = Path()
            for stroke in strokes:
                points = stroke + chance.normal(0, 0.012, stroke.shape)
                lines.extend(shapes.curve([(x + across * size, y - (up + rise) * size) for across, up in points]))
            if tool == "lead":
                self.pencil(lines, second, 0.1, 0.9, 1.3, seed=index)
            else:
                self.drawn.fill((second / MAKING, 1, 0))
                self.drawn.path(brush.ribbon(lines, (size * 0.12, size * 0.09, size * 0.11)))
            x += advance * size

    def stick(self, path, number, begins, pressure, seed):
        cake, strength = read(number)
        brush.paint(self.dried, path, replace(STICK, flow=0.15 * pressure), seed=seed,
                    color=(begins / MAKING, cake / 16, strength / 100))

    def lift(self, line, wide, begins):
        self.lifted.fill((begins / MAKING, 0, 0))
        self.lifted.path(brush.ribbon(Path.polygon(line, closed=False), wide))


def joined(lines):
    """Many lines as one path, so that one stroke of the pen draws them all."""
    path = Path()
    for line in lines:
        path.extend(Path.polygon(line, closed=False))
    return path


# The steps of the making.


def set_out(sheet, leaf, begins):
    """The leaf as the dividers take it: a line from foot to tip, and at every pair of veins how broad it is."""
    foot, tip = leaf.at(0), leaf.at(1)
    way = (tip - foot) / hypot(*(tip - foot))
    side_way = np.array([-way[1], way[0]])
    sheet.rule(foot - way * 14, tip + way * 14, begins)
    sheet.pencil(joined([leaf.midrib]), begins + 0.3, 0.4, 0.7)
    for index, station in enumerate(STATIONS):
        begun = begins + 0.7 + 0.16 * index
        middle = leaf.at(station)
        for side in 1, -1:
            reached = leaf.at(station, 1, side)
            sheet.rule(middle, middle + (reached - middle) * (1 + 7 / hypot(*(reached - middle))), begun, 0.4, 1.0)
            sheet.pencil(shapes.circle(radius=1.1, x=reached[0], y=reached[1]), begun + 0.1, 0.1, 0.9, 1.2)
        top = leaf.at(station, 1, -1) - side_way * 12
        broad = hypot(*(leaf.at(station, 1, 1) - leaf.at(station, 1, -1))) / MILLIMETRE
        sheet.write(f"{broad:.0f}", top[0], top[1] + 3, 7, begun + 0.1, align="center")
    for side in 1, -1:
        sheet.pencil(joined([leaf.margin(side)]), begins + 2.2, 0.7, 0.7, 1.3, seed=side + 1)
        sheet.pencil(joined([leaf.vein(station, side) for station in STATIONS]), begins + 2.8, 0.2, 0.5, 1.1)
    below = side_way * (leaf.width + 17)
    sheet.rule(foot + below, tip + below, begins + 3.0)
    for end in foot, tip:
        sheet.rule(end + below * 0.93, end + below * 1.07, begins + 3.1)
    middle = (foot + tip) / 2 + below + side_way * 13
    sheet.write(f"{hypot(*(tip - foot)) / MILLIMETRE:.0f} MM", *middle, 7, begins + 3.2, align="center")


def draw_leaf(sheet, leaf, begins):
    """A leaf in pencil: the midrib first, then a margin from foot to tip on either side, the side veins and some shading."""
    sheet.pencil(joined([leaf.midrib]), begins, 0.4, 0.7, 1.5, pressure=(0.4, 1, 0.8, 0.3))
    for side in 1, -1:
        sheet.pencil(joined([leaf.margin(side)]), begins + 0.35, 0.6, 0.75, 1.3, pressure=(0.6, 1, 0.8, 1, 0.7), seed=side + 3)
        sheet.pencil(joined([leaf.vein(station, side) for station in STATIONS]), begins + 0.9, 0.2, 0.42, 1.0, pressure=(1, 0.7, 0.2))
    lines = brush.hatch(Path.polygon(leaf.shaded), 6, angle=leaf.angle - leaf.lit * 0.9, jitter=0.6, seed=leaf.index)
    sheet.pencil(lines, begins + 1.1, 0.2, 0.17, 0.9)


def paint_leaf(sheet, washes, leaf, coats=2):
    """Wet: one wash over it all with a colour let in at the tip, a second over the half in shade, and the veins lifted out."""
    light, shade, tip = leaf.numbers
    run = leaf.at(0), leaf.at(1)
    washes.add(leaf.outline, run, light, leaf.begins, last=tip, takes=1.3, met=0.4, ragged=0.55)
    if coats == 2:
        # What is there already is taken off the number, so that the two together come to it.
        washes.add(leaf.shaded, run, shade - light % 100, leaf.begins + DRYING + 1.4, takes=0.9)
    dry_again = leaf.begins + DRYING * coats + 1.6 * coats
    sheet.lift(leaf.midrib, (4.2, 3.2, 1.0), dry_again)
    for side in 1, -1:
        for station in STATIONS:
            sheet.lift(leaf.vein(station, side), (3.0, 2.2, 0.8), dry_again + 0.6 * station)


def rub_leaf(sheet, leaf):
    """Dry: the stick goes across the whole blade, and again in the darker number over the half in shade.

    It runs a little past the line. It is ``pressed`` as hard as has the paper hold, on the whole, what the number says,
    and that is less the second time, over what is there.
    """
    light, shade = leaf.numbers
    chance = np.random.default_rng(leaf.index + 40)
    for region, number, begins, pressed in ((leaf.outline, light, leaf.begins, (0.5, 1.7)),
                                            (leaf.shaded, shade, leaf.begins + 1.4, (0.0, 0.7))):
        strokes = brush.hatch(Path.polygon(region), 6.5, angle=leaf.angle + 1.2, jitter=0.7, seed=leaf.index).subpaths()
        for index, stroke in enumerate(strokes):
            sheet.stick(stroke, number, begins + 1.3 * index / len(strokes), chance.uniform(*pressed), seed=index)


class Notes:
    """The numbers written beside the sprig. Each stands where there is room for it, as near to its place as may be."""

    def __init__(self, sheet, *kept_clear):
        self.sheet, self.kept_clear, self.written = sheet, kept_clear, []

    def clear(self, x, y):
        return (all(not path.contains(x + across, y + down)
                    for path in self.kept_clear for across in (-12, 0, 12) for down in (-7, 0, 7))
                and all(abs(x - other) > 27 or abs(y - below) > 13 for other, below in self.written))

    def write(self, number, begins, places):
        """A number, joined by a line to one of its ``places``, each a point and the way out from it."""
        spots = [(place, np.asarray(way), away) for away in (14, 24, 36, 50, 68, 90) for place, way in places]
        place, way, away = next((spot for spot in spots if self.clear(*(spot[0] + spot[1] * spot[2]))), spots[0])
        x, y = place + way * away
        self.written.append((x, y))
        self.sheet.rule(place - way * 4, place + way * (away - 9), begins, 0.6)
        self.sheet.write(str(number), x, y + 3.6, 7.2, begins + 0.1, align="center")

    def write_leaf(self, leaf, begins):
        normal = np.array([-sin(leaf.angle), cos(leaf.angle)])
        halves = (0.42, leaf.lit), (0.5, -leaf.lit), (0.88, leaf.lit)
        for turn, (number, (along, side)) in enumerate(zip(leaf.numbers, halves)):
            self.write(number, begins + 0.35 * turn, [(leaf.at(along + nudge, 1.0, side), normal * side)
                                                      for nudge in (0, 0.07, -0.07, 0.14, -0.14, 0.21, -0.21, -0.28)
                                                      if 0.08 < along + nudge < 0.98])


def mix_card(sheet, washes, asked):
    """The card: each cake let down from its full strength to clear water, with a tick at every strength that is asked for."""
    left, wide, tall = CARD
    for index, (name, *_) in enumerate(CAKES):
        top = 266 + 30 * index + 12 * (index == len(CAKES) - 1)
        corners = [(left, top), (left + wide, top), (left + wide, top + tall), (left, top + tall)]
        cake = 100 * (index + 1)
        washes.add(corners, ((left, top), (left + wide, top)), cake + 99, 9 + 0.4 * index, last=cake, takes=0.8, met=0)
        sheet.write(str(index + 1), left - 15, top + 12, 8, 8.6 + 0.1 * index)
        sheet.write(name, left + wide + 10, top + 11.5, 6.8, 9.2 + 0.4 * index, pace=0.03)
        for number in sorted(number for number in asked if number // 100 == index + 1):
            x = left + wide * (1 - number % 100 / 100)
            sheet.rule((x, top + tall - 3), (x, top + tall + 5), 12 + 0.02 * (number % 100), 0.9, 1.2)
    foot = 266 + 30 * len(CAKES) + 26
    example = LEAVES[0][-1][0]
    cake, strength = read(example)
    sheet.write(f"{example}: CAKE {cake + 1},", left - 15, foot, 6.8, 13, pace=0.03)
    sheet.write(f"{strength} PARTS IN 100", left - 15, foot + 13, 6.8, 13.4, pace=0.03)


def cut_across(sheet, washes, begins):
    """The fruit cut across: the flesh in one wash, the skin in two strokes that meet, and the five stones."""
    x, y, radius = CUT
    turn = np.linspace(0, tau, POINTS, endpoint=False)
    ring = np.stack([np.cos(turn), np.sin(turn)], 1)
    washes.add((x, y) + ring * radius * 0.97, ((x - radius, y), (x + radius, y)), FLESH, begins)
    for start in -1.9, -1.9 + pi:
        bow = np.linspace(start, start + pi + 0.1, POINTS // 2)
        arc = np.stack([np.cos(bow), np.sin(bow)], 1)
        washes.add((x, y) + np.vstack([arc * radius, arc[::-1] * radius * 0.88]), ((x, y - radius), (x, y + radius)), SKIN,
                   begins + DRYING + 1 + 0.4 * (start > 0))
    for edge in radius, radius * 0.88:
        sheet.pencil(shapes.circle(radius=edge, x=x, y=y), 3.6, 0.4, 0.7)
    for index in range(5):
        way = np.array([cos(tau * index / 5), sin(tau * index / 5)])
        stone = ring * (radius * 0.23, radius * 0.115) @ np.array([way, (-way[1], way[0])]) + (x, y) + way * radius * 0.42
        washes.add(stone, (stone[0], stone[POINTS // 2]), STONE, begins + DRYING + 2 + 0.2 * index, takes=0.3)
        sheet.pencil(Path.polygon(stone), 4 + 0.1 * index, 0.1, 0.7, 1.2)
    sheet.write("CUT ACROSS, ×3", x, y + radius + 20, 6.8, 6, align="center")


@sketch(size=(WIDTH, HEIGHT), capture_at=MAKING + 2, pixel_ratio=2, duration=MAKING + STANDS + FADES)
def python_botanical_study():
    time = use_time()
    sheet, washes = Sheet(), Washes()
    wetted = 12.5
    sprig = [Leaf(*leaf, index=index, begins=wetted + 1.4 * index) for index, leaf in enumerate(LEAVES)]
    wet, dry = LEAVES[6][-1], LEAVES[1][-1]
    steps = [Leaf((654 + 104 * index, 694), 132, 35, -pi / 2 + 0.03, 0.03 * (-1) ** index, dry if index == 3 else wet,
                  20 + index, wetted + 0.7 * index) for index in range(4)]
    branch = shapes.curve([(x, y) for x, y, _ in BRANCH])
    radii = [12 + index % 3 * 2.5 for index in range(len(BERRIES))]
    fruit = [shapes.circle(radius=radius, x=x, y=y) for (x, y), radius in zip(BERRIES, radii)]

    set_out(sheet, replace(sprig[4], base=(66, 200), angle=-0.04), 0.2)
    sheet.write("LEAF 5, BY THE DIVIDERS", 66, 318, 6.8, 3.8, pace=0.04)

    for index, leaf in enumerate(sprig):
        draw_leaf(sheet, leaf, 3.0 + 0.35 * index)
    stalks = [shapes.curve([(898, 116), ((898 + x) / 2 + 5, (116 + y) / 2 - 5), (x, y)]) for x, y in BERRIES]
    for index, (stalk, berry) in enumerate(zip(stalks, fruit)):
        sheet.pencil(stalk, 6.4 + 0.1 * index, 0.2, 0.6, 1.2)
        sheet.pencil(berry, 6.6 + 0.1 * index, 0.2, 0.8, 1.3, seed=index)
    sheet.charcoal(branch, 7.2, 1.6, [pressed for *_, pressed in BRANCH])
    for index, (leaf, caption) in enumerate(zip(steps, ("LEAD", "WET", "WET AGAIN", "OR DRY"))):
        draw_leaf(sheet, leaf, 4.5 + 0.4 * index)
        sheet.write(caption, leaf.base[0], 713, 6.8, 6 + 0.4 * index, align="center")

    notes = Notes(sheet, brush.ribbon(branch, 16), Path.rect(CARD[0] - 24, 262, 240, 240), *fruit,
                  *(brush.ribbon(stalk, 10) for stalk in stalks), *(Path.polygon(leaf.outline) for leaf in sprig))
    for index, leaf in enumerate(sprig):
        notes.write_leaf(leaf, 8.6 + 0.2 * index)
    notes.write(FRUIT, 10.6, [((BERRIES[index][0] + radii[index] * cos(way), BERRIES[index][1] + radii[index] * sin(way)),
                               (cos(way), sin(way))) for index in (6, 3, 5) for way in (0, 0.5, -0.5)])
    mix_card(sheet, washes, {number for *_, numbers in LEAVES for number in numbers} | {FRUIT, FLESH, SKIN, STONE})

    for leaf in sprig + steps[3:]:
        rub_leaf(sheet, leaf) if leaf.dry else paint_leaf(sheet, washes, leaf)
    paint_leaf(sheet, washes, steps[1], coats=1)
    paint_leaf(sheet, washes, steps[2])
    turn = np.linspace(0, tau, POINTS, endpoint=False)
    for index, ((x, y), radius) in enumerate(zip(BERRIES, radii)):
        ring = np.stack([x + radius * np.cos(turn), y + radius * np.sin(turn)], 1)
        washes.add(ring, ((x - radius, y - radius), (x + radius, y + radius)), FRUIT, 28 + 0.5 * index, takes=0.5)
    cut_across(sheet, washes, 27)

    sheet.write("FIELD STUDY / WET + DRY", 58, 60, 12, 34, "ink", pace=0.07)
    sheet.write("NATURAL MEDIA / 10 LEAVES, 5 PIGMENTS", 1042, 748, 8, 35.6, "ink", align="right", pace=0.05)

    def page(now):
        return shader(PAPER + WASH + SHEET, sheet.drawn, sheet.dried, sheet.lifted, now=now, making=MAKING, drying=DRYING,
                      size=(WIDTH, HEIGHT), margin=9, points=POINTS, drops=DROPS,
                      cakes=[taken(cake) for cake in range(len(CAKES))],
                      paper="#f7f1de", mount="#d8d1c1", lead=(1.0, 0.97, 0.88), ink=(1.4, 1.6, 1.9), charcoal=(1.25, 1.4, 1.55),
                      **vars(washes))

    def show(pen):
        now = time() % (MAKING + STANDS + FADES)
        pen.image(page(min(now, MAKING + 1)), 0, 0, WIDTH, HEIGHT)
        fading = (now - MAKING - STANDS) / FADES
        if fading > 0:
            with pen.layer(opacity=fading):
                pen.image(page(0).keyed("bare"), 0, 0, WIDTH, HEIGHT)

    return canvas(show, width=WIDTH, height=HEIGHT)
