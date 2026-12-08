"""Letters that arrive one at a time: text set once, then drawn glyph by glyph.

The line is laid out as a whole, so every letter knows its place; each
glyph is then drawn on its own, dropped in on a spring with a delay that
grows along the line.

EDIT THESE FIRST
  LINE — what is written.
  EACH — the delay between one letter and the next.
"""

from sigil import Pen, Transform, color, kit, motion, sketch

LINE = "Each letter lands on a spring."
EACH = "45ms"


@sketch(size=(720, 300), capture_at=1.2, background=kit.PALETTE.ground)
def letters(pen: Pen) -> None:
    pen.text_font(kit.SANS, 44)
    pen.text_style(weight=600, letter_spacing=-0.5)
    line = pen.text_layout(LINE)
    left = (pen.width - line.width) / 2
    top = (pen.height - line.height) / 2
    for glyph in line.glyphs:
        since = pen.time - motion.stagger(glyph.character, EACH, 0.1)
        drop = motion.spring(since, -60.0, 0.0, stiffness=260, damping=14)
        shown = motion.clamp(since / 0.15)
        tint = color.mix(kit.PALETTE.warm, kit.PALETTE.ink, motion.clamp(since / 0.6))
        pen.glyph(line, glyph, left, top + drop, Transform.rotate(drop * 0.004),
                  paint=color.with_alpha(tint, shown))
