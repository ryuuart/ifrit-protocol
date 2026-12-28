"""The last paragraph of On the Origin of Species as it stood in 1859, on pages 489 and 490, and what is known of its words.

The six editions of the author's life differ in this paragraph in seven places. Where the index of 1859 has a thing, the
page is the index's.
"""

from typing import NamedTuple

TEXT = (
    "It is interesting to contemplate an entangled bank, clothed with many plants of many kinds, with birds singing on the "
    "bushes, with various insects flitting about, and with worms crawling through the damp earth, and to reflect that these "
    "elaborately constructed forms, so different from each other, and dependent on each other in so complex a manner, have "
    "all been produced by laws acting around us. These laws, taken in the largest sense, being Growth with Reproduction; "
    "Inheritance which is almost implied by reproduction; Variability from the indirect and direct action of the external "
    "conditions of life, and from use and disuse; a Ratio of Increase so high as to lead to a Struggle for Life, and as a "
    "consequence to Natural Selection, entailing Divergence of Character and the Extinction of less-improved forms. Thus, "
    "from the war of nature, from famine and death, the most exalted object which we are capable of conceiving, namely, the "
    "production of the higher animals, directly follows. There is grandeur in this view of life, with its several powers, "
    "having been originally breathed into a few forms or into one; and that, whilst this planet has gone cycling on according "
    "to the fixed law of gravity, from so simple a beginning endless forms most beautiful and most wonderful have been, and "
    "are being, evolved."
)
#: The last sentence but one word, which the sections set by itself.
LAST = TEXT[TEXT.index("There is grandeur"):]
LAWS = TEXT[TEXT.index("These laws"):TEXT.index(" Thus, from")]

FACE = "'Hoefler Text', 'Iowan Old Style', Baskerville, Georgia, serif"


def place(phrase: str, words: str = TEXT) -> tuple[int, int]:
    """Where a phrase begins and ends in the words, counted in characters."""
    start = words.index(phrase)
    return start, start + len(phrase)


class Term(NamedTuple):
    """A thing the paragraph writes with a capital, by the words the index of 1859 has it under, and the page."""

    words: str
    indexed: str
    page: int


TERMS = [
    Term("Growth with Reproduction", "Reproduction, rate of", 63), Term("Inheritance", "Inheritance, laws of", 12),
    Term("Variability", "Variation, laws of", 131), Term("Ratio of Increase", "Increase, rate of", 63),
    Term("Struggle for Life", "Struggle for existence", 60), Term("Natural Selection", "Selection, natural", 80),
    Term("Divergence of Character", "Divergence of character", 111), Term("Extinction", "Extinction", 109),
]

EDITIONS = (1859, 1860, 1861, 1866, 1869, 1872)


class Variant(NamedTuple):
    """A place where the editions differ: the phrase of 1859 it is looked up by, and what each edition that changed it has."""

    phrase: str
    first: str
    changed: dict[int, str]


VARIANTS = [
    Variant("an entangled", "an", {1869: "a"}),
    Variant("entangled", "entangled", {1869: "tangled"}),
    Variant("on each other", "on each other", {1872: "upon each other"}),
    Variant("Inheritance", "Inheritance", {1860: "Inheritrnce", 1861: "Inheritance"}),
    Variant("Variability", "Variability", {1866: "variability", 1869: "Variability"}),
    Variant("disuse;", "disuse;", {1872: "disuse:"}),
    Variant("breathed", "breathed into", {1860: "breathed by the Creator into"}),
]
