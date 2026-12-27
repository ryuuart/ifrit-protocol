"""What a save of the file keeps, and what a restart does not: a small tower that is really saved, five times, and then started again."""

import os
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from sigil import Graphics, Image, kit
from sigil.elements import Element, box, canvas, grid, image, text
from sigil.live import Live

from lists.drawing import ASH, INK, WARM, bar, dot, stroked, through, words

FILE = Path(__file__).parent / "inner_tower.py"


class Edit(NamedTuple):
    said: str
    old: str
    new: str
    comes_of_it: str


EDITS = [
    Edit("The colour", 'INK = "#141410"', 'INK = "#8f897b"', "The body read the colour, so it runs again, for the list as it is by now. Every row counts on, and shows the place it is in now as the one it came in."),
    Edit("What runs later", "count.set(count() + 1)", "count.set(count() + 3)", "The new function takes the place of the old. No body runs, and the rows count by three."),
    Edit("A wrong word", "text(number, width", "txt(number, width", "The save is refused. The version before it goes on as if nothing had been saved."),
    Edit("The word, mended", "txt(number, width", "text(number, width", "This is what runs already, so nothing changes."),
    Edit("Who it begins with", 'START = ["12", "7", "5"]', 'START = ["12", "7", "5", "22"]', "The line that begins the list was edited, so the list begins anew. A car that is in both lists counts on."),
]
CARS = ["12", "7", "5", "31", "22"]
OPENED = 3, "7"                               # the picture in which a row is opened by a click, and whose
EACH = 14                                       # pictures between two of them
HEIGHT = 22
WIDE, HIGH = 150, 116


class Moment(NamedTuple):
    runs: int                                   # how often the body has been mounted, as the sketch counts it
    rows: dict[str, tuple[float, int, int, str, str, str, int]]     # each row: how far down it is, how often its body has run, what it has counted, whether it is open,
    #                                             the place it came in as a later function has it and as the body wrote it, and the laps of its car


class Part(NamedTuple):
    """What came of one save, or of the start."""

    moments: list[Moment]
    picture: Image
    is_refused: bool


@cache
def run() -> list[Part]:
    parts = []
    with TemporaryDirectory() as folder:
        path = Path(folder) / FILE.name
        source = FILE.read_text(encoding="utf-8")
        path.write_text(source, encoding="utf-8")
        live = Live(path, target="cpu", pixel_ratio=2, report=lambda said: None)
        stamp = os.stat(path).st_mtime

        def go_on() -> Part:
            moments = []
            for picture in range(EACH):
                if not parts and picture == OPENED[0]:
                    x, y = 60, HEIGHT * 1.5     # the second row
                    for pressed in (None, True, False):
                        live.session.pointer(x, y, pressed)
                live.step(0.1)
                tree = live.session.context.tree
                shows = lambda name, number: tree.find(f"{name} {number}").shows
                rows = {number: (at.y, int(shows("bodies", number)), int(shows("count", number)), shows("opened", number), shows("began", number),
                                 shows("came", number).removeprefix("in "), int(shows("laps", number)))
                        for number in CARS if tree.find(number) and (at := tree.bounds(number))}
                moments.append(Moment(int(tree.find("runs").shows), rows))
            return Part(moments, live.image, live.error is not None)

        parts.append(go_on())
        for count, edit in enumerate(EDITS, 1):
            assert edit.old in source, f"{edit.old!r} is not in {FILE.name}"
            source = source.replace(edit.old, edit.new)
            path.write_text(source, encoding="utf-8")
            os.utime(path, (stamp + 9 * count, stamp + 9 * count))
            live.poll()
            parts.append(go_on())
        live.restart()
        parts.append(go_on())
    return parts


def became(before: Moment, after: Moment, is_refused: bool) -> list[tuple[str, str]]:
    """What a save did, read off the two pictures on either side of it."""
    ran = after.runs != before.runs or after.rows.keys() != before.rows.keys()
    both = [number for number in after.rows if number in before.rows]
    went_on = [number for number in both if after.rows[number][2] > before.rows[number][2]]
    same = [number for number in both if after.rows[number][2] > before.rows[number][2] and after.rows[number][5] == before.rows[number][5]]
    order = lambda moment: sorted(moment.rows, key=lambda number: moment.rows[number][0])
    is_open = OPENED[1] in after.rows and after.rows[OPENED[1]][3] == "True"
    return [("the save" if is_refused else "the body", "is refused" if is_refused else "runs again" if ran else "is not run"),
            ("the order", " ".join(order(after))),
            ("counts that go on", f"{len(went_on)} of {len(after.rows)}"),
            ("the place it came in still said", f"{len(same)} of {len(after.rows)}"),
            (f"{OPENED[1]} was opened", "and still is" if is_open else "and is shut")]


def score() -> Element:
    parts = run()

    def draw(pen: Graphics) -> None:
        wide = pen.width / len(parts)
        step = wide / EACH
        flat = [moment for part in parts for moment in part.moments]
        for number in CARS:
            stretch: list[tuple[float, float]] = []
            for place, moment in enumerate(flat):
                part, x = place // EACH, step * (place + 0.5)
                starts = place % EACH == 0 and place > 0
                is_new_body = starts and (part == len(parts) - 1 or flat[place - 1].runs != moment.runs)
                there = moment.rows.get(number)
                if stretch and (there is None or is_new_body):
                    stroked(pen, INK, 1.4)
                    through(pen, stretch)
                    if there is None or part == len(parts) - 1:
                        bar(pen, *stretch[-1], INK, 5)
                    stretch = []
                if there is None:
                    continue
                y = there[0] + HEIGHT / 2 + 4
                if not stretch:
                    dot(pen, x, y, INK, 2.8)
                    words(pen, f"{number} counts from {there[2] - (3 if part >= 2 else 1)}" if starts or place == 0 else number, x + 5, y - 3, 9.5, ASH)
                stretch.append((x, y))
            stroked(pen, INK, 1.4)
            through(pen, stretch)
        for part in range(1, len(parts)):
            stroked(pen, WARM, 2 if part == len(parts) - 1 else 1.2)
            pen.line(wide * part, 0, wide * part, pen.height)

    return canvas(draw, height=5 * HEIGHT + 2)


def section() -> list[Element]:
    parts = run()
    cells = []
    for place, part in enumerate(parts):
        if place == 0:
            title, line, comes = "It runs", "", "Three on the grid. A fourth comes, 7 is opened by a click, and passes 12."
        elif place <= len(EDITS):
            edit = EDITS[place - 1]
            title, line, comes = f"S{place}  {edit.said}", edit.new, edit.comes_of_it
        else:
            title, line, comes = "Restart", "live.restart()", "The file is run from its top and the clock starts at 0. Nothing is kept."
        figures = became(parts[place - 1].moments[-1], part.moments[0], part.is_refused) if place else []
        cells.append(box(
            text(title, font_size=12.5, font_weight=700, color=WARM if place else INK), text(line or " ", font_family=kit.MONO, font_size=9, line_height="12px", height=24),
            image(part.picture, width=WIDE, height=HIGH), text(comes, font_size=11, line_height="14px", color=ASH, height=76, margin_top=4),
            *(box(text(name, font_size=10, color=ASH), text(value, font_size=12, font_weight=600), border_width=(1, 0, 0, 0), border_color="#c9c4b8", padding=(3, 0)) for name, value in figures),
            gap=5, padding_right=14))
    return [score(), grid(*cells, grid_template_columns=f"repeat({len(parts)}, minmax(0px, 1fr))", column_gap=0, padding_right=0)]
