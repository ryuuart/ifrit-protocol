"""The ways to place: every way with few things, with many and with unequal ones, what growing and shrinking come to, and boxes out of the flow."""

from collections.abc import Callable, Sequence
from math import inf
from re import findall
from typing import Any, NamedTuple

from sigil import kit, use_bounds
from sigil.arrange import Rectangle
from sigil.elements import Element, box, canvas, grid, row, rule, text
from sigil.signals import computed
from sigil.text import layout
from . import lakes

GAP, SIDE = 8, 6                        # px between two cards, and at each side of a word in one
LETTERS = {"font_family": kit.SANS, "font_size": 11, "font_weight": 500, "font_variant_numeric": "tabular-nums"}
PAD, ROOM = 8, 84                       # how high each field is
RED, INK, ASH, HAIR, CELL, PAPER = (getattr(kit.PALETTE, name) for name in ("warm", "figure", "ash", "rule", "cell", "background"))

#: What is placed, by how it is made up: a few names, a year of months, and kinds of power station by their names as they come.
CONTENTS: dict[str, list[str]] = {
    "Few": ["Valais", "Grisons", "Ticino"],
    "Many": [month[:3] for month in lakes.MONTHS],
    "Unequal": ["Wind", "Konventionell-thermische Kraftwerke", "Fernheizkraftwerke", "Kernkraft"],
}

SPANS = "span 1", "span 2", "span 1"

#: The ways: what each is for, and its call. A way is a function of its cards, so that any goes with any contents.
WAYS: dict[str, tuple[Callable[[list[Element]], Element], str]] = {
    "One under another": (lambda cards: box(cards, gap=GAP), "A box stacks what it holds, each as wide as the box. What is too much runs out at the foot."),
    "Side by side": (lambda cards: row(cards, gap=GAP), "Each as wide as its word, and narrower where it can be broken. What is still too much runs out."),
    "An even share": (lambda cards: row((box(card, flex=1) for card in cards), gap=GAP),
                      "Each grows from nothing, so all are as wide, but for one whose word is wider than its share."),
    "A share of what is left": (lambda cards: row((box(card, flex="1 1 auto") for card in cards), gap=GAP),
                                "Each grows from its word by the same amount, so a long word keeps its lead."),
    "On to a next line": (lambda cards: row(cards, gap=GAP, flex_wrap="wrap"), "What finds no room begins a line. Nothing is made wider or narrower."),
    "And each line filled": (lambda cards: row((box(card, flex="1 1 60px") for card in cards), gap=GAP, flex_wrap="wrap"),
                             "Each line shares out its own room, so the last is of other widths than those over it."),
    "Three tracks": (lambda cards: grid(cards, gap=GAP, grid_template_columns="repeat(3, 1fr)"),
                     "1fr is minmax(auto, 1fr): a track is never narrower than its longest word, and takes that from the others."),
    "Tracks by share, from nothing": (lambda cards: grid(cards, gap=GAP, grid_template_columns="minmax(0, 1fr) minmax(0, 2fr) minmax(0, 1fr)"),
                                      "One, two and one, whatever stands in them. A word that is too long runs out of its card."),
    "As many tracks as go in": (lambda cards: grid(cards, gap=GAP, grid_template_columns="repeat(auto-fill, minmax(50px, 1fr))"),
                                "Tracks of 50 and more. Those with nothing in them are kept."),
    "And the empty ones closed": (lambda cards: grid(cards, gap=GAP, grid_template_columns="repeat(auto-fit, minmax(50px, 1fr))"),
                                  "The same, but few things share the whole width."),
    "Some two tracks wide": (lambda cards: grid((box(card, grid_column=span) for card, span in zip(cards, SPANS * 4)),
                                                gap=GAP, grid_template_columns="repeat(6, minmax(0, 1fr))", grid_auto_flow="row dense"),
                             "One in three spans two. dense goes back to fill a hole, so June stands before May."),
}

STYLESHEET = [
    rule(".card", padding=(2, SIDE), background=INK, color=PAPER, line_height="13px", **LETTERS),
    rule(".room", background=CELL, position="relative", overflow="hidden", padding=PAD),
    rule(".measures", font_size=10.5, color=ASH, font_variant_numeric="tabular-nums"),
]


def card(words: Any, **declared: Any) -> Element:
    return text(words, classes="card", **declared)


class Edges(NamedTuple):
    """Where a thing stands on the page, by its four edges."""

    left: float
    top: float
    right: float
    bottom: float

    @classmethod
    def of(cls, at: Rectangle) -> "Edges":
        return cls(at.x, at.y, at.x + at.width, at.y + at.height)


def between(stands: Sequence[Edges]) -> list[Edges]:
    """The gaps: what lies between a card and the nearest one after it, across and down, where that is no more than a gap."""
    found = []
    for one in stands:
        for other in stands:
            top, bottom, left, right = max(one.top, other.top), min(one.bottom, other.bottom), max(one.left, other.left), min(one.right, other.right)
            if 0 < other.left - one.right < GAP + 1.5 and top < bottom:
                found.append(Edges(one.right, top, other.left, bottom))
            elif 0 < other.top - one.bottom < GAP + 1.5 and left < right:
                found.append(Edges(left, one.bottom, right, other.top))
    return found


