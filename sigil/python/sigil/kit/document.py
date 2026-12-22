"""The look on a page: its style sheet as CSS, and the frame of title, subtitle, content and footer."""

from __future__ import annotations

from ..page import Element, column, div, footer, h1, p
from .look import MONO, PALETTE, SANS, Palette, measures

__all__ = ["STYLESHEET", "page", "stylesheet"]


def stylesheet(palette: Palette = PALETTE, spacious: bool = True) -> str:
    """The look as CSS for a page surface."""
    title, lead, margin = measures(spacious)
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


#: The look's style sheet at its roomier size, for a page's ``stylesheet``.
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
