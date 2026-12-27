"""Moving type: how far a letter is from rest, and whose turn it is. The two are told apart, and everything here is one with the other.

At the head a line is sung, off the notes of a waltz of 1904: the colour crosses it letter by letter, for as long as each syllable is
held, a ball comes down on every note, and on every beat of one that is held for whole beats, and the line to come waits below and goes up
into its place. Under it is the turn of every letter. Then every move stands in every order, one letter of
each move shows all of its frames, and after that come the hard cases: the point a move holds still, a body or its letters, what one
letter is, two moves at once and one after another, moves that have no end, how a line goes and how the next one comes. Last is every
move of the library by its call. All of it is drawn on the frames of a film, 24 a second. What is red is now, and a letter
that a move has painted is a grey.

The pointer on the crossing plays a cell of it large.

EDIT THESE FIRST, a word or a number each
  NOTES, BEAT, in moving_type/song.py: the syllables with their beats and notes, and how many frames a beat is. Any song will do.
  COOLS, there: how long a letter that was sung takes to settle.
  HOP, KICK, CHANGE, in moving_type/head.py: how high the ball goes in one beat, how far a sung letter is lifted, and how long a change of lines is.
  MOVES, ORDERS, in moving_type/vocabulary.py: what goes down the crossing and what across. A line added to either is a row or a column.
  WORDS, SPREAD, LASTS, there: what they are shown on, and how long the first letter is before the last, and each on its way.
  WORD, POINTS, KINDS, in moving_type/held.py: a word with feet and tails, the points held, and what is done to it.
  RUBBER_BAND, JELLO, EACH, in moving_type/bodies.py: the published tables, and how far a letter is behind the one before.
  CASES, in moving_type/parts.py: the texts that do not come apart into one letter for each character.
  HULL, TITLE, FLIGHT, in moving_type/endless.py: a closed line and what runs round it, and an open one.
  WHOLE, EXITS, A_WORD, in moving_type/leaving.py: how long the line is there, how it goes, and how long a word is given to be read.
"""

from moving_type import bodies, calls, crossing, endless, head, held, leaving, parts, skins, sums
from moving_type.drawing import RATE, STILL
from sigil import kit, motion, sketch, use_time
from sigil.elements import rule
from sigil.signals import computed

STYLESHEET = [kit.STYLESHEET, rule(".content", gap=34)]


@sketch(size=(1440, 7734), pixel_ratio=2, capture_at=(STILL + 0.5) / RATE)
def moving_type():
    time = use_time()
    film = computed(lambda: motion.step_index(time(), frequency=RATE))
    return kit.stage(
        *(part.section(film) for part in (head, crossing, skins, held, bodies, parts, sums, endless, leaving, calls)),
        title="Moving type",
        subtitle="A move is how far from rest, an order is whose turn. Red is now.",
        footer="Not shown: a letter that blurs as it moves or is cut by its line, and one that rises or fades on a curve. A move has no word for them. "
               "The titles of a film come in on a sheet of their own, entrances.",
        stylesheet=STYLESHEET)
