"""A design studio's store page of 2003: a masthead, an emblem on a maroon plate and a list of products that scrolls.

The page is 790 by 580 pixels shown twice as large, laid out as it was in
frames: the masthead over the page's width, a plate at the left, and at the
right seven products under a scrollbar of the page's own colours. Its type
is Verdana at 10 pixels. Two things move: a pointer nobody sees lights the
four buttons in turn, and the list glides to its foot and back.

Everything else on such a page was a bitmap of the studio's own: its
wordmark and emblem, the plate, the photographs of the products. None of
those is here. What stands in for each is a drawing made by hand to the same
size and in the same colours, painted once into an image with one pixel a
unit so that it shows its pixels as soft as an enlarged picture does. The
poster, the bar under the last product and the line of copyright at the foot
of the list are free inventions.

EDIT THESE FIRST
  PRODUCTS: a name, a line of copy and the picture beside it, for each row of the list.
  SCROLL: when the list sets out and arrives, as pairs of a second and a share of the way down.
  HOVER_CYCLE, HOVER_FIRST, HOVER_STEP, HOVER_DWELL: the pointer's round of the four buttons, in seconds.
  MAROON, TEAL, ROSE: the colours of the page.
"""

from functools import cache
from random import Random

from sigil import Gradient, Graphics, Path, motion, render_cpu, shapes, sketch
from sigil.color import with_alpha
from sigil.elements import Shadow, box, canvas, image, row, rule, text
from sigil.signals import computed, signal
from sigil.text import layout

MAROON, DEEP, TEAL, ROSE = "#7c252c", "#5e1c20", "#589ba1", "#f0e7e8"
PALE, GREY, LIGHT, DUSTY = "#d1b7ba", "#cccccc", "#eaeaea", "#b58f91"
FACE, TRACK, ARROW = "#bbc0c9", "#e4e6ea", "#666666"

WIDTH, HEIGHT = 790, 580
TOP, BOTTOM, LEFT, BAR = 103, 15, 262, 16  # the masthead, the foot, the plate's column and the scrollbar
VIEW = HEIGHT - TOP - BOTTOM
LIST = 1 + 16 + 6 + 7 * (15 + 2 + 52 + 6) + 6 + 11  # the heading, seven products, the breaker and the last line
RUN = VIEW - 2 * BAR  # what the thumb runs in, between the two arrows
THUMB = RUN * VIEW / LIST

SCROLL_CYCLE, SCROLL = 14, [(3, 0), (8, 1), (9, 1), (13, 0)]
HOVER_CYCLE, HOVER_FIRST, HOVER_STEP, HOVER_DWELL = 8, 2, 1.2, 1

WIDE = dict(font_family="SF Pro, Helvetica Neue, Arial", font_stretch=1.5, font_weight=900,
            letter_spacing="-0.07em", word_spacing="0.15em")
BOLD = WIDE | dict(letter_spacing="-0.02em")
THIN = WIDE | dict(font_weight=300)
NARROW = dict(font_family="DIN Condensed, Helvetica Neue, Arial Narrow", font_weight=700)

STYLESHEET = [
    rule(":root", font_family="Verdana, Arial", font_size=10, color=MAROON, background="white"),
    rule(".page", width=WIDTH, height=HEIGHT, scale=2, transform_origin="left top"),
    rule(".frame", position="relative", overflow="hidden", flex_shrink=0),
    rule(".placed", position="absolute"),
    rule(".name", flex_grow=1, padding=(0, 4), justify_content="center", background=MAROON, color="white"),
    rule(".copy", width=416, height=52, justify_content="space-between", background=ROSE),
    rule(".arrow", width=BAR, height=BAR, flex_shrink=0, background=FACE, color=ARROW,
         box_shadow=[Shadow(-1, -1, color="black", inset=True), Shadow(1, 1, color="white", inset=True)]),
    rule(".thumb", height=THUMB, background=FACE, border_width=(1, 0, 0, 1), border_color="white"),
]


# How a bitmap is made.


def bitmap(width, height):
    """Turns a drawing into an element that shows it as an image of one pixel a unit, drawn once for each argument."""
    def element_of(draw):
        @cache
        def element(*arguments):
            pen = Graphics(width, height)
            pen.no_stroke()
            draw(pen, *arguments)
            return image(render_cpu(pen.finish(), width, height), width=width, height=height, flex_shrink=0)
        return element
    return element_of


def rectangle(pen, color, *place):
    pen.fill(color)
    pen.rect(*place)


def polygon(pen, color, *corners):
    pen.fill(color)
    pen.polygon(corners)


def lettering(pen, words, x, baseline, width, size, color, style=WIDE, **more):
    """Words drawn out or drawn in to a width, as they are in a picture."""
    line = layout(words, font_size=size, **style, **more)
    pen.fill(color)
    with pen.state():
        pen.translate(x, baseline)
        pen.scale(width / line.width, 1)
        pen.text(line, 0, 0)


