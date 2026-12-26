"""What one frame of ``sigil.elements`` costs, stage by stage, and the work the tree does in it.

Run from ``sigil/``::

    .venv/bin/python python/benches/elements.py
    .venv/bin/python python/benches/elements.py --json results.json
    .venv/bin/python python/benches/elements.py --case "remembered parts"

One scene is rows of cards, at two sizes; another some thousands of
small boxes, of which one changes each frame, none large enough or full
enough to be worth much on its own; another a list far longer than the
surface, scrolled by whole pixels or between them; another a page of
panels full of small print, drawn at two pixels a unit, of which one
changes; another rows of labels, at two sizes, each a short text by
itself and every one of them another in each frame; and the last one flat
list of records. Each case is what a sketch does in
one frame: describes the same tree again, renders the very same
elements, renders them in a box whose own step paints each row by itself
(``one by one``) or all of them with a setting of its own in force (``under
a stroke``), changes one text, changes one text where a function that
remembers the cards it made gives every other card as the very element
of the frame before (``remembered parts``), changes one fill, one card's turn and fade or its
width, or every text, to strings never shown before or to those of two
frames ago (``texts that come back``); or, with no new description, states one fill anew
with ``placed.set``, always the first card's or each card's in turn, a
different one every frame, moves one element by its offset, or writes the
signal that one card's fill or one text follows (``a live fill``, ``a live
text``), whose element the tree states again as it lays out. ``a child in``
and ``a child out`` write the signal that a computed among the page's rows
reads, which mounts one box after them or lets it go; ``one row by its own
signal`` the signal of one record of the list, each a computed of its own;
and ``a list cleared`` empties the signal of a list that holds every record.
``a stylesheet changes`` writes the signal that the stylesheet of one card
follows, which lays a second set of rules over it or takes it away; ``the
page's stylesheet changes`` that of an element round every card; and ``the
page's colour on its way`` is every frame of a change of that element's
colour, which each text takes from it.
``a row in``, ``a row out`` and ``a row changed`` write the signal of a list
shown by ``each``, of marks beside the cards or of the records, with one item
more in its middle, one less, or, of a dictionary whose keys are listed, another
value under one key, which the row looks up; ``each in a draw``
describes the cards in every frame as ``described again`` does, each row and
each card by an ``each`` made anew.
What these need put back is put back and painted before each frame,
outside of what is timed and counted. The card whose
width changes does not shrink, so its row has it at the width it states.
After a few frames of warm-up, every stage of a frame is timed apart:
building the description (``describe``), ``tree.render`` (for the
cases with no description, the ``set``, the offset or the write in its place),
``tree.lay_out`` and ``tree.paint``. The table gives the median of each
stage over the frames, the median of the whole frame and the frame below
which nineteen in twenty fall (``p95``), in microseconds, and the counts
the tree's work moved in a frame. ``first`` is the whole of the first
frame of warm-up, the one after a tree that did not change: it is the
frame a sketch meets when something starts to move.

Where the machine has a graphics device, each case runs again in a
session of a sketch that shows the tree, and five columns say what
its frames there cost. Three are of drawing alone: the frame drawn, then one pixel of
another frame read back, which waits for everything drawn before it.
``device`` is the median of frames drawn live, as a window shows them,
once every part the tree shows from a texture the device keeps has one;
``vectors`` that of the same frames drawn otherwise, every part from its
recording; and ``worst`` the dearest live frame on the way there, in
which parts become textures: the frames after a session's first, until
none shows more of them than the frame before, and the median over a few
sessions. ``live`` and ``still`` are the medians of whole frames, of the
sketch's drawing and the tree's painting with the device's, the first of
those drawn live and the second of the others: what painting a frame live
adds is in the first and not in ``device``. ``textured`` counts the parts a live frame showed from
textures. All are a dash where there is no device. ``--json`` writes the
same results to a file as well, and ``--case`` runs one case alone, in
every scene that has it.

Another table is of one canvas of many marks, each case a sketch of its own,
of which the whole of ``session.frame`` is timed and of which it says how
often the drawing ran in a frame. ``a still drawing`` is of a sketch that is
a function and ``a drawing of the time`` reads the time in one; ``a drawing
asked again`` is the still one in a sketch that is a class.

Two more are of sketches that are functions, of which the whole of
``session.frame`` is timed. In the one 1, 100 or 1,000 small boxes move in every
frame, and one among 10,000 that stand: ``moved by handle`` assigns to each box,
and ``moved by signal`` writes the signal that each follows. In the other the
signal of a list is written that has 100 or 1,000 rows, whose components are run
once: ``its row in`` and ``its row out`` make one row in the middle and end it,
and ``its row changed`` replaces what one looks up. The frame that puts the
list back is not timed.

Only the public API is used, and a session is open throughout, so the
garbage collector runs as it does for a sketch.
"""

