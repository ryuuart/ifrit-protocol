"""What is printed on each thing. The country, the hotel and the railway are nobody's. A drawing is made for the box it is in."""

from functools import lru_cache
from math import tau

import numpy as np

from outlines import gilt
from outlines.nine import Framed
from outlines.things import At, Plate, Tag, Ticket
from sigil import Graphics, Image, Path, paths, shapes
from sigil.elements import Element, box, canvas, image, row, text

UNIT = 4.9                                      # of the page, to a millimetre of the sheet

STOCK, MAT, GRID = "#f7f3ea", "#262a2a", "#4a5252"
PETROL, CARD, PRINT, MANILA, SEPIA, NAVY, CREAM, STRAW = "#17505a", "#c3d2bd", "#27463a", "#dcb87a", "#4b3018", "#1d3557", "#f3ead2", "#e4b94f"
CRIMSON = "#8f2a26"
SERIF, GOTHIC = "Baskerville, Georgia, serif", "Avenir Next Condensed, Helvetica Neue, sans-serif"
FRAME, SEA = gilt.frame(8), gilt.seascape(600, 420)


@lru_cache
def fibres(size: int = 256, seed: int = 2) -> Image:
    """The grain of paper, light and dark by a little, which comes again at its edges. It is laid over whatever is printed."""
    chance = np.random.default_rng(seed)
    noise = chance.normal(size=(size, size))
    waves = np.fft.fftfreq(size)
    across, down = np.meshgrid(waves, waves)
    long = np.exp(-(across / 0.10) ** 2 - (down / 0.30) ** 2) + 0.8 * np.exp(-(across ** 2 + down ** 2) / 0.02 ** 2)
    grain = np.fft.ifft2(np.fft.fft2(noise) * long).real
    grain /= np.abs(grain).max()
    pixels = np.zeros((size, size, 4), np.uint8)
    pixels[..., :3] = np.where(grain[..., None] > 0, 255, 60)
    pixels[..., 3] = (np.abs(grain) * 34).astype(np.uint8)
    return Image.from_rgba8(size, size, pixels)


def paper(color: str) -> list:
    """A colour printed on the stock, with its fibres over it."""
    return [fibres().pattern(), color]


# The stamp.


def lighthouse(pen: Graphics) -> None:
    """One value in one ink, as an engraver has it: a tone is how thick the lines are, and what is white is where there are none."""
    width, height = pen.width, pen.height
    foot = 0.70 * height
    pen.no_stroke()
    pen.fill(PETROL)
    pen.rect(0, 0, width, height)
    pen.fill(STOCK)
    lamp_x, lamp_y = 0.62 * width, 0.225 * height
    pen.no_fill()
    count = 46
    for line in range(count):                   # the sky, lighter toward the lamp
        y = foot * (line + 0.5) / count
        xs = np.linspace(0, width, 40)
        near = np.exp(-((xs - lamp_x) / (0.5 * width)) ** 2 - ((y - lamp_y) / (0.42 * height)) ** 2)
        half = foot / count * (0.16 + 0.31 * near)
        pen.no_stroke()
        pen.fill(STOCK)
        pen.polygon([*zip(xs, y - half), *zip(xs[::-1], (y + half)[::-1])])
    pen.fill(STOCK)
    for side, spread in ((-1, 0.10), (1, 0.05)):   # the beam
        far = 0 if side < 0 else width
        pen.polygon([(lamp_x, lamp_y - 1), (far, lamp_y - spread * height - 2), (far, lamp_y + 0.3 * spread * height), (lamp_x, lamp_y + 1)])
    xs = np.linspace(0, width, 60)
    for line in range(15):                      # the sea
        share = line / 14
        y = foot + share * (height - foot)
        swell = (0.6 + 1.8 * share) * np.sin(xs / width * tau * (5 - 2.2 * share) + 1.9 * line) * height / 190
        thick = (0.35 + 0.65 * share) * height / 150 * (0.75 + 0.5 * np.sin(xs / width * tau * 3 + line))
        pen.polygon([*zip(xs, y + swell - thick), *zip(xs[::-1], (y + swell + thick)[::-1])])
    rock = [(0.36, 0.80), (0.44, 0.72), (0.50, 0.71), (0.54, 0.665), (0.70, 0.66), (0.75, 0.70), (0.86, 0.73), (0.95, 0.80), (0.78, 0.83), (0.5, 0.825)]
    pen.fill(PETROL)
    pen.polygon([(x * width, y * height) for x, y in rock])
    pen.stroke(STOCK)
    pen.stroke_width(height / 260)
    for at in np.linspace(0.44, 0.88, 12):
        pen.line(at * width, (0.70 + 0.3 * abs(at - 0.62)) * height, (at - 0.03) * width, 0.81 * height)
    pen.no_stroke()
    pen.fill(STOCK)
    tower = lambda y: 0.052 + 0.052 * (y - 0.29) / 0.38          # half as wide as it is there
    pen.polygon([((0.62 + side * tower(y)) * width, y * height) for side, y in ((-1, 0.29), (1, 0.29), (1, 0.67), (-1, 0.67))])
    pen.fill(PETROL)
    for top, bottom in ((0.36, 0.44), (0.52, 0.60)):
        pen.polygon([((0.62 + side * tower(y)) * width, y * height) for side, y in ((-1, top), (1, top), (1, bottom), (-1, bottom))])
    for line in range(9):                       # its side away from the light
        x = 0.62 + (0.25 + 0.75 * line / 8) * 0.05
        pen.stroke(PETROL)
        pen.stroke_width(width / 260)
        pen.line(x * width, 0.29 * height, (x + 0.042 * (line / 8)) * width, 0.67 * height)
    pen.no_stroke()
    pen.fill(PETROL)
    pen.rect(0.545 * width, 0.278 * height, 0.15 * width, 0.016 * height)
    pen.rect(0.583 * width, 0.19 * height, 0.074 * width, 0.09 * height)
    pen.polygon([(0.57 * width, 0.19 * height), (0.67 * width, 0.19 * height), (0.62 * width, 0.14 * height)])
    pen.fill(STOCK)
    pen.rect(0.597 * width, 0.203 * height, 0.046 * width, 0.066 * height)


