"""The look on a page: its stylesheet as CSS, and the frame of title, subtitle, content and footer."""

from __future__ import annotations

from sigil import page as html
from sigil.page import Element, column, div, h1, p
from .look import MONO, PALETTE, SANS, Palette, measures

__all__ = ["PAGE_STYLESHEET", "page", "page_stylesheet"]


def page_stylesheet(palette: Palette = PALETTE, *, spacious: bool = True) -> str:
    """The look as CSS for a page, whose classes are those of the pieces that a tree is made of.

    The frame :func:`page` answers is ``.stage``, with ``.title``,
    ``.subtitle``, ``.content`` and ``.footer``. A page writes its own
    ``.section``, ``.label``, ``.caption``, ``.well`` and ``.output``.
    """
    title, lead, margin, _ = measures(spacious)
    return f"""
body {{ color: {palette.foreground}; font-family: {SANS}; font-size: 14px; line-height: 1.4; }}
.stage {{ display: flex; flex-direction: column; width: 100%; height: 100%;
          padding: {margin}; }}
.stage > .title {{ margin: 0; font-size: {title}px; font-weight: 600; letter-spacing: -0.4px; line-height: 1.15; }}
.stage > .subtitle {{ margin: 8px 0 0; font-size: {lead}px; color: {palette.ash}; }}
.stage > .content {{ flex: 1 1 0; min-height: 0; margin-top: 26px; display: flex; flex-direction: column; }}
.stage > .footer {{ margin-top: 10px; font-size: 11px; color: {palette.ash}; }}
h2 {{ margin: 0; font-size: 18px; font-weight: 600; }}
p {{ margin: 0; }}
.label {{ font-size: 11px; letter-spacing: 0.5px; text-transform: uppercase; color: {palette.ash}; }}
.caption {{ font-size: 11px; color: {palette.ash}; }}
.output {{ font-family: {MONO}; font-size: 11px; color: {palette.figure}; font-variant-numeric: tabular-nums; }}
.well {{ background: {palette.cell}; border-radius: 10px; }}
"""


#: The look's stylesheet at its roomier size, for a page's ``stylesheet``.
PAGE_STYLESHEET = page_stylesheet()


def page(*content, title: str | None = None, subtitle: str | None = None, footer: str | None = None,
         **properties) -> Element:
    """The look's page frame: a title and subtitle over content that takes the room left, a footer under."""
    return div(
        h1(title, classes="title") if title else None,
        p(subtitle, classes="subtitle") if subtitle else None,
        column(*content, classes="content"),
        html.footer(footer, classes="footer") if footer else None,
        classes="stage", **properties,
    )
