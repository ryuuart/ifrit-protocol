"""Twelve cards of three sizes, four ways: which way moves a card, and which also says how large it is."""

from math import radians, tan
from typing import Any

from sigil import kit, use_bounds
from sigil.elements import Element, box, canvas, grid, row, rule, text
from sigil.signals import computed
from sigil.text import layout
from . import lakes
from .report import BETWEEN, wide

RED, INK, PAPER, ASH = (getattr(kit.PALETTE, name) for name in ("warm", "figure", "background", "ash"))
FIELD, TOP, HIGH = 454, 32, 408
UNIT, ACROSS, COLUMNS, ROWS, GUTTER, CLOSE = 5, 290, 3, 4, 10, 4
SHEAR, APART = 12, 10
PITCH = 34
PAD = (3, 7)
TYPE = {"font_family": kit.SANS, "font_weight": 500, "font_variant_numeric": "tabular-nums"}

STYLESHEET = [
    rule(".twelfth", background=INK, color=PAPER, padding=PAD, **TYPE),
    rule(".twelve", position="relative", height=FIELD, background=kit.PALETTE.cell, font_size=11, font_weight=500, font_variant_numeric="tabular-nums"),
    rule(".placed", position="absolute"),
]


def size_of(share: float) -> int:
    """The size a level is set at, so that the largest cards are the fullest months."""
    return 12 if share < 0.3 else 16 if share < 0.6 else 20


MONTHS = [(lakes.day(week).split()[0] + "\N{NO-BREAK SPACE}" + lakes.day(week).split()[1][:3], lakes.SHARE[week]) for week in lakes.FIRSTS]
#: The card of each size that the table follows, as its place among the twelve.
FOLLOWED = [next(place for place, (_, share) in enumerate(MONTHS) if size_of(share) == size) for size in (12, 16, 20)]


def card(place: int, **declared: Any) -> Element:
    day, share = MONTHS[place]
    return text(f"{day} {share:.0%}", font_size=size_of(share), line_height=1.2, classes="twelfth", **declared)


def baseline(size: float) -> float:
    return layout("0", font_size=size, line_height=1.2, **TYPE).baseline