def stamp_print() -> list[Element]:
    """Inside the teeth a margin, a picture as large as is left, and two lines that keep their size."""
    return [box(canvas(lighthouse, flex="1 1 0", min_height=0, width="100%"),
                row(text("ORMLAND", font_size=8.6, letter_spacing=0.5), text("35", font_size=17, line_height=1), align_items="baseline", justify_content="space-between"),
                position="absolute", inset=1.9 * UNIT, gap=2, color=PETROL, font_family=GOTHIC, font_weight=700)]


# The ticket.


def waves(pen: Graphics) -> None:
    """The ground under the words of a ticket: lines from one wave to another, so that nothing can be rubbed out of it."""
    pen.no_fill()
    pen.stroke("#27463a5c")
    pen.stroke_width(0.55)
    xs = np.linspace(0, pen.width, 90)
    for share in np.linspace(-0.12, 1.12, 34):
        first = np.sin(xs / 41) * 7 + np.sin(xs / 17) * 2
        last = np.sin(xs / 29 + 2.2) * 9
        pen.path(shapes.curve(np.stack([xs, share * pen.height + (1 - share) * first + share * last], -1)))


def ticket_print(ticket: Ticket, number: str, to: str, stub: bool = True) -> Element:
    """Words before the tear line, which stay clear of it, and the number once more on the stub."""
    words = box(text("HALDEN LIGHT RAILWAY", font_size=8.5, letter_spacing=0.7, font_weight=600),
                text(to, font_size=20, font_family=SERIF, font_weight=700, line_height=1.05, white_space="nowrap"),
                row(text("THIRD CLASS", font_size=8.5, letter_spacing=0.7, font_weight=600), text(number, font_size=13, font_weight=700, line_height=1),
                    justify_content="space-between", align_items="baseline"),
                position="absolute", left=3.2 * UNIT, right=(ticket.stub + 2.4) * UNIT, top=3 * UNIT, bottom=2.6 * UNIT, justify_content="space-between")
    parts = [canvas(waves, position="absolute", inset=0), words]
    if stub:
        parts.append(stub_print(number, position="absolute", right=0, top=0, bottom=0, width=ticket.stub * UNIT))
    return box(*parts, position="absolute", inset=0, color=PRINT)


def stub_print(number: str, **placed) -> Element:
    return box(box(text(number, font_size=17, font_weight=700, line_height=1), text("HALDEN L. R.", font_size=7.6, letter_spacing=0.5, font_weight=600),
                   rotate="-90deg", align_items="center", gap=3, width=100, flex_shrink=0), align_items="center", justify_content="center", **placed)


# The tag.