def emblem(pen, x, y, radius, ink, ground=None):
    """The studio's mark: a figure 2 of four bars joined in pairs, in two rings, the inner one parted at the middle."""
    with pen.state():
        pen.translate(x, y)
        pen.scale(radius)
        if ground:
            pen.fill(ground)
            pen.circle(0, 0, 0.95)
        pen.no_fill()
        pen.stroke(ink)
        pen.stroke_width(0.16)
        pen.circle(0, 0, 0.92)
        for start, stop in (("186deg", "354deg"), ("6deg", "174deg")):
            pen.path(shapes.sector(start=start, end=stop, inner_radius=1, radius=0.69))
        pen.stroke_width(0.1)
        pen.polygon([(-0.46, -0.27), (0.42, -0.27), (0.42, -0.05), (-0.46, -0.05)], closed=False)
        pen.polygon([(0.46, 0.1), (-0.42, 0.1), (-0.42, 0.32), (0.46, 0.32)], closed=False)
        pen.stroke(with_alpha(ink, 0.8))
        pen.stroke_width(0.045)
        pen.line(-0.46, -0.16, 0.34, -0.16)
        pen.line(-0.34, 0.21, 0.46, 0.21)


# The wordmark's letters, each a line in a square drawn with a pen a fifth of it wide.
LETTERS = {
    "2": "M 0 .1 H .75 Q .9 .1 .9 .3 Q .9 .46 .75 .46 H .28 Q .1 .46 .1 .66 V .9 H 1",
    "A": "M .04 1 L .45 .1 H .62 L .96 1 M .3 .7 H .85",
    "D": "M .1 .1 H .6 Q .9 .1 .9 .5 Q .9 .9 .6 .9 H .1 Z",
    "V": "M .04 0 L .42 .9 H .55 L .96 0",
    "N": "M .1 1 V .1 H .2 L .85 .9 H .9 V 0",
    "C": "M 1 .1 H .4 Q .1 .1 .1 .5 Q .1 .9 .4 .9 H 1",
    "E": "M 1 .1 H .4 Q .1 .1 .1 .5 Q .1 .9 .4 .9 H 1 M .1 .5 H .95",
    "S": "M 1 .1 H .25 Q .1 .1 .1 .28 Q .1 .48 .25 .48 H .75 Q .9 .48 .9 .7 Q .9 .9 .75 .9 H 0",
    "T": "M 0 .1 H 1 M .5 .1 V 1",
    "U": "M .1 0 V .5 Q .1 .9 .4 .9 H .6 Q .9 .9 .9 .5 V 0",
    "I": "M .5 0 V 1",
    "O": "M .4 .1 H .6 Q .9 .1 .9 .5 Q .9 .9 .6 .9 H .4 Q .1 .9 .1 .5 Q .1 .1 .4 .1 Z",
}
# Where each letter begins and how wide it is: neighbours touch, and some run into each other.
WORDMARK = [("2", 62.6, 11.2), ("A", 74, 12.6), ("D", 85.2, 10.8), ("V", 95.2, 11.4), ("A", 104.2, 12.4),
            ("N", 116, 11), ("C", 128, 10.4), ("E", 138, 10.8), ("D", 149.2, 10.8), ("S", 163.6, 11), ("T", 174.4, 9),
            ("U", 183.4, 11.6), ("D", 195, 11), ("I", 202.6, 9.6), ("O", 209.8, 11.6), ("S", 220.8, 11)]


def wordmark(pen, top, height, color):
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(0.2)
    for letter, left, width in WORDMARK:
        with pen.state():
            pen.translate(left, top)
            pen.scale(width, height)
            pen.path(Path.from_svg(LETTERS[letter]))
    pen.no_stroke()


# The masthead.


@bitmap(790, 19)
def top_bar(pen):
    rectangle(pen, TEAL, 0, 0, 790, 14)
    rectangle(pen, GREY, 0, 14, 790, 5)


@bitmap(262, 78)
def masthead(pen):
    rectangle(pen, LIGHT, 0, 4, 1, 59)
    polygon(pen, LIGHT, (6, 4), (245, 4), (262, 21), (262, 64), (6, 64))
    rectangle(pen, TEAL, 6, 67, 256, 8)
    rectangle(pen, GREY, 6, 75, 256, 3)
    emblem(pen, 39.4, 33.3, 16.5, "#5e1a20", ground="white")
    wordmark(pen, 27, 6.8, MAROON)
    for x in (62.9, 63.3):  # set twice, a little apart, for a weight the face has not got
        lettering(pen, "PROGRESSIVE DESIGN TECHNOLOGY", x, 42, 170.4, 7.4, MAROON, NARROW, letter_spacing=3)


