"""The song: two lines of its chorus as they are printed, and when each letter of them is sung.

"Come, take a trip in my air-ship", words by Ren Shields and music by George Evans, 1904. The notes are read off the printed
sheet. It is a waltz, and the print gives no metronome figure: 144 beats a minute is this sketch's, one beat in ten frames.
"""

from typing import NamedTuple

from sigil import glyphs

from moving_type.drawing import lettering

BEAT, BAR = 10, 30                              # frames
LEAD_IN, LINE, REST = 40, 120, 20               # frames before the first note, of each line, and after the last
SUNG = 2 * LINE
LOOP = LEAD_IN + SUNG + REST
SIZE = 76

# A syllable, how many beats it is held for, and its note.
NOTES = (
    (("Come,", 1, "F4"), ("take", 1, "D4"), ("a", 1, "E♭4"), ("trip", 1, "F4"), ("in", 1, "G4"), ("my", 1, "B♭4"),
     ("air", 3, "D5"), ("ship,", 3, "B♭4")),
    (("Come,", 1, "C5"), ("take", 1.5, "C5"), ("a", 0.5, "C5"), ("sail", 1, "C5"), ("’mong", 1.5, "E♭5"), ("the", 0.5, "C5"),
     ("stars,", 4, "G4")),
)
WORDS = tuple(" ".join(syllable for syllable, _, _ in line).replace("air ship", "airship") for line in NOTES)
HALF_TONES = {"D4": 2, "E♭4": 3, "F4": 5, "G4": 7, "B♭4": 10, "C5": 12, "D5": 14, "E♭5": 15}


class Note(NamedTuple):
    """A syllable: when it is sung and for how long, in frames, its name and its letters."""

    syllable: str
    opens: float
    lasts: float
    name: str
    letters: tuple[glyphs.Piece, ...]


class Letter(NamedTuple):
    """A letter of a line: when it is sung and for how long, which is an equal share of its note."""

    piece: glyphs.Piece
    opens: float
    lasts: float
    note: int


def sung(line: int) -> tuple[Note, ...]:
    """The notes of a line with their letters. A letter knows its word, and a syllable is less than one, so they are counted off here."""
    left, opens, notes = list(glyphs.split(lettering(WORDS[line], SIZE))), float(line * LINE), []
    for syllable, beats, name in NOTES[line]:
        own, left = left[:len(syllable)], left[len(syllable):]
        notes.append(Note(syllable, opens, beats * BEAT, name, tuple(own)))
        opens += beats * BEAT
    return tuple(notes)


LINES = sung(0), sung(1)
LETTERS = tuple(tuple(Letter(piece, note.opens + note.lasts * place / len(note.letters), note.lasts / len(note.letters), at)
                      for at, note in enumerate(line) for place, piece in enumerate(note.letters)) for line in LINES)


def note_at(frame: float) -> tuple[int, int] | None:
    """The line and the note that is sung on a frame, or ``None`` in a rest."""
    for line, notes in enumerate(LINES):
        for at, note in enumerate(notes):
            if note.opens <= frame < note.opens + note.lasts:
                return line, at
    return None
