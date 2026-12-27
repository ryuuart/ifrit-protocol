"""Who says what of a part: every claim on one of its declarations, and where what it was not told comes from.

The tree keeps, for each element, the rules that match it, weakest first. It
does not say which sheet a rule is of or how much its selector weighs, so
those are worked out here: a rule is known for its sheet by being the very
one in it, and is shown in the words its author wrote.
"""

from collections.abc import Iterator
from typing import NamedTuple

from sigil import Graphics, kit
from sigil.color import css
from sigil.elements import INHERITED, Placed, Rule, box, grid, row, span, text

from .voices import RULES, written

INK, RED, GREY, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "rule"))


class Claim(NamedTuple):
    value: str                                  # as it is written
    selector: str
    sheet: str
    place: Placed                               # the element it is stated of

    @property
    def weight(self) -> str:
        """What the selector weighs: its classes, and then whether it names a kind. Of a list, the one that matches is weighed."""
        if not self.selector:
            return "the element"
        borne = {*self.place.element.classes}
        classes = max((len(names) for each in self.selector.split(",") if (names := {*each.strip().split(".")[1:]}) <= borne), default=0)
        return f"{classes} class{'es' * (classes > 1)}" if classes else "no weight" if self.selector == "*" else "a kind"


def says(each: Rule, words: dict[str, str], name: str) -> str | None:
    """What a rule says of a declaration, or of all the sides it is one of, as it is written; of a variable, its value."""
    if name.startswith("--"):
        stated = each.declared.get("variables", {})
        return repr(stated[name[2:]]) if name[2:] in stated else None
    return words.get(name, words.get(name.rpartition("_")[0]))


def claims(placed: Placed, name: str, sheets=RULES) -> list[Claim]:
    """Every claim on a declaration of an element, weakest first, so that the last one has it."""
    found = []
    for each in placed.rules:
        for sheet, rules in sheets.items():
            for at, kept in enumerate(rules):
                if kept is each and (value := says(each, written(sheet)[at][1], name)) is not None:
                    found.append(Claim(value, each.selector, getattr(sheet, "__name__", ""), placed))
    own = placed.element.declared
    if name in own or name[2:] in (own.get("variables") or {}):
        found.append(Claim(repr(own[name]) if name in own else repr(own["variables"][name[2:]]), "", "", placed))
    return found


def source(placed: Placed, name: str, sheets=RULES) -> tuple[Placed | None, list[Claim]]:
    """The nearest element, from one outward, that anything is claimed of by this name, with those claims."""
    while placed is not None:
        found = claims(placed, name, sheets)
        if found and found[-1].value != "None":
            return placed, found
        if name not in INHERITED and not name.startswith("--"):
            break
        placed = placed.parent
    return None, []


def comes_to(placed: Placed, name: str) -> str:
    """What a declaration is at an element, in units and digits, asked of the tree."""
    value = placed.inherited["variables"].get(name[2:]) if name.startswith("--") else placed.inherited.get(name, placed.own.get(name))
    if value is None:
        return {"font_weight": "400", "letter_spacing": "0", "text_transform": "none", "font_variant_caps": "normal", "background": "none", "margin_top": "0"}.get(name, "nothing")
    if name == "font_family":
        return value.split(",")[0].strip("'")
    return f"{value:.4g}" if isinstance(value, (int, float)) else css(value)[:7] if name in ("color", "background") or name.startswith("--") else value


def parts_of(placed: Placed, depth: int = 0) -> Iterator[tuple[Placed, int]]:
    """The parts that have a name, in the order they stand, each with how deep it is among them."""
    if placed.key is not None:
        yield placed, depth
    for child in placed.children:
        yield from parts_of(child, depth + (placed.key is not None))


# How far each word reaches.

LANES = ("color", "font_family", "font_size", "line_height", "--ink", "--accent")
ROW, FIRST = 22, 170


