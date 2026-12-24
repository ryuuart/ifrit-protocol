"""One line of text for each move of `sigil.glyphs`, over the call that makes it.

A line is set once and split into glyphs, or into words; each piece is
then drawn moved as its index and the time say. The picture is taken with
every line in mid-flight, and a running sketch plays them again and again.

EDIT THESE FIRST
  MOVES — what each line says and how its pieces move, shown as written.
  AGAIN — how many seconds there are before every line starts again.
"""

from sigil import color, glyphs, kit, motion, sketch, text
from sigil.glyphs import Move, enter, jitter, wave

PALETTE = kit.PALETTE
AGAIN = 2.4

SQUASH = motion.keyframes([(0, (1, 1)), (0.3, (1.3, 0.7)), (0.5, (0.85, 1.15)), (0.8, (1, 1))], "ease-in-out")

MOVES = [
    ("Rise into place", "characters", lambda index, count, time: enter(index, time)),
    ("Word after word", "words",
     lambda index, count, time: enter(index, time, Move((-32, 0)), each=0.15, easing="cubic-out")),
    ("Pop past full size", "characters", lambda index, count,
     time: enter(index, time, Move(scale=0.2), easing="back-out")),
    ("Gather from anywhere", "characters",
     lambda index, count, time: enter(index, time, jitter(index, 0, Move((32, 32), rotate=1)), easing="cubic-out")),
    ("Meet in the middle", "characters",
     lambda index, count, time: enter(min(index, count - 1 - index), time, each="60ms")),
    ("Typed letter by letter", "characters", lambda index, count, time: enter(index, time, each="45ms", duration=0)),
    ("A wave runs along", "characters", lambda index, count, time: wave(index, time)),
    ("Nothing holds still", "characters", lambda index, count, time: jitter(index, time)),
    ("Rises as it waves", "characters", lambda index, count, time: enter(index, time) + wave(index, time)),
    ("Squash and stretch", "characters", lambda index, count, time: Move(scale=SQUASH(time - 0.03 * index))),
]

COLUMNS = 2
LEFT, TOP, ACROSS, DOWN = 44, 84, 584, 104


@sketch(size=(1200, 736), capture_at=0.42)
class GlyphEffects:
    def setup(self):
        self.tinted = text.layout("Lit word by word", font_family=kit.SANS, font_size=36, font_weight=600)
        self.lines = [text.layout(line, font_family=kit.SANS, font_size=36, font_weight=600) for line, _, _ in MOVES]

    def draw(self):
        canvas = self.context.canvas
        canvas.clear(PALETTE.background)
        time = self.context.clock.time % AGAIN
        canvas.fill(PALETTE.foreground)
        canvas.text_style(kit.SANS, 18)
        canvas.text("Glyph effects", LEFT, 48)

        for place, (line, (_, by, move)) in enumerate(zip(self.lines, MOVES)):
            x, y = self.corner(place)
            canvas.fill(PALETTE.figure)
            for piece in glyphs.split(line, by):
                piece.draw(canvas, x, y, move(piece.index, piece.count, time))
            self.label(kit.source(move), x, y)

        # Two that are not moves: a colour that arrives in turn, and text that settles.
        x, y = self.corner(len(MOVES))
        for piece in glyphs.split(self.tinted, "words"):
            lit = motion.tween(time, 0, 1, 0.3, motion.stagger(piece.index, 0.2))
            piece.draw(canvas, x, y, fill=color.mix(PALETTE.rule, PALETTE.warm, lit))
        self.label("draw(..., paint=mix(rule, warm, lit))", x, y)

        x, y = self.corner(len(MOVES) + 1)
        canvas.fill(PALETTE.figure)
        canvas.text(text.layout(glyphs.scramble("ACCESS GRANTED", time, duration=0.2), font_family=kit.MONO,
                                font_size=34),
                    x, y + 34)
        self.label('scramble("ACCESS GRANTED", time, duration=0.2)', x, y)

    def corner(self, place: int) -> tuple[float, float]:
        return LEFT + place % COLUMNS * ACROSS, TOP + place // COLUMNS * DOWN

    def label(self, call: str, x: float, y: float) -> None:
        canvas = self.context.canvas
        canvas.fill(PALETTE.ash)
        canvas.text_style(kit.MONO, 10.5)
        canvas.text(call, x, y + 66)
