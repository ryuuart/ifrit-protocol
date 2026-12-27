"""The moves and the orders: how far a letter is from rest, and whose turn it is. Either is one word, and any goes with any."""

from functools import cache
from typing import Any, NamedTuple

from sigil import Graphics, color, kit, motion
from sigil.glyphs import Move, Piece, enter, jitter

from moving_type.drawing import INK, RATE, RED, RULE, filled, lettering, letters

WORDS, BROKEN = "a trip in my airship", "a trip in\nmy airship"
SIZE = 25
SPREAD, LASTS = 0.6, 14 / RATE                      # seconds from the first letter setting out to the last, and that one letter takes
CIPHER = "abcdefghijklmnopqrstuvwxyz"

SQUASHED = motion.keyframes([(0, (1, 1)), (0.3, (1.3, 0.7)), (0.55, (0.85, 1.15)), (0.8, (1.04, 0.97)), (1, (1, 1))], "ease-in-out")
# How opaque a letter is, how far it is lifted, and how much of the flash is on it.
FLASHED = motion.keyframes([(0, (0, 0, 1)), (0.3, (1, -6, 1)), (1, (1, 0, 0))], "quad-out")


class Turn(NamedTuple):
    """A letter's turn: the letter, the time since the first of its text set out, and the words that say when this one does.

    ``enter`` and ``stagger`` take those words and keep none of them, so
    they are held here, and how far a letter is through its turn, which
    neither answers, is worked out from them.
    """

    piece: Piece
    time: float
    order: dict[str, Any]

    def enter(self, start: Move = Move((0, 20)), **how) -> Move:
        return enter(time=self.time, start=start, **{"duration": LASTS} | self.order | how)

    @property
    def share(self) -> float:
        return motion.clamp((self.time - motion.stagger(**self.order)) / LASTS)

    def chance(self) -> str:
        """The letter, or while it has not settled one drawn by chance: by a share of its turn that is its own."""
        letter = self.piece.layout.text[self.piece.glyphs[0].character]
        if self.share >= motion.random(self.piece.index, 0.4, 0.95, seed="settles"):
            return letter
        return motion.random_item((self.piece.index, motion.step_index(self.time, frequency=RATE)), as_wide(letter))


@cache
def as_wide(letter: str) -> tuple[str, ...]:
    """The six letters nearest to one in width, itself not among them, so that chance puts no m where an i will stand."""
    width = lambda each: lettering(each, SIZE).width
    return tuple(sorted(set(CIPHER) - {letter}, key=lambda each: (abs(width(each) - width(letter)), each))[:6])


# What a letter is drawn with. An outline drawn on and a letter drawn by chance are words of this sheet, for ``posed`` below.
MOVES = {
    "Rise": lambda turn: turn.enter(Move((0, 20))),
    "Slide": lambda turn: turn.enter(Move((-26, 0)), easing="cubic-out"),
    "Pop": lambda turn: turn.enter(Move(scale=0.2), easing="back-out"),
    "Spin": lambda turn: turn.enter(Move((0, 10), rotate="-90deg"), easing="cubic-out"),
    "Scatter": lambda turn: turn.enter(jitter(turn.piece.index, 0, Move((22, 22), rotate=1)), easing="cubic-out"),
    "Squash": lambda turn: dict(move=turn.enter(Move()) + Move(scale=SQUASHED(turn.share)), transform_origin="baseline"),
    "Type on": lambda turn: Move(opacity=float(turn.share >= 0.5)),
    "Tint": lambda turn: dict(fill=RULE, tint=color.mix("white", INK, turn.share)),
    "Flash": lambda turn: flashed(*FLASHED(turn.share)),
    "Decode": lambda turn: dict(move=turn.enter(Move(), fade=0.01), letter=turn.chance()),
    "Draw on": lambda turn: dict(outline=turn.share),
    "Thicken": lambda turn: dict(font_variation_settings=f'"GRAD" {400 + 500 * turn.share:.0f}'),
}
CARRY = tuple(MOVES)[:6]