@bitmap(511, 63)
def title(pen):
    rectangle(pen, MAROON, 4, 4, 507, 6)
    rectangle(pen, GREY, 4, 10, 507, 3)
    lettering(pen, "2A.EQUIPMENT", 4.7, 20.6, 66.6, 6.3, MAROON, BOLD)
    for x in (74.2, 77.8):
        polygon(pen, MAROON, (x, 20.8), (x + 1.2, 20.8), (x + 3, 16), (x + 1.8, 16))
    lettering(pen, "PURCHASE.INTERFACE", 83.4, 20.6, 98.4, 6.3, MAROON, BOLD)
    rectangle(pen, DUSTY, 4, 24, 507, 3)
    rectangle(pen, "#dddddd", 4, 27, 507, 2)
    rectangle(pen, LIGHT, 4, 29, 507, 30)
    rectangle(pen, "#f4f4f4", 4, 59, 507, 4)
    rectangle(pen, GREY, 14, 39, 487, 20)
    rectangle(pen, "#8b3f45", 14, 61, 487, 1)
    for corner, side in ((9, 9), (499, 505)):
        rectangle(pen, DUSTY, corner, 34, 7, 1)
        rectangle(pen, DUSTY, side, 34, 1, 7)
    lettering(pen, "2A.", 370, 54.4, 22.5, 13.8, MAROON, THIN)
    lettering(pen, "EQUIPMENT", 392.5, 54.4, 100, 13.8, MAROON)


BUTTONS = [("SHOPPING INFO", 92, 10, 71), ("CHECK OUT", 92, 19, 53), ("VIEW CART", 92, 22, 48),
           ("QUESTIONS?", 105, 20, 57)]


def button(words, width, x, length):
    """A button's words on their ground, the last button's cut to a slant."""
    @bitmap(width, 11)
    def face(pen):
        last = width > 92
        polygon(pen, PALE, (0, 0), (width - 3 if last else 91, 0), (width - 14 if last else 91, 11), (0, 11))
        lettering(pen, words, x, 7.8, length, 6.3, DEEP)
    return face()


# The plate.

INK, SHADE = "#5c0f17", "#2a1a1d"

# Lines of type too small to be read, each with how wide it is set.
ROSTER = [("ADVANCED STUDIOS", 36), ("FLASH 5", 14.5), ("INTERFACE", 18), ("QUALITY EQUIPMENT", 36),
          ("MEDIA MAKER", 20), ("TOTAL CONTROL", 26)]


def roster(pen, x, y, color, bullet):
    """Six lines of type and the bullets before them."""
    for index, (words, width) in enumerate(ROSTER):
        rectangle(pen, bullet, x - 3.6, y - 1.9 + 3.8 * index, 1.5, 1.6)
        lettering(pen, words, x, y + 3.8 * index, width, 2.7, color, dict(font_weight=600))


def veil(alpha, color="#d8ecec"):
    """A thin wash of a colour, pale unless told otherwise."""
    return with_alpha(color, alpha)


@bitmap(262, 266)
def plate(pen):
    with pen.layer(clip=Path.polygon([(5, 1), (261, 1), (261, 243), (245, 260), (5, 260)])):
        rectangle(pen, Gradient.linear(60, 0, 190, 0, [("#661d23", 0), ("#641a21", 1)]), 0, 0, 262, 105)
        below = Gradient.linear(0, 78, 0, 260, [("#5e1a20", 0), ("#803d46", 0.3), ("#742e36", 0.55), ("#6a2028", 0.75),
                                                ("#66191f", 1)])
        rectangle(pen, below, 0, 78, 262, 188)
        halo = Gradient.radial(130, 125, 124, [("#a58388", 0), ("#946a70b0", 0.66), ("#7c454c60", 0.8),
                                               ("#7c404500", 1)])
        rectangle(pen, halo, 0, 0, 262, 266)
        backdrop(pen)
        mark(pen)
        meter(pen)
        scan_lines(pen)
        pen.stroke("#d8bcc066")
        pen.stroke_width(0.5)
        pen.line(36, 33, 85, 82)
        pen.no_stroke()
        for x, y, radius, alpha in ((162.7, 148.4, 13.4, 0.8), (141, 155, 9.4, 0.4), (178.3, 136, 6.8, 0.4)):
            with pen.layer(opacity=alpha):
                emblem(pen, x, y, radius, "#6a3a40")
        roster(pen, 10.2, 13.2, "#d0aeb3b8", "#d0aeb340")
        roster(pen, 214.8, 131.5, "#6e0c17d0", "#6e0c1760")
        roster(pen, 213.8, 156.3, "#d0aeb3a0", "#d0aeb360")
        roster(pen, 20.4, 228.4, "#5c0f1790", "#d0aeb3a0")


