"""How it is said: a sheet for the series, and five that say only what they have otherwise.

A voice is a function that answers its rules, so that a page can show them as
they are written here, those that make it that voice first. Every size in them
but the breadth of a hairline is in ems of the article's, and so ``font_size``
on ``.article`` alone makes a voice larger or smaller.
"""

import ast
from functools import cache
from typing import NamedTuple

from sigil import kit
from sigil.color import rgba
from sigil.elements import Rule, Tree, rule, var


def series():
    return [
        rule(".article", font_family="Georgia, serif", font_size=13, line_height=1.4, color=var("ink"), background=var("paper"),
             padding="1.4em", gap="0.75em", hyphenate_limit_chars=99,
             variables={"paper": "#f8f4ea", "ink": "#141410", "soft": "#6b675e", "accent": "#b3261e", "hair": "#c9c2b2"}),
        rule(".eyebrow", font_size="0.8em", letter_spacing="0.08em", text_transform="uppercase", color=var("soft")),
        rule(".title", font_size="2.6em", line_height=1, font_weight=700, letter_spacing="-0.02em"),
        rule(".lead", font_size="1.25em", line_height=1.3),
        rule(".bar", height=1, background="currentcolor", opacity=0.3),
        rule(".figure", height="7em", flex_shrink=0, color=var("accent")),
        rule(".head", font_size="1.15em", font_weight=700, margin_top="0.4em"),
        rule(".head.entry", margin_top=0),
        rule(".list", gap="0.3em"),
        rule(".marker", width="1.2em", flex_shrink=0),
        rule(".item", flex_grow=1, flex_basis=0),
        rule(".waters", grid_template_columns="1fr auto 1fr", font_size="0.9em", font_variant_numeric="tabular-nums"),
        rule(".boats", grid_template_columns="4.2em 1fr", font_variant_numeric="tabular-nums"),
        rule(".cell", padding=("0.25em", 0), border_top=(1, "solid", var("hair"))),
        rule(".measure", text_align="right"),
        rule(".measure.first", text_align="left"),
        rule(".stanza", gap="0.15em"),
        rule(".verse", padding_left="1.2em", text_indent="-1.2em"),
        rule(".quote", padding=(0, "1.2em"), gap="0.4em", color=var("accent")),
        rule(".margin", font_size="0.8em", color=var("soft")),
        rule(".remark", font_size="0.85em", color=var("soft")),
        rule(".accent", color=var("accent")),
        rule(".foot", font_size="0.8em", color=var("soft"), margin_top="auto"),
    ]


def book():
    return [
        rule(".article", font_family="'Iowan Old Style', Georgia, serif", font_size=14, font_variant_numeric="oldstyle-nums"),
        rule(".title", font_weight=400, font_style="italic", letter_spacing=0),
        rule(".follow", text_indent="1.4em", margin_top="-0.75em"),
        rule(".eyebrow", font_size="1em", font_variant_caps="all-small-caps", text_transform="none"),
        rule(".head", font_weight=400, font_variant_caps="small-caps"),
        rule(".body", text_align="justify"),
    ]


def newspaper():
    return [
        rule(".article", font_family="'Times New Roman', Times, serif", font_size=14, line_height=1.2, gap="0.62em"),
        rule(".title", font_size="3.42em", line_height=0.92, letter_spacing="-0.04em"),
        rule(".body", column_count=2, column_gap="1.2em", column_rule=(1, "#14141044")),
        rule(".body, .item", text_align="justify", hyphenate_limit_chars=5),
        rule(".eyebrow", color=var("ink"), padding=("0.3em", 0), border_top=("0.25em", "solid", "currentcolor"),
             border_bottom=(1, "solid", "currentcolor")),
        rule(".quote", padding=("0.4em", 0), border_top=(1, "solid", "currentcolor"), border_bottom=(1, "solid", "currentcolor")),
    ]


