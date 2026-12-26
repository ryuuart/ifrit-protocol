"""A colour circle of 1864 as its printer pulls it: four steel plates, one leaf of India paper, and seventy-two hues.

ROUGE stands at the foot of the plate, to the left of the upright from which
the circle is divided, and the scale runs anticlockwise: twelve named
colours, and between each and the next five mixtures numbered 1 to 5. A
blade is five degrees of the circle less a strip of paper that is as wide at
the medallion as at the limb. The limb is lettered from inside, each label
with its head toward the centre, so the scale reads upright at the foot and
upside down at the head.

No ink has any of these colours. The sketch works out, for each of them, how
long its blade is bitten in acid on a yellow plate, on a red one and on a
blue one, to a tenth of a bite of which twenty are the deepest, and prints
the three over one another: every hue is what the inks leave of the light of
the paper, and no two are alike. A fourth plate rims the blades and has the
tints of the limb and the medallion, the lines and the letters. The corners
show what each plate prints alone, the scale at the foot every whole depth of
bite, and the four small circles at the head how the circle is divided, into
3, 6, 12 and 72.

Two needles through the sheet, one at the head and one at the foot, find a
hole in every plate, and each hole leaves a ring of its plate's ink: where the
rings part is how far that plate fell from its place, and the same colour
shows along the same side of every blade.

The leaf, thin and cream on a whiter sheet, seen from its printed side, goes
through the press once for each plate, and stands. Then a new one is laid and
the next circle is printed. Each is called by a tenth of black more than the
one before it, up to nine tenths, which is the tenth circle and the last: its
inks are thinned by one share of what the first has and its black is bitten
deeper by one share, the same each time. The first stands four times as long as
the others.

The circle with its names, its colours, its limb and its medallion, what the
title says, the dotted frame, the credits and the leaf are as the plates have
them, and the needles as others of the same book do. What the plates do not
say is the sketch's own account: that there were four and in this order, how
often each was bitten, the proofs, the scale and the divisions.

EDIT THESE FIRST
  SCALES: the twelve names, each with its own colour and the five that follow it.
  INKS: what each ink takes of red, green and blue light where it lies thickest.
  BITES: how many bites the deepest place of a plate has.
  REGISTER: how far each plate falls from its place on the sheet.
  GAP: how wide the strip of paper between two blades is.
  DULLED: how much of its inks a circle would lose by ten tenths, and how many bites of black it would gain.
  PASS, PAUSE, STAND, LAY: the seconds of one pass, of the rest after it, of the finished sheet and of laying a new one.
  FIRST: how long the first circle stands.
"""

from functools import cache, lru_cache
from math import asin, cos, pi, radians, sin

import numpy as np

from sigil import Graphics, Path, arrange, brush, motion, paths, shapes, sketch, use_time
from sigil.color import rgba
from sigil.compositor import shader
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

PAPER = (0.978, 0.966, 0.938)                       # the sheet
LEAF = (0.957, 0.930, 0.866)                        # the India paper laid on it, which takes the ink
# How much an ink takes of red, green and blue light where it is thickest, as a density.
INKS = np.array([(0.02, 0.20, 1.15), (0.07, 1.37, 1.04), (1.47, 0.59, 0.22)])
BLACK = (1.36, 1.35, 1.27)
FILM = 0.016                                     # what the rag leaves of the black, as a share of its thickest
BETWEEN = 0.075                                  # and how much more of it between the blades
DRAWN = 0.055                                    # what the rag draws out of the bitten places, as a share of it
BITES = 20
# Where each plate falls: across, down, a turn in thousandths of a radian, and what the damp sheet has stretched.
REGISTER = [(1.3, -0.5, 0.9, 0.7), (-0.9, 0.8, -0.8, 0.0), (0.5, 1.2, 0.6, -0.9), (0.0, 0.0, 0.0, 0.0)]

WIDTH, HEIGHT = 1200, 1500
PLATE = 56, 88, 1088, 1322
HEAD, FOOT = 128, 1370
LEFT, RIGHT = 73, 1127                           # the sides of the dotted frame
CENTRE, RADIUS = (600, 749), 486
NEEDLES = (CENTRE[0], PLATE[1] + 9, PLATE[1] + PLATE[3] - 7)
PITCH = 360 / COUNT
GAP = 5.4
BLADE_INNER, BLADE_OUTER = 0.366, 0.937
LIMB_INNER = 0.950
MEDALLION = 0.352
LIMB_MIDDLE = RADIUS * (1 + LIMB_INNER) / 2
TITLE = 262                                      # how wide the three long lines of the title are set
PROOF = 102                                      # the radius of what one plate prints, in each corner

PASS, PAUSE, STAND, FIRST, LAY, DRY = 1.1, 0.2, 5.0, 20.0, 0.8, 1.4
PULLED = 4 * (PASS + PAUSE)
PERIOD = PULLED + STAND + LAY
CIRCLES = 10
ROLLER = 74

