"""A design studio's store page of 2003: a masthead, an emblem on a maroon plate and a list of products that scrolls.

The page is 790 by 580 pixels shown twice as large, laid out as it was in
frames: the masthead over the page's width, a plate at the left, and at the
right seven products under a scrollbar of the page's own colours. Its type
is Verdana at 10 pixels. Everything else was a bitmap, so each is drawn here
once into an image with one pixel a unit, and shows its pixels as soft as an
enlarged picture does. Two things move: a pointer nobody sees lights the
four buttons in turn, and the list glides to its foot and back.

EDIT THESE FIRST
  PRODUCTS: a name, a line of copy and the picture beside it, for each row of the list.
  SCROLL: when the list sets out and arrives, as pairs of a second and a share of the way down.
  HOVER_CYCLE, HOVER_FIRST, HOVER_STEP, HOVER_DWELL: the pointer's round of the four buttons, in seconds.
  MAROON, TEAL, ROSE: the colours of the page.
"""

from functools import cache

from sigil import Gradient, Graphics, Path, motion, render_cpu, shapes, sketch
from sigil.elements import box, image, row, rule, text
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
THIN = WIDE | dict(font_weight=300)
NARROW = dict(font_family="DIN Condensed, Helvetica Neue, Arial Narrow", font_weight=700)

