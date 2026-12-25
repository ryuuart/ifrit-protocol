"""Rota Draconis · a paper dragon that eats the Sun.

Watch a lunar month, or turn the Moon by dragging round the wheel.
The moons down the left margin set the nearest new, first quarter, full and last quarter.
Press the central stone or Space to stop and start, the arrows to step a
day, E for a solar eclipse and L for a lunar one. Click a day in the row
beneath the dial to set the Moon's age.

Press S for the reverse of the dragon. There a golden thread joins 223
new moons in order. Pick any bead to go to its new moon. The bracket
keys step one whole lunation on either face.

The Sun stands still. The zodiac slips clockwise under it, the Moon goes
the other way, and the dragon follows the difference between two months.
His mouth and tail mark the crossings of the two coloured tracks. Their
separation is exaggerated so that even at new the Moon usually misses
the Sun. This is a model of the cycles with an invented starting sky.

EDIT THESE FIRST
  MONTH_SECONDS — how long the Moon takes to return to the Sun.
  SUN_ANGLE — the bearing of the Sun, clockwise from three o'clock.
  START — how many lunations before or after the perfect alignment to begin.
  LAPIS, VERMILION, JADE — the blue ground, wing membrane and scales.
"""

from math import atan2, cos, hypot, pi, radians, sin, tau
from pathlib import Path as FilePath

import numpy as np

from sigil import (
    Context,
    Gradient,
    Graphics,
    Path,
    arrange,
    brush,
    io,
    paths,
    shapes,
    sketch,
)
from sigil.text import register_font

WIDTH, HEIGHT = 1680, 1440
CENTER = 1052, 696
BASELINE = 1320
SCRIPT, = register_font(FilePath(__file__).with_suffix("") / "UnifrakturMaguntia-Book.ttf")
MONTH_SECONDS = 24
ECLIPTIC = 363
SUN_ANGLE = radians(-34)
START = -0.25
SYNODIC, DRACONIC, YEAR = 29.530589, 27.212221, 365.2422
SAROS, NODE_TURNS = 223, 19
SEASON = radians(17)
QUARTERS = [
    (238, 492, "Luna nova", "Coniunctio solis et lunæ."),
    (201, 597, "Luna crescens", "Pars dextra lucet."),
    (192, 702, "Luna plena", "Soli opponitur."),
    (208, 807, "Luna decrescens", "Pars sinistra lucet."),
]
FACE = "Baskerville, 'Iowan Old Style', Georgia, serif"
INK, NIGHT, LAPIS = "#0b0d19", "#101831", "#183e79"
GOLD, LEAF, BRONZE = "#e2b963", "#ffe9a1", "#936033"
SILVER, AZURE = "#e4eddb", "#82afcb"
VERMILION, WINE, JADE = "#d74c30", "#751f26", "#399786"
FOIL = Gradient.linear(-280, -450, 280, 450, [
    (BRONZE, 0), (LEAF, 0.13), (GOLD, 0.21), ("#b67c38", 0.35), ("#ffdf86", 0.51),
    (LEAF, 0.54), ("#cc8e3f", 0.65), (LEAF, 0.82), (GOLD, 0.91), (BRONZE, 1)])
STAR = shapes.star(4, inner_radius=0.31, waist=0.1)


def paint(pen, fill=None, edge=None, width=1):
    pen.fill(fill)
    if edge is None:
        pen.no_stroke()
    else:
        pen.stroke([(edge, width)])


def draw(pen, outline, fill=None, edge=None, width=1):
    """Lay down a cut of colour and its key line, or a pen stroke alone."""
    paint(pen, fill, edge, width)
    pen.path(Path.from_svg(outline) if isinstance(outline, str) else outline)


def rings(pen, *rules):
    pen.no_fill()
    for radius, colour, width in rules:
        pen.stroke([(colour, width)])
        pen.circle(0, 0, radius)


def around(pen, mark, radius, count, start=-pi / 2, **options):
    places = np.array(arrange.ring(0, 0, radius, count, start=start))
    pen.instances(mark, places[:, :2], rotate=places[:, 2], **options)


def inscription(pen, words, size, tracking, colour, *, y=0, radius=0, angle=-pi / 2, reverse=False):
    """A centred inscription, straight or round a rim. Radius measures to the midline of the capitals."""
    paint(pen, colour)
    pen.text_style(FACE, size, letter_spacing=tracking)
    if radius:
        circle = Path.circle(0, 0, radius + (0.34 if reverse else -0.34) * size)
        offset = ((-angle if reverse else angle) / tau % 1) * circle.length()
        pen.text_on_path(words, circle, offset, text_anchor="middle", side="right" if reverse else "left")
    else:
        pen.text_align("center")
        pen.text(words, 0, y + size * 0.34)


def jewel(pen, radius):
    """A raised garnet in a bezel of gold."""
    with pen.state():
        pen.scale(radius / 10)
        paint(pen, INK, GOLD, 1.1)
        pen.circle(0, 0, 10)
        paint(pen, Gradient.radial(-3, -4, 15, [("#fc9370", 0), ("#c13a23", 0.4), ("#5c1221", 0.74),
                                                ("#fa6331", 1)]), LEAF, 0.7)
        pen.circle(0, 0, 7.8)
        paint(pen, "#fff6c8")
        pen.ellipse(-2.8, -3.8, 2.3, 1.25)


def rosette(colour):
    pen = Graphics(60, 60)
    petal = Path.from_svg("M0 0 Q-12 -14 -4 -21 Q0 -24 4 -21 Q12 -14 0 0 Z")
    paint(pen, colour, GOLD, 1.5)
    around(pen, petal, 0, 8)
    paint(pen, LEAF)
    around(pen, Path.from_svg("M0 -5 Q-4 -17 0 -20 Q4 -17 0 -5"), 0, 8)
    jewel(pen, 8)
    return pen