def backdrop(pen):
    """Slabs cut at 45 degrees and a ruling that fades in toward the upper right."""
    polygon(pen, veil(0.24), (5, 0), (82, 0), (27, 55), (27, 81), (5, 102))
    dark = Gradient.linear(172, 66, 205, 25, [("#5a0c1500", 0.12), ("#5a0c15d8", 0.6), ("#5a0c15", 1)])
    polygon(pen, dark, (132, 0), (262, 0), (262, 42), (240, 61), (197, 61), (155, 36), (175, 14.5), (118, 14.5))
    polygon(pen, veil(0.12), (197, 61), (235, 61), (262, 36), (262, 70), (216, 104))
    polygon(pen, veil(0.26), (261, 46), (261, 67), (222, 104.5), (216, 89.5))
    polygon(pen, veil(0.28), (261, 75), (261, 114), (257, 118), (224, 118), (222, 113))
    polygon(pen, veil(0.24), (39.5, 129), (42.5, 147.5), (5, 185.5), (5, 162.5))
    polygon(pen, veil(0.1), (42.5, 147.5), (46, 158), (5, 199), (5, 185.5))
    polygon(pen, veil(0.1), (150.5, 212), (261, 160), (261, 266), (114, 266), (150.5, 228))
    polygon(pen, veil(0.27), (189, 254), (261, 183), (261, 186), (235, 212), (261, 212), (261, 243.5), (250, 254))
    # Fine lines two units apart, and one in five of them three times as bright.
    for step in range(46):
        bright = 0.75 if step % 5 == 0 else 0.22
        down = Gradient.linear(0, 0, 0, 62, [("#c47a82", 0), ("#c47a8200", 1)])
        along = Gradient.linear(170, 0, 262, 0, [("#c47a8200", 0), ("#c47a82", 1)])
        with pen.layer(opacity=bright * step / 46):
            rectangle(pen, down, 170 + 2 * step, 0, 1, 62)
        with pen.layer(opacity=bright * max(0, 1 - step / 34)):
            rectangle(pen, along, 170, 2 * step, 92, 1)


def meter(pen):
    """Three cells at the foot, each brighter than the last, and a rule under them."""
    for x, alpha in ((16, 0.06), (49, 0.16), (82.5, 0.28)):
        rectangle(pen, veil(alpha), x, 200.4, 32, 2)
        rectangle(pen, veil(alpha), x, 205, 32, 13)
    rectangle(pen, veil(0.5, INK), 16, 221, 62, 1)


def ring(pen, outer, inner, paint, start=0.0, stop="360deg"):
    pen.fill(paint)
    pen.path(shapes.sector(start=start, end=stop, inner_radius=inner / outer, radius=outer, x=130, y=125))


def mark(pen):
    """The emblem as a bevelled body: a bright arch over the figure, and a lower arc told by its lit and dark edges."""
    ring(pen, 91, 83, "#6e2a3240")
    ring(pen, 83, 0, "#a184888c")
    ring(pen, 83, 71, "#a88c9048")
    ring(pen, 71, 68, "#6e434a30")
    with pen.layer(blur=0.7):
        ring(pen, 63.7, 62, "#4a252ab0", "205deg", "352deg")
        ring(pen, 45, 43.4, "#4a252a", "222deg", "322deg")
        ring(pen, 47.4, 46, "#4a252a80", "325deg", "355deg")
    bright = Gradient.linear(80, 70, 172, 122, [("#b3a1a3", 0), ("#c6bbba", 0.3), ("#d6d0cd", 0.6), ("#b39c9e", 1)])
    ring(pen, 62.5, 50, bright, "187deg", "353deg")
    with pen.layer(blur=0.8):  # the arch is rounded: a light runs along its crown and a shade along its inner edge
        ring(pen, 60.5, 57.5, "#e8e4e150", "225deg", "340deg")
        ring(pen, 51.5, 50, "#8c747870", "190deg", "350deg")
    polygon(pen, "#1f1416", (69, 117), (81, 117), (84, 120.8), (65, 120.8))
    polygon(pen, "#6e434a80", (178, 117), (190, 117), (194, 120.8), (174, 120.8))
    polygon(pen, "#d8d2d0", (65, 126.3), (84.5, 126.3), (85.5, 130.2), (69, 130.2))
    lit = Gradient.linear(84, 130, 120, 174, [("#d8d2d0", 0), ("#cbc2c1", 0.5), ("#cbc2c100", 1)])
    ring(pen, 50, 45.5, lit, "95deg", "178deg")
    with pen.layer(blur=0.5):
        unlit = Gradient.linear(66, 130, 112, 188, [("#1f1416", 0), (SHADE, 0.5), ("#2a1a1d00", 1)])
        ring(pen, 65, 62.2, unlit, "95deg", "178deg")

    def fading(color, stop):
        return Gradient.linear(92, 0, stop, 0, [(color, 0), (color, 0.55), ("#a5878b00", 1)])

    rectangle(pen, fading("#beb0b0", 178), 92.5, 96, 74, 12)
    rectangle(pen, fading("#b7a3a5", 172), 92.5, 111, 76, 11)
    for x, y, length in ((91, 108.4, 63), (92, 122.4, 75), (103, 136.2, 48)):
        rectangle(pen, fading("#d8cccc", x + length), x, y + 1.6, length, 1.4)
        rectangle(pen, fading(SHADE, x + length), x, y, length, 1.6)
    polygon(pen, SHADE, (90.5, 112), (90.5, 109.5), (93, 108.4), (95, 108.4))
    pen.no_fill()
    pen.stroke(Gradient.linear(92, 0, 130, 0, [("#4a2d32", 0), ("#4a2d32", 0.4), ("#4a2d3200", 1)]))
    pen.stroke_width(1.5)
    with pen.layer(blur=0.4):
        pen.path(Path.from_svg("M 92 126 V 144 Q 92 151 100 151 H 131"))
    pen.no_stroke()


