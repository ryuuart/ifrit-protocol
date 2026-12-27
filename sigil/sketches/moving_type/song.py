"""The song: two lines of its chorus as they are printed, and when each letter of them is sung.

"Come, take a trip in my air-ship", words by Ren Shields and music by George Evans, 1904. The notes are read off the printed
sheet. It is a waltz, and the print gives no metronome figure: 144 beats a minute is this sketch's, one beat in ten frames.
"""

from typing import NamedTuple

from sigil import glyphs, motion

from moving_type.drawing import lettering

BEAT, BAR = 10, 30                              # frames
LEAD_IN, LINE, REST = 40, 120, 20               # frames before the first note, of each line, and after the last
SUNG = 2 * LINE
LOOP = LEAD_IN + SUNG + REST
SIZE = 76
COOLS = 9                                       # frames in which a letter that was sung comes to rest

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
    """A letter of a line with the marks beside it, when it is sung and for how long, and how long it takes to settle after that."""

    piece: glyphs.Piece
    marks: tuple[glyphs.Piece, ...]
    opens: float
    lasts: float
    settles: float
    note: int


class Turn(NamedTuple):
    """Where a letter is on a frame: how much of it is sung, how far it has settled since, and whether it is at either now."""

    sung: float
    settled: float
    singing: bool
    settling: bool

    @property
    def moving(self) -> bool:
        return self.singing or self.settling


def sung(line: int) -> tuple[Note, ...]:
    """The notes of a line with their letters. A letter knows its word, and a syllable is less than one, so they are counted off here."""
    left, opens, notes = list(glyphs.split(lettering(WORDS[line], SIZE))), float(line * LINE), []
    for syllable, beats, name in NOTES[line]:
        own, left = left[:len(syllable)], left[len(syllable):]
        notes.append(Note(syllable, opens, beats * BEAT, name, tuple(own)))
        opens += beats * BEAT
    return tuple(notes)


LINES = sung(0), sung(1)


def shared(note: Note, at: int, ends: float) -> list[Letter]:
    """A note among its letters by their widths. A mark has no time of its own, and goes with the letter it stands by."""
    sounds = [piece for piece in note.letters if is_sung(piece)]
    beside: dict[int, list[glyphs.Piece]] = {}
    for piece in note.letters:
        if not is_sung(piece):
            nearest = min(sounds, key=lambda sound: abs(sound.index - piece.index))
            beside.setdefault(nearest.index, []).append(piece)
    letters, opens, wide = [], note.opens, sum(piece.bounds.width for piece in sounds)
    for piece in sounds:
        lasts = note.lasts * piece.bounds.width / wide
        # What has not settled when its line is over goes with it.
        letters.append(Letter(piece, tuple(beside.get(piece.index, ())), opens, lasts, min(COOLS, max(round(ends - opens - lasts, 6), 0)), at))
        opens += lasts
    return letters


def is_sung(piece: glyphs.Piece) -> bool:
    return piece.layout.text[piece.glyphs[0].character].isalpha()


LETTERS = tuple(tuple(letter for at, note in enumerate(line) for letter in shared(note, at, (number + 1) * LINE)) for number, line in enumerate(LINES))


def turn_of(letter: Letter, frame: float) -> Turn:
    """What the letters, their rows and the count of them are all read from. A frame shows what is over by its end."""
    since, after = frame + 1 - letter.opens, frame - letter.opens - letter.lasts
    singing, settling = since > 1e-6 and after < -1e-6, -1e-6 <= after < letter.settles - 1e-6
    return Turn(motion.clamp(since / letter.lasts), motion.clamp((after + 1) / letter.settles) if letter.settles and after >= -1e-6 else 0.0,
                singing, settling)


def note_at(frame: float) -> tuple[int, int] | None:
    """The line and the note that is sung on a frame, or ``None`` in a rest."""
    for line, notes in enumerate(LINES):
        for at, note in enumerate(notes):
            if note.opens <= frame < note.opens + note.lasts:
                return line, at
    return None
