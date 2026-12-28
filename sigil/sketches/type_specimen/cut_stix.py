"""Cuts STIX Two Text down to what the specimen sets of it, as three fonts beside this file. Run by a Python that has fonttools:

    python cut_stix.py <STIXTwoText.ttf> <STIXTwoText-Italic.ttf>

The roman and the italic keep their axis of weight, the letters of Latin and Greek, and every form the sheet asks for. The
third is the roman at one weight, so that a family can be registered that has truly neither a bold nor an italic.
"""

import sys
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FORMS = ["kern", "mark", "mkmk", "ccmp", "liga", "locl", "smcp", "c2sc", "onum", "pnum", "tnum", "lnum", "frac", "numr", "dnom",
         "sups", "subs", "case", "rvrn"]
LETTERS = [*range(0x20, 0x17F), *range(0x391, 0x3CA), 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2044, 0x2212, 0x20AC,
           0x1E9E, 0xFB00, 0xFB01, 0xFB02, 0xFB03, 0xFB04]


def cut(source: str, target: str, weight: float | None = None) -> None:
    font = TTFont(source)
    options = Options(layout_features=FORMS, name_IDs=["*"], notdef_outline=True, hinting=False)
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=LETTERS)
    subsetter.subset(font)
    if weight is not None:
        font = instantiateVariableFont(font, {"wght": weight})
    font.save(Path(__file__).parent / target)


if __name__ == "__main__":
    roman, italic = sys.argv[1:]
    cut(roman, "STIXTwoText.ttf")
    cut(italic, "STIXTwoText-Italic.ttf")
    cut(roman, "STIXTwoText-Regular.ttf", weight=400)
