"""A specimen of one face: its name, its letters, its white, its axes, the forms it holds, the lines drawn with it, and
what is set where it has nothing to say.

The face is Roboto Flex, one file with thirteen axes, carried in ``type_specimen/`` and registered from there. The sheet
goes from the letter outward. How one is made, and how much white it has about it. What the file can become, and which of
its axes move the line and which leave it still. How it is cut for a size. Then what a text asks of a face: figures that
stand in a column, small capitals, case by language, lines under words. And last where a face ends: a weight or a slant
that is made up because none was drawn, the families that stand in for the writing of the world, and what is left of a
letter in nine pixels. Where the face lacks what is shown, STIX Two Text or a face of the machine is set beside it.

Red is what was moved, made up or stood in. Every number on the sheet is read from the file or from the line that was set.

The name breathes through its weights and keeps to the width of the sheet. A letter is struck bar by bar, a crest of
grade runs along a word, pairs of letters are looked up one after the other, and at the foot of the sheet the weight of
the name is told in whole pixels. The pointer on either field of pairs takes the one it is on.

EDIT THESE FIRST
  FLEX_FILE, in type_specimen/faces.py: the file the sheet is a specimen of. Its axes are read from it, but the sheet
    asks for those of this face by name, so another file has to have them.
  NAME, ROUND, REST, GO, in type_specimen/head.py: what is set across the head, the weights it goes through, and how
    long it stays at each and takes to the next.
  PASSAGE, in type_specimen/alphabet.py: the text that is set to be read.
  HEADLINE, PAIRS, SHOWN, in type_specimen/white.py: the line on which kerning is shown, the six pairs beside it, and the
    ones that are looked up in the fields.
  WORDS, CHARACTERS, in type_specimen/scripts.py: the word in each writing, and the characters of four countries.
  SIZES, WIDE, SAID, in type_specimen/pixels.py: how small, how many pixels across, and which word.
"""

from sigil import kit, sketch, use_time
from sigil.elements import box
from type_specimen import alphabet, axes, head, letter, lines, made_up, pixels, scripts, sizes, white, work
from type_specimen.sheet import STYLESHEET

WIDTH, HEIGHT = 1440, 12992


@sketch(size=(WIDTH, HEIGHT), capture_at=1.0, pixel_ratio=1.25)
def type_specimen():
    time = use_time()
    return kit.stage(
        box(head.name(time), head.facts(), gap=30),
        kit.columns(alphabet.alphabet(), alphabet.reading(), spans=(5, 7)),
        *letter.parts(time),
        *white.parts(time),
        *axes.parts(time),
        *sizes.parts(),
        *work.parts(),
        *lines.parts(),
        *made_up.parts(),
        *scripts.parts(),
        *pixels.parts(time),
        title="A specimen of one face",
        subtitle="A face is its white as much as its black. Red is what was moved, made up or stood in.",
        stylesheet=STYLESHEET,
        footer="Roboto Flex and STIX Two Text are under the SIL Open Font License. The text to read is from Edward Johnston, Writing and Illuminating, and Lettering, 1906. "
               "Families that stand in are those of the machine the sheet is drawn on. Not shown: emphasis marks and whole pages set downward, which are on the Japanese page, and initials of other shapes, which are on the page of make-up.")
