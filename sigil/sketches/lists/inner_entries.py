"""A small tower in which one car has no entry, by itself: its row is left out, its place stays empty, and the four others go on.

Car 88 comes to the line after a second. There is nothing of it in ENTRIES,
so the component of its row raises. Watch it, give "88" a driver there, and
save: the row comes, and the others have counted on.

EDIT THIS FIRST
  ENTRIES: who drives what.
"""

from sigil import Frame, sketch, use_frame
from sigil.elements import Element, box, row, rule, text
from sigil.signals import Readable, computed, each, signal

ENTRIES = {"64": "Reyes", "91": "Moreau", "46": "Keane", "33": "Reyes"}
HEIGHT = 24

STYLESHEET = [
    rule(":root", background="#f4f2ed", color="#141410", padding=2, font_size=12, font_variant_numeric="tabular-nums"),
    rule(".slot", position="absolute", left=0, width=236, height=HEIGHT - 3, border=(1, "dashed", "#8f897b")),
    rule(".entry_row", position="absolute", left=0, width=236, height=HEIGHT - 3, padding=(0, 8), gap=10, align_items="center", background="#dedacf",
         transition="translate 300ms ease-in-out"),
    rule(".number", width=20, font_weight=700),
    rule(".count", margin_left="auto"),
]


@sketch(size=(240, 124), fps=20, capture_at=2.5)
def inner_entries() -> Element:
    order = signal(["64", "91", "46", "33"])

    @use_frame
    def cross(frame: Frame) -> None:
        if frame.time >= 1 and "88" not in order():
            order.set(["64", "91", "88", "46", "33"])

    def car(number: str, place: Readable[int]) -> Element:
        name = ENTRIES[number]
        seconds = signal(0.0)                   # a line of its own: one that reads ENTRIES begins anew once that is edited

        @use_frame
        def on(frame: Frame) -> None:
            seconds.set(seconds() + frame.delta)

        return row(text(number, classes="number"), name, text(computed(lambda: f"{seconds():.1f} s"), classes="count"), classes="entry_row",
                   translate_y=computed(lambda: HEIGHT * place()))

    return box(each(computed(lambda: range(len(order()))), lambda place: box(classes="slot", top=HEIGHT * place)), each(order, car),
               position="relative", stylesheet=STYLESHEET)