ROMAN, ROMAN_BOLD = "'Bodoni 72', Didot, serif", dict(font_family="Didot, 'Bodoni 72', serif", font_weight=700)
EGYPTIAN = dict(font_family="Superclarendon, Rockwell, serif", font_weight=700)
SLAB = dict(font_family="'American Typewriter', Rockwell, serif", font_weight=300)
GROTESQUE = "'Helvetica Neue', Helvetica, Arial, sans-serif"
# On the plate of lines red is what the burin cut and green how deep the acid went. The ink is a soft grey: a broad
# stroke, which the rag wipes, prints greyer than a line, and the finest are cut deeper to be read at all.
LINE, BROAD, FINE, BARE = (0.68, 0, 0), (0.50, 0, 0), (1, 0, 0), "#000000"
CELL_BITES, MEDALLION_BITES, RING_BITES, RIM_BITES = 2, 1.4, 6, 7
# By how much ten tenths of black would thin the inks of the circle, and how deep it would be bitten itself.
DULLED = 0.62, 9.2

# `input0` is the three plates of colour, `input1` the plate of lines, and `input2` and `input3` the lines and the colours
# with their ink spread.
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
fn aquatint(p: vec2<f32>, plate: f32, bite: f32, dust: f32) -> f32 {
    let at = p / dust + plate * 91.7;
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
    return 1.0 + (smoothstep(0.7, 1.1, nearest) - 0.40 - 0.485 * bite) * mix(0.72, 0.34, bite);
}
// How much ink lies in a light tint, about 1: a scatter of dots, each where a grain of the ground let the acid through.
fn dotted(p: vec2<f32>, size: f32) -> f32 {
    let at = p / size;
    let cell = floor(at);
    var ink = 0.0;
    for (var row = -1; row <= 1; row++) {
        for (var column = -1; column <= 1; column++) {
            let beside = cell + vec2<f32>(f32(column), f32(row));
            let lot = chances(beside + 37.0);
            ink = max(ink, (0.5 + 0.5 * lot.z) * (1.0 - smoothstep(0.22, 0.62, length(beside + lot.xy - at))));
        }
    }
    return 0.42 + 1.15 * ink;
}
// The brown spots that damp leaves in an old paper: where they gather there are several, each a soft stain about a
// speck.
fn foxed(p: vec2<f32>) -> f32 {
    let gathered = smoothstep(0.56, 0.78, noise(p * 0.0062 + 41.0));
    var stain = 0.0;
    for (var size = 0; size < 2; size++) {
        let wide = select(17.0, 43.0, size == 1);
        let cell = floor(p / wide);
        let lot = chances(cell + f32(size) * 71.0 + 3.0);
        if lot.z > 0.02 + 0.16 * gathered { continue; }
        let from_middle = distance(p + 1.6 * noise(p * 0.5), (cell + 0.3 + 0.4 * lot.xy) * wide);
        let reach = wide * (0.06 + 0.20 * chance(cell + 19.0));
        stain += 0.55 * (1.0 - smoothstep(0.3 * reach, reach, from_middle));
        stain += 0.45 * exp(-from_middle * from_middle / 1.6);
    }
    return min(stain, 1.0);
}
// Outside a box above 0, inside it below.
fn off_box(p: vec2<f32>, corner: vec2<f32>, size: vec2<f32>, round: f32) -> f32 {
    let q = abs(p - corner - size / 2.0) - size / 2.0 + round;
    return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - round;
}
fn off_plate(p: vec2<f32>) -> f32 { return off_box(p, params.plate.xy, params.plate.zw, 5.0); }
fn round_to(value: f32, turn: f32) -> f32 { return floor(value / turn + 0.5); }
// The place on a plate that printed this place of the sheet.
fn on_plate(p: vec2<f32>, which: u32) -> vec2<f32> {
    let falls = params.falls[which];
    let from_centre = p - params.centre - falls.xy;
    let turn = falls.z * 0.001;
    let turned = vec2<f32>(from_centre.x + turn * from_centre.y, from_centre.y - turn * from_centre.x);
    return params.centre + turned * (1.0 - falls.w * 0.001);
}
// The ring of ink that the hole for a needle leaves, and the ink that stands along the filed edge of a plate.
fn hole_and_edge(at: vec2<f32>, plate: f32) -> f32 {
    let from_hole = min(distance(at, params.needles.xy), distance(at, params.needles.xz));
    let edge = off_plate(at);
    if from_hole > 6.0 && abs(edge) > 2.0 { return 0.0; }
    let ragged = noise(at * 1.3 + plate * 31.0);
    // The hole is empty, and holds its ink round its lip. No two plates were drilled to one width.
    let lip = 3.9 - 0.45 * plate;
    let hole = (1.0 - smoothstep(0.35, 0.95, abs(from_hole + 0.8 * ragged - lip))) * 0.55;
    let held = smoothstep(0.42, 0.75, noise(at * 0.021 + plate * 57.0));
    return hole + 0.22 * held * (0.6 + 0.8 * ragged) * (1.0 - smoothstep(0.15, 0.75, abs(edge + 0.6)));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let p = uv * size;
    let edge = off_plate(p);
    // A new sheet slides down over the printed one, and its foot has come as far as it is laid.
    let hem = params.laid + 3.0 * noise(vec2<f32>(p.x * 0.05, params.sheet)) - 1.5;
    let blank = p.y < hem;
    let pressed = !blank && p.y < params.fronts.x;
    let on_sheet = vec2<f32>(p.x, p.y + select(0.0, size.y + 20.0 - params.laid, blank));

    // The sheet is a stout rag paper, felted and rough. The India paper pasted on it is thin, smooth and cream, cut by
    // hand a little larger than the plate, and not quite square to it.
    let tilt = on_sheet + vec2<f32>(on_sheet.y - 750.0, 600.0 - p.x) * 0.0021 + 0.5 * noise(on_sheet * 0.03) - 0.25;
    let off_leaf = off_box(tilt, params.plate.xy - vec2<f32>(5.0, 4.0), params.plate.zw + vec2<f32>(10.0, 9.0), 0.0);
    let leaf = 1.0 - smoothstep(-0.3, 0.3, off_leaf);
    let tooth = noise(on_sheet * 0.75 + 9.0) * 0.6 + noise(on_sheet * vec2<f32>(0.31, 0.37)) * 0.4 - 0.5;
    let felt = noise(on_sheet * 0.019) * 0.6 + noise(on_sheet * 0.052) * 0.4 - 0.5;
    var light = 1.0 + tooth * mix(0.050, 0.018, leaf) + felt * 0.018;
    light -= 0.10 * exp(-max(off_leaf, 0.0) / 0.7) * step(0.0, off_leaf);
    // It has yellowed from its edges in, and stands foxed here and there, the thin leaf less than the sheet.
    let from_edge = min(min(on_sheet.x, size.x - on_sheet.x), min(p.y, size.y - p.y)) + 14.0 * noise(on_sheet * 0.02);
    let aged = 0.50 * exp(-max(from_edge, 0.0) / 14.0) + 0.16 * exp(-max(from_edge, 0.0) / 70.0) + 0.05 * felt;
    var density = vec3<f32>(0.035, 0.085, 0.190) * aged * (1.0 - 0.6 * leaf)
        + vec3<f32>(0.10, 0.22, 0.38) * foxed(on_sheet + 700.0) * mix(0.75, 0.42, leaf);

    if pressed {
        // The mark of the plate: the damp paper went down over its filed edge, here steeper and there less. The window is
        // over the head and to the left, so the wall at the foot and the right catches it.
        let half = vec2<f32>(0.5, 0.0);
        let slope = normalize(vec2<f32>(off_plate(p + half.xy) - off_plate(p - half.xy),
                                        off_plate(p + half.yx) - off_plate(p - half.yx)) + 0.00001);
        let facing = dot(slope, vec2<f32>(0.55, 0.83));
        let gentle = 2.0 + 3.0 * noise(p * 0.013 + 3.0);
        light += 0.045 * facing * smoothstep(-gentle, -gentle * 0.4, edge) * (1.0 - smoothstep(-0.3, 1.6, edge));
        light -= facing * 0.022 * exp(-max(edge, 0.0) / 9.0) * step(0.0, edge);
        for (var which = 0u; which < 3u; which++) {
            if p.y >= params.fronts[which] { continue; }
            let true_to = on_plate(p, which);
            density += params.inks[which].rgb * hole_and_edge(true_to, f32(which));
            // The rag draws a little ink out of the bitten places and leaves it on the steel beside them.
            let drawn = sample(input3, true_to / size)[which];
            if drawn < 0.0005 { continue; }
            // The varnish that kept the acid off was laid along each blade with a brush, and its edge is not a clean one.
            let ragged = noise(p * 1.15 + f32(which) * 23.0) + 0.6 * noise(p * 0.33 + f32(which) * 47.0);
            let at = true_to + (ragged - 0.8) * vec2<f32>(0.62, 0.5);
            // The scale at the foot shows the same bites on every circle, and all else gives way to the black.
            let strip = all(at > params.strip.xy) && all(at < params.strip.zw);
            let gives = select(params.strength, 1.0, strip);
            density += params.inks[which].rgb * params.drawn * gives * drawn;
            let bite = sample(input0, at / size)[which] * gives;
            if bite < 0.004 { continue; }
            // Ink is held against the walls of a bitten place.
            let walls = min(min(sample(input0, (at + vec2<f32>(2.0, 0.0)) / size)[which],
                                sample(input0, (at - vec2<f32>(2.0, 0.0)) / size)[which]),
                            min(sample(input0, (at + vec2<f32>(0.0, 2.0)) / size)[which],
                                sample(input0, (at - vec2<f32>(0.0, 2.0)) / size)[which]));
            let wiped = (noise(at * vec2<f32>(0.021, 0.09) + f32(which) * 17.0) - 0.5) * 0.13
                + (noise(at * 0.055 + f32(which) * 29.0) - 0.5) * 0.08;
            density += params.inks[which].rgb * bite * (aquatint(at, f32(which), bite, 0.70) + wiped
                + 0.17 * (1.0 - walls * gives / bite) + 0.10 * params.wet[which]);
        }
        if p.y < params.fronts.w && edge < 0.0 {
            let at = on_plate(p, 3u);
            let cut = sample(input1, at / size);
            // The rag leaves a film on the steel, and draws a little ink out of the lines.
            let film = params.film * (0.6 + 0.8 * noise(p * vec2<f32>(0.006, 0.03)))
                + 0.07 * sample(input2, at / size).r;
            // It lies thicker between the blades, where the rag goes over from one bitten place to the next.
            let out = distance(at, params.centre) / params.radius;
            let tinted = sample(input0, p / size).rgb;
            let bare = 1.0 - smoothstep(0.01, 0.06, max(tinted.r, max(tinted.g, tinted.b)));
            let between = step(params.blades.x, out) * step(out, params.blades.y) * bare * params.between;
            var ink = film + between * (0.7 + 0.6 * noise(at * 0.09)) + hole_and_edge(at, 3.0);
            if cut.g > 0.002 {
                let grain = mix(dotted(at, 0.80), aquatint(at, 3.0, cut.g, 0.80), smoothstep(0.12, 0.30, cut.g));
                ink += cut.g * grain * (0.9 + 0.2 * noise(at * 0.04 + 5.0));
            }
            // A line holds its ink unevenly along its length.
            if cut.r > 0.002 {
                ink += cut.r * (0.70 + 0.40 * noise(at * 1.4) * noise(at * 0.13 + 8.0) + 0.14 * noise(at * 0.5)
                    + 0.05 * params.wet.w);
            }
            density += params.black.rgb * ink;
        }
        // The needles themselves went through the paper.
        let pierced = min(distance(p, params.needles.xy), distance(p, params.needles.xz));
        density += vec3<f32>(1.3) * (1.0 - smoothstep(0.6, 1.3, pierced));
        light += 0.05 * (1.0 - smoothstep(0.4, 1.0, abs(pierced - 1.8)));
    }
    var color = mix(params.paper.rgb, params.leaf.rgb, leaf) * light * exp(-density);
    if params.laid > 0.0 && !blank { color *= 1.0 - 0.38 * exp(-(p.y - hem) / 11.0); }

    // The cylinder with its blanket thrown over it, a white wool felt whose cut end comes by once in a turn. The iron is
    // bare at both sides. It bites the sheet along a tight dark line, and on both sides of that the sheet lifts off the
    // bed and takes some light.
    let across = (p.y - params.roller) / params.reach;
    if abs(across) < 1.0 {
        let round = asin(across);
        let wool = vec2<f32>(p.x, params.reach * round - params.roller);
        let selvage = min(wool.x, size.x - wool.x) - 21.0 - 1.1 * noise(vec2<f32>(wool.y * 0.05, 3.0))
            - 0.6 * noise(vec2<f32>(wool.y * 1.1, 9.0));
        let lit = 0.36 + 0.64 * max(0.0, cos(round + 0.62));
        let nap = noise(wool * vec2<f32>(0.55, 0.8)) * 0.4 + noise(wool * vec2<f32>(1.3, 0.9)) * 0.3
            + noise(vec2<f32>(wool.x + wool.y * 0.6, wool.y - wool.x * 0.4) * vec2<f32>(0.35, 0.09)) * 0.3 - 0.5;
        let worn = noise(wool * vec2<f32>(0.006, 0.021)) * 0.6 + noise(wool * vec2<f32>(0.021, 0.06)) * 0.4 - 0.5;
        let turn = 6.283 * params.reach;
        let along = wool.y + wool.x * 0.012 + 1.5 * noise(vec2<f32>(wool.x * 0.05, 1.0)) + 60.0;
        let from_end = along - turn * round_to(along, turn);
        let end = 0.10 * exp(-abs(from_end + 1.2) / 0.9) * step(from_end, 0.0)
            - 0.42 * exp(-from_end / 3.2) * step(0.0, from_end);
        let felted = vec3<f32>(0.905, 0.885, 0.835) * lit * (1.0 + 0.13 * nap + 0.10 * worn + end);
        let shine = pow(max(0.0, cos(round + 0.55)), 7.0);
        let turned = 0.92 + 0.16 * noise(vec2<f32>(wool.x * 2.3, 4.0));
        let iron = vec3<f32>(0.34, 0.335, 0.33) * (lit + 0.7 * shine) * turned
            * (1.0 - 0.6 * exp(-max(-selvage, 0.0) / 2.5));
        color = mix(iron, felted, smoothstep(-0.5, 0.5, selvage));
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

    What a colour lacks of the light of the leaf, less what the film of black on it takes, is shared among the three
    inks, and none gives less than nothing. A plate is bitten a little short of its share, for the ink the rag draws out.
    """
    lost = np.maximum(-np.log(COLOURS / LEAF) - FILM * np.array(BLACK), 0)
    shares = np.linalg.solve(INKS.T, lost.T).T
    return np.clip(np.round(shares / (1 + DRAWN) * BITES, 1), 0, BITES)


DEPTHS = bites()
# The circle is divided from its upright, which is the strip of paper between ROUGE and the first mixture after it.
TURNS = np.radians(90 - PITCH * (np.arange(COUNT) - 0.5))


def blackened(number):
    """How many tenths of black a circle has, one more than the circle before it."""
    return (number - 1) / CIRCLES


def counted(bites):
    """A number of bites as the plate has it, with a comma and no more than a tenth."""
    return f"{bites:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def blade(radius):
    """One blade about its own middle line: its two sides run along those of the strips of paper beside it."""
    corners = []
    for share, way in (BLADE_OUTER, 1), (BLADE_INNER, -1):
        reach = radius * share
        half = radians(PITCH / 2) - asin(GAP / 2 * radius / RADIUS / reach)
        corners += [(reach * cos(turn), reach * sin(turn)) for turn in np.linspace(-half, half, 9)[::way]]
    return Path.polygon(np.array(corners))


def blades(pen, middle, radius, fill):
    """One blade to each colour, dealt anticlockwise from the foot."""
    pen.no_stroke()
    pen.instances(blade(radius), [middle] * COUNT, rotate=TURNS, fill=fill)


def corners():
    """The middle of what each plate prints alone, in the order of the pulls: along the head, then along the foot."""
    left, right = LEFT + PROOF + 14, RIGHT - PROOF - 14
    high, low = HEAD + PROOF + 16, FOOT - PROOF - 16
    return [(left, high), (right, high), (left, low), (right, low)]


def lettered(places):
    """Which of several places are in the lettering or within a letter's width of it."""
    x, y = places.T
    boxes = [(CENTRE[0] - TITLE / 2 - 16, CENTRE[1] - 132, CENTRE[0] + TITLE / 2 + 16, CENTRE[1] + 142),
             (CENTRE[0] - 165, HEAD + 6, CENTRE[0] + 165, HEAD + 112), (CENTRE[0] - 190, FOOT - 122, STRIP[2] + 8, FOOT),
             (LEFT, 0, LEFT + 90, HEAD), (LEFT, FOOT, RIGHT, HEIGHT)]
    for place in corners():
        middle, top = caption(*place)
        boxes.append((middle - 62, top - 20, middle + 62, top + 78))
        boxes.append((place[0] - 34, place[1] - 14, place[0] + 34, place[1] + 14))
    within = abs(np.hypot(x - CENTRE[0], y - CENTRE[1]) - LIMB_MIDDLE) < 20
    for left, top, right, foot in boxes:
        within |= (left < x) & (x < right) & (top < y) & (y < foot)
    return within


def caption(x, y):
    """Where the lines beside a corner's proof stand: their middle, and the first of them."""
    return x + (PROOF + 71) * (1 if x < CENTRE[0] else -1), HEAD + 24 if y < CENTRE[1] else FOOT - 77


def foul(pen, count, seed, fill):
    """The specks where the acid came through the ground of a plate and bit what should have stayed bare. The lettering
    was looked over with a glass, and any beside it were burnished out."""
    chance = np.random.default_rng(seed)
    places = chance.uniform((LEFT, PLATE[1] + 4), (RIGHT, PLATE[1] + PLATE[3] - 6), (count, 2))
    places = places[~lettered(places)]
    count = len(places)
    large = 0.22 + 0.24 * chance.exponential(1, (count, 1)) * chance.uniform(0.5, 1, (count, 2))
    pen.no_stroke()
    pen.instances(Path.circle(0, 0, 1), places, rotate=chance.uniform(0, pi, count), scale=large,
                  fill=np.outer(chance.uniform(0.25, 0.9, count), fill), blend_mode="plus-lighter")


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
        for bite in range(1, BITES + 1):
            pen.fill(tuple(np.eye(3)[plate] * bite / BITES))
            pen.rect(*step(plate, bite))
        foul(pen, 130, plate, np.eye(3)[plate])
    return pen


def step(plate, bite):
    """The place of one depth of bite in the scale at the foot, whose first is bare paper."""
    return CENTRE[0] - 13 * (BITES + 1) / 2 + bite * 13, FOOT - 93 + plate * 18, 13, 18


STRIP = (step(0, 0)[0] - 4, step(0, 0)[1] - 4, step(0, BITES + 1)[0] + 4, step(3, 0)[1] + 4)


# The plate of lines.


def tint(pen, middle, radius):
    """What the plate of lines has bitten in it: the cells of the limb, the medallion, a ring round each, and a rim to
    every blade."""

    def ring(inner, outer, depth):
        pen.fill((0, depth / BITES, 0))
        pen.path(shapes.sector(inner_radius=inner / outer, radius=radius * outer, x=middle[0], y=middle[1]))

    pen.no_stroke()
    ring(LIMB_INNER, 1, CELL_BITES)
    ring(BLADE_OUTER, LIMB_INNER, RING_BITES)
    ring(MEDALLION, BLADE_INNER, RING_BITES)
    ring(0, MEDALLION, MEDALLION_BITES)
    pen.no_fill()
    pen.stroke((0, RIM_BITES / BITES, 0))
    pen.stroke_width(1.4 * radius / RADIUS)
    pen.instances(blade(radius), [middle] * COUNT, rotate=TURNS)
    pen.no_stroke()


def limb(pen):
    """The limb ruled into a cell for each blade, with the twelve names and the numbers."""
    tint(pen, CENTRE, RADIUS)
    pen.no_fill()
    pen.stroke(LINE)
    for share, width in (MEDALLION - 0.008, 0.45), (MEDALLION - 0.014, 0.7), (1, 0.9):
        pen.stroke_width(width)
        pen.circle(*CENTRE, RADIUS * share)
    pen.stroke_width(0.75)
    pen.path(shapes.ticks(COUNT, inner_radius=LIMB_INNER - 0.004, start=radians(90), radius=RADIUS,
                          x=CENTRE[0], y=CENTRE[1]))
    pen.no_stroke()
    pen.fill((0.62, 0, 0))
    pen.stroke((0.62, 0, 0))
    pen.stroke_width(0.34)
    pen.text_align("center", "middle")
    places = arrange.ring(*CENTRE, LIMB_MIDDLE, COUNT, start=TURNS[0], end=TURNS[-1], offset_rotate="reverse")
    for label, place in zip(LABELS, places):
        with pen.state():
            pen.translate(place.x, place.y)
            pen.rotate(place.angle)
            if label.isdigit():
                pen.text(label, 0, 0, font_size=15.6, **ROMAN_BOLD)
                continue
            words = label.split()
            size = 9.0 if len(words) > 1 else 10.0
            for line, word in enumerate(words):
                with pen.state():
                    # A long name is cut narrower, to stand clear of the lines of its cell.
                    pen.scale(min(1, 34 / pen.text_layout(word, font_size=size, **ROMAN_BOLD).width), 1)
                    pen.text(word, 0, (line - (len(words) - 1) / 2) * 9.6, font_size=size, **ROMAN_BOLD)
    pen.no_stroke()


def spaced(pen, words, width, **style):
    """A line of letters spaced out to a width."""
    spacing = (width - pen.text_layout(words, **style).width) / (len(words) - 1)
    return pen.text_layout(words, letter_spacing=spacing, **style)


def drawn_by_hand(pen, words, x, y, width, tall, wide, weight, seed):
    """A line of plain capitals, ``tall`` high and ``wide`` of a type's own width, spaced out to a width from a place on
    their foot. They were drawn on the steel one by one, so no two are quite of a height or a width."""
    chance = np.random.default_rng(seed)
    letters = [pen.text_layout(letter, font_family=GROTESQUE, font_size=tall / 0.714, font_weight=weight)
               for letter in words]
    across = wide * chance.normal(1, 0.035, len(words))
    between = (width - sum(letter.width * share for letter, share in zip(letters, across))) / (len(words) - 1)
    heights, slants = chance.normal(1, 0.018, len(words)), chance.normal(0, 0.012, len(words))
    for letter, share, high, lean in zip(letters, across, heights, slants):
        if letter.text.strip():
            pen.path(letter.outline().transformed((share, 0, lean, high, x, y - letter.baseline * high)))
        x += letter.width * share + between


def swelled(pen, x, y, reach, width):
    """A rule that is thickest in its middle."""
    pen.path(brush.ribbon(Path.line(x - reach, y, x + reach, y), (0.3, 0.5, width, 0.5, 0.3)))


def title(pen):
    """The lines of the title that every circle has, the long ones all set to one width."""
    x, y = CENTRE
    left = x - TITLE / 2
    pen.no_stroke()
    pen.fill(BROAD)
    pen.text_align("left", "alphabetic")
    drawn_by_hand(pen, "CERCLE  CHROMATIQUE", left, y - 59, TITLE, 15.4, 0.80, 700, 3)
    pen.fill(LINE)
    pen.text_align("center", "alphabetic")
    pen.text("DE", x + 3, y - 28, font_size=12, letter_spacing=9, **ROMAN_BOLD)
    pen.text("RENFERMANT", x, y + 51, font_size=12.5, letter_spacing=1.2, **ROMAN_BOLD)

    # The name stands in the round: its letters are left bare in the tint, a hair line goes round them, and the shade
    # they cast down and to the right is laid in solid. The small letter hangs from the head of the large ones.
    large, small = dict(font_size=26.5, **EGYPTIAN), dict(font_size=16, **EGYPTIAN)
    first, second = pen.text_layout("M", **large), pen.text_layout("r", **small)
    rest = left + first.width + second.width + 12
    name = [first.outline().transformed((1, 0, 0, 1, left, y + 14 - first.baseline)),
            second.outline().transformed((1, 0, 0, 1, left + first.width + 1, y + 6 - second.baseline)),
            Path.rect(left + first.width + 5, y + 10.5, 3.6, 3.6)]
    chevreul = spaced(pen, "CHEVREUL", left + TITLE - rest, **large)
    name = paths.union(*name, chevreul.outline().transformed((1, 0, 0, 1, rest, y + 14 - chevreul.baseline)))
    pen.fill(BROAD)
    for share in np.linspace(1, 0.15, 8):
        pen.path(name.transformed((1, 0, 0, 1, 2 * share, 2 * share)))
    pen.fill(BARE)
    pen.stroke(LINE)
    pen.stroke_width(0.6)
    pen.path(name)
    pen.no_stroke()


def numbered(pen, number):
    """The lines of the title that change: which circle it is, and what has become of its colours."""
    x, y = CENTRE
    pen.fill(LINE)
    pen.text_align("left", "alphabetic")
    ordinal = pen.text_layout(str(number), font_size=21, **ROMAN_BOLD)
    raised = pen.text_layout("er" if number == 1 else "ème", font_size=14, letter_spacing=0.6, **ROMAN_BOLD)
    left = x - (ordinal.width + raised.width) / 2
    pen.text(ordinal, left, y - 102)
    pen.text(raised, left + ordinal.width + 1.5, y - 109)
    pen.rect(left + ordinal.width + raised.width / 2 - 2.5, y - 104.6, 6, 1.7)
    words = "LES·COULEURS FRANCHES." if number == 1 else "LES COULEURS RABATTUES,"
    pen.fill(BROAD)
    drawn_by_hand(pen, words, x - TITLE / 2, y + 95, TITLE, 16.6, 0.72, 400, 4)
    if number == 1:
        swelled(pen, x, y + 121, 60, 2.6)
        return
    pen.fill(LINE)
    before = pen.text_layout("à", font_size=13, **ROMAN_BOLD)
    after = pen.text_layout("de  noir.", font_size=13, letter_spacing=0.8, **ROMAN_BOLD)
    left = x - (before.width + after.width + 30) / 2
    pen.text(before, left, y + 127)
    pen.text(after, left + before.width + 30, y + 127)
    pen.text_align("center", "alphabetic")
    over = left + before.width + 14
    pen.text(str(number - 1), over, y + 121.5, font_size=9.5, **ROMAN_BOLD)
    pen.rect(over - 7, y + 123.4, 14, 0.8)
    pen.text(str(CIRCLES), over, y + 132, font_size=9.5, **ROMAN_BOLD)


def division(pen):
    """The circle divided by 3, by 6, by 12 and by 72, each division over the one before."""
    x, y, radius = CENTRE[0], HEAD + 58, 27
    pen.fill(FINE)
    pen.text_align("center", "alphabetic")
    pen.text("DIVISION DU CERCLE", x, HEAD + 21, font_size=11, letter_spacing=2.4, **SLAB)
    for place, count in enumerate((3, 6, 12, COUNT)):
        at = x + (place - 1.5) * 78
        turns = radians(90) + np.arange(count) * 2 * pi / count
        pen.no_fill()
        pen.stroke(LINE)
        pen.stroke_width(0.9)
        pen.circle(at, y, radius)
        pen.stroke_width(0.35)
        pen.path(shapes.ticks(count, inner_radius=0 if count < COUNT else 0.8, start="90deg", radius=radius,
                              x=at, y=y))
        if count < COUNT:
            pen.stroke_width(0.5)
            pen.path(shapes.regular_polygon(count, radius=radius, x=at, y=y).transformed((1, 0, 0, -1, 0, 2 * y)))
        pen.no_stroke()
        pen.fill(LINE)
        # The point of the compass has pricked the middle, and the circle wherever it was stepped round it.
        pen.circle(at, y, 1.1)
        if count < COUNT:
            for turn in turns:
                pen.circle(at + radius * np.cos(turn), y + radius * np.sin(turn), 1.3)
        pen.fill(FINE)
        pen.text(str(count), at, y + radius + 15, font_size=13, **SLAB)


def scale(pen):
    """The scale of bites at the foot: a cell to each depth from bare paper on, ruled, framed twice and numbered."""
    pen.fill(FINE)
    pen.text_align("center", "alphabetic")
    left, top, wide, tall = step(0, 0)
    right, foot = step(0, BITES + 1)[0], step(3, 0)[1]
    pen.text("ÉCHELLE DES MORSURES", CENTRE[0], top - 11, font_size=11, letter_spacing=2.4, **SLAB)
    for bite in range(BITES + 1):
        pen.text(str(bite), step(0, bite)[0] + wide / 2, foot + 11, font_size=8.3, **SLAB)
    pen.text_align("right", "alphabetic")
    for plate, ink in enumerate(("jaune", "rouge", "bleu")):
        pen.text(ink, left - 9, step(plate, 0)[1] + 13, font_size=12, **SLAB)
    pen.no_fill()
    pen.stroke(LINE)
    pen.stroke_width(0.5)
    pen.rect(left, top, right - left, foot - top)
    pen.rect(left - 4, top - 4, right - left + 8, foot - top + 20)
    pen.stroke_width(0.35)
    pen.lines([(step(0, bite)[0], top, step(0, bite)[0], foot) for bite in range(1, BITES + 1)]
              + [(left, step(plate, 0)[1], right, step(plate, 0)[1]) for plate in (1, 2)])
    pen.no_stroke()


def proofs(pen, number):
    """The four corners: a ring round what each plate prints alone, its ink, and what was done to it."""
    tenths = number - 1
    depths = DEPTHS * (1 - DULLED[0] * blackened(number))
    said = [[pull, f"mordu de {counted(max(bitten[bitten > 0].min(), 0.1))}", f"à {counted(bitten.max())} fois",
             f"pour {np.count_nonzero(bitten)} gammes."]
            for pull, bitten in zip(("Premier tirage,", "Deuxième tirage,", "Troisième tirage,"), depths.T)]
    least, most = (counted(pick(CELL_BITES, MEDALLION_BITES, RING_BITES, RIM_BITES)) for pick in (min, max))
    said.append(["Dernier tirage,", f"mordu de {least}", f"à {most} fois,", "couleurs sans noir."] if not tenths else
                ["Dernier tirage,", f"de {least} à {most} fois,", f"et {counted(DULLED[1] * blackened(number))} fois pour",
                 f"{tenths}/{CIRCLES} de noir."])
    for plate, (ink, (x, y)) in enumerate(zip(("JAUNE", "ROUGE", "BLEU", "NOIR"), corners())):
        pen.no_fill()
        pen.stroke(LINE)
        for share, width in (1, 0.7), (LIMB_INNER, 0.35), (MEDALLION, 0.5):
            pen.stroke_width(width)
            pen.circle(x, y, PROOF * share)
        pen.stroke_width(0.35)
        pen.path(shapes.ticks(COUNT, inner_radius=LIMB_INNER, start=radians(90), radius=PROOF, x=x, y=y))
        pen.no_stroke()
        pen.fill(FINE)
        pen.text_align("center", "alphabetic")
        pen.text(ink, x, y + 4, font_size=11.5, letter_spacing=1.2, **SLAB)
        beside, top = caption(x, y)
        pen.text(f"Fig. {plate + 1}.", beside, top, font_size=15.5, letter_spacing=1.1, **SLAB)
        for line, words in enumerate(said[plate]):
            pen.text(words, beside, top + 20 + line * 15, font_size=11.2, letter_spacing=0.65, **SLAB)


def credits(pen):
    """The dotted frame, the running head over it and the three credits under it."""
    # A toothed wheel was run along the ruler, and set down again where its first run ended.
    pen.stroke(LINE)
    pen.stroke_width(0.65)
    pen.stroke_dasharray((0.7, 0.6))
    for y, met in (HEAD, 742), (FOOT, 869):
        pen.line(PLATE[0] + 2, y, met + 6, y + 0.4)
        pen.line(met, y - 0.4, PLATE[0] + PLATE[2] - 2, y)
    for x, met in (LEFT, 911), (RIGHT, 517):
        pen.line(x, PLATE[1] + 22, x + 0.4, met + 6)
        pen.line(x - 0.4, met, x, PLATE[1] + PLATE[3] - 3)
    pen.stroke_dasharray(())
    pen.no_stroke()
    pen.fill(LINE)
    pen.text_align("left", "alphabetic")
    pen.text("CHEVREUL.", LEFT + 5, HEAD - 14, font_size=12.5, letter_spacing=0.6, font_family=ROMAN)
    pen.text("Digeon sc.", LEFT + 5, FOOT + 19, font_size=13, letter_spacing=0.4, font_style="italic", font_family=ROMAN)
    pen.text_align("right", "alphabetic")
    pen.text("Lamoureux Imp.", RIGHT - 5, FOOT + 19, font_size=13, letter_spacing=0.4, font_style="italic",
             font_family=ROMAN)
    pen.text_align("center", "alphabetic")
    pen.text("Publié par J.B. BAILLIÈRE et FILS, à Paris.", CENTRE[0], FOOT + 20, font_size=14.5, letter_spacing=0.5,
             font_family=ROMAN)


def scratches(pen, count, seed):
    """What the steel picked up in the workshop, each a hair of ink."""
    chance = np.random.default_rng(seed)
    pen.no_fill()
    pen.stroke((0.55, 0, 0))
    pen.stroke_width(0.3)
    for _ in range(count):
        start = chance.uniform((LEFT, HEAD), (RIGHT, FOOT))
        turn, reach = chance.uniform(0, 2 * pi) + np.linspace(0, chance.normal(0, 0.7), 8), chance.uniform(0.4, 2.2)
        pen.path(Path.polygon(start + np.cumsum(np.stack([np.cos(turn), np.sin(turn)], 1) * reach, 0), closed=False))
    pen.no_stroke()


@cache
def standing():
    """What the plate of lines has for every circle, over the black in its blades."""
    pen = Graphics(WIDTH, HEIGHT)
    limb(pen)
    tint(pen, corners()[3], PROOF)
    title(pen)
    division(pen)
    scale(pen)
    credits(pen)
    scratches(pen, 16, 5)
    foul(pen, 420, 7, (1, 0, 0))
    return pen


@lru_cache(2)
def lines(number):
    """The fourth plate, what is cut in its red and what is bitten in its green. Those of the circle on
    the press and of the one before it are kept."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.clear("black")
    black = DULLED[1] * blackened(number) / BITES
    if black:
        blades(pen, CENTRE, RADIUS, [(0, black, 0)] * COUNT)
        blades(pen, corners()[3], PROOF, [(0, black, 0)] * COUNT)
    pen.draw(standing())
    pen.no_stroke()
    numbered(pen, number)
    proofs(pen, number)
    return pen


@lru_cache(3)
def drawn_out(plate, reach):
    """A plate with its ink spread, as the rag spreads it: that of the colours is kept, and those of the last two plates
    of lines."""
    pen = Graphics(WIDTH, HEIGHT)
    with pen.layer(blur=reach):
        pen.draw(plate)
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
        return shader(PRESS, tints(), cut, drawn_out(cut, 2.6), drawn_out(tints(), 3.4), fronts=fronts, wet=wet,
                      roller=roller, laid=laid, sheet=float(number), reach=float(ROLLER), plate=PLATE, centre=CENTRE,
                      needles=NEEDLES, paper=PAPER, leaf=LEAF, strength=1 - DULLED[0] * blackened(number), strip=STRIP,
                      inks=INKS.tolist(), black=BLACK, film=FILM, drawn=DRAWN, falls=REGISTER, radius=float(RADIUS),
                      blades=(BLADE_INNER, BLADE_OUTER), between=BETWEEN)

    return box(width=WIDTH, height=HEIGHT, background=computed(sheet))
