"""What one letter is: the pieces a text comes apart into, in the cases where that is not one for each character."""

from sigil import Graphics, glyphs, kit, motion, text
from sigil.elements import canvas
from sigil.glyphs import Move
from sigil.signals import Readable

from moving_type.drawing import ASH, FACE, INK, RATE, RULE, filled, looped, said, stroked

WIDE, HIGH, LIFT = 210, 128, 14
ROUND = 50
ASTRONAUT = "\U0001f469\u200d\U0001f680"

CASES = [
    ("A ligature", "office", dict(font_family="Hoefler Text, Baskerville, serif", font_weight=400), "ffi is one shape and goes as one. A setting takes it apart."),
    ("A letter and its marks", "Vie\u0323\u0302t", {}, "ệ is written in three, and goes as one."),
    ("Joined letters", "السلام", dict(font_family="Geeza Pro, 'Noto Sans Arabic', sans-serif", font_weight=400), "They take turns from the right, come apart, and are joined again at rest."),
    ("A close pair", "AVATAR", {}, "The rooms overlap where letters are drawn together. Each turns about the middle of its own."),
    ("A picture", f"go {ASTRONAUT}!", {}, f"{len(ASTRONAUT)} of them are one astronaut: a woman, a joiner and a rocket. It takes no colour but a tint."),
    ("A hidden hyphen", "air\u00adship", {}, "A soft hyphen shows nothing and takes a turn all the same: the word waits for it."),
]


def case(words: str, style: dict, frame: Readable[int]):
    line = text.layout(words, font_size=52, **FACE | style)
    parts = glyphs.split(line)

    def draw(pen: Graphics):
        lifted = motion.sine(frame() / RATE, 0, 1, period=ROUND / RATE, phase=-0.25)
        left, top = (WIDE - line.width) / 2, 50 - line.height / 2
        for piece in parts:
            room = piece.bounds
            stroked(pen, RULE, 1)
            pen.rect(left + room.x, 21, max(room.width, 0.5), 66)
        for piece in parts:
            up = piece.index % 2
            filled(pen, INK)
            piece.draw(pen, left, top, Move((0, -LIFT * lifted * up)))
            empty = piece.bounds.width < 1
            said(pen, piece.index, left + piece.bounds.center.x, 101 if not empty else 114, 9.5, INK if up else ASH, 700 if up else 400, "center")
    count = f"{len(''.join(words.split()))} characters, {len(parts)} pieces."
    return canvas(draw, width=WIDE, height=HIGH), count


def section(film: Readable[int]):
    frame = looped(film, ROUND, ROUND // 2)

    def shown(name: str, words: str, style: dict, caption: str):
        drawn, count = case(words, style, frame)
        return kit.figure(kit.well(drawn, height=HIGH, padding=0), label=name, caption=f"{count} {caption}")
    return kit.section(
        "What one letter is", kit.comparison(shown(*each) for each in CASES),
        index=7, note="Each text in its pieces, with the room each has. Every other one is lifted.", code="glyphs.split(layout)")