def sky(pen):
    """A wind in profile blows the hair of the clouds in over the wheel."""
    chance = np.random.default_rng(27)
    stars = chance.uniform([382, 39], [1644, 1062], (1333, 2))
    stars = stars[(stars[:, 0] > 790) | (stars[:, 1] > 850)]
    paint(pen, "#cddaf1c4")
    pen.instances(Path.circle(0, 0, 1), stars, scale=chance.uniform(0.35, 1.35, len(stars)))
    paint(pen, GOLD)
    pen.instances(STAR, stars[::9], scale=chance.uniform(1, 7.5, len(stars[::9])))
    with pen.state():
        pen.translate(1453, 84)
        pen.rotate(-0.24)
        cloud = Path.from_svg("M-23 80 C-33 36 16 -4 59 12 C94 -30 176 2 165 59 "
                              "C204 59 219 123 174 134 C200 183 168 220 137 211 Q145 238 172 235 "
                              "C144 287 44 247 65 178 C21 199 -1 138 -23 80 Z")
        draw(pen, cloud, LAPIS, GOLD, 3)
        draw(pen, brush.hatch(cloud, 4.6, angle=-0.68), None, "#6890c0", 1)
        draw(pen, "M25 60 C12 -13 127 -17 114 50 C173 6 218 109 149 129 Q187 169 126 181 "
                  "C89 216 155 242 150 202 Q119 212 144 225 "
                  "M104 19 Q147 11 153 45 M124 61 C172 34 190 108 151 107 Q131 107 147 89 "
                  "M161 138 Q214 108 185 90 M105 175 Q84 221 125 240", None, GOLD, 2.2)
        for offset in range(6):
            stroke = Path.from_svg(f"M5 {133 + offset * 2} C-46 {185 + offset * 5} -109 {105 + offset * 9} "
                                   f"-181 {169 + offset * 10} S-301 {193 + offset * 7} -375 {191 + offset * 8}")
            draw(pen, brush.ribbon(stroke, [0.7, 3.5, 1.6, 4, 0.5]), AZURE if offset % 3 else GOLD)
        face = Path.from_svg("M134 83 Q117 158 64 160 C46 185 10 177 11 153 Q-6 157 -4 145 "
                             "Q-17 130 6 128 L8 119 L-12 115 Q-17 110 9 89 "
                             "C-20 30 49 16 90 35 Q137 36 134 83 Z")
        draw(pen, face, Gradient.linear(3, 100, 124, 55, [(LEAF, 0), (GOLD, 0.52), (BRONZE, 1)]), INK, 6)
        draw(pen, face, None, GOLD, 2)
        draw(pen, "M8 90 Q18 68 53 77 Q22 58 6 83 M15 89 Q24 82 45 90 Q28 104 15 89", INK)
        draw(pen, "M18 89 Q27 98 40 90 L27 87 Z", SILVER)
        paint(pen, INK)
        pen.circle(24, 90, 3.9)
        draw(pen, "M15 98 Q32 106 44 94 M14 119 Q32 102 55 114 C76 128 53 158 33 141 "
                  "M21 123 Q17 109 5 115 M10 88 L-5 110 M21 159 Q36 170 47 155", None, BRONZE, 2)
        draw(pen, "M-3 131 Q13 122 19 138 Q7 147 -1 147 Q-8 143 0 138 Z", WINE, INK, 1.3)
        draw(pen, "M-4 137 L13 137 M9 88 Q27 78 47 87", None, INK, 1.6)
        for x, y, angle, size in [(42, 33, 0.25, 1.2), (110, 40, 1, 1.4),
                                   (126, 102, 1.7, 1.12), (103, 146, 2.38, 0.93), (85, 80, 1.2, 0.76)]:
            with pen.state():
                pen.translate(x, y)
                pen.rotate(angle)
                pen.scale(size)
                draw(pen, "M-54 33 C-10 20 -51 -12 -10 -22 C16 -33 26 5 0 6 "
                          "Q-18 5 -8 -9 Q-37 19 46 -2 C20 27 -14 9 -27 27 Q-39 38 -54 33 Z", INK, GOLD, 2.6)
                draw(pen, "M-46 31 C-22 28 -44 -4 -9 -17 Q10 -22 9 -8 Q8 3 -5 0 "
                          "M-37 28 Q-27 7 18 7 M-31 19 Q-25 -8 -15 -6", None, LEAF, 1.8)


