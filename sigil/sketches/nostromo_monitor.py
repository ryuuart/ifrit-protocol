"""The wall of Mother, the ship's computer in Alien: a green tube in cream panels of keys and amber lamps.

One scene of half a minute, over and over. The tube warms up on a dense
circuit of eight sectors, with sparks running along its lines. The circuit
goes, an inquiry is typed a letter at a time and held, the circuit comes
back and the tube dies. Eighteen of the lamps swell and sink, each at a time
of its own, and the others burn on.

The panels are one drawing of heights, lit from the upper left, so every
step, key and recess in them is a grey in `heights`. The letters of the tube
are lines, kept in `letters.json` beside this file, each a list of strokes on
a body 1000 high.

EDIT THESE FIRST
  INQUIRY: what is typed, when each line begins and how far down it stands.
  POWER, CLEARED, TYPED: when the tube is on, the circuit off it and the inquiry on it, in seconds.
  BANKS: the panels of keys, each by its corner, its size, and its columns and rows.
  IVORY, GRIME, DEPTH in WALL: the paint, what has gathered in its recesses, and how steep the steps are.
  LEGENDS: what is printed on every third key; the rest have numbers.
"""

import json
from math import tau
from pathlib import Path as File
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Path, motion, shapes, sketch
from sigil.color import with_alpha
from sigil.compositor import shader, stack
from sigil.elements import Tree, box, canvas, image, radial_gradient, rule, text
from sigil.geometry import Transform
from sigil.signals import computed, signal

WIDTH, HEIGHT = 1800, 1125
LEFT, TOP, ACROSS, DOWN = 544, 333, 712, 518  # the tube
LOOP = 30
GREEN, BRIGHT = "#a5f4b8", "#c0fdd8"
BLACK, RED = "#20180f", "#682b15"  # the printing on the keys
STROKES = json.loads(File(__file__).with_suffix("").joinpath("letters.json").read_text())

# When each begins to come, is there, begins to go and is gone.
POWER = 0.3, 1.5, 27.3, 29.4
CLEARED = 8.0, 9.1, 25.1, 26.2  # the circuit is on the tube but for then
TYPED = 9.2, 9.5, 24.2, 25.0

INQUIRY = [
    ("MOTHER / LOCAL ACCESS", 9.7, 74),
    ("CREW INQUIRY 03", 11.0, 135),
    ("WHERE IS THE SIGNAL?", 12.5, 198),
    ("COMPARATOR ACTIVE", 14.2, 259),
    ("SOURCE OUTSIDE CHART", 16.1, 320),
    ("REQUEST HELD", 18.6, 386),
    ("AWAITING AUTHORITY", 20.2, 443),
]
TYPE_SIZE, ADVANCE, KEYSTROKE = 41, 0.68, 0.036  # units, a share of the size, seconds

BANKS = [
    (18, 18, 575, 250, 7, 3),
    (611, 18, 576, 250, 7, 3),
    (1205, 18, 577, 250, 7, 3),
    (18, 288, 464, 585, 6, 8),
    (1318, 288, 464, 585, 6, 8),
    (18, 1046, 1764, 130, 22, 2),
]
LEGENDS = ("CORE CONTROL", "REFLECTOR", "LOCAL", "ALARM LIGHT", "EMERG CONTROL", "SUB CODE", "COMPARATOR", "MEMORY",
           "MAIN LOCK", "DISABLE MEMORY", "CODE SELECT", "READY")
PLATES = [
    ("MU/TH/UR 6000", 830, 301, 11, "#312419"),
    ("IMPORTANT", 848, 928, 13, "#662911"),
    ("DO NOT ISOLATE", 826, 952, 10, "#662911"),
    ("REMOTE ACCESS", 123, 937, 13, BLACK),
    ("MEMORY RETAINED", 1488, 937, 13, BLACK),
]

