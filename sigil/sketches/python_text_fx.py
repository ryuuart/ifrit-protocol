"""Text effects: a title that decodes letter by letter, a word that flashes
and settles to its ink, a line sung across by a tint, a sequence that drops
each letter in and then squashes it, and a wave that never stops rolling.

EDIT THESE FIRST
  CYCLE — seconds before each one-shot effect plays again.
  FLASH, PHOSPHOR, SUNG, ACCENT — the colours the letters pass through.
  FLARE, SQUASH — what a letter does over its own beat, by the beat's seconds.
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
FLARE = motion.keyframes([(0, (0, 0, 1)), (0.27, (1, -6, 1)), (0.9, (1, 0, 0))], "quad-out")
# How wide and how high a letter is and how much of the accent is on it, once it has dropped.
SQUASH = motion.keyframes([(0.5, (1, 1, 0)), (0.5 + 0.5 / 3, (1.3, 0.7, 1)), (0.5 + 1 / 3, (0.9, 1.12, 0)),
                           (1, (1, 1, 0))], "quad-in-out")


def multiply(one: str, other: str) -> tuple[float, ...]:
    return tuple(a * b for a, b in zip(color.rgba(one), color.rgba(other)))


def screen(one: str, other: str) -> tuple[float, ...]:
    return tuple(1 - (1 - a) * (1 - b) for a, b in zip(color.rgba(one), color.rgba(other)))


def since(time: float, piece: Piece, opens: float, closes: float, each: float, duration: float) -> float:
    """Seconds into a piece's beat. The beats, ``each`` after the one before,
    all play between two shares of the cycle, however long they last."""
    played = motion.clamp((time / CYCLE % 1 - opens) / (closes - opens))
    return played * (duration + each * (piece.count - 1)) - each * piece.index


def lettering(content: str, draw, by: str = "glyphs", **style) -> Element:
    """A line of text as an element, each piece of it drawn by ``draw(graphics, piece)``."""
    line = typeset.layout(content, **style)

    def paint(graphics):
        for piece in glyphs.split(line, by):
            draw(graphics, piece)
    return canvas(paint, width=ceil(line.width), height=ceil(line.height))


def title(time: float) -> Element:
    def draw(graphics, piece):
        beat = since(time, piece, 0, 0.55, 0.06, 0.7) / 0.7
        if beat <= 0:
            return
        letter = piece.layout.text[piece.glyphs[0].character]
        if beat < motion.random(piece.index, 0.35, 0.95, seed="settles"):
            letter = motion.random_item(int(beat * 16) * piece.count + piece.index, CIPHER)
        graphics.fill(INK)
        graphics.text(typeset.layout(letter, size=64, family=MONO), piece.box.x, piece.glyphs[0].y)
    return lettering("SIGIL DECODES", draw, size=64, family=MONO, letter_spacing=6)


def flash(time: float) -> Element:
    def draw(graphics, piece):
        opacity, lift, glow = FLARE(since(time, piece, 0.1, 0.75, 0.08, 0.9))
        piece.draw(graphics, move=Move((0, lift), opacity=opacity),
                   paint=color.mix(PHOSPHOR, screen(PHOSPHOR, FLASH), glow, "srgb"))
    return lettering("PHOSPHOR", draw, size=72, family=MONO, letter_spacing=4)


def sung(time: float) -> Element:
    def draw(graphics, piece):
        lit = motion.smoothstep(0, 0.5, since(time, piece, 0.05, 0.8, 0.35, 0.5))
        piece.draw(graphics, paint=color.mix(PALE, SUNG, lit, "srgb"))
    return lettering("every word catches its colour", draw, "words", size=30)


def sequence(time: float) -> Element:
    def draw(graphics, piece):
        beat = since(time, piece, 0, 0.7, 0.07, 1)
        wide, high, accent = SQUASH(beat)
        # The squash is about the baseline, so the letter's foot stays down.
        foot = (1 - high) * (piece.glyphs[0].y - piece.box.center.y)
        drop = glyphs.enter(0, beat, Move((0, 36)), duration=0.5)
        piece.draw(graphics, move=drop + Move((0, foot), scale=(wide, high)),
                   paint=color.mix(INK, multiply(INK, ACCENT), accent, "srgb"))
    return lettering("FIRST, THEN", draw, size=52, family=MONO)


def wave(time: float) -> Element:
    def draw(graphics, piece):
        swing = glyphs.wave(piece.index, time, Move((0, 0.14 * 40)), each=0.45 / tau * 1.6, period=1.6)
        piece.draw(graphics, move=swing, paint=INK)
    return lettering("the wave keeps rolling", draw, size=40)


def panel(caption: str, content: Element) -> Element:
    return box(text(caption, size=12, letter_spacing=2, ink=QUIET, family=MONO), content,
               justify_content="center", flex_grow=1, gap=14, padding=(22, 26), border_radius=10, fill=PANEL)


@sketch(size=(1280, 720), capture_at=1.2)
class TextEffects:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=(36, 48), gap=20, fill=GROUND)

    def draw(self):
        time = self.context.clock.time
        self.tree.render([
            text("Text effects", size=20, ink=QUIET, family=MONO),
            box(height=1, fill=RULE),
            row(
                box(panel("SCRAMBLE · HOLD", title(time)),
                    panel("TWEEN · STOPS NAMING var(--flash)", flash(time)),
                    gap=20, width=700),
                box(panel("TINT · BY WORD", sung(time)),
                    panel("SEQUENCE · ENTER, THEN SQUASH", sequence(time)),
                    panel("WAVE LOOP", wave(time)),
                    gap=20, flex_grow=1),
                gap=24, flex_grow=1),
        ])
        return self.tree
