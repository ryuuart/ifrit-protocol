"""The look on a page: its stylesheet as CSS, and the frame of title, subtitle, content and footer."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from sigil import page as html
from sigil.page import Element, column, div, h1, header, p
from .look import MONO, PALETTE, SANS, Palette, measures, title_classes

__all__ = ["PAGE_STYLESHEET", "page", "page_stylesheet"]


def _properties(palette: Palette) -> str:
    """A palette as custom properties of CSS."""
    return " ".join(f"--{name}: {color};" for name, color in asdict(palette).items())


def page_stylesheet(palette: Palette = PALETTE, *, spacious: bool = True) -> str:
    """The look as CSS for a page, whose classes are those of the pieces that a tree is made of.

    The frame :func:`page` answers is ``.stage``, with ``.header``,
    ``.title``, ``.subtitle``, ``.content`` and ``.footer``. A page writes its
    own ``.section`` under a ``.head`` with a ``.heading``, a ``.note`` and a
    ``.code``, and its own ``.label``, ``.caption``, ``.output``, ``.index``,
    ``.number`` and ``.well``. The colours are the custom properties
    ``--foreground``, ``--ash``, ``--warm`` and so on, each named as the
    palette names it.
    """
    title, long_title, longer_title, lead, margin, air = measures(spacious)
    return f"""
body {{ {_properties(palette)} background: {palette.background}; color: var(--foreground); font-family: {SANS};
       font-size: 13px; line-height: 1.3; }}
.stage {{ display: flex; flex-direction: column; width: 100%; height: 100%; padding: {margin}; }}
.header {{ display: flex; flex-wrap: wrap; align-items: flex-end; column-gap: 20px; row-gap: 6px; margin-bottom: 20px; }}
.header.ruled {{ margin-bottom: {air}px; padding-bottom: {air - 4}px; border-bottom: 3px solid var(--foreground); }}
.title {{ flex: 10000 0 auto; margin: 0 0 0 -0.015em; font-size: {title}px; font-weight: 700; letter-spacing: -0.045em;
         line-height: 0.95; }}
.title.long {{ font-size: {long_title}px; }}
.title.longer {{ font-size: {longer_title}px; }}
.subtitle {{ flex: 1 1 calc(33.3333% - 13.3333px); font-size: {lead}px; }}
.content {{ flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; gap: 24px; }}
.footer {{ margin-top: 10px; font-size: 11px; color: var(--ash); }}
.footer.ruled {{ margin-top: {air}px; padding-top: {air - 5}px; border-top: 1px solid var(--rule); }}
h2, p {{ margin: 0; font-size: 13px; }}
.section {{ display: flex; flex-direction: column; gap: 12px; padding-top: 8px; border-top: 3px solid var(--foreground); }}
.section.minor {{ gap: 8px; padding-top: 7px; border-top-width: 1px; }}
.head {{ display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 10px; row-gap: 2px; }}
.heading {{ margin: 0; font-size: 15px; font-weight: 700; letter-spacing: -0.01em; }}
.heading.minor {{ font-size: 12.5px; letter-spacing: 0; }}
.note {{ flex: 1 1 auto; font-size: 12px; color: var(--ash); }}
.label {{ font-size: 12.5px; font-weight: 500; line-height: 1.2; }}
.code {{ font-family: {MONO}; font-size: 11px; line-height: 1.25; color: var(--ash); }}
.code.far {{ margin-left: auto; }}
.caption {{ font-size: 11px; color: var(--ash); }}
.index {{ padding: 1px 5px; font-size: 10.5px; font-weight: 700; background: var(--foreground); color: var(--background); }}
.output {{ font-size: 11px; font-weight: 500; color: var(--foreground); font-variant-numeric: tabular-nums; }}
.number {{ font-size: 168px; font-weight: 700; letter-spacing: -0.03em; line-height: 0.8; color: var(--warm);
          font-variant-numeric: tabular-nums; }}
.number.minor {{ font-size: 34px; font-weight: 500; letter-spacing: -0.02em; line-height: 1; color: var(--foreground); }}
.well {{ background: var(--cell); }}
"""


#: The look's stylesheet at its roomier size, for a page's ``stylesheet``.
PAGE_STYLESHEET = page_stylesheet()


def page(*content, title: str | None = None, subtitle: str | None = None, footer: str | None = None,
         ruled: bool = True, **properties) -> Element:
    """The look's page frame: a title with its subtitle beside it, over content that takes the room left, a footer under.

    ``ruled`` draws a heavy rule under the title, unless what the page opens
    with is a ``.section``, which has its own, and a hairline over the footer.
    """
    held = column(*content, classes="content")
    return div(
        header(h1(title, classes=title_classes(title)) if title else None,
               p(subtitle, classes="subtitle") if subtitle else None,
               classes="header ruled" if ruled and not _opens_with_a_section(held) else "header") if title or subtitle else None,
        held,
        html.footer(footer, classes="footer ruled" if ruled else "footer") if footer else None,
        classes="stage", **properties,
    )


def _opens_with_a_section(element: Any) -> bool:
    """Whether the first element in another, or the first in that, is a section."""
    while isinstance(element, Element) and element.children:
        element = element.children[0]
        if isinstance(element, Element) and "section" in element.attributes.get("class", "").split():
            return True
    return False
