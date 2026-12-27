"""Making up the page: a story threaded through the columns of a spread round a picture that is dragged across them, and every cause of what it does there.

One spread of Moby-Dick is made up as a sub-editor would: a headline whose
lines are made even, an initial, contents, a pulled phrase, folios, and one
story that runs through six columns round an engraved whale. A red thread goes
from the foot of each column to the word the next begins with. At rest nothing
is amiss: no line beside the whale is too narrow, no column is a line short and
the last word stands at the last foot. The whale is drawn aside, or dragged, the
story runs again, and every fault a page can have comes in its turn. The numbers on the pages are those of
the parts below that say why a thing on them is as it is: the chain of columns,
what may stand alone at a foot, a picture in the way, a shape that is the room,
the letter that opens a passage, its size, the voice after it, and what is done
when there is more copy than page.

EDIT THESE FIRST
  spread.SET: the size and the lines of the type, the gutters, how large the whale is and how far off the type stands.
  spread.WHALE_TURN, MIDDLE, DRAG: how the whale leans, where it rests, and where it goes from there and when.
  passages.HEADLINE, PULLED, BOOKS: the words on the page besides the story.
  foot.ROOMS: how many lines are left at the foot, one after another.
  around.STANDOFF: how far the type keeps from the flukes.
  openings.LETTERS, voice.EDITS: what opens each passage, and how its words are turned about.
  over.REMEDIES: what may be done with copy that is too long.
"""

from page_makeup import around, chain, foot, openings, over, poured, spread, voice
from sigil import kit, sketch, use_time
from sigil.signals import signal


@sketch(size=(1440, 9320), pixel_ratio=2, capture_at=8.8)
def page_makeup():
    time, place = use_time(), signal(0.0)
    page, seen = spread.spread(time, place)
    return kit.stage(
        kit.section("One spread, made up", page, index=1,
                    note="Drag the whale. A number is that of the part below that says why. Rose behind a word: a column begins or ends with it, or the whale leaves it no room. A red line at a foot is one a rule left empty"),
        chain.heads(place, seen), chain.measures(time),
        foot.section(time), around.section(), poured.section(time),
        openings.crossing(time), openings.measured(time), voice.section(time), over.section(place),
        title="Making up the page",
        subtitle="Red is the thread a reader follows from column to column, and what is being spoken of.",
        footer="Moby-Dick; or, The Whale, by Herman Melville, 1851. Chapters 1, 9, 14, 32, 47, 86, 96 and 99",
        stylesheet=[kit.STYLESHEET, *(each for part in (spread, chain, foot, around, poured, openings, voice) for each in part.STYLESHEET)])
