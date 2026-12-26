"""A page of the Shahnameh, the first fire kept as a feast, made while it is watched.

What is seen. A dyed and gold-flecked leaf lies on dark cloth. Threads of a ruling board press furrows into it; the poet's
opening verses are written from right to left, line by line, round the empty place that is left for a picture; the picture is
drawn in thin red, then laid in one pigment at a time over the whole page, so that all of the lapis arrives together, and all
of the vermilion after it; then the gold; and last the fine brush, which goes from the rocks at the edges in to the faces
round the fire. The page then stands finished. A lamp passes slowly over it, the gold turns from olive to bright where it
faces the lamp, and sparks go up from the fire. On a slip under the leaf are its measures, and one face in four states.

Whose work it is after. The Shahnameh is Ferdowsi's, finished about the year 1010. The manner is that of the painters,
scribes, gilders and margin-sprinklers of the royal workshop at Tabriz in the 1520s. The composition is drawn here, from
numbers, and is a copy of no page. Miniature painting, illumination and Nastaliq are practised today in Iran and beyond it, and
this is a study of them, not a work of theirs.

What is built, not styled:

- The setting-out comes first. `LINES` threads and `COLUMNS` columns divide the block, and the title, the picture and the
  verse each take whole lines of it, so moving one number moves the page.
- Every colour is a pigment with a place in the order, a coarseness and a readiness to flake: lapis and malachite are ground
  coarse and sparkle, vermilion breaks from the paper first. `Sheet.lay` puts the turn, the grain and the flaking of each area
  into a second picture beside its colour, and the shader makes the page from both. The making is that order, played.
- Rocks are lobes grown up a leaning spine, each with a scalloped crest lit along its edge. Trees fork by a rule. Cloth keeps
  its pattern flat, as the painters did, and only the lines of the folds say there is someone in it.
- The rocks and trees pass over the ruled frame into the margin. Carpets are seen from above and people from the front.

As scribes of the time did, the verses are written without commas or short vowels, though `VERSES` holds them.

Edit these first:

- `LINES`, `HEADING`, `WRITTEN`: how many threads the ruling board has, and how many go to the title and to the verse.
- `PIGMENTS`: the colours, in the order they are laid.
- `MAKING`, `STANDS`: how many seconds the page takes to make, and how long it then stands.
- `VERSES`, `TITLE`, `CAPTION`: what is written.
- In `miniature`: who sits where. `person` takes a place, a pose from `POSES`, a robe, a coat, a hat and a tilt of the head.
"""

from collections import Counter
from contextlib import contextmanager
from itertools import cycle
from math import cos, pi, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, Path, paths, shapes, sketch, text, use_time
from sigil.color import rgba
from sigil.compositor import shader
from sigil.elements import box, canvas

WIDTH, HEIGHT = 1100, 1560
LEAF, LEAF_AT, LEAF_CENTIMETRES = (936, 1384), (82, 26), 47.0

# The ruling board: so many threads across the block and so many columns down it. The scribe gives each part whole lines.
LINES, LINE, COLUMNS, GUTTER = 22, 50, 4, 21
HEADING, WRITTEN = 3, 4
BLOCK = (100, 130, 700, LINES * LINE)

MAKING, STANDS, FADES = 18.0, 26.0, 2.0
# When each hand has the sheet, as shares of the making.
RULED, WRITING, DRAWING, PAINTING, GILDING, FINISHING = ((0.0, 0.07), (0.06, 0.27), (0.25, 0.38), (0.36, 0.68),
                                                         (0.66, 0.79), (0.77, 1.0))

NASTALIQ, LATIN = "Noto Nastaliq Urdu, Geeza Pro", "Baskerville, Palatino, serif"
TITLE, CAPTION = "شاهنامه", "جشن آتش"
VERSES = ("به نام خداوندِ جان و خرد", "کز این برتر، اندیشه، بر نگذرد",
          "خداوندِ نام و خداوندِ جای", "خداوندِ روزی‌دِهِ رهنمای",
          "خداوندِ کیوان و گَردان‌سپهر", "فروزندهٔ ماه و ناهید و مِهر",
          "ز نام و نشان و گمان، برتر است", "نگارندهٔ بَرشده‌پیکر است",
          "به بینندگان، آفریننده را", "نبینی، مرنجان دو بیننده را",
          "نیابد بِدو، نیز، اندیشه، راه", "که او برتر از نام و از جایگاه",
          "سخن، هر چه زین گوهران، بُگذرد", "نیابد، بِدو راه، جان و خرد",
          "خرد، گر سخن، برگزیند همی", "همان را گزیند که بیند همی")
UNWRITTEN = str.maketrans("", "", "،\u064e\u064f\u0650")

# In the order they are laid: the colour, how coarse it is ground, and how readily it flakes.
PIGMENTS = {
    "green earth": ("#a9b497", 0.25, 0.05), "lapis": ("#3b38a4", 0.75, 0.05), "azurite": ("#7f97cf", 0.6, 0.05),
    "lac": ("#b8608f", 0.2, 0.05), "umber": ("#a4694f", 0.35, 0.1), "indigo": ("#2c3d4c", 0.15, 0.05),
    "malachite": ("#2f8d61", 0.7, 0.15), "carmine": ("#a3222f", 0.15, 0.25), "vermilion": ("#e2502a", 0.1, 0.5),
    "orpiment": ("#e2b13d", 0.45, 0.2), "bone black": ("#231d20", 0.1, 0.1), "lead white": ("#f4ecdd", 0.1, 0.3),
}
INK, FLESH, DEEP = "#1d1613", "#f3dcc4", "#2b1a20"

PAGE = """
fn bell(at: vec2<f32>, wide: f32) -> f32 { return exp(-dot(at, at) / (wide * wide)); }
fn come(turn: f32, at: vec2<f32>) -> f32 {
    return clamp((params.made - turn - 0.012 * (noise(at / 7.0) - 0.5)) * 90.0, 0.0, 1.0);
}
// Where the pen has got to: line by line, and each line from its right end to its left.
fn written(at: vec2<f32>) -> f32 {
    let along = (at - params.verses.xy) / params.verses.zw * vec2<f32>(params.columns, params.lines);
    let place = floor(along);
    let turn = place.y * params.columns + params.columns - 1.0 - place.x + 1.0 - fract(along.x);
    return mix(params.writing.x, params.writing.y, turn / (params.columns * params.lines));
}
// Gold is the colour of what it faces: a dull olive from the side, and bright where a leaf of it turns the lamp back.
fn gold(at: vec2<f32>, lean: f32, burnish: f32) -> vec3<f32> {
    let grain = noise(at * vec2<f32>(0.9, 3.4)) * 0.4 + chance(floor(at * 2.4)) * 0.35 + noise(at * 4.7) * 0.25;
    let away = (at - params.lamp) / params.leaf.y;
    let facing = bell(away + (vec2<f32>(lean, fract(lean * 7.0)) - 0.5) * 0.34, mix(0.30, 0.20, burnish));
    let dull = params.dull.rgb * (0.76 + 0.34 * grain + 0.16 * (lean - 0.5));
    return dull + params.lit.rgb * facing * (0.35 + 0.75 * grain) * mix(0.62, 0.95, burnish);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = 1.0 / params.size;
    let at = params.origin + uv * params.size;
    let inside = min(at, params.leaf - at);

    // Rag pulp, dyed, sized with starch and rubbed with an agate: cloudy within, and smooth.
    let pulp = noise(at / 46.0) * 0.5 + noise(at / 17.0 + 9.0) * 0.3 + noise(at * vec2<f32>(0.25, 1.4)) * 0.2;
    let laid = sin(at.y * 1.62 + noise(at / 60.0) * 2.0);
    var color = params.paper.rgb * (0.955 + 0.08 * pulp + 0.006 * laid);
    let handled = 1.0 - smoothstep(0.0, 70.0, min(inside.x, inside.y) + 26.0 * noise(at / 31.0));
    color *= mix(vec3<f32>(1.0), vec3<f32>(0.93, 0.87, 0.76), handled * 0.7);
    color += 0.035 * bell((at - params.lamp) / params.leaf.y, 0.5);

    // The threads of the ruling board leave a furrow the scribe can feel, lit on one lip and dark on the other.
    let row = (at.y - params.block.y) / params.line;
    let column = (at.x - params.block.x + params.gutter * 0.5) / (params.block.z + params.gutter) * params.columns;
    let pressed = smoothstep(0.0, 1.0, (params.made - params.ruled.x) / (params.ruled.y - params.ruled.x) * 1.4
                             - 0.4 * at.y / params.leaf.y);
    let across = (row - round(row)) * params.line;
    let down = (column - round(column)) * (params.block.z + params.gutter) / params.columns;
    let runs = step(-14.0, at.x - params.block.x) * step(at.x - params.block.x, params.block.z + 14.0);
    let falls = step(-14.0, at.y - params.block.y) * step(at.y - params.block.y, params.block.w + 14.0);
    let furrow = (bell(vec2<f32>(across - 0.55, 0.0), 0.6) - bell(vec2<f32>(across + 0.55, 0.0), 0.6)) * runs * falls
               + (bell(vec2<f32>(down - 0.55, 0.0), 0.6) - bell(vec2<f32>(down + 0.55, 0.0), 0.6)) * falls * runs;
    color *= 1.0 + 0.13 * furrow * pressed;

    let marks = sample(input0, uv);
    if marks.b > 0.02 {
        let fleck = clamp(marks.b * 3.0, 0.0, 1.0);
        color = mix(color, gold(at, clamp(marks.b * 1.4 - 0.4, 0.0, 1.0), 0.3), fleck);
    }
    // The ink is soot in gum: the reed leaves it thick where a stroke ends.
    let pen = marks.r * clamp((params.made - written(at)) * 160.0, 0.0, 1.0);
    color = mix(color, params.ink.rgb * (0.8 + 0.7 * noise(at / 3.0)), pen * (0.86 + 0.14 * noise(at / 5.0)));
    let drawn = clamp((params.made - mix(params.drawing.x, params.drawing.y, at.y / params.leaf.y)) * 60.0, 0.0, 1.0);
    color = mix(color, params.red.rgb, marks.g * 0.8 * drawn);

    // Pigment lies on the paper as a body: its edge catches the light, its grain is as coarse as it was ground.
    let turn = sample(input2, uv);
    let whole = max(turn.a, 0.01);
    let body = sample(input1, uv);
    let there = body.a * come(turn.r / whole, at);
    if there > 0.003 {
        let ground = turn.g / whole;
        var paint = body.rgb / max(body.a, 0.01);
        let grain = noise(at * 3.1) * 0.55 + noise(at * 1.3 + 40.0) * 0.45 - 0.5;
        paint *= 1.0 + 0.34 * ground * grain + 0.07 * (noise(at / 14.0) - 0.5);
        paint += 0.10 * ground * step(0.93, chance(floor(at * 2.0))) ;
        let edge = sample(input1, uv + unit * 0.8).a - sample(input1, uv - unit * 0.8).a;
        paint *= 1.0 - 0.18 * edge;
        let lost = smoothstep(0.80, 0.86, noise(at / 2.6) * 0.62 + noise(at / 19.0 + 3.0) * 0.38) * turn.b / whole;
        color = mix(color, mix(paint, params.chalk.rgb, lost * 0.75), there);
    }

    let leaf = sample(input4, uv);
    let gilt = leaf.a * come(leaf.r / max(leaf.a, 0.01), at);
    if gilt > 0.003 {
        let raised = sample(input4, uv + unit * 0.7).a - sample(input4, uv - unit * 0.7).a;
        let burning = leaf.b / max(leaf.a, 0.01);
        let tongue = noise(vec2<f32>(at.x / 9.0, at.y / 13.0 + params.time * 1.7)) * burning;
        var metal = gold(at, 0.5 + 0.5 * (noise(at * vec2<f32>(0.10, 1.3)) - 0.5), leaf.g / max(leaf.a, 0.01)) * (1.0 - 0.3 * raised);
        metal += params.lit.rgb * tongue * tongue * 0.8;
        color = mix(color, metal, gilt);
    }

    // Last the fine brush, from the rocks at the edges in to the faces round the fire.
    let far = 1.0 - clamp(length((at - params.heart) / params.leaf) * 1.7, 0.0, 1.0);
    let done = sample(input3, uv) * come(mix(params.finishing.x, params.finishing.y - 0.03, far), at);
    color = color * (1.0 - done.a) + done.rgb;
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * step(0.0, min(inside.x, inside.y));
}
"""

CLOTH = """
fn under(at: vec2<f32>, sheet: vec4<f32>, soft: f32) -> f32 {
    let along = at - sheet.xy - vec2<f32>(3.0, 5.0);
    let away = along - clamp(along, vec2<f32>(0.0), sheet.zw);
    return exp(-dot(away, away) / soft);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let slub = noise(at * vec2<f32>(0.05, 1.1)) + noise(at * vec2<f32>(1.1, 0.05) + 30.0);
    let weave = sin(at.x * 3.1) * sin(at.y * 3.1);
    let shadow = (1.0 - 0.6 * under(at, params.leaf, 260.0)) * (1.0 - 0.5 * under(at, params.slip, 90.0));
    return vec4<f32>(params.cloth.rgb * (0.80 + 0.17 * slub + 0.05 * weave) * shadow, 1.0);
}
"""


def tone(color, toward="#ffffff", amount=0.0):
    """A colour let down with another, as a painter lets one down with white or deepens it."""
    start, end = np.array(rgba(color)[:3]), np.array(rgba(toward)[:3])
    return tuple(start + (end - start) * amount)


