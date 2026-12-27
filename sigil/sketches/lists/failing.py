"""A row that fails and keeps no other out, and the two ways back: by a save or by itself, and by being asked."""

import os
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple
from warnings import catch_warnings, simplefilter

from sigil import Graphics, Image, kit
from sigil.elements import Element, canvas, column, image, text
from sigil.live import Live
from sigil.signals import computed, each, error_boundary, signal
from sigil.testing import mount

from lists.drawing import ASH, INK, PAPER, ROSE, WARM, filled, stroked, words

FILE = Path(__file__).parent / "inner_entries.py"
GIVEN = '"46": "Keane",', '"46": "Keane", "88": "Costa",'       # what the save alters, and what to
LOOKED_AFTER = "IS_LOOKED_AFTER = False", "IS_LOOKED_AFTER = True"
WIDE, HIGH = 176, 124


class Told(NamedTuple):
    without: Image
    said: list[str]
    mended: Image
    looked_after: Image                         # the same with a boundary round each row


@cache
def told() -> Told:
    """The small sketch run from a copy of its file, and that copy saved with the entry that was missing."""
    with TemporaryDirectory() as folder:
        path = Path(folder) / FILE.name
        source = FILE.read_text(encoding="utf-8")
        path.write_text(source, encoding="utf-8")
        live = Live(path, target="cpu", pixel_ratio=2, report=lambda said: None)
        for _ in range(50):
            live.step(0.05)
        without = live.image
        # A host names the file by where it is, which on this sheet is of no use to anybody.
        said = [line.strip().replace(f'"{path}"', path.name).replace(str(path), path.name) for line in (live.error or "").splitlines()]
        path.write_text(source.replace(*GIVEN), encoding="utf-8")
        later = os.stat(path).st_mtime + 9
        os.utime(path, (later, later))
        live.poll()
        for _ in range(16):
            live.step(0.05)
        mended = live.image
        path.write_text(source.replace(*LOOKED_AFTER), encoding="utf-8")
        guarded = Live(path, target="cpu", pixel_ratio=2, report=lambda said: None)
        with catch_warnings():
            simplefilter("ignore")              # a fallback is warned of, and here it is what was meant
            for _ in range(50):
                guarded.step(0.05)
        return Told(without, [line for line in said if line and set(line) - set("~^ ")], mended, guarded.image)


PICTURES, RATE = 48, 12
LISTED, ENTERED, ASKED = 6, 20, 34              # the pictures in which 88 comes to the line, is entered, and is asked for again


@cache
def ways_back() -> dict[str, list[str]]:
    """What stands in the place of 88 in every picture: ``""`` before it is listed, ``"hole"``, ``"fallback"`` or ``"row"``."""
    found: dict[str, list[str]] = {}
    for name in ("no boundary", "error_boundary"):
        order, entries = signal(["91", "46"]), signal({"91": "Moreau", "46": "Keane"})

        def component(name=name) -> Element:
            def shown(number: str) -> Element:
                return text(computed(lambda: entries()[number]), key=number)

            def broken(error: Exception, try_again) -> Element:
                return text("Try again", key="again", on_click=try_again)

            return column(each(order, shown if name == "no boundary" else lambda number: error_boundary(lambda: shown(number), broken)))

        states = []
        with catch_warnings(), mount(component, fps=RATE, size=(120, 90), target="cpu") as page:
            simplefilter("ignore")              # a fallback is warned of, and here it is what was meant
            for picture in range(PICTURES):
                if picture == LISTED:
                    order.set(["91", "88", "46"])
                if picture == ENTERED:
                    entries.set({**entries(), "88": "Costa"})
                if picture == ASKED and page.find_all(key="again"):
                    page.click(page.find(key="again"))
                try:
                    page.advance()
                except RuntimeError:            # it is told once, and the pictures go on
                    pass
                states.append("row" if page.find_all(key="88") else "fallback" if page.find_all(key="again") else "hole" if picture >= LISTED else "")
        found[name] = states
    return found


def back() -> Element:
    """The place of 88 through four seconds, with no boundary and with one."""
    found = ways_back()

    def draw(pen: Graphics) -> None:
        left, high = 104, 22
        step = (pen.width - left) / PICTURES
        for at, said in ((LISTED, "88 is listed"), (ENTERED, "its entry comes"), (ASKED, "Try again")):
            x = left + step * at
            stroked(pen, WARM, 1.2)
            pen.line(x, 2, x, 78)
            words(pen, said, x + 4, 10, 10.5, WARM, 600)
        for lane, (name, states) in enumerate(found.items()):
            y = 20 + 32 * lane
            words(pen, name, 0, y + 15, 11.5 if lane == 0 else 10.5, INK, 700 if lane == 0 else 400, face=kit.SANS if lane == 0 else kit.MONO)
            for state in ("hole", "fallback", "row"):
                there = [picture for picture, now in enumerate(states) if now == state]
                if not there:
                    continue
                x, wide = left + step * there[0], step * len(there)
                if state == "row":
                    filled(pen, INK)
                    pen.rect(x, y, wide, high)
                    words(pen, "88 Costa", x + 8, y + 15, 11, PAPER, 700)
                elif state == "fallback":
                    filled(pen, ROSE)
                    pen.rect(x, y, wide, high)
                    words(pen, "88 no entry", x + 8, y + 15, 11, INK, 500)
                else:
                    stroked(pen, ASH, 1, (3, 3))
                    pen.rect(x + 0.5, y + 0.5, wide - 1, high - 1)

    return canvas(draw, height=80)


def section() -> list[Element]:
    found = told()
    raised = next(line for line in found.said if line.startswith("KeyError"))
    lines = found.said[1:found.said.index(raised)]
    return [
        kit.comparison(
            kit.figure(image(found.without, width=WIDE, height=HIGH), label="88 has no entry", caption="Its row fails and leaves a hole. The four others run on."),
            kit.figure(image(found.looked_after, width=WIDE, height=HIGH), label="With an error_boundary", caption="Something of your own stands in the place of the row."),
            kit.figure(image(found.mended, width=WIDE, height=HIGH), label="Its entry is saved", caption="The row comes and counts from 0. The others count on."), column_gap=20),
        kit.figure(kit.listing(*lines, raised, marked=("ENTRIES[number]", raised), font_size=10, line_height=1.45), label="What the host reports for as long as 88 is in the list"),
        kit.figure(back(), label="The same with no save: the entry arrives while the race goes on",
                   caption="With no boundary the row appears by itself as soon as its name can be worked out. A row inside error_boundary stays failed until someone presses Try again."),
    ]
