"""Text that knows its shape: a column that flows round a drifting disc,
a line that rides the disc's rim, and a title drawn on stroke by stroke.

The body is set again every frame into what the disc leaves of the
column, so the lines part and close as it passes. The rim text is one
layout placed along a path. The title is set once: its words arrive one
after another, each as the outlines of its letters, stroked on little by
little and then filled.

EDIT THESE FIRST
  BODY, RIM, TITLE — what is written.
  RADIUS, MARGIN — the disc, and how far text stands off it.
  drift() — where the disc is at a time.
"""

from math import cos, sin, tau

from sigil import Path, Transform, color, kit, motion, sketch
from sigil import text as typesetting

WIDTH, HEIGHT = 960, 600
COLUMN = (72, 168, 816, 392)
RADIUS, MARGIN = 92, 14

TITLE = "A line is not a rectangle"
RIM = "round and round and round and round · "
BODY = (
    "A column of text is usually a box, and every line in it is as wide as the box. "
    "Nothing about setting type requires that. Ask, one band at a time going down the page, "
    "which stretches of the band are free, and put a line in each: now the same paragraph "
    "fills a column, parts round a picture standing in the middle of it, or pours down a "
    "shape of your own. The disc here drifts, and the paragraph is set again every frame "
    "into whatever the disc leaves. The words on either side of it are the same words; only "
    "the stretches changed. Round the rim runs a second line, placed along a path and turned "
    "to it glyph by glyph, and above, the title is not text at all any more but the outlines "
    "of its letters, which is what lets a stroke draw them on before the fill arrives. "
    "Each of these is the same layout seen a different way: as lines, as glyphs with a word "
    "and a cluster to their name, as places a caller chose, and as curves."
)

HYPHENATED = typesetting.hyphenate(BODY)


def drift(time: float) -> tuple[float, float]:
    """The middle of the disc, in the column's own coordinates."""
    left, top, width, height = COLUMN
    return (width / 2 + 250 * sin(time * 0.45), height / 2 - 30 + 86 * cos(time * 0.6))


@sketch(size=(WIDTH, HEIGHT), capture_at=2.4)
class TextFlow:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        time = self.context.clock.time
        left, top, width, height = COLUMN
        x, y = drift(time)

        # The title: one layout, its words arriving in turn as outlines.
        canvas.text_font(kit.SANS, 58)
        canvas.text_style(font_weight=650, letter_spacing=-1.2)
        title = canvas.text_layout(TITLE)
        for index, word in enumerate(title.words):
            since = time - motion.stagger(index, "140ms", 0.15)
            if since <= 0:
                continue
            for glyph in word:
                if glyph.advance <= 0:
                    continue
                try:
                    outline = title.outline(glyph)
                except ValueError:
                    continue
                drawn = motion.clamp(since / 0.7)
                with canvas.state():
                    canvas.translate(left + glyph.x, 64 + glyph.y - title.baseline + 58)
                    canvas.no_fill()
                    canvas.stroke(kit.PALETTE.warm)
                    canvas.stroke_width(1.4)
                    length = outline.length()
                    canvas.stroke_dasharray([length * drawn, length], 0)
                    canvas.path(outline)
                    canvas.stroke_dasharray(None)
                    canvas.no_stroke()
                    canvas.fill(color.with_alpha(kit.PALETTE.foreground, motion.clamp((since - 0.45) / 0.5)))
                    canvas.path(outline)

        # The body: set into the column with the disc cut out of it.
        disc = Path.circle(x, y, RADIUS)
        flow = typesetting.Flow(width, height).exclude(disc, MARGIN)
        canvas.text_font(kit.SANS, 17)
        canvas.text_style(font_weight=400, letter_spacing=0, line_height=1.42)
        body = canvas.text_layout(HYPHENATED, flow=flow)
        canvas.fill(kit.PALETTE.ash)
        canvas.text_align("left", "top")
        with canvas.state():
            canvas.translate(left, top)
            canvas.text(body, 0, 0)

            # The disc, and the line that rides its rim.
            canvas.fill(kit.PALETTE.cell)
            canvas.stroke(kit.PALETTE.rule)
            canvas.stroke_width(1)
            canvas.path(disc)
            canvas.no_stroke()
            canvas.text_font(kit.SANS, 13)
            canvas.text_style(font_weight=600, letter_spacing=1.6, line_height=None)
            canvas.fill(kit.PALETTE.cool)
            rim = Path.circle(x, y, RADIUS - 20).transformed(
                (Transform.translate(x, y) @ Transform.rotate(-tau / 4) @ Transform.translate(-x, -y)).coefficients)
            canvas.text_along(RIM, rim, start=time * 22)
