"""One floor of the Library of Babel, measured: a map that was printed once, and the line of a man who has walked on over it for years.

WHAT THE TALE COUNTS. A room has six sides, four of books and two that stand free; a wall has five shelves, a shelf thirty-two
books of one format, a book 410 pages, and there are twenty-five symbols. A free side gives on a narrow hall with a closet at
either hand, a stair and a mirror. A very low rail goes round a wide well. Two round lamps to a room. Every room is as every other.

WHAT A SURVEYOR MAKES OF THAT. Three things, and the sheet is made of them.

One print serves for all. The plate is five rooms broad and joins itself, so when his line comes to the right edge he goes on from
the left, over the same five rooms, which are other rooms. Only what he adds tells one walk from the next.

A number is a name. The Library writes with twenty-five signs, so it counts with them: the number of a room is a word, and every
word of the Library is a room somewhere along his row.

He cannot find out that he is wrong. An instrument errs by a little at every station, and an error in one angle turns all that
comes after. A way that comes back shows by how much; free sides that touch bring him back after three rooms, those with a wall
between after six, and those that face each other, which are the ones of this floor, never. So his line leaves his row. It goes
through walls, cases and wells, slowly, and one day his figures have him in a row to which no door leads. He colours the rooms there
as he coloured his own, for they are the same rooms.

HOW THE THING IS MADE. The plan is scribed on copper the wrong way round and cut: what is solid is ruled as the sea is on a chart,
in lines that follow the shore, so that every room is an island, and a well is ruled darker for every floor that is seen down it.
The plate is inked, wiped and pressed on damp paper. The print is cut in twelve squares and pasted on linen a little apart, so
that it folds in the cloth and not in the paper. The colours are laid by hand, walls rose, floors ochre, books umber, wells
blue, each led along by a brush, and each dries from its edge.

What he writes he writes himself, with a broad nib and every letter a little otherwise, on bare floor clear of cases, wells and
lines. Red ink fades, so his old walks grow faint, but every tenth he keeps up and names in the margin; and he puts a ring where
his line first went through books, through a wall and through a well. When a print is full it is folded away as the next is brought.

Red is what his figures say. Blue is what he cannot know.

EDIT THESE FIRST
  START: the room he sets out from.
  READS: how fine the circle of his instrument is, in seconds of arc. A finer one leads him astray later, and one that is much finer
    not before the print is full, which is refused.
  ROWS_OUT: how many rows from his own he is by his figures when he is content with a print.
  WORDS: the words whose rooms are looked up, shortest first.
  LEAF, PAGE: a leaf of paper, in metres. The rooms are as large as they say.
  SCRIBED, CUT, INKED, PRESSED, TURNED, MOUNTED: from which second to which each is done to the first plate and print.
  ROOM, WALKS, AGAIN: how many seconds he takes to a room of the first walk, to all the walks between, and to a room of the last.
"""

from functools import lru_cache, partial

import numpy as np
from borges_library.building import Library
from borges_survey import sheet
from borges_survey.floor import Floor
from borges_survey.hand import Added
from borges_survey.journey import Survey
from borges_survey.places import Bare
from borges_survey.plate import ACROSS, OWN, SCALE, Plate
from borges_survey.sheet import GAP, HEIGHT, SHOWN, WIDTH
from sigil.compositor import shader
from sigil.elements import canvas

from sigil import Graphics, motion, sketch, use_time

START, READS, ROWS_OUT = 1941, 20, 2
WORDS = "fin", "dios", "babel", "infinito", "biblioteca"
LEAF, PAGE, LUMENS = 0.0002, (0.235, 0.315), 220

SCRIBED, CUT, INKED, PRESSED, TURNED, MOUNTED = (0.2, 2.4), (2.2, 6.2), (6.4, 7.5), (7.6, 8.2), (8.5, 9.6), (9.7, 10.4)
ROOM, WALKS, AGAIN = 1.9, 9.5, 1.0
DRIES, KNOWN, STAYS = 2.4, 0.9, 4.0                          # seconds: till the last wash is laid, to show where he is, and that it is looked at
BETWEEN = 0.72 * WIDTH                                       # from a map that goes to the one that comes
FOLDED, AWAY = 3.6, 1.1                                      # seconds to fold or open a map, and to put it away and bring the next


#: A share of a piece of work, begun and ended slowly.
eased = partial(motion.smoothstep, 0, 1)


def part(time, begun, lasts):
    """How much of a piece of work is done."""
    return min(max((time - begun) / lasts, 0.0), 1.0)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=38.6, tags=("Studies/Literature", "Diagrams/Maps"))
