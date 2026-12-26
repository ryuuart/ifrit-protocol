"""A colour circle of 1864 as its printer pulls it: four steel plates, one sheet of paper, and seventy-two hues.

ROUGE stands at the foot of the plate and the scale runs anticlockwise:
twelve named colours, and between each and the next five mixtures numbered
1 to 5. Every blade is five degrees of the circle less a sliver of paper.
The limb round them is lettered from inside, each label with its head toward
the centre, so the scale reads upright at the foot and upside down at the
head.

No ink has any of these colours. The sketch works out, for each of them, how
long its blade is bitten in acid on a yellow plate, on a red one and on a
blue one, to a tenth of a bite of which twenty-four are the deepest, and
prints the three over one another: every hue is what the inks leave of the
light of the paper, and no two are alike. A fourth plate, cut with the burin,
has the lines and the letters. The corners show what each plate prints alone,
the strip at the foot every whole depth of bite, and the four small circles at
the head how the circle is divided, into 3, 6, 12 and 72.

The sheet, seen from its printed side, goes through the press once for each
plate, and stands. Then a new one is laid and the next circle is printed, the
same hues dulled by a tenth of black more, up to nine tenths, which is the
tenth circle and the last. The first stands four times as long as the others.

The circle, its seventy-two names and colours, its title and its credits are
the plate's. How it was printed is the sketch's own account: that there were
four plates and in this order, how often each was bitten, the needles that
held the sheet, the proofs, the strip and the divisions, and what the title
says on the second circle and those after it.

EDIT THESE FIRST
  SCALES: the twelve names, each with its own colour and the five that follow it.
  INKS: what each ink takes of red, green and blue light where it lies thickest.
  BITES: how many bites the deepest place of a plate has.
  REGISTER: how far each plate falls from its place on the sheet.
  GAP: how many degrees of paper stand between two blades.
  PASS, PAUSE, STAND, LAY: the seconds of one pass, of the rest after it, of the finished sheet and of laying a new one.
  FIRST: how long the first circle stands.
"""

from functools import cache
from math import pi, radians

import numpy as np

from sigil import Graphics, Path, arrange, brush, motion, paths, shapes, sketch, use_time
from sigil.color import rgba
from sigil.compositor import shader, stack
from sigil.elements import box
from sigil.signals import computed

SCALES = {
    "ROUGE": "#b03d56 #b44055 #b84154 #ba4653 #bd474c #bf4c4a",
    "ROUGE ORANGÉ": "#cc5849 #d5624a #d96443 #e16740 #e4683b #ed723b",
    "ORANGÉ": "#f57438 #fa7b38 #fa833b #f8883d #f68d44 #f49247",
    "ORANGÉ JAUNE": "#ef994b #eea151 #eca953 #ebaf53 #e8b650 #e6bd4d",
    "JAUNE": "#e3c34b #dcc94b #d7c64b #d0c44b #c7bf4a #c2c04e",
    "JAUNE VERT": "#b7bc4e #abb64c #9fb452 #90ac56 #87a45a #83a35e",
    "VERT": "#7d9d64 #759865 #699168 #608c68 #5c8a66 #57896a",
    "VERT BLEU": "#54886e #518471 #508579 #4a807b #478089 #41798b",
    "BLEU": "#3e738a #45748f #3f6887 #395d83 #385680 #3e5581",
    "BLEU VIOLET": "#3d4977 #424b79 #464773 #494a76 #4b4773 #49446e",
    "VIOLET": "#4f466e #54456d #56456d #5a476d #5b4467 #5c4265",
    "VIOLET ROUGE": "#6a4166 #773b60 #853b5d #873d5e #913a5c #ab3753",
}
COLOURS = np.array([rgba(colour)[:3] for scale in SCALES.values() for colour in scale.split()])
LABELS = [label for name in SCALES for label in (name, *"12345")]
COUNT = len(COLOURS)

PAPER = (0.982, 0.955, 0.902)
# How much an ink takes of red, green and blue light where it is thickest, as a density.
INKS = np.array([(0.02, 0.20, 1.15), (0.07, 1.37, 1.04), (1.47, 0.59, 0.22)])
BLACK = (1.30, 1.34, 1.38)
FILM = 0.027                                     # what the rag leaves of the black, as a share of its thickest
BITES = 24
# Where each plate falls: across, down, a turn in thousandths of a radian, and what the damp sheet has stretched.
REGISTER = [(0.5, -0.3, 0.6, 0.4), (-0.6, 0.4, -0.5, 0.0), (0.3, 0.6, 0.4, -0.5), (0.0, 0.0, 0.0, 0.0)]