def scan_lines(pen):
    """Bands of light and dark right across, over a net of fine dark dots."""
    for y, height, alpha in ((67.4, 3.4, 0.24), (74.4, 0.9, 0.38), (102.4, 0.9, 0.2), (106.5, 3, 0.14),
                             (144.5, 2.6, 0.17), (147, 4.6, 0.09), (178.4, 1.5, 0.18), (182.8, 3.6, 0.23)):
        rectangle(pen, veil(alpha), 0, y, 262, height)
    for y, height in ((71.6, 2.2), (75.6, 2.4), (180.2, 1.8)):
        rectangle(pen, veil(0.3, "#4f0d14"), 0, y, 262, height)
    pen.stroke(veil(0.1, "#3d1016"))
    pen.stroke_width(1)
    pen.stroke_dasharray([1, 1])
    for y in range(78, 262, 2):
        pen.line(5, y + 0.5, 262, y + 0.5)
    pen.stroke_dasharray(None)
    pen.stroke(veil(0.06, "#3d1016"))
    for place in range(0, 262, 6):
        pen.line(place + 5.5, 78, place + 5.5, 262)
        pen.line(5, place + 80.5, 262, place + 80.5)
    pen.no_stroke()


# The pictures of the products.

SHIRT = Path.from_svg("M 0 10.2 Q 5 7.4 10 7.4 Q 16 9.6 22 7.2 Q 28 7 36 10.6 Q 44 13.8 52 15.6 L 63.8 18.4 "
                      "L 59 37.6 L 45.8 38 Q 44.6 44 45.2 53 H 0 Z")


# How dark each crease of a shirt is, how wide, and the way it runs: two at the collar, then down over the shoulder.
CREASES = [(0.26, 1.2, "M 9.5 8 Q 11 13.5 16 13.6 Q 21 13.4 23 7.6"),
           (0.14, 1, "M 7.5 8 Q 9.5 16 16 16 Q 23 15.6 25 8"),
           (0.24, 1.1, "M 30 12 Q 40 16 44.5 28"), (0.16, 1, "M 28 15 Q 38 19 43 31"),
           (0.16, 0.9, "M 35 12.5 Q 42 17 45.5 24"), (0.2, 1, "M 45.8 38 Q 44.6 28 47.6 17"),
           (0.1, 1, "M 50 17 Q 52 26 49 36")]


def shirt(pen, cloth):
    """A shirt laid flat: its cloth has a grain, creases from the shoulder and a sleeve a little in the shade."""
    with pen.layer(shadow=(2, 2.5, 4.4, "#40303090")):
        pen.fill(cloth)
        pen.path(SHIRT)
    grain = Random(7)
    with pen.layer(clip=SHIRT):
        rectangle(pen, Gradient.linear(0, 6, 0, 18, [("#00000022", 0), ("#00000000", 1)]), 0, 0, 69, 20)
        rectangle(pen, Gradient.linear(42, 0, 64, 0, [("#00000000", 0), ("#0000001c", 0.25), ("#0000000c", 1)]),
                  0, 0, 69, 52)
        with pen.layer(blur=0.6):
            for _ in range(420):
                shade = veil(grain.uniform(0, 0.07), grain.choice(("black", "white")))
                rectangle(pen, shade, grain.uniform(0, 64), grain.uniform(6, 52), grain.uniform(1, 2), 1)
        with pen.layer(blur=0.7):
            pen.no_fill()
            for alpha, weight, crease in CREASES:
                pen.stroke(veil(alpha, "black"))
                pen.stroke_width(weight)
                pen.path(Path.from_svg(crease))
            pen.no_stroke()
    polygon(pen, "#f4f2f4", (13.9, 11.2), (18, 11.4), (17.5, 14.8), (13.5, 14.8))


def badge(pen, x, y, radius, ink, cloth):
    """The mark as it is printed small on a shirt: a solid disc with an eye left open in it."""
    with pen.state():
        pen.translate(x, y)
        pen.scale(radius)
        pen.fill(ink)
        pen.circle(0, 0, 1)
        pen.no_fill()
        pen.stroke(cloth)
        pen.stroke_width(0.13)
        for start, stop in (("200deg", "340deg"), ("20deg", "160deg")):
            pen.path(shapes.sector(start=start, end=stop, inner_radius=1, radius=0.72))
        pen.stroke_width(0.18)
        pen.path(Path.from_svg("M -.66 0 Q 0 -.72 .66 0 Q 0 .72 -.66 0 Z"))
        pen.no_stroke()


def bars(pen, x, y, angle, *runs):
    """Bars side by side at an angle, each its colour, how far it stands in, how long and how wide it is."""
    with pen.state():
        pen.translate(x, y)
        pen.rotate(angle)
        across = 0
        for color, start, length, breadth in runs:
            rectangle(pen, color, start, across, length, breadth)
            across += breadth + 0.6


