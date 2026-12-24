"""A Penrose paving, laid while you watch, in limestone and slate under a low sun.

Ten thin half-rhombs meet at one point. Each generation cuts every half
into smaller ones by the golden ratio: the mason chalks the new joints on
the stone and the setts are recut along them, six times, until the plaza
is paved in two rhombs, a fat one of 72° and a thin one of 36°, that never
repeat. The sun then crosses from the morning side to the evening side and
back, and the matching rules are drawn over the stone: a gold arc and a
blue arc on every sett, which join across every joint. At the end the
paving is gathered back into the sun it was cut from.

EDIT THESE FIRST
  EDGE, GENERATIONS  — a finished sett's side, and how many cuts lead to it.
  LIMESTONE, SLATE   — the beds each rhomb is cut from: two tones, and the way the grain runs.
  MORNING, EVENING   — where the sun stands, how high, where its light pools and its colours outward.
"""

import math

import numpy as np

from sigil import Gradient, Graphics, Path, motion, shapes, sketch
from sigil.color import with_alpha
from sigil.compositor import layer, shader, stack
from sigil.elements import Shadow, Tree, box, rule, text

WIDTH, HEIGHT = 1600, 1200
EDGE, GENERATIONS = 78, 6
JOINT, CHAMFER = 3, 3.2  # the mortar between two setts, and the bevel round each one's face
GOLDEN = (1 + math.sqrt(5)) / 2

FIRST_CUT, CUT_EVERY = 0.8, 1.8  # seconds: the sun alone, then a generation at a time
LAID = FIRST_CUT + GENERATIONS * CUT_EVERY
GATHERED, GATHER_EVERY = 36.4, 0.5
LOOP = 40

MORTAR, SUNLIGHT, SHADE = "#34322e", "#fff1d6", "#10141c"
GOLD, BLUE = "#f2bc4e", "#5ccbea"

LIMESTONE = [("#e6decb", "#cfc4ac", 24), ("#ddd3bc", "#c2b59a", 71), ("#d8d5cc", "#bdb8ac", 132),
             ("#e8d8bc", "#cdb894", 163)]
SLATE = [("#677684", "#4b5764", 18), ("#707981", "#535b63", 62), ("#66766f", "#4a5752", 118),
         ("#74687a", "#564c5c", 152)]
MORNING = (-0.82, -0.57), 17, (360, 240), ("#fffcf5", "#f1ede6", "#c6c4c4", "#9b9ca2")
EVENING = (0.86, -0.51), 14, (1260, 260), ("#fff3dc", "#f6e4c6", "#d0bca4", "#9c8b82")

