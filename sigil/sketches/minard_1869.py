"""Minard's map of 1869, the French army's Russian campaign of 1812 as a band as wide as its men, run as time.

A lithograph lies on a dark cloth, printed from two stones. The black one
carries all that was written and ruled, by one man in four hands: the title
and the legend in ronde, the upright round hand of French clerks, which is
written here letter by letter with a broad pen, heavy going down and a hair
going up, swinging a t at the end of a word out along the line, and an s at
the end of a line round in a loop; the places in small, light, wide italic;
the numbers of men in figures smaller still, that stand upright across the
band and just off its edge, or within it where there is no room; and the
readings of the cold in bold, with the ends of the months raised. The other
stone carries the red and nothing else: one flat tint with no line round it.

The band is set out as a draughtsman does it: a pencil runs ahead from
station to station and marks across each the width of the men there, one
millimetre to ten thousand, and the band follows it. Where two legs meet both
are cut on the line that halves the angle between them, so every loss is a
step. Once a band has dried, its pencil is rubbed out to a trace. The red
grows east from the Niemen day by day, waits five weeks at Moscow, and comes
back black and thin. The two parts that were out on their own come back as
well, and the red is left whole where they pass it. The cold of the retreat is
drawn beneath, a line shaded on its under side, each reading hung from the
band by a line that drops on the day it was taken.

In one corner the date runs, with how many the army still has in all its
parts and how wide a band they would make, against a rule in millimetres of
the sheet; in the other a table fills with the same count as the army comes to
each place. A ring marks the Berezina, and figure A beside its note sets out
the crossing larger, the band hatched on its axis. These four and the
centigrade figures of the graph are the sketch's own, worked out from the same
numbers, and so are the pencil, the wandering of the rivers and the folds the
sheet has from a binding. The sheet then stands whole, fades to its printed
part, and begins again.

Beside this file, `march.csv` holds the strength each part of the army
carried on from each place, `temperatures.csv` the readings in degrees
Réaumur, `rivers.csv` where the rivers run, `cities.csv` the places, and
`legend.csv` the words over the map. All of these are Minard's but how far
each name stands from its place and the `day` columns, counted from 24 June
1812, which are the campaign's own dates where the sheet gives none.

EDIT THESE FIRST
  CAMPAIGN, PENCIL: which day of the campaign the ink and the pencil have come to at each second of the loop.
  MILLIMETRE: how many units of the sheet are one of its millimetres, and with it how wide a man is.
  ROUGE, NOIR, GRAPHITE: how much the red, the ink and the pencil take of red, green and blue light.
  NIB, HELD, OPEN, UPRIGHT: how broad the pen of the ronde is, in heights of a small letter, at what angle it is
    held, how wide the letters are written, and how little they lean.
  RONDE: the letters, each as the way the pen goes.
  STAGES: the lines of the table, each on its day.
  MOVED: the numbers that stand clear of what would cross them; for a name, its `dx` and `dy` in cities.csv.
"""

import csv
import datetime
import math
import pathlib
import re
import unicodedata
import zlib
from bisect import bisect_right
from functools import cache
from itertools import groupby, pairwise

import numpy as np

from sigil import Graphics, Path, brush, motion, paths, shapes, sketch
from sigil.compositor import shader
from sigil.text import layout

WIDTH, HEIGHT = 2560, 1240
DATA = pathlib.Path(__file__).with_suffix("")

MILLIMETRE = 4.2
MEN = MILLIMETRE / 10_000
LEAGUE = 160 / (25 * math.cos(math.radians(55)))  # of twenty-five to a degree, along the parallel of Smolensk

CAMPAIGN = motion.keyframes([(0, -1.5), (1.5, 0), (13.5, 82), (16, 117), (30, 173)])
CAMPAIGN_ENDS = 30
PENCIL = motion.keyframes([(0.1, 0), (6, 82), (13.3, 117), (17, 173)])
FADE, LOOP = 36.8, 38

BOARD, PAPER = "#29231c", "#e2d8c4"
ROUGE, NOIR, GRAPHITE = (0.15, 0.335, 0.35), (1.62, 1.70, 1.74), (0.46, 0.44, 0.41)
FOLDS = 640, 1280, 1920

MODERN = "'Bodoni 72', Didot, serif"               # the notes, the scales and the readings
LIGHT = "Didot, 'Bodoni 72', serif"                # the places, the men and the heading of the graph
NIB, HELD, OPEN = 0.26, math.radians(32), 1.5
UPRIGHT = 0.02                                       # how far the ronde leans, which is hardly at all
STRENGTH, FIGURES = 13.5, (LIGHT, "normal", 400, 1.3)  # how large the numbers of men are written, and in what
PLACES = 17.5, "left", LIGHT, "italic", 400, 1.3, 1.1  # the places: small, wide and light, with room between the letters
SET_LARGER = {"Thiers,", "Ségur,", "Fezensac,", "Chambray", "Jacob,"}  # the men the legend names, sloped as well
MONTHS = {6: "Juin", 7: "Juillet", 8: "Août", 9: "7bre", 10: "8bre", 11: "9bre", 12: "Xbre"}

BEREZINA = 155
RING, DETAIL = (917, 703, 36), (1590, 774, 84)      # the crossing on the map, and the figure that sets it out larger
STAGES = {0: "au Niémen", 54: "à Smolensk", 82: "à Moscou", 155: "à la Bérézina", 157: "la Bérézina passée",
          173: "au Niémen, repassé"}
RULE, TABLE = (84, 252), (2098, 142)                # the rule of widths, and the table with where its columns end
COLUMNS = 2322, 2394, 2478
# How far along a river its name begins, and how far off it stands.
RIVER_NAMES = {"Niémen R.": (384, -24), "Moskowa R.": (0, 16), "Dniéper R.": (244, 13), "Bérézina R.": (184, 13)}
# How far a number is moved along its band, by its men and the day they set out, and whether it stays on its own side, goes
# to the other or, at 0, is written within the red.
MOVED = {(422_000, 0): (-40, 1), (340_000, 4): (8, 0), (320_000, 20): (22, 1), (300_000, 24): (-46, 1), (280_000, 28): (0, 0),
         (240_000, 30): (-6, 0), (180_000, 34): (-4, 0), (145_000, 54): (-70, 1), (100_000, 75): (-60, 1), (60_000, 4): (48, -1),
         (6_000, 160): (-150, -1), (24_000, 138): (78, 1), (20_000, 160): (-44, 1), (14_000, 164): (-64, 1)}