WIDTH, HEIGHT = 1200, 1500
PLATE = 56, 88, 1088, 1322
HEAD, FOOT, SIDE = 128, 1370, 84
CENTRE, RADIUS = (600, 749), 486
PITCH = 360 / COUNT
GAP = 0.9
BLADE_INNER, BLADE_OUTER = 0.366, 0.930
LIMB_INNER = 0.937
MEDALLION = 0.350
LIMB_MIDDLE = RADIUS * (1 + LIMB_INNER) / 2
TITLE = 224                                      # how wide the line that says what the circle holds is set
PROOF = 102                                      # the radius of what one plate prints, in each corner

PASS, PAUSE, STAND, FIRST, LAY, DRY = 1.1, 0.2, 5.0, 20.0, 0.8, 1.4
PULLED = 4 * (PASS + PAUSE)
PERIOD = PULLED + STAND + LAY
CIRCLES = 10
ROLLER = 74

DIDOT, EGYPTIAN, WIDE = "Didot, 'Bodoni 72', serif", "Superclarendon, Rockwell, serif", "Copperplate, 'Gill Sans'"
NARROW = "'Avenir Next Condensed', 'Arial Narrow', sans-serif"
# On the plate of lines red is what the burin cut and green how deep the acid went.
LINE = "#ff0000"
LIMB_BITES, RING_BITES = 3, 9

