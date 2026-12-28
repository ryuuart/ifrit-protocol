"""The woman at the window: her parts as outlines, and the one rule that lights them all.

Every part is a dark shape with an edge of light on the side toward the lamp. The edge is that part less itself moved away from
the lamp and softened, so it is a holdout that draws the light. Nobody says where on a cheek or a fold the light falls.
"""

from functools import cache
from random import Random

from sigil import Gradient, Graphics, Image, Path
from sigil.compositor import layer, solid, stack
from sigil.masks import mask

from .look import still

SIZE = 340, 800                                 # what she is drawn on. Her nose is 6 from the left, and she goes on under any frame.
LAMP = "#ffb066"                                # the light of the lamp on skin

FACE = Path.from_svg(
    "M 76 28 C 52 40 38 58 35 80 C 33 89 35 95 34 101 C 32 111 23 123 14 135 C 10 141 12 146 18 147 C 24 147 28 149 27 153 "
    "C 26 157 21 159 20 162 C 20 165 24 166 28 167 C 24 168 22 171 24 175 C 26 178 31 179 31 183 C 29 189 27 195 30 201 "
    "C 35 210 47 211 58 208 C 73 204 86 199 96 193 C 101 211 99 235 84 259 L 172 275 C 162 249 158 223 160 189 C 186 153 180 53 132 25 Z")
HAIR = Path.from_svg(
    "M 46 59 C 54 28 90 6 126 14 C 168 21 191 56 189 100 C 188 120 184 136 176 150 C 192 146 208 156 211 173 C 214 196 198 212 180 208 "
    "C 166 205 158 197 156 188 C 144 188 132 180 126 166 C 122 156 123 146 116 140 C 100 138 90 124 84 110 C 76 92 61 79 46 59 Z")
EAR = Path.from_svg("M 106 131 C 112 125 124 129 126 139 C 128 151 120 163 113 165 C 107 165 105 157 106 151 C 103 145 102 137 106 131 Z")
# Locks that got away from the pins, each as where it starts, two places it bends toward, and where it ends.
STRANDS = [((88, 116), (82, 138), (92, 158), (84, 182)), ((92, 118), (90, 140), (100, 156), (97, 172)), ((160, 192), (167, 206), (161, 222), (168, 236)),
           ((150, 188), (153, 204), (147, 216), (151, 228)), ((186, 152), (198, 142), (209, 148), (214, 160)), ((204, 200), (212, 207), (211, 218), (216, 226))]
GOWN = Path.from_svg(
    "M 76 258 C 68 274 50 286 38 308 C 24 334 8 360 8 392 C 8 420 24 444 28 480 C 32 550 14 680 4 940 L 316 940 C 316 700 316 560 306 470 "
    "C 300 410 292 366 268 338 C 246 314 194 296 170 264 Z")
COLLAR = Path.from_svg("M 82 238 C 80 250 72 260 66 272 C 86 292 106 300 126 304 C 148 300 170 292 186 278 C 174 264 166 252 162 236 C 140 258 106 258 82 238 Z")
# Her sleeve is full to a band above the elbow, and close from there: the arm bends and goes forward, out of the frame.
PUFF = Path.from_svg(
    "M 178 302 C 138 304 110 340 104 378 C 98 410 106 430 126 440 C 156 450 196 450 226 440 C 250 430 260 402 254 370 C 246 334 218 302 178 302 Z")
BAND = Path.from_svg("M 122 436 C 156 448 198 448 230 436 L 231 452 C 198 464 156 464 121 452 Z")
ARM = Path.from_svg(
    "M 124 446 C 121 470 116 486 106 502 C 88 522 62 542 38 568 C 26 584 34 606 58 608 C 112 606 164 598 200 574 C 230 550 238 502 229 446 Z")
# Where the cloth is pulled, each fold as a sliver from one end of its ridge to the other: down from the shoulder to the band, and across at the elbow.
GATHERS = ["M 152 312 C 126 342 114 392 126 438 C 130 392 138 350 152 312 Z", "M 170 306 C 152 344 146 396 153 443 C 159 396 164 348 170 306 Z",
           "M 190 306 C 184 348 181 400 184 445 C 191 398 195 350 190 306 Z", "M 210 314 C 214 354 213 400 212 442 C 221 400 222 354 210 314 Z"]
BENDS = ["M 118 470 C 146 482 188 480 228 464 C 190 492 148 494 118 470 Z", "M 108 500 C 140 512 184 506 226 484 C 188 522 142 528 108 500 Z",
         "M 84 526 C 122 548 172 544 216 518 C 178 560 124 564 84 526 Z"]


def part(fill, *outlines: Path, dx: float = 0, dy: float = 0) -> Graphics:
    pen = Graphics(*SIZE)
    pen.no_stroke()
    pen.fill(fill)
    pen.translate(dx, dy)
    for outline in outlines:
        pen.path(outline)
    return pen


def edge(outline: Path, away: float, soft: float) -> Image:
    """The side of an outline that is toward the lamp: the outline less itself, moved ``away`` from the lamp and blurred."""
    moved = stack(part("white", outline, dx=away, dy=-0.22 * away)).blurred(soft)
    return still(mask(part("white", outline), moved, invert=True), *SIZE, fine=2)