STYLESHEET = [
    rule("*", position="absolute"),
    rule(":root", position="relative", background="#181008", font_family="Helvetica Neue, Helvetica, Arial",
         font_weight=700),
    rule(".whole", inset=0),
    rule(".halo", width=36, height=36, border_radius=18, background=radial_gradient(
        (1, 0.7, 0.25, 0.52), ((1, 0.38, 0.05, 0.23), 0.17), ((0.5, 0.19, 0.02, 0.11), 0.45), ("transparent", 0.72))),
    rule(".core", inset=15.5, border_radius=3, background="#ffe6a2"),
    rule(".spill", left=435, top=238, width=930, height=690, border_radius=50, background=radial_gradient(
        (0.14, 0.38, 0.25, 0.1), ((0.12, 0.39, 0.23, 0.08), 0.32), ((0.06, 0.2, 0.12, 0.04), 0.52),
        ("transparent", 0.72))),
    rule(".tube", left=LEFT, top=TOP, width=ACROSS, height=DOWN, border_radius=22, overflow="hidden",
         background="#020504"),
]
SCREEN_STYLESHEET = [
    rule("*", position="absolute"),
    rule(".spark", left=0, top=0, width=4, height=2, background=BRIGHT),
    rule(".cursor", left=57, top=484, width=15, height=3, background=BRIGHT),
]

# A drawing of heights as painted metal: light from the upper left, dirt in what lies low, and a dull shine.
WALL = """
const IVORY = vec3<f32>(0.72, 0.64, 0.49);
const GRIME = vec3<f32>(0.11, 0.075, 0.042);
const LIGHT = vec3<f32>(-0.5, -0.65, 0.72);
const DEPTH = 29.0;

fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(127.1, 311.7))) * 43758.5453); }

fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let part = fract(at);
    let eased = part * part * (3.0 - 2.0 * part);
    return mix(mix(chance(cell), chance(cell + vec2<f32>(1.0, 0.0)), eased.x),
               mix(chance(cell + vec2<f32>(0.0, 1.0)), chance(cell + vec2<f32>(1.0, 1.0)), eased.x), eased.y);
}

fn height(at: vec2<f32>) -> f32 {
    let uv = at * frame.pixel_ratio / frame.resolution;
    let inside = all(uv >= vec2<f32>(0.0)) && all(uv <= vec2<f32>(1.0));
    return select(0.0, sample(input0, uv).r, inside);
}

fn slope(at: vec2<f32>, reach: f32) -> vec2<f32> {
    let across = vec2<f32>(reach, 0.0);
    let down = vec2<f32>(0.0, reach);
    return vec2<f32>(height(at + across) - height(at - across), height(at + down) - height(at - down)) / (2.0 * reach);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution / frame.pixel_ratio;
    let here = height(at);
    let normal = normalize(vec3<f32>(-(slope(at, 1.0) * 0.62 + slope(at, 3.0) * 0.38) * DEPTH, 1.0));
    let light = normalize(LIGHT);
    let diffuse = max(dot(normal, light), 0.0);
    let shine = pow(max(dot(normal, normalize(light + vec3<f32>(0.0, 0.0, 1.0))), 0.0), 19.0) * 0.105;

    let recess = 1.0 - smoothstep(0.12, 0.36, here);
    let over = max(max(height(at - 3.0), height(at + 3.0)) - here, 0.0);    // how far what is beside it stands over it
    let mottle = noise(at / 91.0) * 0.05 + noise(at / 17.0) * 0.024;
    let tooth = (chance(floor(at * 1.6)) - 0.5) * 0.035;
    let paint = mix(IVORY * (0.94 + mottle + tooth), GRIME, recess * 0.83);
    let pool = 0.96 + 0.08 * (1.0 - uv.y);
    let color = paint * (0.53 + 0.61 * diffuse) * pool * (1.0 - min(0.28, over * 0.72)) + shine;
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

# What of a drawing is bright enough to spread, `grown` times as solid as it is drawn.
BRIGHTNESS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input0, uv);
    let color = drawn.rgb / max(drawn.a, 0.0001);
    let lit = smoothstep(params.threshold, params.threshold + params.knee, max(max(color.r, color.g), color.b));
    let covered = min(lit * drawn.a * params.grown, 1.0);
    return vec4<f32>(color * covered, covered);
}
"""