def twelve(columns: Any) -> list[Element]:
    """The four ways side by side, and what each leaves of three of the cards."""
    def gutters(pen, at: float, step: float, between: float, count: int, down: bool = False):
        """The room between tracks, in red, and its width over it."""
        pen.no_stroke()
        pen.fill(RED)
        for place in range(1, count):
            start = place * step - between
            if down:
                pen.rect(at, TOP + start, ACROSS, between)
            else:
                pen.rect(at + start, TOP, between, HIGH)
    left = (325 - ACROSS) // 2

    def lost() -> str:
        """How many cards have a day and a month, which are kept on one line, that reach past them."""
        cell = wide(columns()) * UNIT
        reached = [PAD[1] + layout(day, font_size=size_of(share), **TYPE).width - cell for day, share in MONTHS]
        out = sum(past > 0 for past in reached)
        # After the last of a row there is no room between, and the edge cuts at once.
        under = sum(past > (0 if (place + 1) % columns() == 0 else BETWEEN * UNIT) for place, past in enumerate(reached))
        if not out:
            return f"Here a cell is {cell} px wide, and every date has room in it."
        return f"Here a cell is {cell} px wide, and {out} of the dates run out of theirs" + (f", {under} of them under the next card or past the edge." if under else ", into the room between.")

    # A programme: the columns of the page, small, and as many rows as the twelve then need.
    ran = [card(place) for place in range(12)]
    programme = box(
        canvas(lambda pen: gutters(pen, left, (wide(columns()) + BETWEEN) * UNIT, BETWEEN * UNIT, columns()), position="absolute", inset=0),
        grid(ran, classes="placed", left=left, top=TOP, width=ACROSS, height=HIGH, column_gap=BETWEEN * UNIT, row_gap=computed(lambda: GUTTER if columns() > 1 else CLOSE), overflow="hidden",
             grid_template_columns=computed(lambda: f"repeat({columns()}, minmax(0, 1fr))"), grid_auto_rows="1fr"),
        text(computed(lambda: f"{columns()} × {wide(columns())} units" + (f", {BETWEEN} between" if columns() > 1 else "")), classes="placed", left=left, top=12), classes="twelve")

    filled = [card(place) for place in range(12)]
    across, down = (ACROSS - (COLUMNS - 1) * GUTTER) / COLUMNS, (HIGH - (ROWS - 1) * GUTTER) / ROWS

    def cut(pen):
        gutters(pen, left, across + GUTTER, GUTTER, COLUMNS)
        gutters(pen, left, down + GUTTER, GUTTER, ROWS, down=True)
    module = box(canvas(cut, position="absolute", inset=0),
                 grid(filled, classes="placed", left=left, top=TOP, width=ACROSS, height=HIGH, gap=GUTTER,
                      grid_template_columns=f"repeat({COLUMNS}, minmax(0, 1fr))", grid_template_rows=f"repeat({ROWS}, minmax(0, 1fr))"),
                 text(f"{across:.0f} × {down:.0f} px, {GUTTER} between", classes="placed", left=left, top=12), classes="twelve")

    # A stack leaned by its foot, with every card leaned back upright. A line from the upright to each is how far the lean has moved it.
    leaned = [card(place, skew_x=f"{SHEAR}deg", transform_origin="left bottom") for place in range(12)]
    foot = 128

    def slope(pen):
        stands = [(each().x - on().x, each().y - on().y + each().height) for each in stand]
        end_x, end_y = stands[-1]
        pen.stroke(ASH)
        pen.line(foot, TOP - 8, foot, FIELD)
        for x, y in stands:
            pen.line(foot, y - 0.5, x, y - 0.5)
        pen.stroke(RED)
        pen.stroke_width(2)
        run = tan(radians(SHEAR))
        pen.line(end_x + run * (end_y - TOP + 12), TOP - 12, end_x - run * (FIELD - end_y), FIELD)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_align("right", "alphabetic")
        pen.text("moved, px", foot - 8, 21)
        for x, y in stands:
            pen.text(f"{x - foot:.1f}", foot - 8, y - 3)
        pen.fill(RED)
        pen.text_align("left", "alphabetic")
        pen.text(f"\N{MINUS SIGN}{SHEAR}°", end_x + run * (end_y - TOP + 12) + 7, TOP - 13)
    sheared = box(
        canvas(slope, position="absolute", inset=0),
        box(leaned, gap=APART, align_items="start", classes="placed", left=foot, top=TOP - 6, skew_x=f"{-SHEAR}deg", transform_origin="left bottom"),
        classes="twelve")
    on, stand = use_bounds(sheared), [use_bounds(each) for each in leaned]

    # Each comes down until its letters stand on a rule, which is laid one px under them so that it carries them and cuts none.
    lowered = [PITCH - PAD[0] - baseline(size_of(share)) for _, share in MONTHS]
    let_down = [card(place, translate_y=down) for place, down in enumerate(lowered)]

    def rules(pen):
        pen.no_stroke()
        pen.text_align("right", "alphabetic")
        for place, down in enumerate(lowered):
            pen.fill(RED)
            pen.rect(left, TOP + (place + 1) * PITCH, ACROSS, 1)
            pen.fill(INK)
            pen.text(f"{down:.1f}", left + ACROSS, TOP + (place + 1) * PITCH - 1)
        pen.text("let down, px", left + ACROSS, 21)
    rhythm = box(box((box(each, height=PITCH, align_items="start") for each in let_down), classes="placed", left=left, top=TOP),
                 canvas(rules, position="absolute", inset=0), classes="twelve")

    alone = [card(place, white_space="nowrap") for place in FOLLOWED]

    def came_to(cards: list[Element]) -> list[Any]:
        asked = [use_bounds(each) for each in cards]
        return [computed(lambda at=at: f"{at().width:.0f} × {at().height:.0f}") for at in asked]
    pitch = f"translate_y={PITCH} - baseline"
    outcome = [
        ("By itself", "text(…)", "", came_to(alone)),
        (kit.tag("a", "Run a programme"), computed(lambda: f'grid(cards, grid_template_columns="repeat({columns()}, minmax(0, 1fr))")'), "place and size", came_to([ran[place] for place in FOLLOWED])),
        (kit.tag("b", "Fill the module"), f'grid(cards, grid_template_columns="repeat({COLUMNS}, minmax(0, 1fr))")', "place and size", came_to([filled[place] for place in FOLLOWED])),
        (kit.tag("c", "Follow a shear"), f'box(text(…, skew_x="{SHEAR}deg"), skew_x="-{SHEAR}deg")', "place only", came_to([leaned[place] for place in FOLLOWED])),
        (kit.tag("d", "Share a baseline"), f"box(text(…, {pitch}), height={PITCH})", "place only", came_to([let_down[place] for place in FOLLOWED])),
    ]
    return [
        kit.comparison(
            kit.figure(programme, index="a", label="Run a programme", min_height=FIELD + 92, caption=computed(lambda: "The page's own columns, and as many rows as the twelve then need. A card takes the size of its cell and its type stays as it is. " + lost())),
            kit.figure(module, index="b", label="Fill the module", caption="Every card takes its cell's width and height, and its type stays as it is."),
            kit.figure(sheared, index="c", label="Follow a shear", caption=f"The stack leans and each card is leaned back. All stand on one line, moved by the tangent of {SHEAR}° for every px up."),
            kit.figure(rhythm, index="d", label="Share a baseline", caption="Each card comes down to its rule, so the letters line up and the cards do not.")),
        kit.table(
            [(name, text(call, classes="code", line_height="16px"), changed, *stands) for name, call, changed, stands in outcome],
            heads=("What becomes of a card", "made by", "what changes", *(row(each, justify_content="end") for each in alone)), left=[1, 2], marked=1, align_items="end",
            grid_template_columns="216px 470px minmax(0, 1fr) repeat(3, 148px)"),
    ]
