"""Twelve lines of the article that more than one rule speaks of, or none, and what settles each."""

from collections.abc import Callable
from typing import Any, NamedTuple

from sigil import kit
from sigil.elements import Tree, box, grid, image, row, rule, span, text, var

from .articles import OWN_INK
from .claims import GREY, INK, RED, Claim, claims, comes_to
from .voices import RULES, book, interface, night, series

ORDER = ("What the element states itself", "The heavier selector: more classes, then a kind", "The sheet given nearer to the part",
         "The rule that is written later", "If nobody claims it: what is handed down", "If it is not handed down: what CSS begins with")


class Dispute(NamedTuple):
    name: str
    step: int                                   # which of the order settles it
    asked: str                                  # the declaration
    line: Callable[[], Any]                     # a line of the article, whose key is "line"
    said: str
    on_article: tuple[Callable[[], list], ...] = ()     # the sheets that are given to the article, inside the tree that holds the series'
    on_box: Callable[[], list] | None = None    # the sheet that is given to a box round the line, inside the article
    part: str = "line"                          # what is asked
    above: bool = False                         # whether what the article is told is shown over the claims, as it is no claim on the line


def _lead(classes: str = "lead"):
    return text("Nobody on the quay is surprised.", classes=classes, key="line")


DISPUTES = [
    Dispute("On the element", 1, "color", lambda: text("has two high waters in it", classes="body loud", key="line", color=OWN_INK),
            "It beats every selector, so no sheet can change it.", (lambda: [rule(".body.loud", color=var("accent"))],)),
    Dispute("Two classes against one", 2, "color", lambda: _lead("lead urgent"),
            "The heavier selector wins, though its sheet is the farther one.",
            (lambda: [rule(".lead.urgent", color=var("accent"))],), lambda: [rule(".lead", color=var("soft"))]),
    Dispute("A class against a kind", 2, "font_size", _lead,
            "One class beats the name of a kind, from however far away.", (), lambda: [rule("text", font_size="2em")]),
    Dispute("Two selectors in one rule", 2, "color", lambda: text("The moon goes round.", classes="body plain", key="line"),
            "Only the selector that matches is weighed. The three classes beside it count for nothing.",
            (lambda: [rule(".body.plain", color=var("soft"))],), lambda: [rule(".x.y.z, .body", color=var("accent"))]),
    Dispute("One side against all four", 2, "padding_left", lambda: box(text("The water does not come in."), classes="quote tight", key="line"),
            "The stronger rule states every side at once, and so the one side too.",
            (lambda: [rule(".quote", padding_left="4em")],), lambda: [rule(".quote.tight", padding="0.4em")]),
    Dispute("A nearer sheet", 3, "font_weight", lambda: text("High water", classes="title", key="line"),
            "One class each. The series is given to the tree and the book to the article, which is nearer.", (book,)),
    Dispute("Written later", 4, "color", lambda: text("Heights are over the lowest tide.", classes="remark accent", key="line"),
            "One class each, in one sheet. The order of the names in classes= does not matter."),
    Dispute("Night laid over last", 4, "--paper", _lead,
            "Both sheets are given to the article, and night is the later. All that night does rests on this.", (interface, night), part="article"),
    Dispute("Its own, however weak", 5, "color", lambda: text("The moon goes round.", classes="body", key="line"),
            "A star weighs nothing and still wins, for what is handed down is no claim on the line.",
            (lambda: [rule(".article.open", color=var("accent"))],), lambda: [rule("*", color=var("soft"))], above=True),
    Dispute("Taken back", 5, "font_size", lambda: _lead("lead plain"),
            "None wins and leaves the line with nothing said, so it takes the size of the article.",
            (lambda: [rule(".lead.plain", font_size=None)],)),
    Dispute("A name nobody stated", 5, "color", lambda: _lead("lead urgent"),
            "The misspelt name wins and has no value. The rule under it is not asked again, and nothing warns.",
            (lambda: [rule(".lead", color=var("accent"))],), lambda: [rule(".lead.urgent", color=var("acent"))]),
    Dispute("Not handed down", 6, "border_top_width", _lead,
            "A border is never handed down: the article has one, and the line begins with none.",
            (lambda: [rule(".article.open", border_top_width=4, border_top_style="solid", border_top_color=var("accent"))],), above=True),
]


def in_order():
    """The questions that are asked of two claims, one after another until one of them decides."""
    return grid((row(text(f"{at}", classes="index"), text(words), gap=8, align_items="baseline") for at, words in enumerate(ORDER, 1)),
                grid_template_columns="repeat(6, 1fr)", column_gap=20, font_size=12.5, font_weight=500, line_height=1.25, padding_bottom=8)


def settled(dispute: Dispute):
    """The line as it is set, over every claim on it, the losers struck out, and what the tree says it came to."""
    known = {sheet: RULES.get(sheet) or sheet() for sheet in (series, *dispute.on_article, dispute.on_box) if sheet is not None}
    inner = dispute.line()
    if dispute.on_box is not None:
        inner = box(inner, stylesheet=known[dispute.on_box])
    tree = Tree(325, 48, stylesheet=RULES[series])
    tree.render(box(inner, classes="article open", key="article", height="100%", justify_content="center", padding=(0, 16),
                    stylesheet=[known[sheet] for sheet in dispute.on_article]))
    tree.lay_out()
    placed = tree.find(dispute.part)
    own = claims(placed, dispute.asked, known)
    above = claims(tree.find("article"), dispute.asked, known)[-1:] if dispute.above else []
    came = {"padding_left": lambda: f"{placed.place.padding[3]:g}", "border_top_width": lambda: f"{placed.place.border[0]:g}"}.get(
        dispute.asked, lambda: comes_to(placed, dispute.asked))()

    def by(claim: Claim) -> str:
        """Which sheet it is of, where that one is given, and how much it weighs there."""
        if claim.place is not placed:
            return "the article’s own"
        if not claim.selector:
            return "on the element"
        sheet = next(each for each, rules in known.items() if any(kept in rules for kept in placed.rules if kept.selector == claim.selector)
                     and each.__name__ == claim.sheet)
        named = {series: "series, on tree", book: "book, on article", interface: "interface, on article", night: "night, on article"}
        return f"{named.get(sheet, 'on box' if sheet is dispute.on_box else 'on article')} · {claim.weight}"

    return kit.figure(
        image(tree),
        box(*(grid(text(claim.selector or f"{dispute.asked}=", color=INK if won else GREY, font_weight=700 if won else 400),
                   text(claim.value, color=RED if won else GREY, font_weight=700 if won else 400,
                        text_decoration=None if won else "line-through"),
                   text(by(claim), color=INK, font_family=kit.SANS, font_size=11, text_align="right"),
                   grid_template_columns="92px 82px 1fr", column_gap=5)
              for claim in (*above, *own) for won in (bool(own) and claim is own[-1],)),
            row(text(f"var({dispute.asked[2:]})" if dispute.asked.startswith("--") else dispute.asked, color=INK),
                text("comes to ", span(came, font_weight=700), margin_left="auto", font_family=kit.SANS, font_size=11.5),
                border_top=(1, "solid", kit.PALETTE.rule), padding_top=4, margin_top=2),
            font_family=kit.MONO, font_size=10.5, line_height=1.35, gap=1),
        index=dispute.step, label=dispute.name, caption=dispute.said)