def tag_print(piece: str, tag: Tag, words: tuple[str, ...], small: bool = False) -> list[Element]:
    """A patch round the eyelet, and lines to write on, which are as long as there is room."""
    near, far = tag.stands + 8, 4
    lines = [row(text(word, font_size=8, letter_spacing=0.6, font_weight=600, width=26, flex_shrink=0),
                 box(flex_grow=1, height=1, background="#4b301899"), align_items="flex-end", gap=4) for word in words]
    sides = {"left": far * UNIT, "right": near * UNIT} if tag.right else {"left": near * UNIT, "right": far * UNIT}
    patch = box(position="absolute", width=13.6 * UNIT, height=13.6 * UNIT, top="50%", translate_y="-50%", background=paper("#a9743f"),
                border_radius=7 * UNIT, border="0.6px solid #4b301866", **{"right" if tag.right else "left": (tag.stands - 6.8) * UNIT})
    heading = row(text("HALDEN LIGHT RAILWAY", font_size=8.5 if small else 10.5, letter_spacing=0.8, font_weight=700, white_space="nowrap"),
                  text(piece, font_size=8.5 if small else 10.5, font_weight=700), justify_content="space-between")
    body = [heading] if small else [heading, text("LUGGAGE", font_family=SERIF, font_size=34, font_weight=700, line_height=1, letter_spacing=2)]
    return [patch, *eyelet(tag), box(*body, box(*lines, flex_grow=1, justify_content="space-evenly"), position="absolute", top=3.4 * UNIT, bottom=2.6 * UNIT, **sides)]


def eyelet(tag: Tag) -> list[Element]:
    """A brass ring pressed into the hole of a tag. What is seen through it is the mat."""
    wide, end = 1.6 * tag.eyelet * UNIT, "right" if tag.right else "left"
    place = {"position": "absolute", "width": wide, "height": wide, "top": "50%", "translate_y": "-50%", end: tag.stands * UNIT - wide / 2}
    ring = paths.subtract(Path.circle(0, 0, 1), Path.circle(0, 0, 1 / 1.6))
    return [box(**place, border_radius=wide / 2, background=MAT),
            box(**place, border_shape=ring, stroke="#4b301899", stroke_width=0.8,
                background="conic-gradient(from 300deg, #fff3bd, #c79a35 25%, #6f4a10 45%, #a97b25 62%, #f3d67e 85%, #fff3bd)")]


# The label.


def bowed(width: float, height: float) -> Path:
    """A panel whose long sides swell. How far they do is a share of its length, so it is one bow at every size."""
    bow, made = 0.055 * width, Path()
    made.move_to(0, bow)
    made.quadratic_curve_to(width / 2, -bow, width, bow)
    made.line_to(width, height - bow)
    made.quadratic_curve_to(width / 2, height + bow, 0, height - bow)
    made.close()
    return made