def lit(outline: Path, dark: str, *edges: tuple[str, float, float, float], held: Graphics | None = None):
    """A part of her: its dark, what is drawn on it, and edges of light, each a colour, how far it reaches, how soft it is and how strong."""
    body = part(dark, outline)
    if held is not None:
        body = stack(body, mask(held, part("white", outline)))
    return stack(body, *(layer(mask(solid(color), edge(outline, away, soft), size=SIZE), opacity=strength) for color, away, soft, strength in edges))


def features() -> Graphics:
    """What is dark in a face that the light meets from the front: the eye, the brow, the wing of the nose, the lips and the jaw."""
    pen = Graphics(*SIZE)
    pen.translate(3, 13)
    pen.no_fill()
    pen.stroke_linecap("round")
    with pen.layer(blur=1.1):
        pen.stroke("#3a1c12")
        pen.stroke_width(3)
        pen.path(Path.from_svg("M 38 80 C 46 74 58 74 68 81"))
        pen.stroke_width(2.4)
        pen.path(Path.from_svg("M 39 97 C 45 95 52 96 59 100"))
        pen.stroke_width(1.4)
        pen.path(Path.from_svg("M 40 97 C 36 97 34 99 32 102"))
        pen.path(Path.from_svg("M 25 129 C 28 126 29 122 27 118"))
        pen.no_stroke()
        pen.fill("#24100b")
        pen.ellipse(43, 99.5, 3, 3.4)
        pen.fill("#8c3a2c")
        pen.path(Path.from_svg("M 17 149 C 24 147 31 151 36 156 C 30 163 25 164 21 161 C 24 157 24 154 17 149 Z"))
    with pen.layer(blur=5, opacity=0.6):
        pen.no_stroke()
        pen.fill("#3a1a10")
        pen.ellipse(48, 90, 14, 6)
        pen.path(Path.from_svg("M 30 196 C 60 204 90 190 112 158 L 104 186 C 96 206 70 214 40 210 Z"))
    return pen


def combed() -> Graphics:
    """The hair drawn back from the brow to the pins, as single hairs that the light finds."""
    pen = Graphics(*SIZE)
    pen.no_fill()
    pen.translate(2, 12)
    for index in range(120):
        share = index / 119
        pen.stroke(("#7d5232", "#20120d", "#4a2d1e", "#160c0a")[index % 4])
        pen.stroke_width(0.6 + 0.5 * chance(index))
        near = 1 - share
        # From the hairline, over the crown for the outer ones, to where the pins hold them.
        pen.bezier(42 + 44 * near, 46 + 62 * near, 52 + 60 * near, -26 + 116 * near, 206 - 78 * near, -20 + 132 * near, 172 - 26 * near, 146 + 22 * near)
        if index % 2 == 0:
            pen.bezier(166 + 12 * share, 146, 206 - 24 * near, 140 + 24 * near, 212 - 24 * near, 200 - 14 * near, 160 + 8 * near, 184 - 20 * near)
    return pen


def chance(place: int) -> float:
    return Random(place).random()


def cloth(ridges: list[str]) -> Graphics:
    pen = Graphics(*SIZE)
    pen.no_fill()
    pen.stroke_linecap("round")
    pen.no_stroke()
    for ridge in ridges:
        fold = Path.from_svg(ridge)
        with pen.layer(blur=5):
            pen.fill("#04050a")
            pen.path(fold.transformed((1.1, 0, 0, 1.04, -8, -12)))
            pen.path(fold.transformed((1, 0, 0, 1, 9, 5)))
        with pen.layer(blur=2, opacity=0.6):
            pen.fill(Gradient.linear(90, 0, 260, 0, [("#c98650", 0), ("#3a2a2a", 1)]))
            pen.path(fold)
    return pen


def strands() -> Graphics:
    pen = Graphics(*SIZE)
    pen.no_fill()
    pen.stroke_linecap("round")
    for index, (start, first, second, end) in enumerate(STRANDS):
        pen.stroke("#a36a40" if start[0] < 130 else "#4a2d1e")
        pen.stroke_width(1.1 if index < 4 else 0.8)
        pen.bezier(*start, *first, *second, *end)
    return pen


@cache
def woman() -> Image:
    """All of her, on nothing. What is not her is clear, so her matte is her own coverage."""
    ear = lit(EAR, "#4a2818", (LAMP, 6, 3, 0.8))
    return still(stack(
        lit(GOWN, "#0b0d17", ("#b3703f", 30, 15, 0.95), ("#ffc489", 7, 4, 0.55)),
        lit(FACE, "#2a150f", (LAMP, 46, 17, 0.95), ("#ffd9a8", 12, 6, 0.7), held=None),
        mask(features(), part("white", FACE)),
        lit(COLLAR, "#2b2a35", ("#d9a172", 34, 15, 0.9), ("#ffe0b8", 6, 3, 0.7)),
        lit(ARM, "#0c0f1b", ("#a8683c", 14, 8, 0.75), held=cloth(BENDS)),
        lit(PUFF, "#10131f", ("#a8683c", 24, 13, 0.8), ("#ffc489", 5, 3, 0.35), held=cloth(GATHERS)),
        lit(BAND, "#171a29", ("#d9a172", 26, 12, 0.7)),
        ear,
        lit(HAIR, "#120b0a", ("#8a4f28", 26, 13, 0.6), ("#ffb870", 5, 2.5, 0.6), held=combed()),
        strands(),
    ), *SIZE, fine=2)
