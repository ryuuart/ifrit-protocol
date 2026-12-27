"""A row that goes and is called back, at four moments of its way out: real pictures, one for every fifth of a second."""

from functools import cache
from typing import NamedTuple

from sigil import Frame, Graphics, Image, kit, use_frame
from sigil.elements import Element, box, canvas, column, image, row, rule, text
from sigil.signals import computed, each, signal
from sigil.testing import mount

from lists.drawing import ASH, INK, PAPER, RULE, WARM, stroked, words

HOLD, CLOSES = 0.9, 0.5                         # the seconds of an exit in which nothing moves, and those in which it closes
WIDE, HIGH, PICTURES, RATE, SHOWN = 50, 60, 28, 10, 2     # of a picture; how many there are, how many a second, and every which is shown
CALLED = (None, 0.4, 1.2, 2.0)                  # seconds after it was let go of at which it is called back, or never

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family=kit.SANS, font_size=11.5, line_height="16px", font_variant_numeric="tabular-nums"),
    rule(".one", height=20, border_width=(1, 0, 0, 0), border_color=RULE, overflow="hidden", padding=(1, 0), gap=3, align_items="center", transition="height 300ms linear, opacity 300ms linear",
         starting_style=dict(height=0, opacity=0),
         ending_style=dict(color=WARM, height=0, opacity=0, transition=f"color 1ms, height {CLOSES}s linear {HOLD}s, opacity {CLOSES}s linear {HOLD}s")),
]


class Exit(NamedTuple):
    pictures: list[Image]
    made: int                                   # how many rows car 77 has had
    before: int                                 # what its row had counted as it was let go of
    after: int                                  # and what the row that is there last has counted
    since: float                                # seconds from the call to the last picture


@cache
def leaves(called: float | None) -> Exit:
    order, counts = signal(["12", "77", "46"]), []

    def one(number: str) -> Element:
        count = signal(0)
        if number == "77":
            counts.append(count)

        @use_frame
        def on(frame: Frame) -> None:
            count.set(count() + 1)

        hand = box(position="absolute", left=5.2, top=1, width=1.4, height=5, background="currentcolor", transform_origin="50% 90%", rotate=computed(lambda: f"{30 * count()}deg"))
        return row(text(number, font_weight=700, width=15), box(hand, position="relative", width=11, height=11, flex_shrink=0), text(count), classes="one")

    pictures = []
    with mount(lambda: column(each(order, one), stylesheet=STYLESHEET), size=(WIDE, HIGH), fps=RATE, pixel_ratio=2, target="cpu") as page:
        page.advance(25)
        before = counts[0].peek()
        order.set(["12", "46"])
        for picture in range(PICTURES):
            if called is not None and picture == round(called * RATE):
                order.set(["12", "77", "46"])
            page.advance()
            pictures.append(page.image())
        after = counts[-1].peek()
    return Exit(pictures, len(counts), before, after, 0 if called is None else PICTURES / RATE - called)


def strip(called: float | None) -> Element:
    found = leaves(called)

    def draw(pen: Graphics) -> None:
        step = pen.width / PICTURES
        for picture, still in enumerate(found.pictures):
            if picture % SHOWN == 0:
                pen.image(still, step * picture, 0, WIDE, HIGH)
        if called is not None:
            stroked(pen, WARM, 2)
            pen.line(step * called * RATE - 1, 0, step * called * RATE - 1, HIGH)

    return canvas(draw, height=HIGH)


def ruler() -> Element:
    """The seconds, and what of the exit is going on."""
    def draw(pen: Graphics) -> None:
        step = pen.width / PICTURES * RATE
        stroked(pen, INK, 1)
        pen.line(0, 20.5, pen.width, 20.5)
        for tenth in range(PICTURES + 1):
            stroked(pen, INK, 1)
            pen.line(step * tenth / RATE, 20, step * tenth / RATE, 26 if tenth % 5 == 0 else 23)
            if tenth % 5 == 0:
                words(pen, f"{tenth / RATE:.1f}", step * tenth / RATE + 3, 32, 9.5, ASH)
        for begins, ends, said in ((0, HOLD, "rests, its place is held"), (HOLD, HOLD + CLOSES, "closes"), (HOLD + CLOSES, PICTURES / RATE, "is gone")):
            stroked(pen, WARM if ends <= HOLD + CLOSES else INK, 3)
            pen.line(step * begins + 1, 15, step * ends - 1, 15)
            words(pen, said, step * begins + 1, 9, 10.5, INK, 600)

    return canvas(draw, height=36)


def said(called: float | None) -> str:
    return "never" if called is None else f"after {called:.1f} s"


def strips() -> Element:
    return box(ruler(), *(box(text("Never called back" if called is None else f"Called back {said(called)}", font_size=11.5, font_weight=700, color=INK if called is None else WARM), strip(called), gap=4) for called in CALLED), gap=12)


def kept() -> Element:
    """What each has at the end, as it was counted."""
    rows = []
    for called in CALLED:
        found = leaves(called)
        same = called is not None and found.made == 1
        rows.append((said(called), "gone" if called is None else "same" if same else "new", f"{found.before}", "" if called is None else f"{found.after}"))
    return kit.table(rows, heads=("called back", "row", "count as it went", "at the end"))


def rules() -> Element:
    """The two rules of the strips: what goes on at any time, and what as a row goes."""
    return kit.listing(".one", "  transition    height 300ms", "  ending_style  height 0, opacity 0,", f"    transition  height {CLOSES}s linear {HOLD}s", marked=("ending_style", f"{HOLD}s"), font_size=10.5, line_height=1.5)