from __future__ import annotations

import argparse
import functools
import json
import statistics
import time
from itertools import count as count_up
from math import sin

import sigil
from sigil import Session, compositor
from sigil.elements import Shadow, Tree, box, canvas, paint, row, rule, text
from sigil.session import ComposedFrame
from sigil.signals import computed, each, signal

STYLESHEET = [
    rule(":root", font_size="10pt", color="#e6edf3"),
    rule(".card", width="9rem", padding="0.75em", gap="0.25rem", background="#203040",
         border_width=1, border_color="#5a6b7d", border_radius=8),
    rule(".raised", box_shadow=Shadow(0, 4, 12, color="#00000066")),
    rule(".title", font_size="1.25em", font_weight=700),
]


def card(column, label, **declared):
    return box(text(f"Card {label}", classes="title"), text("signal steady"), key=column,
               classes="card raised" if column % 3 == 0 else "card", **declared)


def cards(rows, columns, label=lambda line, column: f"{line}.{column}", first=None, card=card):
    """Rows of cards, each made by ``card`` and labelled by ``label``, the first declaring ``first`` beside its own."""
    return [row((card(column, label(line, column), **(first or {}) if (line, column) == (0, 0) else {})
                 for column in range(columns)), key=f"row {line}", gap=8)
            for line in range(rows)]


def boxes(rows, columns):
    """Rows of small boxes with a square in each."""
    return [row((box(box(width=5, height=5, background="#8fb0d0"), key=column, width=14, height=12, padding=2,
                     background="#203040")
                 for column in range(columns)), key=f"row {line}", gap=2)
            for line in range(rows)]


def lines(rows, columns):
    """A list of rows of two texts, in one element that is moved to scroll it."""
    return box((row((text(f"Row {line}.{column}, signal steady") for column in range(columns)), key=f"row {line}",
                    padding=8, gap=8, background=f"#{40 + line * 37 % 60:02x}3a50", border_radius=8, flex_shrink=0)
                for line in range(rows)), key="list", position="absolute", left=100, top=0, width=600, gap=10,
               flex_direction="column")


def panels(rows, columns):
    """Rows of panels of small print."""
    return [row((box(text("signal steady and level " * 13, font_size=8), key=column, width=148, height=132, padding=6,
                     background=f"#{40 + (line * columns + column) * 37 % 60:02x}3a50")
                 for column in range(columns)), key=f"row {line}", gap=6)
            for line in range(rows)]


def labels(rows, columns, label=lambda line, column: f"{line}.{column}"):
    """Rows of short texts, each as wide as its words."""
    return [row((text(label(line, column), key=column, flex_shrink=0) for column in range(columns)),
                key=f"row {line}", gap=4)
            for line in range(rows)]


def record(line, value):
    return row(text(f"record {line}"), text(value), key=f"row {line}", height=5, flex_shrink=0, font_size=4,
               background="#1c2430")


def records(rows, columns):
    """One flat list of rows, far longer than the surface."""
    return [record(line, line) for line in range(rows)]


# Each by name, with its rows, its columns and the pixels a unit it is drawn at.
SCENES = [("cards", cards, 16, 4, 1.0), ("cards", cards, 40, 16, 1.0), ("boxes", boxes, 44, 76, 1.0),
          ("list", lines, 300, 2, 1.0), ("panels", panels, 5, 8, 2.0), ("labels", labels, 32, 20, 1.0),
          ("labels", labels, 64, 40, 1.0), ("records", records, 1000, 1, 1.0)]
