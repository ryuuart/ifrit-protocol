"""Every move of the library by its call: a line of text for each, over the words that draw it."""

from sigil import color, glyphs, kit, motion
from sigil.elements import box, text
from sigil.glyphs import Move, enter, jitter, wave
from sigil.signals import Readable, computed

from moving_type.drawing import FACE, INK, RATE, looped

ROUND, SHOWN, SIZE = 60, 10, 38
squash = motion.keyframes([(0, (1, 1)), (0.3, (1.3, 0.7)), (0.5, (0.85, 1.15)), (0.8, (1, 1))], "ease-in-out")

CALLS = [
    ("Rise into place", "characters", lambda piece, time: enter(piece.index, time)),
    ("Word after word", "words", lambda piece, time: enter(piece.index, time, Move((-32, 0)), each=0.15, easing="cubic-out")),
    ("Pop past full size", "characters", lambda piece, time: enter(piece.index, time, Move(scale=0.2), easing="back-out")),
    ("Gather from anywhere", "characters", lambda piece, time: enter(piece.index, time, jitter(piece.index, 0, Move((32, 32), rotate=1)))),
    ("Meet in the middle", "characters", lambda piece, time: enter(piece.index, time, each="60ms", count=piece.count, origin="edges")),
    ("Typed letter by letter", "characters", lambda piece, time: enter(piece.index, time, each="45ms", duration=0)),
    ("A wave runs along", "characters", lambda piece, time: wave(piece.index, time)),
    ("Nothing holds still", "characters", lambda piece, time: jitter(piece.index, time)),
    ("Rises as it waves", "characters", lambda piece, time: enter(piece.index, time) + wave(piece.index, time)),
    ("Squash and stretch", "characters", lambda piece, time: dict(move=Move(scale=squash(time - 0.03 * piece.index)), transform_origin="baseline")),
    ("Lit word by word", "words", lambda piece, time: dict(fill=color.mix("silver", "black", motion.tween(time, 0, 1, 0.3, 0.2 * piece.index)))),
]
SETTLING = lambda time: glyphs.scramble("ACCESS GRANTED", time, duration=0.2, settle=(0.35, 0.95))


def section(film: Readable[int]):
    frame = looped(film, ROUND, SHOWN)
    time = computed(lambda: frame() / RATE)

    def shown(words: str, by: str, move):
        call = kit.source(move) if by == "characters" else f'by="{by}", move={kit.source(move)}'
        return box(text(words, by=by, move=lambda piece: move(piece, time()), font_size=SIZE, color=INK, height=66, **FACE), text(call, classes="code"))
    settling = box(text(computed(lambda: SETTLING(time())), font_family=kit.MONO, font_size=34, height=66), text(kit.source(SETTLING), classes="code"))
    return kit.section(
        "Every move by its call", kit.comparison(*(shown(*each) for each in CALLS), settling, columns=3, row_gap=20),
        index=11, note="Each line is a text, and under it is its move. A letter moves by itself unless by= says otherwise. Of these words only squash is the sheet’s own, a table crossed by keyframes.", code="text(…, move=…)")