def tried(way: Callable[[list[Element]], Element], words: list[str]) -> Element:
    """A way with some contents, the gaps it left in red, and how wide each thing came to stand."""
    cards = [card(word) for word in words]
    longest = [max(layout(part, **LETTERS).width for part in findall(r"[^\s-]+-?", word)) + 2 * SIDE for word in words]      # what cannot be broken, in its padding
    def gaps(pen):
        pen.no_stroke()
        pen.fill(RED)
        for gap in between([Edges.of(each()) for each in stand]):
            pen.rect(gap.left - at().x, gap.top - at().y, gap.right - gap.left, gap.bottom - gap.top)
    room = box(canvas(gaps, position="absolute", inset=0), way(cards), classes="room", height=ROOM)
    at, stand = use_bounds(room), [use_bounds(each) for each in cards]

    def told() -> str:
        here, all_of = Edges.of(at()), [Edges.of(each()) for each in stand]
        widths = [round(each.right - each.left) for each in all_of]
        lines = len({round(each.top) for each in all_of})
        said = " · ".join(map(str, widths)) if len(widths) < 6 else f"{min(widths)} to {max(widths)} wide" if min(widths) < max(widths) else f"all {widths[0]} wide"
        if len(widths) > 5 and lines > 1:
            said += f", in {lines} lines"
        across = max(each.right for each in all_of) - (here.right - PAD)
        down = max(each.bottom for each in all_of) - (here.bottom - PAD)
        out, word = max((long - (each.right - each.left), word) for long, each, word in zip(longest, all_of, words))
        return (said + (f", {across:.0f} too wide" if across > 0.6 else "") + (f", {down:.0f} too high" if down > 0.6 else "")
                + (f"; {word.split()[0]} runs {out:.0f} out of its card" if out > 0.6 else ""))
    return box(room, text(computed(told), classes="measures"), gap=3, min_width=0)


def aligned(alignment: str) -> Element:
    """A figure, its unit and two lines of a caption in one row, each over its own box, and in red the line that they share."""
    large = dict(font_family=kit.SANS, font_size=50, font_weight=700, line_height=1.1)
    things = [text("73.1", **large), text("%", font_size=22, line_height=1.1), text("of 8 895 GWh,\non 7 September", font_size=11, line_height="14px")]
    for thing in things:
        thing.background, thing.padding = HAIR, (0, 5)
    room = box(row(things, gap=GAP, align_items=alignment), classes="room", height=ROOM, justify_content="center")
    at, stand = use_bounds(room), [use_bounds(each) for each in things]

    def shared(pen):
        first = stand[0]()
        lines = {"baseline": [first.y + layout("73.1", **large).baseline], "end": [first.y + first.height], "stretch": [first.y, first.y + first.height]}[alignment]
        pen.no_stroke()
        pen.fill(RED)
        for line in lines:
            pen.rect(0, round(line - at().y), pen.width, 1)
    heights = computed(lambda: " · ".join(f"{each().height:.0f}" for each in stand) + " high")
    return box(box(room, canvas(shared, position="absolute", inset=0), position="relative"),
               row(text(f'align_items="{alignment}"', classes="code"), text(heights, classes="measures"), justify_content="space-between"), gap=3, min_width=0)


def ways() -> Element:
    """The crossing: a row for each way, a column for each sort of contents."""
    tracks = {"grid_template_columns": "repeat(12, minmax(0, 1fr))", "column_gap": 20}
    heads = grid(box(grid_column="span 3"), (text(f"{name}: {len(words)}", classes="label", grid_column="span 3") for name, words in CONTENTS.items()), **tracks)

    def line(name: str, way: Callable, said: str) -> Element:
        call = kit.source(way).replace("GAP", f"{GAP}")
        return grid(
            box(text(name, classes="label"), text(call, classes="code"), text(said, classes="caption"), gap=4, grid_column="span 3", min_width=0),
            (box(tried(way, words), grid_column="span 3", min_width=0) for words in CONTENTS.values()),
            border_width=(1, 0, 0, 0), border_color=HAIR, padding=(6, 0, 0), **tracks)
    last = grid(
        box(text("A line to share", classes="label"), text("row(things, align_items=…)", classes="code"),
            text("By the letters, by the foot, or by neither, each as high as the highest. By the letters the boxes stand at three heights and the words at one.", classes="caption"),
            gap=4, grid_column="span 3", min_width=0),
        (box(aligned(alignment), grid_column="span 3", min_width=0) for alignment in ("baseline", "end", "stretch")),
        border_width=(1, 0, 0, 0), border_color=HAIR, padding=(6, 0, 0), **tracks)
    return box(heads, (line(name, *way) for name, way in WAYS.items()), last, gap=8)


# What growing and shrinking are worked out by.


class Thing(NamedTuple):
    """A thing in a row: the width it starts from, how readily it grows and shrinks, and the least and the most it may come to."""

    name: str
    basis: float
    grow: float = 0
    shrink: float = 1
    least: float = 0
    most: float = inf


