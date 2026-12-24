"""The Great Pavement at Westminster, laid in cut stone and glass while you watch, with its setting-out beside it.

One band loops five roundels and crosses itself between them, a quincunx,
on a square turned on its point. Four great roundels fill the corners the
square leaves, and a border runs twenty more round the whole. The floor
goes down in the order it was laid: the grey Purbeck slab, the roundels
from the middle outward, the small stones between them, the band run once
round, and then the brass letters, one at a time, the date round the edge
and round the onyx what the floor claims to be. After that a low light
crosses the polished stone every eight seconds.

Every stone is generated: two tones run back and forth along its bed under
a grain and a scatter of flecks. Beside this file, `pavement.json` holds the
quarries with their two tones, and all the words.

EDIT THESE FIRST
  cosmati/pavement.json: the tones of a quarry in `quarries`, the brass letters in `inscription`.
  ORBITING, GREAT: how the roundels round the middle and in the corners are cut.
  LAYING: when each part of the floor goes down, in seconds.
  LIGHT_EVERY: how long the light takes to cross.
"""

import json
from math import acos, cos, pi, sin, tau
from pathlib import Path as File

import numpy as np

from sigil import Graphics, Path, motion, paths, shapes, sketch
from sigil.color import with_alpha
from sigil.compositor import shader
from sigil.elements import Shadow, box, canvas, image, linear_gradient, radial_gradient, row, rule, text
from sigil.geometry import Transform
from sigil.signals import computed, signal
from sigil.text import layout

WORDS = json.loads((File(__file__).with_suffix("") / "pavement.json").read_text())
QUARRIES, INK = WORDS["quarries"], WORDS["ink"]
MORTAR = INK["mortar"]
# The cross that opens the inscription is in the last of these faces alone.
INSCRIPTIONAL = "Optima, 'Gill Sans', 'Helvetica Neue', 'Zapf Dingbats', sans-serif"
BOOK = "Palatino, 'Book Antiqua', Baskerville, serif"

# The setting-out, in units from the pavement's corner.
SIDE, MIDDLE = 720, 360
STRIP, BORDER = 30, 100  # how far in the strip of letters ends, and the border
LANE = (STRIP + BORDER) / 2  # the line the border's roundels and panels stand on
FILLET, JOINT = 2.5, 12  # the marble edge of every piece, and the Purbeck left between two fields
PANEL, PANEL_DEPTH, BORDER_ROUNDEL = 176, 50, 25
PITCH = (MIDDLE - PANEL / 2 - LANE + BORDER_ROUNDEL) / 3
ONYX, RING, LOOP = 50, 68, 76  # the roundel in the middle, its lettered ring, and the band's loop round both
RING_LETTERED = 0.977  # the share of its circle the ring's lettering fills, and the rest is the gap at the top
ORBIT, SATELLITE, SATELLITE_LOOP = 150, 34, 42
BAND, TESSERA = 13, 4.5
GREAT_ROUNDEL = 54
NEAR = BORDER + (MIDDLE - BORDER) * (2 - 2 ** 0.5) / 2  # a great roundel touches all three sides of its corner alike
FAR = SIDE - NEAR

LAYING = dict(roundels=0.35, fields=1.7, band=(2.1, 3.9), letters=(3.6, 5.4))
LIGHT_EVERY, LIGHT_FROM = 8, 2.4


# Outlines of what is set into a roundel, as shares of its radius.


def lozenges(count, inner, outer, start=0.0, width=0.84):
    """A ring of lozenges that point outward, each ``width`` of its share of the ring wide at its waist."""
    waist, middle = pi / count * width, (inner + outer) / 2
    corners = np.array([[inner, 0], [middle, -waist], [outer, 0], [middle, waist]])
    radius, angle = corners[:, 0], corners[:, 1] + start + tau / count * np.arange(count)[:, None]
    return Path.polygons(np.stack([radius * np.cos(angle), radius * np.sin(angle)], 2))


def disc(radius=1.0, sides=0):
    return shapes.regular_polygon(sides, radius=radius) if sides else shapes.circle(radius=radius)


# Round the middle: how many sides, 0 for a circle, and the stones of the roundel, its ring of lozenges and its eye.
ORBITING = [(0, "porphyry", "giallo", "turquoise"), (6, "serpentine", "marble", "red"),
            (7, "porphyry", "marble", "cobalt"), (8, "serpentine", "giallo", "red")]
