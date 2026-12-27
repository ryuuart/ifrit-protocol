"""The panel of tiles: four plates cut from one picture of the tiles there are, laid twice over. One tile is exchanged in both at a time: in
the first its plate is made again by the function that makes plates, in the second the tile alone is another."""

from collections.abc import Iterable
from functools import cache
from math import pi

import sigil
from sigil import Frame, Graphics, Image, fills, kit, motion, use_frame
from sigil.elements import Element, Tree, box, canvas, grid, image, row, text
from sigil.signals import Readable, computed, each, signal

from live_values.works import Works

INK, RED, ASH, HAIR, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "cell"))
PLATES, COLUMNS, ROWS, SIDE = 4, 8, 5, 34
GAP, WIDE = 14, 4 * 8 * 34 + 3 * 14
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


def shot(kind: int):
    """One tile of the atlas."""
    return fills.frame(atlas(), kind, columns=len(KINDS))


def tile(kind: object, side: float, quarters: int = 0) -> Element:
    """A tile laid down. What is on it is a part of the atlas, or a live one."""
    return image(shot(kind) if isinstance(kind, int) else kind, width=side, height=side, **({"rotate": quarters * pi / 2} if quarters else {}))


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


#: What a fitter puts in the place of what: a lamp or a signal goes on a straight piece or comes off it. Points and curves lead somewhere, and stay.
FITTED = [KINDS.index(name) for name in ("straight", "signal", "lamp")]


