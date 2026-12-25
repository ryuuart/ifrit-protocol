"""The look's values: its colours on paper and on a dark field, its two families, and the sizes of a sheet.

A sheet is ink on warm paper in one family of type, with one red. Red is
for what is live, what changed or what is being spoken of, and for
nothing else; everything beside it is ink, a grey or a flat field.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple
from unicodedata import east_asian_width

__all__ = ["DARK", "MONO", "PALETTE", "SANS", "Measures", "Palette", "measures", "title_classes"]


@dataclass(frozen=True)
class Palette:
    """The colours of the look, as CSS text.

    ``background`` is the ground, ``cell`` the flat field a specimen stands
    on, ``foreground`` the ink of words and heavy rules, ``figure`` that of
    what is drawn, ``ash`` the grey of what is said beside, and ``rule`` a
    hairline, which fills nothing but a track. ``warm`` is the one accent,
    and ``rose`` its tint: an area behind something in the accent, and no
    colour of its own. ``cool`` and ``sky`` are a dark and a middle grey, for
    further bars, dots and shapes that a sheet must tell apart.
    """

    background: str = "#f4f2ed"
    cell: str = "#e2ded2"
    foreground: str = "#141410"
    ash: str = "#66625a"
    rule: str = "#c9c4b8"
    figure: str = "#141410"
    warm: str = "#e4002b"
    cool: str = "#5f5b52"
    rose: str = "#eec4ca"
    sky: str = "#8f897b"


#: The look on paper.
PALETTE = Palette()

#: The look on a dark field, for what gives off light: the same ink and paper the other way round.
DARK = Palette(background="#0c0c0b", cell="#1b1b18", foreground="#f4f2ed", ash="#a19d92", rule="#3b3a35", figure="#f4f2ed",
               warm="#ff2f4e", cool="#c9c4b8", rose="#5e1a28", sky="#8f8a7e")

#: The family lists the look sets text in.
SANS = "'Helvetica Neue', Inter, 'Segoe UI', 'DejaVu Sans', system-ui, sans-serif"
MONO = "Menlo, 'SF Mono', 'JetBrains Mono', 'DejaVu Sans Mono', ui-monospace, monospace"


class Measures(NamedTuple):
    """The size of a title in its three registers and of the line beside it, the margins of the sheet, and the room by a rule.

    ``margin`` is CSS text. ``air`` is the room on each side of a rule
    that parts the sheet's content from its header or its footer.
    """

    title: float
    long_title: float
    longer_title: float
    lead: float
    margin: str
    air: float


def measures(spacious: bool) -> Measures:
    """The look's measures: roomy for a sheet that is read, or close for one that is filled."""
    return Measures(64, 48, 38, 13, "28px 40px 24px", 14) if spacious else Measures(40, 34, 30, 12, "18px 24px 14px", 9)


def title_classes(words: object) -> str:
    """The classes of a title, among them the one that sets many words smaller, so that they keep to one line.

    A character of Chinese, Japanese or Korean takes the room of a little more than two letters.
    """
    letters = sum(2.2 if east_asian_width(character) in "WF" else 1 for character in str(words))
    return "title" if letters <= 26 else "title long" if letters <= 34 else "title longer"
