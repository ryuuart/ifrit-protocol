"""Words in columns over squares of an em, with the room no character took in pale red and how many ems it is."""

from collections.abc import Callable, Iterator, Sequence
from functools import cache
from itertools import groupby

from sigil import Graphics, glyphs, kit
from sigil.elements import Element, canvas
from sigil.text import TextLayout, layout

FACE = "'Hiragino Mincho ProN', 'Yu Mincho', 'Noto Serif CJK JP', serif"
DOWN = "vertical-rl"
INK, RED, ROSE, HAIR, GREY = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "rule", "ash"))
OPENING, CLOSING = "「『（〔", "」』）〕、。"


def tall(words: str, em: float, **style) -> TextLayout:
    """Words in columns, as Japanese, unless a style says otherwise."""
    return layout(words, **{"font_family": FACE, "font_size": em, "lang": "ja", "writing_mode": DOWN, "line_height": 1.5} | style)


def placed(made: TextLayout, em: float = 1) -> Iterator[tuple[int, int, float, float]]:
    """Each character of columns, those set across together as one: its column, its place in the text, where it starts and how long it is."""
    for piece in glyphs.split(made):
        glyph = piece.glyphs[0]
        # One that a wide reading has opened stands in the middle of its room, and what is laid on its side is drawn from behind its start.
        yield glyph.line, glyph.character, max(piece.bounds.y, glyph.y - made.lines[glyph.line].ascent) / em, piece.bounds.height / em


@cache
def turned(character: str) -> float:
    """How long a letter or a digit laid on its side is, in ems."""
    return tall(character, 100).lines[0].bottom / 100


def own(character: str, long: float) -> float:
    """How much of the room a character was given is its own: a square, or what it is long where it lies on its side."""
    return min(long, turned(character)) if character.isascii() and character.isalnum() and abs(long - 1) > 0.01 else min(long, 1)


def blanks(made: TextLayout, em: float, depth: float | None = None, halves: bool = False) -> list[tuple[int, float, float]]:
    """The room between characters: its column, where it starts and how long it is, in ems.

    With a ``depth`` what is left at the foot of a column is counted too, but for the last. With ``halves`` the blank
    half of a bracket or a stop is room, and without it all of its square is the mark's.
    """
    found = []
    pieces = [(line, made.text[character], start, long) for line, character, start, long in placed(made, em)]
    held = [(line, start + (long - 0.5 if halves and character in OPENING and long > 0.5 else 0),
             start + (0.5 if halves and character in CLOSING else long if halves and character in OPENING else own(character, long)))
            for line, character, start, long in pieces]
    held += [(box.line, box.y / em, (box.y + box.height) / em) for box in made.inline_boxes]
    for line, each in groupby(sorted(held), lambda piece: piece[0]):
        reached = 0.0
        for _, start, end in each:
            found.append((line, reached, start - reached))
            reached = max(reached, end)
        if depth is None or line == len(made.lines) - 1:
            # What a mark at the very end has blank is still room.
            found.append((line, reached, made.lines[line].bottom / em - reached))
        else:
            found.append((line, reached, depth - reached))
    return [piece for piece in found if piece[2] > 0.015]


def squares(words: str | TextLayout, em: float, depth: float | None = None, *, red: str | Callable[[int], bool] = "", halves: bool = False,
            foot: bool = True, said: float = 0.2, inside: Sequence[TextLayout] = (), room: float = 0, **style) -> Element:
    """Words in columns so many ems deep, on their squares; those in ``red`` in that colour.

    A ``foot`` is a heavy line where the column ends. A blank of ``said`` ems or more has its number, ``inside`` is what
    stands in the boxes of the text, and ``room`` is width kept at the right for what stands beside the first column.
    """
    made = words if isinstance(words, TextLayout) else tall(words, em, **({"height": depth * em} if depth else {}) | style)
    long = depth or max(line.bottom for line in made.lines) / em
    lowest = max(long * em + 2, *(line.bottom + 2 for line in made.lines))
    # What stands beside a column widens it to one side alone, so its squares are where its characters are.
    lefts = {index: line.baseline - line.descent for index, line in enumerate(made.lines)}
    beside = bool(made.annotations) or any("text_decoration" in stated or "background" in stated for *_, stated in style.get("spans", ()))
    in_red = red if callable(red) else lambda character: made.text[character] in red

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(HAIR)
        for left in sorted({round(left, 2) for left in lefts.values()}):
            for cell in range(int(long + 0.01)):
                pen.rect(left, cell * em, em, em)
        pen.no_stroke()
        found = blanks(made, em, depth if foot else None, halves)
        pen.fill(ROSE)
        for line, start, gap in found:
            pen.rect(lefts[line], start * em, em, gap * em)
        if foot and depth:
            pen.fill(INK)
            pen.rect(0, depth * em, made.width, 2)
        pen.fill(INK)
        pen.text_align("left", "alphabetic")
        if beside:
            pen.text(made, 0, 0)
        # Where nothing stands beside the text its characters are drawn one by one, each in its own colour.
        pen.glyphs(made, [made.rest(glyph)._replace(fill=RED if in_red(glyph.character) else None)
                          for glyph in made.glyphs if not beside or in_red(glyph.character)])
        pen.fill(RED)
        for place, note in zip(made.inline_boxes, inside):
            pen.text(note, place.x, place.y)
        for line, start, gap in found:
            if gap > said - 0.001:
                numbered(pen, gap, lefts[line], start * em, em, gap * em)

    return canvas(draw, width=made.width + room, height=lowest)


def numbered(pen: Graphics, gap: float, left: float, top: float, em: float, long: float):
    """How many ems a blank is: in it where there is room, and else at its left."""
    size = max(9.5, min(em / 3, 13))
    pen.fill(RED)
    pen.text_style(kit.SANS, size, font_weight=700)
    fits = long > size * 1.05
    pen.text_align("center" if fits else "right", "middle")
    # An eighth, which two places would make .13, is said whole.
    number = f"{0.125 if abs(gap - 0.125) < 2e-3 else round(gap + 1e-4, 2):g}"
    pen.text(number if fits else number.removeprefix("0"), left + em / 2 if fits else left - 2, top + long / 2)


def called(**declared) -> str:
    """Words as they are written in a call, one to a line."""
    return "\n".join(f'{name}="{value}"' if isinstance(value, str) else f"{name}={value}" for name, value in declared.items())