# The light of a drawing, spread near and far, screened over it. Where it is thin its strongest channel is what is left.
BLOOM = """
fn thinned(light: vec4<f32>) -> vec4<f32> {
    let peak = max(max(light.r, light.g), max(light.b, 0.00001));
    return vec4<f32>(pow(light.rgb / peak, vec3<f32>(1.0 + params.deepening * (1.0 - light.a))) * peak, light.a);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input0, uv);
    let near = thinned(sample(input1, uv)) * params.strength.x;
    let far = thinned(sample(input2, uv)) * params.strength.y;
    var light = min(near + far, vec4<f32>(1.0));
    light *= min(1.0, 0.65 / max(light.a, 0.0001));
    return drawn + light * (1.0 - drawn);
}
"""

# The glass of the tube: it bows the picture, which the beam draws in rows, with grain that changes 24 times a second.
TUBE = """
fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(41.71, 289.13))) * 9137.113); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = uv - 0.5;
    let bowed = uv + away * dot(away, away) * 0.1;
    if (any(bowed < vec2<f32>(0.0)) || any(bowed >= vec2<f32>(1.0))) { return vec4<f32>(0.0); }
    let drawn = sample(input0, bowed);
    let at = bowed * frame.resolution / frame.pixel_ratio;
    let beam = 1.0 - 0.2 * (0.5 + 0.5 * cos(at.y * 2.0943951));
    let film = floor(frame.time * 24.0);
    let grain = (chance(floor(at) + vec2<f32>(film, film * 0.43)) - 0.5) * 0.006;
    let level = beam * (1.0 - 0.34 * dot(away, away)) * (0.995 + 0.005 * cos(frame.time * 17.31));
    let color = drawn.rgb * level + drawn.a * grain * vec3<f32>(0.65, 1.0, 0.55);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(drawn.a)), drawn.a);
}
"""


def bloom(drawing, near, far, *, strength, threshold, knee, deepening=0.0, grown=1.0):
    """A drawing under the light of what is bright in it, blurred by two deviations of which each has its strength."""
    bright = shader(BRIGHTNESS, drawing, threshold=threshold, knee=knee, grown=grown)
    return shader(BLOOM, drawing, bright.blurred(near), bright.blurred(far), strength=strength, deepening=deepening)


def shown(time, comes, there, goes, gone):
    """How much there is at a time of what comes and goes at those: 0 to 1."""
    return motion.envelope(time - comes, goes - comes, attack=there - comes, release=gone - goes)


class Key(NamedTuple):
    x: float
    y: float
    width: float
    height: float
    serial: int
    bank: int

    @property
    def lamp(self):
        return self.x + 0.77 * self.width, self.y + self.height - 7


def keys():
    for bank, (x, y, width, height, columns, rows) in enumerate(BANKS):
        across, down = (width - 42) / columns, (height - 42) / rows
        for row in range(rows):
            for column in range(columns):
                yield x + 21 + column * across, y + 21 + row * down, across - 7, down - 8, bank


KEYS = [Key(*place, serial, bank) for serial, (*place, bank) in enumerate(keys())]


# The wall.


