"""Six chairs brought in to the places that layout gave them, moved after layout and moved by it."""

from collections.abc import Callable

from sigil import Frame, Graphics, kit, motion, use_frame
from sigil.elements import Element, Tree, canvas, image, row
from sigil.signals import computed, signal

from arrangements.pen import INK, MID, PAPER, SKY, WARM, chairs, words

NAMES = ("F12", "F13", "F14", "F15", "F16", "F17")
SPOKEN = "F14"
RISE = 54                                       # how far below its place a chair begins
ROUND, EACH, APART = 4.0, 0.9, 0.22             # seconds: a round, one chair's way, and from one chair to the next
WIDE, HIGH, SIZE = 440, 274, 54
TOP, GAP = 24, 64                              # above the first row, and from it to the row behind: a chair that begins below its place is clear of that


def arrived(time: float, index: int) -> float:
    return motion.tween(time % ROUND, 0.0, 1.0, EACH, 0.1 + APART * index, "ease-out")


def chair(name: str, color: str) -> Callable[[Graphics], None]:
    def draw(pen: Graphics) -> None:
        chairs(pen, [(SIZE / 2, SIZE / 2 - 2, -1.5708)], 46, color)
        words(pen, name, SIZE / 2, SIZE / 2 - 5, 13, PAPER, 700, "center", "middle")

    return draw


def rows(**moved: Callable[[int], object]) -> tuple[Tree, Element]:
    """Two rows in a tree of their own, described once, and the chair that is spoken of. ``moved`` gives the chairs of the first a declaration each."""
    tree = Tree(WIDE, HIGH, padding=(TOP, 28), gap=GAP)
    first = {name: canvas(chair(name, WARM if name == SPOKEN else INK), key=name, width=SIZE, height=SIZE, **{word: value(index) for word, value in moved.items()})
             for index, name in enumerate(NAMES)}
    tree.render([
        row(first.values(), key="row F", justify_content="space-between", align_items="flex-start"),
        row((canvas(chair(f"G{number}", MID), width=SIZE, height=SIZE) for number in range(11, 17)), justify_content="space-between"),
    ])
    return tree, first[SPOKEN]


def section(time: Callable[[], float]) -> Element:
    (after, spoken), (by_layout, pushed) = rows(), rows(margin_top=lambda index: computed(lambda: RISE * (1 - arrived(time(), index))))
    told = signal(((0, 0.0, 0.0), (0, 0.0, 0.0)))

    @use_frame
    def move(frame: Frame) -> None:
        for index, name in enumerate(NAMES):
            after.find(name).offset = (0, RISE * (1 - arrived(time(), index)))
        # A place counts from the corner of what holds the thing, and bounds from that of the whole, so the place of the row is added to the first.
        told.set(tuple((tree.counts.arranged, tree.find("row F").place.y + tree.find(SPOKEN).place.y, thing.bounds.y) for tree, thing in ((after, spoken), (by_layout, pushed))))

    def places(pen: Graphics) -> None:
        """Where layout has each chair of the first row when nothing is moved."""
        pen.no_fill()
        pen.stroke(SKY)
        pen.stroke_width(1)
        pen.stroke_dasharray([3, 3])
        for index in range(len(NAMES)):
            pen.rect(28 + index * (WIDE - 56 - SIZE) / (len(NAMES) - 1), TOP, SIZE, SIZE)

    def well(tree: Tree) -> Element:
        return kit.well(canvas(places, position="absolute", inset=0), image(tree, position="absolute", left=0, top=0), position="relative", height=HIGH)

    def reading(which: int, what: int) -> object:
        return computed(lambda: f"{told()[which][what]:,.0f}")

    table = kit.table([
        ("times it was laid out", reading(0, 0), reading(1, 0)),
        (f"{SPOKEN} as layout has it", reading(0, 1), reading(1, 1)),
        (f"{SPOKEN} as it is drawn", reading(0, 2), reading(1, 2)),
    ], heads=("so far", "offset", "margin"), marked=0)
    return kit.columns(
        kit.figure(well(after), label="Moved once they are laid out", code="tree.find(name).offset = (0, 54 * (1 - amount))", caption="The row behind stays where it is. Layout is not asked again."),
        kit.figure(well(by_layout), label="Moved by layout", code="margin_top=computed(lambda: 54 * (1 - amount()))",
                   caption="Each picture in which one moves is laid out anew, and the last to come holds the row behind off its place."),
        kit.figure(table, caption="Both are counted down from the top of the field. An offset is no part of a place, so layout still has the chair where it belongs. Its bounds say where it is seen, whichever way it was moved.", gap=14), spans=(4, 4, 4))
