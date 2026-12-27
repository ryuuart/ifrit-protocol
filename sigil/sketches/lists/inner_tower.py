"""A small tower to be edited while it runs: a list that grows, a row that counts, and a colour.

The sheet of lists runs a copy of it, saves that copy with one line after
another altered, and starts it again. Watch it to do the same by hand.

EDIT THESE FIRST
  INK: the colour of the rows.
  START: who is on the grid.
"""

from sigil import Frame, on_mount, sketch, use_frame
from sigil.elements import Element, box, row, rule, text
from sigil.signals import Readable, computed, each, signal

INK = "#141410"
START = ["12", "7", "5"]
HEIGHT = 18


@sketch(size=(76, 92), fps=10, capture_at=2)
def inner_tower() -> Element:
    order = signal(START)
    runs = signal(0)
    pictures = 0
    on_mount(lambda: runs.set(runs() + 1))

    @use_frame
    def race(frame: Frame) -> None:
        nonlocal pictures
        pictures += 1
        if pictures == 5:
            order.set([*order(), "31"])
        if pictures == 9:
            first, second, *others = order()
            order.set([second, first, *reversed(others)])

    def car(number: str, place: Readable[int]) -> Element:
        count = signal(0)

        @use_frame
        def on(frame: Frame) -> None:
            count.set(count() + 1)

        return row(text(number), text(count, key=f"count {number}", margin_left="auto"), key=number, classes="racer",
                   translate_y=computed(lambda: HEIGHT * place()))

    return box(each(order, car), text(runs, key="runs", display="none"),
               stylesheet=[rule(":root", background="#f4f2ed", color=INK, font_size=11.5, font_weight=600, font_variant_numeric="tabular-nums"),
                           rule(".racer", position="absolute", left=2, top=0, width=72, height=HEIGHT, align_items="center", border_width=(0, 0, 1, 0), border_color="#c9c4b8")])