def drawn(pen, color, weight, path):
    """A drawing in line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(weight)
    pen.path(Path.from_svg(path))
    pen.no_stroke()


def phiberglass(pen):
    shirt(pen, "#8a2530")
    badge(pen, 4, 33.5, 4.2, "#e6cccf", "#8a2530")
    bars(pen, 11, 32, 0.5, ("#e2bfc2", 0, 27, 1), ("#6b5054", -1, 27, 2.2), ("#c78a90", -1, 17, 1.2))
    # A machine over the bars: worn cogs, the rods between them and loose marks round about.
    for x, y, radius in ((16.4, 28.6, 2.6), (23.6, 34.6, 2.8), (21.6, 29.2, 1.8)):
        pen.no_fill()
        for weight, color, dash in ((1.3, "#d8a6ac90", (1, 0.9)), (0.7, "#e2bfc2b0", (2.6, 1.7))):
            pen.stroke(color)
            pen.stroke_width(weight)
            pen.stroke_dasharray(dash)
            pen.circle(x, y, radius - weight / 2)
        pen.stroke_dasharray(None)
    drawn(pen, "#e2bfc2b0", 0.8, "M 13.6 26.4 L 18.6 34 M 14 27.4 H 16.8 M 18.6 26 L 21 33 M 19.6 31.6 L 25.6 37.6")
    drawn(pen, "#c78a9090", 0.7, "M 25 27 L 30.4 32 M 7 28.2 L 9.6 31 M 26 39.6 L 30.6 41.2 M 23.4 30 L 26.6 32")
    drawn(pen, "#c78a90b0", 1, "M 8 38.6 L 22.6 46.6")


def operative(pen):
    shirt(pen, "#7fb8ce")
    badge(pen, 24.5, 30, 3.4, "white", "#7fb8ce")
    rectangle(pen, "white", 20, 27.5, 0.8, 5)
    rectangle(pen, "#cfe6ee", 28.8, 27, 1, 25)
    for index in range(9):
        rectangle(pen, "#cfe6eec0", 30.2, 34 + 2 * index, 1.4, 1.4)
    for y, height in ((43, 2.6), (46.6, 1.6), (49, 3)):
        rectangle(pen, "#8a4a50", 27, y, 1.7, height)
    drawn(pen, "#8a4a50", 0.8, "M 31.6 27.4 L 32.8 27.4 L 32 28.6 L 34 30.8")


def prophecy(pen):
    shirt(pen, "#f4f4f4")
    # A tangle of lines from the foot to the shoulder, over broad stripes.
    drawn(pen, "#8fd4ec", 0.9, "M 5.6 45 L 11 39 M 6 47.4 L 21 32.4 M 32 16 L 34 17.4 M 25 18 L 33 26 "
                               "M 12 41.4 L 19 37.6 M 18 35 L 23.4 41.4 M 15.4 30.4 L 21.6 37.6 M 29.4 33 L 31.6 36.6")
    drawn(pen, "#8fd4ec", 2, "M 17 36 L 21 40.4 M 13 51.6 L 23.6 42.4")
    drawn(pen, "#c04a6890", 0.8, "M 8 20.4 L 15.6 27.4 M 7 40 L 11.6 34 M 20 37.4 H 32 M 24.6 23 L 27 25.6 "
                                 "M 10.4 27 L 16 27.8 M 27.6 34 L 31.4 36.8 M 9.4 43 L 14 36.4")
    drawn(pen, "#c04a68", 1.3, "M 8.6 20.4 V 31.4 M 25 18.6 L 34.4 27 M 11.8 27.6 V 33.6 M 14.4 30 L 16 33")
    drawn(pen, "#c04a68", 1.7, "M 34.8 13 V 27")
    drawn(pen, "#a01832", 1.2, "M 11.6 32 L 20.6 41.6 M 13.6 36.6 L 17 40.6")
    bars(pen, 5.6, 50.8, -0.8, ("#a01832", 0, 15, 3), ("#a01832", 2, 15, 1.4))
    badge(pen, 23.5, 30, 3.6, "#c04a68", "#f4f4f4")


def identity(pen):
    shirt(pen, "#f6f6f6")
    badge(pen, 29.5, 30.5, 4.8, "#3f6484", "#dfe7ee")
    lettering(pen, "2ADVANCED", 20.5, 39.2, 18.5, 2.6, "#7d95aa")


def expansions(pen):
    shirt(pen, "#1b3150")
    polygon(pen, "#c5cbd3", (0, 25), (38.4, 25), (38.4, 40), (13, 40), (0, 38))
    polygon(pen, "#1b3150", (3.4, 25), (22, 25), (14, 33), (18, 33), (9, 41), (0, 41), (0, 33))
    polygon(pen, "#c5cbd3", (13.4, 30.6), (18.6, 26.2), (20, 27), (14.6, 31.8))
    polygon(pen, "#6f7a8a", (22, 25), (29, 25), (26, 30), (21, 35), (16, 37.6), (7, 43), (12, 38), (15, 34.6))
    polygon(pen, "#6f7a8a", (3.6, 25), (6, 25), (0, 32), (0, 29.4))
    rectangle(pen, "#99a2b0", 20.5, 37, 17, 1.4)
    pen.fill("#1b3150")
    pen.stroke("#c5cbd3")
    pen.stroke_width(1)
    pen.circle(8, 32.7, 4.3)
    pen.circle(8, 32.7, 2.4)
    pen.no_stroke()
    rectangle(pen, "#c5cbd3", 6.4, 32.3, 3.2, 0.9)


STARS = [(29.3, 13, 6.4), (16.5, 24.5, 4.8), (38.5, 21.3, 4.6), (43, 34, 3.6), (17.4, 36.5, 3), (25.7, 36.3, 3.8),
         (31.3, 36.6, 3.4), (23.8, 42.4, 2.6), (12.6, 43.6, 2.6), (18.4, 44, 2.4), (10, 36.5, 2.6)]


def flash_magic(pen):
    with pen.layer(shadow=(2, 2, 5, "#403030b0")):
        rectangle(pen, "black", 8, 4, 52, 42)
    rectangle(pen, Gradient.linear(12, 6, 30, 40, [("#0c0c0c", 0), ("#3c3c3c", 1)]), 10, 4, 35, 42)
    blotches = Random(3)
    with pen.layer(clip=Path.rect(10, 4, 35, 42)):
        with pen.layer(blur=0.9):  # a dark ground in blotches, drawn out into streaks across it
            for _ in range(90):
                with pen.state():
                    pen.translate(blotches.uniform(10, 45), blotches.uniform(16, 46))
                    pen.rotate(-0.6)
                    pen.fill(veil(blotches.uniform(0.1, 0.45), blotches.choice(("black", "#8a8a8a", "#b0b0b0"))))
                    pen.ellipse(0, 0, blotches.uniform(3, 11) / 2, blotches.uniform(1, 2.6) / 2)
        drawn(pen, "#00000080", 0.9, "M 45 38 L 34 41 M 44 6 L 36 14 M 31 28 L 20 35")
        drawn(pen, "#a8a8a850", 0.6, "M 45 8 L 30 22 M 40 26 L 24 33 M 33 24 V 44")
    rectangle(pen, "#f0a030", 8, 4, 1.6, 42)
    rectangle(pen, "#f0a030", 45, 45, 15, 1)
    with pen.layer(clip=Path.rect(10, 4, 35, 42)):
        with pen.layer(shadow=(0, 0, 1.8, "#e4e8ec60")):
            pen.no_fill()
            pen.stroke("#eef0f2")
            pen.stroke_width(0.95)
            for x, y, radius in STARS:
                pen.path(shapes.star(5, x=x, y=y, radius=radius))
        pen.no_stroke()
    lettering(pen, "Flash MX", 46, 17.6, 13, 3.4, "white")
    lettering(pen, "MAGIC", 47.6, 20.6, 10.4, 2, "#b0b0b0", dict(font_weight=700, letter_spacing=1.4))
    drawn(pen, "#b0b0b0", 0.8, "M 51.4 41 V 43 L 53.4 43.8")


def platform(pen):
    with pen.layer(shadow=(2, 2, 5, "#403030b0")):
        rectangle(pen, "#dfe3e6", 20, 4, 29, 43)
    with pen.layer(clip=Path.rect(20, 4, 29, 43)):
        bars(pen, 16, 40, -0.8, ("#7c252c", 0, 44, 5), ("#589ba1", 4, 40, 3), ("#8d949c", 0, 40, 1.4))
    emblem(pen, 30, 17, 7, "#33383d")
    lettering(pen, "PLAT4M", 23, 43.6, 23, 4.6, "#33383d")


@bitmap(69, 52)
def thumbnail(pen, picture):
    """A product's picture in its frame, one corner cut off."""
    outline = Path.polygon([(0.5, 0.5), (68.5, 0.5), (68.5, 46.5), (63.5, 51.5), (0.5, 51.5)])
    with pen.layer(clip=outline):
        rectangle(pen, "#ceb6b9", 0, 0, 69, 52)
        picture(pen)
    pen.no_fill()
    pen.stroke("#86323a")
    pen.path(outline)