def heights() -> Graphics:
    """The wall as a drawing in greys, black the deepest."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    pen.fill((0.36, 0.36, 0.36))
    pen.rect(0, 0, WIDTH, HEIGHT)

    def steps(x, y, width, height, *levels):
        """One rectangle within another, each `(inset across, inset down, height, corner radius)`."""
        for across, down, level, radius in levels:
            top, bottom = sorted((y + down, y + height - down))
            pen.fill((level, level, level))
            pen.rect(x + across, top, width - 2 * across, bottom - top, radius)

    for x, y, width, height, *_ in BANKS:
        steps(x, y, width, height, (0, 0, 0.06, 9), (3, 3, 0.46, 8), (9, 9, 0.57, 7), (18, 18, 0.25, 4),
              (24, 24, 0.36, 3))
    for key in KEYS:
        steps(key.x, key.y, key.width, key.height - 5,
              (3, 3, 0.17, 6), (4, 3, 0.43, 6), (9, 8, 0.52, 5), (14, 13, 0.62, 4), (19, 18, 0.45, 3))
    for x, y, width, height, level, radius in (
        (500, 288, 800, 586, 0.065, 33), (504, 291, 792, 580, 0.47, 30), (515, 298, 770, 565, 0.65, 27),
        (533, 315, 734, 540, 0.4, 23), (542, 329, 716, 524, 0.13, 20),
    ):
        steps(x, y, width, height, (0, 0, level, radius))
    for x, width in ((18, 389), (422, 956), (1393, 389)):
        steps(x, 891, width, 133, (0, 0, 0.07, 2), (4, 4, 0.51, 2), (11, 11, 0.43, 2))
    return pen


def fittings() -> Graphics:
    """What lies on the paint: covers with their screws, sockets for the lamps, vents, scratches and a sheen."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.stroke_linecap("round")
    pen.stroke_width(1.3)
    for x, y, width, height, *_ in BANKS:
        pen.no_fill()
        pen.stroke("#8f7855")
        pen.rect(x + 17, y + 18, width - 34, height - 37, 4)
        pen.stroke("#3e3020")
        pen.line(x + 18, y + height - 20, x + width - 17, y + height - 20)
        for across in (x + 20, x + width - 20):
            for down in (y + 22, y + height - 24):
                screw(pen, across, down)

    lamps = np.array([key.lamp for key in KEYS])
    pen.no_stroke()
    for color, radius in (("#16100b", 3.5), ("#594329", 2)):
        pen.fill(color)
        pen.instances(Path.circle(0, 0, radius), lamps)
    pen.stroke("#746044")
    pen.stroke_width(0.5)
    pen.lines([(key.x + 4, y, key.x + 7, y) for key in KEYS for y in np.arange(5) * 3 + key.y + 11])
    pen.stroke("#9f8962")
    pen.stroke_width(0.55)
    for scratch in range(110):
        x, y = 25 + scratch * 143.11 % 1748, 1028 if scratch % 3 else 885
        pen.line(x, y, x + 4 + scratch % 14, y - scratch % 3)

    sheen = [((0.8, 0.64, 0.34, 0.085), 0), ((0.4, 0.32, 0.17, 0.043), 0.175), ("transparent", 0.35),
             ((0.1, 0.07, 0.04, 0.13), 1)]
    pen.no_stroke()
    with pen.state():
        pen.apply(Transform((1750, 0, 0, 240, 25, 27)))
        pen.fill(Gradient.linear(0, 0, 1, 1, sheen))
        pen.rect(0, 0, 1, 1)
    return pen


def screw(pen, x, y):
    with pen.state():
        pen.no_stroke()
        for color, offset, diameter in (("#241b13", 1, 9), ("#82715a", 0, 7), ("#4b3b29", 0, 4)):
            pen.fill(color)
            pen.circle(x + offset, y + offset, diameter / 2)
        pen.stroke("#20190f")
        pen.line(x - 2, y + 1, x + 2, y - 1)


def lit_lamps() -> Graphics:
    """The lamps that burn on, each a halo and a core that is whitest a little up and to the left."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    halo = Gradient.radial(0, 0, 36.7, [((1, 0.65, 0.22, 0.65), 0), ((1, 0.46, 0.1, 0.3), 0.3),
                                        ((0.5, 0.23, 0.05, 0.15), 0.65), ("transparent", 1)])
    for key in KEYS:
        if (key.serial * 19 + key.bank * 7) % 11 > 6:
            continue
        with pen.state():
            pen.translate(*key.lamp)
            for paint, offset, diameter in (
                (halo, 0, 72), ("#da8c30", 0, 7), ("#ffde89", -0.6, 4.6), ("#fff4cc", -1, 3.2),
            ):
                pen.fill(paint)
                pen.circle(offset, offset, diameter / 2)
    return pen


def printing(words, x, y, size, color):
    return text(words, left=x, top=y, font_size=size, color=color)


def legend(key):
    """What is printed on a key: every third a word, the others a number."""
    color = RED if key.serial % 5 == 0 or key.serial % 17 == 2 else BLACK
    if key.serial % 3 == 0:
        return printing(LEGENDS[key.serial % 12], key.x + 4, key.y + 0.4 * key.height, 7.2, color)
    number = f"{251 + key.serial * 731 % 7754:03d}{'' if key.serial % 4 else 'M'}"
    return printing(number, key.x + 4, key.y + 0.4 * key.height, 10.2, color)


def vignette(pen, x, y, radius, *stops, width, height):
    """Colours outward from a point over a whole surface, in an oval of its shape; places are shares of its size."""
    with pen.state():
        pen.scale(width, height)
        pen.fill(Gradient.radial(x, y, radius, stops))
        pen.rect(0, 0, 1, 1)


def lens() -> Graphics:
    """The dark that gathers toward the edges of the whole picture."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    vignette(pen, 0.5, 0.47, 0.545, (0, "transparent"), (0.7, (0.025, 0.013, 0, 0.05)),
             (1, (0.022, 0.013, 0.005, 0.44)), width=WIDTH, height=HEIGHT)
    return pen