# In the corners: a roundel's stone, then each piece set into it, its outline, its stone and the bed's angle in degrees.
GREAT = [
    ("porphyry", (shapes.star(8, inner_radius=0.52, waist=0.045, radius=0.82), "giallo", 30), (disc(0.28), "red", 10)),
    ("serpentine", (lozenges(10, 0.34, 0.82), "marble", 45), (disc(0.34), "porphyry", 10)),
    ("porphyry", (shapes.star(6, inner_radius=0.56, waist=0.03, radius=0.82), "serpentine", 20),
     (disc(0.3, 6), "giallo", 70)),
    ("serpentine", (lozenges(16, 0.56, 0.86, width=0.7), "giallo", 15),
     (lozenges(8, 0.18, 0.5, 0.39), "turquoise", 60)),
]

STYLESHEET = [
    rule(":root", font_family=INSCRIPTIONAL, font_size=11, color=INK["ash"], background=radial_gradient(
        "#1c1814", (INK["ground"], "992px"), at=("400px", "400px"), shape="circle")),
    rule(".laid", position="absolute"),
    rule(".whole", position="absolute", inset=0),
    rule(".heading", font_size=9.9, letter_spacing="0.22em", color=INK["rule"]),
    rule(".title", font_size=28.6, font_weight=600, letter_spacing="0.16em", color=INK["ink"]),
    rule(".book", font_family=BOOK, font_size=13.2, line_height="19px", hanging_punctuation="first allow-end last"),
    rule(".caption", font_size=9.9, letter_spacing="0.04em"),
    rule(".label", font_size=11.55, letter_spacing="0.03em", color=INK["ink"]),
    rule(".source", font_family=BOOK, font_style="italic", font_size=11.55, color="#8c8f9e"),
]

