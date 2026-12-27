"""A row that leaves its list, and is called back at three moments of its way out or never: real pictures, seven of each."""

from functools import cache
from typing import NamedTuple

from sigil import Frame, Graphics, Image, kit, use_frame
from sigil.elements import Element, Rule, box, canvas, column, row, rule, text
from sigil.signals import computed, each, signal
from sigil.testing import mount

from lists.drawing import ASH, INK, PAPER, RULE, WARM, stroked, words

HOLD, CLOSES = 0.9, 0.5                         # the seconds of an exit in which nothing moves, and those in which it closes
WIDE, HIGH, PICTURES, RATE, SHOWN = 98, 72, 28, 10, 4     # of a picture; how many there are, how many a second, and every which is shown
CALLED = (None, 0.4, 1.2, 2.0)                  # seconds after it was let go of at which it is called back, or never


def how_a_row_goes() -> Rule:
    return rule(".one", height=24,
        transition="height 0.3s, opacity 0.3s",
        starting_style=dict(height=0, opacity=0),
        ending_style=dict(
            height=0, opacity=0, color=WARM,
            transition=f"height {CLOSES}s {HOLD}s, "
                       f"opacity {CLOSES}s {HOLD}s"))


STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family=kit.SANS, font_size=13.5, line_height="18px", font_variant_numeric="tabular-nums"),
    rule(".one", border_width=(1, 0, 0, 0), border_color=RULE, overflow="hidden", padding=(2, 0), gap=8, align_items="center", transition_timing_function="linear"),
    rule(".face", position="relative", width=17, height=17, border=(1.2, "solid", "currentcolor"), border_radius="50%", flex_shrink=0),
    how_a_row_goes(),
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

        hand = box(position="absolute", left=6.4, top=1.3, width=1.8, height=6.5, background="currentcolor", transform_origin="50% 92%", rotate=computed(lambda: f"{30 * count()}deg"))
        return row(text(number, font_weight=700, width=18), box(hand, classes="face"), text(count), classes="one")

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
        for picture in range(SHOWN // 2, PICTURES, SHOWN):      # each stands with its middle at its own time
            pen.image(found.pictures[picture], step * (picture - SHOWN // 2) + 7, 0, WIDE, HIGH)
        if called is not None:
            stroked(pen, WARM, 2)
            pen.line(step * called * RATE, 0, step * called * RATE, HIGH)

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
        for begins, ends, said in ((0, HOLD, "it leaves the list and rests; its place is held"), (HOLD, HOLD + CLOSES, "closes"), (HOLD + CLOSES, PICTURES / RATE, "is gone")):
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
    return kit.table(rows, heads=("called back", "the row is", "count as it left", "at the end"))


def rules() -> Element:
    """The rule by which a row goes, as it stands above."""
    lines = kit.source(how_a_row_goes).replace("return ", "", 1).splitlines()[1:]
    return kit.figure(kit.listing(*(line.removeprefix("    ") for line in lines), marked=("ending_style", "{HOLD}"), font_size=10, line_height=1.5),
                      caption=f"CLOSES is {CLOSES} and HOLD {HOLD}. The transition inside ending_style is that of leaving alone, and its second time is the wait before it begins.")