# How far to the right of its line a reading of the thermometer begins.
READING_MOVED = {"- 9° le 9 9bre": -4, "- 11°": -15, "- 24° le 1er Xbre": -2, "- 26° le 7 Xbre": -46}
# The print keeps apart by colour what a ruling pen drew and what was filled in; what was written is black.
RULED, FILLED = "#ff0000", "#00ff00"

# The ronde: how far the hand goes on after each letter, and the points its pen goes through, with a | where it is lifted.
# A small letter is 100 high. A letter with a _ is the shape it has at the end of a word.
RONDE = {
    "a": (78, "53 82 42 98 27 100 9 82 4 48 12 12 29 0 44 14 53 46 | 55 100 53 50 54 14 65 0 84 30"),
    "b": (70, "-4 44 24 118 42 178 40 208 28 210 18 186 13 110 13 44 18 8 | 15 68 30 98 48 96 61 54 54 16 34 0 16 12"),
    "c": (58, "50 78 44 97 28 100 11 84 4 48 13 10 32 0 50 10 66 32"),
    "d": (70, "40 98 17 88 5 48 14 10 33 0 | 4 142 18 160 40 146 57 104 62 54 53 14 33 0"),
    "e": (58, "8 44 38 56 47 82 31 100 13 86 4 48 13 10 32 0 50 10 68 32"),
    "f": (46, "-6 40 24 116 44 180 42 208 30 211 20 186 16 110 16 0 14 -54 | -6 96 18 98 46 106"),
    "g": (76, "53 82 42 98 27 100 9 82 4 48 12 12 29 0 44 14 53 46 | 55 100 54 30 50 -50 34 -92 14 -94 8 -70 28 -34 56 0 82 34"),
    "h": (84, "-4 44 24 118 42 178 40 208 28 210 18 186 14 110 14 0 | 15 36 32 84 48 100 59 86 60 48 61 12 72 0 90 32"),
    "i": (42, "-2 60 14 98 | 14 100 13 50 14 12 26 0 46 32 | 20 144 23 134"),
    "j": (44, "-2 60 16 98 | 16 100 15 20 11 -50 -4 -92 -22 -92 -24 -68 2 -30 30 4 52 38 | 24 144 27 134"),
    "k": (68, "-4 44 24 118 42 178 40 208 28 210 18 186 14 110 14 0 | 15 44 36 88 54 98 58 80 40 56 26 52 | 30 54 42 22 56 2 76 28"),
    "l": (44, "-4 44 24 118 42 178 40 208 28 210 18 186 14 110 14 14 26 0 48 32"),
    "m": (108, "-6 52 14 98 | 14 100 13 50 13 0 | 14 6 29 54 48 98 | 48 100 47 50 47 0 | 48 6 63 54 82 98 | "
               "82 100 81 50 82 12 93 0 114 32"),
    "n": (80, "-6 52 14 98 | 14 100 13 50 13 0 | 14 6 31 56 52 98 | 52 100 51 50 52 12 63 0 84 32"),
    "o": (68, "36 99 14 88 4 50 14 12 34 0 | 24 96 38 100 54 86 61 50 52 14 32 0"),
    "p": (72, "-20 4 -2 56 16 106 | 16 112 14 40 14 -40 14 -104 | 15 34 32 84 47 100 60 84 63 48 53 10 36 0 22 10"),
    "q": (78, "53 82 42 98 27 100 9 82 4 48 12 12 29 0 44 14 53 46 | 55 100 53 40 53 -40 53 -104 | 54 -6 66 12 84 38"),
    "r": (60, "-20 -12 4 44 22 94 | 18 86 30 100 46 90 60 97 | 58 97 36 54 28 16 38 0 52 8 68 34"),
    "s": (52, "-12 0 8 36 32 108 | 31 108 34 78 49 44 44 10 24 0 6 6 8 22"),
    "t": (44, "15 142 13 80 14 14 26 0 48 32 | -8 95 14 98 40 106"),
    "u": (80, "-2 60 14 98 | 14 100 12 50 14 12 26 0 40 16 52 62 | 53 100 52 50 53 12 64 0 84 32"),
    "v": (70, "-2 66 13 100 23 86 20 40 31 0 | 40 82 50 100 63 84 62 46 50 12 30 0 | 60 88 70 84 80 92"),
    "w": (106, "-2 66 13 100 24 86 20 40 29 2 46 20 60 98 | 60 100 57 40 68 0 | 78 82 88 100 101 84 100 46 88 12 66 0 | 98 88 108 84 118 92"),
    "x": (82, "0 86 16 100 34 84 37 50 28 12 12 0 0 14 | 80 88 64 100 44 84 38 50 46 12 62 0 84 30"),
    "y": (76, "-2 60 14 98 | 14 100 12 50 14 12 26 0 40 16 52 62 | 54 100 53 30 50 -50 34 -92 14 -94 8 -70 28 -34 56 0 82 34"),
    "z": (62, "0 74 14 98 34 88 54 98 | 54 98 30 50 6 4 | 6 4 26 18 44 -8 46 -56 28 -92 6 -90 6 -64 34 -28 70 10"),
    "œ": (102, "36 99 14 88 4 50 14 12 34 0 | 24 96 38 100 52 86 58 50 50 14 32 0 | 58 46 84 58 92 84 78 100 62 86 54 48 62 10 80 0 96 10 112 32"),
    "s_": (84, "-12 0 8 36 30 108 | 29 108 31 78 43 44 37 10 18 0 4 14 14 38 40 36 66 22 96 34"),
    "t_": (84, "-2 60 13 92 | 13 94 12 40 14 8 26 2 50 14 76 4 106 20"),
    "e_": (66, "8 44 38 56 47 82 31 100 13 86 4 48 13 10 32 0 54 6 88 32"),
    "r_": (64, "-6 52 15 98 | 15 100 14 50 14 0 | 15 10 28 56 42 90 | 36 82 46 99 58 88 74 99"),
    "C": (100, "50 146 44 170 58 184 76 172 78 192 60 210 28 196 4 150 2 80 18 20 48 -2 80 14 106 50"),
    "F": (84, "0 158 4 184 26 192 56 184 82 192 104 212 | 74 188 52 130 44 60 30 10 4 -2 -20 10 -20 30 | 16 92 30 122 46 112 66 92 90 118"),
    "A": (112, "82 176 60 200 28 180 4 120 6 50 26 4 52 10 78 70 94 150 | 94 196 80 110 78 40 88 2 104 6 122 36"),
    "D": (112, "34 176 42 110 34 40 14 8 | 6 14 40 2 78 24 102 80 96 150 62 194 20 186 -4 140 -4 70 16 30"),
    "G": (100, "50 146 44 170 58 184 76 172 78 192 60 210 28 196 4 150 2 80 18 24 44 8 70 40 84 84 | 86 96 80 20 66 -50 "
               "42 -86 20 -80 24 -56 60 -16 104 30"),
    "I": (56, "-6 150 6 184 28 192 52 184 66 200 | 48 186 38 120 32 40 16 2 -8 0 -22 20"),
    "J": (56, "-6 150 6 184 28 192 52 184 66 200 | 48 186 38 120 30 30 14 -14 -10 -22 -26 -2"),
    "L": (72, "60 178 66 204 46 208 34 180 34 120 24 50 -8 8 | -14 18 4 26 24 10 46 -2 62 6 78 26"),
    "M": (136, "-34 36 -44 10 -26 -2 2 12 22 80 42 192 | 14 158 8 180 22 198 42 192 | 42 192 46 100 42 4 | 44 20 62 110 "
               "84 192 | 72 180 84 194 100 186 116 198 | 88 190 84 90 88 16 100 0 116 8 130 36"),
    "N": (120, "-34 36 -44 10 -26 -2 2 12 22 80 42 192 | 14 158 8 180 22 198 42 192 | 42 192 56 110 74 40 90 0 | 90 0 "
               "100 80 112 160 134 206"),
    "O": (104, "62 200 26 180 2 110 10 34 40 -2 76 20 98 90 86 168 58 202 36 184 40 158 58 160"),
    "P": (98, "58 194 48 130 40 60 26 16 -8 4 | -10 4 14 18 40 6 66 -2 84 8 | 26 124 2 140 2 180 34 206 74 202 92 176 86 "
              "134 62 112 50 118"),
    "R": (116, "58 190 50 110 40 40 18 0 -10 -2 -28 14 -26 36 | 30 134 8 150 8 184 40 206 78 202 94 172 84 126 54 108 | "
               "60 110 74 60 88 10 104 0 120 10 136 40"),
    "S": (74, "66 166 74 192 54 206 34 184 38 140 58 90 50 30 22 0 -8 2 -26 22 -20 40"),
    "T": (88, "0 150 6 184 30 196 60 184 86 190 102 208 | 58 184 24 150 6 90 12 30 38 0 68 12 92 46"),
    "W": (138, "0 160 14 190 30 170 26 80 32 0 | 32 0 50 80 72 186 | 70 196 66 80 74 0 | 74 0 108 60 124 140 112 188 96 176"),
    "X": (96, "0 160 14 190 34 176 52 100 68 20 84 0 100 24 | 96 180 78 194 56 130 36 50 12 0 -8 14"),
    "B": (92, "40 186 40 110 30 30 14 0 -8 8 | 10 150 14 184 46 204 78 186 76 136 44 112 | 44 112 78 104 88 60 72 12 40 "
              "0 18 12"),
    "0": (66, "34 146 14 124 6 72 14 14 32 0 52 24 58 80 48 132 32 146"), "1": (42, "2 98 26 144 | 26 146 22 70 22 0"),
    "2": (66, "8 112 14 142 36 148 52 122 44 76 6 6 | 6 6 24 12 40 0 60 14"),
    "3": (62, "8 124 22 146 46 138 46 104 22 80 | 22 80 50 70 54 32 36 2 12 0 4 20"),
    "4": (70, "38 146 20 90 2 38 | 2 38 30 44 66 40 | 48 86 44 40 44 -4"),
    "5": (64, "16 144 32 140 56 148 | 16 144 12 88 | 12 86 36 96 54 70 50 22 28 0 6 6 4 20"),
    "6": (64, "52 144 24 118 8 66 12 14 32 0 52 20 54 58 38 80 14 58"),
    "7": (58, "4 128 14 144 34 138 58 146 | 58 146 34 80 20 0"),
    "8": (64, "50 124 34 146 14 128 20 96 48 62 54 24 34 0 10 14 10 46 40 86 52 122"),
    "9": (64, "52 96 36 66 14 72 6 108 20 142 40 144 54 116 50 50 30 4 8 -8"), ".": (30, "10 6 14 1"),
    ",": (32, "12 14 19 -4 13 -26 -2 -46"), ";": (34, "14 80 17 74 | 12 14 19 -4 13 -26 -2 -46"),
    ":": (32, "13 80 16 74 | 11 6 14 1"), "’": (26, "14 206 14 178 6 160"), "-": (56, "4 52 24 58 40 48 60 58"),
    "—": (150, "0 40 140 40"), "(": (36, "36 180 14 120 10 50 28 -30"), ")": (36, "6 180 26 120 22 40 0 -30"),
}
# The grave and the circumflex are one and the same small wave in this hand.
ACCENTS = {"\N{COMBINING ACUTE ACCENT}": "24 128 38 168", "\N{COMBINING GRAVE ACCENT}": "4 136 18 152 34 138 52 154",
           "\N{COMBINING CIRCUMFLEX ACCENT}": "4 136 18 152 34 138 52 154", "\N{COMBINING CEDILLA}": "26 -4 34 -20 24 -40 8 -36"}

