"""Setting a paragraph: where the white of a line goes, and what each rule of a setting costs.

A line almost never comes out even. Set to a straight edge, what it is short by
is opened in the gaps between its words, and a page of such lines is dark where
they were lucky and pale where they were not. Two pages of William Morris at the
top are of the same words in the same measure: a proof filled line by line, and
a revise in which the whole paragraph was weighed at once, with hyphens, limits
on every gap, and marks let out past the edge. Red is the white each line had to
spare, drawn where it went, and what a corrector writes beside it; rose is
white that was put there on purpose. Under them the cost is counted at every
measure, and then each rule is shown by itself: where a line ends, who pays for it, what may
break, how far a measure can be moved before the paragraph is another, how far
apart the lines stand, how one paragraph is told from the next, tabs, and the
edge.

The measure of the two pages moves from one of HELD to the next and rests. The
pointer on the map beneath them takes hold of it, and a page that is held down
is seen as with the eyes half shut.

EDIT THESE FIRST
  HELD, REST, PACE, in paragraph_setting/opening.py: the measures the two pages rest at, how long, and how fast they get there.
  PLAIN and CARE, there: how the proof is set, and what the revise has besides.
  LOOSE, WIDE, OVERLAP, in paragraph_setting/measured.py: from what width a gap is counted loose, and which gaps under one another make a river.
  FACE and the passages, in paragraph_setting/words.py: the face of every setting, and the words. A face whose no-break space is as wide as its space.
  MEASURE, SIZE, in paragraph_setting/breaking.py, paying.py and holding.py: the narrow column each rule is tried in.
  NARROW, WIDE, in paragraph_setting/sweeping.py: the measures that are swept.
"""

from paragraph_setting import breaking, costing, edging, holding, leading, opening, paying, stops, sweeping, telling
from sigil import kit, sketch, use_time
from sigil.signals import computed, signal

WIDTH, HEIGHT = 1440, 11280


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=1.45, capture_at=1.0)
def paragraph_setting():
    time, taken = use_time(), signal(None)
    measure = computed(lambda: opening.measure_at(time()) if taken() is None else taken())
    return kit.stage(
        opening.section(measure, taken), costing.section(measure), breaking.section(), paying.section(), holding.section(),
        sweeping.section(), leading.section(), telling.section(), stops.section(), edging.section(),
        title="Setting a paragraph",
        subtitle="A line almost never comes out even. Red is the white it had to spare, drawn where it went.",
        footer="The pointer on the map takes hold of the measure. Hold a page down to see it with the eyes half shut. "
               "Words: William Morris, A Note on his Aims in Founding the Kelmscott Press, 1895; titles from his Signs of Change, 1888, and with the prices "
               "and the small pieces from S. C. Cockerell’s list of what the press printed, 1898. The note on the Troy type and the Hebrew were written for this sheet.",
        stylesheet=kit.STYLESHEET)