# `input0` is the three plates of colour, `input1` the plate of lines, and `input2` that plate with its ink spread.
PRESS = """
fn chance(p: vec2<f32>) -> f32 {
    var q = fract(vec3<f32>(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
fn chances(p: vec2<f32>) -> vec3<f32> {
    var q = fract(vec3<f32>(p.xyx) * vec3<f32>(0.1031, 0.1030, 0.0973));
    q += dot(q, q.yxz + 33.33);
    return fract((q.xxy + q.yzz) * q.zyx);
}
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
// How much ink lies here, about 1: the resin that was dusted on the plate and melted kept the acid off under each of its
// grains, small, middling and large, and what it left open between them is a net that holds the ink. The deeper the bite
// the further it has crept in under the grains, until the small ones are gone and the net is nearly shut.
fn aquatint(p: vec2<f32>, plate: f32, bite: f32) -> f32 {
    let at = p / 1.9 + plate * 91.7;
    let cell = floor(at);
    var nearest = 9.0;
    for (var row = -1; row <= 1; row++) {
        for (var column = -1; column <= 1; column++) {
            let beside = cell + vec2<f32>(f32(column), f32(row));
            let lot = chances(beside);
            let melted = select(select(0.76, 0.55, lot.z < 0.8), 0.36, lot.z < 0.4);
            let large = max(melted * (1.0 - 0.42 * bite) - 0.10 * bite, 0.02);
            let grain = beside + lot.xy - at;
            nearest = min(nearest, length(grain) / large);
        }
    }
    return 1.0 + (smoothstep(0.7, 1.1, nearest) - 0.40 - 0.485 * bite) * mix(0.95, 0.62, bite);
}
// Outside the plate above 0, inside it below.
fn off_plate(p: vec2<f32>) -> f32 {
    let half = params.plate.zw / 2.0;
    let q = abs(p - params.plate.xy - half) - half + 11.0;
    return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - 11.0;
}
fn round_to(value: f32, turn: f32) -> f32 { return floor(value / turn + 0.5); }
// The place on a plate that printed this place of the sheet.
fn on_plate(p: vec2<f32>, which: u32) -> vec2<f32> {
    let falls = params.falls[which];
    let from_centre = p - params.centre - falls.xy;
    let turn = falls.z * 0.001;
    let turned = vec2<f32>(from_centre.x + turn * from_centre.y, from_centre.y - turn * from_centre.x);
    return params.centre + turned * (1.0 - falls.w * 0.001);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let p = uv * size;
    let edge = off_plate(p);
    // A new sheet covers the printed one as far down as it is laid.
    let hem = params.laid + 3.0 * noise(vec2<f32>(p.x * 0.05, params.sheet)) - 1.5;
    let blank = p.y < hem;
    let pressed = !blank && p.y < params.fronts.x;

    // The paper: felted, rough as it was made, and smoothed where a plate was pressed into it.
    let tooth = noise(p * 0.75 + 9.0) * 0.6 + noise(p * vec2<f32>(0.31, 0.37)) * 0.4 - 0.5;
    let felt = noise(p * 0.019) * 0.6 + noise(p * 0.052) * 0.4 - 0.5;
    var light = 1.0 + tooth * select(0.055, 0.022, pressed && edge < 0.0) + felt * 0.022;
    var density = vec3<f32>(0.0);

    if pressed {
        // The mark of the plate: the damp paper went down over its filed edge, here steeper and there less, and rose a
        // little round it. The window is over the head and to the left, so the wall at the foot and the right catches it.
        let half = vec2<f32>(0.5, 0.0);
        let slope = normalize(vec2<f32>(off_plate(p + half.xy) - off_plate(p - half.xy),
                                        off_plate(p + half.yx) - off_plate(p - half.yx)) + 0.00001);
        let facing = dot(slope, vec2<f32>(0.55, 0.83));
        let gentle = 2.2 + 3.4 * noise(p * 0.013 + 3.0) + 0.8 * noise(p * 0.11);
        let wall = smoothstep(-gentle, -gentle * 0.45, edge) * (1.0 - smoothstep(-0.3, 1.6, edge));
        light += select(0.10, 0.055, facing > 0.0) * facing * wall;
        light += 0.075 * max(facing, 0.0) * smoothstep(0.25, 0.7, noise(p * 0.017 + 41.0))
            * exp(-(edge + gentle * 0.5) * (edge + gentle * 0.5) / 0.5);
        light -= facing * 0.03 * exp(-max(edge, 0.0) / 9.0) * step(0.0, edge);
        // The rag never quite clears the filed edge of its ink.
        density += params.black.rgb * 0.05 * wall * noise(p * vec2<f32>(0.05, 0.05) + 13.0) * step(p.y, params.fronts.w);
        for (var which = 0u; which < 3u; which++) {
            if p.y >= params.fronts[which] { continue; }
            let at = on_plate(p, which);
            // The strip at the foot shows the same bites on every circle, and all else gives way to the black.
            let strip = all(at > params.strip.xy) && all(at < params.strip.zw);
            let gives = select(params.strength, 1.0, strip);
            let bite = sample(input0, at / size)[which] * gives;
            if bite < 0.004 { continue; }
            // Ink is held against the walls of a bitten place, and lies over the grains of resin it was bitten round.
            let walls = min(min(sample(input0, (at + vec2<f32>(1.6, 0.0)) / size)[which],
                                sample(input0, (at - vec2<f32>(1.6, 0.0)) / size)[which]),
                            min(sample(input0, (at + vec2<f32>(0.0, 1.6)) / size)[which],
                                sample(input0, (at - vec2<f32>(0.0, 1.6)) / size)[which]));
            let wiped = (noise(at * vec2<f32>(0.021, 0.09) + f32(which) * 17.0) - 0.5) * 0.10;
            density += params.inks[which].rgb * bite
                * (aquatint(at, f32(which), bite) + wiped + 0.16 * (1.0 - walls * gives / bite) + 0.10 * params.wet[which]);
        }
        if p.y < params.fronts.w && edge < 0.0 {
            let at = on_plate(p, 3u);
            let cut = sample(input1, at / size);
            // The rag leaves a film on the steel, and draws a little ink out of the lines.
            let film = params.film * (0.7 + 0.6 * noise(p * vec2<f32>(0.006, 0.03)))
                + 0.09 * sample(input2, at / size).r;
            density += params.black.rgb * (cut.g * aquatint(at, 3.0, cut.g) + film);
            let ink = cut.r * (0.93 + 0.14 * noise(at * 0.9) + 0.05 * params.wet.w);
            density = mix(density, params.black.rgb * 1.75, clamp(ink, 0.0, 1.0));
        }
        // Two needles held the sheet to its place on every plate.
        for (var end = 0.0; end < 2.0; end += 1.0) {
            let hole = distance(p, vec2<f32>(params.plate.x + 26.0 + end * (params.plate.z - 52.0), params.centre.y));
            density += vec3<f32>(1.5) * (1.0 - smoothstep(1.3, 2.2, hole));
            light += 0.05 * (1.0 - smoothstep(0.6, 1.8, abs(hole - 3.0)));
        }
    }
    var color = params.paper * light * exp(-density);
    if params.laid > 0.0 && !blank { color *= 1.0 - 0.38 * exp(-(p.y - hem) / 11.0); }

    // The cylinder in its blankets. The felt is woven wool, laid round it with a seam that runs a little aslant; it bites
    // the sheet along a tight dark line, and on both sides of that the sheet lifts off the bed and takes some light.
    let across = (p.y - params.roller) / params.reach;
    if abs(across) < 1.0 {
        let round = asin(across);
        let wool = vec2<f32>(p.x, params.reach * round - params.roller);
        let nap = noise(wool * vec2<f32>(0.10, 0.8)) * 0.4 + noise(wool * vec2<f32>(0.9, 0.16)) * 0.3
            + noise(vec2<f32>(wool.x + wool.y * 0.6, wool.y - wool.x * 0.4) * vec2<f32>(0.55, 0.07)) * 0.3 - 0.5;
        let weave = 0.05 * sin(wool.x * 1.9) * sin(wool.y * 1.9);
        let worn = 0.10 * (noise(wool * vec2<f32>(0.006, 0.021)) - 0.5);
        let turn = 6.0 * params.reach;
        let from_seam = abs(wool.y + wool.x * 0.035 - turn * round_to(wool.y + wool.x * 0.035, turn));
        let seam = 1.0 - 0.45 * (1.0 - smoothstep(0.5, 2.2, from_seam)) + 0.10 * exp(-(from_seam - 5.0) * (from_seam - 5.0) / 6.0)
            - 0.22 * (1.0 - smoothstep(0.5, 1.3, abs(from_seam - 5.0))) * step(0.5, fract(wool.x / 11.0));
        let lit = 0.30 + 0.66 * max(0.0, cos(round + 0.55));
        color = vec3<f32>(0.80, 0.765, 0.69) * lit * seam * (1.0 + 0.24 * nap + weave + worn);
    } else {
        let off = (abs(across) - 1.0) * params.reach;
        let below = across > 0.0;
        color *= 1.0 + select(0.035, 0.05, below) * exp(-(off - 26.0) * (off - 26.0) / 130.0) * step(off, 90.0);
        color *= (1.0 - 0.72 * exp(-off / 2.6)) * (1.0 - 0.34 * exp(-off / select(9.0, 24.0, below)));
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


# Setting out: where a blade stands, and how long each plate is bitten for it.


def bites():
    """How many bites each colour takes on the yellow plate, the red and the blue, to a tenth of one.

    What a colour lacks of the light of the paper, less what the film of black on it takes, is shared among the three
    inks, and none gives less than nothing.
    """
    lost = np.maximum(-np.log(COLOURS / PAPER) - FILM * np.array(BLACK), 0)
    shares = np.linalg.solve(INKS.T, lost.T).T
    return np.clip(np.round(shares * BITES, 1), 0, BITES)


DEPTHS = bites()


def blackened(number):
    """How much of its colours a circle has given up to black, a tenth more than the one before it."""
    return (number - 1) / CIRCLES


def counted(bites):
    """A number of bites as the plate has it, with a comma and no more than a tenth."""
    return f"{bites:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def blades(pen, middle, radius, fill):
    """One blade to each colour, dealt anticlockwise from the foot."""
    half = radians(PITCH - GAP) / 2
    blade = shapes.sector(start=-half, end=half, inner_radius=BLADE_INNER / BLADE_OUTER, radius=radius * BLADE_OUTER)
    pen.no_stroke()
    pen.instances(blade, [middle] * COUNT, rotate=[radians(90 - PITCH * index) for index in range(COUNT)], fill=fill)


def corners():
    """The middle of what each plate prints alone, in the order of the pulls: along the head, then along the foot."""
    left, right = SIDE + PROOF + 2, WIDTH - SIDE - PROOF - 2
    high, low = HEAD + PROOF + 16, FOOT - PROOF - 16
    return [(left, high), (right, high), (left, low), (right, low)]


@cache
def tints():
    """The three plates of colour as one drawing, the bites of the first circle in its red, its green and its blue."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.clear("black")
    depths = DEPTHS / BITES
    blades(pen, CENTRE, RADIUS, depths)
    for plate, middle in enumerate(corners()[:3]):
        blades(pen, middle, PROOF, depths * np.eye(3)[plate])
    for plate in range(3):
        for bite in range(BITES):
            pen.fill(tuple(np.eye(3)[plate] * (bite + 1) / BITES))
            pen.rect(*step(plate, bite))
    return pen