NOISE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(hash(i), hash(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(hash(i + vec2<f32>(0.0, 1.0)), hash(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
fn grained(color: vec3<f32>, p: vec2<f32>, contrast: f32) -> vec3<f32> {
    let grain = noise(p) * 0.55 + noise(p * 2.13) * 0.3 + noise(p * 4.41) * 0.15;
    return color * (1.0 + (grain - 0.5) * 2.0 * contrast);
}
// How far a fleck covers a point, and a number the fleck keeps.
fn fleck(p: vec2<f32>, size: f32, share: f32, seed: f32) -> vec2<f32> {
    let cell = floor(p / size);
    let key = cell + seed;
    let radius = size * (0.12 + 0.18 * hash(key + 7.0));
    let strayed = vec2<f32>(hash(key + 17.0), hash(key + 31.0)) - 0.5;
    let away = length(p - (cell + 0.5) * size - strayed * (size - 2.0 * radius));
    let covered = 1.0 - smoothstep(radius - 0.75, radius + 0.75, away);
    return vec2<f32>(select(0.0, covered, hash(key) < share), hash(key + 3.0));
}
"""
STONE = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio + params.seed * 91.7;
    let along = fract(dot(p, vec2<f32>(cos(params.bed), sin(params.bed))) / params.bed_length);
    let cut = mix(params.lit.rgb, params.shade.rgb, 1.0 - abs(2.0 * along - 1.0));
    let flecked = fleck(p, 9.0, 0.3, params.seed);
    let tone = select(params.shade.rgb * 0.55, min(params.lit.rgb * 1.45, vec3<f32>(1.0)), flecked.y >= 0.5);
    let color = mix(grained(cut, p * 0.055, params.veining), tone, flecked.x * 0.27);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""
# Sheet brass: it lightens from one corner of the frame to the other, so that one light lies over every letter.
BRASS = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let across = clamp(dot(p + 40.0, params.frame) / dot(params.frame, params.frame), 0.0, 1.0);
    let color = grained(mix(params.body.rgb, params.light.rgb, across * 0.32 - 0.06), p * 0.9, 0.08);
    return vec4<f32>(mix(color, params.patina.rgb, fleck(p, 26.0, 0.25, 0.0).x * 0.09), 1.0);
}
"""


def cut(quarry, bed, seed=0, veining=0.35, bed_length=52):
    """A slab of a quarry's stone, its bed at an angle in degrees. Another seed is another slab."""
    return shader(STONE, lit=QUARRIES[quarry]["hi"], shade=QUARRIES[quarry]["lo"], bed=bed * tau / 360, seed=seed,
                  veining=veining, bed_length=bed_length)


FILLETS = cut("marble", 50)


# What is laid, each a drawing made once.


def matrix():
    """The Purbeck slab everything is set into, with the marble lines that mark the strip, the border and the square."""
    pen = Graphics(SIDE, SIDE)
    pen.fill(cut("purbeck", 28, veining=0.14, bed_length=260))
    pen.stroke(FILLETS)
    pen.stroke_width(FILLET)
    for inset in (0, STRIP, BORDER):
        pen.rect(inset + FILLET / 2, inset + FILLET / 2, SIDE - 2 * inset - FILLET, SIDE - 2 * inset - FILLET)
        pen.no_fill()
    return pen


def field(corners, *courses):
    """A field of small stones as an element: its corners on the pavement, edged in marble, over mortar.

    A course is the corners of one piece, the two steps it is repeated by, its
    stone, how many courses share the steps and which of them this one is. A
    few pieces are worn out of each.
    """
    corners = np.array(corners)
    corner = corners.min(0)
    width, height = np.ptp(corners, 0)
    bounds = corner + [(0, 0), (width, 0), (0, height), (width, height)]
    region, pen = Path.polygon(corners - corner), Graphics(width, height)
    pen.no_stroke()
    pen.fill(FILLETS)
    pen.path(region)
    with pen.layer(clip=paths.offset(region, -FILLET)):
        pen.fill(MORTAR)
        pen.rect(0, 0, width, height)
        for seed, (piece, across, down, stone, shared, turn) in enumerate(courses):
            # The steps that reach the field: its corners counted in steps, and two more for the reach of a piece.
            counted = bounds @ np.linalg.inv([across, down])
            (first, top), (last, foot) = np.floor(counted.min(0)) - 2, np.ceil(counted.max(0)) + 3
            i, j = np.mgrid[first:last, top:foot].reshape(2, -1).astype(int)
            laid = ((i - j) % shared == turn) & (motion.random((i, j), seed=int(corner.sum()) + seed) > 0.02)
            places = np.outer(i[laid], across) + np.outer(j[laid], down) - corner
            pen.fill(stone)
            pen.path(Path.polygons(places[:, None] + np.array(piece)))
    return image(pen, classes="laid", left=corner[0], top=corner[1], width=width, height=height)


def turned_square():
    """Triangles in three stones about white marble, in a square on its point."""
    side, rise, reach = 14, 14 * 0.866, MIDDLE - BORDER - JOINT * 2 ** 0.5
    steps = (side, 0), (side / 2, rise)
    up, down = [(0, rise), (side / 2, 0), (side, rise)], [(side / 2, 0), (side * 1.5, 0), (side, rise)]
    colored = [("porphyry", 18), ("serpentine", 34), ("giallo", 12)]
    near, far = MIDDLE - reach, MIDDLE + reach
    return field([(MIDDLE, near), (far, MIDDLE), (MIDDLE, far), (near, MIDDLE)],
                 *((up, *steps, cut(quarry, bed, turn), 3, turn) for turn, (quarry, bed) in enumerate(colored)),
                 (down, *steps, cut("marble", 52), 1, 0))


def chequer(corners, half, first, second, seed):
    """Squares on their points, ``half`` from middle to corner, in two stones by turns."""
    square = [(0, -half), (half, 0), (0, half), (-half, 0)]
    return field(corners, *((square, (half, half), (-half, half), cut(quarry, bed, seed + turn), 2, turn)
                            for turn, (quarry, bed) in enumerate([(first, 30), (second, 60)])))


def corner_fields():
    near, far = BORDER + JOINT, SIDE - BORDER - JOINT
    reach = MIDDLE - BORDER - 2 * JOINT - JOINT * 2 ** 0.5
    stones = [("serpentine", "marble"), ("porphyry", "giallo"), ("serpentine", "giallo"), ("porphyry", "marble")]
    for index, (x, y) in enumerate([(near, near), (far, near), (far, far), (near, far)]):
        across, down = reach if x == near else -reach, reach if y == near else -reach
        yield chequer([(x, y), (x + across, y), (x, y + down)], 7, *stones[index], 20 + 2 * index)


def panels():
    """The panel at the middle of each side of the border, turned with its side."""
    left, right, top, bottom = MIDDLE - PANEL / 2, MIDDLE + PANEL / 2, LANE - PANEL_DEPTH / 2, LANE + PANEL_DEPTH / 2
    for side in range(4):
        laid = chequer([(left, top), (right, top), (right, bottom), (left, bottom)], 5,
                       "red" if side % 2 else "porphyry", "giallo", 40 + 2 * side)
        yield box(laid, classes="whole", rotate=side * pi / 2)


def roundel(x, y, radius, stone, *pieces, after, sides=0):
    """A disc or a polygon edged in marble with its pieces set into it, which drops the last little way into the bed."""
    pen, size = Graphics(2 * radius, 2 * radius), Transform.translate(radius, radius) @ Transform.scale(radius)
    pen.no_stroke()
    for outline, slab in (disc(1, sides), FILLETS), (disc(1 - FILLET / radius, sides), stone):
        pen.fill(slab)
        pen.path(outline.transformed(size.coefficients))
    pen.stroke(MORTAR)
    pen.stroke_width(0.8)
    for outline, slab in pieces:
        pen.fill(slab)
        pen.path(outline.transformed(size.coefficients))
    delay = LAYING["roundels"] + after
    return image(pen, classes="laid", left=0, top=0, width=2 * radius, height=2 * radius,
                 translate_x=x - radius, translate_y=y - radius,
                 transition=f"opacity 320ms quad-out {delay}s, scale 560ms cubic-out {delay}s",
                 starting_style=dict(opacity=0, scale=1.07))


def roundels():
    """From the middle outward: the onyx, the four about it, the four great ones and the border's twenty."""
    yield roundel(MIDDLE, MIDDLE, RING, cut("purbeck", 8, 11, veining=0.2),
                  (disc(ONYX / RING), cut("onyx", 64, 12, veining=0.5)), after=0)
    for index, (sides, stone, course, eye) in enumerate(ORBITING):
        angle = (index - 1) * pi / 2
        x, y = MIDDLE + ORBIT * cos(angle), MIDDLE + ORBIT * sin(angle)
        yield roundel(x, y, SATELLITE, cut(stone, 30 * index, 20 + index),
                      (lozenges(sides or 12, 0.38, 0.84, -pi / 2), cut(course, 50, 24 + index)),
                      (disc(0.32, sides), cut(eye, 20, 28 + index)), sides=sides, after=0.2 + 0.12 * index)
    for index, (stone, *pieces) in enumerate(GREAT):
        x, y = [(NEAR, NEAR), (FAR, NEAR), (FAR, FAR), (NEAR, FAR)][index]
        yield roundel(x, y, GREAT_ROUNDEL, cut(stone, 25 * index, 40 + index),
                      *((outline, cut(quarry, bed, 31 + 2 * index + place))
                        for place, (outline, quarry, bed) in enumerate(pieces)), after=0.7 + 0.12 * index)
    # Five to a side: its corner, the two after that and the two before the next corner.
    along = [LANE, LANE + PITCH, LANE + 2 * PITCH, SIDE - LANE - 2 * PITCH, SIDE - LANE - PITCH]
    cuttings = ("porphyry", 8, "marble", "turquoise"), ("serpentine", 10, "giallo", "red")
    for index in range(20):
        stone, count, course, eye = cuttings[index % 2]
        x, y = Transform.rotate(index // 5 * pi / 2, origin=(MIDDLE, MIDDLE)).apply(along[index % 5], LANE)
        yield roundel(x, y, BORDER_ROUNDEL, cut(stone, 15 * index, 50 + index),
                      (lozenges(count, 0.46, 0.86), cut(course, 40, 90 + index)),
                      (disc(0.3), cut(eye, 30, 80 + index)), after=1 + 0.03 * index)


def spine():
    """The one line of the band: round the middle, straight across to a satellite, round its far side and back."""
    bend = acos((LOOP + SATELLITE_LOOP) / ORBIT)  # how far either side of a satellite the line leaves the middle loop
    points = []
    for way in np.arange(-1, 3) * pi / 2:
        inner = np.linspace(way - pi / 2 + bend, way - bend, 60)
        outer = np.linspace(way + pi - bend, way - pi + bend, 100)
        points += [LOOP * np.exp(1j * inner), ORBIT * np.exp(1j * way) + SATELLITE_LOOP * np.exp(1j * outer)]
    points = np.concatenate(points)
    return Path.polygon(np.column_stack([points.real, points.imag]) + MIDDLE)


def guilloche(line):
    """The band whole: marble, porphyry on it and squares of giallo in that, going out over where it comes back."""
    # Woven by hand, since `paths.weave` draws every strand whole and the giallo is dashed into squares.
    pen = Graphics(SIDE, SIDE)
    pen.no_fill()
    edge = [(cut("porphyry", 20, 4), BAND - 4), (cut("marble", 60, 5), BAND)]
    squares = [(cut("giallo", 30, 3), BAND - 5)]

    def lay(path, start):
        pen.stroke(edge)
        pen.stroke_dasharray(None)
        pen.path(path)
        pen.stroke(squares)
        pen.stroke_dasharray([TESSERA, TESSERA], start)
        pen.path(path)

    lay(line, 0)
    for crossing in paths.crossings(line, width=BAND, rule=paths.sequence("over")):
        with pen.layer(clip=crossing.under.area):
            lay(crossing.over.patch, crossing.over.distance - crossing.over.patch.length() / 2)
    return pen


def share(time, span):
    """How far a time is through a span, from 0 to 1."""
    start, stop = span
    return motion.clamp((time - start) / (stop - start))


def inscriptions():
    """The lines of brass letters: each a layout, where its letters stand, and when they are set."""
    start, stop = LAYING["letters"]
    beat = (stop - start) / 5
    face = dict(font_family=INSCRIPTIONAL, font_weight=600)
    for side, words in enumerate(WORDS["inscription"]["sides"]):
        line = layout(words, font_size=13.2, letter_spacing="0.34em", **face)
        baseline = 8 + line.lines[0].baseline
        edge = Path.line(0, baseline, SIDE, baseline).transformed(
            Transform.rotate(side * pi / 2, origin=(MIDDLE, MIDDLE)).coefficients)
        begins = start + beat * side
        yield line, line.on_path(edge, "50%", text_anchor="middle"), (begins, begins + 1.4 * beat)
    # The ring stops a little short of where its reading begins, at twelve o'clock.
    ring = shapes.sector(start=-pi / 2, end=1.5 * pi, inner_radius=1, radius=ONYX + 7, x=MIDDLE, y=MIDDLE)
    words, spacing = WORDS["inscription"]["ring"].strip(), 0.12
    # At a size of one unit, the run from the first letter to the last, without the spacing after it.
    run = layout(words, font_size=1, letter_spacing=spacing, **face).width - spacing
    size = RING_LETTERED * ring.length() / run
    line = layout(words, font_size=size, letter_spacing=spacing * size, **face)
    yield line, line.on_path(ring), (start + 4 * beat, stop)


def press(pen, line, places, progress):
    """Sets a line of letters one after another, each pressed down into its cut."""
    for index, (glyph, placed) in enumerate(zip(line.glyphs, places)):
        through = motion.beat(progress, index, len(places), each="40ms", duration="260ms")
        if 0 < through < 1:
            pressed = Transform.scale(1.5 - 0.5 * through, origin=(glyph.advance / 2, -4))
            with pen.layer(opacity=min(through / 0.45, 1)):
                pen.glyphs(line, [placed._replace(transform=placed.transform @ pressed)])
        elif through:
            pen.glyphs(line, [placed])


# The column beside the pavement.


def setting_out(pen):
    """The lines the floor is laid to: the squares, and the circle of every roundel and every loop of the band."""
    pen.scale(pen.width / SIDE)
    pen.no_fill()
    pen.stroke(INK["rule"])
    pen.stroke_width(0.75 * SIDE / pen.width)
    for inset in (0, STRIP, BORDER):
        pen.rect(inset, inset, SIDE - 2 * inset, SIDE - 2 * inset)
    pen.path(shapes.regular_polygon(4, radius=MIDDLE - BORDER, x=MIDDLE, y=MIDDLE))
    circles = [(MIDDLE, MIDDLE, ONYX), (MIDDLE, MIDDLE, LOOP)]
    circles += [(MIDDLE + ORBIT * x, MIDDLE + ORBIT * y, SATELLITE_LOOP)
                for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    circles += [(x, y, GREAT_ROUNDEL) for x in (NEAR, FAR) for y in (NEAR, FAR)]
    for circle in circles:
        pen.path(Path.circle(*circle))


def key():
    """Every quarry by a swatch of its stone, one after another."""
    for index, (quarry, told) in enumerate(QUARRIES.items()):
        yield row(image(cut(quarry, 34, 60 + index), width=26, height=15, stroke=INK["ash"]),
                  text(told["name"], classes="label"), text(told["source"], classes="source"),
                  gap=12, align_items="center", starting_style=dict(opacity=0, translate_x=-12),
                  transition=f"opacity 320ms quad-out {60 * index}ms, translate 400ms quad-out {60 * index}ms")


def column():
    words = WORDS["apparatus"]
    return box(
        box(text(words["eyebrow"], classes="heading"),
            text(words["title"], classes="title", margin_top=10),
            text(words["lead"], font_size=12.1, letter_spacing="0.05em", margin_top=6)),
        box(height=1, background=linear_gradient("to right", INK["rule"], with_alpha(INK["rule"], 0))),
        text(words["reading"], classes="book", text_wrap="pretty", color=INK["ink"]),
        box(text(words["quote"], classes="book", text_wrap="pretty", font_style="italic"),
            text(words["attribution"], classes="caption"), padding=(0, 11), gap=6),
        row(canvas(setting_out, width=128, height=128, flex_shrink=0),
            box(text(words["settingOut"], classes="heading"), text(words["settingOutNote"], classes="caption"),
                gap=8, flex_shrink=1), gap=18, align_items="center"),
        box(text(words["key"], classes="heading", margin_bottom=6), key(), gap=6),
        classes="laid", left=SIDE + 88, top=40, width=392, height=SIDE, justify_content="space-between",
    )


@sketch(size=(1240, 800), capture_at=6, tags=("Patterns/Tiling",))
class Cosmati:
    def setup(self):
        self.time = signal(0.0)
        self.line = spine()
        self.band, self.letters = guilloche(self.line), list(inscriptions())
        self.brass = shader(BRASS, frame=self.context.size, body="#a18742", light="#ffdb8c", patina="#2e5945")
        return box(self.pavement(), column(), stylesheet=STYLESHEET)

    def update(self):
        self.time.set(self.context.clock.time)

    def pavement(self):
        crossed = computed(lambda: (self.time() - LIGHT_FROM) / LIGHT_EVERY % 1)
        return box(
            image(matrix(), classes="whole", transition="opacity 500ms quad-out", starting_style=dict(opacity=0)),
            box(turned_square(), corner_fields(), panels(), classes="whole",
                transition=f"opacity 800ms quad-out {LAYING['fields']}s", starting_style=dict(opacity=0)),
            roundels(),
            canvas(self.lay_band, classes="whole"),
            canvas(self.set_letters, classes="whole"),
            box(classes="laid", left=-300, top=-100, width=300, height=SIDE + 200, rotate="14deg",
                mix_blend_mode="plus-lighter",
                translate_x=computed(lambda: (SIDE + 600) * crossed()),
                background=linear_gradient("to right", *((with_alpha("#ffedcc", light), place) for place, light in
                                                         ((0, 0), (0.35, 0.09), (0.5, 0.28), (0.65, 0.09), (1, 0))))),
            box(classes="whole", background=radial_gradient(("transparent", "309px"), ("#0000006b", "562px"),
                                                            at="50% 40%", shape="circle")),
            classes="laid", left=40, top=40, width=SIDE, height=SIDE, overflow="hidden",
            box_shadow=Shadow(0, 10, 26, color="#000000bf"),
        )

    def lay_band(self, pen):
        laid = share(self.time(), LAYING["band"])
        with pen.layer():
            pen.image(self.band, 0, 0)
            if laid < 1:  # only what the line has reached of it
                with pen.layer(blend_mode="destination-in"):
                    pen.no_fill()
                    pen.stroke("black")
                    pen.stroke_width(BAND + 2)
                    pen.stroke_dasharray([laid * self.line.length(), self.line.length()])
                    pen.path(self.line)

    def set_letters(self, pen):
        pen.fill(self.brass)
        for line, places, span in self.letters:
            press(pen, line, places, share(self.time(), span))