# Two tones run back and forth along the bed, under a grain and a scatter of flecks in the same tones.
STONE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(hash(i), hash(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(hash(i + vec2<f32>(0.0, 1.0)), hash(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let q = uv * frame.resolution / frame.pixel_ratio + params.seed * 91.7;
    let along = fract(dot(q, vec2<f32>(cos(params.angle), sin(params.angle))) / params.bed_length);
    var color = mix(params.lit.rgb, params.shade.rgb, (1.0 - abs(2.0 * along - 1.0)) * params.bed_depth);
    let g = q * params.grain_scale * vec2<f32>(1.0 / params.stretch, params.stretch);
    let grain = noise(g) * 0.55 + noise(g * 2.13) * 0.3 + noise(g * 4.41) * 0.15;
    color *= 1.0 + (grain - 0.5) * 2.0 * params.grain_contrast;
    let cell = floor(q / params.fleck_cell);
    let key = cell + params.seed;
    if (hash(key) < params.flecks) {
        let radius = params.fleck_cell * (0.12 + 0.18 * hash(key + 7.0));
        let strayed = vec2<f32>(hash(key + 17.0), hash(key + 31.0)) - 0.5;
        let center = (cell + 0.5) * params.fleck_cell + strayed * (params.fleck_cell - 2.0 * radius);
        let covered = 1.0 - smoothstep(radius - 0.75, radius + 0.75, length(q - center));
        let light = min(params.lit.rgb * 1.45, vec3<f32>(1.0));
        let fleck = select(params.shade.rgb * 0.55, light, hash(key + 3.0) >= 0.5);
        color = mix(color, fleck, covered * params.fleck_alpha);
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""
FINE = dict(bed_length=260, bed_depth=0.45, grain_scale=0.30, grain_contrast=0.20, stretch=1.0,
            flecks=0.30, fleck_cell=4.5, fleck_alpha=0.30)
SPLIT = dict(bed_length=90, bed_depth=0.3, grain_scale=0.45, grain_contrast=0.26, stretch=2.2,
             flecks=0.12, fleck_cell=6.0, fleck_alpha=0.25)

STYLESHEET = [
    rule(":root", font_family="Optima, 'Gill Sans', 'Avenir Next'", font_weight=500, color="#ede6d6"),
    rule(".cartouche", position="absolute", left=56, top=1010, width=760, height=150, padding=23, gap=10,
         background="#15171ae6", border=(1, "solid", "#8c857780"), box_shadow=Shadow(0, 6, 22, color="#0000008c")),
    rule(".title", font_size=24, letter_spacing=6),
    rule(".tiling", font_size=11.5, letter_spacing=1.8, color="#a59d8e"),
    rule(".tally", position="absolute", left=80, top=1100, font_size=12.5, letter_spacing=1.6),
    rule(".rules", position="absolute", left=80, top=1127, font_size=11.5, letter_spacing=1.6, color=GOLD),
]


# The tiling. A place is a complex number, and a half-rhomb three of them: its apex, and the two ends of the
# diagonal it was cut along. A fat half has 108° at its apex, a thin one 36°.


def sun():
    """The thin halves round the middle, alternately mirrored, so large that the last cut leaves setts of ``EDGE``."""
    rim = EDGE * GOLDEN ** GENERATIONS * np.exp(1j * math.pi / 10 * (2 * np.arange(10)[:, None] + [-1, 1]))
    rim[::2] = rim[::2, ::-1]
    return np.zeros((0, 3), complex), np.insert(rim, 0, 0, axis=1) + complex(WIDTH, HEIGHT) / 2


def subdivided(fat, thin):
    """Every half cut into two or three, smaller by the golden ratio and covering the same ground."""
    apex, first, second = fat.T
    side, base = first + (apex - first) / GOLDEN, first + (second - first) / GOLDEN
    top, left, right = thin.T
    cut = top + (left - top) / GOLDEN
    fat = (base, second, apex), (side, base, first), (cut, right, top)
    thin = (base, side, apex), (right, cut, left)
    return tuple(np.concatenate([np.stack(half, 1) for half in halves]) for halves in (fat, thin))


def setts(halves):
    """The whole rhombs of the halves that reach the frame, one to a pair: apex, first, far apex, second."""
    apex, first, second = halves.T
    corners = np.stack([apex, first, first + second - apex, second], 1)
    x, y = corners.real, corners.imag
    corners = corners[(x.max(1) >= 0) & (x.min(1) <= WIDTH) & (y.max(1) >= 0) & (y.min(1) <= HEIGHT)]
    return corners[np.unique(np.round(corners.mean(1) * 8), return_index=True)[1]]


def inset(corners, thin, distance):
    """Rhombs with every side moved ``distance`` inward, which is a rhomb made smaller about its middle."""
    middle = corners.mean(1, keepdims=True)
    inradius = np.abs(corners[:, :1] - corners[:, 1:2]) * math.sin(math.radians(36 if thin else 72)) / 2
    return middle + (corners - middle) * (1 - distance / inradius)


def pairs(places):
    """Places as rows of x and y, which is how the pen takes them."""
    return np.stack([places.real, places.imag], -1)


# What is laid, each a drawing made once.


def paving(fat, thin, light):
    """One generation in stone under one sun: mortar, the setts of every bed, their chamfers and joints, the light."""
    toward, elevation, pool, colors = light
    toward, elevation = complex(*toward) / math.hypot(*toward), math.radians(elevation)
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.clear(MORTAR)
    graphics.no_stroke()
    chamfers, joints, normals = [], [], []
    for corners, beds, cut, seed in (thin, SLATE, SPLIT, 11), (fat, LIMESTONE, FINE, 3):
        face, arris = (inset(corners, corners is thin, distance) for distance in (JOINT / 2, JOINT / 2 + CHAMFER))
        bed = motion.random(np.arange(len(corners)), 0, len(beds), seed=seed).astype(int)
        for index, (lit, shade, grain) in enumerate(beds):
            graphics.fill(shader(STONE, lit=lit, shade=shade, angle=math.radians(grain), seed=index * 7 + seed, **cut))
            graphics.path(Path.polygons(pairs(face[bed == index])))
        after = np.roll(face, -1, 1)
        normal = -1j * (after - face) / np.abs(after - face)
        normal *= np.sign((normal * np.conj((face + after) / 2 - face.mean(1, keepdims=True))).real)
        chamfers.append(np.stack([face, after, np.roll(arris, -1, 1), arris], 2).reshape(-1, 4))
        joints.append(np.stack([face, after, after + normal * JOINT, face + normal * JOINT], 2).reshape(-1, 4))
        normals.append(normal.ravel())
    chamfers, joints, normals = map(np.concatenate, (chamfers, joints, normals))
    # The sides of the whole tiling face ten ways, and each way catches the sun as one.
    ways = np.round(np.angle(normals) / (math.pi / 5)).astype(int) % 10
    for way in np.unique(ways):
        facing = (np.exp(1j * math.pi / 5 * way) * toward.conjugate()).real
        lit = max(math.sqrt(0.5) * (facing * math.cos(elevation) + math.sin(elevation)), 0) / math.sin(elevation) - 1
        graphics.fill(with_alpha(SUNLIGHT, min(lit * 0.32, 0.8)) if lit > 0 else with_alpha(SHADE, -lit * 0.6))
        graphics.path(Path.polygons(pairs(chamfers[ways == way])))
        if facing < 0:  # the joint behind a side turned from the sun lies in the sett's shadow
            graphics.fill(with_alpha(SHADE, -facing * 0.75))
            graphics.path(Path.polygons(pairs(joints[ways == way])))
    with graphics.layer(blend_mode="multiply"):
        graphics.fill(Gradient.radial(*pool, 1500, list(zip((0, 0.4, 0.8, 1), colors))))
        graphics.rect(0, 0, WIDTH, HEIGHT)
    return graphics


def chalk(fat, thin):
    """Every side of a generation's setts, marked on the stone of the one before."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_fill()
    graphics.stroke("rgb(244 241 232 / 0.9)")
    graphics.stroke_width(1.6)
    graphics.path(Path.polygons(pairs(np.concatenate([fat, thin]))))
    return graphics


def rules(fat, thin):
    """The matching rules: gold round each sett's first corner and blue round its second, over the stone dimmed.

    Blue has one radius everywhere. Gold's differs from fat to thin, and
    the two meet on a side only where it is laid as the rules allow.
    """
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill("rgb(7 9 13 / 0.2)")
    graphics.rect(0, 0, WIDTH, HEIGHT)
    graphics.no_fill()
    graphics.stroke_width(3.4)
    for color, corner, radii in (GOLD, 1, (EDGE / GOLDEN, EDGE / GOLDEN ** 2)), (BLUE, 3, (EDGE / GOLDEN ** 3,) * 2):
        graphics.stroke(color)
        with graphics.layer(shadow=(0, 0, 2.5, color)):
            for corners, radius in zip((fat, thin), radii):
                at = corners[:, corner]
                apex, far = corners[:, 0] - at, corners[:, 2] - at
                swept = np.angle(far / apex)  # one angle for all of them, either way round
                graphics.instances(shapes.sector(end=abs(swept[0]), inner_radius=1, radius=radius), pairs(at),
                                   rotate=np.angle(apex) + np.minimum(swept, 0))
    return graphics


def tally(cuts, fat, thin):
    """A generation in words: its cut, its setts, and their ratio closing on the golden one."""
    if not cuts:
        return "THE SUN · TEN THIN HALVES ROUND ONE POINT, BEFORE THE FIRST CUT"
    return (f"DEFLATION {cuts} OF {GENERATIONS}  ·  {len(fat)} FAT  ·  {len(thin)} THIN  ·  "
            f"FAT : THIN {len(fat) / len(thin):.3f}  →  φ = 1.618")


# The clock.


def cuts_made(progress):
    """How many cuts stand at ``progress``: each moves in the first four fifths of its time and rests after."""
    return min(math.floor(progress) + motion.smoothstep(0, 0.8, progress % 1), GENERATIONS)


SHOWING_RULES = motion.keyframes([(LAID + 2 + share * (GATHERED - LAID - 3), shown)
                                  for share, shown in ((0, 0), (0.1, 1), (0.75, 1), (0.85, 0))])


@sketch(size=(WIDTH, HEIGHT), capture_at=22, duration=LOOP, tags=("Patterns/Tiling",))
class PenrosePaving:
    def setup(self):
        halves = [sun()]
        for _ in range(GENERATIONS):
            halves.append(subdivided(*halves[-1]))
        generations = [(setts(fat), setts(thin)) for fat, thin in halves]
        self.pavings = [paving(*laid, MORNING) for laid in generations]
        self.chalks = [chalk(*laid) for laid in generations]
        self.evening = paving(*generations[-1], EVENING)
        self.rules = rules(*generations[-1])
        self.tallies = [tally(cuts, *laid) for cuts, laid in enumerate(generations)]
        self.lettering = Tree(WIDTH, HEIGHT, stylesheet=STYLESHEET)

    def draw(self):
        now = self.context.clock.time % LOOP
        depth = (cuts_made(max(now - FIRST_CUT, 0) / CUT_EVERY) if now < GATHERED
                 else GENERATIONS - cuts_made((now - GATHERED) / GATHER_EVERY))
        layers = [self.pavings[math.floor(depth)]]
        if depth % 1:  # the next generation is chalked, then recut along the chalk
            coming = math.ceil(depth)
            layers += [layer(self.pavings[coming], opacity=motion.remap(depth % 1, 0.45, 1, 0, 1)),
                       layer(self.chalks[coming],
                             opacity=motion.keyframes([(0, 0), (0.45, 1), (1, 0)])(depth % 1))]
        if LAID < now < GATHERED:
            swing = motion.sine(now - LAID, 0, 1, period=GATHERED - LAID, phase=-0.25)
            layers += [layer(self.evening, opacity=swing), layer(self.rules, opacity=SHOWING_RULES(now))]
        self.lettering.render([
            box(text("PENROSE PAVING", classes="title"),
                text("P3 · FAT RHOMB OF 72° IN LIMESTONE · THIN RHOMB OF 36° IN SLATE · CUT FROM A SUN OF TEN",
                     classes="tiling"), classes="cartouche"),
            [text(words, classes="tally", opacity=motion.clamp((0.55 - abs(depth - cuts)) / 0.1))
             for cuts, words in enumerate(self.tallies)],
            text("MATCHING RULES · GOLD MEETS GOLD, BLUE MEETS BLUE AT EVERY JOINT · NO PERIOD CAN FORM",
                 classes="rules", opacity=SHOWING_RULES(now)),
        ])
        return stack(layers, self.lettering)
