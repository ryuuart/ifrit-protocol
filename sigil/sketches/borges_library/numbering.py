"""The numbering of the books: a place is a number, the number a text, and the way goes back as well.

Room, wall, shelf and volume are one number. Written in base twenty-five it is as long as a book, and four rounds of a shuffle
that can be undone make the text of it. So no two places hold one text and none is missing, and the shuffle run backwards says
where any text stands.
"""

from functools import cache
from hashlib import shake_256
from math import expm1, log1p

import numpy as np

# What the tale counts.

SIDES, FREE, SHELVES, BOOKS = 6, 2, 5, 32
PAGES, LINES, COLUMNS = 410, 40, 80
# The letters are those of Spanish less k and w, which are foreign to it, q and x, which others can write, and the n with a
# tilde: twenty-two, as many as the tale has, with the space, the comma and the full stop.
SYMBOLS = " abcdefghijlmnoprstuvyz,."
LETTERS = PAGES * LINES * COLUMNS
SIGN = np.zeros(128, np.uint8)                               # the number of a sign, by its code
SIGN[np.frombuffer(SYMBOLS.encode(), np.uint8)] = np.arange(len(SYMBOLS))


def number_of(room, wall, shelf, volume):
    """The one number of a book, from the room, counted from 0, and the rest counted from 1."""
    return ((room * (SIDES - FREE) + wall - 1) * SHELVES + shelf - 1) * BOOKS + volume - 1


def stream(half, turn):
    """As many symbols as half a book holds, which nobody could tell from chance, made of the other half."""
    return np.frombuffer(shake_256(bytes([turn]) + half.tobytes()).digest(LETTERS // 2), np.uint8) % len(SYMBOLS)


def in_signs(number):
    """A number in base twenty-five, its least sign first."""
    signs = []
    while number:
        number, sign = divmod(number, len(SYMBOLS))
        signs.append(sign)
    return signs


def spelled(number):
    """A number as the books would write it, in their own signs."""
    return "".join(SYMBOLS[sign] for sign in reversed(in_signs(number)))


def text_of(number):
    """The text of a book: its number in base twenty-five, each half shuffled by the other four times over."""
    digits = np.zeros(LETTERS, np.uint8)
    signs = in_signs(number)
    digits[:len(signs)] = signs
    one, other = digits[:LETTERS // 2], digits[LETTERS // 2:]
    for turn in range(4):
        one, other = other, (one + stream(other, turn)) % len(SYMBOLS)
    return np.concatenate([one, other])


def digits_of(written):
    """The number of a text, as its digits in base twenty-five from the least: the same shuffle, undone."""
    one, other = written[:LETTERS // 2], written[LETTERS // 2:]
    for turn in reversed(range(4)):
        one, other = (other + len(SYMBOLS) - stream(one, turn)) % len(SYMBOLS), one
    return np.concatenate([one, other])


def address_of(text):
    """Where a text of a whole book stands: room, wall, shelf and volume."""
    digits = digits_of(SIGN[np.frombuffer(text.encode(), np.uint8)])
    number = 0
    for sign in digits[:int(np.flatnonzero(digits)[-1]) + 1][::-1].tolist():
        number = number * len(SYMBOLS) + sign
    number, volume = divmod(number, BOOKS)
    number, shelf = divmod(number, SHELVES)
    room, wall = divmod(number, SIDES - FREE)
    return room, wall + 1, shelf + 1, volume + 1


def check(sought, start, place):
    """Refuses words that no book here can hold, and a place that is none."""
    for word in sought:
        if strange := set(word) - set(SYMBOLS):
            raise ValueError(f"no book of this library holds {word!r}: {' and '.join(sorted(strange))} cannot be written in {SYMBOLS!r}")
    if start < 1 or not all(1 <= chosen <= most for chosen, most in zip(place, (2, SHELVES, BOOKS), strict=True)):
        raise ValueError(f"START {start} and PLACE {place} name no book that he can open here: rooms count from 1, and a place is wall 1 or 2, "
                         f"since the cut takes the others away, shelf 1 to {SHELVES} and volume 1 to {BOOKS}")


class Search:
    """The traveller's search: in every room from the first he opens the volume at one place, and looks how much of a word stands
    in it; when a word is found whole he looks for the next."""

    def __init__(self, sought, start, place):
        check(sought, start, place)
        self.sought, self.start, self.place = sought, start, place
        self.opened = cache(self.opened)

    def opened(self, room):
        """The word he looks for in a room, the page where most of it stands and that page's text, how many letters of the word
        stand there, the line and the column where, and which word is next; and the address of the book, worked out again from
        nothing but its text."""
        turn = 0 if room <= self.start else self.opened(room - 1)[-2]
        word = self.sought[turn % len(self.sought)]
        book = np.frombuffer(SYMBOLS.encode(), np.uint8)[text_of(number_of(room, *self.place))].tobytes().decode()
        matched = next(count for count in range(len(word), 0, -1) if word[:count] in book)
        page, place = divmod(book.index(word[:matched]), LINES * COLUMNS)
        leaf = book[page * LINES * COLUMNS:(page + 1) * LINES * COLUMNS]
        return word, page + 1, leaf, matched, divmod(place, COLUMNS), turn + (matched == len(word)), address_of(book)


def holds(long):
    """In one book of how many a given word of so many letters stands, on the average: it can begin at nearly every letter of a book, and
    each time chance has to give all of it."""
    return 1 / -expm1((LETTERS - long + 1) * log1p(-len(SYMBOLS)**-long))


def grouped(number):
    """A whole number with its figures in threes, from ten thousand on."""
    return str(number) if number < 10000 else f"{number:,}".replace(",", " ")
