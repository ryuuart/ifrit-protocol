"""Pages placed on a canvas, and one more repeated along a line as the tip of a brush.

Each card is an ordinary page of elements, laid out and typeset at its
own size. The canvas draws it as it draws any picture, under whatever
placement is in force, so a card can be moved and turned like a shape.
The row under the cards is one small page stamped along a line, pressed
harder in the middle of the stroke than at its ends.

EDIT THESE FIRST
  CARDS — each card's heading and colour.
  card(), mark() — the trees the canvas places.
  SPACING, TIP — how far apart the tip lands and how wide it is at full pressure.
  PRESSURE — how hard the stroke presses at its start, its middle and its end.
"""

from sigil import Graphics, kit, motion, sketch
from sigil.page import Element, Page, column, h2, row, text

CARDS = [
    ("One tree", "#356c69"),
    ("Another", "#536b9c"),
    ("Transformed", "#aa674e"),
]
CARD = (200, 130)
MARK = (64, 36)
STROKE = ((70, 302), (670, 302))
SPACING = 92
TIP = 78
PRESSURE = (0.72, 1.05, 0.54)


def card(label: str, accent: str) -> Element:
    return column(
        text("PAGE", font_size=11, letter_spacing=0.5, color=kit.PALETTE.foreground),
        h2(label, font_size=22),
        text("Layout + type + paint", font_size=11),
        gap=8, padding=18, width=CARD[0], height=CARD[1], border_radius=12,
        background=accent, color="#ffffff",
    )


def mark() -> Element:
    return row(
        text("Aa", font_size=18),
        text("01", font_size=10),
        gap=4, padding=6, width=MARK[0], height=MARK[1], border_radius=6, line_height=1.2,
        letter_spacing=0.5, background=kit.PALETTE.figure, color=kit.PALETTE.background,
    )


def pictured(tree: Element, size: tuple[float, float]):
    """A tree laid out on a page of its own size, as a picture a graphics can draw."""
    return Page(*size, stylesheet=kit.page_stylesheet(spacious=False)).picture(tree)


@sketch(size=(740, 370), capture_at=0.0)
class PageStamps:
    def setup(self) -> None:
        # Nothing on the cards or the tip moves, so each is laid out once.
        self.cards = [pictured(card(label, accent), CARD) for label, accent in CARDS]
        self.tip = pictured(mark(), MARK)

    def stamp(self, canvas: Graphics, x: float, y: float, pressure: float) -> None:
        """The tip centred on a point of the stroke, as wide as the pressure makes it."""
        with canvas.state():
            canvas.translate(x, y)
            canvas.scale(TIP * pressure / MARK[0])
            canvas.draw(self.tip, -MARK[0] / 2, -MARK[1] / 2)

    def draw(self) -> None:
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        canvas.no_stroke()
        canvas.fill(kit.PALETTE.foreground)
        canvas.text_font(kit.SANS, 22)
        canvas.text_style(font_weight=600, letter_spacing=-0.2)
        canvas.text("Pages placed by a drawing", 28, 34)

        for index, picture in enumerate(self.cards):
            with canvas.state():
                canvas.translate(30 + index * 237, 65)
                canvas.rotate((index - 1) * 0.04)
                canvas.draw(picture)

        canvas.fill(kit.PALETTE.ash)
        canvas.text_font(kit.SANS, 11)
        canvas.text_style(font_weight=400, letter_spacing=0)
        canvas.text("The same bridge inside a custom brush tip", 28, 242)

        (x0, y0), (x1, y1) = STROKE
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        pressure = motion.keyframes(list(zip((0.0, 0.5, 1.0), PRESSURE)))
        for step in range(int(length // SPACING) + 1):
            along = step * SPACING / length
            self.stamp(canvas, motion.lerp(x0, x1, along), motion.lerp(y0, y1, along), pressure(along))