# The first six of the song's cues for these words, its beats brought to the time all the orders have.
CUES = [SPREAD * beats / 7 for beats in (0, 1, 2, 3, 4, 7)]


def syllable(piece: Piece) -> int:
    """Which syllable a letter is of: the last word has two."""
    return piece.word + (piece.word == 4 and piece.index_in_word >= 3)


ORDERS = {
    "First": lambda piece: dict(index=piece.index, total=SPREAD, count=piece.count),
    "Last": lambda piece: dict(index=piece.index, total=SPREAD, count=piece.count, origin="last"),
    "Centre": lambda piece: dict(index=piece.index, total=SPREAD, count=piece.count, origin="center"),
    "Edges": lambda piece: dict(index=piece.index, total=SPREAD, count=piece.count, origin="edges"),
    "By word": lambda piece: dict(index=piece.word, total=SPREAD, count=5),
    "By line": lambda piece: dict(index=int(piece.word > 2), total=SPREAD, count=2),
    "Eased": lambda piece: dict(index=piece.index, each=EASED),
    "By cues": lambda piece: dict(index=syllable(piece), each=CUES),
}
EASED = [SPREAD * motion.ease("quad-in")(index / 15) for index in range(16)]


def flashed(opacity: float, lift: float, glow: float) -> dict:
    return dict(move=Move((0, lift), opacity=opacity), fill=color.blend(INK, color.with_alpha(RED, glow), "screen"))


def pieces(words: str, move: str) -> tuple[Piece, ...]:
    """The letters of a text, for a move: only a variable face can be thickened."""
    face = dict(font_family=".SF NS, SF Pro, Helvetica Neue", font_weight=400, letter_spacing=0.5) if move == "Thicken" else {}
    return letters(words, SIZE, line_height="27px", **face)


def posed(pen: Graphics, turn: Turn, answered: Move | dict, x: float = 0, y: float = 0, **over):
    """Draws a letter as a move answered it."""
    said = dict(move=answered) if isinstance(answered, Move) else dict(answered)
    letter, share = said.pop("letter", None), said.pop("outline", None)
    piece, glyph = turn.piece, turn.piece.glyphs[0]
    if share is not None:
        drawn_on(pen, piece, share, x, y, over.get("line", 1))
    elif letter is not None and letter != piece.layout.text[glyph.character]:
        # A letter by chance is a text of its own, set where the true one stands and as if it were as wide.
        if said["move"].opacity > 0:
            other = letters(letter, SIZE, line_height="27px")[0]
            filled(pen, INK)
            pen.glyphs(other.layout, other.placed(), x + piece.bounds.center.x - other.bounds.width / 2,
                       y + piece.bounds.y - other.bounds.y)
    else:
        filled(pen, INK)
        piece.draw(pen, x, y, **{"transform_origin": "center", **said})


def drawn_on(pen: Graphics, piece: Piece, share: float, x: float, y: float, line: float = 1):
    """A letter by its outline, then filled. Each of its contours is a line of its own: all set out at once, and the longest is done last."""
    glyph = piece.glyphs[0]
    contours = piece.layout.outline(glyph).subpaths()
    longest = max(contour.length() for contour in contours)
    drawn = min(share / 0.8, 1) * longest
    if share <= 0:
        return
    inked = motion.clamp((share - 0.8) / 0.2)
    filled(pen, INK)
    piece.draw(pen, x, y, Move(opacity=inked))
    if inked == 1:
        return
    with pen.state():
        pen.translate(x + glyph.x, y + glyph.y)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(line * (1 - 0.7 * inked))
        for contour in contours:
            pen.stroke_dasharray([drawn, longest], 0)
            pen.path(contour)
        pen.stroke_dasharray(None)


def move_words(name: str) -> str:
    return kit.source(MOVES[name]).replace("turn.enter", "enter")


def order_words(name: str) -> str:
    return kit.source(ORDERS[name]).removeprefix("dict(").removesuffix(")").replace("SPREAD", f"{SPREAD}")
