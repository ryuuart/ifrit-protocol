"""Eight lines of the article that more than one rule speaks of, and what settles each."""

from collections.abc import Callable
from typing import Any, NamedTuple

from sigil import kit
from sigil.elements import Tree, box, grid, image, row, rule, span, text, var

from .articles import OWN_INK
from .claims import GREY, INK, RED, Claim, claims, comes_to, source
from .voices import RULES, book, series

ORDER = ("The element’s own word", "The weight of the selector: classes, then a kind", "The sheet given nearer",
         "The rule written later", "Only then, what is inherited", "And last, what CSS begins with")


class Dispute(NamedTuple):
    name: str
    step: int                                   # which of the order settles it
    asked: str                                  # the declaration
    line: Callable[[], Any]                     # a line of the article, whose key is "line"
    sheets: tuple[Callable[[], list], ...]      # the farther first, with the series' over them all
    said: str


DISPUTES = [
    Dispute("More classes", 2, "color", lambda: text("Nobody on the quay is surprised.", classes="lead urgent", key="line"),
            (lambda: [rule(".lead.urgent", color=var("accent"))], lambda: [rule(".lead", color=var("soft"))]),
            "Two classes weigh more than one, however far off the sheet is."),
    Dispute("A nearer sheet", 3, "font_weight", lambda: text("High water", classes="title", key="line"), (book,),
            "One class each. The series is given to the shelf, the voice to the book."),
    Dispute("Written later", 4, "color", lambda: text("Heights are over the lowest tide.", classes="remark accent", key="line"), (),
            "One class each, in one sheet. What a class is called second in is not asked."),
    Dispute("On the element", 1, "color", lambda: text("has two high waters in it", classes="body follow loud", key="line", color=OWN_INK),
            (lambda: [rule(".body.follow.loud", color=var("accent"))],),
            "It weighs more than any selector, so no voice can mend it."),
    Dispute("Its own, however weak", 5, "color", lambda: text("The moon goes round the way the earth turns.", classes="body", key="line"),
            (lambda: [rule(".article.open.wide", color=var("accent"))], lambda: [rule("*", color=var("soft"))]),
            "A star weighs nothing and still wins: what is inherited is no claim at all."),
    Dispute("Taken back", 5, "font_size", lambda: text("Nobody on the quay is surprised.", classes="lead plain", key="line"),
            (lambda: [rule(".lead.plain", font_size=None)],),
            "None leaves the part with nothing said, and then it takes what is above it."),
    Dispute("All four sides", 2, "padding_left", lambda: box(text("The water does not come in."), classes="quote tight", key="line"),
            (lambda: [rule(".quote", padding_left="4em")], lambda: [rule(".quote.tight", padding="0.4em")]),
            "One word for every side takes away what a weaker rule said of one."),
    Dispute("A name nobody stated", 5, "color", lambda: text("Nobody on the quay is surprised.", classes="lead urgent", key="line"),
            (lambda: [rule(".lead", color=var("accent"))], lambda: [rule(".lead.urgent", color=var("acent"))]),
            "It has won, and has no value. The rule under it is not asked again, and nothing warns."),
]


def in_order():
    """The questions that are asked of two claims, one after another until one of them tells."""
    return grid((row(text(f"{at}", classes="index"), text(words), gap=8, align_items="baseline") for at, words in enumerate(ORDER, 1)),
                grid_template_columns="repeat(6, 1fr)", column_gap=20, font_size=12.5, font_weight=500, line_height=1.25, padding_bottom=14)


def settled(dispute: Dispute):
    """The line as it is set, over every claim on it, the losers struck out, and what the tree says it came to."""
    sheets = {sheet: sheet() for sheet in dispute.sheets if sheet not in RULES}
    inner = dispute.line()
    for sheet in reversed(dispute.sheets[1:]):
        inner = box(inner, stylesheet=sheets[sheet])
    tree = Tree(325, 74, stylesheet=RULES[series])
    tree.render(box(inner, classes="article open wide", key="article", height="100%", justify_content="center", padding=(0, 16),
                    stylesheet=[sheets.get(sheet, RULES.get(sheet)) for sheet in dispute.sheets[:1]]))
    tree.lay_out()
    placed, known = tree.find("line"), RULES | sheets
    own = claims(placed, dispute.asked, known)
    above = [] if dispute.name != "Its own, however weak" else source(tree.find("article"), dispute.asked, known)[1][-1:]
    # What wins with None or with a name that has no value leaves the part to what is above it.
    came = f"{placed.place.padding[3]:g}" if dispute.asked == "padding_left" else comes_to(placed, dispute.asked)

    def by(claim: Claim) -> str:
        if claim.place is not placed:
            return "of the article"
        if not claim.selector:
            return "the element"
        return {series: "the series", book: "the book"}.get(next((sheet for sheet in RULES if claim.sheet == sheet.__name__), None),
                                                            "nearer" if claim.selector in outer else "farther")

    outer = {each.selector for sheet in dispute.sheets[1:] for each in sheets[sheet]}
    return kit.figure(
        image(tree),
        box(*(grid(text(claim.selector or "color=", color=INK if won else GREY, font_weight=700 if won else 400),
                   text(claim.value, color=RED if won else GREY, font_weight=700 if won else 400,
                        text_decoration=None if won else "line-through"),
                   text(by(claim) + (f" · {claim.weight}" if claim.selector else ""), color=GREY, font_family=kit.SANS, text_align="right"),
                   grid_template_columns="116px 86px 1fr", column_gap=6)
              for claim in (*above, *own) for won in (claim is own[-1],)),
            row(text(dispute.asked, color=INK), text("comes to ", span(came, font_weight=700), margin_left="auto", font_family=kit.SANS),
                border_top=(1, "solid", kit.PALETTE.rule), padding_top=4, margin_top=2),
            font_family=kit.MONO, font_size=10, line_height=1.35, gap=1),
        index=dispute.step, label=dispute.name, caption=dispute.said)
