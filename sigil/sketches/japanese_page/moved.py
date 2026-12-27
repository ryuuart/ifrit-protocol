"""What is moved once a column is set: a number let out past its square, and characters and columns that come in as they are read."""

from collections.abc import Callable
from dataclasses import replace

from japanese_page.beside import phrase
from japanese_page.squares import DOWN, FACE, GREY, HAIR, RED, ROSE, tall
from sigil import Graphics, glyphs, kit, use_time
from sigil.elements import Element, Placed, paint, span, text
from sigil.motion import tween
from sigil.signals import Readable, computed

TALL = 252                                        # of every well here
YEAR = "明治", span("38", color=RED), "年"
# How wide a number of two figures is by itself, in ems. It is set in one, and let out to this.
ACROSS = tall("38", 100, writing_mode="horizontal-tb").width / 100

WORDS = ("組まれた字は、読む順に上から下へ、右から左へ現れる。令和", span("8", color=RED), "年", span("12", color=RED), "月、版面は",
         span("Sigil", font_size="0.86em", color=GREY), "の上で動きだす。一字も座を譲らない。")
SPREAD, FLIGHT = 1.8, 0.6                         # seconds from the first character setting out to the last, and that one takes
EACH, LASTS = 0.5, 0.8                            # seconds from one column setting out to the next, and that one takes
COLUMNS, WAITING = "列は右から一本ずつ来る。傍線は先に立って、句を待つ。", "傍線は先に立って"
ROUND, WIPED = 8.0, 0.4                           # seconds of a round, and of its end in which all goes
AT_CHARACTERS, AT_COLUMNS = (0.3, 0.8, 1.3, 2.4), (0.2, 0.6, 1.8)          # how far into a round each figure is when a round begins


def let_out(piece: glyphs.Piece) -> glyphs.Move:
    """A pair of figures at its own width across the column, and any other character as it is set."""
    return glyphs.Move(scale=(ACROSS if len(piece.glyphs) == 2 else 1, 1))


def column_text(*words, em: float, depth: int, **declared) -> Element:
    return text(*words, font_family=FACE, lang="ja", font_size=em, height=depth * em, writing_mode=DOWN, text_combine_upright="digits 2", **declared)


def cells(pen: Graphics, placed: Placed):
    """The squares of every column that has a character."""
    em, made = placed.inherited["font_size"], placed.text
    pen.no_fill()
    pen.stroke(HAIR)
    for line in made.lines:
        for cell in range(round(placed.inner.height / em)):
            pen.rect(line.left + (line.width - em) / 2, cell * em, em, em)


def number():
    def case(label: str, code: str, caption: str, **moved) -> Element:
        return kit.figure(kit.well(column_text(*YEAR, em=44, depth=4, line_height=1.5, paint=[cells, paint.content], **moved),
                                   height=TALL, padding=(18, 0), place="start center"), label=label, code=code, caption=caption)
    return kit.section("A number at its own width", kit.comparison(
        case("In its square", "unstated", "The pair is pressed into one em."),
        case("Let out", "move=let_out", f"It is {ACROSS:.2f} em wide, and 年 stays where it was.", move=let_out)), minor=True)


def moments(whole: float, starts: tuple[float, ...], shown: Callable[[Readable[float], Readable[float]], Element]) -> Element:
    """One text at several moments of its coming in, each running on from there: how long it has been coming, and how much of it is left as it goes."""
    time = use_time()

    def one(start: float) -> Element:
        moment = computed(lambda: (time() + start) % ROUND)
        since = computed(lambda: min(moment(), whole))
        left = computed(lambda: tween(moment(), 1, 0, WIPED, ROUND - WIPED))
        return kit.figure(kit.well(shown(since, left), height=TALL, padding=(18, 0), place="start center"), label=computed(lambda: f"{since():.1f} s"))
    return kit.comparison(one(start) for start in starts)


def awaited(pen: Graphics, piece: glyphs.Piece, em: float, share: float):
    """The room kept for a piece, in pale red for as much of it as is not there yet."""
    room = piece.bounds
    with pen.layer(opacity=share):
        pen.no_stroke()
        pen.fill(ROSE)
        # On whole units, so that no seam shows between two rooms.
        head, foot = round(room.y), round(room.y + room.height)
        pen.rect(room.x + (room.width - em) / 2, head, em, foot - head)


def by_character():
    def shown(since: Readable[float], left: Readable[float]) -> Element:
        def arriving(place: int, count: int) -> glyphs.Move:
            return glyphs.enter(place, since(), glyphs.Move((0, -14)), total=SPREAD, count=count, duration=FLIGHT) + glyphs.Move(opacity=left())

        def rooms(pen: Graphics, placed: Placed):
            for piece in glyphs.split(placed.text):
                awaited(pen, piece, placed.inherited["font_size"], 1 - arriving(piece.index, piece.count).opacity)

        def settling(pen: Graphics, placed: Placed):
            for piece in glyphs.split(placed.text):
                # The two figures of a number are one piece, and come in one after the other.
                for place, glyph in enumerate(piece.glyphs):
                    replace(piece, glyphs=(glyph,)).draw(pen, move=let_out(piece) + arriving(piece.index + place, piece.count))
        return column_text(*WORDS, em=15, depth=14, line_height=1.5, paint=[rooms, settling])
    return kit.section("A character at a time", moments(SPREAD + FLIGHT, AT_CHARACTERS, shown), code="paint=[rooms, settling]", minor=True)


def by_column():
    def shown(since: Readable[float], left: Readable[float]) -> Element:
        def arriving(column: glyphs.Piece) -> glyphs.Move:
            return glyphs.enter(column.index, since(), glyphs.Move((0, -30)), each=EACH, duration=LASTS) + glyphs.Move(opacity=left())

        def rooms(pen: Graphics, placed: Placed):
            for column in glyphs.split(placed.text, by="lines"):
                awaited(pen, column, placed.inherited["font_size"], 1 - arriving(column).opacity)

        def sideline(pen: Graphics, placed: Placed):
            # Drawn here, for a text given move= is painted without its text_decoration.
            pen.no_stroke()
            pen.fill(RED)
            for x, y, wide, long in phrase(placed.text, WAITING):
                pen.rect(x + wide + 3, y, 1.6, long)
        return column_text(COLUMNS, em=21, depth=10, line_height=1.8, paint=[rooms, sideline, paint.content], move=arriving, by="lines")
    return kit.section("A column at a time", moments(2 * EACH + LASTS, AT_COLUMNS, shown), code='move=arriving, by="lines"', minor=True)


def section():
    return kit.section(
        "What moves once it is set", kit.columns(number(), by_character(), by_column(), spans=(3, 5, 4)),
        index=9, note="All of a text has its place before any of it is seen, and what is moved is only drawn elsewhere. Pale red waits for its characters, and the line for its phrase.")