# `input0` is the red, `input1` what never changes of the ink, `input2` the pencil and `input3` the ink of the march. In
# both inks red is what was ruled, green what was filled in and black what was written.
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

    // Wove paper: a tooth, a cloudy felt, a margin that hands have worn and soiled, and a few rusty spots.
    let tooth = noise(p * 0.8) * 0.55 + noise(p * 0.37 + 5.0) * 0.45 - 0.5;
    var light = 1.0 + tooth * 0.045 + (clouds(p * 0.011) - 0.5) * 0.05;
    var density = vec3<f32>(0.04, 0.065, 0.10) * smoothstep(-13.0, 0.0, edge + 9.0 * (noise(p * 0.03) - 0.5));
    for (var layer = 0.0; layer < 2.0; layer += 1.0) {
        let wide = 90.0 + 150.0 * layer;
        let cell = floor(p / wide);
        let which = chance(cell + layer * 17.0);
        if which > 0.72 {
            let at = (cell + 0.2 + 0.6 * vec2<f32>(chance(cell + 3.1), chance(cell + 8.7))) * wide;
            let reach = 1.0 + 3.4 * chance(cell + 5.5) * chance(cell + 9.5);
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

    // The red, off a stone of its own that was laid a hair to one side of the other: one flat tint, grained as the stone is,
    // with fibres of the paper that it missed.
    let laid = sample(input0, (p - vec2<f32>(1.1, 0.7) + (noise(p * 0.6) - 0.5) * 0.7) / params.size).a;
    if laid > 0.003 {
        let grain = noise(p * 0.95 + 11.0) * 0.6 + noise(p * 0.45 + 29.0) * 0.4 - 0.5;
        let missed = smoothstep(0.86, 0.98, noise(p * vec2<f32>(0.62, 0.38) + 47.0)) * noise(p * 0.02 + 3.0);
        density += params.rouge * laid * params.live
            * (1.0 + 0.36 * grain + 0.16 * (clouds(p * 0.009 + 70.0) - 0.5) - 0.6 * missed);
    }

    // Graphite rubs off on the tops of the paper's tooth and misses its hollows.
    let lead = sample(input2, uv).a * params.live;
    density += params.graphite * lead * smoothstep(-0.28, 0.16, tooth + 0.35 * (noise(p * 0.05) - 0.5));

    // Greasy ink, off the stone: what was written swells a hair past the pen's line and lies thin in a few places, what was
    // ruled keeps its edge but skips now and then, and what was filled in is solid, nibbled at its edge, with a few specks.
    let creep = (vec2<f32>(noise(p * 0.55), noise(p * 0.55 + 23.0)) - 0.5) * 0.4;
    let stone = sample(input1, (p + creep) / params.size);
    let march = sample(input3, (p + creep) / params.size) * params.live;
    let written = 1.0 - (1.0 - max(stone.a - stone.r, 0.0)) * (1.0 - max(march.a - march.r - march.g, 0.0));
    let skips = 1.0 - 0.8 * smoothstep(0.88, 0.93, noise(p * 0.24 + 51.0));
    let ruled = skips * (1.0 - (1.0 - sample(input1, uv).r) * (1.0 - sample(input3, uv).r * params.live));
    let filled = sample(input3, (p + creep * 1.7) / params.size).g * params.live;
    if max(max(written, ruled), filled) > 0.003 {
        let slow = 0.4 * (clouds(p * 0.022) - 0.5);
        let thin = slow + smoothstep(0.84, 0.95, noise(p * 0.7 + 3.0)) * 0.30 + 0.20 * (noise(p * 0.85 + 60.0) - 0.4);
        let specks = 0.8 * smoothstep(0.95, 0.985, noise(p * 0.62 + 90.0));
        density += params.noir * max(max(pow(written, 0.9) * (1.0 - thin), ruled * (1.0 - slow)),
                                     filled * (1.2 - 0.3 * slow - specks)) * (1.0 - 0.75 * worn);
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
def set_word(word, size, family, style, weight, spacing):
    return layout(word, font_family=family, font_size=size, font_style=style, font_weight=weight, letter_spacing=spacing)


def write(pen, words, x, y, size, align="left", family=MODERN, style="italic", weight=400, spacing=0.6, narrow=1.0, ink=1.0):
    """A line of the small hands on its baseline, and the corners of what it covers.

    Every word is as the hand gave it, a hair higher or lower than the last,
    more or less slanted and with more or less ink. A pen cut for small
    letters has less spring in it, so the smaller they are the more its thin
    strokes are thickened.
    """
    words = words.split(" ")
    laid = [set_word(word, size, family, style, weight, spacing) for word in words]
    gap = size * 0.3
    wide = (sum(word.width for word in laid) + gap * (len(laid) - 1)) * narrow
    x -= wide * {"left": 0, "center": 0.5, "right": 1}[align]
    corners = [(x, y - size * 0.72), (x + wide, y - size * 0.72), (x + wide, y + size * 0.22), (x, y + size * 0.22)]
    for index, (word, line) in enumerate(zip(words, laid)):
        rise, lean, full = np.frombuffer(zlib.crc32(f"{word}{index}{y:.0f}".encode()).to_bytes(4), np.uint8)[:3] / 255 - 0.5
        ink_here = (0, 0, 0, ink * (0.93 + 0.14 * full))
        with pen.state():
            pen.apply((narrow, 0.012 * lean, -0.05 * lean, 1, x, y + 0.045 * size * rise))
            pen.fill(ink_here)
            pen.text(line, 0, 0)
            pen.no_fill()
            pen.stroke(ink_here)
            pen.stroke_width(max(0.48 - size * 0.011, 0.06))
            pen.text(line, 0, 0)
        x += (line.width + gap) * narrow
    return corners


# The ronde, and the broad pen it is written with.


def stroke(points):
    """The way of the pen through some points, near enough together that the nib turns smoothly."""
    return np.array(shapes.curve(np.array(points.split(), float).reshape(-1, 2)).points(tolerance=0.15))


@cache
def letter(name, last):
    """A letter with its accents, as it is at the end of a word or inside it: how far it goes on, and its strokes."""
    base, *accents = unicodedata.normalize("NFD", name)
    goes_on, strokes = RONDE.get(base + "_" if last else base, RONDE[base])
    strokes = [stroke(points) for points in strokes.split("|")]
    lifted = (24, 62) if base.isupper() else ((goes_on - 62) / 2, 0)
    return goes_on, strokes + [stroke(ACCENTS[accent]) + lifted for accent in accents]


def swept(way, nib):
    """What a broad nib covers as it goes: one area for each stretch over which the same corner of it leads.

    It is pressed on the way down and hardly touches on the way up, so a stem is heavy and a join is a hair.
    """
    steps = np.diff(way, axis=0)
    leads = np.where(steps[:, 0] * nib[1] >= steps[:, 1] * nib[0], 1, -1)
    down = np.pad(steps[:, 1] / np.maximum(np.hypot(*steps.T), 1e-6), 1, "edge")
    half = np.clip(0.62 + 0.24 * (down[1:] + down[:-1]), 0.3, 1.1)[:, None] * nib / 2
    ends = [0, *(np.flatnonzero(np.diff(leads)) + 1), len(steps)]
    for begin, end in pairwise(ends):
        run, reach = way[begin:end + 1], half[begin:end + 1]
        yield np.vstack([run + reach, (run - reach)[::-1]])[::leads[begin]]


@cache
def penned(word, height, slope, place=0, ends_line=False):
    """A word in ronde from where it begins on its baseline, and how far it goes.

    Its small slips come from the word and its `place`, so the same word in
    another place is written another way.
    """
    chance = np.random.default_rng(zlib.crc32(f"{word}{place}".encode()))
    # Large words are written with nearly the same pen as small ones.
    nib = np.array((math.cos(HELD), -math.sin(HELD))) * NIB * min(height, 8 + 0.42 * height)
    areas, along = [], 0.0
    low = height < 10 and word[0].isdigit()           # small figures stand as letters do, some hanging and some not
    for index, name in enumerate(word):
        last = 0 < index and not word[index + 1:index + 2].isalpha() and (name != "s" or ends_line)
        goes_on, strokes = letter(name, last or name == "r" and slope > 0.1)
        lean, rise, large = slope + chance.normal(0, 0.012), chance.normal(0, 1.3), 1 + chance.normal(0, 0.018)
        tall = 0.74 if low and name in "012" else 1
        rise -= 44 if low and name in "34579" else 0
        for way in strokes:
            right, up = way.T
            up = up * large * tall + rise
            areas += swept(np.stack([along + right * large * OPEN + up * lean, -up], 1) * height / 100, nib)
        along += (goes_on * large + 6) * OPEN
    return Path.polygons([area.tolist() for area in areas]), along * height / 100


def in_ronde(words, height, slope=UPRIGHT, place=0):
    """A line of the round hand: its words, the room before each, and how far it goes.

    A man's name is sloped and larger. Without a `place` the line is only measured.
    """
    words = words.split(" ")
    laid = []
    for index, word in enumerate(words):
        named = word in SET_LARGER
        laid.append(penned(word, height * (1.22 if named else 1), 0.17 if named else slope, place and place + index,
                           place != 0 and index == len(words) - 1 > 2))
    # Before a capital that begins with a sweep from the left there is more room.
    room = [0] + [height * (1.2 if word[0] in "FMNR" else 0.85) for word in words[1:]]
    return laid, room, sum(width for _, width in laid) + sum(room)


def ronde(pen, words, x, y, height, align="left", slope=UPRIGHT):
    """Writes a line of the round hand, its small letters so high, and answers how far it goes."""
    laid, room, wide = in_ronde(words, height, slope, int(x) * 4099 + int(y) * 64 + 1)
    x -= wide * {"left": 0, "center": 0.5, "right": 1}[align]
    for (word, width), before in zip(laid, room):
        with pen.state():
            pen.translate(x + before, y)
            pen.path(word)
        x += before + width
    return wide


def reading(pen, words, x, y, size, ink):
    """A reading of the thermometer in bold, a stop under each ending and the ending raised."""
    for index, part in enumerate(re.split("(bre|er|°)", words.replace("- ", "— "))):
        if index % 2 == 0:
            corners = write(pen, part, x, y, size, style="normal", weight=700, spacing=0.8, ink=ink)
        else:
            write(pen, ".", x, y, size, style="normal", weight=700, ink=ink)
            corners = write(pen, part, x + 1, y - size * 0.42, size * 0.62, style="normal", weight=700, spacing=0.3, ink=ink)
        x = corners[1][0]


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
        self.black, self.trunk = name.startswith("retreat"), name == "advance trunk"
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

    def leg(self, index: int, share: float = 1):
        """The four corners of a leg, or of the first part of it, cut off square."""
        half = self.men[index] * MEN / 2
        start, end, way = self.stations[index], self.stations[index + 1], self.ways[index]
        sides = []
        for side in (1, -1):
            begun, ended = start + self.mitres[index] * half * side, end + self.mitres[index + 1] * half * side
            reached = (self.lengths[index] * share - (begun - start) @ way) / ((ended - begun) @ way)
            sides.append((begun, begun + (ended - begun) * (motion.clamp(reached) if share < 1 else 1)))
        (left, left_end), (right, right_end) = sides
        return [left, left_end, right_end, right]

    def until(self, day: float):
        """The legs behind the head of the column on a day."""
        index = bisect_right(self.days, day) - 1
        if index < 0:
            return []
        done = self.legs[:index]
        if index < len(self.legs) and day > self.days[index]:
            share = (day - self.days[index]) / (self.days[index + 1] - self.days[index])
            done = [*done, self.leg(index, share)]
        return done

    def axis(self, day: float):
        """The line through the stations as far as a day."""
        head = [np.interp(day, self.days, line) for line in self.stations.T]
        return [*self.stations[:bisect_right(self.days, day)], head]

    def strengths(self):
        """Every number of men once, by the longest leg that has it, across the band and just off its edge."""
        legs = range(len(self.legs))
        for men, run in groupby(legs, key=lambda index: self.men[index]):
            index = max(run, key=lambda index: self.lengths[index])
            way_x, way_y = self.ways[index]
            turn = math.atan2(way_y, way_x) - math.pi / 2
            turn += math.pi if turn < math.radians(-125) else -math.pi if turn > math.radians(55) else 0
            upright = turn > -math.pi / 4              # so a number that lies across, beside a leg that stands
            moved, side = MOVED.get((men, int(self.days[index])), (0, 1))
            beside = side * (men * MEN / 2 + 6 + set_word(french(men), STRENGTH, *FIGURES).width / 2)
            if self.black:
                beside *= 1 if upright else -1
            elif self.trunk and turn > 0:
                beside = -beside
            along = self.lengths[index] * (0.68 if self.black and upright else 0.5) + moved
            x, y = self.stations[index] + self.ways[index] * along
            x, y = x + math.cos(turn) * beside, y + math.sin(turn) * beside
            if self.black and self.lengths[index] < men * MEN and index == 0:
                # The first leg out of Moscow is shorter than it is wide: its number stands before it.
                x, y, turn = self.stations[0][0] + 52, self.stations[0][1], 0
            yield french(men), x, y, turn, (self.days[index] + self.days[index + 1]) / 2


# What is on the stone and never changes.


def heading(pen):
    x, y = 322, 98
    for words, height, slope in (("Carte Figurative", 23, 0.15), ("des pertes successives en hommes de l’Armée Française "
                                 "dans la campagne de", 13.2, UPRIGHT), ("Russie 1812-1813.", 17, UPRIGHT)):
        x += ronde(pen, words, x, y, height, slope=slope) + 24
    middle = WIDTH / 2 - 24
    x = middle - 600
    for words, height in (("Dressée par", 9.4), ("M. Minard,", 13),
                          ("Inspecteur Général des Ponts et Chaussées en retraite.", 9.4)):
        x += ronde(pen, words, x, 136, height) + 14
    ronde(pen, "Paris, le 20 Novembre 1869.", x + 40, 141, 10)
    rows = [row["text"].replace("'", "’") for row in read("legend.csv")]
    top = 175
    for words in " ".join(rows[:3]), " ".join(rows[3:]):
        for line in broken_into_lines(words, 8.2, 1430):
            ronde(pen, line, middle, top, 8.2, "center")
            top += 28


def broken_into_lines(words, height, wide):
    """A text in ronde as the lines it is written in, each as full as it will go."""
    line = ""
    for word in words.split(" "):
        longer = f"{line} {word}".strip()
        if line and in_ronde(longer, height)[-1] > wide:
            yield line
            longer = word
        line = longer
    yield line


def rivers():
    """Each river with its name: the way it goes down the sheet, and the line that wanders about that as water does."""
    for name, rows in groupby(read("rivers.csv"), key=lambda row: row["river"]):
        points = [place(row) for row in rows]
        if name == "Dniéper R.":
            points.reverse()                          # listed from the foot of the sheet up
        course = Path()
        course.move_to(*points[0])
        for (x, y), (next_x, next_y) in pairwise(points[1:]):
            course.quadratic_curve_to(x, y, (x + next_x) / 2, (y + next_y) / 2)
        course.line_to(*points[-1])
        yield name, course, brush.ribbon(paths.displace(course, wandering(course.length(), int(points[0][0])), step=1),
                                         (0.8, 1.2, 0.9, 1.3, 1.1))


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
    for name, course, water in rivers():
        pen.path(water)
        along, off = RIVER_NAMES[name]
        line = set_word(name, 14, LIGHT, "italic", 400, 1.8)
        pen.text_on_path(line, course, along, baseline_shift=off)
        (x, y, *_), (end_x, end_y, *_) = course.point_at_length(along), course.point_at_length(along + line.width)
        covered.append([(x, y), (x + off + 14, y), (end_x + off + 14, end_y), (end_x, end_y)])
    for row in read("cities.csv"):
        name, (x, y) = row["name"], place(row)
        with pen.state():
            pen.no_fill()
            pen.stroke("black")
            pen.stroke_width(0.9)
            pen.circle(x, y, 2.2)
        x, y = x + float(row["dx"]), y + float(row["dy"])
        if name == "Moscou":
            covered.append(write(pen, name.upper(), x, y, 21, style="normal", weight=700, spacing=4.5))
        elif name == "Malo-jarosewli":
            covered += write(pen, "Malo-", x, y, *PLACES), write(pen, "jarosewli", x + 8, y + 18, *PLACES)
        else:
            covered.append(write(pen, name, x, y, *PLACES))
    return covered


def scale_of_leagues(pen):
    """Fifty leagues, by one and by five as far as they are needed; answers what it covers."""
    x, y = 1888, 702
    end = x + 50 * LEAGUE
    write(pen, "Lieues communes de France  (Carte de M. de Fezensac)", (x + end) / 2, y - 18, 15.5, "center", spacing=1.2)
    rule(pen, 1.0, (x, y), (end, y))
    for leagues in *range(6), *range(10, 26, 5), 50:
        at = x + leagues * LEAGUE
        rule(pen, 0.7, (at, y - (7 if leagues % 5 == 0 else 3.5)), (at, y))
        if leagues % 5 == 0:
            write(pen, str(leagues), at, y + 16, 12.5, "center", style="normal")
    return [[(x - 6, y - 38), (end + 6, y - 38), (end + 6, y + 22), (x - 6, y + 22)]]


def graph(pen):
    """The lines of the graph, in Réaumur to the right of its scale and centigrade to the left; answers what its name covers."""
    left, scale, right = across(26.7), across(37.6), WIDTH - 40
    for y in 868, 873:
        rule(pen, 0.9, (40, y), (right, y))
    covered = [write(pen, "TABLEAU GRAPHIQUE", 540, 916, 28, family=LIGHT, spacing=2, narrow=0.84)]
    for words, style in (("de la température en degrés du thermomètre de", "italic"), ("Réaumur", "normal"),
                         ("au dessous de zéro.", "italic")):
        covered.append(write(pen, words, covered[-1][1][0] + 14, 916, 27, style=style, narrow=0.88))
    rule(pen, 0.8, (40, cold(0)), (scale, cold(0)))
    rule(pen, 0.7, (scale, cold(0) - 10), (scale, cold(-30) + 12))
    for degrees in range(5, 31, 5):
        y = cold(-degrees)
        rule(pen, 0.5, (left if degrees % 10 == 0 else scale - 7, y), (scale + (0 if degrees % 10 == 0 else 7), y))
        write(pen, str(degrees), scale + 12, y + 4.5, 13.5, style="normal")
        write(pen, f"{degrees * 1.25:g}".replace(".", ","), scale - 12, y - 4, 12.5, "right")
    write(pen, "degrés", scale + 32, cold(-30) + 4.5, 13.5)
    write(pen, "centigrades", scale - 12, cold(-30) + 14, 12.5, "right")
    write(pen, "7bre Septembre,  8bre Octobre,  9bre Novembre,  Xbre Décembre.", right - 14, HEIGHT - 50, 13, "right")
    # The line that comes down from Kowno stands for no reading: the river the army crossed in June was ice.
    x, y = place({"lon": 24.0, "lat": 55.0})
    rule(pen, 0.55, (x, y + 3), (x, cold(-10)))
    for line, words in enumerate(("Les Cosaques passent au galop", "le Niémen gelé.")):
        write(pen, words, 84, cold(-10) + 26 + line * 20, 17, spacing=1.0)
    return covered


def rule_of_widths(pen):
    """A rule in millimetres of the sheet, which the band of the day is laid against."""
    x, y = RULE
    for mark in range(43):
        long = 13 if mark % 10 == 0 else 9 if mark % 5 == 0 else 5
        rule(pen, 0.8 if mark % 5 == 0 else 0.5, (x + mark * MILLIMETRE, y), (x + mark * MILLIMETRE, y + long))
        if mark % 10 == 0:
            write(pen, str(mark), x + mark * MILLIMETRE, y + 27, 13, "center", style="normal")
    rule(pen, 1, (x, y), (x + 42 * MILLIMETRE, y))
    write(pen, "millimètres", x + 42 * MILLIMETRE + 12, y + 12, 14)


def head_of_table(pen):
    x, y = TABLE
    edges = [x - 4, *(right + 8 for right in COLUMNS)]
    for words, right in ("hommes", COLUMNS[0]), ("millim.", COLUMNS[1]), ("sur cent", COLUMNS[2]):
        ronde(pen, words, right, y - 1, 6.6, "right")
    ronde(pen, "Restent en tout", x, y - 1, 7.6)
    edges.insert(1, COLUMNS[0] - 76)
    for left, right in pairwise(edges):
        rule(pen, 0.7, (left + 2, y + 8), (right - 2, y + 8))
        if right != edges[-1]:
            rule(pen, 0.6, (right, y - 16), (right, y + 31 + 5 * 20.5))


def stone():
    """All the ink that is there before the first day, and what of it a line may not cross."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    pen.fill("black")
    left, top, right, bottom = 40, 40, WIDTH - 40, HEIGHT - 40
    for width, *ends in ((1.1, (left, top), (right, top)), (2.2, (right, top), (right, bottom)),
                         (1.9, (left, bottom), (right, bottom)), (1.1, (left, top), (left, bottom))):
        rule(pen, width, *ends)
    for part in heading, rule_of_widths, head_of_table:
        part(pen)
    covered = map_of_places(pen) + scale_of_leagues(pen) + graph(pen)
    write(pen, "Autog. par Regnier, 8. Pas. Sᵗᵉ Marie Sᵗ Gᵃᵉᵐ à Paris.", 60, HEIGHT - 23, 13)
    write(pen, "Imp. Lith. Regnier et Dourdet", WIDTH - 60, HEIGHT - 23, 13, "right")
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
        water = next(water for name, _, water in rivers() if name.startswith("Bérézina"))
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
        write(pen, "A", at_x, at_y, 15, style="normal", weight=700)
    ronde(pen, "Passage de la Bérézina", note_x, note_y, 11.5)
    write(pen, "du 26 au 28 9bre 1812.", note_x, note_y + 26, 16, spacing=1.0)
    write(pen, f"{french(arrive)} hommes y arrivent, {french(pass_over)} la passent:", note_x,
          note_y + 47, 16, spacing=1.0)
    write(pen, f"la zône tombe de {millimetres(arrive)} à {millimetres(pass_over)} millimètres.", note_x,
          note_y + 67, 16, spacing=1.0)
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
        self.trunk = paths.union(*(Path.polygon(leg) for leg in self.main[0].legs))
        self.strengths = [number for zone in parts.values() for number in zone.strengths()]
        back = np.vstack([zone.stations for zone in self.main[1:]])[::-1]
        self.readings = [(row["label"], x, np.interp(x, *back.T), cold(float(row["reaumur"])), float(row["day"]))
                         for row in read("temperatures.csv") for x in [across(float(row["lon"]))]]
        self.stone, covered = stone()
        for words, x, y, turn, _ in self.strengths:
            along, tall = np.array((math.cos(turn), math.sin(turn))), np.array((-math.sin(turn), math.cos(turn)))
            wide = set_word(words, STRENGTH, *FIGURES).width / 2
            covered.append([(x, y) + along * wide * right + tall * 6 * low
                            for right, low in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        self.hung = [list(broken(x, hung, y, covered)) for _, x, hung, y, _ in self.readings]
        self.crossing = crossing(parts["retreat west"])
        self.red_stone, self.pencil, self.march = (Graphics(WIDTH, HEIGHT) for _ in range(3))
        self.shown = self.planned = None

    def draw(self):
        seconds = self.context.clock.time % LOOP
        day, planned = CAMPAIGN(seconds), PENCIL(seconds)
        # The pencil of each band is rubbed out when that band has dried, the last of it after the army is home.
        pencil = planned, day + 8 * max(seconds - CAMPAIGN_ENDS, 0)
        if pencil != self.planned and seconds < FADE:
            self.planned = pencil
            self.set_out(self.pencil, *pencil)
        if day != self.shown:
            self.shown = day
            self.lay(self.red_stone, day)
            self.ink(self.march, day)
        return shader(PRINT, self.red_stone, self.stone, self.pencil, self.march, size=(WIDTH, HEIGHT),
                      live=1 - motion.clamp((seconds - FADE) / (LOOP - FADE)), board=BOARD, paper=PAPER, rouge=ROUGE,
                      noir=NOIR, graphite=GRAPHITE, folds=[(fold,) for fold in FOLDS])

    def men(self, day: float) -> int:
        """All the men the army has on a day: those at its head, and those of every part that is out on its own."""
        day, last = max(day, 0), self.main[-1].days[-1]
        started = [zone for zone in self.main if zone.days[0] <= day][-1:]
        for part in self.apart:
            # A part has the strength it was left with until it is back with the others.
            if part[0].days[0] <= day and (day < part[-1].days[-1] or part[-1].days[-1] == last):
                started += [zone for zone in part if zone.days[0] <= day][-1:]
        return sum(zone.men[bisect_right(zone.days, day) - 1] for zone in started)

    def set_out(self, pen, day: float, dry: float):
        """The pencil: the axis from station to station, and across each the width of the men who go on from it.

        What set out a band that was done by the day `dry` is rubbed out down to a trace.
        """
        pen.clear()
        pen.no_fill()
        for zone in self.red + self.black:
            if day < zone.days[0]:
                continue
            pen.stroke((0, 0, 0, 1 - 0.92 * motion.clamp((dry - zone.days[-1] - 3) / 14)))
            pen.stroke_width(0.9)
            pen.path(Path.polygon(zone.axis(day), closed=False))
            for station, mitre, men, reached in zip(zone.stations, zone.mitres, zone.men, zone.days):
                if reached <= day:
                    half = mitre * (men * MEN / 2 + 8)
                    pen.line(*(station - half), *(station + half))

    def lay(self, pen, day: float):
        """The red, and a stroke of it as long as the band is wide, against the rule."""
        pen.clear()
        pen.no_stroke()
        pen.fill("black")
        legs = [leg for zone in self.red for leg in zone.until(day)]
        if legs:
            pen.path(Path.polygons(legs))
        if day < self.main[1].days[0]:
            pen.rect(RULE[0], RULE[1] - 15, self.men(day) * MEN, 13)

    def ink(self, pen, day: float):
        """The black as far as it has come, the numbers, the cold and the words of the day."""
        pen.clear()
        pen.no_stroke()
        pen.fill(FILLED)
        for zone in self.black:
            legs = zone.until(day)
            if legs:
                area = Path.polygons(legs)
                pen.path(area if zone in self.main else paths.subtract(area, self.trunk))
        pen.fill("black")
        for words, x, y, turn, passed in self.strengths:
            if day > passed:
                with pen.state():
                    pen.translate(x, y)
                    pen.rotate(turn)
                    write(pen, words, 0, 4.4, STRENGTH, "center", *FIGURES, ink=motion.clamp((day - passed) / 2))
        self.thermometer(pen, day)
        if day > BEREZINA:
            with pen.layer(opacity=motion.clamp((day - BEREZINA) / 3)):
                pen.draw(self.crossing)
        self.almanac(pen, day)

    def thermometer(self, pen, day: float):
        """The curve as the readings come in, shaded on its under side, each reading hung from the retreat."""
        for (words, x, hung, y, taken), parts in zip(self.readings, self.hung):
            if day > taken - 1:
                fallen = hung + (y - hung) * motion.clamp((day - taken + 1) / 3)
                for top, bottom in parts:
                    rule(pen, 0.55, (x, top), (x, bottom), share=min((fallen - top) / (bottom - top), 1))
                ink = motion.clamp((day - taken - 1) / 2)
                if words.startswith("Zero"):          # it stands at the head of the scale
                    reading(pen, words.replace("Zero", "Zéro"), x + 7, y + 5, 14, ink)
                else:
                    reading(pen, words, x + READING_MOVED.get(words, -22), y + 28, 15, ink)
        for (_, x, _, y, taken), (_, next_x, _, next_y, next_taken) in pairwise(self.readings):
            if day > taken:
                share = min((day - taken) / (next_taken - taken), 1)
                next_x, next_y = x + (next_x - x) * share, y + (next_y - y) * share
                rule(pen, 1.3, (x, y), (next_x, next_y))
                under = Path.polygon([(x, y), (next_x, next_y), (next_x, next_y + 9), (x, y + 9)])
                pen.no_fill()
                pen.stroke(RULED)
                pen.stroke_width(0.6)
                pen.path(brush.hatch(under, 4.6, angle="-62deg", jitter=0.12))
                pen.no_stroke()
                pen.fill("black")

    def almanac(self, pen, day: float):
        """The date, the men there are and the band they would make, and the table as far as it is filled."""
        x, y = RULE
        men = self.men(day)
        ronde(pen, dated(day), x - 4, y - 78, 15)
        ronde(pen, f"{french(men)} hommes en tout, {millimetres(men)} mill.", x - 2, y - 38, 8.4)
        if day >= self.main[1].days[0]:
            pen.fill(FILLED)
            pen.rect(x, y - 15, men * MEN, 13)
            pen.fill("black")
        for line, (reached, words) in enumerate(STAGES.items()):
            if day >= reached:
                left = self.men(reached)
                y = TABLE[1] + 26 + line * 20.5
                begins, ends = TABLE[0] + ronde(pen, words, TABLE[0], y, 6.7) + 6, COLUMNS[0] - 84
                if ends - begins > 8:
                    rule(pen, 0.4, (begins, y), (ends, y))
                for number, right in zip((french(left), millimetres(left), f"{100 * left / self.men(0):.0f}"), COLUMNS):
                    ronde(pen, number, right, y, 7.2, "right")