def borges_survey():
    time = use_time()
    library = Library(LEAF, PAGE, LUMENS)
    floor = Floor(library, SCALE)
    survey = Survey(library, floor.beside / SCALE, READS, ACROSS, ROWS_OUT)
    plate = Plate(floor, survey, START, WORDS)
    bare = Bare(plate)
    scribed, laid, colours = plate.scribed(), sheet.hours_table(floor), sheet.washes(plate, (OWN, OWN + ROWS_OUT))

    # The first print is made before it is walked on, the others are taken from the pile and opened.
    begins = MOUNTED[1] + 0.2
    first, many, last = ACROSS * ROOM, WALKS, ACROSS * AGAIN
    ends = first + many + last + DRIES + KNOWN + STAYS       # after so many seconds of walking a map is folded up
    period = ends + 2 * FOLDED + AWAY

    @lru_cache(2)
    def added(number):
        """What is written on a print, with the rooms that went before on others."""
        rooms = START + sum(survey.print_of(before).rooms for before in range(number))
        return Added(plate, bare, survey.print_of(number), number, rooms, OWN + ROWS_OUT)

    label = lru_cache(3)(sheet.label)

    # Where the lamp stands, in shares of the sheet: with him along his row, down with his line, along the row that he takes for it, and
    # back for the next print.
    moves = np.cumsum([0, first, 0.3 * many, 0.7 * many, last, 1.5, ends - first - many - last - 1.5, FOLDED, period - ends - FOLDED])
    stands = np.array([(0.30, 0.30), (0.10, 0.27), (0.80, 0.27), (0.50, 0.40), (0.14, 0.50), (0.80, 0.52), (0.72, 0.42), (0.72, 0.42), (0.70, 0.60), (0.10, 0.27)])

    def lamp(walked):
        along = np.interp(walked, [-1.5, *moves], np.arange(len(stands)))
        leg = int(min(along, len(stands) - 2))
        return tuple((stands[leg] + (stands[leg + 1] - stands[leg]) * eased(along - leg)) * sheet.SHEET + sheet.ROUND)

    def written(number, walked):
        """What his pen has done to a print, so long after he set out on it."""
        pen, his = Graphics(*sheet.SHEET), added(number)
        his.numbered(pen)
        if walked <= 0:
            return pen
        pen.draw(his.small(round(60 * part(walked, 0, first))))
        gone = part(walked, first, many) ** 0.62             # the more often he has gone over it the less he looks up
        known = eased(part(walked, first + many + last + DRIES, KNOWN))
        again = (walked - first - many) / AGAIN
        if gone > 0:
            his.between(pen, gone * (his.made.walks - 2), min(max(int(again + 1), 0), ACROSS), known > 0)
        his.slowly(pen, 0, min(walked / ROOM, ACROSS), 1.5)
        if again > 0:
            his.slowly(pen, his.made.walks - 1, min(again, ACROSS), 2.3)
        his.truth(pen, known)
        return pen

    kept = lru_cache(1)(written)

    def show(pen):
        now = time()
        number = int(max(now - begins, 0) // period)
        walked = now - begins - number * period
        # A print that is opened after another is brought and opened at the end of the period before, as the other is put away.
        folding, light = walked - ends, lamp(walked)
        folds, goes = 4 * part(folding, 0, FOLDED), BETWEEN * eased(part(folding, FOLDED, AWAY))
        slid = (-goes, BETWEEN - goes) if 0 < goes < BETWEEN else (0.0, 0.0)
        labels = label(number + 1), label(number + 2)
        if goes == BETWEEN:
            number, walked, labels = number + 1, -1.0, labels[::-1]
            folds = 4 * (1 - part(folding, FOLDED + AWAY, FOLDED))
        turn = folds % 1
        folds = folds - turn + eased(turn)
        still = walked if walked < ends - STAYS else ends    # nothing is written while the map is looked at and folded
        uniforms = sheet.program(plate, [(OWN, 0.0, ROOM), (OWN + ROWS_OUT, first + many, AGAIN)])
        pen.image(shader(SHOWN, plate.engraved, plate.solid, scribed, colours, laid, kept(number, still), *labels, **uniforms, now=walked, fold=(folds, 4.0), lamp=light, slid=slid,
                         work=(part(now, SCRIBED[0], SCRIBED[1] - SCRIBED[0]), part(now, CUT[0], CUT[1] - CUT[0]), 1.15 * part(now, INKED[0], 0.6), 1.2 * part(now, INKED[0] + 0.45, 0.65)),
                         over=(eased(part(now, PRESSED[0], PRESSED[1] - PRESSED[0])), eased(part(now, TURNED[0], TURNED[1] - TURNED[0]))), pressed=float(now > PRESSED[1]),
                         gap=GAP * eased(part(now, MOUNTED[0], MOUNTED[1] - MOUNTED[0]))), 0, 0, WIDTH, HEIGHT)

    return canvas(show, position="absolute", inset=0)