WARM_UP = 3
SETTLED = 12                # a live tree has the textures it will show once this many frames show no more
LONGEST = 200               # and is taken to after this many
SESSIONS = 3                # how many sessions the dearest frame of the warm-up is the median of
FRAMES = (20, 400)          # the fewest and the most frames measured
MARKS = 1000                # how many circles the drawing of the last table is of
SECONDS = 1.0               # frames are measured until this much time has passed, within those bounds


def ink(frame):
    return f"#{40 + frame % 200:02x}3040"


def in_turn(first, number):
    """The card ``number`` cards after the first, row by row."""
    rows = first.parent.parent.children
    line, column = divmod(number, len(first.parent.children))
    return rows[line].children[column]


def one_by_one(graphics, placed):
    """A step that paints each element its own holds by itself."""
    for child in placed.children:
        paint.subtree(graphics, child)


def under_a_stroke(graphics, placed):
    """A step that paints what its element holds with a setting of its own in force."""
    graphics.stroke_width(3)
    paint.children(graphics, placed)


one_by_one.paints_children = under_a_stroke.paints_children = True


def live_fill():
    """A case that writes the signal the first card's fill follows from the first frame on."""
    fill = signal(ink(0))

    def case(number, first):
        if number == 0:
            first.set(background=fill)
        fill.set(ink(number))
    return case


def live_text():
    """A case that writes the signal a text of the first card shows from the first frame on."""
    words = signal("signal")

    def case(number, first):
        if number == 0:
            first.children[1].set(content=words)
        words.set(f"signal {number}")
    return case


def described_once(description, write, rest=None):
    """A case that describes a tree in the first frame and from then on has ``write`` change it, handed the frame's number.

    ``rest`` puts back what the write is to change, before each frame.
    """
    def case(number, first):
        if number == 0:
            return description
        write(number)

    def rested(tree):
        rest()
        tree.paint()
    case.rested = rest and rested
    return case


def a_child(scene, rows, columns, comes):
    """A case in which a box after the rows of a scene comes, or goes."""
    is_open = signal(not comes)
    panel = computed(lambda: box(key="panel", height=8, background="#efb87e") if is_open() else None)
    return described_once([*scene(rows, columns), panel], lambda number: is_open.set(comes), lambda: is_open.set(not comes))