def bend(points, closed=False, each=8):
    """The smooth line through some points, as points of its own; ``shapes.curve`` is the same line as a path."""
    points = np.asarray(points, float)
    if closed:
        around = np.vstack([points[-1:], points, points[:2]])
    else:
        around = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    along = np.linspace(0, 1, each, endpoint=False)[:, None]
    line = []
    for before, start, end, after in zip(around, around[1:], around[2:], around[3:]):
        line.append(0.5 * (2 * start + (end - before) * along + (2 * before - 5 * start + 4 * end - after) * along ** 2
                           + (3 * start - before - 3 * end + after) * along ** 3))
    line = np.vstack(line)
    return line if closed else np.vstack([line, points[-1:]])


def stroke(line, wide):
    """What a brush leaves along a line: ``wide`` at its fullest, or as wide as a run of numbers says along the way.

    ``brush.ribbon`` answers the same as a path of its own; a page has some ten thousand of these, drawn many at a time.
    """
    line = np.asarray(line, float)
    way = np.gradient(line, axis=0)
    side = np.column_stack([-way[:, 1], way[:, 0]]) / np.maximum(np.hypot(*way.T), 1e-6)[:, None]
    along = np.linspace(0, 1, len(line))
    half = np.interp(along, np.linspace(0, 1, len(wide)), wide) if np.ndim(wide) else wide * np.sin(pi * along) ** 0.6
    away = side * half[:, None] / 2
    return np.vstack([line + away, (line - away)[::-1]])


def strokes(lines, wide):
    return Path.polygons([stroke(line, wide) for line in lines])


def shape(*points, each=8):
    return Path.polygon(bend(points, closed=True, each=each))


def ring(middle, radius, start=0, turn=tau, count=24):
    angles = np.linspace(start, start + turn, count)
    return np.column_stack([np.cos(angles), np.sin(angles)]) * radius + middle


def petals(count, reach, wide=0.5):
    """A flower seen from above, each petal round at its end."""
    return Path.polygon([(reach * (0.55 + 0.45 * abs(cos(count * angle / 2)) ** wide) * cos(angle),
                          reach * (0.55 + 0.45 * abs(cos(count * angle / 2)) ** wide) * sin(angle))
                         for angle in np.linspace(0, tau, count * 10, endpoint=False)])


BLADE = Path.from_svg("M0 0C2.4 -2.6 6.4 -2.8 10 0C6.4 2.2 2.6 2.2 0 0Z")          # a leaf, ten units long
PALMETTE = Path.from_svg("M0 0C2 -4.5 8 -5.5 12 -1.5C9.5 -2.6 7.4 -1.6 7.6 0.4C7.8 2.6 5 3 3.6 1.4C2.6 0.4 1.2 0.6 0 0Z")


class Sheet:
    """A leaf and everything put on it, each hand's work on a drawing of its own so that it is seen to come in its turn."""

    def __init__(self, seed=22):
        self.sprinkled, self.drawn, self.written, self.body, self.turn, self.finish, self.gold = self.pens = [
            Graphics(*LEAF) for _ in range(7)]
        self.chance = np.random.default_rng(seed)
        self.laid, self.touches = Counter(), Counter()
        for pen in self.pens:
            pen.no_stroke()
            pen.stroke_linejoin("round")

    @contextmanager
    def at(self, x, y, scale=1.0, turn=0.0, across=1):
        for pen in self.pens:
            pen.push()
            pen.translate(x, y)
            pen.rotate(turn)
            pen.scale(scale * across, scale)
        yield
        for pen in self.pens:
            pen.pop()

    @contextmanager
    def within(self, area):
        with self.body.layer(clip=area), self.turn.layer(clip=area), self.finish.layer(clip=area), self.gold.layer(clip=area):
            yield

    def lay(self, area, pigment, color=None, places=((0, 0),), underdrawn=0.7, **turned):
        """Body colour, in its pigment's turn. It is opaque, and hides what was finished beneath it."""
        shade, ground, flakes = PIGMENTS[pigment]
        begins, ends = PAINTING
        turn = begins + (ends - begins) * list(PIGMENTS).index(pigment) / len(PIGMENTS) + self.chance.uniform(0, 0.02)
        places = np.atleast_2d(places)
        for pen in (self.finish, self.gold):
            pen.fill("black")
            pen.instances(area, places, blend_mode="destination-out", **turned)
        self.body.fill(color or shade)
        self.body.instances(area, places, **turned)
        self.turn.fill((turn, ground, flakes))
        self.turn.instances(area, places, **turned)
        if underdrawn:
            self.drawn.no_fill()
            self.drawn.stroke("white")
            self.drawn.stroke_width(underdrawn)
            self.drawn.instances(area, places, **turned)
        self.laid[pigment] += len(places)

    def gild(self, area, places=((0, 0),), burnish=0.0, burning=0.0, turn=None, **turned):
        begins, ends = GILDING
        self.gold.fill((turn if turn is not None else self.chance.uniform(begins, ends - 0.02), burnish, burning))
        self.gold.instances(area, np.atleast_2d(places), **turned)
        self.laid["gold"] += len(np.atleast_2d(places))

    def ink(self, lines, wide, color=INK, alpha=1.0):
        """Lines of the fine brush, full in the middle and gone at either end."""
        self.touch(strokes(lines, wide), color, alpha, len(lines))

    def touch(self, area, color, alpha=1.0, count=1, places=((0, 0),), **turned):
        self.finish.fill((*rgba(color)[:3], alpha))
        self.finish.instances(area, places, **turned)
        self.touches["brush"] += count * len(places)

    def outline(self, area, wide=0.6, color=INK, alpha=0.9):
        with self.finish.state():
            self.finish.no_fill()
            self.finish.stroke((*rgba(color)[:3], alpha))
            self.finish.stroke_width(wide)
            self.finish.path(area)
        self.touches["brush"] += 1


# ---- The rocks: each a stand of lobes that lean the way it grew, the lower over the upper.


def crag(sheet, spine, wide, pigment, tones, floor=None):
    """A crag from its tip to its foot. Each lobe has a scalloped crest, light along the rim, and darkens to where the next hides it."""
    chance = sheet.chance
    line = bend(spine, each=20)
    away = np.gradient(line, axis=0)
    tall = np.hypot(*away.T).sum()
    rows = max(6, int(tall / (wide * 0.115)))
    drift, lobes = chance.uniform(0, tau), []
    for row in range(rows):
        along = (row + 0.5) / rows
        place, up = line[int(along * (len(line) - 1))], -away[int(along * (len(line) - 1))]
        up = up / np.hypot(*up)
        side = np.array([-up[1], up[0]])
        half = wide / 2 * (0.2 + 0.86 * along ** 0.7) * (1 + 0.2 * sin(along * 12 + drift))
        across = 3 + row % 2 + (along > 0.5)
        for step in chance.permutation(across):
            out = (step + 0.5) / across * 2 - 1 + chance.normal(0, 0.1)
            size = wide / 2 * np.clip(chance.lognormal(-1.5, 0.3), 0.12, 0.36) * (0.7 + 0.4 * along)
            lean = out * 0.5 + 0.35 * sin(along * 5 + drift) + chance.normal(0, 0.16)
            middle = place + side * out * half * 0.9 + up * (1 - out ** 2) * half * 0.3
            lobes.append((middle, up * cos(lean) + side * sin(lean), size, along + out * 0.14))
    angles = np.linspace(-2.1, 2.1, 56)
    crests, masses = [], []
    for middle, facing, size, _ in lobes:
        bumps, phase = chance.uniform(2.4, 4.4), chance.uniform(0, pi)
        # Rounds that meet in a nick, and smaller rounds along those.
        reach = size * (0.78 + 0.2 * np.abs(np.sin(bumps * angles + phase)) ** 0.7 + 0.13 * np.abs(np.sin(8.3 * angles + phase)) + 0.1 * np.sin(1.7 * angles + phase))
        tall_as = chance.uniform(1.15, 1.8)
        side = np.array([-facing[1], facing[0]])
        crest = middle + (np.cos(angles) * reach * tall_as)[:, None] * facing + (np.sin(angles) * reach)[:, None] * side
        foot = middle - facing * size * 2.3
        masses.append(np.vstack([crest, foot + side * size * 0.7, foot - side * size * 0.7]))
        crests.append(crest)
    area = Path.polygons(masses)
    below = Path.rect(-200, -200, LEAF[0] + 400, (floor or 2 * LEAF[1]) + 200)
    sheet.lay(area if floor is None else paths.intersect(paths.union(area), below), pigment, tone(tones[0], tones[1], 0.5), underdrawn=0.5)
    with sheet.finish.layer(clip=below):
        for (middle, facing, size, along), crest, mass in zip(lobes, crests, masses):
            share = np.clip(along + 0.22 * sin(along * 7 + drift) + chance.normal(0, 0.1), 0, 1) * (len(tones) - 1)
            first = min(int(share), len(tones) - 2)
            shade = tone(tones[first], tones[first + 1], share - first)
            deep = tone(shade, DEEP, 0.55)
            whole = Path.polygon(mass)
            sheet.outline(whole, 2.6, deep, 0.35)
            head, foot = middle + facing * size * 1.3, middle - facing * size * 1.5
            sheet.finish.fill(Gradient.linear(*head, *foot, [(tone(shade, "#fff1e2", 0.34), 0), (shade, 0.35), (tone(shade, DEEP, 0.42), 1)]))
            sheet.finish.path(whole)
            # The brush runs from the crest down the way the stone grew.
            runs = [bend([crest[place] * 0.93 + middle * 0.07, middle + (crest[place] - middle) * 0.35 + chance.normal(0, size * 0.06, 2),
                          foot + (crest[place] - middle) * 0.35], each=4) for place in range(3, 53, 2)]
            sheet.ink(runs, 0.6, deep, 0.4)
            sheet.ink([run[:5] for run in runs[1::2]], 0.6, "#fff4e6", 0.45)
            for reach in 0.72, 0.45:
                sheet.ink([(middle + (crest - middle) * reach + chance.normal(0, 0.12, crest.shape))[9:-9]], 0.7, deep, 0.5)
            sheet.ink([(middle + (crest - middle) * 0.9)[3:-3]], 1.0, "#fff2e2", 0.62)
            sheet.ink([crest], (0.3, 0.8, 1.0, 0.8, 0.3), tone(shade, DEEP, 0.8), 0.95)


# ---- What grows.


def grown(chance, x, y, way, length, wide, depth, spread=0.6, lift=0.12):
    """A branch and all that part from it: each as its line and its widths, and the places where the last of them end."""
    points = [np.array([x, y], float)]
    for _ in range(4):
        way += chance.normal(0, 0.2) - lift * cos(way) * np.sign(cos(way)) * 0.2
        points.append(points[-1] + length / 4 * np.array([cos(way), sin(way)]))
    branches, tips = [(bend(points, each=4), (wide, wide * 0.55))], [(*points[-1], way)]
    if depth:
        tips = []
        for index, side in enumerate(chance.permutation([-1, 1, chance.choice([-0.2, 0.2])])):
            start = points[-1 - index % 2]
            more, ends = grown(chance, *start, way + side * spread * chance.uniform(0.6, 1.2),
                               length * chance.uniform(0.55, 0.8), wide * 0.55, depth - 1, spread, lift)
            branches += more
            tips += ends
    return branches, tips


def boughs(sheet, branches, color="#6d4133"):
    sheet.lay(Path.polygons([stroke(line, wide) for line, wide in branches]), "umber", color, underdrawn=0)
    sheet.ink([line + [0.5, 0] for line, wide in branches if wide[0] > 1], 0.8, "#d9a98a", 0.6)
    sheet.ink([line - [0.6, 0] for line, wide in branches if wide[0] > 1], 0.7, DEEP, 0.7)


def flowering(sheet, x, y, tall, lean=0.0, color="#d88aa6"):
    """A plum tree: bare crooked wood, and flowers with white edges all along the young of it."""
    branches, tips = grown(sheet.chance, x, y, -pi / 2 + lean, tall * 0.42, tall * 0.045, 3, 0.62)
    boughs(sheet, branches)
    along = np.array([line[place] for line, wide in branches[4:] for place in range(3, len(line), 4)]
                     + [tip[:2] for tip in tips])
    along += sheet.chance.normal(0, 3.2, along.shape)
    turns, sizes = sheet.chance.uniform(0, tau, len(along)), sheet.chance.uniform(0.6, 1.15, len(along))
    leaves = along[::2] + sheet.chance.normal(0, 3, along[::2].shape)
    sheet.lay(BLADE, "malachite", "#5e7d5a", leaves, underdrawn=0, rotate=turns[::2], scale=0.6)
    blossom(sheet, along, 5.2, color, turns, sizes)


def blossom(sheet, places, reach, color, turns=0.0, sizes=1.0, count=5, heart="#e9c25c"):
    sheet.lay(petals(count, reach), "lead white", "#fbf1ea", places, underdrawn=0, rotate=turns, scale=sizes)
    sheet.touch(petals(count, reach * 0.78), color, 1, 1, places, rotate=turns, scale=sizes)
    sheet.touch(petals(count, reach * 0.42), tone(color, "#6b1026", 0.55), 0.8, 1, places, rotate=turns, scale=sizes)
    sheet.touch(Path.circle(0, 0, reach * 0.17), heart, 1, 1, places, scale=sizes)


