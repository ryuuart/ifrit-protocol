"""What the two pages came to at the measure there is: their widest gap, their rivers and hyphens, every line beside its fellow, and the grey."""

from collections.abc import Callable

from paragraph_setting.measured import LOOSE, half_shut, space
from paragraph_setting.opening import LEAST, LINES, PITCH, PROOF, REVISE, SIZE, every, paged
from paragraph_setting.words import FIELD, GREY, HAIR, INK, PAPER, RED
from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, column, row
from sigil.signals import computed

SHARE, EDGE = 0.46, 8                       # how large the pages are seen with the eyes half shut, and the paper over them
MOST = 7                                    # spaces, the widest gap the bars have room for


def paired(pages: Callable) -> Element:
    """The widest gap of every line of both pages, the proof's to the left of the middle and the revise's to the right."""
    def draw(pen: Graphics):
        middle, high = pen.width * 0.7, (pen.height - 18) / LINES
        unit = middle / MOST
        pen.no_stroke()
        pen.fill(HAIR)
        for spaces in (1, LOOSE):
            for side in (-1, 1):
                pen.rect(middle + side * spaces * unit - 0.5, 0, 1, LINES * high)
        for page, side, color in zip(pages(), (-1, 1), (RED, INK)):
            pen.fill(color)
            for at, line in enumerate(page.read.lines):
                long = min(MOST, page.read.widest_of(line)) * unit
                pen.rect(middle + (1 if side > 0 else -long), at * high + 1, long - 1, high - 2.5)
        pen.text_style(kit.SANS, 11)
        pen.text_align("center", "alphabetic")
        pen.fill(GREY)
        for spaces, side in ((1, -1), (2, -1), (1, 1), (2, 1)):
            pen.text(f"{spaces}", middle + side * spaces * unit, pen.height - 3)
    return canvas(draw, width="100%", height=LINES * PITCH * SHARE)


def section(measure: Callable[[], int]) -> Element:
    pages = computed(lambda: (paged(PROOF, measure()), paged(REVISE, measure())))

    def grey(place: int) -> Element:
        def draw(pen: Graphics):
            made = pages()[place].made
            pen.no_stroke()
            pen.fill(PAPER)
            pen.rect(0, 0, pen.width, pen.height)

            def small(on: Graphics):
                on.translate((pen.width - measure() * SHARE) / 2, EDGE)
                on.scale(SHARE)
                on.text(made, 0, made.baseline)
            half_shut(pen, small, pen.width, pen.height, SIZE * SHARE)
        return canvas(draw, width="100%", height=LINES * PITCH * SHARE + 2 * EDGE)

    def rows() -> list[tuple]:
        proof, revise = pages()
        return [("Widest gap, in spaces", *(f"{page.read.widest:.2f}" for page in (proof, revise))),
                ("Lines with one of two or more", *(page.read.loose for page in (proof, revise))),
                ("Longest river, in lines", *(len(page.read.river) or "none" for page in (proof, revise))),
                ("Words broken", *(page.read.hyphens for page in (proof, revise))),
                ("Broken lines in a row", *(len(page.read.ladder) for page in (proof, revise))),
                ("Letters and spaces held", *(f"{page.held:,}" for page in (proof, revise))),
                ("Its last word", proof.last, revise.last)]
    everywhere = {name: [(LEAST + at, page.read.widest) for at, page in enumerate(kind)] for name, kind in every().items()}
    return kit.section(
        "What it cost", kit.columns(
            column(kit.columns(
                kit.numeral(computed(lambda: f"{pages()[0].read.widest:.1f}"), label="The widest gap of the proof, in spaces",
                            caption=computed(lambda: f"In a measure of {measure()}, which holds about {pages()[1].held / LINES:.0f} letters and spaces. "
                                                     f"The space of this face is {space(100) / 100:.2f} of its size.")),
                kit.table(computed(rows), heads=("", "proof", "revise"), marked=0, grid_template_columns="minmax(0px, 1fr) 96px 96px"), spans=(5, 7)),
                kit.figure(kit.chart(everywhere, marked="proof", at=measure, height=118, y=(1, 10), y_ticks=(1, 2, 4, 6, 8), x_ticks=8),
                           label="At every measure"), gap=20),
            kit.figure(paired(pages), label="Of each line", caption="Proof to the left, revise to the right, in spaces."),
            kit.figure(row(*(box(grey(place), flex_grow=1, flex_basis=0) for place in range(2)), gap=12, width="100%", padding=12, background=FIELD), label="With the eyes half shut",
                       caption="A line is a bar, pale where its gaps are wide. Even gaps come to one grey. Hold a page down to see it so."),
            spans=(6, 2, 4)),
        index=2, note="At the measure the two pages have now.")