def exchange(step: int) -> tuple[int, int, int]:
    """What is done at a step: which plate, which cell of it, and what goes there instead."""
    plate = step % PLATES
    along = [cell for cell in range(COLUMNS * ROWS) if kind_at(plate, cell)[0] in FITTED and not kind_at(plate, cell)[1]]
    cell = along[step * 2654435761 % 2**32 % len(along)]
    others = [kind for kind in FITTED if kind != kind_at(plate, cell)[0]]
    return plate, cell, others[step // PLATES % len(others)]


class Panel:
    """The panel twice, each in a tree of its own, so that what an exchange takes can be counted there."""

    def __init__(self, works: Works):
        self.works = works
        self.ran = {"plate": 0, "tile": 0}      # how often a plate of either has been made
        self.done, self.since = 0, [-9.0] * PLATES
        self.faded = [signal(0.0) for _ in range(PLATES)]
        self.revisions = [signal(0) for _ in range(PLATES)]
        self.kinds = [[signal(kind_at(plate, cell)[0]) for cell in range(COLUMNS * ROWS)] for plate in range(PLATES)]

        # A row that each has made for an item is there again for the same item. The item is the plate with what was done to it.
        by_plate = Tree(WIDE, ROWS * SIDE)
        by_plate.render(row(each(computed(lambda: [(index, edit()) for index, edit in enumerate(works.plate)]), self.plate), gap=GAP))
        by_tile = Tree(WIDE, ROWS * SIDE)
        by_tile.render(row(*(self.followed(index) for index in range(PLATES)), gap=GAP))
        self.trees = {"plate": by_plate, "tile": by_tile}
        self.before = {name: tree.counts for name, tree in self.trees.items()}
        self.ran_before = dict(self.ran)
        self.last = {name: signal((0, 0, 0, 0)) for name in self.trees}
        use_frame(self.go)

    def plate(self, item: tuple[int, tuple[int, int] | None]) -> Element:
        """A plate made of its number and of what was done to it, all forty tiles."""
        self.ran["plate"] += 1
        index, edit = item
        kinds = [kind_at(index, cell) for cell in range(COLUMNS * ROWS)]
        if edit:
            kinds[edit[0]] = edit[1], 0
        return laid(tile(kind, SIDE, quarters) for kind, quarters in kinds)

    def followed(self, index: int) -> Element:
        """A plate made once, each tile of which shows a value of its own."""
        self.ran["tile"] += 1
        return laid(tile(computed(lambda kind=kind: shot(kind())), SIDE, kind_at(index, cell)[1]) for cell, kind in enumerate(self.kinds[index]))

    def go(self, frame: Frame) -> None:
        for name, tree in self.trees.items():
            done, self.before[name] = tree.counts - self.before[name], tree.counts
            if done.stated and self.done:
                self.last[name].set((self.ran[name] - self.ran_before[name], done.stated, done.recorded, done.kept))
        self.ran_before = dict(self.ran)
        step = motion.step_index(frame.time, period=PERIOD)
        if step > self.done:
            self.done = step
            index, cell, kind = exchange(step)
            self.works.circuit.begin("tile", f"Plate {index + 1}, one tile", "tile")
            before, edits = self.works.edits.peek()[index], list(self.works.edits.peek())
            edits[index] = cell, kind
            self.works.edits.set(tuple(edits))
            if before:
                self.kinds[index][before[0]].set(kind_at(index, before[0])[0])
            self.kinds[index][cell].set(kind)
            self.since[index] = frame.time
            self.revisions[index].set(self.revisions[index].peek() + 1)
        for index, since in enumerate(self.since):
            self.faded[index].set(round(0.45 * motion.decay(frame.time - since, FADE), 3) if frame.time - since < 6 else 0.0)

    def shown(self, name: str) -> Element:
        """One of the two, and over it in red what was made again of it, which fades by a signal of its own with nothing made again."""
        def wash(pen: Graphics):
            pen.scale(pen.width / WIDE)
            for index, edit in enumerate(self.works.edits()):
                if not edit:
                    continue
                left, (column, line) = index * (COLUMNS * SIDE + GAP), (edit[0] % COLUMNS, edit[0] // COLUMNS)
                pen.no_stroke()
                pen.fill(f"rgb(228 0 43 / {self.faded[index]():.3f})")
                if name == "plate":
                    pen.rect(left, 0, COLUMNS * SIDE, ROWS * SIDE)
                else:
                    pen.rect(left + column * SIDE, line * SIDE, SIDE, SIDE)
                pen.no_fill()
                pen.stroke(RED)
                pen.stroke_width(1.6)
                pen.rect(left + column * SIDE + 0.8, line * SIDE + 0.8, SIDE - 1.6, SIDE - 1.6)

        high = ROWS * SIDE * 1160 / WIDE
        return box(image(self.trees[name], width="100%", height=high), canvas(wash, position="absolute", inset=0), position="relative", height=high)

    def element(self) -> Element:
        names = row(*(row(text(f"Plate {index + 1}", font_weight=700, font_size=12), text(computed(lambda revision=revision: f"exchanged {revision()}\N{MULTIPLICATION SIGN}"),
                          font_family=kit.MONO, font_size=10, color=ASH), justify_content="space-between", align_items="baseline", flex_basis=0, flex_grow=1)
                      for index, revision in enumerate(self.revisions)), gap=GAP)
        return box(names,
                   kit.figure(self.shown("plate"), code="each(plates, plate)", caption="A row is kept while its item is the same. The plate that was fitted is another item, and all of it is made again."),
                   kit.figure(self.shown("tile"), code="image(computed(lambda: shot(kind())))", caption="Each tile follows a value of its own. The one fitted last goes back as the next is fitted, so two are another, and no plate is made again."), gap=14)

    def tiles(self) -> Element:
        return row(*(box(tile(kind, 68), text(name, font_size=10.5, color=ASH), gap=5) for kind, name in enumerate(KINDS)), gap=16)

    def table(self) -> Element:
        """What the last exchange took, of either tree."""
        def of(place: int) -> list[Readable[str]]:
            return [computed(lambda name=name: f"{self.last[name]()[place]}") for name in self.trees]

        return kit.table([("plates made again", *of(0)), ("things stated anew", *of(1)), ("painted anew", *of(2)), ("kept, each a plate or a tile", *of(3))],
                         heads=("for one exchange", "each", "computed"))


def laid(tiles: Iterable[Element]) -> Element:
    return grid(*tiles, grid_template_columns=f"repeat({COLUMNS}, {SIDE}px)")