STYLESHEET = [
    rule(":root", font_family="Verdana, Arial", font_size=10, color=MAROON, background="white"),
    rule(".page", width=WIDTH, height=HEIGHT, scale=2, transform_origin="left top"),
    rule(".frame", position="relative", overflow="hidden", flex_shrink=0),
    rule(".placed", position="absolute"),
    rule(".name", flex_grow=1, padding=(0, 4), justify_content="center", background=MAROON, color="white"),
    rule(".copy", width=416, height=52, justify_content="space-between", background=ROSE),
    rule(".arrow", width=BAR, height=BAR, flex_shrink=0, align_items="center", justify_content="center",
         background=FACE, color=ARROW, font_family="Menlo", font_size=14, border="1px solid", border_color="white black black white"),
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


def fill(pen, color, *corners):
    """A polygon through its corners, or a rectangle where four numbers are given instead."""
    pen.fill(color)
    if isinstance(corners[0], tuple):
        pen.polygon(corners)
    else:
        pen.rect(*corners)


def lettering(pen, words, x, baseline, width, size, color, style=WIDE, **more):
    """Words drawn out or drawn in to a width, as they are in a picture."""
    line = layout(words, font_size=size, **style, **more)
    pen.fill(color)
    with pen.state():
        pen.translate(x, baseline)
        pen.scale(width / line.width, 1)
        pen.text(line, 0, 0)


def emblem(pen, x, y, radius, ink, ground=None):
    """The studio's mark: a figure 2 folded from one band, in two rings, the inner one parted at the middle."""
    with pen.state():
        pen.translate(x, y)
        pen.scale(radius)
        if ground:
            pen.fill(ground)
            pen.circle(0, 0, 1.9)
        pen.no_fill()
        pen.stroke(ink)
        pen.stroke_weight(0.13)
        pen.circle(0, 0, 1.86)
        for start, stop in (("185deg", "355deg"), ("5deg", "175deg")):
            pen.path(shapes.sector(start=start, stop=stop, inner=1, radius=0.7))
        pen.polygon([(-0.46, -0.28), (0.4, -0.28), (0.4, 0), (-0.4, 0), (-0.4, 0.28), (0.46, 0.28)], closed=False)
        pen.stroke_weight(0.06)
        pen.line(-0.46, -0.14, 0.28, -0.14)
        pen.line(-0.28, 0.14, 0.46, 0.14)


# The masthead.


@bitmap(790, 19)
def top_bar(pen):
    fill(pen, TEAL, 0, 0, 790, 14)
    fill(pen, GREY, 0, 14, 790, 5)


@bitmap(262, 78)
def masthead(pen):
    fill(pen, LIGHT, 0, 4, 1, 59)
    fill(pen, LIGHT, (6, 4), (245, 4), (262, 21), (262, 64), (6, 64))
    fill(pen, TEAL, 6, 67, 256, 8)
    fill(pen, GREY, 6, 75, 256, 3)
    emblem(pen, 39.3, 33.4, 17, "#722229", ground="white")
    lettering(pen, "2ADVANCED STUDIOS", 62.5, 33.7, 169.5, 9.2, MAROON, WIDE | dict(font_weight=700))
    lettering(pen, "PROGRESSIVE DESIGN TECHNOLOGY", 63, 42, 170, 7.4, MAROON, NARROW, letter_spacing=3)


@bitmap(511, 63)
def title(pen):
    fill(pen, MAROON, 4, 4, 507, 6)
    fill(pen, GREY, 4, 10, 507, 3)
    lettering(pen, "2A.EQUIPMENT // PURCHASE.INTERFACE", 5.5, 20.8, 176, 6.4, MAROON)
    fill(pen, DUSTY, 4, 24, 507, 3)
    fill(pen, "#dddddd", 4, 27, 507, 2)
    fill(pen, LIGHT, 4, 29, 507, 30)
    fill(pen, "#f4f4f4", 4, 59, 507, 4)
    fill(pen, GREY, 14, 39, 487, 20)
    fill(pen, "#8b3f45", 14, 61, 487, 1)
    for corner, side in ((9, 9), (499, 505)):
        fill(pen, DUSTY, corner, 34, 7, 1)
        fill(pen, DUSTY, side, 34, 1, 7)
    lettering(pen, "2A.", 370, 54.4, 22.5, 13.8, MAROON, THIN)
    lettering(pen, "EQUIPMENT", 392.5, 54.4, 100, 13.8, MAROON)


BUTTONS = [("SHOPPING INFO", 92, 10, 71), ("CHECK OUT", 92, 19, 53), ("VIEW CART", 92, 22, 48),
           ("QUESTIONS?", 105, 20, 57)]


def button(words, width, x, length):
    """A button's words on their ground, the last button's cut to a slant."""
    @bitmap(width, 11)
    def drawn(pen):
        last = width > 92
        fill(pen, PALE, (0, 0), (width - 3 if last else 91, 0), (width - 14 if last else 91, 11), (0, 11))
        lettering(pen, words, x, 7.8, length, 6.3, DEEP)
    return drawn()


# The plate.

ROSTER = ["STUDIO NETWORK", "FLASH 5.0", "INTERFACE", "QUALITY EQUIPMENT", "MEDIA MAKER", "TOTAL CONTROL"]


def roster(pen, x, y, color):
    """Six lines of type too small to be read."""
    for index, words in enumerate(ROSTER):
        pen.fill(color)
        pen.text(words, x, y + 3.8 * index, font_size=2.7, font_weight=600)


def veil(pen, alpha, *corners, ink="#d8ecec"):
    with pen.layer(opacity=alpha):
        fill(pen, ink, *corners)


@bitmap(262, 266)
def plate(pen):
    with pen.layer(clip=Path.polygon([(5, 1), (261, 1), (261, 243), (245, 260), (5, 260)])):
        fill(pen, Gradient.linear(60, 0, 190, 0, [(0, "#6b2026"), (1, "#5c0f17")]), 0, 0, 262, 105)
        fill(pen, Gradient.linear(0, 78, 0, 260, [(0, "#662026"), (0.3, "#83404a"), (0.62, "#7a353e"), (1, "#691b22")]),
             0, 78, 262, 188)
        backdrop(pen)
        fill(pen, Gradient.radial(130, 125, 118, [(0, "#a58388"), (0.6, "#8e636899"), (1, "#7c404500")]),
             0, 0, 262, 266)
        mark(pen)
        scan_lines(pen)
        pen.stroke("#d8bcc066")
        pen.stroke_weight(0.5)
        pen.line(36, 33, 85, 82)
        pen.no_stroke()
        for x, y, radius, alpha in ((162.7, 148.4, 13.4, 0.8), (141, 155, 9.4, 0.4), (178.3, 136, 6.8, 0.4)):
            with pen.layer(opacity=alpha):
                emblem(pen, x, y, radius, "#6a3a40")
        roster(pen, 10, 13.2, "#d8bcc0")
        roster(pen, 215.5, 131.5, "#780d18")
        roster(pen, 214, 156.3, "#c99aa0")
        for index in range(6):
            veil(pen, 0.6, 16, 226.5 + 3.8 * index, 2, 2)
        roster(pen, 20, 229, "#5c0f17")


def backdrop(pen):
    """Slabs cut at 45 degrees, the meter at the foot and a ruling that fades in toward the upper right."""
    veil(pen, 0.24, (5, 0), (82, 0), (27, 55), (27, 81), (5, 102))
    veil(pen, 0.65, (130, 0), (262, 0), (262, 36), (235, 61), (197, 61), (155, 36), (175, 15), (118, 15), ink="#5a0c15")
    veil(pen, 0.12, (197, 61), (235, 61), (262, 36), (262, 70), (216, 104))
    veil(pen, 0.26, (261, 46), (261, 67), (222, 104.5), (216, 89.5))
    veil(pen, 0.28, (261, 75), (261, 114), (257, 118), (224, 118), (222, 113))
    veil(pen, 0.24, (39.5, 129), (42.5, 147.5), (5, 185.5), (5, 162.5))
    veil(pen, 0.1, (42.5, 147.5), (46, 158), (5, 199), (5, 185.5))
    veil(pen, 0.1, (150.5, 212), (261, 160), (261, 266), (114, 266), (150.5, 228))
    veil(pen, 0.27, (189, 254), (261, 183), (261, 186), (235, 212), (261, 212), (261, 243.5), (250, 254))
    for x, alpha in ((16, 0.06), (49, 0.16), (82.5, 0.28)):
        veil(pen, alpha, x, 200.4, 32, 2)
        veil(pen, alpha, x, 205, 32, 13)
    veil(pen, 0.5, 16, 221, 62, 1, ink="#5c0f17")
    for step in range(36):
        major = 1 if step % 5 == 0 else 0.45
        along = Gradient.linear(170, 0, 262, 0, [(0, "#b3666e00"), (1, "#b3666ecc")])
        down = Gradient.linear(0, 0, 0, 62, [(0, "#b3666ecc"), (1, "#b3666e00")])
        with pen.layer(opacity=major * step / 36):
            fill(pen, down, 190 + 2 * step, 0, 1, 62)
        with pen.layer(opacity=major * (1 - step / 36)):
            fill(pen, along, 170, 2 * step, 92, 1)


def ring(pen, outer, inner, paint, start=0.0, stop="360deg"):
    pen.fill(paint)
    pen.path(shapes.sector(start=start, stop=stop, inner=inner / outer, radius=outer, x=130, y=125))


def mark(pen):
    """The emblem as a bevelled body: a bright arch over the figure, and a lower arc told by its lit and dark edges."""
    ring(pen, 91, 83, "#6e2a3240")
    ring(pen, 83, 0, "#a5878b80")
    ring(pen, 83, 71, "#b9a0a455")
    ring(pen, 71, 68, "#6e434a30")
    with pen.layer(blur=0.6):
        ring(pen, 63.5, 62, "#4a252ab0", "205deg", "352deg")
        ring(pen, 45, 43.4, "#4a252a", "222deg", "322deg")
        ring(pen, 47.4, 46, "#4a252a80", "325deg", "355deg")
    bright = Gradient.linear(90, 65, 165, 122, [(0, "#b7a5a6"), (0.45, "#d6d0cd"), (0.75, "#d0cac8"), (1, "#b39c9e")])
    ring(pen, 62.5, 50, bright, "187deg", "353deg")
    fill(pen, "#1f1416", (69, 117), (81, 117), (84, 120.8), (65, 120.8))
    fill(pen, "#6e434a80", (178, 117), (190, 117), (194, 120.8), (174, 120.8))
    fill(pen, "#d8d2d0", (65, 126.3), (84.5, 126.3), (85.5, 130.2), (69, 130.2))
    ring(pen, 50, 46, Gradient.linear(84, 130, 118, 172, [(0, "#d8d2d0"), (0.65, "#cbc2c1"), (1, "#cbc2c100")]),
         "105deg", "178deg")
    ring(pen, 65, 62.4, Gradient.linear(66, 130, 108, 186, [(0, "#1f1416"), (0.6, "#2a1a1d"), (1, "#2a1a1d00")]),
         "110deg", "178deg")

    def fading(color, stop):
        return Gradient.linear(92, 0, stop, 0, [(0, color), (0.55, color), (1, "#a5878b00")])

    fill(pen, fading("#beb0b0", 172), (92.5, 96), (165, 96), (168, 108), (92.5, 108))
    fill(pen, fading("#b7a3a5", 165), 92.5, 111, 74, 11)
    for x, y, length in ((91, 108.4, 63), (92, 122.4, 75), (103, 136.2, 48)):
        fill(pen, fading("#d8cccc", x + length), x, y + 1.6, length, 1.4)
        fill(pen, fading("#2a1a1d", x + length), x, y, length, 1.6)
    fill(pen, "#2a1a1d", (90.5, 112), (90.5, 109.5), (93, 108.4), (95, 108.4))
    pen.no_fill()
    pen.stroke(Gradient.linear(92, 0, 130, 0, [(0, "#4a2d32"), (0.4, "#4a2d32"), (1, "#4a2d3200")]))
    pen.stroke_weight(1.5)
    pen.path(Path.from_svg("M 92 126 V 144 Q 92 151 100 151 H 131"))
    pen.no_stroke()


def scan_lines(pen):
    """Bands of light and dark right across, over a net of fine dark lines."""
    for y, height, alpha in ((67.4, 3.4, 0.3), (74.4, 0.9, 0.5), (102.4, 0.9, 0.24), (106.5, 3, 0.16), (144.5, 2.6, 0.2),
                             (147, 4.6, 0.1), (178.4, 1.5, 0.22), (182.8, 3.6, 0.28)):
        veil(pen, alpha, 0, y, 262, height)
    for y, height in ((71.6, 2.2), (75.6, 2.4), (103.6, 2.4), (180.2, 1.8)):
        veil(pen, 0.3, 0, y, 262, height, ink="#4f0d14")
    for place in range(0, 262, 3):
        alpha = 0.03 if place % 2 else 0.08
        veil(pen, alpha, 8 + place, 78, 1, 188, ink="#3d1016")
        veil(pen, alpha, 0, 79 + place, 262, 1, ink="#3d1016")


# The pictures of the products.

SHIRT = Path.from_svg("M 0 10.4 Q 5 7.6 10.5 7 Q 16 9.6 23.8 7 Q 32 7.8 46 13.7 L 63.8 18.4 L 58.8 38.4 L 46 39 L 44.7 53 "
                      "H 0 Z")


def shirt(pen, cloth):
    with pen.layer(shadow=(1.5, 2, 3, "#4a252a90")):
        pen.fill(cloth)
        pen.path(SHIRT)
    with pen.layer(clip=SHIRT):
        pen.fill(Gradient.linear(0, 6, 0, 26, [(0, "#00000033"), (1, "#00000000")]))
        pen.rect(0, 0, 69, 26)
        pen.fill(Gradient.linear(42, 0, 66, 0, [(0, "#00000000"), (0.2, "#00000022"), (1, "#00000020")]))
        pen.rect(0, 0, 69, 52)
        with pen.layer(blur=0.8):
            pen.stroke("#00000038")
            pen.stroke_weight(1.2)
            pen.no_fill()
            for fold in ("M 9 8 Q 14 18 24 8", "M 34 14 Q 43 18 44.5 30", "M 45 15 Q 48 20 47.5 26"):
                pen.path(Path.from_svg(fold))
            pen.no_stroke()
    fill(pen, "white", (13, 10.4), (17.2, 10.6), (16.1, 14.6), (12.3, 14.8))


def bars(pen, x, y, angle, *runs):
    """Bars side by side at an angle, each its colour, how far it stands in, how long and how wide it is."""
    with pen.state():
        pen.translate(x, y)
        pen.rotate(angle)
        across = 0
        for color, start, length, breadth in runs:
            fill(pen, color, start, across, length, breadth)
            across += breadth + 0.6


def phiberglass(pen):
    shirt(pen, "#8a2530")
    emblem(pen, 4, 33.5, 4, "#dcb4b8")
    bars(pen, 11, 32, 0.5, ("#e2bfc2", 0, 27, 1), ("#6b5054", -1, 27, 2.2), ("#c78a90", -1, 17, 1.2))
    for x, y in ((15, 28), (19, 27), (24, 32), (22, 35)):
        emblem(pen, x, y, 2.2, "#c78a90")


def operative(pen):
    shirt(pen, "#7fb8ce")
    emblem(pen, 24.5, 30, 3.2, "white")
    fill(pen, "white", 20, 27.5, 0.8, 5)
    fill(pen, "#cfe6ee", 29, 27, 2, 25)
    fill(pen, "#8a4a50", 27, 43, 1.5, 9)
    fill(pen, "#8a4a50", (31.5, 27), (33, 27), (34.5, 31), (33, 30))


def prophecy(pen):
    shirt(pen, "#f4f4f4")
    fill(pen, "#c04a68", 34, 13, 1.6, 14)
    fill(pen, "#c04a68", 8, 20, 1.6, 11)
    bars(pen, 25, 18, 0.75, ("#c04a68", 0, 13, 1.2), ("#8fd4ec", 2, 11, 0.8))
    bars(pen, 14, 28, 0.75, ("#a01832", 0, 8, 1.4), ("#c04a68", 0, 10, 0.8))
    bars(pen, 6, 50, -0.75, ("#a01832", 0, 17, 3.2), ("#a01832", 2, 13, 1.4), ("#7fd0ee", 3, 18, 3.4))
    fill(pen, "#d88ca0", 20, 37.3, 12, 0.8)
    emblem(pen, 23.5, 30, 3.6, "#c04a68")


def identity(pen):
    shirt(pen, "#f6f6f6")
    emblem(pen, 29.5, 30.5, 4.8, "#3f6484", ground="#dfe7ee")
    lettering(pen, "2ADVANCED", 20.5, 39.2, 18.5, 2.6, "#7d95aa")


def expansions(pen):
    shirt(pen, "#1b3150")
    fill(pen, "#c5cbd3", (0, 25), (39, 25), (39, 40), (12, 40), (21, 31), (14, 29), (2, 37), (0, 37))
    fill(pen, "#6f7a8a", (23, 25), (30, 25), (22, 35), (7, 43), (15, 34))
    fill(pen, "#99a2b0", 20.5, 37, 17, 1.4)
    emblem(pen, 8.8, 32.7, 4.8, "#c5cbd3", ground="#33486a")


def flash_magic(pen):
    with pen.layer(shadow=(2, 2, 2.5, "#7c252cc0")):
        fill(pen, "black", 8, 4, 52, 42)
    fill(pen, Gradient.linear(10, 4, 45, 46, [(0, "#101010"), (0.6, "#5a5a5a"), (1, "#3a3a3a")]), 10, 4, 35, 42)
    fill(pen, "#f0a030", 8, 4, 1.6, 42)
    fill(pen, "#f0a030", 45, 45, 15, 1)
    with pen.layer(clip=Path.rect(10, 4, 35, 42)):
        pen.no_fill()
        pen.stroke("#e4e8ec")
        for x, y, radius in ((29.3, 13, 6.4), (16.5, 24.5, 4.8), (38.5, 21.3, 4.6), (43, 34, 3.6), (17.4, 36.5, 3),
                             (25.7, 36.3, 3.8), (31.3, 36.6, 3.4), (23.8, 42.4, 2.6), (12.6, 43.6, 2.6), (18.4, 44, 2.4),
                             (10, 36.5, 2.6)):
            pen.path(shapes.star(5, x=x, y=y, radius=radius))
        pen.no_stroke()
    lettering(pen, "Flash MX", 46, 17.6, 13, 3.4, "white")


def platform(pen):
    with pen.layer(shadow=(2, 2, 2.5, "#7c252cc0")):
        fill(pen, "#dfe3e6", 20, 4, 29, 43)
    with pen.layer(clip=Path.rect(20, 4, 29, 43)):
        bars(pen, 16, 40, -0.8, ("#7c252c", 0, 44, 5), ("#589ba1", 4, 40, 3), ("#8d949c", 0, 40, 1.4))
    emblem(pen, 30, 17, 7, "#33383d")
    lettering(pen, "PLAT4M", 23, 43.6, 23, 4.6, "#33383d")


@bitmap(69, 52)
def thumbnail(pen, picture):
    """A product's picture in its frame, one corner cut off."""
    outline = Path.polygon([(0.5, 0.5), (68.5, 0.5), (68.5, 46.5), (63.5, 51.5), (0.5, 51.5)])
    with pen.layer(clip=outline):
        fill(pen, "#ceb6b9", 0, 0, 69, 52)
        picture(pen)
    pen.no_fill()
    pen.stroke("#86323a")
    pen.path(outline)


# The list.


@bitmap(501, 16)
def list_heading(pen):
    lettering(pen, "PRODUCT.", 14, 9.2, 60.5, 11, DEEP, THIN)
    lettering(pen, "SELECTION", 74.5, 9.2, 71.5, 11, DEEP)
    fill(pen, "#8c4046", 14, 12, 487, 1)


@bitmap(16, 15)
def arrow(pen):
    fill(pen, MAROON, 0, 0, 16, 15)
    pen.fill(LIGHT)
    pen.rect(4, 3, 8, 9, 1)
    fill(pen, MAROON, (5, 5), (6, 4), (10, 8), (10, 4), (11, 4), (11, 11), (5, 11), (5, 10), (9, 9))


@bitmap(17, 15)
def three_dots(pen):
    fill(pen, MAROON, 0, 0, 17, 15)
    for x in (4, 7, 10):
        fill(pen, "#b5868b", x, 6, 2, 1.7)


@bitmap(84, 16)
def view_details(pen):
    fill(pen, "white", 70, 0, 14, 16)
    fill(pen, ROSE, (0, 0), (84, 0), (84, 9.6), (77.6, 16), (0, 16))
    lettering(pen, "VIEW DETAILS", 3, 10, 60.5, 7, DEEP)
    lettering(pen, ">>", 65, 9.8, 10.5, 9, DEEP, THIN | dict(font_weight=500))


@bitmap(501, 6)
def breaker(pen):
    fill(pen, MAROON, 14, 0, 487, 3)
    fill(pen, GREY, 14, 3, 487, 2)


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
     '2Advanced Studios "Expansions" Tshirt [Limited V3 Site Release Edition]. Available in Blue and Black. All sizes.'),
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
        since = computed(lambda: (time() - HOVER_FIRST - HOVER_STEP * index) % HOVER_CYCLE)
        return computed(lambda: 1 if since() < HOVER_DWELL else 0)

    return box(
        top_bar(),
        row(masthead(), title(), align_items="flex-start"),
        row((box(button(*shown), box(classes="placed", inset=0, background="#ffffff66", opacity=lit(index)),
                 position="relative") for index, shown in enumerate(BUTTONS)),
            classes="placed", left=LEFT, top=82),
        classes="frame", height=TOP,
    )


def list_frame(scrolled):
    """The products in a window shorter than they are, and the bar that says how far down it stands."""
    products = box(
        box(list_heading(), margin=(1, 0, 6)),
        (product(*shown) for shown in PRODUCTS),
        breaker(),
        box(copyright_line(), align_items="flex-end"),
        width=501, height=LIST, flex_shrink=0, translate_y=computed(lambda: scrolled() * (VIEW - LIST)),
    )
    bar = box(
        box("▴", classes="arrow"),
        box(box(classes="thumb", translate_y=computed(lambda: scrolled() * (RUN - THUMB))), flex_grow=1),
        box("▾", classes="arrow"),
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