def leafy(sheet, x, y, tall, clumps, color="#3f6a52", lean=0.0):
    """A broad tree: its leaves gathered in a few round heads, each leaf laid light on dark."""
    chance = sheet.chance
    branches, tips = grown(chance, x, y, -pi / 2 + lean, tall * 0.5, tall * 0.06, 2, 0.55)
    boughs(sheet, branches)
    heads = []
    for tip in sorted((np.array(tip[:2]) for tip in tips), key=lambda tip: tip[1]):
        if len(heads) < clumps and all(np.hypot(*(tip - other)) > tall * 0.27 for other in heads):
            heads.append(tip)
    heads = np.array(heads)
    for head in heads[np.argsort(heads[:, 1])]:
        size = tall * chance.uniform(0.13, 0.19)
        angles = np.linspace(0, tau, 30, endpoint=False)
        reach = size * (1 + 0.09 * np.sin(angles * 7 + chance.uniform(0, 6)))
        edge = head + np.column_stack([np.cos(angles) * reach, np.sin(angles) * reach * 1.15 - size * 0.4])
        sheet.lay(Path.polygon(edge), "malachite", tone(color, "#12281f", 0.35))
        places = np.array([(cos(angle) * share, sin(angle) * share * 1.15 - 0.4) for share in (0.92, 0.7, 0.48, 0.25, 0.05)
                           for angle in np.linspace(0, tau, max(3, int(share * 26)), endpoint=False)]) * size + head
        out = np.arctan2(places[:, 1] - head[1] - size * 0.5, places[:, 0] - head[0])
        sheet.touch(BLADE, tone(color, "#d9e2a0", 0.32), 0.95, 1, places, rotate=out, scale=size / 34)
        sheet.touch(BLADE, tone(color, "#f3f3c0", 0.6), 0.7, 1, places + [-0.6, -0.7], rotate=out, scale=size / 52)


def cypress(sheet, x, y, tall):
    chance, wide = sheet.chance, tall * 0.125
    sheet.lay(Path.polygon(stroke([(x, y + 12), (x, y - 12)], (6, 4))), "umber", "#7a4a38")
    edge = [(x - wide * 0.55, y - 2), (x - wide, y - tall * 0.3), (x - wide * 0.72, y - tall * 0.6), (x + 1, y - tall),
            (x + wide * 0.76, y - tall * 0.6), (x + wide, y - tall * 0.3), (x + wide * 0.55, y - 2)]
    sheet.lay(shape(*edge), "malachite", "#24483f")
    share = np.sort(chance.uniform(0, 0.97, 620))[::-1]
    room = wide * np.interp(share, (0, 0.3, 0.6, 1), (0.5, 0.95, 0.7, 0.03))
    out = chance.uniform(-1, 1, share.size)
    places = np.column_stack([x + room * out, y - 4 - tall * share * 0.97])
    ways = -pi / 2 + out * 0.6
    for color, alpha, part, scale in ("#0f2a26", 0.8, slice(0, None, 3), 1.05), ("#5b8a68", 0.9, slice(1, None, 3), 0.85), (
            "#9db98a", 0.75, slice(2, None, 3), 0.62):
        sheet.touch(BLADE, color, alpha, 1, places[part], rotate=ways[part], scale=scale * tall / 190)


def plant(sheet, x, y, tall, color, count=5, spire=False):
    """A plant in flower on the grass, dark at its root where the green is thickest: a tuft of stems, or a few tall spires."""
    chance = sheet.chance
    for reach, alpha in (1.0, 0.1), (0.75, 0.14), (0.5, 0.18):
        sheet.touch(Path.ellipse(x, y - tall * 0.1, tall * 0.62 * reach, tall * 0.28 * reach), "#1f4a4a", alpha)
    blades = np.linspace(-1.6, 1.6, 17) + chance.normal(0, 0.1, 17)
    lines = [bend([(x + way, y), (x + sin(way) * tall * 0.28, y - cos(way) * tall * 0.26 * grows - 1),
                   (x + sin(way) * tall * 0.5 * grows, y - cos(way) * tall * 0.42 * grows + abs(way) * 2)], each=5)
             for way, grows in zip(blades, chance.uniform(0.75, 1.35, 17))]
    sheet.ink(lines, 4.2, "#2b5646")
    sheet.ink([line + (-0.4, -0.5) for line in lines], 2.4, "#54805a")
    sheet.ink(lines, 0.5, "#b7cc8e")
    ways = np.linspace(-0.9, 0.9, 3 if spire else 6) + chance.normal(0, 0.12, 3 if spire else 6)
    stems = [bend([(x, y), (x + sin(way) * tall * 0.3, y - tall * 0.5 * grows), (x + sin(way) * tall * 0.62, y - cos(way * 0.6) * tall * grows)],
                  each=8) for way, grows in zip(ways, chance.uniform(0.75, 1.12, len(ways)))]
    sheet.ink(stems, 1.1, "#2f5a45")
    picks = (-1, -4, -7, -10) if spire else (-1, -5)
    places = np.array([stem[place] + (place % 2 * 5 - 2.5 if spire else 0, 0) for stem in stems for place in picks])
    sizes = np.tile(np.linspace(0.5, 1.1, 4) if spire else (1.0, 0.6), len(stems)) * chance.uniform(0.8, 1.2, len(places))
    ends = np.array([stem[place] for stem in stems for place in (-2, -6, -9)])
    sheet.touch(BLADE, "#5f8a5c", 1, 1, ends, rotate=chance.uniform(-pi, 0, len(ends)), scale=tall / 90)
    blossom(sheet, places + chance.normal(0, 1.0, places.shape), tall * 0.14, color, chance.uniform(0, tau, len(places)), sizes, count)


def shrub(sheet, x, y, tall, way):
    """Bare thorn that takes root in a crack of the rock."""
    branches, _ = grown(sheet.chance, x, y, way, tall * 0.5, tall * 0.07, 3, 0.75, 0.3)
    sheet.ink([line for line, _ in branches], 1.5, "#5a1f22")
    sheet.ink([line - (0.3, 0.3) for line, wide in branches[:5]], 0.6, "#c98a74", 0.8)


def meadow(sheet, area, top):
    """Grass on a field: a tuft of three blades and a grain of white, in rows that go by turns."""
    left, _, across, _ = BLOCK
    places = np.array([(left + 10 + column * 21 + row % 2 * 10.5, top + row * 11.5) for row in range(60)
                       for column in range(int(across / 21))])
    places += sheet.chance.normal(0, 2.2, places.shape)
    tuft = strokes([[(0, 0), (-1.6, -2), (-3.6, -3.4)], [(0, 0), (0.1, -2.6), (-0.3, -5)], [(0, 0), (1.5, -1.8), (3.4, -3)]], 0.9)
    with sheet.finish.layer(clip=area):
        sheet.touch(tuft, "#4b7480", 0.85, 3, places)
        sheet.touch(Path.ellipse(0, 1.2, 2.0, 0.9), "#f1ecd2", 0.8, 1, places)
        sheet.touch(Path.circle(0, 0, 0.45), "#6f8b74", 0.55, 1, sheet.chance.uniform((left, top - 60), (left + across, top + 640), (5200, 2)))


# ---- People. Cloth is a flat shape with its pattern laid straight over it, and only the lines of the brush say it folds.


FLOWER = Path.polygons([list(ring((cos(turn) * 1.3, sin(turn) * 1.3), 0.85, count=8)) for turn in np.arange(5) * tau / 5])
SPRIG = Path.polygons([stroke(bend([(-3, 2), (-1, -0.5), (2, 0.4), (3.4, -1.8)], each=4), 0.9),
                       stroke([(-1, -0.4), (-1.6, -2), (-0.6, -3)], 1.5), stroke([(1.2, 0.2), (2, 1.8), (3.2, 2.2)], 1.5)])
COIL = ring((0, 0), 1.0, 0.4, 7.4, 26) * np.linspace(3.4, 0.5, 26)[:, None]
SCROLL = Path.polygons([stroke(COIL, 0.8), stroke(ring((6.6, 0.6), 3.2, pi, 3.0, 12), 0.8), stroke([(0.6, 3.4), (2.6, 5.2), (5.2, 4.6)], 1.8),
                        stroke([(-3, 1.6), (-4.6, 3.4), (-4.2, 5.6)], 1.7), stroke([(5, -2.2), (6.4, -4.4), (8.6, -4.4)], 1.7),
                        list(ring((0, 0), 0.9, count=8))])


