"""A house look for sketches: a palette, a type scale and a page frame.

Nothing here is needed to draw. It is what a sketch reaches for when it
wants to look like the others without deciding every colour and size: the
palette as values for a pen, the same look as a style sheet for a page,
and :func:`page`, the frame of title, subtitle, content and footer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import world
from .compose import Element, column, div, footer, h1, p

__all__ = ["Palette", "PALETTE", "SANS", "MONO", "STYLESHEET", "page", "stylesheet", "three_point"]


@dataclass(frozen=True)
class Palette:
    """The colours of the look, as CSS text."""

    ground: str = "#0e1013"
    cell: str = "#171a1f"
    ink: str = "#ede9e0"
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


def stylesheet(palette: Palette = PALETTE, spacious: bool = True) -> str:
    """The look as CSS for a page surface."""
    title, lead, margin = (30, 13, "32px 40px 24px") if spacious else (22, 11.5, "20px 24px 16px")
    return f"""
body {{ color: {palette.ink}; font-family: {SANS}; font-size: 14px; line-height: 1.4; }}
.sheet {{ display: flex; flex-direction: column; width: 100%; height: 100%;
          padding: {margin}; }}
.sheet > h1 {{ margin: 0; font-size: {title}px; font-weight: 600; letter-spacing: -0.4px; line-height: 1.15; }}
.sheet > .lead {{ margin: 8px 0 0; font-size: {lead}px; color: {palette.ash}; }}
.sheet > .content {{ flex: 1 1 0; min-height: 0; margin-top: 26px; display: flex; flex-direction: column; }}
.sheet > footer {{ margin-top: 10px; font-size: 11px; color: {palette.ash}; }}
h2 {{ margin: 0; font-size: 18px; font-weight: 600; }}
p {{ margin: 0; }}
.label {{ font-size: 11px; letter-spacing: 0.5px; text-transform: uppercase; color: {palette.ash}; }}
.caption {{ font-size: 11px; color: {palette.ash}; }}
.readout {{ font-family: {MONO}; font-size: 11px; color: {palette.figure}; font-variant-numeric: tabular-nums; }}
.cell {{ background: {palette.cell}; border-radius: 10px; }}
"""


#: The look's style sheet at its roomier size, for a sketch's ``stylesheet`` setting.
STYLESHEET = stylesheet()


def page(*content, title: str | None = None, subtitle: str | None = None, footer_text: str | None = None,
         **properties) -> Element:
    """The look's page frame: a title and subtitle over content that takes the room left, a footer under."""
    return div(
        h1(title) if title else None,
        p(subtitle, class_="lead") if subtitle else None,
        column(*content, class_="content"),
        footer(footer_text) if footer_text else None,
        class_="sheet", **properties,
    )


def three_point(bearing: float = math.radians(-35.0), elevation: float = math.radians(38.0), *,
                key: float = 9000.0, fill: float = 3500.0, back: float = 4500.0, color="white",
                shadows: bool = False) -> list[world.Sun]:
    """Three suns for a subject at the origin: a key, a fill across from it and a light from behind.

    ``bearing`` is where the key stands around the subject, zero in front
    of it and positive to the viewer's right; ``elevation`` is how high.
    The fill stands lower on the other side and the back light high
    behind. Each strength is in lux.
    """
    def toward_subject(around: float, raised: float) -> tuple[float, float, float]:
        level = math.cos(raised)
        return (-math.sin(around) * level, -math.sin(raised), -math.cos(around) * level)

    return [
        world.sun(toward_subject(bearing, elevation), color=color, illuminance=key, shadows=shadows),
        world.sun(toward_subject(bearing + math.radians(100.0), elevation * 0.4), color=color, illuminance=fill),
        world.sun(toward_subject(bearing + math.radians(200.0), elevation * 1.3), color=color, illuminance=back),
    ]
