"""Text effects: a title that decodes letter by letter, a word that flashes
and settles to its ink, a line sung across by a tint, a sequence that drops
each letter in and then squashes it, and a wave that never stops rolling.

EDIT THESE FIRST
  CYCLE — seconds before each one-shot effect plays again.
  FLASH, PHOSPHOR, SUNG, ACCENT — the colours the letters pass through.
  FLARE, SQUASH — what a letter does over its own beat, by shares of the beat.
"""

from math import ceil, tau

from sigil import color, glyphs, motion, sketch, text as typeset
from sigil.elements import Element, Tree, box, canvas, row, text
from sigil.glyphs import Move, Piece

GROUND = "#0c0f14"
PANEL = "#141922"
RULE = "#262e3b"
INK = "#eef1f5"
QUIET = "#7d8899"
FLASH = "#ffd27a"
PHOSPHOR = "#5ce08a"
SUNG = "#7fe3c4"
PALE = "#39424f"
ACCENT = "#ff7a6b"
MONO = "Menlo, SF Mono, monospace"
CYCLE = 4.0
CIPHER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*+=<>"

# How opaque a letter is, how far it is lifted and how much of the flash is on it.
FLARE = motion.keyframes([(0, (0, 0, 1)), (0.3, (1, -6, 1)), (1, (1, 0, 0))], "quad-out")
# How wide and how high a letter is and how much of the accent is on it, once it has dropped.
SQUASH = motion.keyframes([(0.5, (1, 1, 0)), (0.5 + 0.5 / 3, (1.3, 0.7, 1)), (0.5 + 1 / 3, (0.9, 1.12, 0)),
                           (1, (1, 1, 0))], "quad-in-out")


def through(time: float, piece: Piece, opens: float, closes: float, each: float, duration: float) -> float:
    """How far a piece is through its beat. The beats, ``each`` after the one before,
    all play between two shares of the cycle, however long they last."""
    played = motion.remap(time / CYCLE % 1, opens, closes, 0, 1)
    return motion.beat(played, piece.index, piece.count, each=each, duration=duration)


def title(time: float) -> Element:
    line = typeset.layout("SIGIL DECODES", font_size=64, font_family=MONO, letter_spacing=6)

    def draw(graphics):
        for piece in glyphs.split(line):
            beat = through(time, piece, 0, 0.55, 0.06, 0.7)
            if beat <= 0:
                continue
            letter = line.text[piece.glyphs[0].character]
            if beat < motion.random(piece.index, 0.35, 0.95, seed="settles"):
                letter = motion.random_item(int(beat * 16) * piece.count + piece.index, CIPHER)
            graphics.text(typeset.layout(letter, font_size=64, font_family=MONO), piece.bounds.x, piece.glyphs[0].y)
    return canvas(draw, width=ceil(line.width), height=ceil(line.height))


def flash(time: float) -> Element:
    def shown(piece: Piece) -> dict:
        opacity, lift, glow = FLARE(through(time, piece, 0.1, 0.75, 0.08, 0.9))
        return dict(move=Move((0, lift), opacity=opacity),
                    fill=color.blend(PHOSPHOR, color.with_alpha(FLASH, glow), "screen"))
    return text("PHOSPHOR", move=shown, font_size=72, font_family=MONO, letter_spacing=4)


def sung(time: float) -> Element:
    def lit(piece: Piece) -> dict:
        amount = motion.smoothstep(0, 1, through(time, piece, 0.05, 0.8, 0.35, 0.5))
        return dict(fill=color.mix(PALE, SUNG, amount, "srgb"))
    return text("every word catches its colour", move=lit, by="words", font_size=30)


def sequence(time: float) -> Element:
    def dropped(piece: Piece) -> dict:
        beat = through(time, piece, 0, 0.7, 0.07, 1)
        wide, high, accent = SQUASH(beat)
        return dict(move=glyphs.enter(0, beat, Move((0, 36)), duration=0.5) + Move(scale=(wide, high)),
                    fill=color.blend(INK, color.with_alpha(ACCENT, accent), "multiply"), transform_origin="baseline")
    return text("FIRST, THEN", move=dropped, font_size=52, font_family=MONO)


def wave(time: float) -> Element:
    return text("the wave keeps rolling", font_size=40, move=lambda piece: glyphs.wave(
        piece.index, time, Move((0, 0.14 * 40)), each=0.45 / tau * 1.6, period=1.6))


def panel(caption: str, content: Element) -> Element:
    return box(text(caption, font_size=12, letter_spacing=2, color=QUIET, font_family=MONO), content,
               justify_content="center", flex_grow=1, gap=14, padding=(22, 26), border_radius=10, background=PANEL)


@sketch(size=(1280, 720), capture_at=1.2)
class TextEffects:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=(36, 48), gap=20, background=GROUND, color=INK)

    def draw(self):
        time = self.context.clock.time
        self.tree.render([
            text("Text effects", font_size=20, color=QUIET, font_family=MONO),
            box(height=1, background=RULE),
            row(
                box(panel("SCRAMBLE · HOLD", title(time)),
                    panel("KEYFRAMES · FLASH, THEN INK", flash(time)),
                    gap=20, width=700),
                box(panel("TINT · BY WORD", sung(time)),
                    panel("SEQUENCE · ENTER, THEN SQUASH", sequence(time)),
                    panel("WAVE LOOP", wave(time)),
                    gap=20, flex_grow=1),
                gap=24, flex_grow=1),
        ])
        return self.tree