def step(plate, bite):
    """The place of one depth of bite in the strip at the foot."""
    return CENTRE[0] - 144 + bite * 13, FOOT - 92 + plate * 19, 12, 17


STRIP = (step(0, 0)[0] - 4, step(0, 0)[1] - 4, step(0, BITES)[0] + 4, step(3, 0)[1] + 4)


# The plate of lines.


def tint(pen, middle, radius):
    """What the plate of lines has bitten in it: the cells of the numbers, and the ring round the title."""
    pen.no_stroke()
    pen.fill((0, LIMB_BITES / BITES, 0))
    cell = shapes.sector(start=radians(-PITCH / 2), end=radians(PITCH / 2), inner_radius=LIMB_INNER, radius=radius)
    turns = [radians(90 - PITCH * index) for index in range(COUNT) if LABELS[index].isdigit()]
    pen.instances(cell, [middle] * len(turns), rotate=turns)
    pen.fill((0, RING_BITES / BITES, 0))
    pen.path(shapes.sector(inner_radius=MEDALLION / BLADE_INNER, radius=radius * BLADE_INNER, x=middle[0], y=middle[1]))


def limb(pen):
    """The limb ruled into a cell for each blade, the twelve names in the white and the numbers on a tint."""
    tint(pen, CENTRE, RADIUS)
    pen.no_fill()
    pen.stroke(LINE)
    for share, width in (MEDALLION, 0.9), (MEDALLION - 0.012, 0.5), (LIMB_INNER, 0.7), (1, 1.3), (1.008, 0.5):
        pen.stroke_width(width)
        pen.circle(*CENTRE, RADIUS * share)
    pen.stroke_width(0.6)
    pen.path(shapes.ticks(COUNT, inner_radius=LIMB_INNER, start=radians(PITCH / 2), radius=RADIUS,
                          x=CENTRE[0], y=CENTRE[1]))
    pen.no_stroke()
    pen.fill(LINE)
    pen.text_align("center", "middle")
    places = arrange.ring(*CENTRE, LIMB_MIDDLE, COUNT, start="90deg", end=radians(90 - 360 + PITCH),
                          offset_rotate="reverse")
    for label, place in zip(LABELS, places):
        with pen.state():
            pen.translate(place.x, place.y)
            pen.rotate(place.angle)
            if label.isdigit():
                pen.text(label, 0, 0, font_size=13, font_family=DIDOT)
                continue
            words = label.split()
            for line, word in enumerate(words):
                pen.text(word, 0, (line - (len(words) - 1) / 2) * 9.5, font_size=8.4, font_family=DIDOT,
                         font_weight=700)


