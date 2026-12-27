"""The track diagram: the junction as it hangs before the signalman, a tree of its own, so that its work can be counted."""

from math import radians

from sigil import Path, kit, use_frame
from sigil.elements import Tree, box, rule, text
from sigil.signals import computed, signal

from live_values.junction import ARMS, LEVERS
from live_values.works import Works

WIDE, HIGH = 760, 250
INK, RED, ASH, HAIR = kit.PALETTE.foreground, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule
PAPER = "#faf8f2"
DOWN, UP, DOWN_BRANCH, UP_BRANCH = 76, 116, 156, 196

#: Each piece of the line, as its corners.
PIECES = {
    "down": [(24, DOWN), (262, DOWN)], "junction": [(268, DOWN), (352, DOWN)],
    "main": [(358, DOWN), (736, DOWN)], "branch": [(356, DOWN + 6), (430, DOWN_BRANCH), (736, DOWN_BRANCH)],
    "up": [(736, UP), (424, UP)], "up on": [(418, UP), (24, UP)],
    "up branch": [(736, UP_BRANCH), (392, UP_BRANCH), (324, UP + 6)],
}
#: Where the foot of each post is, and which way its trains go.
POSTS = {1: (92, DOWN, 1), 2: (232, DOWN, 1), 3: (232, DOWN, 1), 4: (560, DOWN, 1), 9: (150, UP, -1), 10: (470, UP, -1), 11: (470, UP_BRANCH, -1), 12: (690, UP, -1)}
WEIGHTS = {"train": (RED, 7.0), "set": (INK, 5.0), "": (kit.PALETTE.sky, 2.5)}

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family=kit.SANS, font_size=10),
    rule(".piece", position="absolute", inset=0, stroke_linecap="butt"),
    rule(".at", position="absolute"),
    rule(".way", position="absolute", color=ASH, font_size=9.5),
]


def line(corners) -> Path:
    path = Path()
    for place, corner in enumerate(corners):
        (path.line_to if place else path.move_to)(*corner)
    return path


def arm_shape(kind: str, way: int):
    """An arm 30 long whose pivot is at the end by the post, with the notch of a distant."""
    def shape(width: float, height: float) -> Path:
        tip, root, notch = (0, width, 6) if way > 0 else (width, 0, -6)
        corners = [(root, 0), (tip, 0), *([(tip + notch, height / 2)] if kind == "distant" else []), (tip, height), (root, height)]
        return Path.polygon(corners)

    return shape


def post(works: Works, number: int):
    """A post with its arm. An arm of the down line stands to the left of its post and one of the up line is turned about, as on paper."""
    x, y, way = POSTS[number]
    lift = 34 if number == 2 else 18
    y -= 4 if way > 0 else -4
    if number == 3:
        x += 12
    up = way
    pivot = y - up * (lift + 8)
    angle = computed(lambda: way * up * radians(works.arm[number]()))
    left = x - 30 if way > 0 else x
    return [
        box(classes="at", left=x - 0.8, top=min(y, pivot - 3 * up), width=1.6, height=abs(y - pivot) + 3, background=INK),
        box(classes="at", left=left, top=pivot - 3.5, width=30, height=7, border_shape=arm_shape(LEVERS[number].works, way), background=RED if number == 3 else INK,
            transform_origin="100% 50%" if way > 0 else "0% 50%", rotate=angle),
        text(str(number), classes="at", left=x + 5 if way > 0 else x - 12 - 5 * (number > 9), top=pivot - 6, font_weight=700),
    ]


def piece(works: Works, name: str):
    look = works.track[name]
    return box(classes="piece", border_shape=lambda width, height: line(PIECES[name]),
               stroke=computed(lambda: WEIGHTS[look()][0]), stroke_width=computed(lambda: WEIGHTS[look()][1]))


def points(works: Works, number: int, x: float, y: float, turn: float):
    """The movable end of a pair of points: a short piece that lies along the line or across to the other."""
    return [
        box(classes="at", left=x, top=y - 2, width=20, height=4, background=INK, transform_origin="0% 50%", rotate=computed(lambda: turn * works.blades[number]())),
        text(str(number), classes="at", left=x - 12 if number == 7 else x + 2, top=y + 8 if number == 7 else y - 20, font_weight=700),
    ]


def diagram(works: Works) -> Tree:
    tree = Tree(WIDE, HIGH, stylesheet=STYLESHEET)

    tree.render([
        *(piece(works, name) for name in PIECES),
        *points(works, 7, 332, DOWN, 0.8), *points(works, 8, 344, UP, 2.3 - 3.14159 + 0.84),
        *(each for number in ARMS for each in post(works, number)),
        box(text("TARN JUNCTION", font_size=9.5, font_weight=700, letter_spacing=0.6), classes="at", left=218, top=176, width=106, height=22, border=(1.4, "solid", INK),
            align_items="center", justify_content="center"),
        text("Down \N{RIGHTWARDS ARROW}", classes="way", left=24, top=DOWN - 18),
        text("\N{LEFTWARDS ARROW} Up", classes="way", left=24, top=UP + 7),
        text("Main", classes="way", left=706, top=DOWN - 18), text("Branch", classes="way", left=560, top=DOWN_BRANCH - 18),
        text("\N{LEFTWARDS ARROW} Up Branch", classes="way", left=676, top=UP_BRANCH + 7),
    ])
    return tree


def counted(tree: Tree):
    """What the last picture in which anything of the tree was another took: how many things were stated, painted and kept."""
    last, before = signal((0, 0, 0)), [tree.counts]

    def tell(_) -> None:
        done, before[0] = tree.counts - before[0], tree.counts
        if done.stated:
            last.set((done.stated, done.recorded, done.kept))

    use_frame(tell)
    return last