def swelling(key, delay, time):
    """A lamp that swells and sinks every 3.7 seconds."""
    x, y = key.lamp
    level = computed(lambda: motion.sine(time() - delay, 0.18, 1, period=3.7, phase=-0.25))
    return box(box(classes="core"), classes="halo", left=x - 18, top=y - 18, opacity=level)


# The tube.


def sector_lines(sector):
    """The lines of one of the eight sectors, each a list of corners, before the sector is turned to its place."""
    for rail in range(14):
        depth = 32 + rail * (12.7 + sector % 3 * 0.23)
        width = min(depth * (0.37 + sector % 2 * 0.022), 84)
        inset = 2.2 if (rail + sector) % 3 else 6
        yield [(18, 4 + rail * 2), (depth - 8, 4 + rail * 2), (depth - 8, width - inset), (depth, width - inset),
               (depth, -width), (depth - 8, -width), (depth - 8, -10 - rail * 1.8), (25, -10 - rail * 1.8)]
    for chip in range(5):
        x, y = 86 + chip * 27, -22 - chip * 4
        for out in (0, 3.4, 6.8):
            yield [(x - out, y - out), (x + 17 + out, y - out), (x + 17 + out, y + 13 + out), (x - out, y + 13 + out),
                   (x - out, y + 3), (x + 9, y + 3)]
    for chip in range(6):
        x, y = 62 + chip * 25, 12 + chip * 3.4 + (0 if (chip + sector) % 3 else 9)
        for out in (0, 3.2):
            yield [(x - out, y - out), (x + 16 + out, y - out), (x + 16 + out, y + 12 + out), (x + 4, y + 12 + out),
                   (x + 4, y + 4), (x + 12, y + 4)]
    for finger in range(18):
        x = 60 + finger * 8.4
        yield [(x, -3), (x, 5), (x + 3, 5)]


TURNS = [Transform.translate(ACROSS / 2, DOWN / 2) @ Transform.rotate(sector * tau / 8) for sector in range(8)]
LINES = [Path.polygon(corners, closed=False).transformed(turn.coefficients)
         for sector, turn in enumerate(TURNS) for corners in sector_lines(sector)]