def brocade(sheet, area, motif, spacing, scale=1.0):
    """Gold on cloth: a motif in rows that go by turns, laid flat whatever the body beneath does."""
    left, top, across, down = area.bounds()
    places = np.array([(left + (column + row % 2 / 2) * spacing, top + row * spacing * 0.8)
                       for row in range(int(down / spacing / 0.8) + 2) for column in range(int(across / spacing) + 2)])
    with sheet.gold.layer(clip=area):
        sheet.gild(motif, places, scale=scale, rotate=(places[:, 0] + places[:, 1] * 3) // spacing % 3 * 0.5 - 0.5)


def garment(sheet, area, pigment, folds=(), color=None, motif=None, spacing=9.0, scale=1.0):
    shade = color or PIGMENTS[pigment][0]
    sheet.lay(area, pigment, color)
    if motif is not None:
        brocade(sheet, area, motif, spacing, scale)
    with sheet.finish.layer(clip=area):
        if folds:
            lines = [bend(fold, each=6) for fold in folds]
            sheet.ink([line + [1.2, 0.8] for line in lines], 3.4, tone(shade, DEEP, 0.45), 0.35)
            sheet.ink(lines, 1.2, tone(shade, DEEP, 0.75), 0.95)
            sheet.ink([line - [1.1, 0.7] for line in lines], 0.8, tone(shade, "#fff4e0", 0.6), 0.6)
        sheet.outline(area, 2.6, tone(shade, DEEP, 0.5), 0.35)
    sheet.outline(area, 0.75, tone(shade, DEEP, 0.85))


def hand(sheet, x, y, way):
    with sheet.at(x, y, 1.0, way):
        palm = shape((-2, -2.8), (3, -3.2), (7, -3.4), (11.5, -2.2), (11, -0.6), (12, 0.6), (9.6, 1.8), (6, 2.8), (2, 3), (-2, 2.6), each=5)
        thumb = Path.polygon(stroke(bend([(1.5, -2), (4, -5), (7, -6.2)], each=4), (3, 2.4, 0.8)))
        for part in palm, thumb:
            sheet.lay(part, "lead white", FLESH, underdrawn=0.4)
            sheet.outline(part, 0.5, "#8a4634")
        sheet.ink([[(5, -1.4), (8, -1.5), (11, -1.3)], [(5, 0.3), (8, 0.3), (11, 0.4)]], 0.5, "#8a4634", 0.8)


def head(sheet, tilt, beard, hat, plume):
    """A face like a full moon, three quarters on, as every face of that school is: age is a beard, rank is a hat."""
    with sheet.at(0, -25.5, 1.16, tilt):
        neck = Path.polygon([(-6, 5), (3, 8), (4.6, 16), (-6.8, 16)])
        sheet.lay(neck, "lead white", FLESH, underdrawn=0)
        sheet.ink([[(-6.2, 7), (-6.2, 11), (-6.8, 15)], [(3, 11), (3.4, 13), (4.4, 15)]], 0.7, "#8a4634")
        hair = shape((-9, -12), (4, -14), (10, -9), (4, -2), (-5, 3), (-6.6, 8), (-9, 9.4), (-9.8, 1), each=6)
        sheet.lay(hair, "bone black")
        ear = shape((-8.5, -3), (-6.6, -4), (-5.9, -1), (-7, 2.8), (-8.6, 2), each=5)
        face = shape((-7.4, -9), (0, -12.6), (7.6, -9.6), (8.9, -5), (8.0, -2.2), (9.1, 2.4), (7.6, 7.4), (4, 11.2), (-0.4, 11.6),
                     (-5.6, 7.6), (-8, 1.6), (-8.2, -4), each=6)
        sheet.lay(face, "lead white", FLESH)
        with sheet.finish.layer(clip=face):
            for reach, alpha in (4.4, 0.1), (3.2, 0.14), (1.8, 0.16):
                sheet.touch(Path.circle(-1.8, 3.4, reach), "#e0674f", alpha)
                sheet.touch(Path.circle(8.2, 3.2, reach * 0.7), "#e0674f", alpha)
        sheet.lay(ear, "lead white", FLESH, underdrawn=0)
        for part in face, ear:
            sheet.outline(part, 0.6, "#7a3a2c")
        if beard:
            jaw = shape((-7, 1.5), (-4.4, 5.6), (0, 7.6), (3.4, 6.4), (7.4, 6.2), (8, 8.6), (6, 13 + beard), (1.6, 14.5 + beard * 1.6),
                        (-3.6, 11 + beard), (-7.4, 7), each=6)
            sheet.lay(jaw, "bone black", None if beard < 6 else "#b9b2a8", underdrawn=0.4)
            sheet.ink([[(-5 + place * 1.3, 7 + place % 2), (-2.6 + place * 1.0, 11), (0.4 + place * 0.5, 12 + beard)] for place in range(9)],
                      0.4, "#8a8078", 0.8)
            sheet.ink([bend([(1.2, 6.4), (4.4, 4.9), (6, 5.4), (8.2, 5.2), (9.2, 6.6)], each=4)], 1.3, "#231d20")
        # Brows that all but meet, long eyes under a heavy lid, a small nose drawn in one line, a mouth like a bud.
        sheet.ink([bend([(-4.6, -5.4), (-1.6, -7.4), (2.8, -6.1)], each=5), bend([(4.7, -6.2), (6.8, -7.2), (8.6, -5.6)], each=5)], 1.0, INK)
        for x, wide in (-0.9, 1.0), (6.3, 0.66):
            sheet.touch(shape((x - 2.8 * wide, -3.0), (x, -4.0), (x + 2.8 * wide, -3.1), (x, -2.6), each=5), "#fffaf2")
            sheet.touch(Path.ellipse(x + 0.5 * wide, -3.35, 1.1 * wide, 0.8), INK)
            sheet.ink([bend([(x - 3.4 * wide, -2.6), (x, -4.2), (x + 3.4 * wide, -3.1)], each=5)], 0.85, INK)
            sheet.ink([bend([(x - 2.8 * wide, -4.6), (x, -5.4), (x + 2.8 * wide, -4.4)], each=5)], 0.35, "#a0604a")
        sheet.ink([bend([(4.5, -5), (4.9, -1), (6.6, 1.7), (5.3, 2.5), (3.7, 2.0)], each=5)], 0.7, "#7a3a2c")
        if not beard or beard > 5:
            sheet.touch(shape((2.8, 5.7), (4.4, 5.0), (5.2, 5.4), (6.2, 5.0), (7.2, 5.7), (5.1, 6.9), each=5), "#c23b33")
        hat(sheet, plume)


def turban(sheet, plume):
    """Many ells of white muslin wound on a cap whose red rod stands up out of it."""
    if plume == "rod":
        rod = Path.polygon(stroke([(1, -22), (2.4, -34), (4, -45)], (3.6, 3.0, 2.0)))
        sheet.lay(rod, "vermilion")
        sheet.outline(rod, 0.5, "#6d160e")
    wound = shape((-10.8, -6.6), (-14, -13), (-13.6, -21), (-6, -27.4), (4, -28), (12.6, -23.6), (14, -15.4), (10.4, -8.6), (0, -9.4), each=6)
    sheet.lay(wound, "lead white")
    with sheet.finish.layer(clip=wound):
        sheet.ink([bend([(-13 + step * 1.6, -5 - step * 2.4), (-3 + step * 1.5, -11 - step * 2.7), (13, -13 - step * 3.0)], each=6)
                   for step in range(6)], 1.6, "#9aa3b5", 0.55)
        sheet.ink([bend([(-14, -10 - step * 3.4), (-4 + step, -13 - step * 3.2), (8 + step, -7.6 - step * 1.2)], each=6) for step in range(5)],
                  0.7, "#6d6a78", 0.9)
    sheet.outline(wound, 0.7, "#5b4a4c")
    if plume == "feather":
        feather(sheet, 4, -26)


def feather(sheet, x, y):
    quill = bend([(x, y), (x + 1, y - 12), (x - 3, y - 22), (x - 11, y - 26)], each=9)
    barbs = [np.array([quill[place], quill[place] + (-3.4 - place * 0.12, 1.5 - place * 0.1), quill[place] + (-6, 6.2)]) for place in range(4, 27)]
    barbs += [np.array([quill[place], quill[place] + (3 , 0.4), quill[place] + (5.4 - place * 0.1, 4.6)]) for place in range(4, 24)]
    sheet.ink(barbs, 0.8, "#2a2628")
    sheet.ink([quill], 0.9, "#efe6da")


def crown(sheet, plume):
    """A lapis cap in a band of gold cut into leaves."""
    cap = shape((-9.5, -9), (-9.4, -16), (-3, -22), (3, -22.4), (9.6, -16), (9.8, -9), each=6)
    sheet.lay(cap, "lapis")
    sheet.outline(cap, 0.7)
    points = [(-12.2, -6.8)]
    for leaf in range(5):
        x = -12.6 + leaf * 5.2
        points += [(x, -12.4), (x + 1.3, -15.4), (x + 2.6, -18.6 - (leaf == 2) * 2.4), (x + 3.9, -15.4), (x + 5.0, -12.4)]
    points += [(12.4, -6.8), (0, -8.8)]
    band = Path.polygon(points)
    for area in band, Path.polygon(stroke([(0, -21), (0.2, -26), (0, -31)], (1.4, 5, 0.6))):
        sheet.lay(area, "orpiment", underdrawn=0.4)
        sheet.gild(area, burnish=1)
        sheet.outline(area, 0.6)
    sheet.touch(Path.circle(0, 0, 1.0), "#b2202c", 1, 1, [(-10 + step * 5.1, -10.8) for step in range(5)])
    feather(sheet, 7, -18)


def sleeve(sheet, line, wide, pigment, color=None, motif=None):
    """An arm: cloth that slopes from the neck along shoulder, elbow and wrist, rucked where it bends."""
    side = np.sign(line[0][0])
    line = bend([(side * 8, line[0][1] - 5), *line], each=8)
    wide = (5, *wide)
    area = paths.union(Path.polygon(stroke(line, wide)), Path.circle(*line[0], wide[0] / 2),
                       Path.polygon(stroke(line[-3:] + (line[-1] - line[-2]) * 0.6, (wide[-1], wide[-1] * 0.92))))
    bent = line[-9]
    way = line[-1] - line[8]
    way = np.array([-way[1], way[0]]) / np.hypot(*way)
    rucks = [[bent + way * reach + (0, step * 3.2 - 4), bent + (step - 1.5, step * 2.2 - 3), bent - way * reach * 0.7 + (0, step * 2.6 - 4)]
             for step, reach in enumerate((5, 7, 6, 4))]
    garment(sheet, area, pigment, rucks, color, motif, 8, 0.8)


def belt(sheet, y, wide):
    band = Path.polygon(stroke(bend([(-wide, y - 1), (0, y + 1.6), (wide, y - 1)]), (4.6, 4.6)))
    sheet.lay(band, "bone black", "#3a4c7c", underdrawn=0.4)
    sheet.outline(band, 0.5)
    for x in -wide * 0.55, 0, wide * 0.55:
        with sheet.at(x, y + 1.2):
            sheet.lay(petals(8, 4.2), "orpiment", underdrawn=0)
            sheet.gild(petals(8, 4.2), burnish=1)
            sheet.outline(petals(8, 4.2), 0.5)
            sheet.touch(Path.circle(0, 0, 1.2), "#7c1820")


def cup(sheet):
    bowl = Path.polygon([(-8, -9), (8, -9), (6, -2), (2.4, 0.6), (3.2, 3), (-3.2, 3), (-2.4, 0.6), (-6, -2)])
    vessel(sheet, bowl, [[(-7, -6), (0, -5.2), (7, -6)]])


def vessel(sheet, area, bands):
    sheet.lay(area, "orpiment", "#b98d35")
    sheet.gild(area, burnish=0.8)
    sheet.ink(bands, 0.6, "#4b2f14")
    sheet.outline(area, 0.7, "#3b2412")


def pomegranate(sheet):
    fruit = Path.polygon([*ring((0, 0), 4.4, -1.1, 5.3, 14), (-1.6, -6.4), (0, -5), (1.6, -6.4)])
    sheet.lay(fruit, "carmine", "#c02c2f", underdrawn=0)
    sheet.touch(Path.ellipse(-1.4, -1.2, 1.4, 1.0), "#f3a58c", 0.8)
    sheet.outline(fruit, 0.5, "#4f0f14")


def lute(sheet):
    with sheet.at(4, 6, 1.0, -0.62):
        neck = Path.polygon(stroke([(8, 0), (40, -1), (58, -2), (63, 3)], (4.2, 3.4, 3.4, 5)))
        belly = shape((-24, 0), (-19, -10), (-6, -12.4), (6, -6), (13, 0), (6, 6), (-6, 12.4), (-19, 10), each=7)
        for part, color in (neck, "#3a2119"), (belly, "#b9793f"):
            sheet.lay(part, "umber", color)
            sheet.outline(part, 0.7)
        sheet.ink([ring((-6, 0), reach, 0, tau) for reach in (3.6, 5)], (0.5, 0.5), "#2b160d")
        sheet.gild(petals(6, 2.8), [(-6, 0)])
        sheet.ink([[(-18, step), (20, step * 0.6), (58, step * 0.5 - 2)] for step in (-1.6, 0, 1.6)], (0.35, 0.35), "#f4e8cd")
        sheet.ink([[(16 + step * 7, -2.4), (16 + step * 7, 2)] for step in range(6)], (0.6, 0.6), "#e2b13d")


def book(sheet):
    for side in -1, 1:
        page = Path.polygon(bend([(0, 0), (side * 9, -4), (side * 18, -1)], each=5).tolist() + bend([(side * 20, 12), (side * 9, 10), (0, 13)], each=5).tolist())
        sheet.lay(page, "lead white", "#f1e3c2")
        sheet.outline(page, 0.6)
        sheet.ink([[(side * 3.4, 2 + step * 2.2), (side * 9, step * 2.2), (side * 15, 1 + step * 2.2)] for step in range(4)], (0.7, 0.7), INK, 0.8)


def tray(sheet):
    dish(sheet, 0, 0)


POSES = {
    "gives": (((-30, 18), (-14, 26), 0.2), ((36, 14), (42, 2), -0.6), pomegranate),
    "talks": (((-32, 20), (-30, 44), 1.4), ((32, 20), (24, 4), -1.2), None),
    "reads": (((-30, 22), (-8, 38), 0.3), ((32, 22), (22, 38), 2.6), book),
    "plays": (((-32, 20), (-6, 36), 0.3), ((33, 14), (38, 6), 2.2), lute),
    "drinks": (((-32, 20), (-34, 44), 1.6), ((34, 20), (16, 12), 3.6), cup),
    "bears": (((-28, 22), (-6, 26), 0.1), ((28, 22), (14, 28), 2.9), tray),
    "rests": (((-31, 20), (-18, 40), 0.5), ((31, 20), (18, 40), 2.6), None),
}


def person(sheet, x, y, scale, facing, pose, robe, coat, motif=FLOWER, hat=turban, plume="rod", beard=0, tilt=0.0, stands=False):
    """Someone seated with the legs folded under, or standing, built from the seat up as the brush lays it."""
    (inner, inner_wrist, inner_turn), (outer, outer_wrist, outer_turn), held = POSES[pose]
    with sheet.at(x, y, scale, 0, facing):
        if stands:
            for side in -1, 1:
                boot = shape((side * 9 - 5, 104), (side * 9 + 5, 104), (side * 9 + 12, 114), (side * 9 - 5, 114), each=5)
                garment(sheet, boot, "bone black")
            skirt = shape((-15, 36), (15, 36), (19, 66), (27, 104), (14, 109), (0, 107), (-14, 109), (-27, 104), (-19, 66), each=7)
            folds = [[(step * 2.6, 40), (step * 3.4, 70), (step * 5.6, 104)] for step in (-3.4, -1.7, 0, 1.8, 3.6)]
        else:
            skirt = shape((-19, 34), (-34, 48), (-50, 62), (-50, 77), (-34, 86), (-8, 85), (6, 89), (30, 87), (50, 79), (51, 63), (35, 48), (19, 34), each=7)
            folds = [[(-46, 66), (-30, 62), (-12, 66)], [(-46, 72), (-28, 71), (-8, 78)], [(46, 66), (28, 62), (10, 66)], [(47, 72), (28, 73), (6, 76)],
                     [(-14, 44), (-24, 54), (-38, 60)], [(14, 44), (24, 54), (38, 60)], [(4, 50), (2, 64), (-10, 74)], [(44, 78), (14, 78), (-26, 84)]]
        garment(sheet, skirt, *robe[:1], folds, *robe[1:], motif=motif)
        if not stands:
            toe = shape((-22, 84), (-34, 82), (-41, 86), (-30, 90), each=5)
            garment(sheet, toe, "vermilion")
        if held is lute:
            sleeve(sheet, [(17, 0), outer, outer_wrist], (14, 13, 7), *robe)
        torso = shape((-6, -9), (-17, -5), (-23, 3), (-20, 22), (-18, 41), (0, 44), (18, 41), (20, 22), (23, 3), (17, -5), (6, -9), each=6)
        garment(sheet, torso, *robe[:1], [[(-16, 30), (-7, 34), (0, 40)], [(16, 30), (7, 34), (1, 40)]], *robe[1:], motif=motif)
        if coat:
            hem = 100 if stands else 72
            flare = 24 if stands else 44
            for side in -1, 1:
                panel = shape((side * 5, -11), (side * 17, -6), (side * 24, 6), (side * 22, 30), (side * (flare - 8), hem * 0.72), (side * flare, hem),
                              (side * (flare - 16), hem + 3), (side * 11, 40), (side * 8, 14), each=6)
                garment(sheet, panel, *coat[:1], [[(side * 17, 6), (side * 18, 34), (side * (flare - 8), hem - 6)], [(side * 12, 20), (side * 15, 44), (side * (flare - 14), hem - 4)]],
                        *coat[1:], motif=SCROLL, spacing=11.5, scale=0.9)
                edge = bend([(side * 5, -11), (side * 8, 14), (side * 11, 40), (side * (flare - 15), hem + 2)])
                sheet.gild(Path.polygon(stroke(edge, (1.8, 1.8))))
        else:
            for button in range(6):
                sheet.gild(Path.circle(0.4, button * 6.4, 1.3))
        collar = Path.polygons([stroke([(side * 5.4, -11), (side * 3.4, -5), (0.6, 0)], (2.8, 2.2)) for side in (-1, 1)])
        sheet.lay(collar, "lead white", underdrawn=0)
        sheet.outline(collar, 0.4)
        belt(sheet, 38, 18)
        arm = coat or robe
        hand(sheet, *inner_wrist, inner_turn)
        sleeve(sheet, [(-17, 2), inner, inner_wrist], (13, 14, 7), *(robe if coat else arm))
        head(sheet, tilt, beard, hat, plume)
        if held:
            with sheet.at(*((outer_wrist[0] + inner_wrist[0]) / 2, 36) if held in (book, tray) else (6, 32) if held is lute else (outer_wrist[0] + (7 if held is pomegranate else -9), outer_wrist[1] - 7)):
                held(sheet)
        if held is not lute:
            sleeve(sheet, [(17, 2), outer, outer_wrist], (13, 14, 7), *(robe if coat else arm))
        hand(sheet, *outer_wrist, outer_turn)
        if held is lute:
            hand(sheet, *inner_wrist, inner_turn)
        if coat:
            for side, elbow in (-1, inner), (1, outer):
                cap = np.array([(side * 17, 1), ((side * 18 + elbow[0]) / 2, elbow[1] * 0.45), np.array(elbow) - (0, 3)])
                sleeve(sheet, cap, (13, 16, 17), *coat)


# ---- What is set out on the grass.


def turned(half):
    """What a lathe leaves of half an outline."""
    half = bend(half, each=6)
    return Path.polygon(np.vstack([half, half[::-1] * (-1, 1)]))


def dish(sheet, x, y):
    with sheet.at(x, y):
        plate = shape((-19, -2), (0, -5), (19, -2), (14, 4.4), (0, 6), (-14, 4.4), each=6)
        sheet.lay(plate, "indigo")
        sheet.outline(plate, 0.6)
        sheet.ink([bend([(-15, 1), (0, 3.4), (15, 1)])], 0.9, "#c9a14d")
        for fruit in (-11, -4), (11, -4), (-3.6, -5.4), (4.2, -5.4), (0, -10):
            with sheet.at(*fruit):
                pomegranate(sheet)


def ewer(sheet, x, y, scale=1.0):
    with sheet.at(x, y, scale):
        stand = Path.polygon([(-24, 12), (24, 12), (27, 20), (-27, 20)])
        vessel(sheet, stand, [[(-22, 15), (22, 15)], *([(-23 + step * 5, 19), (-20.5 + step * 5, 15.6), (-18 + step * 5, 19)] for step in range(9))])
        body = turned([(0.6, -46), (2.2, -45), (1.5, -40), (3.2, -37), (1.4, -34), (1.4, -14), (4.6, -8), (13, 1), (13.4, 7), (8, 12)])
        vessel(sheet, body, [bend([(-reach, y), (0, y + 2.4), (reach, y)], each=5) for reach, y in ((4, -8), (9, -3), (12.4, 2), (12.6, 7))])
        sheet.touch(FLOWER, "#4b2f14", 0.9, 1, [(-7, 5.6), (0, 6.8), (7, 5.6)], scale=0.8)
        pot = turned([(0.8, -7), (2.4, -5), (2.6, -2), (6, 2), (6, 8), (4, 12)])
        with sheet.at(20, 0, 0.9):
            vessel(sheet, pot, [[(-6, 4), (0, 5), (6, 4)]])


def carpet(sheet, x, y, across, down, field, border):
    """A carpet is seen from above, though who sits on it is seen from the front."""
    fringe = [[(x + step, y + down), (x + step + 0.4, y + down + 5)] for step in np.arange(1, across, 2.6)]
    sheet.ink(fringe + [[(step, y), (step - 0.4, y - 4)] for step in np.arange(x + 1, x + across, 2.6)], (0.8, 0.6), "#efe2c0")
    whole, inner = Path.rect(x, y, across, down), Path.rect(x + 13, y + 13, across - 26, down - 26)
    sheet.lay(whole, border)
    sheet.lay(inner, field)
    places = np.array([(x + 13 + (column + 0.5 + row % 2 / 2) * 11, y + 13 + (row + 0.6) * 9) for row in range(int(down / 9)) for column in range(int(across / 11))])
    with sheet.gold.layer(clip=inner), sheet.finish.layer(clip=inner):
        sheet.gild(SPRIG, places, scale=1.0)
        sheet.touch(FLOWER, "#f0d9c0", 0.95, 1, places + [5.5, 0], scale=0.8)
    for start, end in ((x, y + 6.5), (x + across, y + 6.5)), ((x, y + down - 6.5), (x + across, y + down - 6.5)), (
            (x + 6.5, y), (x + 6.5, y + down)), ((x + across - 6.5, y), (x + across - 6.5, y + down)):
        long = np.hypot(end[0] - start[0], end[1] - start[1])
        count = round(long / 13)
        with sheet.at(*start, 1, 0 if start[1] == end[1] else pi / 2):
            stem, _, _ = vine(long, 4.4, count)
            sheet.gild(strokes([stem], (0.8, 0.8)))
            sheet.touch(petals(5, 2.4), "#e9b7a6", 1, 1, [((step + 0.5) * long / count, 0) for step in range(count)])
    for inset, wide in (0.8, 1.5), (12.4, 1.2):
        edge = paths.subtract(Path.rect(x + inset - wide, y + inset - wide, across - 2 * (inset - wide), down - 2 * (inset - wide)),
                              Path.rect(x + inset, y + inset, across - 2 * inset, down - 2 * inset))
        sheet.gild(edge)
    sheet.outline(whole, 0.7)
    sheet.outline(inner, 0.6)


def fire(sheet, x, y, scale):
    """Logs thrown across one another, and tongues that rise from them: gold and red by turns, the hottest before the rest."""
    chance = sheet.chance
    with sheet.at(x, y, scale):
        for reach, alpha in (56, 0.1), (42, 0.12), (30, 0.14):
            sheet.touch(Path.ellipse(0, 12, reach, reach * 0.36), "#3a2a22", alpha)
        for log in range(17):
            way = chance.normal(0, 0.42) + (log % 2) * pi
            middle = np.array([chance.uniform(-30, 30), chance.uniform(12, 25)])
            along = np.array([cos(way), sin(way)]) * chance.uniform(17, 30)
            line = bend([middle - along, middle + chance.normal(0, 2, 2), middle + along], each=6)
            wood = Path.polygon(stroke(line, (chance.uniform(5, 8), 4.4, 2.0)))
            sheet.lay(wood, "umber", tone("#8a5b3e", "#d9b083", chance.uniform(0, 0.5)))
            sheet.ink([line + (0, step) for step in (-1.3, 0.2, 1.4)], 0.6, "#4a2a1a", 0.8)
            sheet.outline(wood, 0.6, "#3a1e12")
        smoke = []
        for _ in range(30):
            # It goes up in two bends and then winds in, tighter as it cools.
            hand, along = chance.choice([-1, 1]), np.linspace(0, 1, 40)
            way = -pi / 2 + hand * (0.7 * np.sin(along * 9) + 19 * np.maximum(along - 0.6, 0) ** 1.6)
            start = chance.uniform(-34, 34)
            rise = chance.uniform(52, 82) / 40 * (1.12 - along * 0.55)
            smoke.append(np.cumsum(np.column_stack([np.cos(way), np.sin(way)]) * rise[:, None], 0) + (start, -46 + abs(start) * 0.9))
        sheet.ink(smoke, 0.75, "#5d4c40", 0.75)
        sheet.gild(strokes(smoke[::3], 0.8))
        kinds = [("orpiment", None, 1.0, 34), ("vermilion", "#b8301c", 0.92, 30), ("orpiment", None, 0.84, 16), ("vermilion", None, 0.76, 34),
                 ("vermilion", "#f0803a", 0.55, 32), ("orpiment", "#f6cf62", 0.4, 22), ("vermilion", "#f08a3a", 0.3, 20)]
        for pigment, color, high, count in kinds:
            for start in chance.permutation(np.linspace(-1, 1, count)):
                start = start * 33 * (0.7 + 0.3 * high) + chance.normal(0, 1.5)
                tall = high * chance.uniform(70, 106) * (1 - 0.0105 * abs(start))
                sway = chance.choice([-1, 1]) * chance.uniform(3, 7.5) * high
                base = np.array([start, 17 - abs(start) * 0.1 + chance.uniform(-4, 4)])
                # Each leans the farther out the nearer the edge it is lit, and comes to a tip that turns.
                line = bend([base, base + (start * 0.34 + sway, -tall * 0.3), base + (start * 0.6 - sway * 0.8, -tall * 0.62),
                             base + (start * 0.74 + sway * 0.4, -tall * 0.86), base + (start * 0.8 + sway * 1.5, -tall)], each=5)
                tongue = Path.polygon(stroke(line, np.array((5.5, 11, 9.5, 5.5, 2.4, 0.2)) * (0.38 + 0.66 * high)))
                sheet.lay(tongue, pigment, color, underdrawn=0.5)
                if pigment == "orpiment":
                    sheet.gild(tongue, burnish=0.7, burning=1.0)
                else:
                    sheet.ink([line[2:-3] + (-0.8, 0)], 1.3, "#ffd27a", 0.75)
                sheet.outline(tongue, 0.45, "#6b1a10", 0.85)


HIND = [(-8, 9), (-24, 9), (-37, 10), (-46, 3), (-43, -7), (-34, -14), (-18, -13), (2, -13)]
# How a deer holds its neck: the outline from the withers round to the belly, then two ears, the eye, the nose and the mouth.
STANCES = {
    "looks": ([(14, -17), (22, -30), (27, -43), (34, -50), (41, -49), (48, -42), (56, -37.5), (55, -34.5), (47, -34), (40, -35), (37, -25), (34, -10),
               (27, 6), (12, 12)], ([(33, -48), (28, -56), (22, -58)], [(37, -49), (36, -58), (32, -63)]), (42.4, -43.8), (55, -36.6),
              [(48, -35.6), (52, -35.4), (55, -35)]),
    "turns": ([(13, -18), (17, -31), (19, -44), (13, -50), (4, -47), (-6, -39), (-5, -36), (4, -37), (10, -36), (12, -30), (24, -33), (30, -26), (32, -12),
               (27, 6), (12, 12)], ([(16, -48), (22, -55), (29, -56)], [(13, -50), (15, -59), (20, -63)]), (6.4, -43.6), (-5, -38.2),
              [(3, -38), (-1, -37.4), (-4, -37)]),
    "grazes": ([(13, -14), (25, -6), (34, 9), (41, 22), (49, 31), (55, 41), (52, 44.6), (45, 41), (37, 35), (31, 24), (24, 13), (12, 12)],
               ([(37, 21), (30, 16), (23, 19)], [(40, 22), (39, 12), (43, 6)]), (43.6, 30.4), (53.6, 42), [(44, 38), (48, 40), (52, 43)]),
}


def deer(sheet, x, y, scale, facing, color, stance, horned):
    chance = sheet.chance
    front, ears, eye, nose, mouth = STANCES[stance]
    with sheet.at(x, y, scale, 0, facing):
        limbs = [([(-29, 4), (-34, 20), (-25, 30), (-27, 47)], (15, 8, 4.2, 3)), ([(12, 6), (11, 26), (6, 34), (12, 47)], (9, 5.2, 3.8, 3)),
                 ([(-34, 2), (-42, 19), (-35, 30), (-39, 48)], (19, 9, 4.6, 3.2)), ([(21, 5), (23, 26), (21, 48)], (12, 5, 3.4))]
        for index, (line, wide) in enumerate(limbs):
            leg = Path.polygon(stroke(bend(line), wide))
            sheet.lay(leg, "umber", tone(color, "#5c3a28", 0.0 if index > 1 else 0.28))
            sheet.outline(leg, 0.55, "#4e2f20")
            foot = np.array(line[-1])
            sheet.lay(Path.polygon([foot + (-2, -3), foot + (2, -3), foot + (3, 1.6), foot + (-2.4, 1.6)]), "bone black", underdrawn=0)
        antlers = []
        for lean in (0.0, 7.0) if horned else ():
            root = np.mean([ears[0][0], ears[1][0]], 0)
            way = np.sign(ears[0][0][0] - ears[0][2][0])
            beam = bend([root + (0, -1), root + (way * (lean - 6), -13), root + (way * (lean - 3), -27), root + (way * (lean + 8), -37)], each=7)
            antlers.append((beam, (2.8, 1.0)))
            antlers += [(bend([beam[place], beam[place] + (way * reach, -7), beam[place] + (way * reach * 1.3, -14)], each=4), (1.8, 0.4))
                        for place, reach in ((4, 6), (10, -7), (15, -6))]
        if horned:
            sheet.lay(Path.polygons([stroke(line, wide) for line, wide in antlers]), "umber", "#5a3a28", underdrawn=0.4)
        tail = shape((-44, -6), (-49, -4), (-50, 4), (-46, 6), (-44, 0), each=5)
        body = shape(*HIND, *front, each=7)
        for part, shade in (tail, tone(color, "#ffffff", 0.4)), (body, color):
            sheet.lay(part, "umber", shade)
        with sheet.finish.layer(clip=body):
            for reach, alpha in (9, 0.2), (6, 0.3), (3, 0.35):
                sheet.outline(body, reach, tone(color, "#fff2dc", 0.75), alpha)
            hairs = chance.uniform((-46, -52), (56, 46), (700, 2))
            sheet.touch(Path.polygon(stroke([(0, 0), (1.8, 0.5), (3.6, 1.6)], 0.55)), tone(color, "#4a2817", 0.7), 0.55, 1, hairs)
            if horned:
                spots = np.array([(-36 + step * 7.2 + row % 2 * 3.4, -9 + row * 4.6) for row in range(4) for step in range(8)])
                sheet.touch(Path.ellipse(0, 0, 1.6, 1.1), "#fff4e2", 0.95, 1, spots + chance.normal(0, 0.7, spots.shape))
            sheet.ink([bend([(-22, -8), (-19, 0), (-26, 8)]), bend([(18, -10), (22, -2), (18, 8)])], 0.9, "#4e2f20", 0.7)
        for part in tail, body:
            sheet.outline(part, 0.65, "#4e2f20")
        for ear in ears:
            lobe = Path.polygon(stroke(bend(ear), 6))
            sheet.lay(lobe, "umber", color, underdrawn=0.4)
            sheet.outline(lobe, 0.5, "#4e2f20")
        sheet.touch(Path.ellipse(*eye, 2.3, 1.4), INK)
        sheet.touch(Path.circle(eye[0] + 0.6, eye[1] - 0.5, 0.45), "#fff8ec")
        sheet.touch(Path.ellipse(*nose, 1.4, 1.1), INK)
        sheet.ink([bend(mouth)], 0.6, "#4e2f20")


def cloud(sheet, x, y, scale, across=1):
    """A cloud in the manner that came from China: curls that wind in on themselves, and one long tail of wind."""
    with sheet.at(x, y, scale, 0, across):
        curls = [((0, 0), 8), ((14, -6), 10), ((31, -2), 9), ((21, 8), 7), ((44, 4), 6.4), ((7, 11), 5.6)]
        lines = []
        for (left, top), size in curls:
            angles = np.linspace(-pi, 2.6 * pi, 46)
            lines.append(np.column_stack([np.cos(angles), np.sin(angles)]) * (size * np.linspace(1, 0.14, 46))[:, None] + (left, top))
        tails = [bend([(48, 8), (62, 14 + step * 2), (78, 8 + step * 3), (100 - step * 7, 14 + step * 4)], each=8) for step in range(4)]
        mass = Path.polygons([line[:26] for line in lines])
        sheet.lay(mass, "azurite", "#b9cbe9")
        sheet.ink(lines, (0.7, 1.7, 1.2), "#ffffff")
        sheet.ink([line * 0.93 + (0.6, 0.9) for line in lines], (0.4, 0.9, 0.5), "#6d86c4", 0.9)
        sheet.ink(tails, 1.8, "#eef3fb", 0.95)


# ---- The illuminator: everything is wound from circles that touch, and fits a whole number of times.


def vine(long, half, count, hand=1, turns=1.35):
    """A stem that waves along a band, ``count`` circles that touch, and in each a tendril wound the other way from the last.

    It answers the stem as one line, the tendrils, and where leaves part from them as rows of x, y and a heading.
    """
    step = long / count
    reach = min(half, step / 2)
    stem, tendrils, leaves = [], [], []
    for turn in range(count):
        side = hand if turn % 2 else -hand
        middle = (turn + 0.5) * step
        angles = np.linspace(pi, -turns * tau, 72)
        size = reach * np.where(angles > 0, 1, np.exp(angles / tau * 1.25))
        winding = np.column_stack([middle + size * np.cos(angles) * np.where(angles > 0, step / 2 / reach, 1 + (step / 2 / reach - 1) * np.exp(angles)), side * size * np.sin(angles)])
        over = angles > 0
        stem.append(winding[over])
        tendrils.append(winding[~over])
        for place in range(16, 62, 7):
            way = winding[place + 1] - winding[place - 1]
            for lean in (0.85, -0.85) if place < 34 else (0.85 * side,):
                leaves.append((*winding[place], np.arctan2(way[1], way[0]) + lean))
    return np.vstack(stem), tendrils, np.array(leaves)


def frame(sheet, x, y, across, down, inset, wide, pigment, color=None):
    ruled = paths.subtract(Path.rect(x - inset - wide, y - inset - wide, across + 2 * (inset + wide), down + 2 * (inset + wide)),
                           Path.rect(x - inset, y - inset, across + 2 * inset, down + 2 * inset))
    if pigment == "gold":
        sheet.gild(ruled, burnish=0.5, turn=GILDING[0])
    else:
        sheet.lay(ruled, pigment, color, underdrawn=0)


# The rules round the block from within: what each is drawn in and how wide, in units. A black hairline shuts in the gold.
RULES = (("bone black", 0.6), ("gold", 3.0), ("bone black", 0.6), ("malachite", 1.8), ("bone black", 0.5), ("vermilion", 1.5),
         ("bone black", 0.5), ("gold", 1.8), ("bone black", 0.6))
BORDER, OUTER = 38, (("bone black", 0.6), ("gold", 2.6), ("bone black", 0.6), (None, 2.4), ("lapis", 0.9))
FRAMED = sum(wide for _, wide in RULES)


def ruling(sheet, rectangle, rules, reached=0.0):
    for pigment, wide in rules:
        if pigment:
            frame(sheet, *rectangle, reached, wide, pigment)
        reached += wide
    return reached


def illuminated(sheet, long, count, half, ground="lapis"):
    """One band of the border from its start to its end: two vines on each other's counter-beat, of gold and of flowers."""
    stem, tendrils, leaves = vine(long, half, count)
    buds = leaves[4::9]
    sheet.gild(strokes([stem], (1.3, 1.3)))
    sheet.gild(strokes(tendrils, (1.2, 0.7)))
    sheet.gild(BLADE, leaves[:, :2], rotate=leaves[:, 2], scale=0.42)
    step = long / count
    middles = np.column_stack([(np.arange(count) + 0.5) * step, np.zeros(count)])
    crossing = np.column_stack([np.arange(1, count) * step, np.zeros(count - 1)])
    for index, (places, color, number, reach) in enumerate(((middles[0::3], "#e98a72", 6, 5.4), (middles[1::3], "#f2ead8", 8, 5.0),
                                                           (middles[2::3], "#e2b13d", 5, 5.4))):
        blossom(sheet, places, reach, color, np.arange(len(places)) * 0.4, 1.0, number, "#7c1820" if index == 2 else "#e2b13d")
    tips = buds[:, :2] + np.column_stack([np.cos(buds[:, 2]), np.sin(buds[:, 2])]) * half * 0.2
    sheet.touch(petals(3, 2.6), "#ef9d86", 1, 1, tips, rotate=buds[:, 2])
    sheet.touch(Path.circle(0, 0, 0.8), "#fff4e2", 1, 1, tips)
    # The split palmettes of the heavier vine stand where the stem crosses the middle, by turns up and down.
    for side in -1, 1:
        placed = crossing[(0 if side < 0 else 1)::2] + (0, side * half * 0.42)
        sheet.lay(PALMETTE, "azurite", "#9db4e2", placed, underdrawn=0, rotate=side * 0.5, scale=[(0.95, 0.95 * side)] * len(placed))
        sheet.touch(PALMETTE, "#ffffff", 0.7, 1, placed + (1.2, 0), rotate=side * 0.5, scale=[(0.55, 0.5 * side)] * len(placed))


def star(sheet, x, y, reach, points=8):
    """Two squares turned in one another, and what they shut in."""
    with sheet.at(x, y):
        whole = shapes.star(points, inner_radius=0.77, radius=reach)
        sheet.lay(whole, "carmine")
        sheet.gild(paths.subtract(whole, paths.offset(whole, -1.8)), burnish=1)
        sheet.lay(shapes.star(points, inner_radius=0.7, radius=reach * 0.62), "lapis", underdrawn=0)
        sheet.gild(petals(points, reach * 0.4), burnish=1)
        sheet.touch(petals(points, reach * 0.2), "#f7efe0")
        sheet.outline(whole, 0.7)


def rays(sheet, x, y, across, down, spacing=11.0):
    """The fine blue rays an illuminated border sends out into the margin, long and short by turns."""
    for start, end, away in ((x, y), (x + across, y), (0, -1)), ((x, y + down), (x + across, y + down), (0, 1)), (
            (x, y), (x, y + down), (-1, 0)), ((x + across, y), (x + across, y + down), (1, 0)):
        start, end, away = np.array(start), np.array(end), np.array(away)
        count = 2 * round(np.hypot(*(end - start)) / spacing / 2)
        feet = start + (end - start) * (np.arange(count + 1)[:, None] / count)
        long = np.where(np.arange(count + 1) % 4 == 0, 25, np.where(np.arange(count + 1) % 2 == 0, 15, 8))[:, None]
        lines = [np.array([foot, foot + away * reach]) for foot, reach in zip(feet, long)]
        turn = PAINTING[0] + 0.06
        for pen, color in (sheet.body, "#4a49a8"), (sheet.turn, (turn, 0.2, 0.0)):
            pen.fill(color)
            pen.path(Path.polygons([stroke(line, (0.7, 0.5)) for line in lines]))
            pen.instances(petals(3, 2.6), (feet + away * long)[::4], rotate=np.arctan2(away[1], away[0]))
            pen.instances(Path.circle(0, 0, 1.0), (feet + away * long * 0.62)[::4])
            pen.instances(Path.circle(0, 0, 1.0), (feet + away * long)[2::4])


def border(sheet):
    """Lapis round the block, the vine of each side as often as it goes, and a star where two of them meet."""
    x, y, across, down = BLOCK[0] - FRAMED, BLOCK[1] - FRAMED, BLOCK[2] + 2 * FRAMED, BLOCK[3] + 2 * FRAMED
    whole = (x - BORDER, y - BORDER, across + 2 * BORDER, down + 2 * BORDER)
    edge = sum(wide for _, wide in OUTER)
    rays(sheet, whole[0] - edge, whole[1] - edge, whole[2] + 2 * edge, whole[3] + 2 * edge)
    sheet.lay(paths.subtract(Path.rect(*whole), Path.rect(x, y, across, down)), "lapis")
    for inset in 3.2, BORDER - 4.4:
        frame(sheet, x, y, across, down, inset, 1.0, "gold")
    half, middle = (BORDER - 9) / 2, BORDER / 2
    counts = []
    for start, turn, long, side in (((x, y - middle), 0, across, 1), ((x, y + down + middle), 0, across, -1),
                                    ((x - middle, y), pi / 2, down, -1), ((x + across + middle, y), pi / 2, down, 1)):
        counts.append(2 * round(long / (half * 2.3) / 2) + 1)
        with sheet.at(*start, 1, turn, 1):
            illuminated(sheet, long, counts[-1], half * 0.94)
    for corner in ((x - middle, y - middle), (x + across + middle, y - middle), (x - middle, y + down + middle), (x + across + middle, y + down + middle)):
        square = Path.rect(corner[0] - middle + 1, corner[1] - middle + 1, BORDER - 2, BORDER - 2)
        sheet.lay(square, "bone black", underdrawn=0)
        sheet.gild(paths.subtract(square, paths.offset(square, -1.6)))
        star(sheet, *corner, middle - 4)
    ruling(sheet, whole, OUTER)
    ruling(sheet, BLOCK, RULES)
    return counts


def medallions(sheet):
    """What stands in the margin beside the border at three heights, on the thread of its longest ray."""
    left, top, across, down = BLOCK
    out = FRAMED + BORDER + 7
    for share in 0.14, 0.5, 0.86:
        x, y = left + across + out + 42, top + down * share
        tips = [np.array([(x, y + side * 23), (x, y + side * 44)]) for side in (-1, 1)]
        for pen, color in (sheet.body, "#4a49a8"), (sheet.turn, (PAINTING[0] + 0.06, 0.2, 0.0)):
            pen.fill(color)
            pen.path(Path.polygons([stroke(line, (0.9, 0.7)) for line in tips]))
            pen.instances(petals(3, 3.4), [tip[1] for tip in tips], rotate=pi / 2)
        star(sheet, x, y, 21)


def cartouche(sheet, middle, across, down):
    """The ground of a title: circles in a row that touch and swell to the middle, joined to one outline."""
    count = 7
    reach = [down / 2 * (0.62 + 0.38 * sin(pi * (step + 0.5) / count)) for step in range(count)]
    places = np.linspace(-1, 1, count) * (across / 2 - reach[0])
    lobes = paths.union(*(Path.circle(middle[0] + place, middle[1], size) for place, size in zip(places, reach)))
    tips = [Path.polygon([(middle[0] + side * (across / 2 - 6), middle[1] - 13), (middle[0] + side * (across / 2 + 16), middle[1]),
                          (middle[0] + side * (across / 2 - 6), middle[1] + 13)]) for side in (-1, 1)]
    return paths.union(lobes, *tips)


def heading(sheet):
    """The title panel: white on gold, on lapis wound with two vines and a ribbon of cloud."""
    left, top, across, _ = BLOCK
    down = HEADING * LINE - 4
    panel = Path.rect(left, top, across, down)
    sheet.lay(panel, "lapis")
    middle = np.array([left + across / 2, top + down / 2])
    with sheet.within(panel):
        for y, hand, count in (top + down * 0.17, 1, 15), (top + down * 0.5, -1, 15), (top + down * 0.83, 1, 15):
            with sheet.at(left + 8, y):
                illuminated(sheet, across - 16, count, down * 0.158)
        for side in -1, 1:
            for y in -1, 1:
                line = bend([middle + (side * 340, y * 5), middle + (side * 326, y * 28), middle + (side * 296, y * 20), middle + (side * 268, y * 40),
                             middle + (side * 238, y * 60), middle + (side * 204, y * 50), middle + (side * 176, y * 62), middle + (side * 140, y * 66)], each=9)
                cloud_band(sheet, line)
    ground = cartouche(sheet, middle, 440, 116)
    for grown_by, pigment, color in (5.0, "vermilion", None), (3.4, "bone black", None):
        sheet.lay(paths.offset(ground, grown_by, linejoin="round"), pigment, color)
    sheet.lay(ground, "orpiment", "#a5802f")
    sheet.gild(ground, burnish=0.35)
    with sheet.at(middle[0] - 205, middle[1]), sheet.finish.layer(clip=ground.transformed((1, 0, 0, 1, 205 - middle[0], -middle[1]))):
        stem, tendrils, leaves = vine(410, 27, 8)
        sheet.touch(strokes([stem, *tendrils], (0.9, 0.5)), "#5c3d18", 0.75)
        sheet.touch(BLADE, "#5c3d18", 0.75, 1, leaves[:, :2], rotate=leaves[:, 2], scale=0.7)
        sheet.touch(petals(6, 5), "#a3222f", 0.85, 1, [((step + 0.5) * 410 / 8, 0) for step in range(8)])
    lettered(sheet, TITLE, middle, 88, "lead white", halo=3.4)
    ruling(sheet, (left, top, across, down), RULES[:3], -RULES[1][1] - 1.2)
    frame(sheet, left, top, across, down, 0, 0.7, "bone black")


def cloud_band(sheet, line):
    """A ribbon of cloud, white with a blue edge, that knots itself into three curls wherever it turns."""
    knots = [(line[place], line[place + 1] - line[place - 1]) for place in (9, 27, 45)]
    heads = [knot + np.array([cos(way), sin(way)]) * 4.6 for knot, along in knots
             for way in np.arctan2(along[1], along[0]) + np.array([0, tau / 3, -tau / 3])]
    ribbon = paths.union(Path.polygon(stroke(line, (1.5, 6, 4.6, 7, 4.6, 6, 4, 1))), *(Path.circle(*head, 4.4) for head in heads))
    sheet.lay(ribbon, "lead white")
    with sheet.finish.layer(clip=ribbon):
        sheet.outline(ribbon, 2.6, "#8da4dc", 0.6)
    sheet.ink([head + ring((0, 0), 1, turn, 5.6, 16) * np.linspace(3.2, 0.5, 16)[:, None] for turn, head in enumerate(heads)], (0.4, 0.8, 0.5), "#3d3f8c")
    sheet.outline(ribbon, 0.6, "#23245e")


def lettered(sheet, words, middle, size, pigment, halo):
    """A title written large: its letters laid as body colour, and shut in by a black line as gold is."""
    line = text.layout(words, font_family=NASTALIQ, font_size=size, lang="fa").outline()
    x, y, across, down = line.bounds()
    line = line.transformed((1, 0, 0, 1, middle[0] - x - across / 2, middle[1] - y - down / 2))
    sheet.outline(line, halo, INK, 0.85)
    sheet.touch(line, PIGMENTS[pigment][0])
    return line


def columns():
    """Where each column of the block begins, and how wide they are."""
    left, _, across, _ = BLOCK
    wide = (across - GUTTER * (COLUMNS - 1)) / COLUMNS
    return [left + step * (wide + GUTTER) for step in range(COLUMNS)], wide


def dividers(sheet, top, down):
    """Between the columns of verse, lozenges end to end in two rails of lapis, each with a vine of its own."""
    starts, wide = columns()
    kinds = cycle((("orpiment", "#a5802f"), ("carmine", None), ("orpiment", "#a5802f"), ("bone black", None), ("orpiment", "#a5802f"), ("lapis", None)))
    count = WRITTEN + 1
    step = down / count
    for index, start in enumerate(starts[1:]):
        x = start - GUTTER / 2
        rail = Path.rect(x - GUTTER / 2 + 1, top, GUTTER - 2, down)
        sheet.lay(rail, "lapis")
        for _ in range(index):
            next(kinds)
        for panel in range(count):
            y, half = top + panel * step, GUTTER / 2 - 3
            pigment, color = next(kinds)
            lozenge = Path.polygon([(x, y + 1), (x + half, y + 9), (x + half, y + step - 9), (x, y + step - 1), (x - half, y + step - 9), (x - half, y + 9)])
            sheet.lay(lozenge, pigment, color, underdrawn=0.4)
            if color:
                sheet.gild(lozenge, burnish=0.3)
            with sheet.at(x, y + 7, 1, pi / 2):
                stem, tendrils, leaves = vine(step - 14, half - 1.5, 3)
                if color:
                    sheet.touch(strokes([stem, *tendrils], (0.7, 0.45)), "#2f5a3f")
                    sheet.touch(BLADE, "#2f5a3f", 1, 1, leaves[::2, :2], rotate=leaves[::2, 2], scale=0.26)
                else:
                    sheet.gild(strokes([stem, *tendrils], (0.8, 0.5)))
                    sheet.gild(BLADE, leaves[::2, :2], rotate=leaves[::2, 2], scale=0.26)
                blossom(sheet, [((place + 0.5) * (step - 14) / 3, 0) for place in range(3)], 3.4, "#d9482f" if color else "#efc9b8", 0.3, 1.0, 5)
            sheet.outline(lozenge, 0.7)
            for side in -1, 1:
                sheet.touch(Path.circle(0, 0, 0.85), "#fdf7ea", 1, 1, [(x + side * (half - 1.4), y + 2), (x + side * (half - 1.4), y - 2), (x + side * (half - 4), y)])
        for side in -1, 1:
            frame(sheet, x + side * (GUTTER / 2 - 0.9), top, 0, down, 0, 0.9, "gold")


# ---- The scribe, and what he writes on.


def sprinkle(sheet):
    """Gold leaf rubbed through a sieve on wet size: torn flecks, thick in the margins and fine where words will stand."""
    chance, (x, y, across, down) = sheet.chance, BLOCK
    flecks = []
    for corners in 5, 6, 7, 8, 9:
        reach = chance.uniform(0.35, 1.25, corners)
        angles = np.sort(chance.uniform(0, tau, corners))
        flecks.append(Path.polygon(np.column_stack([np.cos(angles), np.sin(angles)]) * reach[:, None]))
    places = chance.uniform((0, 0), LEAF, (52000, 2))
    size = chance.lognormal(0.0, 0.5, len(places))
    inside = np.all((places > (x, y)) & (places < (x + across, y + down)), 1)
    size[inside] *= 0.5
    lean = chance.uniform(0.35, 1, len(places))
    for kind, fleck in enumerate(flecks):
        some = np.arange(len(places)) % len(flecks) == kind
        shade = np.column_stack([np.zeros(some.sum()), np.zeros(some.sum()), lean[some]])
        sheet.sprinkled.instances(fleck, places[some], rotate=chance.uniform(0, tau, some.sum()),
                                  scale=np.column_stack([size[some] * 1.35, size[some] * chance.uniform(0.5, 1.1, some.sum())]), fill=shade)
    return len(places)


def write(sheet):
    """Sixteen half lines in one hand and one size, each let out between its words until it fills its column."""
    lines = [verse.translate(UNWRITTEN) for verse in VERSES]
    starts, wide = columns()
    room = wide - 13
    longest = max(text.layout(line, font_family=NASTALIQ, font_size=20, lang="fa").width for line in lines)
    size = 20 * room / longest
    top = BLOCK[1] + (LINES - WRITTEN) * LINE
    sheet.written.fill("white")
    for index, line in enumerate(lines):
        plain = text.layout(line, font_family=NASTALIQ, font_size=size, lang="fa")
        larger = min(room / plain.width, 1.14)
        let_out = (room - plain.width * larger) / line.count(" ")
        set_out = text.layout(line, font_family=NASTALIQ, font_size=size * larger, lang="fa", word_spacing=let_out)
        x = starts[COLUMNS - 1 - index % COLUMNS] + wide - 6 - set_out.width
        y = top + (index // COLUMNS + 0.62) * LINE - set_out.lines[0].baseline
        sheet.written.path(set_out.outline().transformed((1, 0, 0, 1, x, y)))
    return size


# ---- The picture.


def miniature(sheet):
    left, top, across, _ = BLOCK
    top, down = top + HEADING * LINE, (LINES - HEADING - WRITTEN) * LINE
    picture = Path.rect(left, top, across, down)
    floor = top + down

    def place(x, y):
        return left + x, top + y

    sheet.lay(picture, "lapis")
    for x, y, scale, way in (92, 26, 0.85, 1), (232, 22, 0.8, 1), (386, 30, 0.9, 1), (468, 20, 0.7, 1), (2, 30, 0.5, 1):
        cloud(sheet, *place(x, y), scale, way)

    rose, mauve, slate, coral, sand, blue, brown = "#c16a98", "#7e5c9c", "#6f7f9e", "#c9696a", "#d9ab8c", "#6f8ccf", "#9a5f4c"
    for spine, wide, pigment, tones in (
            ([(30, 16), (62, 80), (44, 210)], 118, "lac", (mauve, rose, brown)), ([(140, 60), (110, 120), (122, 220)], 100, "umber", (brown, coral, sand)),
            ([(176, 14), (196, 80), (190, 210)], 124, "lac", (rose, mauve, coral)), ([(282, 46), (248, 110), (262, 205)], 92, "azurite", (slate, blue, mauve)),
            ([(336, 2), (352, 80), (332, 200)], 128, "azurite", (blue, slate, blue)), ([(436, 36), (410, 110), (418, 210)], 96, "lac", (brown, rose, coral)),
            ([(496, 48), (510, 120), (492, 220)], 108, "lac", (mauve, slate, rose)), ([(606, 96), (580, 140), (580, 225)], 96, "umber", (coral, sand, brown)),
            ([(722, 74), (690, 140), (636, 240)], 116, "lac", (mauve, rose, coral))):
        crag(sheet, [place(*point) for point in spine], wide, pigment, tones)
    flowering(sheet, *place(150, 236), 150, -0.1)
    leafy(sheet, *place(470, 214), 110, 4)

    hill = bend([place(*point) for point in ((-4, 214), (50, 196), (120, 204), (210, 184), (300, 158), (380, 160), (470, 190), (560, 200), (640, 214), (704, 206))])
    field = Path.polygon(np.vstack([hill, [(left + across, floor), (left, floor)]]))
    field = paths.intersect(field, picture)
    sheet.lay(field, "green earth")
    with sheet.finish.layer(clip=field):
        for depth in range(1, 9):
            sheet.ink([hill + (0, depth * 2.4)], (3.2, 3.2), "#6f8f86", 0.22 * (1 - depth / 9))
    meadow(sheet, field, top + 214)

    for x, y, wide, tones in ((396, 186, 40, (rose, mauve, mauve)), (262, 192, 46, (slate, blue, blue)), (212, 206, 62, (sand, coral, rose)),
                              (452, 206, 58, (coral, sand, brown)), (560, 220, 56, (sand, rose, coral)), (24, 226, 70, (slate, blue, mauve))):
        crag(sheet, [place(x - 9, y - wide * 0.5), place(x + 3, y - wide * 0.24), place(x, y + 6)], wide, "umber", tones)
        # The grass comes up round the foot of it.
        rise = bend([place(x + wide * step, y + 3 * cos(step * 21)) for step in np.linspace(-1.1, 1.1, 11)], each=4)
        foot = np.vstack([rise, [place(x + wide * 1.1, y + 44), place(x - wide * 1.1, y + 44)]])
        foot[:, 0] = np.clip(foot[:, 0], left, left + across)
        sheet.lay(Path.polygon(foot), "green earth", underdrawn=0)
        blades = [np.array([start, start + (lean * 0.5, -4), start + (lean, -tall)]) for start, lean, tall in zip(
            rise[::2], sheet.chance.normal(0, 2.4, 99), sheet.chance.uniform(5, 10, 99)) if left < start[0] < left + across]
        sheet.ink(blades, 1.4, "#4b7480")
    for spine, wide, pigment, tones in (
            ([(-30, 356), (2, 430), (10, 550)], 104, "azurite", (blue, slate, blue)), ([(44, 462), (22, 520), (14, 590)], 74, "lac", (coral, rose, brown)),
            ([(738, 366), (700, 440), (694, 570)], 108, "lac", (mauve, rose, brown)), ([(652, 484), (676, 540), (690, 610)], 70, "azurite", (slate, blue, blue))):
        crag(sheet, [place(*point) for point in spine], wide, pigment, tones)
    for x, y, tall, way in (-26, 372, 60, -2.6), (704, 372, 66, -0.6), (30, 474, 44, -0.4), (6, 640, 54, -2.8), (712, 632, 62, -0.3), (
            92, 56, 36, -0.5), (222, 70, 36, -0.6), (392, 78, 36, -0.7), (462, 84, 34, -2.2), (708, 92, 60, -0.7):
        shrub(sheet, *place(x, y), tall, way)
    cypress(sheet, *place(134, 372), 186)
    cypress(sheet, *place(570, 330), 180)
    flowering(sheet, *place(74, 420), 215, 0.12)
    leafy(sheet, *place(706, 452), 150, 5, "#4a7a55", 0.05)

    for x, y, tall, color, count, spire in (
            (212, 286, 50, "#d9503c", 5, True), (506, 284, 48, "#e58fae", 5, False), (252, 400, 34, "#5a57b8", 6, False), (470, 392, 36, "#d9503c", 5, False),
            (322, 712, 58, "#c22f4a", 6, True), (214, 640, 34, "#e2b13d", 5, False), (584, 706, 46, "#5a57b8", 6, True), (478, 570, 30, "#e58fae", 5, False),
            (76, 634, 44, "#d9503c", 5, False), (446, 726, 40, "#f4ead8", 6, False), (292, 254, 30, "#5a57b8", 5, False), (418, 250, 34, "#f4ead8", 5, False),
            (246, 730, 30, "#e58fae", 5, False), (160, 256, 26, "#f4ead8", 5, False), (640, 292, 30, "#e2b13d", 5, False), (22, 300, 38, "#5a57b8", 6, True)):
        plant(sheet, *place(x, y), tall, color, count, spire)

    scarlet, blue_robe, green, plum = ("vermilion",), ("lapis",), ("malachite",), ("lac", "#6d3a5c")
    gold_robe, rust, sky = ("orpiment",), ("carmine",), ("azurite",)
    person(sheet, *place(78, 262), 0.86, 1, "bears", rust, None, SPRIG, plume="rod", tilt=0.2, stands=True)
    person(sheet, *place(626, 258), 0.86, -1, "bears", plum, None, FLOWER, plume="rod", tilt=0.12, stands=True)
    carpet(sheet, *place(262, 300), 176, 108, "carmine", "bone black")
    person(sheet, *place(350, 324), 1.18, 1, "gives", scarlet, blue_robe, FLOWER, hat=crown, tilt=0.0)
    carpet(sheet, *place(106, 424), 134, 88, "indigo", "carmine")
    person(sheet, *place(172, 432), 1.0, 1, "drinks", green, None, FLOWER, plume="feather", beard=4, tilt=0.17)
    carpet(sheet, *place(470, 418), 134, 88, "malachite", "bone black")
    person(sheet, *place(536, 426), 1.0, -1, "reads", plum, gold_robe, FLOWER, plume="rod", beard=8, tilt=0.3)
    person(sheet, *place(66, 396), 0.88, 1, "talks", blue_robe, None, SPRIG, plume="rod", tilt=-0.16)
    person(sheet, *place(640, 400), 0.88, -1, "talks", gold_robe, None, SPRIG, plume="feather", beard=3, tilt=0.06)
    person(sheet, *place(142, 562), 0.98, 1, "plays", sky, scarlet, SPRIG, plume="rod", tilt=0.27)
    person(sheet, *place(586, 556), 0.98, -1, "drinks", scarlet, None, SPRIG, plume="rod", tilt=0.16)
    person(sheet, *place(516, 586), 0.92, -1, "rests", blue_robe, green, SPRIG, plume="feather", beard=0, tilt=-0.17)
    person(sheet, *place(254, 606), 0.72, 1, "bears", green, None, FLOWER, plume="rod", tilt=-0.14)

    fire(sheet, *place(350, 560), 1.16)
    for x, y, scale in (258, 480, 1.0), (440, 486, 1.0), (440, 632, 0.86):
        ewer(sheet, *place(x, y), scale)
    for x, y in (304, 440), (408, 440), (440, 566):
        dish(sheet, *place(x, y))
    deer(sheet, *place(164, 688), 0.98, 1, "#c19a72", "looks", True)
    deer(sheet, *place(378, 690), 0.94, 1, "#dcc4a0", "grazes", False)
    deer(sheet, *place(524, 692), 0.86, -1, "#b98a62", "turns", True)
    flowering(sheet, *place(622, 716), 160, 0.16, "#e2a2a0")
    leafy(sheet, *place(14, 716), 112, 4, "#58814f", -0.12)
    for spine, wide, pigment, tones in (([(-18, 640), (6, 690), (26, 800)], 88, "lac", (mauve, rose, coral)), ([(80, 696), (74, 730), (84, 800)], 68, "umber", (brown, sand, coral)),
                                        ([(724, 630), (696, 690), (676, 800)], 96, "lac", (coral, rose, mauve)), ([(622, 706), (630, 740), (612, 800)], 66, "azurite", (blue, slate, blue))):
        crag(sheet, [place(*point) for point in spine], wide, pigment, tones, floor + 2)

    # The caption keeps a column's width and two of the scribe's lines, at the head of the last column but one from the left.
    starts, wide = columns()
    tag = (starts[-1] - 8, top + 2, wide + 8, 2 * LINE - 14)
    sheet.lay(Path.rect(*tag), "lead white", "#ead9b4")
    letters = text.layout(CAPTION, font_family=NASTALIQ, font_size=34, lang="fa").outline()
    x, y, w, h = letters.bounds()
    letters = letters.transformed((1, 0, 0, 1, tag[0] + tag[2] / 2 - x - w / 2, tag[1] + tag[3] / 2 - y - h / 2))
    # The ground is gilded up to a cloud that keeps the same distance from every stroke of the words.
    reserve = paths.offset(letters, 6.5, linejoin="round")
    around = paths.subtract(Path.rect(*tag), reserve)
    sheet.gild(around, burnish=0.3)
    sheet.outline(reserve, 0.8)
    sheet.touch(letters, INK)
    ruling(sheet, tag, RULES[:3], -1.0)


def folio():
    sheet = Sheet()
    flecks = sprinkle(sheet)
    size = write(sheet)
    repeats = border(sheet)
    medallions(sheet)
    miniature(sheet)
    heading(sheet)
    left, top, across, _ = BLOCK
    down = WRITTEN * LINE
    written = top + (LINES - WRITTEN) * LINE
    dividers(sheet, written, down)
    for y in (written, top + HEADING * LINE - 4):
        frame(sheet, left, y - 4 if y == written else y + 1, across, 0, 0, 2.0, "gold")
    return sheet, dict(flecks=flecks, size=size, repeats=repeats)


# ---- The slip under the leaf: what the page was set out by, and how far each hand had brought it.


SLIP, SLIP_AT = (LEAF[0], 122), (LEAF_AT[0], 1424)
STATES = (("ruled and drawn", PAINTING[0] - 0.006), ("laid in", PAINTING[1]), ("gilded", GILDING[1]), ("finished", 1.1))
PORTRAIT = (LEAF[0] / 2 - 60, BLOCK[1] + HEADING * LINE + 238, 82, 92)


def said(pen, words, x, y, size, align="left", **style):
    pen.text_align(align, "alphabetic")
    pen.text(words, x, y, font_size=size, font_family=LATIN, **style)


def slip(sheet, counted):
    """Every number on it is worked out from the numbers at the top of the file or from what was drawn."""
    pen = Graphics(*SLIP)
    pen.no_stroke()
    pen.fill(INK)
    millimetres = LEAF_CENTIMETRES * 10 / LEAF[1]

    said(pen, "THE FIRST FIRE", 14, 27, 17.5, letter_spacing=2.2)
    mixed = "شاهنامه  ·  after Folio 22v  ·  ۱۵۲۵"
    pen.text(mixed, 14, 46, font_size=12, font_family="Geeza Pro, " + LATIN)
    said(pen, "Original miniature · Opening verses by Ferdowsi", 14, 63, 9.4, font_style="italic")
    said(pen, "STUDY  /  ILLUMINATED MANUSCRIPT", 14, 77, 7.4, letter_spacing=1.1)
    said(pen, f"{sum(sheet.laid.values()):,} areas of colour and gold", 14, 95, 8.8)
    said(pen, f"{sheet.touches['brush']:,} touches of the fine brush, {counted['flecks']:,} flecks", 14, 107, 8.8)

    # The leaf with the threads of its ruling board.
    x, y, share = 246, 12, 98 / LEAF[1]
    left, top, across, down = (number * share for number in BLOCK)
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(0.6)
    pen.rect(x, y, LEAF[0] * share, LEAF[1] * share)
    pen.stroke_width(0.35)
    pen.lines([(x + left - 3, y + top + row * LINE * share, x + left + across + 3, y + top + row * LINE * share) for row in range(LINES + 1)])
    starts, wide = columns()
    pen.lines([(x + edge * share, y + top - 3, x + edge * share, y + top + down + 3) for start in starts for edge in (start, start + wide)])
    pen.no_stroke()
    parts = ("title", 0, HEADING, "#3b38a44c"), ("picture", HEADING, LINES - WRITTEN, "#a3222f38"), ("verse", LINES - WRITTEN, LINES, "#1d161330")
    for name, first, last, color in parts:
        pen.fill(color)
        pen.rect(x + left, y + top + first * LINE * share, across, (last - first) * LINE * share)
        pen.fill(INK)
        said(pen, f"{name}, {last - first} lines", x + 74, y + top + (first + last) / 2 * LINE * share + 3, 8.8, font_style="italic")
    said(pen, f"{LEAF[1] * millimetres:.0f} × {LEAF[0] * millimetres:.0f} mm", x + 74, y + 5, 8.8)
    said(pen, f"{LINES} threads {LINE * millimetres:.0f} mm apart, {COLUMNS} columns", x + 74, y + 101, 8.8)

    # A letter is measured by the dots its own pen makes. The size of the pen is that of the verses.
    size = 118
    alef, dot = (text.layout(sign, font_family=NASTALIQ, font_size=size, lang="fa").outline() for sign in ("ا", "."))
    ax, ay, aw, ah = alef.bounds()
    dx, dy, dw, dh = dot.bounds()
    x, foot = 440, 104
    pen.path(alef.transformed((1, 0, 0, 1, x - ax, foot - ay - ah)))
    pen.fill("#a3222f")
    dots = ah / dh
    with pen.layer(clip=Path.rect(x + aw, foot - ah, dw + 12, ah)):
        for step in range(int(dots) + 1):
            pen.path(dot.transformed((1, 0, 0, 1, x + aw + 6 - dx, foot - (step + 1) * dh - dy)))
    pen.fill(INK)
    nib = dh / size * counted["size"] / sqrt(2) * millimetres
    for row, words in enumerate(("an alef is", f"{dots:.1f} dots high,", "the pen that", "wrote the verse", f"{nib:.1f} mm wide")):
        said(pen, words, x + aw + dw + 15, foot - 47 + row * 11.6, 8.8, font_style="italic")

    for index, (name, _) in enumerate(STATES):
        said(pen, name, state_at(index) + PORTRAIT[2] / 2, 114, 8.8, "center", font_style="italic")

    # The colours in the order they were laid, each beside how many areas of the page it was laid on.
    x, y = 893, 0
    laid = [*((name, color) for name, (color, _, _) in PIGMENTS.items()), ("gold", "#b08d3c")]
    for row, (name, color) in enumerate(laid):
        y = 12 + row * 8.35
        pen.fill(INK)
        pen.circle(x + 34, y - 0.2, 3.9)
        pen.fill(color)
        pen.circle(x + 34, y - 0.2, 3.4)
    pen.fill(INK)
    for row, (name, _) in enumerate(laid):
        said(pen, f"{name}  {sheet.laid[name]:,}", x + 27, 14.4 + row * 8.35, 7.6, "right")
    return pen


def state_at(index):
    return 536 + index * (PORTRAIT[2] - 4)


SLIP_PAPER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let pulp = noise(at / 46.0 + 7.0) * 0.5 + noise(at / 17.0 + 9.0) * 0.3 + noise(at * vec2<f32>(0.25, 1.4)) * 0.2;
    let ink = sample(input0, uv);
    let edge = min(min(at.x, params.size.x - at.x), min(at.y, params.size.y - at.y));
    let color = params.paper.rgb * (0.93 + 0.08 * pulp) * (0.88 + 0.12 * smoothstep(0.0, 5.0, edge));
    return vec4<f32>(color * (1.0 - ink.a) + ink.rgb, 1.0);
}
"""


SPARKS = np.random.default_rng(9).uniform(0, 1, (34, 5))


def sparks(pen, seconds, bright):
    """Flecks of the gold that go up from the fire, each in a slow bend, and are out before they reach the king."""
    if bright <= 0:
        return
    side, begin, lean, size, turn = SPARKS.T
    life = (seconds / (3.4 + 2.4 * lean) + begin) % 1
    x = BLOCK[0] + 350 + (side - 0.5) * 74 * (1 + life * 0.5) + 7 * np.sin(life * 7 + turn * tau)
    y = BLOCK[1] + HEADING * LINE + 478 - life * 118
    glow = np.sin(pi * life) ** 0.7 * bright * (0.7 + 0.3 * np.sin(seconds * 9 + turn * 40))
    pen.no_stroke()
    for reach, color, share in (3.4, (1.0, 0.62, 0.16), 0.28), (1.0, (1.0, 0.9, 0.56), 1.0):
        fill = np.column_stack([np.tile(color, (len(x), 1)), glow * share])
        pen.instances(Path.polygon([(0, -1.6), (0.9, -0.2), (0.3, 1.5), (-0.9, 0.4)]), np.column_stack([x, y]), rotate=turn * tau + life * 5,
                      scale=(0.55 + 0.75 * size) * reach, fill=fill)


@sketch(size=(WIDTH, HEIGHT), capture_at=21.0, pixel_ratio=2, duration=MAKING + STANDS + FADES)
def shahnameh_folio():
    time = use_time()
    sheet, counted = folio()
    marks = Graphics(*LEAF)
    marks.clear("black")
    with marks.layer(blend_mode="plus-lighter"):
        marks.draw(sheet.sprinkled)
    for pen, color in (sheet.written, "#ff0000"), (sheet.drawn, "#00ff00"):
        with marks.layer(blend_mode="plus-lighter"), marks.layer():
            marks.draw(pen)
            with marks.layer(blend_mode="source-in"):
                marks.fill(color)
                marks.rect(0, 0, *LEAF)
    layers = marks, sheet.body, sheet.turn, sheet.finish, sheet.gold
    words = slip(sheet, counted)

    def canvas_of(corner, size):
        return lambda draw: canvas(draw, position="absolute", left=corner[0], top=corner[1], width=size[0], height=size[1])

    part = [Graphics(*PORTRAIT[2:]) for _ in layers]
    for small, whole in zip(part, layers):
        small.translate(-PORTRAIT[0], -PORTRAIT[1])
        small.draw(whole)

    def page(made, seconds, shown=layers, origin=(0, 0), size=LEAF):
        """The leaf as far as it was made, or a part of it."""
        left, top, across, _ = BLOCK
        return shader(
            PAGE, *shown, made=made, time=seconds, origin=origin, size=size, leaf=LEAF,
            block=BLOCK, line=LINE, columns=COLUMNS, gutter=GUTTER, lines=WRITTEN,
            verses=(left - GUTTER / 2, top + (LINES - WRITTEN) * LINE, across + GUTTER, WRITTEN * LINE),
            ruled=RULED, writing=WRITING, drawing=DRAWING, finishing=FINISHING, heart=(left + across / 2, top + 520),
            lamp=(LEAF[0] * (0.42 + 0.34 * sin(seconds * 0.23)), LEAF[1] * (0.36 + 0.2 * cos(seconds * 0.19))),
            paper="#ead8b2", ink=INK, red="#b5402c", chalk="#efe3cc", dull="#a18138", lit="#fff0b8")

    @canvas_of(LEAF_AT, LEAF)
    def leaf(pen):
        now = time() % (MAKING + STANDS + FADES)
        pen.image(page(min(now / MAKING, 1.2), time()), 0, 0, *LEAF)
        fading = (now - MAKING - STANDS) / FADES
        if fading > 0:
            with pen.layer(opacity=fading):
                pen.image(page(0, time()).keyed("bare"), 0, 0, *LEAF)
        sparks(pen, time(), min(max(now / MAKING - 1, 0) * 12, 1, max(-fading * FADES, 0)))

    @canvas_of(SLIP_AT, SLIP)
    def notes(pen):
        pen.image(shader(SLIP_PAPER, words, size=SLIP, paper="#e8d6b0"), 0, 0, *SLIP)
        for index, (_, made) in enumerate(STATES):
            x, y, across, down = PORTRAIT
            with pen.layer(clip=Path.rect(state_at(index), 10, across - 8, down)):
                pen.image(page(made, 0, part, (x, y), (across, down)).keyed(index), state_at(index), 10, across, down)

    @canvas_of((0, 0), (WIDTH, HEIGHT))
    def mount(pen):
        pen.image(shader(CLOTH, size=(WIDTH, HEIGHT), leaf=(*LEAF_AT, *LEAF), slip=(*SLIP_AT, *SLIP), cloth="#22333a"), 0, 0, WIDTH, HEIGHT)

    return box(mount, leaf, notes, width=WIDTH, height=HEIGHT)
