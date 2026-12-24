"""The look's values: its colours, its two families, and the sizes of its title and margins."""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

__all__ = ["MONO", "PALETTE", "SANS", "Measures", "Palette", "measures"]


@dataclass(frozen=True)
class Palette:
    """The colours of the look, as CSS text."""

    background: str = "#0e1013"
    cell: str = "#171a1f"
    foreground: str = "#ede9e0"
    ash: str = "#a6adba"
    rule: str = "#333b47"
    figure: str = "#e6d4ad"
    warm: str = "#efb87e"
    cool: str = "#8bd0bd"
    rose: str = "#e58f84"
    sky: str = "#9fb6e8"


PALETTE = Palette()

#: The family lists the look sets text in.
SANS = "Inter, 'Helvetica Neue', 'Segoe UI', 'DejaVu Sans', system-ui, sans-serif"
MONO = "'SF Mono', Menlo, 'JetBrains Mono', 'DejaVu Sans Mono', ui-monospace, monospace"


class Measures(NamedTuple):
    """The size of a title and of the line under it, the margins of the sheet they head, and the room beside a rule.

    ``margin`` is CSS text. ``air`` is the room on each side of a hairline
    that parts the sheet's content from its header or its footer.
    """

    title: float
    lead: float
    margin: str
    air: float


def measures(spacious: bool) -> Measures:
    """The look's measures: roomy for a sheet that is read, or close for one that is filled."""
    return Measures(30, 13, "32px 40px 24px", 13) if spacious else Measures(22, 11.5, "20px 24px 16px", 8.5)