def circuit() -> Graphics:
    pen = Graphics(ACROSS, DOWN)
    x, y = ACROSS / 2, DOWN / 2
    pen.stroke_linecap("round")
    pen.no_fill()
    pen.stroke_width(1.05)
    for index, line in enumerate(LINES):
        pen.stroke("#76d0a1" if index % 7 == 0 else "#398a58" if index % 3 == 0 else "#55b97e")
        pen.path(line)
    pen.stroke(GREEN)
    pen.stroke_width(1.6)
    for ring in range(4):
        pen.path(shapes.regular_polygon(8, start="22.5deg", radius=231 - ring * 3.8, x=x, y=y))
    pen.stroke("#74c991")
    pen.stroke_width(1)
    for rail in range(6):
        pen.line(x - 247, y - 9 + rail * 3, x + 247, y - 9 + rail * 3)
    pen.stroke(BRIGHT)
    pen.rect(x - 13, y - 13, 26, 26, 2)

    pads = [(turn.apply(45 + pad % 7 * 23, 20 + pad // 7 * 8), "#76d0a1" if (pad + sector) % 3 else "#a1eec4")
            for sector, turn in enumerate(TURNS) for pad in range(28)]
    pen.no_stroke()
    pen.instances(Path.rect(0, 0, 2.3, 3.6), [at for at, _ in pads], fill=[color for _, color in pads])
    return pen


def spark(index, time):
    """A spark that runs along one of the lines every 2.7 seconds."""
    along = computed(lambda: f"{motion.loop(time() - index * 0.11, 2.7):%}")
    return box(classes="spark", offset_path=LINES[(index * 17 + 9) % len(LINES)], offset_distance=along)


def letters():
    """Every letter of the inquiry, as the lines it is drawn in and when it is typed."""
    for words, start, top in INQUIRY:
        for index, character in enumerate(words):
            if character == " ":
                continue
            letter = Path()
            for corners in STROKES[character]:
                letter.extend(Path.polygon([(65 + x, 760 - y) for x, y in corners], closed=False))
            scale = TYPE_SIZE / 1000
            yield (letter.transformed((scale, 0, 0, scale, 57 + index * ADVANCE * TYPE_SIZE, top)),
                   start + index * KEYSTROKE)


def glass() -> Graphics:
    """What lies on the tube: corners that fall away, the light of the room on it, and scratches."""
    pen = Graphics(ACROSS, DOWN)
    pen.stroke_linecap("round")
    pen.no_stroke()
    vignette(pen, 0.45, 0.45, 0.58, (0, "transparent"), (0.64, "transparent"), (1, (0.01, 0.01, 0.008, 0.78)),
             width=ACROSS, height=DOWN)
    pen.fill(Gradient.linear(0, 5, 0, DOWN - 5, [((0.65, 0.54, 0.34, 0.08), 0), ((0.13, 0.18, 0.11, 0.045), 0.08),
                                               ("transparent", 0.65), ((0.53, 0.47, 0.27, 0.045), 1)]))
    pen.rect(5, 5, ACROSS - 10, DOWN - 10, 24)
    pen.no_fill()
    pen.stroke((0.5, 0.44, 0.28, 0.17))
    pen.stroke_width(1.3)
    pen.rect(7, 7, ACROSS - 14, DOWN - 14, 24)
    pen.stroke((0.4, 0.43, 0.32, 0.09))
    pen.stroke_width(0.4)
    for scratch in range(35):
        x, y = 18 + scratch * 113.71 % (ACROSS - 39), 20 + scratch * 179.91 % (DOWN - 42)
        pen.line(x, y, x + scratch % 5 + 1, y + 1)
    return pen


@sketch(size=(WIDTH, HEIGHT), capture_at=5.5, tags=("Studies/Film", "Interfaces/Film", "Materials/Relief"))
class NostromoMonitor:
    def setup(self):
        self.time = time = signal(0.0)
        self.letters = list(letters())
        power = computed(lambda: shown(time(), *POWER))
        blink = computed(lambda: motion.square(time() - 21.1, 0, 1, period=0.7, duty=0.6))

        # What the beam draws is a tree of its own, which the glass then bows.
        screen = Tree(ACROSS, DOWN, stylesheet=SCREEN_STYLESHEET)
        screen.render([
            box(image(circuit()), (spark(index, time) for index in range(24)), inset=0,
                opacity=computed(lambda: 1 - shown(time(), *CLEARED))),
            box(canvas(self.type, inset=0), box(classes="cursor", opacity=blink), inset=0,
                opacity=computed(lambda: shown(time(), *TYPED))),
        ])
        phosphor = bloom(screen, 1, 3.6, strength=(0.2, 0.13), threshold=0.1, knee=0.12, deepening=0.85, grown=4)
        return box(
            image(shader(WALL, stack(heights()).blurred(0.65)), classes="whole"),
            image(fittings()),
            map(legend, KEYS),
            (printing(*plate) for plate in PLATES),
            image(bloom(lit_lamps(), 2.4, 10.6, strength=(0.32, 0.3), threshold=0.18, knee=0.1), classes="whole"),
            (swelling(KEYS[(index * 23 + 5) % len(KEYS)], index * 0.39, time) for index in range(18)),
            box(classes="spill", opacity=power),
            box(image(shader(TUBE, phosphor), classes="whole", opacity=power), image(glass()), classes="tube"),
            image(lens()),
            stylesheet=STYLESHEET,
        )

    def update(self):
        self.time.set(self.context.clock.time % LOOP)

    def type(self, graphics):
        """Draws the letters typed so far."""
        time = self.time()
        if not TYPED[0] < time < TYPED[-1]:
            return
        graphics.no_fill()
        graphics.stroke_linecap("round")
        graphics.stroke_width(0.05 * TYPE_SIZE)
        for letter, start in self.letters:
            if time > start:
                graphics.stroke(with_alpha(GREEN, motion.clamp((time - start) / 0.022)))
                graphics.path(letter)
