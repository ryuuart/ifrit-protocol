"""One page of a printed book with an editor's hand all over it, and what a text answers so that a mark can follow its words.

The page is the last of On the Origin of Species, set as it stood in 1859 and marked with every change made to it while its
author lived. A frond stands in it from the foot and uncurls and curls again, and the measure is drawn in and out with it.
Every highlight, underline, ring, brace, number and note asks the text where its phrase is, in every picture, and so follows
it as it breaks over a line or is parted by the coil. A leader is in dots by the words and a hair past their edge, and where the
frond is in its way it goes behind. The ruler over the page has a knob, and measure and frond can be dragged by it.

Under the page: what the text is asked, on one passage; one phrase under eight marks at four breaks; the same notes where
they take no room and where they make it; eight notes on six lines, moved off one another; marks that come with their
words; and the readings of six editions, each with the line it stands on in the page above.

Ink is the printer's, red the editor's, and rose is a phrase that is marked or room that was made.

EDIT THESE FIRST
  marked_text/page.py      NARROW, BROAD: how far the measure is drawn in and out. NOTES_RIGHT: the notes and their phrases.
  marked_text/passage.py   TEXT, VARIANTS: the words, and what the editions have in their places.
  marked_text/room.py      BAND, SLIP, CUT: the room kept by a line, and the slip and the block that stand in one.
  marked_text/crowded.py   SAID, GAP: the notes that crowd, and how far apart they are kept.
"""

from sigil import kit, sketch
from sigil.elements import Element

from marked_text import apparatus, arriving, asked, breaks, crowded, page, room
from marked_text.sheet import STYLESHEET


@sketch(size=(1440, 7200), pixel_ratio=1.5, capture_at=6.2)
def marked_text() -> Element:
    hero, words = page.page()
    return kit.stage(
        hero,
        kit.section("What the text answers", *asked.section(), index=1,
                    note="One passage, asked once it is set. Most marks here gather their letters with glyphs.split: the text a paint step is given has no text_rects, and those are as tall as the line."),
        kit.section("One phrase, wherever it breaks", *breaks.section(), index=2,
                    note="A mark that is drawn along the letters is cut where they are. One that points at them stays whole."),
        kit.section("What takes no room, and what makes it", *room.section(), index=3,
                    note="The same three notes and the same words. Rose is the room that was made."),
        kit.section("Crowded notes", *crowded.section(), index=4,
                    note="Eight notes for phrases on six lines, and less room than they need. A slip is hatched where it covers another."),
        kit.section("Marks that come with their words", *arriving.section(), index=5,
                    note="A word and what is drawn for it are given the same share of the way."),
        kit.section("Seven places, six editions", *apparatus.section(words), index=6,
                    note="The first reading in ink, a changed one in red, and a kept one as a bar. The lines are those of the page above, now."),
        title="Marked text", subtitle="The last page, with every change made to it",
        footer="Charles Darwin, On the Origin of Species, 1859, pages 489 and 490, and the editions of 1860, 1861, 1866, 1869 and 1872. "
               "A text of elements takes no box in its line, so the slips and the blocks of section 3 are set by sigil.text.",
        stylesheet=STYLESHEET)
