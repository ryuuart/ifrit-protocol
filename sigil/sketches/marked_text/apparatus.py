"""What the six editions of the author's life have in the places where they differ, and on which line each of those stands now."""

from sigil import Frame, kit, use_frame
from sigil.elements import Element, box, row, text
from sigil.signals import signal

from marked_text.marks import INK, RED
from marked_text.passage import EDITIONS, FACE, VARIANTS, Variant, place


def readings(variant: Variant) -> list[tuple[str, bool]]:
    """What each edition has there, and whether it is the first to have it."""
    held, all_ = variant.first, [(variant.first, True)]
    for edition in EDITIONS[1:]:
        reading = variant.changed.get(edition, held)
        all_.append((reading, reading != held))
        held = reading
    return all_


def carried(variant: Variant) -> list[Element]:
    """A cell for each edition: a new reading in words, and one that is kept as a bar that goes on. Red is what is not of 1859."""
    cells = []
    for reading, new in readings(variant):
        color = INK if reading == variant.first else RED
        cells.append(box(text(reading if new else " ", font_family=FACE, font_size=17, color=color, white_space="nowrap"),
                         box(height=3, background=color, margin_left=0 if new else -36), gap=4, width="100%", padding_bottom=3))
    return cells


def changed(edition: int, back: bool) -> int:
    """How many readings an edition has as none before it had, or how many it put back as they were in 1859."""
    at = EDITIONS.index(edition)
    return sum(new and (reading == variant.first) is back for variant in VARIANTS for reading, new in readings(variant)[at:at + 1])


def section(page: Element) -> list[Element]:
    """The table beside the count. ``page`` is the text at the head of the sheet, which is asked where each phrase is."""
    stands = [signal("") for _ in VARIANTS]

    @use_frame
    def look(frame: Frame):
        # A line that is parted answers as two, at one height: what a reader counts are the heights.
        lines = page.text.lines
        heights = sorted({round(line.baseline) for line in lines})
        for variant, stand in zip(VARIANTS, stands):
            start, _ = place(variant.phrase)
            stand.set(next((f"{heights.index(round(line.baseline)) + 1}" for line in lines if line.start <= start < line.end), ""))

    table = kit.table([(text(stand, color=RED, font_weight=700), *carried(variant)) for variant, stand in zip(VARIANTS, stands)],
                      heads=("line", *(f"{edition}" for edition in EDITIONS)), left=range(1, 7),
                      grid_template_columns="34px 1.1fr 1.75fr 0.95fr 0.95fr 1.05fr 1.15fr", column_gap=20)
    new = {edition: changed(edition, False) for edition in EDITIONS[1:]}
    return [row(box(table, width=1010, flex_shrink=0),
                kit.numeral(sum(new.values()), caption="readings changed in one paragraph, over five editions",
                            aside=kit.table([(f"{edition}", f"{count}", f"{changed(edition, True)}") for edition, count in new.items()], heads=("edition", "changed", "put back")),
                            flex_grow=1), gap=44)]