def lanes(pen: Graphics, article: Placed, marked: str) -> None:
    """The article's parts, a row for each, and down them a lane for each word that is handed on.

    A dot is where one is stated and a line how far that reaches. What states
    one again has a line of its own, a step to the right.
    """
    rows, wide = [*parts_of(article)], (pen.width - FIRST) / len(LANES)

    def middle(at: float) -> float:
        return 34 + ROW * at

    def said(words, x, y, color=GREY, weight=400, size=11.5):
        pen.no_stroke()
        pen.fill(color)
        pen.text_style(kit.SANS, size, font_weight=weight, font_variant_numeric="tabular-nums")
        pen.text(words, x, y)

    said("part", 0, 11, size=11)
    for at, (placed, depth) in enumerate(rows):
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.line(0, middle(at) - 11.5, pen.width, middle(at) - 11.5)
        said(placed.key, 14 * depth, middle(at) + 4, RED if placed.key == marked else INK, 700 if placed.key in ("article", marked) else 400)
    for lane, name in enumerate(LANES):
        x = FIRST + lane * wide
        said(f"var({name[2:]})" if name.startswith("--") else name, x + 30, 11, size=11)
        sources = [source(placed, name)[0] for placed, _ in rows]
        for at, (placed, depth) in enumerate(rows):
            reached = [below for below, each in enumerate(sources) if each is placed]
            value = comes_to(placed, name)
            said(value, x + 30, middle(at) + 4, RED if placed.key == marked else INK if reached else GREY, 700 if reached else 400)
            if value.startswith("#"):
                pen.fill(value)
                pen.stroke(HAIR)
                pen.stroke_width(1)
                pen.rect(x + 84.5, middle(at) - 5.5, 11, 11)
            if not reached:
                continue
            own = x + 5 + 8 * depth
            pen.stroke(GREY)
            pen.stroke_width(2)
            pen.line(own, middle(at), own, middle(reached[-1]))
            for below in reached[1:]:
                pen.line(own, middle(below), x + 25, middle(below))
            pen.no_stroke()
            pen.fill(GREY)
            pen.circle(own, middle(at), 4.5)
        stated = sum(each is placed for each, (placed, _) in zip(sources, rows))
        said(f"stated {stated}, taken {len(rows) - stated}", x + 5, middle(len(rows)) + 5, INK)
    pen.stroke(INK)
    pen.stroke_width(1)
    pen.line(0, middle(len(rows)) - 11.5, pen.width, middle(len(rows)) - 11.5)
    said(f"{len(rows)} parts", 0, middle(len(rows)) + 5, INK)


# One part, asked.

ASKED = ("color", "--ink", "font_family", "font_size", "line_height", "font_weight", "letter_spacing", "text_transform", "font_variant_caps", "background", "margin_top")


def claim_line(claim: Claim, won: bool, wide: str = "1fr"):
    """A claim as it is written, struck out where it lost, and by whom it is made."""
    return grid(
        text(claim.value, color=INK if won else GREY, font_weight=700 if won else 400,
             text_decoration=None if won else "line-through"),
        text(claim.sheet or "the element", " ", span(claim.selector, font_family=kit.MONO, font_size=9.5), color=GREY),
        grid_template_columns=f"{wide} 128px", column_gap=8, align_items="baseline")


def inspected(article: Placed, key: str):
    """What each of these words comes to at one part, with every claim on it, weakest first, and whose it is."""
    placed = next(placed for placed, _ in parts_of(article) if placed.key == key)
    rows = []
    for name in ASKED:
        whose, found = source(placed, name)
        said = ("nobody says" if name in INHERITED else "not handed down") if whose is None else "its own" if whose is placed else f"from {whose.key or 'what holds it'}"
        rows.append(box(
            row(text(f"var({name[2:]})" if name.startswith("--") else name, font_weight=700),
                text(comes_to(placed, name), font_weight=700, color=RED), text(said, color=GREY, margin_left="auto"), gap=8),
            (claim_line(each, each is found[-1]) for each in found),
            border_top=(1, "solid", HAIR), padding=(5, 0, 6), gap=2))
    return box(*rows, font_size=11.5, line_height=1.3)