def outlined(pen, words, middle, baseline, **style):
    """The outline of a line of letters set about a middle."""
    set_words = pen.text_layout(words, **style)
    return set_words.outline().transformed((1, 0, 0, 1, middle - set_words.width / 2, baseline - set_words.baseline))


def cast(letters, reach, gap):
    """The shade that raised letters cast down and to the right, a gap of light left between it and them."""
    steps = [letters.transformed((1, 0, 0, 1, reach * share, reach * share)) for share in np.linspace(0.2, 1, 8)]
    return paths.subtract(paths.union(*steps), paths.offset(letters, gap, linejoin="miter"))


def swelled(pen, x, y, reach, width):
    """A rule that is thickest in its middle."""
    pen.path(brush.ribbon(Path.line(x - reach, y, x + reach, y), (0.3, 0.5, width, 0.5, 0.3)))


def title(pen):
    """The lines of the title that every circle has, as an engraver of letters cuts them."""
    x, y = CENTRE
    pen.no_stroke()
    pen.fill(LINE)
    wide = outlined(pen, "CERCLE CHROMATIQUE", x, y - 58, font_size=19.5, letter_spacing=2.2, font_family=WIDE,
                    font_weight=700)
    pen.path(wide)
    pen.stroke(LINE)
    pen.stroke_width(0.55)
    pen.path(brush.hatch(cast(wide, 3.4, 0.8), 1.15, angle="-45deg"))
    pen.no_stroke()

    # The small letter hangs from the head of the large ones.
    egyptian = dict(letter_spacing=1.4, font_family=EGYPTIAN, font_weight=700)
    name = paths.union(outlined(pen, "M", x - 123, y + 14, font_size=31.5, **egyptian),
                       outlined(pen, "r", x - 97, y + 3.5, font_size=17, **egyptian),
                       outlined(pen, "CHEVREUL", x + 30, y + 14, font_size=31.5, **egyptian))
    pen.path(cast(name, 4.2, 0.8))
    pen.stroke(LINE)
    pen.stroke_width(0.8)
    pen.no_fill()
    pen.path(name)
    # The ruling machine shades the face of a letter from its head down, each line a little heavier than the last.
    with pen.layer(clip=paths.offset(name, -0.9)):
        for line in range(16):
            pen.stroke_width(0.2 + 0.045 * line)
            pen.line(x - 160, y - 12 + line * 1.75, x + 160, y - 12 + line * 1.75)

    pen.no_stroke()
    pen.fill(LINE)
    pen.text_align("center", "alphabetic")
    for words, baseline, away in ("DE", -31, 44), ("RENFERMANT", 42, 90):
        pen.text(words, x, y + baseline, font_size=13, letter_spacing=2, font_family=DIDOT)
        swelled(pen, x - away, y + baseline - 4.5, 22, 1.7)
        swelled(pen, x + away, y + baseline - 4.5, 22, 1.7)
    swelled(pen, x, y + 104, 52, 3)
    pen.path(paraph(x, y + 122))


