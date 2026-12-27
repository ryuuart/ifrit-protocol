"""The copy: passages of Moby-Dick, by Herman Melville, 1851, as they were printed, and the words the rest of the page is made of."""

from pathlib import Path
from re import MULTILINE, finditer, split

from sigil.text import hyphenate

BOOK = (Path(__file__).parent / "moby_dick.txt").read_text(encoding="utf-8")
_, *_parts = split(r"^\[(.+)\]\n", BOOK, flags=MULTILINE)
#: Every passage by the name it has in the file, a paragraph to a line.
PASSAGES = {name: words.strip().split("\n") for name, words in zip(_parts[::2], _parts[1::2])}

HEADLINE = "The Greenland whale is deposed, the great sperm whale now reigneth!"
PULLED = "\u201cI am the architect, not the builder.\u201d"

# Chapter 32 sorts the whales as a printer sorts books, by the size of the sheet.
BOOKS = (
    ("Book I. Folio", ("The Sperm Whale", "The Right Whale", "The Fin-Back Whale", "The Hump-backed Whale", "The Razor Back Whale", "The Sulphur Bottom Whale")),
    ("Book II. Octavo", ("The Grampus", "The Black Fish", "The Narwhale", "The Killer", "The Thrasher")),
    ("Book III. Duodecimo", ("The Huzza Porpoise", "The Algerine Porpoise", "The Mealy-mouthed Porpoise")),
)
ROMAN = ("I", "II", "III", "IV", "V", "VI")


def paragraphs(name: str, count: int | None = None, broken: bool = True) -> str:
    """So many paragraphs of a passage, one to a line, with the places its words may be broken at."""
    words = "\n".join(PASSAGES[name][:count])
    return hyphenate(words) if broken else words


def end_of_words(words: str, count: int) -> int:
    """Where the last of the words that open a copy ends, a place a word may be broken at being no end of it."""
    return [word.end() for word in finditer("[\\w\u00ad]+", words)][count - 1]


def spelled(words: str) -> str:
    """Words as they are read: without the places they might have been broken at."""
    return words.replace("\u00ad", "")


def word_at(words: str, place: int) -> str:
    """The word that starts at a place, or what is left of it where it was broken there."""
    return spelled(words[place:].split(maxsplit=1)[0])


def count_to(words: str, place: int) -> int:
    """The number of the word a place lies in, counted from 1."""
    return len(words[:place + 1].split())