# The list.


@bitmap(501, 16)
def list_heading(pen):
    lettering(pen, "PRODUCT.", 14, 9.2, 60.5, 11, DEEP, THIN)
    lettering(pen, "SELECTION", 74.5, 9.2, 71.5, 11, DEEP)
    rectangle(pen, "#8c4046", 14, 12, 487, 1)


@bitmap(16, 15)
def arrow(pen):
    rectangle(pen, MAROON, 0, 0, 16, 15)
    pen.fill(LIGHT)
    pen.rect(4, 3, 8, 9, 1)
    polygon(pen, MAROON, (5, 5), (6, 4), (10, 8), (10, 4), (11, 4), (11, 11), (5, 11), (5, 10), (9, 9))


@bitmap(17, 15)
def three_dots(pen):
    rectangle(pen, MAROON, 0, 0, 17, 15)
    for x in (4, 7, 10):
        rectangle(pen, "#b5868b", x, 6, 2, 1.7)


@bitmap(84, 16)
def view_details(pen):
    rectangle(pen, "white", 70, 0, 14, 16)
    polygon(pen, ROSE, (0, 0), (84, 0), (84, 9.6), (77.6, 16), (0, 16))
    lettering(pen, "VIEW DETAILS", 3, 10, 60.5, 6.6, DEEP, BOLD)
    drawn(pen, DEEP, 0.9, "M 65.8 5.2 L 69.7 7.5 L 65.8 9.8 M 70.3 5.2 L 74.2 7.5 L 70.3 9.8")