def numbered(pen, number):
    """The two lines of the title that change: which circle it is, and what has become of its colours."""
    x, y = CENTRE
    pen.text_align("left", "alphabetic")
    ordinal = pen.text_layout(str(number), font_size=27, font_family=DIDOT)
    raised = pen.text_layout("er" if number == 1 else "e", font_size=14, font_family=DIDOT)
    left = x - (ordinal.width + raised.width) / 2
    pen.text(ordinal, left, y - 96)
    pen.text(raised, left + ordinal.width + 1, y - 106)
    pen.text_align("center", "alphabetic")
    if number == 1:
        gothic(pen, "LES·COULEURS FRANCHES.", y + 71)
    else:
        gothic(pen, "LES COULEURS RABATTUES", y + 68)
        pen.text(f"à {number - 1}/{CIRCLES} de noir.", x, y + 88, font_size=15, font_style="italic", font_family=DIDOT)


def gothic(pen, words, baseline):
    """A line of narrow gothic, spaced to stand as wide as RENFERMANT with its rules."""
    style = dict(font_family=NARROW, font_weight=500, font_size=19.5)
    spacing = (TITLE - pen.text_layout(words, **style).width) / (len(words) - 1)
    set_words = pen.text_layout(words, letter_spacing=spacing, **style)
    pen.text_align("left", "alphabetic")
    pen.text(set_words, CENTRE[0] - TITLE / 2, baseline)
    pen.text_align("center", "alphabetic")


def paraph(x, y):
    """A flourish of the graver: loops that die away to both sides, heavy where the hand comes down."""
    turn = np.linspace(-1, 1, 240) * 4.5 * pi
    fade = np.cos(turn / 9) ** 1.5
    across, down = x + 4.6 * turn - 10 * np.sin(turn) * fade, y - 8 * np.cos(turn) * fade
    falling = np.gradient(down) / np.hypot(np.gradient(across), np.gradient(down))
    return brush.ribbon(Path.polygon(np.stack([across, down], 1), closed=False),
                        list(0.4 + 1.5 * np.clip(falling, 0, 1) ** 2))


