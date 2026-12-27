"""What the sheet sets: William Morris on how a page of his own press is spaced, and what the press printed."""

from sigil import kit
from sigil.text import hyphenate

INK, RED, ROSE, HAIR, GREY, FIELD, PAPER = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "rule", "ash", "cell", "background"))

# A Venetian face, as Morris's own was, whose no-break space is as wide as its space.
FACE = "'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif"
MINCHO = "'Hiragino Mincho ProN', 'Yu Mincho', serif"
HEBREW = "'Times New Roman', 'Arial Hebrew', serif"

# A Note by William Morris on his Aims in Founding the Kelmscott Press, 1895.
PRINCE = ("The punches for all these types, I may mention, were cut for me with great intelligence and skill by "
          "Mr.\u00a0E.\u00a0P.\u00a0Prince, and render my designs most satisfactorily.")
RIVERS = ("Now as to the spacing: First, the ‘face’ of the letter should be as nearly conterminous with the ‘body’ as possible, "
          "so as to avoid undue whites between the letters. Next, the lateral spaces between the words should be (a) no more than is "
          "necessary to distinguish clearly the division into words, and (b) should be as nearly equal as possible. Modern printers, "
          "even the best, pay very little heed to these two essentials of seemly composition, and the inferior ones run riot in "
          "licentious spacing, thereby producing, inter alia, those ugly rivers of lines running about the page which are such a "
          "blemish to decent printing.")
LEADING = ("Third, the whites between the lines should not be excessive; the modern practice of ‘leading’ should be used as little as "
           "possible, and never without some definite reason, such as marking some special piece of printing. The only leading I have "
           "allowed myself is in some cases a ‘thin’ lead between the lines of my Gothic pica type: in the Chaucer and the "
           "double-columned books I have used a ‘hair’ lead, and not even this in the 16mo books.")
MARGINS = ("Lastly, but by no means least, comes the position of the printed matter on the page. This should always leave the inner "
           "margin the narrowest, the top somewhat wider, the outside (fore-edge) wider still, and the bottom widest of all. This rule "
           "is never departed from in mediaeval books, written or printed. Modern printers systematically transgress against it; thus "
           "apparently contradicting the fact that the unit of a book is not one page, but a pair of pages. A friend, the librarian of "
           "one of our most important private libraries, tells me that after careful testing he has come to the conclusion that the "
           "mediaeval rule was to make a difference of 20 per cent. from margin to margin.")
MATTERS = ("Now these matters of spacing and position are of the greatest importance in the production of beautiful books; if they are "
           "properly considered they will make a book printed in quite ordinary type at least decent and pleasant to the eye. The "
           "disregard of them will spoil the effect of the best designed type.")

SPACING = f"{RIVERS} {LEADING} {MARGINS} {MATTERS}"
PAGE = f"{PRINCE}\n{SPACING}"


def broken(words: str) -> str:
    """Words with a soft hyphen wherever English lets one be broken."""
    return hyphenate(words, "en-gb")


def ended_whole(words: str) -> str:
    """Words whose last one in each paragraph is not broken, so that no paragraph ends on the end of a word alone."""
    return "\n".join(f"{before}{space}{last.replace(chr(0xAD), '')}" for before, space, last in (each.rpartition(" ") for each in words.split("\n")))


# Books of the press, as S. C. Cockerell's list has them.
SIGURD = "The Story of Sigurd the Volsung and the Fall of the Niblungs"
NEWS = "News from Nowhere: or, an epoch of rest, by William Morris"
# "The book of the ideal", and who made it: a title for lines that start at the right.
HEBREW_TITLE = "חדשות משום מקום: או עידן של מנוחה, מאת William Morris"
