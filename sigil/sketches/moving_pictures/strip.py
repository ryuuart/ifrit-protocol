"""The film itself: playing, as every second one of its frames side by side, and in numbers."""

from math import floor

from sigil import kit
from sigil.elements import Element, box, row, text
from sigil.signals import computed
from sigil.video import Video

from . import films, stored
from .films import BEATS, FRAMES, WHOLE
from .look import RED, shown, taken

HELD_BY = {"One film": lambda: films.beat()[1], "A GIF": lambda: stored.stores()["held.gif"], "A sheet": lambda: stored.stores()["sheet.png"], "Packed": lambda: stored.stores()["packed.png"]}


def strip(time) -> Element:
    film = Video(films.beat()[1], loop=True)
    now = computed(lambda: floor(time() * FRAMES + 1e-6) % WHOLE)

    def cell(number: int) -> Element:
        standing = computed(lambda: now() // 2 * 2 == number)
        return box(shown(taken(films.beat()[1], number / FRAMES), 74, 74), text(f"{number}", classes="caption", color=computed(lambda: RED if standing() else None)), gap=2,
                   outline=computed(lambda: (2, "solid", RED) if standing() else (2, "solid", "transparent")), outline_offset=1)

    cells = box(*map(cell, range(0, WHOLE, 2)), display="grid", grid_template_columns="repeat(12, 74px)", column_gap=5, row_gap=6)
    rail = kit.timeline([(frame / WHOLE, f"{frame}") for frame in range(0, WHOLE + 1, 12)], at=computed(lambda: time() * FRAMES % WHOLE / WHOLE))
    return row(shown(film, 330, 248), box(cells, rail, text("Every second frame. Each stands for itself and for the next, which is left out: the red edge is round frame 6 at 6 and at 7.", classes="caption"), gap=8, width=943), gap=7)


def in_numbers(time) -> Element:
    now = computed(lambda: floor(time() * FRAMES + 1e-6) % WHOLE)
    size = lambda path: f"{path.stat().st_size / 1024:,.0f} KB"
    small = Video(films.beat()[1])
    return kit.columns(
        kit.numeral(computed(lambda: f"{now()}"), caption=f"is the frame that stands now, of {WHOLE}, from 0 to {WHOLE - 1}"),
        kit.table([("Frames", f"{WHOLE}"), ("that go by in a second", f"{small.fps:.0f}"), ("in a beat of the wings", f"{FRAMES}"), ("A beat of the insect", f"1/{BEATS} s"), ("Taken at", f"{FRAMES * BEATS} a second"), ("so slowed", f"{BEATS} times")],
                  heads=("The film", "")),
        kit.table([(name, size(find())) for name, find in HELD_BY.items()] + [("Two beats at 1280 × 720", size(films.beat()[0])), ("The same before the pond", size(films.pond(False)))], heads=("What the files come to", "")),
        spans=(4, 4, 4))