def a_row_of_its_own(rows):
    """A case that writes the signal of one record, each of which is a computed."""
    values = [signal(line) for line in range(rows)]
    return described_once([computed(lambda line=line: record(line, values[line]())) for line in range(rows)],
                          lambda number: values[rows // 2].set(f"{number} written"))


def a_list_cleared(rows):
    """A case that empties a signal of the whole list."""
    listed, full = signal(()), records(rows, 1)
    return described_once([listed], lambda number: listed.set(()), lambda: listed.set(full))


def a_row(around, component, count):
    """The cases in which one of ``count`` items of a list comes, goes or has another value, its rows among ``around(...)``."""
    items, middle = [*range(count)], count // 2
    less = [*items[:middle], *items[middle + 1:]]

    def case(before, after):
        shown = signal(before)
        return described_once(around(each(shown, lambda line: component(line, 0))), lambda number: shown.set(after),
                              lambda: shown.set(before))

    values = signal(dict.fromkeys(items, 0))
    looked_up = [computed(lambda line=line: values()[line]) for line in items]
    changed = described_once(around(each(values, lambda line: component(line, looked_up[line]()))),
                             lambda number: values.set({**values(), middle: 1 + number % 199}),
                             lambda: values.set({**values(), middle: 0}))
    return {"a row in": case(less, items), "a row out": case(items, less), "a row changed": changed}


DIMMED = [rule(":root", background="#101418", color="#7d8894"), rule(".title", color="#9fb0c0")]


def a_stylesheet(around):
    """A case that lays a second set of rules over what ``around`` gives the stylesheet to, or takes it away, in turn."""
    dimmed = signal(False)
    return described_once(around([computed(lambda: DIMMED if dimmed() else None)]),
                          lambda number: dimmed.set(number % 2 == 1))


def a_colour_on_its_way(rows, columns):
    """A case in which the colour of an element round every card is on its way to another in every frame."""
    ends = signal("#e6edf3")
    page = [box(cards(rows, columns), color=ends, transition="color 1000s linear", gap=8)]

    def case(number, first):
        if number == 0:
            ends.set("#e6edf3")
            return page
        ends.set("#ff7b72")
        case.tree.update(number / 60)
    # The tree of the case, which it is handed before each frame.
    case.rested = lambda tree: setattr(case, "tree", tree)
    return case


def mark(line, number):
    return box(height=2, width=20 + line, background=ink(number))


def cards_by_each(rows, columns):
    """The rows of cards, each row and each card a row of an ``each``."""
    return [each(range(rows), lambda line: row(each(range(columns), lambda column: card(column, f"{line}.{column}")),
                                               key=f"row {line}", gap=8))]


def cases(scene, rows, columns):
    """Each case of a scene by name: the very description rendered every frame, or a function of the frame's number and
    the first card mounted.

    A function answers the frame's description, or ``None`` when it changed
    what is mounted itself, with no description.
    """
    if scene is lines:
        return {doing: lambda number, first, step=step: first.parent.parent.set(translate_y=-step * number)
                for doing, step in (("scrolled", 1), ("scrolled between", 0.37))}
    if scene in (boxes, panels):
        return {"set a fill": lambda number, first: first.set(background=ink(number)),
                "a live fill": live_fill(),
                **({"a child in": a_child(scene, rows, columns, True), "a child out": a_child(scene, rows, columns, False)}
                   if scene is boxes else {})}

    if scene is records:
        return {"one row by its own signal": a_row_of_its_own(rows), "a list cleared": a_list_cleared(rows),
                **a_row(lambda listed: [listed], record, rows)}
    if scene is labels:
        return {"every text": lambda number, first: labels(rows, columns, lambda line, column: f"{line}.{column} {number}"),
                "texts that come back": lambda number, first: labels(
                    rows, columns, lambda line, column: f"{line}.{column} {number % 2}")}

    def one_text(number):
        """The label of each card: the frame's number on the first."""
        return lambda line, column: number if (line, column) == (0, 0) else f"{line}.{column}"

    # It remembers one frame's cards, so the first card's of the frame before is the one it forgets.
    remembered = functools.lru_cache(maxsize=rows * columns)(card)
    return {
        "described again": lambda number, first: cards(rows, columns),
        "each in a draw": lambda number, first: cards_by_each(rows, columns),
        "same elements": cards(rows, columns),
        **{name: [box(cards(rows, columns), paint=step, flex_direction="column", gap=8)]
           for name, step in (("one by one", one_by_one), ("under a stroke", under_a_stroke))},
        "one text": lambda number, first: cards(rows, columns, one_text(number)),
        "remembered parts": lambda number, first: cards(rows, columns, one_text(number), card=remembered),
        "one fill": lambda number, first: cards(rows, columns, first={"background": ink(number)}),
        "one turned and faded": lambda number, first: cards(
            rows, columns, first={"rotate": number / 100, "opacity": 0.5 + number % 10 / 25}),
        "one width": lambda number, first: cards(rows, columns, first={"width": 96 + number % 8, "flex_shrink": 0}),
        "every text": lambda number, first: cards(rows, columns, lambda line, column: f"{line}.{column} {number}"),
        "set a fill": lambda number, first: first.set(background=ink(number)),
        "a live fill": live_fill(),
        "a live text": live_text(),
        "a child in": a_child(scene, rows, columns, True),
        "a child out": a_child(scene, rows, columns, False),
        **a_row(lambda listed: [*cards(rows, columns), box(listed, key="marks")], mark, rows),
        "a stylesheet changes": a_stylesheet(lambda sheet: cards(rows, columns, first={"stylesheet": sheet})),
        "the page's stylesheet changes": a_stylesheet(lambda sheet: [box(cards(rows, columns), gap=8, stylesheet=sheet)]),
        "the page's colour on its way": a_colour_on_its_way(rows, columns),
        "an offset": lambda number, first: setattr(first, "offset", (1 + number % 5, 0.0)),
        "each in turn": lambda number, first: in_turn(first, number % (rows * columns)).set(background=ink(number)),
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
WHOLE = ("frame", "p95", "first", "device", "vectors", "worst", "live", "still")
DRAWN = WHOLE[3:]
COUNTS = ("paired", "stated", "arranged", "recorded", "kept", "textured")
WIDTH, HEIGHT = 1280, 720


def scene_tree(scene, rows, columns):
    tree = Tree(WIDTH, HEIGHT, padding=16, gap=8, background="#101820", stylesheet=STYLESHEET)
    tree.render(scene(rows, columns))
    return tree


class Showing:
    """A session of a sketch that shows a tree of a scene and does one case in every frame."""

    def __init__(self, scene, rows, columns, scale, case):

        @sigil.sketch(size=(WIDTH, HEIGHT))
        class Shown:
            def setup(self):
                self.tree, self.number = scene_tree(scene, rows, columns), 0
                self.first = self.tree.find("row 0").children[0]

            def draw(self):
                description = case if isinstance(case, list) else case(self.number, self.first)
                if description is not None:
                    self.tree.render(description)
                self.number += 1
                return self.tree

        self.session, self.number, self.textured, self.scale = Session(Shown), 0, 0, scale
        self.rested = getattr(case, "rested", None)
        # One pixel of another frame read back waits for everything drawn before it.
        self.finish = ComposedFrame(1, 1, 0.0, 0, {}, compositor.solid("#000000"))

    def frame(self, target):
        """The next frame, drawn to ``target`` and finished: the nanoseconds of drawing it, and of all of it."""
        if self.rested is not None and self.session.instance:
            self.rested(self.session.instance.tree)
        before = self.session.instance.tree.counts.textured if self.session.instance else 0
        began = time.perf_counter_ns()
        shown = self.session.frame(self.number / self.session.settings.fps)
        self.number += 1
        start = time.perf_counter_ns()
        shown.draw(target, self.scale)
        self.finish.render("device")
        done = time.perf_counter_ns()
        self.textured = self.session.instance.tree.counts.textured - before
        return done - start, done - began

    def settle(self):
        """Draws live frames until the tree has the textures it will show, and says what the dearest one took."""
        self.frame("live")
        dearest, most, since = 0, 0, 0
        while since < SETTLED and self.number < LONGEST:
            dearest = max(dearest, self.frame("live")[0])
            since = 0 if self.textured > most else since + 1
            most = max(most, self.textured)
        return dearest

    def median(self, target):
        """The median microseconds of drawing a frame and of all of it, and the parts one showed from textures."""
        timed, textured, began = [], 0, time.perf_counter()
        while len(timed) < FRAMES[1] and (len(timed) < FRAMES[0] or time.perf_counter() - began < SECONDS):
            timed.append(self.frame(target))
            textured += self.textured
        drawing, whole = (statistics.median(times) / 1000 for times in zip(*timed))
        return drawing, whole, textured / len(timed)


def on_device(*showing):
    """What a frame of the case costs on the device: the columns of ``DRAWN``, in microseconds, and the
    parts a live frame showed from textures."""
    vectors = Showing(*showing)
    for _ in range(WARM_UP + 1):
        vectors.frame("device")
    drawn, still, _ = vectors.median("device")
    dearest = []
    for _ in range(SESSIONS):
        live = Showing(*showing)
        dearest.append(live.settle())
    shown, whole, textured = live.median("live")
    return dict(zip(DRAWN, (shown, drawn, statistics.median(dearest) / 1000, whole, still))), textured


def measure(name, scene, rows, columns, scale, only=None):
    """Every case, or the one named ``only``, on a tree of its own showing the scene: each stage's median and the
    counts a frame moved."""
    results = []
    for doing, case in cases(scene, rows, columns).items():
        if only not in (None, doing):
            continue
        tree = scene_tree(scene, rows, columns)
        tree.paint()
        first = tree.find("row 0").children[0]
        rested = getattr(case, "rested", None) or (lambda tree: None)
        opening = frame(tree, case, 0, first)
        for number in range(1, WARM_UP):
            rested(tree)
            frame(tree, case, number, first)
        timed, counts, began = [], dict.fromkeys(COUNTS[:-1], 0), time.perf_counter()
        while len(timed) < FRAMES[1] and (len(timed) < FRAMES[0] or time.perf_counter() - began < SECONDS):
            rested(tree)
            before = tree.counts
            timed.append(frame(tree, case, WARM_UP + len(timed), first))
            moved = tree.counts - before
            for count in counts:
                counts[count] += getattr(moved, count)
        medians = {stage: None if timed[0][stage] is None else statistics.median(one[stage] for one in timed) / 1000
                   for stage in STAGES}
        whole = sorted(sum(one[stage] or 0 for stage in STAGES) for one in timed)
        medians["frame"] = statistics.median(whole) / 1000
        medians["p95"] = whole[min(len(whole) - 1, len(whole) * 19 // 20)] / 1000
        medians["first"] = sum(opening[stage] or 0 for stage in STAGES) / 1000
        counts = {count: moved / len(timed) for count, moved in counts.items()}
        drawn, counts["textured"] = (on_device(scene, rows, columns, scale, case) if sigil.has_device()
                                     else (dict.fromkeys(DRAWN), None))
        medians.update(drawn)
        results.append({"scene": name, "elements": len(tree), "case": doing, "frames": len(timed), **medians,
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


def drawings(only=None):
    """What a frame of a sketch with one drawing of many marks costs, by when the drawing is run."""
    ran = 0

    def marks(pen, moment=0.0):
        nonlocal ran
        ran += 1
        pen.no_stroke()
        pen.fill("#efb87e")
        for number in range(MARKS):
            pen.circle(20 + 20 * (number % 40) + 8 * sin(moment + number), 20 + 20 * (number // 40), 6)

    def still():
        return box(canvas(marks, flex_grow=1))

    def timed():
        clock = sigil.use_time()
        return box(canvas(lambda pen: marks(pen, clock()), flex_grow=1))

    class Asked:
        def draw(self):
            return still()

    results = []
    for doing, made in {"a still drawing": still, "a drawing of the time": timed, "a drawing asked again": Asked}.items():
        if only not in (None, doing):
            continue
        session = warmed_up(made)
        ran = 0
        took = whole_frames(session)
        results.append({"scene": "drawing", "case": doing, **took, "drawn": ran / took["frames"]})
    return results


def warmed_up(made):
    """A session of a sketch that is ``made``, with the frames of warm-up behind it."""
    session = Session(sigil.sketch(size=(WIDTH, HEIGHT))(made))
    for number in range(WARM_UP):
        session.frame(number / 60)
    return session


def whole_frames(session, every=1):
    """What a frame of a session takes, which is finished after: how many were timed, their median and their ``p95``.

    Timed is the last of ``every`` so many frames.
    """
    took, began, shown = [], time.perf_counter(), WARM_UP
    while len(took) < FRAMES[1] and (len(took) < FRAMES[0] or time.perf_counter() - began < SECONDS):
        for _ in range(every):
            start = time.perf_counter_ns()
            session.frame(shown / 60)
            passed = time.perf_counter_ns() - start
            shown += 1
        took.append(passed)
    session.finish()
    took.sort()
    return {"frames": len(took), "frame": statistics.median(took) / 1000,
            "p95": took[min(len(took) - 1, len(took) * 19 // 20)] / 1000}


def bar(number, **declared):
    """One of many small boxes, each at a place of its own."""
    return box(position="absolute", left=8 * (number % 100), top=4 * (number // 100), width=6, height=3,
               background="#61d9cc", **declared)


def by_handle(moving, standing):
    """A sketch of so many boxes that are assigned to in every frame, among others that stand."""
    def page():
        bars = [bar(number) for number in range(moving + standing)]

        @sigil.use_frame
        def move(frame):
            for number, one in enumerate(bars[:moving]):
                one.translate_y = 8 * sin(frame.time + number)
        return box(bars)
    return page


def by_signal(moving, standing):
    """The same boxes, of which the ones that move follow a signal each."""
    def page():
        moved = [signal(0.0) for _ in range(moving)]

        @sigil.use_frame
        def move(frame):
            for number, one in enumerate(moved):
                one.set(8 * sin(frame.time + number))
        return box((bar(number, translate_y=one) for number, one in enumerate(moved)),
                   (bar(number) for number in range(moving, moving + standing)))
    return page


def moves(only=None):
    """What a frame costs in which elements move, by how many do, beside how many, and by what moves them."""
    results = []
    for moving, standing in ((1, 0), (100, 0), (1000, 0), (1, 10_000)):
        for doing, made in {"moved by handle": by_handle, "moved by signal": by_signal}.items():
            if only in (None, doing):
                results.append({"scene": "moves", "case": doing, "moving": moving, "standing": standing,
                                **whole_frames(warmed_up(made(moving, standing)))})
    return results


def a_row_of_a_body(count, change):
    """A sketch of a list of so many rows, each made once, in which ``change`` is made in every other frame and put back
    in the one before."""
    middle = count // 2

    def page():
        whole = {line: 0 for line in range(count)}
        less = {line: 0 for line in whole if line != middle}
        before = less if change == "in" else whole
        values, frames = signal(before), count_up(WARM_UP + 1)

        @sigil.use_frame
        def write(frame):
            number = next(frames)
            values.set(before if number % 2 else {"in": whole, "out": less, "changed": {**whole, middle: number}}[change])

        def line(number):
            return bar(number, translate_y=computed(lambda: values()[number] % 7))
        return box(each(values, line))
    return page


def rows_of_a_body(only=None):
    """What a frame costs in which one row of a list comes, goes or shows another value, by how many rows there are."""
    return [{"scene": "rows of a body", "case": doing, "rows": count,
             **whole_frames(warmed_up(a_row_of_a_body(count, change)), every=2)}
            for count in (100, 1000)
            for doing, change in {"its row in": "in", "its row out": "out", "its row changed": "changed"}.items()
            if only in (None, doing)]


def rows_table(results):
    lines = ["", "rows whose components are run once: microseconds a frame",
             f"{'case':<24}    rows   frame     p95"]
    lines += [f"{one['case']:<24}{one['rows']:8}{one['frame']:8.0f}{one['p95']:8.0f}" for one in results]
    return "\n".join(lines)


def moves_table(results):
    lines = ["", "elements that move: microseconds a frame",
             f"{'case':<24}  moving  beside   frame     p95"]
    lines += [f"{one['case']:<24}{one['moving']:8}{one['standing']:8}{one['frame']:8.0f}{one['p95']:8.0f}"
              for one in results]
    return "\n".join(lines)


def drawings_table(results):
    lines = ["", f"a drawing of {MARKS} marks: microseconds a frame, and how often the drawing ran in one",
             f"{'case':<24}   frame     p95   drawn"]
    lines += [f"{one['case']:<24}{one['frame']:8.0f}{one['p95']:8.0f}{one['drawn']:8g}" for one in results]
    return "\n".join(lines)


@sigil.sketch(size=(1, 1))
class Idle:
    """A sketch that shows nothing, for a session to be open."""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", metavar="PATH", help="also write the results to this file as JSON")
    parser.add_argument("--case", metavar="NAME", help="run only the case of this name, in every scene that has it")
    arguments = parser.parse_args()
    session = Session(Idle, start=True)
    results = [one for scene in SCENES for one in measure(*scene, only=arguments.case)]
    drawn, moved, listed = drawings(arguments.case), moves(arguments.case), rows_of_a_body(arguments.case)
    session.finish()
    if not (results or drawn or moved or listed):
        parser.error(f"no scene has a case named {arguments.case!r}")
    if results:
        print(table(results))
    if drawn:
        print(drawings_table(drawn))
    if moved:
        print(moves_table(moved))
    if listed:
        print(rows_table(listed))
    if arguments.json:
        with open(arguments.json, "w", encoding="utf-8") as file:
            json.dump(results + drawn + moved + listed, file, indent=2)


if __name__ == "__main__":
    main()
