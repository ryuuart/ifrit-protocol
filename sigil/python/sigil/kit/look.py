"""The look's values: its colours on paper and on a dark field, its two families, and the sizes of a sheet.

A sheet is ink on warm paper in one family of type, with one red. Red is
for what is live, what changed or what is being spoken of, and for
nothing else; everything beside it is ink, a grey or a flat field.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

__all__ = ["DARK", "MONO", "PALETTE", "SANS", "SHORT_TITLE", "Measures", "Palette", "measures"]


@dataclass(frozen=True)
class Palette:
    """The colours of the look, as CSS text.

    ``background`` is the ground, ``cell`` the flat field a specimen stands
    on, ``foreground`` the ink of words and heavy rules, ``figure`` that of
    what is drawn, ``ash`` the grey of what is said beside, and ``rule`` a
    hairline. ``warm`` is the one accent. ``cool``, ``rose`` and ``sky`` tell
    further things apart where a sheet must, and are no other hue: a dark
    grey, a tint of the accent and a light grey.
    """

    background: str = "#efece5"
    cell: str = "#e2ded2"
    foreground: str = "#141410"
    ash: str = "#66625a"
    rule: str = "#c9c4b8"
    figure: str = "#141410"
    warm: str = "#e4002b"
    cool: str = "#7d786c"
    rose: str = "#ef8f9c"
    sky: str = "#aaa494"


#: The look on paper.
PALETTE = Palette()

#: The look on a dark field, for what gives off light: the same ink and paper the other way round.
DARK = Palette(background="#0c0c0b", cell="#1b1b18", foreground="#f4f2ed", ash="#a19d92", rule="#3b3a35", figure="#f4f2ed",
               warm="#ff2f4e", cool="#8f8a7e", rose="#f3a3ae", sky="#c9c4b8")

#: The family lists the look sets text in.
SANS = "'Helvetica Neue', Inter, 'Segoe UI', 'DejaVu Sans', system-ui, sans-serif"
MONO = "Menlo, 'SF Mono', 'JetBrains Mono', 'DejaVu Sans Mono', ui-monospace, monospace"


class Measures(NamedTuple):
    """The size of a title, of one of many words and of the line beside them, the margins of the sheet, and the room by a rule.

    ``margin`` is CSS text. ``air`` is the room on each side of a rule
    that parts the sheet's content from its header or its footer.
    """

    title: float
    long_title: float
    lead: float
    margin: str
    air: float


def measures(spacious: bool) -> Measures:
    """The look's measures: roomy for a sheet that is read, or close for one that is filled."""
    return Measures(52, 38, 13, "28px 40px 24px", 14) if spacious else Measures(34, 27, 12, "18px 24px 14px", 9)


#: How many characters a title may have before it is set as a long one.
SHORT_TITLE = 24
