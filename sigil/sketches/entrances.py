"""Entrances is who comes on when: a title sequence and the book it is called from, and all the library has to say of order, of coming and of going.

At the head a film's titles play on a screen, and under them is the stage manager's book of the same sequence: a bar for every move, what it
is placed by, and the playhead. Under that, by turns: what else moves when one cue is moved, who of a company starts, orders of one's own,
any order on any move worn by a card, a row, a letter and a body, two orders at two paces on a lit stage, on and off, how far apart many are, what a
row does when its name is put in a list or taken out, how one takes the place of another, and what is told only where to be next. What is
red is now, or what was moved. Take hold of the playhead, and of the end of the red bar. Click a move, an order, the stage and a seat.

EDIT THESE FIRST, a word or a number each
  titles: every cue of the sequence, by what it is placed by. STATIONS, CREDIT_LINES, OPEN, CREDITS, OUT, FREEZE: what it says and when, in entrances.sequence.
  LINE, BRANCH: the way of the line across the screen, in entrances.title. EIGHT: the frames that are cut out of it, in entrances.book.
  EDITS: which cue is moved, and how, in entrances.moved.
  CAUGHT, LASTS, CURVE, LEAVE, SEED: the moment every company is caught at, how one of them comes on, when those that are live go off, and
  what every order by chance is drawn from, in entrances.drawing.
  CUES, ORDERS: the times that are listed, and the line that ranks a seat, in entrances.orders.
  ORDER, TOTAL, CARD, ROW, LETTER, BODY: who starts, and what each move is on each of the four, in entrances.crossing.
  EACH, SLOWER, FROM, FLIES, QUICKER, STAND: the dolls and the lanterns, in entrances.stage. SIZES, WAYS: the companies, in entrances.counts.
  NAMES, WAYS, CHANGES: the running order, and how it comes and goes, in entrances.callboard. STAY: what is told once, in entrances.stays.
"""

from sigil import kit, sketch, use_time
from sigil.elements import box, rule

from entrances import book, callboard, counts, crossing, moved, orders, stage, stays
from entrances.drawing import CAUGHT, SEED, STILL

STYLESHEET = [
    kit.STYLESHEET,
    rule(".content", gap=30),
    rule(".code.under", font_size=10),
]


@sketch(size=(1440, 7150), capture_at=STILL, pixel_ratio=2)
def entrances():
    time = use_time()
    return kit.stage(
        box(*book.head(time), gap=14),
        kit.section("Move one cue", moved.section(), note="The same sequence, told again with one thing changed. Grey is where a move was. Drag the end of the first red bar.", code='sequence.edited("line", lasts=…)'),
        kit.section("Who starts", orders.origins(time), note=f"Nine of a company, each 0.4 s long, caught at {CAUGHT} s, on the red line. Under each is when it sets out. Then eight, and in red nine that come and go.", code="motion.stagger(i, each, count=, origin=)"),
        kit.section("Orders of one's own", orders.own_orders(time), note="A line that ranks a seat, spread over 0.8 s and handed over as a list. Caught at the same moment.", code="motion.stagger(i, times)"),
        kit.section("Any move on anything", *crossing.table(time), kit.section("Any order on any move", crossing.orders_and_moves(), minor=True), note=f"All caught at {CAUGHT} s: some are on, some on the way, some not yet. One word changes the order of all twenty. They go by the way they came, the last on first. The seed is {SEED}."),
        kit.section("The company on a stage", *stage.section(time), note="Two rows, two orders, two paces. What comes up by a trap goes from the left. What is flown is let down from both ends, half as fast. The last on is the first off, at twice the pace. Click to begin again."),
        kit.section("How far apart", counts.section(time), note="Three sizes on one axis. Under each is who comes on which frame, of 42 ms, and in grey where they are more than one.", code="motion.stagger(i, each=)   or   (i, total=, count=)"),
        kit.section("On and off a list", callboard.board(), note="Nothing here is told how far it is. A name is put in a list or taken out, and the row knows the way.", code="each(names, line)"),
        kit.section("One goes, one comes", callboard.changes(time), note="Two credits in one place, how much of it is covered on the way, and in line how much of each is there."),
        kit.section("One that stays", stays.stays(), note="It is told once where to be next, and goes by itself. The way there takes 0.6 s."),
        title="Entrances", subtitle="Who comes on when, in what order, by what move, and who goes off.",
        footer="What a letter does on its way in is moving_type's, and what a row keeps that is given another place is lists'. Not shown, for want of a word: a row that comes and goes by a playhead, and those in a holder that goes, going one after another.",
        stylesheet=STYLESHEET)