@bitmap(501, 6)
def breaker(pen):
    rectangle(pen, MAROON, 14, 0, 487, 3)
    rectangle(pen, GREY, 14, 3, 487, 2)


@bitmap(165, 11)
def copyright_line(pen):
    lettering(pen, "© 2003 2ADVANCED STUDIOS", 20, 8, 144, 6, DUSTY)


PRODUCTS = [
    ('"Phiberglass" T-Shirt', phiberglass,
     "Our V.4 expeditionary media vehicle enabled t-shirt offering for anti-media control applications."),
    ('"Operative" T-Shirt', operative,
     "Graphical intelligence gear for the efficient outfitting of any special design force operatives."),
    ('"Prophecy" T-Shirt', prophecy, "Version 4.0 underground media t-shirt, equipment ready for future shock."),
    ('"Identity" T-shirt', identity,
     "100% Pure 2Advanced Studios Branded Tee - Taking Pride in Raw and Unadulterated Simplicity. Available in White, "
     "Blue, and Black. All sizes."),
    ('"Expansions" T-shirt', expansions,
     '2Advanced Studios "Expansions" Tshirt [Limited V3 Site Release Edition]. Available in Blue and Black. '
     "All sizes."),
    ('"Flash MX Magic"', flash_magic,
     "Co-written by 2Advanced, Learn about XML Integration with Flash MX. Complete with Sample FLAs. Pre-order an "
     "Autographed Copy Today!"),
    ('"Plat4m" Poster by Eric Jordan & Probe3 of 2Advanced', platform,
     "High quality poster printed on 80 weight gloss coverstock for a true thickness and quality. [18x27 inches]. "
     "Sponsored by Invicid."),
]


def product(name, picture, copy):
    """A row of the list: the name on its bar, and under it the picture beside the copy."""
    return box(
        row(arrow(), box(text(name), classes="name"), three_dots(), height=15),
        row(thumbnail(picture),
            box(text(copy, margin=(7, 7, 5)), box(view_details(), align_items="flex-end"), classes="copy"), gap=3),
        margin=(0, 0, 6, 13), gap=2, flex_shrink=0,
    )


# The three frames.


def top_frame(time):
    """The masthead, whose four buttons are lit one after another, each for a moment."""
    def lit(index):
        return computed(lambda: float((time() - HOVER_FIRST - HOVER_STEP * index) % HOVER_CYCLE < HOVER_DWELL))

    return box(
        top_bar(),
        row(masthead(), title(), align_items="flex-start"),
        row((box(button(*shown), box(classes="placed", inset=0, background="#ffffff66", opacity=lit(index)),
                 position="relative") for index, shown in enumerate(BUTTONS)),
            classes="placed", left=LEFT, top=82),
        classes="frame", height=TOP,
    )


def arrow_button(*corners):
    """A button at an end of the scrollbar and the triangle on it."""
    def draw(pen):
        pen.no_stroke()
        pen.polygon(corners)

    return canvas(draw, classes="arrow")


def list_frame(scrolled):
    """The products in a window shorter than they are, and the bar that says how far down it stands.

    The list and the thumb are moved and never laid out again, which is why
    the bar is put together here: ``kit.scrollbar`` lays its thumb out anew
    for every place it is given.
    """
    products = box(
        box(list_heading(), margin=(1, 0, 6)),
        (product(*shown) for shown in PRODUCTS),
        breaker(),
        box(copyright_line(), align_items="flex-end"),
        width=501, height=LIST, flex_shrink=0, translate_y=computed(lambda: scrolled() * (VIEW - LIST)),
    )
    bar = box(
        arrow_button((7.1, 5.6), (9.8, 10.9), (4.5, 10.9)),
        box(box(classes="thumb", translate_y=computed(lambda: scrolled() * (RUN - THUMB))), flex_grow=1),
        arrow_button((4.4, 6.8), (10, 6.8), (7.2, 9.8)),
        width=BAR, background=TRACK,
    )
    return row(box(products, classes="frame", flex_grow=1, height=VIEW), bar, flex_grow=1, height=VIEW)


@sketch(size=(2 * WIDTH, 2 * HEIGHT), pixel_ratio=2, capture_at=2.5)
class TwoAdvancedEquipment:
    def setup(self):
        self.time = time = signal(0.0)
        down = motion.keyframes(SCROLL, easing="quad-in-out")
        scrolled = computed(lambda: down(time() % SCROLL_CYCLE))
        return box(
            box(
                top_frame(time),
                row(box(plate(), width=LEFT, flex_shrink=0), list_frame(scrolled), height=VIEW),
                box(height=11, background=MAROON),
                classes="page",
            ),
            stylesheet=STYLESHEET,
        )

    def update(self):
        self.time.set(self.context.clock.time)