def settled(room: float, things: Sequence[Thing], gap: float) -> list[float]:
    """How wide each comes to be, as CSS has it: what is left over is shared by grow, and what is too much by shrink times basis.

    One that meets its least or its most stands there, and the others share again without it.
    """
    left = room - gap * (len(things) - 1)
    growing = sum(thing.basis for thing in things) < left
    stands: dict[int, float] = {}
    while len(stands) < len(things):
        free = {place: thing for place, thing in enumerate(things) if place not in stands}
        weight = {place: thing.grow if growing else thing.shrink * thing.basis for place, thing in free.items()}
        spare = left - sum(stands.values()) - sum(thing.basis for thing in free.values())
        spare *= min(1, sum(thing.grow if growing else thing.shrink for thing in free.values()))     # factors under 1 take only that share
        whole = sum(weight.values()) or 1
        wanted = {place: thing.basis + spare * weight[place] / whole for place, thing in free.items()}
        held = {place: min(max(wide, free[place].least), free[place].most) for place, wide in wanted.items()}
        over = sum(held.values()) - sum(wanted.values())
        stands |= {place: wide for place, wide in held.items() if over == 0 or (over > 0 and wide > wanted[place]) or (over < 0 and wide < wanted[place])}
    return [stands[place] for place in range(len(things))]


WORD = "Fernheizkraftwerke"
SUMS: list[tuple[str, float, list[Thing], str]] = [
    ("What is left is shared by the factors", 400, [Thing("a", 60, 1), Thing("b", 90, 2), Thing("c", 120, 1)],
     "b takes two parts of four of what is left."),
    ("Factors under 1 leave some of it", 400, [Thing("a", 100, 0.2), Thing("b", 100, 0.3), Thing("c", 80)],
     "They come to a half, so half of what is left stays empty."),
    ("One at its most hands on the rest", 400, [Thing("a", 60, 1, most=80), Thing("b", 60, 1), Thing("c", 60, 1)],
     "a stops at 80, and what it would have had is shared again by the two others."),
    ("What is too much is taken by factor and basis", 300, [Thing("a", 200), Thing("b", 200, shrink=2), Thing("c", 100)],
     "b gives twice what a gives, and c half, for it has half as much to give from."),
    ("A word is as far as it goes", 200, [Thing(WORD, 300), Thing("a", 300)],
     "Both have as much to give, but the first is never narrower than its longest word."),
    ("Unless it is told that it may", 200, [Thing(WORD, 300), Thing("a", 300)],
     "With min_width=0 the two are even, and the word runs out of its card."),
]


def worked(index: int, name: str, room: float, things: list[Thing], remark: str) -> Element:
    """A row before it is settled and after, both stood by the layout, over the sum that says what it should come to."""
    may = index == len(SUMS) - 1

    def made(settles: bool) -> list[Element]:
        return [box(text(thing.name, classes="card"), background=INK, min_width=0 if may or not settles else None,
                    flex=(thing.grow, thing.shrink, thing.basis) if settles else (0, 0, thing.basis),
                    max_width=thing.most if settles and thing.most < inf else None) for thing in things]
    before, after = made(False), made(True)
    stand = [use_bounds(each) for each in after]
    taken = sum(thing.basis for thing in things) + GAP * (len(things) - 1)
    spare = room - taken
    least = layout(WORD, font_family=kit.SANS, font_size=11, font_weight=500).width + 12
    expected = settled(room, [thing._replace(least=least) if thing.name == WORD and not may else thing for thing in things], GAP)

    def marked(pen):
        pen.no_stroke()
        pen.fill(RED if spare > 0 else RED + "b0")
        pen.rect(min(taken, room), 0, abs(spare), 17)
        pen.fill(INK)
        pen.rect(room, 0, 1, 46)
        pen.text(f"{room:g}", room + 5, 42)
        pen.fill(PAPER)
        pen.text(f"{abs(spare):g} {'left' if spare > 0 else 'too much'}", min(taken, room) + 6, 12.5)
    def short() -> str:
        """What the layout gives less than the sum says, where it does."""
        less = sum(expected) - sum(at().width for at in stand)
        return "" if less < 1.5 else f" The layout gives them {less:.0f} px less than that: it takes the gaps off a second time."
    rows = [(thing.name, f"{thing.basis:g}", f"{thing.grow if spare > 0 else thing.shrink:g}", f"{wide:.1f}", computed(lambda at=at: f"{at().width:.0f}"))
            for thing, wide, at in zip(things, expected, stand)]
    return kit.figure(
        box(row(before, gap=GAP, width=room), row(after, gap=GAP, width=room),
            canvas(marked, position="absolute", left=0, top=12, width=440, height=46, font_size=11, font_weight=500),
            background=CELL, padding=(12, 0), gap=12, position="relative", overflow="hidden"),
        kit.table(rows, heads=("", "basis", "grow" if spare > 0 else "shrink", "worked out", "stands"), line_height="14px"),
        label=name, caption=computed(lambda: remark + short()))


def sums() -> Element:
    return kit.comparison((worked(index, *each) for index, each in enumerate(SUMS)), columns=3, row_gap=22)