def division(pen):
    """The circle divided by 3, by 6, by 12 and by 72, each division over the one before."""
    x, y, radius = CENTRE[0], HEAD + 62, 27
    pen.text_align("center", "alphabetic")
    pen.text("DIVISION DU CERCLE", x, HEAD + 22, font_size=10.5, letter_spacing=1.6, font_family=DIDOT)
    for place, count in enumerate((3, 6, 12, COUNT)):
        at = x + (place - 1.5) * 78
        turns = radians(90) + np.arange(count) * 2 * pi / count
        pen.no_fill()
        pen.stroke(LINE)
        pen.stroke_width(1.15)
        pen.circle(at, y, radius)
        pen.stroke_width(0.32)
        pen.path(shapes.ticks(count, inner_radius=0 if count < COUNT else 0.8, start="90deg", radius=radius,
                              x=at, y=y))
        if count < COUNT:
            pen.stroke_width(0.55)
            pen.path(shapes.regular_polygon(count, radius=radius, x=at, y=y).transformed((1, 0, 0, -1, 0, 2 * y)))
        pen.no_stroke()
        pen.fill(LINE)
        # The point of the compass has pricked the middle, and the circle wherever it was stepped round it.
        pen.circle(at, y, 1.3)
        if count < COUNT:
            for turn in turns:
                pen.circle(at + radius * np.cos(turn), y + radius * np.sin(turn), 1.5)
        pen.text(str(count), at, y + radius + 15, font_size=13, font_family=DIDOT)


def strip(pen):
    """The names and the numbers of the strip of bites at the foot."""
    pen.text_align("center", "alphabetic")
    pen.text("ÉCHELLE DES MORSURES", CENTRE[0], step(0, 0)[1] - 9, font_size=10.5, letter_spacing=1.6,
             font_family=DIDOT)
    for bite in range(BITES):
        x, y, wide, tall = step(2, bite)
        pen.text(str(bite + 1), x + wide / 2, y + tall + 11, font_size=8.5, font_family=DIDOT)
    pen.text_align("right", "alphabetic")
    for plate, ink in enumerate(("jaune", "rouge", "bleu")):
        x, y, wide, tall = step(plate, 0)
        pen.text(ink, x - 6, y + 13, font_size=12, font_style="italic", font_family=DIDOT)


def proofs(pen, number):
    """The four corners: a ring round what each plate prints alone, its name, and what was done to it."""
    black = blackened(number)
    depths = DEPTHS * (1 - black)
    said = []
    for pull, bitten in zip(("Premier tirage", "Deuxième tirage", "Troisième tirage"), depths.T):
        said.append([pull, f"de {counted(max(bitten[bitten > 0].min(), 0.1))} à {counted(bitten.max())} morsures",
                     f"pour {np.count_nonzero(bitten)} gammes"])
    said.append(["Dernier tirage", f"{counted(black * BITES)} morsures", f"pour {number - 1}/{CIRCLES} de noir"] if black else
                ["Dernier tirage", "gravé au burin,", f"limbe mordu {LIMB_BITES} fois,", f"couronne {RING_BITES} fois"])
    for plate, (ink, (x, y)) in enumerate(zip(("JAUNE", "ROUGE", "BLEU", "NOIR"), corners())):
        pen.no_fill()
        pen.stroke(LINE)
        for share, width in (1, 0.9), (LIMB_INNER, 0.4), (MEDALLION, 0.6):
            pen.stroke_width(width)
            pen.circle(x, y, PROOF * share)
        pen.stroke_width(0.35)
        pen.path(shapes.ticks(COUNT, inner_radius=LIMB_INNER, start=radians(PITCH / 2), radius=PROOF, x=x, y=y))
        pen.no_stroke()
        pen.fill(LINE)
        pen.text_align("center", "alphabetic")
        pen.text(str(plate + 1), x, y - 1, font_size=22, font_family=DIDOT)
        pen.text(ink, x, y + 15, font_size=10, letter_spacing=1, font_family=DIDOT)
        inward = 1 if x < CENTRE[0] else -1
        pen.text_align("left" if inward > 0 else "right", "alphabetic")
        top = HEAD + 22 if y < CENTRE[1] else FOOT - 4 - 15 * len(said[plate])
        for line, words in enumerate(said[plate]):
            pen.text(words, x + inward * (PROOF + 9), top + line * 15, font_size=12.5, font_style="italic",
                     font_family=DIDOT)
    if not black:
        ring = shapes.sector(start=0.5 * pi, end=2.5 * pi, inner_radius=1, radius=PROOF * 0.62, x=x, y=y)
        words, style = "✦ LES COULEURS FRANCHES N’ONT PAS DE NOIR ", dict(font_size=11.5, font_family=DIDOT)
        room = ring.length() - pen.text_layout(words, **style).width
        pen.text_on_path(pen.text_layout(words, letter_spacing=room / len(words), **style), ring)


