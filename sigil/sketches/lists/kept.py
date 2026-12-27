"""What a row has, and what each thing that may happen to it leaves of that: the other parts of the sheet in one table."""

from sigil import Graphics
from sigil.elements import Element, box, canvas, grid, text

from lists import hand, keyed, leaving, saved
from lists.drawing import ASH, INK, RULE, WARM, dot, stroked

HAS = {
    "Its body": "run once for each row",
    "What it counts": "a signal made in the body",
    "What was opened": "a signal that a click writes",
    "The place it came in": "place.peek(), read once",
    "The laps of its car": "kept outside, by the number",
}


def events() -> list[tuple[str, str, tuple[bool, ...]]]:
    """Each event, where it is shown, and for each thing a row has whether it goes on, taken from what the trials came to, and for the fold from what part 6 shows as it runs."""
    passed = keyed.outcome("the car", 1).made == 0
    called, late = leaving.leaves(1.2).made == 1, leaving.leaves(2.0).made == 1
    across, carried = hand.dragged(0).made == 1, hand.dragged(2).made == 1
    first, painted, *_, begun = saved.run()
    counted = lambda before, after: all(after.moments[0].rows[number][1] > before.moments[-1].rows[number][1] for number in after.moments[0].rows if number in before.moments[-1].rows)
    kept_at_save, kept_at_start = counted(first, painted), counted(saved.run()[-2], begun)
    row = lambda same: (same, same, same, same, True)
    return [
        ("It is passed", "1", row(passed)), ("It is called back in time", "3", row(called)), ("It comes back later", "3", row(late)),
        ("Its list is folded shut", "6", row(True)), ("Its name goes to another list", "7", row(across)), ("Its column is another value", "7", row(carried)),
        ("The file is saved, and the body reads the edit", "8", (False, kept_at_save, kept_at_save, kept_at_save, True)), ("It is started again", "8", (kept_at_start,) * 5),
    ]


def mark(goes_on: bool) -> Element:
    def draw(pen: Graphics) -> None:
        if goes_on:
            dot(pen, 7, 7, INK, 5)
        else:
            stroked(pen, WARM, 1.8)
            pen.circle(7, 7, 4.5)

    return canvas(draw, width=14, height=14)


def table() -> Element:
    columns = events()
    cells: list[Element] = [box(text("\N{BLACK CIRCLE}  goes on", font_size=11), text("\N{WHITE CIRCLE}  begins anew", font_size=11, color=WARM), gap=2, justify_content="flex-end")]
    cells += [box(text(said, font_size=12, font_weight=600, line_height="14px"), text(f"part {part}", font_size=10.5, color=ASH), gap=3, justify_content="space-between", padding_right=16) for said, part, _ in columns]
    for place, (name, how) in enumerate(HAS.items()):
        edge = dict(border_width=(1, 0, 0, 0), border_color=RULE, padding=(7, 0))
        cells.append(box(text(name, font_size=12.5, font_weight=700), text(how, font_size=10.5, color=ASH), gap=1, **edge))
        cells += [box(mark(kept[place]), justify_content="center", align_items="flex-start", **edge) for _, _, kept in columns]
    return grid(*cells, grid_template_columns="190px repeat(8, minmax(0px, 1fr))", column_gap=0, row_gap=0)
