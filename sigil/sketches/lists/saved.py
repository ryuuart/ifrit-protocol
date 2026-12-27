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
    Edit("The colour", 'INK = "#141410"', 'INK = "#e4002b"', "The body read it, so the body runs again. Every row is made for the list as it is, and counts on."),
    Edit("What runs later", "count.set(count() + 1)", "count.set(count() + 3)", "It is put in the place of what runs. No body does."),
    Edit("A wrong word", "text(number)", "txt(number)", "It is refused. The last that worked goes on as if nothing had been saved."),
    Edit("The word, mended", "txt(number)", "text(number)", "It is what runs already, so nothing is to be done."),
    Edit("Who it begins with", '["12", "7", "5"]', '["12", "7", "5", "22"]', "The list begins anew, since the line that begins it did. Whoever is in both counts on."),
]
EACH = 14                                       # pictures between two of them
HEIGHT = 18


class Moment(NamedTuple):
    runs: int                                   # how often the body has been mounted, as the sketch counts it
    rows: dict[str, tuple[float, int]]          # each row: how far down it is, and what it has counted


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
            for _ in range(EACH):
                live.step(0.1)
                tree = live.session.context.tree
                rows = {number: (at.y, int(tree.find(f"count {number}").shows)) for number in ("12", "7", "5", "31", "22") if tree.find(number) and (at := tree.bounds(number))}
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
    went_on = [number for number in both if after.rows[number][1] > before.rows[number][1]]
    order = lambda moment: sorted(moment.rows, key=lambda number: moment.rows[number][0])
    return [("the body", "is refused" if is_refused else "runs again" if ran else "is not run"),
            ("the order", " ".join(order(after))),
            ("counts that go on", f"{len(went_on)} of {len(after.rows)}")]


def score() -> Element:
    parts = run()

    def draw(pen: Graphics) -> None:
        wide = pen.width / len(parts)
        step = wide / EACH
        flat = [moment for part in parts for moment in part.moments]
        for number in ("12", "7", "5", "31", "22"):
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
                    words(pen, f"{number} counts from {there[1] - (3 if part >= 2 else 1)}" if starts or place == 0 else number, x + 5, y - 3, 9.5, ASH)
                stretch.append((x, y))
            stroked(pen, INK, 1.4)
            through(pen, stretch)
        for part in range(1, len(parts)):
            stroked(pen, WARM, 2 if part == len(parts) - 1 else 1.2)
            pen.line(wide * part, 0, wide * part, pen.height)

    return canvas(draw, height=5 * HEIGHT + 6)


def section() -> list[Element]:
    parts = run()
    cells = []
    for place, part in enumerate(parts):
        if place == 0:
            title, line, comes = "It runs", "", "Three on the grid, a fourth comes, and one passes."
        elif place <= len(EDITS):
            edit = EDITS[place - 1]
            title, line, comes = f"S{place}  {edit.said}", edit.new, edit.comes_of_it
        else:
            title, line, comes = "Restart", "live.restart()", "The file from its top, the clock from 0. Nothing is kept."
        figures = became(parts[place - 1].moments[-1], part.moments[0], part.is_refused) if place else []
        cells.append(box(
            text(title, font_size=12.5, font_weight=700, color=WARM if place else INK), text(line or " ", font_family=kit.MONO, font_size=9, line_height="12px", height=24),
            image(part.picture, width=76, height=92), text(comes, font_size=11, line_height="14px", color=ASH, height=72, margin_top=4),
            *(box(text(name, font_size=10, color=ASH), text(value, font_size=12, font_weight=600), border_width=(1, 0, 0, 0), border_color="#c9c4b8", padding=(3, 0)) for name, value in figures),
            gap=5, padding_right=14))
    return [score(), grid(*cells, grid_template_columns=f"repeat({len(parts)}, minmax(0px, 1fr))", column_gap=0, padding_right=0)]
