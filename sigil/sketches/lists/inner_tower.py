"""A small tower to be edited while it runs: a list that grows, rows that count and open, and a colour.

The sheet of lists runs a copy of it, saves that copy with one line after
another altered, and starts it again. Watch it to do the same by hand. A row
shows its number, the place it came in, whether it was opened by a click, and
how many pictures it has counted.

EDIT THESE FIRST
  INK: the colour of the rows.
  START: who is on the grid.
"""

from sigil import Frame, on_mount, sketch, use_frame
from sigil.elements import Element, box, row, rule, text
from sigil.signals import Readable, computed, each, signal

INK = "#141410"
START = ["12", "7", "5"]
CARS = ["12", "7", "5", "31", "22"]
HEIGHT = 22


@sketch(size=(150, 116), fps=10, capture_at=2)
def inner_tower() -> Element:
    order = signal(START)
    laps = {number: signal(0) for number in CARS}       # kept for the car, whether it has a row or not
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
        if pictures % 4 == 0:
            for number in order():
                laps[number].set(laps[number]() + 1)

    def car(number: str, place: Readable[int]) -> Element:
        count, opened, bodies = signal(0), signal(False), signal(0)
        came = place.peek() + 1                 # read here in the body alone, so a save that runs the body reads it anew
        began = place.peek() + 1                # the same, but a function that runs later reads it, and it is kept
        on_mount(lambda: bodies.set(bodies() + 1))

        @use_frame
        def on(frame: Frame) -> None:
            count.set(count() + 1)

        unseen = [text(said, key=f"{name} {number}", display="none") for name, said in
                  (("began", computed(lambda: str(began))), ("bodies", bodies), ("laps", laps[number]), ("opened", computed(lambda: str(opened()))))]
        return row(text(number, width=20), text(f"in {came}", key=f"came {number}", classes="came"),
                   text(computed(lambda: "open" if opened() else ""), classes="came"), text(count, key=f"count {number}", margin_left="auto"), *unseen,
                   key=number, classes="racer", on_click=lambda: opened.set(not opened()), translate_y=computed(lambda: HEIGHT * place()))

    return box(each(order, car), text(runs, key="runs", display="none"),
               stylesheet=[rule(":root", background="#f4f2ed", color=INK, font_size=13, font_weight=600, font_variant_numeric="tabular-nums"),
                           rule(".came", font_weight=400, font_size=11),
                           rule(".racer", position="absolute", left=1, top=0, width=148, height=HEIGHT, gap=8, align_items="center", border_width=(0, 0, 1, 0), border_color="#c9c4b8")])