def credits(pen):
    """The two rules, the running head over the one and the three credits under the other."""
    pen.stroke(LINE)
    pen.stroke_width(0.8)
    for y in HEAD, FOOT:
        pen.line(SIDE, y, WIDTH - SIDE, y)
    pen.no_stroke()
    pen.fill(LINE)
    pen.text_align("left", "alphabetic")
    pen.text("CHEVREUL.", SIDE + 2, HEAD - 8, font_size=12, letter_spacing=0.8, font_family=DIDOT)
    pen.text("Digeon sc.", SIDE + 2, FOOT + 18, font_size=12.5, font_style="italic", font_family=DIDOT)
    pen.text_align("right", "alphabetic")
    pen.text("Lamoureux Imp.", WIDTH - SIDE - 2, FOOT + 18, font_size=12.5, font_style="italic", font_family=DIDOT)
    pen.text_align("center", "alphabetic")
    pen.text("Publié par J.B. BAILLIÈRE et FILS, à Paris.", CENTRE[0], FOOT + 18, font_size=12.5, letter_spacing=0.3,
             font_family=DIDOT)


@cache
def standing():
    """What the plate of lines has for every circle."""
    pen = Graphics(WIDTH, HEIGHT)
    limb(pen)
    tint(pen, corners()[3], PROOF)
    title(pen)
    division(pen)
    strip(pen)
    credits(pen)
    return pen


@cache
def lines(number):
    """The fourth plate, what is cut in its red and what is bitten in its green."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.clear("black")
    black = blackened(number)
    if black:
        blades(pen, CENTRE, RADIUS, [(0, black, 0)] * COUNT)
        blades(pen, corners()[3], PROOF, [(0, black, 0)] * COUNT)
    pen.draw(standing())
    pen.no_stroke()
    pen.fill(LINE)
    numbered(pen, number)
    proofs(pen, number)
    return pen


# The press.


def at_press(time):
    """Which circle is on the press, how far down each plate has printed and how wet its ink is, where the cylinder is
    and how far a new sheet is laid."""
    # The first circle stands longer than the rest, so the time that is left over is taken out of it.
    time = time % (CIRCLES * PERIOD + FIRST - STAND)
    pulls, since = divmod(max(time - (FIRST - STAND), min(time, PULLED + STAND)), PERIOD)
    away = -4 * ROLLER
    fronts, wet, roller = [], [], away
    for plate in range(4):
        begun = since - plate * (PASS + PAUSE) - PAUSE
        reached = motion.tween(begun, -1.6 * ROLLER, HEIGHT + 1.6 * ROLLER, PASS, easing="sine-in-out")
        fronts.append(reached)
        if 0 < begun < PASS:
            roller = reached
        wet.append(motion.tween(begun, 1, 0, DRY, delay=PASS, easing="quad-out"))
    laid = motion.tween(since, 0, HEIGHT + 20, LAY, delay=PULLED + STAND, easing="cubic-in-out")
    return int(pulls) + 1, tuple(fronts), tuple(wet), roller, laid


@sketch(size=(WIDTH, HEIGHT), capture_at=8.0, pixel_ratio=2, tags=("Materials/Color",))
def chevreul_circle():
    time = use_time()
    press = computed(lambda: at_press(time()))

    def sheet():
        number, fronts, wet, roller, laid = press()
        cut = lines(number)
        return shader(PRESS, tints(), cut, stack(cut).blurred(2.6), fronts=fronts, wet=wet, roller=roller,
                      laid=laid, sheet=float(number), reach=float(ROLLER), plate=PLATE, centre=CENTRE, paper=PAPER,
                      strength=1 - blackened(number), strip=STRIP, inks=INKS.tolist(), black=BLACK, film=FILM, falls=REGISTER)

    return box(width=WIDTH, height=HEIGHT, background=computed(sheet))
