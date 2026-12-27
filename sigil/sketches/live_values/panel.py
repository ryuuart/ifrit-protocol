"""The panel of tiles: four plates cut from one picture of the tiles there are. One tile is exchanged at a time, and one plate is made again."""

from functools import cache
from math import pi

import sigil
from sigil import Frame, Graphics, Image, fills, kit, motion, use_frame
from sigil.elements import Element, Tree, box, grid, image, row, text
from sigil.signals import computed, each, signal

from live_values.works import Works

INK, RED, ASH, HAIR, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "cell"))
PLATES, COLUMNS, ROWS, SIDE = 4, 8, 5, 34
PERIOD, FADE = 0.7, 0.45                    # the seconds from one exchange to the next, and how fast the wash over a plate goes
KINDS = ("plain", "straight", "curve", "points", "signal", "lamp")


@cache
def atlas() -> Image:
    """The six tiles side by side in one picture, each 34 units square."""
    pen = Graphics(SIDE * len(KINDS), SIDE)
    for kind in KINDS:
        pen.no_stroke()
        pen.fill("#fbfaf5")
        pen.rect(0, 0, SIDE, SIDE)
        pen.fill(HAIR)
        for x, y, wide, high in ((0, 0, 0.5, SIDE), (SIDE - 0.5, 0, 0.5, SIDE), (0, 0, SIDE, 0.5), (0, SIDE - 0.5, SIDE, 0.5)):
            pen.rect(x, y, wide, high)
        middle = SIDE / 2
        pen.fill(INK)
        if kind in ("straight", "points", "signal", "lamp"):
            pen.rect(0, middle - 2.5, SIDE, 5)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(5)
        pen.stroke_linecap("butt")
        if kind == "curve":
            pen.bezier(0, middle, middle, middle, middle, middle, middle, SIDE)
        elif kind == "points":
            pen.bezier(4, middle, middle, middle, middle, middle, middle, SIDE)
        pen.no_stroke()
        if kind == "signal":
            pen.fill(INK)
            pen.rect(12, 5, 13, 5)
            pen.rect(8, 3.5, 3, 8)
        elif kind == "lamp":
            pen.fill("#fbfaf5")
            pen.circle(middle, middle, 6)
            pen.fill(RED)
            pen.circle(middle, middle, 4.4)
        pen.translate(SIDE, 0)
    return sigil.render_cpu(pen.finish(), pen.width, pen.height, 3)


Tile = tuple[int, int]                      # which of the KINDS, and how many quarters of a turn it is laid round


def tile(kind: int, side: float, quarters: int = 0) -> Element:
    return image(fills.frame(atlas(), kind, columns=len(KINDS)), width=side, height=side, **({"rotate": quarters * pi / 2} if quarters else {}))


def kind_at(plate: int, cell: int) -> Tile:
    """What the panel has at a cell before anything is exchanged: two lines, joined twice, with their signals and lamps."""
    column, line = plate * COLUMNS + cell % COLUMNS, cell // COLUMNS
    plain, straight, curve, points, signal_, lamp = range(len(KINDS))
    if column in (5, 19) and line in (1, 2, 3):
        return ((points, 0), (straight, 1), (curve if column == 5 else points, 2))[line - 1]
    if line == 1 or line == 3 and column > 5:
        if (line, column) in ((1, 9), (1, 26), (3, 15), (3, 29)):
            return signal_, 0
        return (lamp if (column + line) % 5 == 2 else straight), 0
    return plain, 0


def exchange(step: int) -> tuple[int, int, int]:
    """What is done at a step: which plate, which cell of it that has a piece of line, and what goes there instead."""
    plate = step % PLATES
    along = [cell for cell in range(COLUMNS * ROWS) if kind_at(plate, cell)[0] and not kind_at(plate, cell)[1]]
    cell = along[step * 2654435761 % 2**32 % len(along)]
    others = [kind for kind in range(1, len(KINDS)) if kind != kind_at(plate, cell)[0]]
    return plate, cell, others[step % len(others)]


