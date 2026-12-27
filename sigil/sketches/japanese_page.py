"""A Japanese page: two pages of a literary magazine, and each rule that set them.

A page of Japanese is reckoned in squares of an em, and every rule of its
setting says what becomes of one: a closing bracket may not open a column, so
the character before it goes over too and leaves its square; a reading longer
than its word opens the word; a bracket is blank in half of its square. The
spread at the top is one text set by all of the rules at once, round a cat, and
pale red is a square, or a part of one, that no character took. Under it the
squares are added up, and then each rule is shown by itself. The last section
is of what moves once all of them have set it: a number let out past its
square, and characters and columns that come in as they are read.

The characters of the spread land in the order they are read. Then the squares
are drawn over the page from the right, held, and lifted. The pointer on the
spread takes hold of their edge, and G lays them and keeps them there.

EDIT THESE FIRST
  EM, PITCH, DEPTH, COLUMNS, in japanese_page/opening.py: the size of the type, how far one column stands from the
    next, how many characters each has and how many columns a tier has. The headline and the cat keep their places.
  FIGURE, there: what stands in the way, how large it is and where. Any path will do.
  HOUSE, there: what this house does not let open a column besides what the language bars. Empty, a small kana opens one.
  SETTLE, LAID, LIFTED, LOOP, there: when the last character lands, when the squares come and go, and how long a round is.
  MARKED, in japanese_page/passage.py: the text, its readings in braces and its stressed words in brackets.
  FACE, in japanese_page/squares.py: the face of every Japanese word on the sheet.
  TABLE, in japanese_page/rooms.py: the room a house wants between one kind of character and the next.
  SPREAD, EACH, ROUND, in japanese_page/moved.py: how far apart in time the first character and the last set out, and one
    column and the next, and how long it is until they come in again.
"""

from japanese_page import beside, edges, inner, moved, opening, parting, reckoning, rooms, standing
from japanese_page.squares import FACE, INK
from sigil import Graphics, kit, sketch, use_time
from sigil.elements import box, canvas, span
from sigil.motion import tween
from sigil.signals import computed, signal

WIDTH, HEIGHT = 1440, 8832


def spread():
    """The two pages, live. Each value the drawing follows stands still while nothing moves, and it is not drawn again until one does."""
    time, pointed, kept = use_time(), signal(None), signal(False)
    moment = computed(lambda: time() % opening.LOOP)
    since = computed(lambda: min(moment(), opening.SETTLE))
    shown = computed(lambda: 1 - tween(moment(), 0, 1, opening.OVER[1] - opening.OVER[0], opening.OVER[0]))
    edge = computed(lambda: 0.0 if kept() else opening.edge_at(moment()) if pointed() is None else pointed())

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(kit.PALETTE.cell)
        pen.rect(0, 0, pen.width, pen.height)
        pen.translate(0, opening.TOP)
        opening.furniture(pen)
        opening.gridded(pen, edge())
        pen.no_stroke()
        pen.fill(INK)
        pen.path(opening.FIGURE)
        with pen.layer(opacity=shown()):
            pen.no_stroke()
            pen.fill(INK)
            if since() < opening.SETTLE:
                opening.settling(pen, since())
            else:
                opening.washed(pen)
                opening.written(pen)
                opening.met(pen)
    pages = canvas(draw, width=2 * opening.PAGE, height=opening.TALL,
                   on_pointer_move=lambda event: pointed.set(pages.to_local(event.x, event.y)[0]), on_pointer_leave=lambda: pointed.set(None),
                   on_key_down=lambda event: kept.set(not kept()) if event.key == "g" else None)
    return pages


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=8.0)
def japanese_page():
    return kit.stage(
        kit.section("Two pages, by every rule at once", box(spread(), margin_left=(WIDTH - 80) / 2 - opening.PAGE), index=1,
                    note="Natsume Sōseki, 吾輩は猫である. A number is the section that tells of what is grey in its column. "
                         "A short dash is at the head of a character off its square."),
        reckoning.section(), standing.section(), edges.section(), rooms.section(), beside.section(), parting.section(), inner.section(), moved.section(),
        title="A Japanese page",
        subtitle=span(span("組版", font_family=FACE, font_size=44, font_weight=400),
                      "\nA page is a grid of em squares. Pale red is a square no character took, with how many ems it is."),
        footer="The pointer on the spread takes the edge of the squares. G lays them, and keeps them.",
        stylesheet=kit.STYLESHEET)
