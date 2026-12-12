"""What one frame of ``sigil.elements`` costs, stage by stage, and the work the tree does in it.

Run from ``sigil/``::

    .venv/bin/python python/benches/elements.py
    .venv/bin/python python/benches/elements.py --json results.json

The scene is rows of cards, at two sizes. Each case is what a sketch does
in one frame: describes the same tree again, renders the very same
elements, changes one text, one fill, one card's turn and fade or its
width, or every text; or, with no new description, states one fill anew
with ``placed.set`` or moves one element by its offset. The card whose
width changes does not shrink, so its row has it at the width it states.
After a few frames of warm-up, every stage of a frame is timed apart:
building the description (``describe``), ``tree.render`` (for the two
cases with no description, the ``set`` or the offset in its place),
``tree.lay_out`` and ``tree.paint``. The table gives the median of each
stage over the frames, the median of the whole frame and the frame below
which nineteen in twenty fall (``p95``), in microseconds, and the counts
the tree's work moved in a frame. ``first`` is the whole of the first
frame of warm-up, the one after a tree that did not change: it is the
frame that splits the tree's recordings along the path to what changed,
and the frame a sketch meets when something starts to move.

Where the machine has a graphics device, each case runs again in a
session of a sketch that shows the tree, its frames drawn live as a
window shows them, and ``device`` is the median of drawing a frame there
and finishing it: the frame drawn, then one pixel of another frame read
back, which waits for everything drawn before it. ``textured`` counts
the parts a frame showed from textures the device keeps. Both are a dash
where there is no device. ``--json`` writes the same results to a file
as well.

Only the public API is used, and the garbage collector runs as it does
for a sketch.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time

import sigil
from sigil import Frame, Session, compositor
from sigil.elements import Shadow, Tree, box, row, rule, text

SHEET = [
    rule(":root", size="10pt", ink="#e6edf3"),
    rule(".card", width="9rem", padding="0.75em", gap="0.25rem", fill="#203040",
         border_width=1, border_color="#5a6b7d", border_radius=8),
    rule(".raised", box_shadow=Shadow(0, 4, 12, color="#00000066")),
    rule(".title", size="1.25em", weight=700),
]


def card(column, label, **declared):
    return box(text(f"Card {label}", classes="title"), text("signal steady"), key=column,
               classes="card raised" if column % 3 == 0 else "card", **declared)


def cards(rows, columns, label=lambda line, column: f"{line}.{column}", first=None):
    """Rows of cards, each card labelled by ``label``, and the first card declaring ``first`` beside its own."""
    return [row((card(column, label(line, column), **(first or {}) if (line, column) == (0, 0) else {})
                 for column in range(columns)), key=f"row {line}", gap=8)
            for line in range(rows)]


SCENES = [("cards", 16, 4), ("cards", 40, 16)]
WARM_UP = 3
FRAMES = (20, 400)          # the fewest and the most frames measured
SECONDS = 1.0               # frames are measured until this much time has passed, within those bounds


def ink(frame):
    return f"#{40 + frame % 200:02x}3040"


def cases(rows, columns):
    """Each case by name: the very description rendered every frame, or a function of the frame's number and
    the first card mounted.

    A function answers the frame's description, or ``None`` when it changed
    what is mounted itself, with no description.
    """
    return {
        "described again": lambda number, first: cards(rows, columns),
        "same elements": cards(rows, columns),
        "one text": lambda number, first: cards(
            rows, columns, lambda line, column: number if (line, column) == (0, 0) else f"{line}.{column}"),
        "one fill": lambda number, first: cards(rows, columns, first={"fill": ink(number)}),
        "one turned and faded": lambda number, first: cards(
            rows, columns, first={"rotate": number / 100, "opacity": 0.5 + number % 10 / 25}),
        "one width": lambda number, first: cards(rows, columns, first={"width": 96 + number % 8, "flex_shrink": 0}),
        "every text": lambda number, first: cards(rows, columns, lambda line, column: f"{line}.{column} {number}"),
        "set a fill": lambda number, first: first.set(fill=ink(number)),
        "an offset": lambda number, first: setattr(first, "offset", (1 + number % 5, 0.0)),
    }


def frame(tree, case, number, first):
    """One frame of a case: the nanoseconds of each stage, ``describe`` ``None`` where nothing is built.

    Where nothing is described, what the case changed instead is timed as
    the render.
    """
    start = time.perf_counter_ns()
    description = case if isinstance(case, list) else case(number, first)
    described = time.perf_counter_ns()
    if description is not None:
        tree.render(description)
    rendered = time.perf_counter_ns()
    tree.lay_out()
    laid_out = time.perf_counter_ns()
    tree.paint()
    painted = time.perf_counter_ns()
    if description is None:
        describe, render = None, described - start
    else:
        describe, render = None if case is description else described - start, rendered - described
    return {"describe": describe, "render": render, "lay_out": laid_out - rendered, "paint": painted - laid_out}


STAGES = ("describe", "render", "lay_out", "paint")
WHOLE = ("frame", "p95", "first", "device")
COUNTS = ("stated", "arranged", "recorded", "kept", "textured")
WIDTH, HEIGHT = 1280, 720


def scene_tree(rows, columns):
    tree = Tree(WIDTH, HEIGHT, padding=16, gap=8, fill="#101820", sheet=SHEET)
    tree.render(cards(rows, columns))
    return tree


def on_device(rows, columns, case):
    """The median microseconds of drawing a frame of the case live on the device and finishing it, and the parts
    a frame showed from textures."""

    @sigil.sketch(size=(WIDTH, HEIGHT))
    class Shown:
        def setup(self):
            self.tree, self.number = scene_tree(rows, columns), 0
            self.first = self.tree.find("row 0").children[0]

        def draw(self):
            description = case if isinstance(case, list) else case(self.number, self.first)
            if description is not None:
                self.tree.render(description)
            self.number += 1
            return self.tree

    session = Session(Shown)
    # One pixel of another frame read back waits for everything drawn before it.
    finish = Frame(1, 1, 0.0, 0, {}, compositor.solid("#000000"))
    step = 1.0 / session.settings.fps
    for number in range(WARM_UP + 1):
        session.frame(number * step).draw("live")
    finish.render("device")
    timed, before, began = [], session.instance.tree.counts, time.perf_counter()
    while len(timed) < FRAMES[1] and (len(timed) < FRAMES[0] or time.perf_counter() - began < SECONDS):
        shown = session.frame((WARM_UP + 1 + len(timed)) * step)
        start = time.perf_counter_ns()
        shown.draw("live")
        finish.render("device")
        timed.append(time.perf_counter_ns() - start)
    textured = (session.instance.tree.counts - before).textured
    return statistics.median(timed) / 1000, textured / len(timed)


def measure(scene, rows, columns):
    """Every case on a tree of its own showing the scene: each stage's median and the counts a frame moved."""
    results = []
    for name, case in cases(rows, columns).items():
        tree = scene_tree(rows, columns)
        tree.paint()
        first = tree.find("row 0").children[0]
        opening = frame(tree, case, 0, first)
        for number in range(1, WARM_UP):
            frame(tree, case, number, first)
        timed, before, began = [], tree.counts, time.perf_counter()
        while len(timed) < FRAMES[1] and (len(timed) < FRAMES[0] or time.perf_counter() - began < SECONDS):
            timed.append(frame(tree, case, WARM_UP + len(timed), first))
        moved = tree.counts - before
        medians = {stage: None if timed[0][stage] is None else statistics.median(one[stage] for one in timed) / 1000
                   for stage in STAGES}
        whole = sorted(sum(one[stage] or 0 for stage in STAGES) for one in timed)
        medians["frame"] = statistics.median(whole) / 1000
        medians["p95"] = whole[min(len(whole) - 1, len(whole) * 19 // 20)] / 1000
        medians["first"] = sum(opening[stage] or 0 for stage in STAGES) / 1000
        counts = {count: getattr(moved, count) / len(timed) for count in COUNTS[:-1]}
        medians["device"], counts["textured"] = on_device(rows, columns, case) if sigil.has_device() else (None, None)
        results.append({"scene": scene, "elements": len(tree), "case": name, "frames": len(timed), **medians,
                        "counts": counts})
    return results


def table(results):
    """The results as plain text, one block a scene."""
    lines = []
    for scene, elements in dict.fromkeys((one["scene"], one["elements"]) for one in results):
        lines += ["", f"{scene}, {elements} elements: microseconds a frame, and the counts a frame moved",
                  f"{'case':<21}" + "".join(f"{stage:>8}" for stage in (*STAGES, *WHOLE))
                  + "".join(f"{count:>9}" for count in COUNTS)]
        for one in results:
            if (one["scene"], one["elements"]) == (scene, elements):
                lines.append(f"{one['case']:<21}"
                             + "".join("       -" if one[stage] is None else f"{one[stage]:8.0f}"
                                       for stage in (*STAGES, *WHOLE))
                             + "".join("        -" if one["counts"][count] is None else f"{one['counts'][count]:9g}"
                                       for count in COUNTS))
    return "\n".join(lines[1:])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", metavar="PATH", help="also write the results to this file as JSON")
    arguments = parser.parse_args()
    results = [one for scene in SCENES for one in measure(*scene)]
    print(table(results))
    if arguments.json:
        with open(arguments.json, "w") as file:
            json.dump(results, file, indent=2)


if __name__ == "__main__":
    main()