def label_print() -> list[Element]:
    """Lettering that keeps, and a panel with ruled lines, which gives: there are as many lines as there is room for."""
    def arched(pen: Graphics):
        """Each line runs along the side of the panel that it is beside."""
        pen.no_stroke()
        pen.fill(STRAW)
        for words, size, y, bend in (("HOTEL MERIDIAN", 27, 0.27 * pen.height - 9, -1), ("ORME QUAY", 21, 0.78 * pen.height + 24, 1)):
            line, bow = Path(), 0.055 * 0.86 * pen.width * bend
            line.move_to(0.07 * pen.width, y - bow)
            line.quadratic_curve_to(pen.width / 2, y + bow, 0.93 * pen.width, y - bow)
            pen.text_style(SERIF, size, font_weight=700, letter_spacing=2)
            pen.text_on_path(words, line, "50%", text_anchor="middle")

    def ruled(pen: Graphics):
        pen.stroke("#1d355788")
        pen.stroke_width(0.7)
        pen.no_fill()
        count = max(1, int((pen.height - 22) // 25))
        pen.text_style(GOTHIC, 8, font_weight=600, letter_spacing=0.6)
        for at in range(count):
            y = 14 + (pen.height - 14) * (at + 1) / (count + 1)
            pen.line(16, y, pen.width - 16, y)
            pen.no_stroke()
            pen.fill(NAVY)
            pen.text(("NAME", "ROOM", "TO", "VIA", "DATE")[at % 5], 16, y - 4)
            pen.no_fill()
            pen.stroke("#1d355788")
    return [box(position="absolute", inset=1.5 * UNIT, stroke=STRAW, stroke_width=1.6, border_shape=At(Plate(7.4, "bevel"), UNIT)),
            canvas(arched, position="absolute", inset=0),
            box(canvas(ruled, position="absolute", inset=0), position="absolute", left="7%", right="7%", top="27%", bottom="22%", background=paper(CREAM),
                border_shape=bowed, stroke=STRAW, stroke_width=1.6)]


# The frame, and the man.


def frame_print() -> list[Element]:
    return [image(SEA, position="absolute", inset=gilt.OPENING * UNIT - 1, object_fit="cover", object_position="52% 62%"),
            box(position="absolute", inset=0, background=Framed(FRAME, 96, 8 / UNIT))]


def _porter() -> dict[str, tuple[Path, str]]:
    """A hotel porter in 60 by 120, with a trunk on his shoulder. One part a colour, the lowest first."""
    return {
        "legs": (paths.union(Path.polygon([(21, 76), (31, 76), (30, 114), (22, 114)]), Path.polygon([(31, 76), (41, 76), (40, 114), (32, 114)])), "#1b2538"),
        "shoes": (paths.union(Path.rounded_rect(15, 111, 15, 6, 3), Path.rounded_rect(32, 111, 15, 6, 3)), "#0d0f12"),
        "coat": (Path.from_svg("M20 44 C 24 40 38 40 42 44 L 45 80 L 17 80 Z"), "#2f5140"),
        "arm": (Path.from_svg("M40 45 C 46 46 52 38 53 26 L 47 24 C 46 32 42 36 37 40 Z"), "#264335"),
        "other": (Path.from_svg("M21 45 C 12 50 8 60 10 70 L 16 70 C 16 62 18 58 24 54 Z"), "#264335"),
        "head": (Path.ellipse(29, 30, 8.4, 10), "#d9a27a"),
        "nose": (Path.polygon([(21.5, 28), (17.6, 33), (22, 34)]), "#d9a27a"),
        "cap": (Path.from_svg("M20 24 L 20 15 C 24 12 34 12 38 15 L 38 24 Z"), "#2f5140"),
        "band": (Path.rect(19.4, 21.4, 19.2, 3), "#e4b94f"),
        "trunk": (Path.rounded_rect(8, 0, 50, 15, 2), "#8c5a2b"),
        "straps": (paths.union(Path.rect(18, 0, 3, 15), Path.rect(45, 0, 3, 15)), "#3f2611"),
        "buttons": (paths.union(*(Path.circle(x, y, 1.3) for x in (27, 34) for y in (50, 58, 66, 74))), "#e4b94f"),
        "eye": (Path.circle(24, 28, 1.1), "#1b1b18"),
        "mouth": (Path.ellipse(22.6, 36, 1.7, 1.2), "#5d1f16"),
    }


PORTER = _porter()
LIPS = (14.6, 37)                               # in his own units: before his mouth, just outside the line that he is cut along
STICKER = paths.offset(paths.union(*(part for part, _ in PORTER.values())), 3.4, linejoin="round")


def fragile_print() -> list[Element]:
    """A strip with a hollow at each corner, and a line that keeps its distance from the edge."""
    return [box(position="absolute", inset=1.5 * UNIT, stroke=CREAM, stroke_width=1.2, border_shape=At(Plate(3.4, "scoop", 0), UNIT)),
            row(text("FRAGILE", font_size=29, font_family=SERIF, font_weight=700, letter_spacing=3, line_height=1),
                box(text("THIS SIDE UP", font_size=8.5, letter_spacing=0.7, font_weight=600), text("PIECE 2 OF 3", font_size=8.5, letter_spacing=0.7, font_weight=600), gap=2),
                position="absolute", inset=0, align_items="center", justify_content="center", gap=12, color=CREAM)]


SEAL = shapes.star(26, inner_radius=0.91)


def seal_print() -> list[Element]:
    """A paper seal, which is held to its proportions as its star is, so that its words run round a circle."""
    def drawn(pen: Graphics):
        far = min(pen.width, pen.height) / 2
        pen.translate(pen.width / 2, pen.height / 2)
        pen.no_fill()
        pen.stroke(CREAM)
        pen.stroke_width(1.2)
        for share in (0.85, 0.53):
            pen.circle(0, 0, share * far)
        pen.no_stroke()
        pen.fill(CREAM)
        for words, size, share, turn in (("HOTEL MERIDIAN", 0.165, 0.63, -1), ("PORTER", 0.165, 0.755, 1)):
            reach, line = share * far, Path()
            line.extend(Path.from_svg(f"M {-reach} 0 A {reach} {reach} 0 0 {1 if turn < 0 else 0} {reach} 0"))
            pen.text_style(GOTHIC, size * far, font_weight=700, letter_spacing=0.02 * far)
            pen.text_on_path(words, line, "50%", text_anchor="middle")
        pen.text_style(SERIF, 0.52 * far, font_weight=700)
        pen.text_align("center", "middle")
        pen.text("35", 0, 0)
    return [canvas(drawn, position="absolute", inset=0)]


def porter_print() -> list[Element]:
    """He is drawn in units of his own, and is as large as his box lets the whole of him be."""
    def drawn(pen: Graphics):
        left, top, wide, high = STICKER.bounds()
        share = min(pen.width / wide, pen.height / high)
        pen.translate((pen.width - wide * share) / 2, (pen.height - high * share) / 2)
        pen.scale(share)
        pen.translate(-left, -top)
        pen.no_stroke()
        for part, color in PORTER.values():
            pen.fill(color)
            pen.path(part)
    return [canvas(drawn, position="absolute", inset=0)]