def interface():
    return [
        rule(".article", font_family="'SF Pro Text', system-ui", line_height=1.35, padding="1.2em",
             variables={"paper": "#ffffff", "accent": "#0a66d8", "soft": "#6f6f76", "hair": "#e3e3e8"}),
        rule(".title", font_size="2em", letter_spacing="-0.03em"),
        rule(".list", background="#f2f2f5", border_radius="0.75em", padding="0.8em"),
        rule(".quote", background="#0a66d814", border_radius="0.75em", padding="0.8em"),
        rule(".eyebrow", text_transform="none", letter_spacing=0, color=var("accent"), font_weight=600),
    ]


def poster():
    return [
        rule(".article", font_family="'Helvetica Neue', Arial, sans-serif", font_size=12.2, padding="1.15em",
             variables={"paper": "#cf0024", "ink": "#ffffff", "soft": "#ffffff", "accent": "#ffe24a", "hair": "#ffffff66"}),
        rule(".title", font_size="7.5em", line_height=0.78, letter_spacing="-0.07em"),
        rule(".lead", font_size="1.7em", line_height=1.05, font_weight=700, letter_spacing="-0.02em"),
        rule(".bar", height="0.5em", opacity=1),
    ]


def night():
    return [
        rule(".article", variables={"paper": "#0e1420", "ink": "#dfe6f5", "soft": "#8593b4", "accent": "#ffb84d", "hair": "#2b3650"}),
    ]


def mended():
    return [rule(".list", background=var("hair"))]


class Voice(NamedTuple):
    """A name, and the sheets given to an article, the later laid over the earlier, all of them nearer to it than the series'."""
    name: str
    sheets: tuple

    @property
    def rules(self) -> list[Rule]:
        return [each for sheet in self.sheets for each in RULES[sheet]]


RULES = {sheet: sheet() for sheet in (series, book, newspaper, interface, poster, night, mended)}
BOOK = Voice("A book", (book,))
NEWSPAPER = Voice("A newspaper", (newspaper,))
INTERFACE = Voice("An interface", (interface,))
POSTER = Voice("A poster", (poster,))
NIGHT = Voice("Night, over the book", (book, night))
VOICES = BOOK, NEWSPAPER, INTERFACE, POSTER, NIGHT


def set_in(voice: Voice, content, wide: float, high: float, **stated) -> Tree:
    """A text in a voice, on a tree of its own that the series' sheet is given to: each part of it can then be asked."""
    tree = Tree(wide, high, stylesheet=RULES[series])
    tree.render(content(stylesheet=voice.rules, **stated))
    tree.lay_out()
    return tree


@cache
def written(sheet) -> list[tuple[str, dict[str, str]]]:
    """The rules of a sheet as their author wrote them: each selector, and the words of each declaration."""
    calls = [each for each in ast.walk(ast.parse(kit.source(sheet)))
             if isinstance(each, ast.Call) and getattr(each.func, "id", None) == "rule"]
    return [(call.args[0].value, {each.arg: ast.unparse(each.value) for each in call.keywords})
            for call in sorted(calls, key=lambda call: (call.lineno, call.col_offset))]


def words_of(each: Rule, words: dict[str, str]) -> int:
    """How many declarations a rule states as its author wrote them, where one for a whole border is one and each variable is one."""
    return sum(len(each.declared["variables"]) if name == "variables" else 1 for name in words)


def told(sheet) -> int:
    """How many declarations a sheet states."""
    return sum(words_of(each, words) for each, (_, words) in zip(RULES[sheet], written(sheet)))


def _lightness(color: str) -> float:
    channels = (each / 12.92 if each <= 0.04045 else ((each + 0.055) / 1.055) ** 2.4 for each in rgba(color)[:3])
    return sum(share * each for share, each in zip((0.2126, 0.7152, 0.0722), channels))


def contrast(ink: str, ground: str) -> float:
    """How far an ink stands off its ground, as it is counted for the web: words want 4.5, and 1 cannot be seen."""
    dark, light = sorted(map(_lightness, (ink, ground)))
    return (light + 0.05) / (dark + 0.05)
