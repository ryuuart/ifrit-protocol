"""Letters that arrive one at a time: text set once, then drawn glyph by glyph.

The line is laid out as a whole, so every letter knows its place; each
glyph is then drawn on its own, dropped in on a spring with a delay that
grows along the line.

EDIT THESE FIRST
  LINE — what is written.
  EACH — the delay between one letter and the next.
"""

from sigil import Transform, color, kit, motion, sketch

LINE = "Each letter lands on a spring."
EACH = "45ms"


@sketch(size=(720, 300), capture_at=1.2)
class Letters:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        time = self.context.clock.time
        canvas.text_font(kit.SANS, 44)
        canvas.text_style(font_weight=600, letter_spacing=-0.5)
        line = canvas.text_layout(LINE)
        left = (canvas.width - line.width) / 2
        top = (canvas.height - line.height) / 2
        for glyph in line.glyphs:
            since = time - motion.stagger(glyph.character, EACH, 0.1)
            drop = motion.spring(since, -60.0, 0.0, stiffness=260, damping=14)
            shown = motion.clamp(since / 0.15)
            tint = color.mix(kit.PALETTE.warm, kit.PALETTE.foreground, motion.clamp(since / 0.6))
            canvas.glyph(line, glyph, left, top + drop, Transform.rotate(drop * 0.004),
                         paint=color.with_alpha(tint, shown))