class Panel:
    """The panel in a tree of its own, so that what an exchange takes can be counted there."""

    def __init__(self, works: Works):
        self.works = works
        self.ran = [0]                          # how often the body of a plate has run
        self.last = signal(dict(ran=0, stated=0, recorded=0, kept=0))
        self.faded = [signal(0.0) for _ in range(PLATES)]
        self.done, self.since = 0, [-9.0] * PLATES
        self.revisions = [signal(0) for _ in range(PLATES)]
        self.tree = Tree(PLATES * COLUMNS * SIDE + 3 * 14, ROWS * SIDE)
        parts = each(computed(lambda: [(index, node()) for index, node in enumerate(works.plate)]), self.plate)
        self.tree.render(row(parts, gap=14))
        self.before = (0, self.tree.counts)
        use_frame(self.go)

    def plate(self, item: tuple[int, tuple[int, int] | None]) -> Element:
        """One plate with one cell of it exchanged. The wash over it follows a signal of its own, and fades with nothing described again."""
        self.ran[0] += 1
        index, edit = item
        kinds = [kind_at(index, cell) for cell in range(COLUMNS * ROWS)]
        if edit:
            kinds[edit[0]] = edit[1], 0
        marked = box(position="absolute", left=edit[0] % COLUMNS * SIDE, top=edit[0] // COLUMNS * SIDE, width=SIDE, height=SIDE, border=(2, "solid", RED)) if edit else None
        return box(grid(*(tile(kind, SIDE, quarters) for kind, quarters in kinds), grid_template_columns=f"repeat({COLUMNS}, {SIDE}px)"), marked,
                   box(position="absolute", inset=0, background="#e4002b", opacity=self.faded[index]), position="relative", width=COLUMNS * SIDE, height=ROWS * SIDE)

    def go(self, frame: Frame) -> None:
        ran, counts = self.ran[0], self.tree.counts
        if ran != self.before[0]:
            done = counts - self.before[1]
            self.last.set(dict(ran=ran - self.before[0], stated=done.stated, recorded=done.recorded, kept=done.kept))
        self.before = ran, counts
        step = motion.step_index(frame.time, period=PERIOD)
        if step > self.done:
            self.done = step
            index, cell, kind = exchange(step)
            self.works.circuit.begin("tile", f"Plate {index + 1}, one tile", "tile")
            edits = list(self.works.edits.peek())
            edits[index] = cell, kind
            self.works.edits.set(tuple(edits))
            self.since[index] = frame.time
            self.revisions[index].set(self.revisions[index].peek() + 1)
        for index, since in enumerate(self.since):
            self.faded[index].set(round(0.4 * motion.decay(frame.time - since, FADE), 3) if frame.time - since < 6 else 0.0)

    def element(self) -> Element:
        names = row(*(row(text(f"Plate {index + 1}", font_weight=700, font_size=12), text(computed(lambda revision=revision: f"exchanged {revision()}\N{MULTIPLICATION SIGN}"),
                          font_family=kit.MONO, font_size=10, color=ASH), justify_content="space-between", align_items="baseline", flex_basis=0, flex_grow=1)
                      for index, revision in enumerate(self.revisions)), gap=14)
        return box(names, image(self.tree, width="100%", height=ROWS * SIDE * 1160 / self.tree.width), gap=8)

    def tiles(self) -> Element:
        return row(*(box(tile(kind, 68), text(name, font_size=10.5, color=ASH), gap=5) for kind, name in enumerate(KINDS)), gap=16)

    def table(self) -> Element:
        """What the last exchange took of the tree the panel is."""
        return kit.table([
            ("plates made again", computed(lambda: f"{self.last()['ran']} of {PLATES}")), ("things stated anew", computed(lambda: f"{self.last()['stated']}")),
            ("painted", computed(lambda: f"{self.last()['recorded']}")), ("kept as they were painted", computed(lambda: f"{self.last()['kept']}")),
        ])