def margin(pen):
    """A flowering vine climbs the blue strip and folds over the initial."""
    blue = Gradient.linear(27, 0, 153, 0, [("#133966", 0), ("#185293", 0.6), (LAPIS, 1)])
    draw(pen, "M34 1063 V34 H994 Q927 45 818 95 H129 V341 Q129 395 169 433 "
              "C102 621 142 777 127 1038 Z", blue, GOLD, 2.7)
    draw(pen, "M42 1060 V41 H944 M137 958 Q120 713 176 430 Q135 391 136 331 M144 101 H823",
         None, BRONZE, 1.5)
    chance = np.random.default_rng(19)
    paint(pen, "#e7c585ad")
    for left, top, right, bottom in [(45, 47, 120, 987), (122, 42, 825, 89)]:
        pen.instances(STAR, chance.uniform([left, top], [right, bottom], (133, 2)),
                      scale=chance.uniform(0.7, 3.7, 133))
    stem = Path.from_svg("M99 1097 C-21 836 173 817 85 679 C-13 525 203 511 103 378 "
                         "C-5 232 157 193 80 104 C43 61 103 22 231 71 S434 17 545 68 S722 39 922 50")
    draw(pen, stem, None, INK, 9)
    draw(pen, stem, None, GOLD, 5.6)
    draw(pen, stem, None, LEAF, 1.5)
    shoots = ("M65 941 C136 903 152 956 115 972 C87 984 84 940 111 950 "
              "M91 837 C-28 764 98 678 85 765 Q77 786 54 764 "
              "M82 673 C193 735 165 568 112 617 Q89 640 125 652 "
              "M102 524 Q160 475 232 495 Q160 485 166 551 Q169 579 198 570 "
              "M95 535 C-11 535 31 396 88 445 Q120 476 76 485 "
              "M87 354 C185 420 166 309 115 320 Q82 332 107 353 "
              "M86 213 C-12 212 17 106 60 138 Q83 158 54 179 "
              "M306 84 C397 72 416 178 350 148 Q322 133 351 118 "
              "M487 54 C431 105 507 135 503 99 Q499 82 483 97 "
              "M667 83 C680 167 779 162 768 114 Q759 87 728 114 Q717 131 738 133")
    draw(pen, shoots, None, INK, 5)
    draw(pen, shoots, None, GOLD, 2.8)
    leaves = []
    for colour, shadow in [(GOLD, BRONZE), (INK, "#214066"), ("#427878", "#18424f")]:
        leaf = Graphics(90, 54)
        blade = Path.from_svg("M0 0 C26 -2 7 -32 38 -31 L32 -23 Q42 -32 51 -29 Q58 -24 75 -41 "
                              "Q72 -17 50 -16 L60 -15 Q55 -6 33 -10 Q37 -6 43 -5 C27 0 23 -9 0 0")
        draw(leaf, blade, colour, INK, 4)
        draw(leaf, blade, None, GOLD, 1.7)
        draw(leaf, "M11 -3 Q32 -14 51 -13 L42 -16 Q65 -21 74 -40 Q52 -21 32 -17 Z", shadow)
        draw(leaf, "M0 0 Q19 -3 35 -15 Q65 -27 72 -37 M20 -7 Q21 -20 30 -25 M34 -15 L47 -25 "
                   "M29 -11 Q40 -14 49 -11 M45 -19 L58 -21", None, LEAF, 1.25)
        leaves.append(leaf)
    for index, (x, y, heading) in enumerate(arrange.along(stem, 42, end="95%")):
        with pen.state():
            pen.translate(x, y)
            pen.rotate(heading + chance.uniform(-0.23, 0.23))
            scale = chance.uniform(0.61, 1.13) * (0.78 if y < 100 else 1)
            pen.scale(scale, scale if index % 2 else -scale)
            pen.draw(leaves[(index + index // 4) % 3])
    for colour, blooms in [(WINE, [(54, 755, 1.03), (121, 340, 0.78), (349, 126, 0.73), (731, 122, 0.62)]),
                            (INK, [(110, 953, 0.74), (79, 463, 1.14), (78, 83, 1.28), (510, 67, 0.83)]),
                            (JADE, [(124, 633, 0.88), (55, 162, 0.7), (225, 69, 0.79)])]:
        pen.instances(rosette(colour), [(x, y) for x, y, _ in blooms], scale=[s for _, _, s in blooms])


def lettering(pen, words, x, y, size, colour, *, face=SCRIPT, tracking=0, width=None):
    """Keep the scribe's baseline and narrow a long line to its ruled measure."""
    with pen.state():
        paint(pen, colour)
        pen.text_style(face, size, letter_spacing=tracking)
        line = pen.text_layout(words)
        pen.translate(x, y)
        if width and line.width > width:
            pen.scale(width / line.width, 1)
        pen.text_align("left")
        pen.text(line, 0, 0)


def initial(pen):
    """A raised R with the stem of the border running through its leg."""
    with pen.state():
        pen.translate(134, 108)
        paint(pen, WINE, INK, 7)
        pen.rect(0, 0, 162, 167)
        for inset, colour, width in [(0, GOLD, 3), (5, LEAF, 1), (12, BRONZE, 4), (15, GOLD, 1.5)]:
            paint(pen, None, colour, width)
            pen.rect(inset, inset, 162 - inset * 2, 167 - inset * 2)
        for y in range(9):
            paint(pen, "#bb6e43")
            pen.instances(STAR, [(24 + x * 14.3, 24 + y * 14.5) for x in range(9)], scale=3.6)
        for x, y in ((7, 7), (155, 7), (7, 160), (155, 160)):
            with pen.state():
                pen.translate(x, y)
                jewel(pen, 6)
        lettering(pen, "R", 20, 144, 148, INK, width=132)
        lettering(pen, "R", 17, 140, 148, LEAF, width=132)
        draw(pen, "M121 107 C160 165 221 178 269 145 C313 118 284 97 264 109 C244 120 267 131 273 118 "
                  "M146 132 C159 184 240 190 301 132", None, GOLD, 1.6)


def vellum():
    """The text and the landscape share a ground of black-dyed parchment."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.clear(INK)
    paint(pen, Gradient.radial(1050, 610, 1110, [("#20304a", 0), ("#10182b", 0.59),
                                               ("#101626", 0.79), ("#100f18", 1)]))
    pen.rect(0, 0, WIDTH, HEIGHT)
    paint(pen, Gradient.linear(0, 0, 190, 0, [("#030305b0", 0), ("#67443916", 0.5), ("#00000000", 1)]))
    pen.rect(0, 0, 200, HEIGHT)
    paint(pen, None, "#ba925659", 0.9)
    pen.lines([(x, 16, x, HEIGHT - 12) for x in (40, 55, 165, 175, 1624, 1636)])
    pen.lines([(24, y, WIDTH - 10, y) for y in (49, 66, 1368, 1383)])
    paint(pen, None, "#cca4644e", 0.85)
    pen.lines([(143, y, 756, y) for y in range(282, 961, 34)])
    sky(pen)
    margin(pen)
    initial(pen)
    lettering(pen, "ota Draconis", 317, 231, 102, LEAF, width=424)
    lettering(pen, "DE  SOLIS  ET  LVNÆ  DEFECTIBVS", 320, 272, 18, GOLD, face=FACE, tracking=2, width=360)
    for i, line in enumerate(["Duo sunt nodi lunæ, caput et cauda", "draconis. In his via lunæ viam solis",
                              "secat. Si luna nova prope nodum", "est, sol obscurari potest."]):
        lettering(pen, line, 179, 314 + 34 * i, 30, SILVER, width=420 - i * 20)
    lettering(pen, "¶", 148, 318, 34, VERMILION, face=FACE)
    return pen


def mount(pen):
    """The rim stands proud of the leaf. A string hangs from the trefoil above twelve o'clock."""
    paint(pen, Gradient.radial(0, 9, 595, [("#000005c0", 0.92), ("#00000000", 1)]))
    pen.circle(0, 9, 595)
    paint(pen, NIGHT, INK, 6)
    pen.circle(0, 0, 554)
    rings(pen, (554, BRONZE, 2), (550, GOLD, 2.5), (547, WINE, 3.5))
    with pen.state():
        pen.translate(0, -589)
        loop = "M0 20 C-37 47 -55 -8 -20 -7 C-44 -51 44 -51 20 -7 C55 -8 37 47 0 20 Z"
        draw(pen, loop, WINE, INK, 6)
        draw(pen, loop, None, GOLD, 4)
        draw(pen, loop, None, LEAF, 1)
        draw(pen, "M-76 43 C-60 32 -40 52 -17 20 L0 9 L17 20 C40 52 60 32 76 43 Q0 33 -76 43", JADE, GOLD, 1.8)
        draw(pen, "M0 -25 Q-13 -7 0 5 Q13 -7 0 -25 M-29 6 Q-10 -2 -6 11 Q-19 20 -29 6 "
                  "M29 6 Q10 -2 6 11 Q19 20 29 6", LEAF)
        pen.draw(rosette(LAPIS), 0, 15)


def moon(pen, phase, radius):
    """The terminator projects to half an ellipse. Waxing moons take light on the right."""
    with pen.state():
        pen.scale(radius)
        paint(pen, "#101629", GOLD, 0.05)
        pen.circle(0, 0, 1)
        if phase % 1 > 0.5:
            pen.scale(-1, 1)
        edge = cos(tau * phase)
        half = Path()
        half.move_to(0, -1)
        bow = 0.552285
        half.bezier_curve_to(bow, -1, 1, -bow, 1, 0)
        half.bezier_curve_to(1, bow, bow, 1, 0, 1)
        half.bezier_curve_to(edge * bow, 1, edge, bow, edge, 0)
        half.bezier_curve_to(edge, -bow, edge * bow, -1, 0, -1)
        half.close()
        draw(pen, half, Gradient.radial(0.35, -0.48, 1.55, [("#ffffec", 0), (SILVER, 0.56), (AZURE, 1)]))
        rings(pen, (1, LEAF, 0.036))


def marginalia(pen):
    """A miniature Moon begins each of the four short glosses in the outer margin."""
    for index, (x, y, title, gloss) in enumerate(QUARTERS):
        with pen.state():
            pen.translate(x, y)
            paint(pen, WINE if index % 2 == 0 else LAPIS, GOLD, 2.2)
            pen.circle(0, 0, 42)
            rings(pen, (38, BRONZE, 1), (31, LEAF, 1))
            paint(pen, LEAF)
            around(pen, STAR, 35, 24, scale=2.8)
            moon(pen, index / 4, 27)
            if index == 0:
                paint(pen, GOLD)
                pen.path(shapes.star(8, inner_radius=0.22, radius=13))
            lettering(pen, title, 58, -5, 33, LEAF, width=420 - x)
            lettering(pen, gloss, 59, 24, 20, SILVER, face=FACE, width=430 - x)


# Each sign is cut into a roundel to the left of its name.
SIGNS = [
    ("ARIES", "M0 13 L0 0 C0 -16 -15 -15 -12 -5 Q-10 -1 -7 -4 M0 0 C0 -16 15 -15 12 -5 Q10 -1 7 -4"),
    ("TAVRVS", "M-8 4 A8 8 0 1 1 8 4 A8 8 0 1 1 -8 4 M-12 -12 C-7 -12 -7 -4 0 -4 S7 -12 12 -12"),
    ("GEMINI", "M-11 -12 Q0 -6 11 -12 M-11 12 Q0 6 11 12 M-5 -9 V9 M5 -9 V9"),
    ("CANCER", "M12 -6 C2 -14 -13 -9 -12 -2 A5 5 0 1 0 -11 -6 M-12 6 C-2 14 13 9 12 2 A5 5 0 1 0 11 6"),
    ("LEO", "M-5 2 A5 5 0 1 0 -4 5 C-4 1 -14 -12 0 -12 C16 -12 -4 11 7 11 Q10 11 12 7"),
    ("VIRGO", ("M-14 -10 Q-10 -11 -10 -6 V8 M-10 -6 Q-4 -15 -4 -6 V8 M-4 -6 Q2 -15 2 -6 V2 Q2 10 12 12 "
              "M2 1 C6 -12 16 -5 9 3 Q6 8 -1 11")),
    ("LIBRA", "M-13 9 H13 M-13 3 H-4 A7 7 0 1 1 4 3 H13"),
    ("SCORPIO", ("M-14 -10 Q-10 -11 -10 -6 V8 M-10 -6 Q-4 -15 -4 -6 V8 M-4 -6 Q2 -15 2 -6 V3 "
                "Q2 14 13 5 M7 4 L13 5 L12 11")),
    ("SAGITTARIVS", "M-11 11 L11 -11 H0 M11 -11 V0 M-11 -3 L3 11"),
    ("CAPRICORNVS", "M-14 -9 Q-10 -13 -9 -5 L-8 4 Q-1 -23 0 -5 C1 16 12 11 12 3 C12 -4 4 -3 1 4 Q-1 10 -6 12"),
    ("AQVARIVS", "M-13 -2 L-8 -7 L-4 -2 L1 -7 L5 -2 L10 -7 L13 -4 M-13 7 L-8 2 L-4 7 L1 2 L5 7 L10 2 L13 5"),
    ("PISCES", "M-10 -12 Q3 0 -10 12 M10 -12 Q-3 0 10 12 M-10 0 H10"),
]


def zodiac():
    """A movable limb with a cut every degree, a pearl every five and a number every ten."""
    pen = Graphics(1100, 1100)
    pen.stroke_linecap("round")
    pen.stroke_linejoin("round")
    rings(pen, (542, GOLD, 2), (537, FOIL, 6), (526, GOLD, 1.6), (465, GOLD, 2),
          (461, LEAF, 1), (438, GOLD, 1.6), (433, FOIL, 5), (428, GOLD, 1))
    paint(pen, GOLD)
    around(pen, Path.circle(0, 0, 1.4), 531, 360)
    around(pen, STAR, 531, 72, scale=4.5)
    for count, height, width in [(360, 6, 1), (72, 10, 1.8), (36, 22, 1.5)]:
        paint(pen, None, GOLD, width)
        around(pen, Path.line(0, 0, 0, height), 460, count, start=radians(15))
    for index, (name, glyph) in enumerate(SIGNS):
        with pen.state():
            pen.rotate(-index * tau / 12)
            field = shapes.sector(start=radians(-105), end=radians(-75), inner_radius=468/523, radius=523)
            draw(pen, field, ("#6c2330", "#143f49", "#213f74", "#302955")[index % 4], BRONZE, 1.4)
            inscription(pen, name, 20 if len(name) < 10 else 18, 2, LEAF, radius=495, angle=radians(-87))
            for step in range(3):
                inscription(pen, str(10 * (step + 1)), 11, 0.7, LEAF, radius=445, angle=radians(-82 - step * 10))
            pen.rotate(radians(-10.8))
            pen.translate(0, -495)
            paint(pen, NIGHT, GOLD, 1.8)
            pen.circle(0, 0, 22)
            rings(pen, (18.8, BRONZE, 1))
            draw(pen, glyph, None, LEAF, 2.4)
    paint(pen, LEAF, INK, 1.2)
    around(pen, Path.polygon([(0, -28), (6, 0), (0, 28), (-6, 0)]), 495, 12, start=radians(15))
    return pen


def firmament(pen):
    """A twelve-pointed net whose four triangles go over and under by turns."""
    paint(pen, Gradient.radial(-40, -72, 453, [("#18434f", 0), ("#172b42", 0.44), ("#101c41", 0.7),
                                             ("#121327", 0.84), ("#15234a", 1)]))
    pen.circle(0, 0, 431)
    chance = np.random.default_rng(19)
    stars = chance.uniform(-426, 426, (1500, 2))
    stars = stars[np.hypot(*stars.T) < 426]
    paint(pen, "#d2d7bb")
    pen.instances(Path.circle(0, 0, 1), stars, scale=chance.uniform(0.3, 1.3, len(stars)))
    paint(pen, GOLD)
    pen.instances(STAR, stars[::11], scale=chance.uniform(2, 6, len(stars[::11])))
    for radius in (235, 294, 303):
        rings(pen, (radius, BRONZE, 1.4))
    paint(pen, None, "#344763", 0.8)
    around(pen, Path.circle(0, -144, 144), 0, 12)
    around(pen, Path.line(0, -75, 0, -291), 0, 48)
    triangles = [shapes.regular_polygon(3, radius=292, start=angle * pi / 6) for angle in range(4)]
    paths.weave(pen, triangles, [("#19324b", 3.3), ("#a38853", 5.4), (INK, 7.5)])
    paint(pen, GOLD, INK, 1.5)
    around(pen, shapes.star(8, radius=10), 287, 12)
    paint(pen, GOLD)
    around(pen, Path.circle(0, 0, 1.5), 298.5, 144)
    rings(pen, (ECLIPTIC, "#572a23", 5), (ECLIPTIC, GOLD, 1.8))
    paint(pen, LEAF, INK, 1)
    around(pen, Path.polygon([(0, -6), (3, 0), (0, 6), (-3, 0)]), ECLIPTIC, 36)


def lunar_radius(angle):
    """Spread the tracks apart outside the two short arcs where eclipses occur."""
    return ECLIPTIC - 41 * np.tanh(6 * np.sin(angle))


def orbit():
    """Latitude is drawn as a radial departure from the ecliptic."""
    pen = Graphics(900, 900)
    angle = np.linspace(0, tau, 720, endpoint=False)
    radius = lunar_radius(angle)
    track = Path.polygon(np.column_stack((radius * np.cos(angle), radius * np.sin(angle))))
    pen.no_fill()
    pen.stroke([(AZURE, 1.8), (INK, 4.6)])
    pen.path(track)
    for sign in (1, -1):
        with pen.state():
            pen.scale(sign, sign)
            paint(pen, WINE, GOLD, 1)
            pen.path(shapes.sector(start=-SEASON, end=SEASON, radius=424, inner_radius=410 / 424))
            paint(pen, LEAF)
            pen.polygon([(410, -8), (410, 8), (397, 0)])
            pen.polygon([(294, -9), (294, 9), (326, 0)])
            draw(pen, "M310 0 H398", None, GOLD, 1.4)
            paint(pen, WINE, LEAF, 2)
            pen.circle(ECLIPTIC, 0, 7)
        inscription(pen, "CAPVT DRACONIS" if sign > 0 else "CAVDA DRACONIS", 13, 2, LEAF, radius=417,
                    angle=0 if sign > 0 else pi)
    for angle, name in [(-pi/2, "VIA  SOLIS"), (pi/2, "VIA  LVNÆ")]:
        inscription(pen, name, 15, 2.6, GOLD, radius=338 if angle < 0 else 385, angle=angle, reverse=angle > 0)
    return pen


def month(pen):
    """Days from zero to twenty-nine, the last of them a fraction of a day."""
    for day in range(30):
        with pen.state():
            pen.translate((day - 14.5) * 21, BASELINE - CENTER[1])
            moon(pen, day / SYNODIC, 8)


def wing(pen):
    """Each web hangs between two fingers. Fine strokes fan out from their common knuckle."""
    web = Path.from_svg(
        "M31 25 Q91 -55 30 -154 Q8 -195 25 -259 Q-19 -207 -84 -248 Q-97 -185 -176 -192 "
        "Q-155 -134 -245 -104 Q-177 -95 -196 -18 Q-149 -76 -83 -41 Z")
    crimson = Gradient.radial(20, -143, 257, [("#6b1c2c", 0), (VERMILION, 0.46), ("#f68b42", 0.68),
                                             ("#aa2530", 0.89), (WINE, 1)])
    draw(pen, web, crimson, INK, 9)
    draw(pen, web, None, LEAF, 3.5)
    with pen.layer(clip=web):
        rays = np.arange(0.4, 4.9, 0.025)
        paint(pen, None, "#4e102880", 1)
        pen.lines(np.column_stack([np.full(len(rays), 22), np.full(len(rays), -145),
                                   22 + 300 * np.cos(rays), -145 + 300 * np.sin(rays)]))
        draw(pen, web, None, "#5e132797", 43)
        draw(pen, web, None, "#fdb953", 13)
        draw(pen, web, None, WINE, 9)
    for end, control in [((25, -259), (-3, -223)), ((-84, -248), (-37, -177)), ((-176, -192), (-95, -171)),
                         ((-245, -104), (-126, -156)), ((-196, -18), (-103, -115)), ((-83, -41), (-13, -91))]:
        rib = Path()
        rib.move_to(23, -148)
        rib.quadratic_curve_to(*control, *end)
        draw(pen, brush.ribbon(rib, [14, 6, 1]), GOLD, INK, 2)
        draw(pen, rib, None, LEAF, 1.5)
        for place in arrange.along(rib, 4, start="54%", end="84%"):
            with pen.state():
                pen.apply(place.transform)
                draw(pen, "M0 2 Q-3 9 -15 9 Q-8 5 -7 2", LEAF, WINE, 0.8)
    draw(pen, "M0 6 C58 -47 42 -46 12 -142 L23 -161 Q104 -52 46 20 Z", JADE, INK, 4)
    draw(pen, "M9 5 Q80 -49 21 -147 M45 -14 Q86 -57 24 -153", None, LEAF, 2.8)
    draw(pen, "M11 -137 Q22 -166 74 -190 Q41 -161 40 -133 L24 -120 Z", GOLD, INK, 3)
    draw(pen, "M20 -146 L62 -182 Q34 -153 32 -136 Z", LEAF)
    with pen.state():
        pen.translate(24, -145)
        jewel(pen, 11)


def spine(pen):
    """The animal narrows along a single stroke. Each row of scales follows the local tangent."""
    line = Path.from_svg("M224 -16 C201 96 100 99 0 0 C-126 -124 -205 -9 -182 84 "
                         "C-157 185 -34 94 -114 45 C-153 20 -217 57 -274 0")
    breadth = [48, 55, 66, 76, 94, 92, 74, 57, 48, 35, 28, 21, 14, 8, 3]
    body = brush.ribbon(line, breadth)
    skin = Gradient.linear(-40, -65, 35, 82, [("#15595c", 0), (JADE, 0.27), ("#73b897", 0.5),
                                             ("#15595c", 0.76), ("#103144", 1)], spread_method="reflect")
    draw(pen, body, skin, INK, 8)
    draw(pen, body, None, LEAF, 3)
    stations = np.array(arrange.along(line, 78))
    scale = np.interp(np.linspace(0, len(breadth) - 1, len(stations)), np.arange(len(breadth)), breadth)
    across = np.column_stack((-np.sin(stations[:, 2]), np.cos(stations[:, 2])))
    sizes = np.column_stack((np.minimum(1, scale / 25), scale / 74))
    spurs = Path.from_svg("M-12 0 Q-1 -6 13 -19 Q7 -6 7 4 L-12 3 Z")
    paint(pen, GOLD, INK, 1.8)
    pen.instances(spurs, stations[:, :2] - across * scale[:, None] * 0.46, rotate=stations[:, 2], scale=sizes)
    plate = Graphics(25, 22)
    draw(plate, "M-7 -8 Q15 -7 11 0 Q9 6 -7 8 Q0 0 -7 -8", "#20635e", "#092538", 1.2)
    draw(plate, "M-5 -7 Q11 -6 10 0 Q5 5 -4 5 Q2 0 -5 -7", JADE)
    draw(plate, "M-3 -6 Q10 -5 9 0 L4 -2 Z", "#c0dc9a")
    with pen.layer(clip=body):
        for row in range(-2, 2):
            positions = stations[:, :2] + across * scale[:, None] * (row * 0.18 - 0.018)
            if row % 2:
                positions = (positions[1:] + positions[:-1]) / 2
            pen.instances(plate, positions[::-1], rotate=stations[:len(positions), 2][::-1], scale=sizes[:len(positions)][::-1])
        paint(pen, GOLD, "#4a301f", 1.6)
        pen.instances(Path.from_svg("M-7 -12 Q9 -6 11 18 L-3 17 Q-2 -1 -7 -12"), stations[:, :2] +
                      across * scale[:, None] * 0.41, rotate=stations[:, 2], scale=sizes)
    # A narrow coil passes in front of the flank at the crossing.
    coil = Path.from_svg("M-114 45 C-153 20 -217 57 -274 0")
    band = brush.ribbon(coil, [17, 10, 3])
    draw(pen, band, JADE, INK, 4)
    draw(pen, band, None, GOLD, 1.5)
    places = np.array(arrange.along(coil, 16))
    pen.instances(plate, places[::-1, :2], rotate=places[::-1, 2], scale=np.linspace(0.2, 0.91, 16))
    tip = Path.from_svg("M-250 12 Q-273 4 -276 32 Q-281 10 -307 0 Q-282 -6 -276 -26 Q-272 -5 -250 12 Z")
    pen.stroke([(LEAF, 1.8), (INK, 5)])
    pen.fill(VERMILION)
    pen.path(tip)
    draw(pen, "M-304 0 L-270 6 L-277 -4 Z", GOLD)


def head(pen):
    """A horned profile. The tongue points straight along the line of nodes."""
    for outline in [
        "M207 -24 Q165 -37 139 -5 Q156 -32 133 -49 Q182 -63 207 -24 Z",
        "M215 -44 C182 -56 190 -95 129 -105 C173 -109 214 -83 230 -45 Z",
        "M184 -53 Q150 -49 117 -65 Q148 -67 151 -88 Q182 -66 184 -53 Z",
    ]:
        draw(pen, outline, GOLD, INK, 4)
        draw(pen, brush.hatch(Path.from_svg(outline), 4, angle=-1.1), None, BRONZE, 1.4)
        draw(pen, outline, None, LEAF, 1.8)
    draw(pen, "M227 5 C261 -10 276 6 297 -2 L322 -12 L307 0 L323 11 Q306 5 292 6 Q256 2 236 20 Z",
         VERMILION, INK, 2)
    draw(pen, "M199 -19 L243 -26 Q252 17 288 20 Q284 43 257 42 L229 32 L204 42 L176 22 Z", JADE, INK, 5)
    draw(pen, "M201 -3 L231 -24 Q251 21 288 20 Q280 33 261 31 Q235 20 201 -3", WINE, GOLD, 2.2)
    draw(pen, "M246 20 L251 7 L257 26 M260 25 L265 14 L270 29 M274 26 L286 11 L283 26", SILVER, INK, 1.4)
    draw(pen, "M194 6 Q212 -18 225 -11 L245 5 L241 -14 L265 -8 L294 -17 Q300 -46 281 -43 "
              "L267 -38 Q256 -56 239 -54 L245 -69 Q213 -57 186 -68 L190 -49 L157 -56 L183 -30 L151 -26 Z",
         "#59ac8a", INK, 5)
    draw(pen, "M156 -26 L187 -29 L163 -53 L202 -40 L191 -64 Q221 -56 242 -65 L232 -52 "
              "Q254 -55 266 -34 Q301 -54 293 -17 L266 -10 L237 -16 L242 1 Q224 -21 196 7 Z", None, LEAF, 2)
    draw(pen, "M247 -15 L251 -4 L254 -12 M258 -11 L262 -1 L267 -10 M274 -11 Q286 2 289 -16", SILVER, INK, 2)
    draw(pen, "M200 -45 Q228 -41 232 -28 Q209 -17 200 -45 M270 -25 Q285 -38 287 -27 L284 -23 Z", INK, GOLD, 2)
    paint(pen, LEAF)
    pen.circle(218, -34, 7.5)
    paint(pen, INK)
    pen.ellipse(220, -34, 2, 6)
    draw(pen, "M196 -55 Q225 -52 238 -35 Q210 -48 196 -55 M173 -26 L209 -15 L194 -4 Z", GOLD, INK, 1.6)
    draw(pen, "M198 1 C164 12 152 43 173 55 Q148 57 151 31 Q126 53 139 67 Q102 19 183 -2 Z", GOLD, INK, 2.4)
    draw(pen, "M189 0 Q127 21 134 53 M176 6 Q144 25 165 51", None, LEAF, 2)
    draw(pen, "M251 -41 Q244 -52 237 -51 L248 -37 L259 -33 M183 -35 L203 -34 L210 -25 "
              "M188 -31 L203 -30 L209 -23 M219 -19 Q228 -19 236 -25 M226 -15 L240 -24 "
              "M231 29 L253 37 M243 30 L265 39 M258 34 L271 38", None, "#144844", 1.15)
    draw(pen, "M230 -31 Q241 -33 251 -19 L240 -26 L229 -24 M226 26 Q247 37 267 35 L258 39 Z", LEAF)
    paint(pen, LEAF)
    pen.instances(Path.circle(0, 0, 1.45), [(259, -27), (265, -21), (253, -30), (280, -19), (198, -15)])


def dragon():
    pen = Graphics(660, 660)
    pen.stroke_linejoin("round")
    pen.stroke_linecap("round")
    wing(pen)
    with pen.state():
        pen.rotate(pi - 0.21)
        pen.scale(0.85, 0.93)
        wing(pen)
    spine(pen)
    head(pen)
    return pen


def saros():
    """Close the mean cycle to exactly nineteen turns. Red beads stand near either node at new."""
    pen = Graphics(620, 620)
    paint(pen, Gradient.radial(0, 0, 300, [("#0c1221", 0), ("#0f2635", 0.6), ("#122541", 0.86), (NIGHT, 1)]),
          LEAF, 1.6)
    pen.circle(0, 0, 300)
    angles = np.arange(SAROS) * (tau * NODE_TURNS / SAROS)
    directions = np.column_stack((np.cos(angles + SUN_ANGLE), np.sin(angles + SUN_ANGLE)))
    beads = 287 * directions
    # The short chords count months. The long ones span four, enclosing a second, smaller circle.
    draw(pen, Path.polygon(beads), None, "#fae29c96", 0.95)
    starts = 269 * directions
    paint(pen, None, "#6fa6ae80", 0.9)
    pen.lines(np.stack((starts, np.roll(starts, -4, axis=0)), axis=1))
    rings(pen, (294, BRONZE, 1), (272, GOLD, 1.4), (267, GOLD, 1), (129, GOLD, 2))
    paint(pen, GOLD, INK, 1)
    near = abs(np.sin(angles)) < sin(SEASON)
    pen.instances(Path.circle(0, 0, 3.1), beads, fill=[VERMILION if red else LEAF for red in near])
    for side in (0, pi):
        with pen.state():
            pen.rotate(SUN_ANGLE + side)
            draw(pen, shapes.sector(start=-SEASON, end=SEASON, inner_radius=1, radius=294), None, VERMILION, 3)
    # One flower for each turn of the head relative to the Sun.
    for index in range(NODE_TURNS):
        with pen.state():
            pen.rotate(tau * index / NODE_TURNS)
            draw(pen, "M0 -135 Q-53 -218 0 -265 Q53 -218 0 -135 Z", "#17263de8", GOLD, 1.5)
            colour = BRONZE if index == 0 else LAPIS if index % 2 else WINE
            draw(pen, "M0 -162 C-12 -178 -31 -216 0 -256 C31 -216 12 -178 0 -162 Z", colour, LEAF, 1.2)
            draw(pen, "M0 -239 V-150 M0 -171 Q-10 -193 -7 -201 M0 -171 Q10 -193 7 -201", None, GOLD, 1.5)
            paint(pen, GOLD)
            pen.path(shapes.star(6, inner_radius=0.38, radius=10, y=-228))
            with pen.state():
                pen.translate(0, -210)
                moon(pen, index / NODE_TURNS, 7)
            paint(pen, LEAF)
            pen.path(shapes.star(4, radius=5, y=-148))
    paint(pen, NIGHT, BRONZE, 1)
    pen.circle(0, 0, 125)
    angles = np.arange(NODE_TURNS) * tau * 5 / NODE_TURNS
    star = Path.polygon(120 * np.column_stack((np.sin(angles), -np.cos(angles))))
    paths.weave(pen, [star], [(VERMILION, 1.5), (LEAF, 3.6), (INK, 6.5)])
    rings(pen, (76, GOLD, 1), (61, GOLD, 1))
    inscription(pen, "CCXXIII   ·   LVNATIONES", 12, 1.3, LEAF, radius=68)
    inscription(pen, "XIX   ·   GYRI", 12, 1.4, LEAF, radius=68, angle=pi/2, reverse=True)
    return pen.finish(), beads


def trace(pen, beads, turns):
    """The moving pearl walks the chord between successive conjunctions."""
    first = int(turns // 1) % SAROS
    end = (first + 1) % SAROS
    point = beads[first] + turns % 1 * (beads[end] - beads[first])
    pen.no_fill()
    pen.stroke([(LEAF, 3), (VERMILION, 5.6), (INK, 8)])
    pen.line(*beads[first], *beads[end])
    paint(pen, VERMILION, LEAF, 1.6)
    pen.circle(*beads[first], 6.5)
    pen.circle(*beads[end], 6.5)
    paint(pen, LEAF, INK, 1.5)
    pen.circle(*point, 5)
    inscription(pen, f"SAROS   ·   {first + 1}  /  {SAROS}", 16, 2.4, GOLD, y=BASELINE - CENTER[1] - 37)


def sun():
    """Straight rays alternate with tongues of flame round a little sun in splendour."""
    pen = Graphics(144, 144)
    paint(pen, Gradient.radial(0, 0, 68, [("#f9a829bc", 0), ("#f37c2755", 0.55), ("#97251000", 1)]))
    pen.circle(0, 0, 68)
    paint(pen, VERMILION, GOLD, 1.2)
    around(pen, Path.from_svg("M-5 -17 Q-7 -25 -1 -32 Q3 -37 -1 -44 Q7 -39 4 -32 Q1 -27 5 -17 Z"), 0, 12)
    paint(pen, LEAF, BRONZE, 1)
    around(pen, Path.polygon([(-4.6, -17), (0, -51), (4.6, -17)]), 0, 12, start=pi/12)
    paint(pen, Gradient.radial(-8, -6, 33, [("#fff2a6", 0.05), ("#f5b23c", 0.75), ("#e16c24", 1)]), INK, 1)
    pen.circle(0, 0, 19)
    rings(pen, (18, LEAF, 1))
    for side in (-1, 1):
        with pen.state():
            pen.scale(side, 1)
            draw(pen, "M3 -3 Q9 -9 15 -3 Q10 3 3 -3", LEAF, INK, 1)
            draw(pen, "M2 -6 Q10 -14 16 -6 Q10 -9 2 -6", INK)
            paint(pen, INK)
            pen.circle(8, -3, 2.65)
            paint(pen, "#c54d2477")
            pen.circle(12, 4, 4)
    draw(pen, "M1 -6 Q1 0 -2 3 Q-1 6 3 4 M-7 9 Q0 12 7 9 M-4 12 Q0 15 4 12", None, INK, 1)
    return pen


def pin():
    """The two parts of the axle are kept together by a flower of eight leaves."""
    pen = Graphics(144, 144)
    paint(pen, NIGHT, INK, 6)
    pen.circle(0, 0, 55)
    rings(pen, (56, LEAF, 2), (51, GOLD, 3), (47, BRONZE, 1.2), (29, GOLD, 2))
    paint(pen, GOLD, INK, 1.2)
    around(pen, Path.from_svg("M0 -31 Q-16 -39 0 -53 Q16 -39 0 -31 Z"), 0, 8)
    paint(pen, JADE, INK, 1)
    around(pen, Path.polygon([(0, -34), (-4, -41), (0, -47), (4, -41)]), 0, 8)
    paint(pen, LEAF)
    around(pen, Path.circle(0, 0, 3), 39, 8, start=pi/8)
    jewel(pen, 24)
    return pen


def tooth():
    """Light and dark flecks in the same places on every frame of the parchment."""
    chance = np.random.default_rng(1540)
    dust = chance.standard_normal((HEIGHT, WIDTH))
    for size, amount in [(3, 0.45), (10, 0.24), (40, 0.13)]:
        field = chance.standard_normal((HEIGHT // size, WIDTH // size))
        dust += amount * field.repeat(size, axis=0).repeat(size, axis=1)
    return io.image(np.clip(dust * 0.145 + 0.5, 0, 1), colors=["#08051452", "#17142200", "#ffdf921b"])


def lunation(elapsed):
    """Slow the clock near conjunction. All three wheels still share one date."""
    angle = tau * elapsed
    return elapsed - 0.94 * sin(angle) * max(0, cos(angle))**3 / tau


def on_clock(turns):
    """Find the moment to resume from after the reader has turned the Moon by hand."""
    low, high = turns - 0.2, turns + 0.2
    for _ in range(42):
        middle = (low + high) / 2
        if lunation(middle) < turns:
            low = middle
        else:
            high = middle
    return (low + high) / 2


@sketch(size=(WIDTH, HEIGHT), duration=MONTH_SECONDS, capture_at=1.5, fps=30, time_step=1/120)
class RotaDraconis:
    context: Context

    def setup(self):
        leaf = vellum()
        marginalia(leaf)
        leaf.translate(*CENTER)
        mount(leaf)
        firmament(leaf)
        month(leaf)
        self.leaf, self.limb = leaf.finish(), zodiac().finish()
        self.orbit = orbit().finish()
        self.dragon, self.sun, self.pin = dragon().finish(), sun().finish(), pin().finish()
        self.reverse, self.beads = saros()
        self.show_saros = False
        self.grain = tooth()
        self.turns = START
        self.origin = on_clock(START)
        self.playing = True
        self.dragging = False

    def update(self):
        pointer, keys = self.context.pointer, self.context.keys
        x, y = pointer.x - CENTER[0], pointer.y - CENTER[1]
        radius = hypot(x, y)
        if keys.just_pressed("s") or keys.just_pressed("S"):
            self.show_saros = not self.show_saros
        if pointer.just_pressed:
            for index, (left, top, *_) in enumerate(QUARTERS):
                if left - 42 < pointer.x < 469 and abs(pointer.y - top) <= 44:
                    self.turns = index / 4 + round(self.turns - index / 4)
                    self.playing = False
            if abs(pointer.y - BASELINE) < 14 and abs(x) < 315:
                day = int((x + 315) // 21)
                self.turns = self.turns // 1 + day / SYNODIC
                self.playing = False
            self.dragging = 56 < radius <= 546
            if self.show_saros and 268 < radius < 302:
                self.turns = int(np.argmin(np.hypot(self.beads[:, 0] - x, self.beads[:, 1] - y)))
                self.playing = self.dragging = False
        if self.dragging and radius > 56:
            target = (SUN_ANGLE - atan2(y, x)) / tau
            self.turns = target + round(self.turns - target)
            self.playing = False
        if not pointer.pressed:
            self.dragging = False
        now = self.context.clock.time / MONTH_SECONDS
        if keys.just_pressed(" ") or (pointer.just_pressed and radius <= 56):
            self.playing = not self.playing
            self.origin = on_clock(self.turns) - now
        if keys.just_pressed("e") or keys.just_pressed("E"):
            self.turns, self.playing = 0, False
        if keys.just_pressed("l") or keys.just_pressed("L"):
            # The full moon nearest two turns of the nodes relative to the Sun.
            self.turns = round(2 / (SYNODIC / DRACONIC - 1) - 0.5) + 0.5
            self.playing = False
        for key, step in [("ArrowLeft", -1/SYNODIC), ("ArrowRight", 1/SYNODIC), ("[", -1), ("]", 1)]:
            if keys.just_pressed(key):
                self.turns += step
                self.playing = False
        if self.playing:
            self.turns = lunation(now + self.origin)
        # A turn within rounding error of new must start the next month on both faces.
        self.turns = round(self.turns, 12)

    def draw(self):
        pen = self.context.canvas
        pen.draw(self.leaf)
        pen.translate(*CENTER)
        days = self.turns * SYNODIC
        phase = self.turns % 1
        node = SUN_ANGLE + tau * (days / DRACONIC - self.turns)
        angle = SUN_ANGLE - tau * phase
        radius = lunar_radius(angle - node)
        x, y = radius * cos(angle), radius * sin(angle)
        sun_x, sun_y = ECLIPTIC * cos(SUN_ANGLE), ECLIPTIC * sin(SUN_ANGLE)
        shadow = max(0, 1 - hypot(x - sun_x, y - sun_y) / 39)
        with pen.state():
            pen.rotate(tau * days / YEAR)
            pen.draw(self.limb)
        for bearing, length, colour in [(SUN_ANGLE, ECLIPTIC, GOLD), (angle, radius, SILVER)]:
            with pen.state():
                pen.rotate(bearing)
                pen.no_fill()
                pen.stroke([(colour, 1.5), (INK, 3)])
                pen.line(0, 0, length, 0)
                paint(pen, colour, INK, 1.2)
                pen.polygon([(441, 0), (423, 6), (423, -6)])
        with pen.state():
            pen.rotate(node)
            pen.draw(self.orbit)
            if not self.show_saros:
                pen.draw(self.dragon)
        if self.show_saros:
            pen.draw(self.reverse)
            trace(pen, self.beads, self.turns)
        else:
            inscription(pen, "ÆTAS  LVNÆ", 16, 3.6, GOLD, y=BASELINE - CENTER[1] - 37)
        pen.draw(self.pin)
        with pen.state():
            pen.translate(-sun_x, -sun_y)
            pen.rotate(SUN_ANGLE)
            rings(pen, (24, "#db8a6299", 1.4), (26, "#db8a624d", 1))
            paint(pen, "#6a263d73", GOLD, 1.2)
            pen.path(shapes.star(8, inner_radius=0.42, radius=16))
            paint(pen, GOLD)
            pen.circle(0, 0, 3)
        if shadow:
            paint(pen, (0.02, 0.01, 0.09, 0.36 * shadow))
            pen.circle(0, 0, 426)
            with pen.state():
                pen.translate(sun_x, sun_y)
                paint(pen, Gradient.radial(0, 0, 138 * shadow, [("#fff4c9", 0), ("#ffac3dad", 0.23), ("#b3241000", 1)]))
                pen.circle(0, 0, 138 * shadow)
                paint(pen, (1, 0.89, 0.57, shadow))
                around(pen, Path.polygon([(-1.7, -20), (0, -115), (1.7, -20)]), 0, 48)
        pen.draw(self.sun, sun_x, sun_y)
        with pen.state():
            pen.translate(x, y)
            moon(pen, phase, 20)
            # The Earth's shadow falls on the face of the Moon opposite the Sun.
            if hypot(x + sun_x, y + sun_y) < 45:
                with pen.layer(clip=Path.circle(0, 0, 19.6)):
                    pen.translate(-sun_x - x, -sun_y - y)
                    paint(pen, Gradient.radial(0, 0, 25, [(WINE, 0), ("#ae3116", 0.55), ("#ee5c21c9", 0.81),
                                                         ("#af5b4300", 1)]))
                    pen.circle(0, 0, 25)
        day = round(phase * SYNODIC, 8)
        point = (int(day) - 14.5) * 21
        paint(pen, LEAF)
        marker = BASELINE - CENTER[1] + 15
        pen.polygon([(point, marker), (point - 5, marker + 7), (point + 5, marker + 7)])
        inscription(pen, f"{day:05.2f}   DIES", 21, 2.6, LEAF, y=BASELINE - CENTER[1] + 43)
        pen.reset_transform()
        pen.image(self.grain)
