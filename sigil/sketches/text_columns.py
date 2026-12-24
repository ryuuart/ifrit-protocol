"""One text through three columns: a heading balanced over its lines, a
body that runs from the foot of each column to the head of the next and
parts round a ring that crosses two of them, and an ellipsis where the
page ends before the text does.

Everything here is one call each: the heading is set with
``text_wrap="balance"``, the body into ``Flow.columns`` with the ring excluded
in the page's own coordinates, hyphenated, its paragraphs indented, and
cut with ``text_overflow``.

EDIT THESE FIRST
  HEADING, BODY — what is written.
  COLUMNS, GAP — how many columns, and the gutter between them.
  ring() — where the ring is at a time, and how large.
"""

from math import sin

from sigil import Path, kit, sketch
from sigil import text as typesetting

WIDTH, HEIGHT = 960, 600
PAGE = (64, 176, 832, 304)
COLUMNS, GAP = 3, 28

HEADING = "The same paragraph, poured into whatever the page leaves open"
BODY = typesetting.hyphenate(
    "A page is rarely one box. It is columns with a gutter between them, a picture that sits "
    "across two of them, a pull quote set into the margin, and the text is expected to find "
    "its way through all of it without being told twice.\n"
    "The way through is one question asked over and over: here is how far down the text has "
    "come, which stretches are open, and where on the page are they? A column answers with "
    "its width until it runs out of height. Columns in a row answer as the first until it is "
    "full, then as the second from its head. A shape cut out of them shortens the stretches "
    "it crosses, in whichever column it crosses them.\n"
    "Nothing in the paragraph changes for any of this. Its words are shaped once, the lines "
    "are broken into the stretches they are given, a word that must break at a line's end "
    "takes its hyphen with it, and each paragraph opens with its indent wherever its first "
    "line happens to land.\n"
    "When the page ends before the text does, the layout says at which character, so a "
    "second page can take up from there, and the last line gives up just enough of its end "
    "to say that there is more.\n"
    "This last paragraph is here to be cut. It is one paragraph too many for three columns "
    "of this height, which is the whole of its purpose: somewhere inside it the page runs "
    "out, the words after that point are simply not set, and whoever laid the page out is "
    "told where to resume."
)


def ring(time: float) -> tuple[float, float, float]:
    """The middle of the ring in the page's coordinates, and its radius."""
    left, top, width, height = PAGE
    return (width * 0.6 + 120 * sin(time * 0.5), height * 0.5 + 36 * sin(time * 0.8), 72)


@sketch(size=(WIDTH, HEIGHT), capture_at=1.6)
class TextColumns:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        time = self.context.clock.time
        left, top, width, height = PAGE

        canvas.text_font(kit.SANS, 38)
        canvas.text_style(font_weight=650, letter_spacing=-0.8, line_height=1.1)
        canvas.text_align("left", "top")
        canvas.fill(kit.PALETTE.foreground)
        canvas.text(HEADING, left, 52, width * 0.72, text_wrap="balance")

        x, y, radius = ring(time)
        flow = typesetting.Flow.columns(COLUMNS, width, height, GAP).exclude(Path.circle(x, y, radius), 12)

        canvas.text_font(kit.SANS, 15)
        canvas.text_style(font_weight=400, letter_spacing=0, line_height=1.45)
        body = canvas.text_layout(BODY, flow=flow, text_indent=18, text_overflow=" …")
        with canvas.state():
            canvas.translate(left, top)
            canvas.fill(kit.PALETTE.ash)
            canvas.text(body, 0, 0)

            each = (width - GAP * (COLUMNS - 1)) / COLUMNS
            canvas.no_fill()
            canvas.stroke(kit.PALETTE.rule)
            canvas.stroke_weight(1)
            for column in range(1, COLUMNS):
                rule = column * (each + GAP) - GAP / 2
                canvas.line(rule, 0, rule, height)
            canvas.stroke(kit.PALETTE.warm)
            canvas.stroke_weight(2)
            canvas.circle(x, y, radius * 2)
