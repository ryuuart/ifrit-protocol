"""Every move in every order: the crossing, and over it the cell that the pointer is on, played large."""

from sigil import Graphics, kit
from sigil.elements import box, canvas, text
from sigil.motion import stagger, tween
from sigil.signals import Readable, computed, signal

from moving_type.drawing import ASH, INK, RATE, RED, RULE, bar, looped, said, stroked
from moving_type.vocabulary import BROKEN, LASTS, MOVES, ORDERS, SPREAD, WORDS, Turn, move_words, order_words, pieces, posed

WIDE, HEAD, NAMES, DOWN = 1360, 92, 152, 86
ACROSS = (WIDE - NAMES) / len(ORDERS)
ROUND, SHOWN = 60, 15                           # frames until a cell begins again, and the one the still has
LARGE = 3.3

WRITTEN = {
    "Rise": "Move((0, 20))", "Slide": 'Move((-26, 0))\n"cubic-out"', "Pop": 'Move(scale=0.2)\n"back-out"',
    "Spin": 'Move((0, 10), \n  rotate="-90deg")', "Scatter": "jitter(index, 0, …)", "Squash": "Move(scale=\n  squashed(share))",
    "Type on": "opacity=\n  share >= 0.5", "Tint": "tint=mix(…, share)", "Flash": 'fill=blend(…, \n  "screen")', "Decode": "random_item(…)",
    "Draw on": "stroke_dasharray", "Thicken": "font_variation_settings",
}
SAID = {"First": 'origin="first"', "Last": 'origin="last"', "Centre": 'origin="center"', "Edges": 'origin="edges"', "By word": "index=piece.word",
        "By line": "index=line", "Eased": "each=[…]", "By cues": "each=cues"}


def heads(pen: Graphics, time: float):
    """The words of each order, and its schedule: a row for each of the sixteen letters, from its setting out to its landing."""
    letters = pieces(BROKEN, "Rise")
    unit = (ACROSS - 24) / (SPREAD + LASTS)
    for column, (name, order) in enumerate(ORDERS.items()):
        x = NAMES + ACROSS * column
        said(pen, name, x, 11, 12.5, INK, 500)
        said(pen, SAID[name], x, 25, 10, ASH, face=kit.MONO)
        for piece in letters:
            turn = Turn(piece, time, order(piece))
            bar(pen, x + unit * stagger(**turn.order), 34 + 3 * piece.index, unit * LASTS, 2.1, turn.share)


def cells(pen: Graphics, time: float, chosen: tuple[int, int]):
    for row, (name, move) in enumerate(MOVES.items()):
        y = HEAD + DOWN * row
        stroked(pen, INK if row in (0, 6) else RULE, 1)
        pen.line(0, y, WIDE, y)
        said(pen, name, 0, y + 24, 12.5, INK, 500)
        for line, words in enumerate(WRITTEN[name].split("\n")):
            said(pen, words, 0, y + 39 + 12.5 * line, 10, ASH, face=kit.MONO)
        letters = pieces(BROKEN, name)
        for column, order in enumerate(ORDERS.values()):
            for piece in letters:
                turn = Turn(piece, time, order(piece))
                posed(pen, turn, move(turn), NAMES + ACROSS * column, y + 17)
    row, column = chosen
    stroked(pen, RED, 1.2)
    pen.rect(NAMES + ACROSS * column - 9, HEAD + DOWN * row + 5, ACROSS - 8, DOWN - 10)


def section(film: Readable[int]):
    frame = looped(film, ROUND, SHOWN)
    time = computed(lambda: (frame() + 1) / RATE)
    left = computed(lambda: tween(frame(), 1, 0, 6, ROUND - 6))
    pointed = signal(None)

    def turned() -> tuple[int, int]:
        """The cell that is played: the one under the pointer, or each in turn."""
        if pointed() is not None:
            return pointed()
        place = (film() // ROUND * 13 + 7) % (len(MOVES) * len(ORDERS))
        return place // len(ORDERS), place % len(ORDERS)
    chosen = computed(turned)

    def table(pen: Graphics):
        heads(pen, time())
        cells(pen, time(), chosen())

    def large(pen: Graphics):
        row, column = chosen()
        name, order = tuple(MOVES)[row], tuple(ORDERS.values())[column]
        with pen.state():
            pen.translate(28, 28)
            pen.scale(LARGE)
            for piece in pieces(WORDS, name):
                turn = Turn(piece, time(), order(piece))
                posed(pen, turn, MOVES[name](turn), line=0.6)
                room = piece.bounds
                bar(pen, room.x + 0.4, 35, room.width - 0.8, 1.6, turn.share)

    def point(event):
        x, y = shown.to_local(event.x, event.y)
        row, column = int((y - HEAD) // DOWN), int((x - NAMES) // ACROSS)
        pointed.set((row, column) if 0 <= row < len(MOVES) and 0 <= column < len(ORDERS) else None)
    shown = canvas(table, width=WIDE, height=HEAD + DOWN * len(MOVES), opacity=left, on_pointer_move=point, on_pointer_leave=lambda: pointed.set(None))
    names = computed(lambda: (tuple(MOVES)[chosen()[0]], tuple(ORDERS)[chosen()[1]]))
    return kit.section(
        "Every move, in every order",
        kit.well(box(canvas(large, position="absolute", inset=0, opacity=left),
                     box(text(computed(lambda: names()[0]), classes="heading"),
                         text(computed(lambda: move_words(names()[0])), classes="code"),
                         text(computed(lambda: names()[1]), classes="heading", margin_top=12),
                         text(computed(lambda: order_words(names()[1])), classes="code"),
                         position="absolute", left=900, top=24, width=440, gap=5),
                     position="relative", width=WIDE, height=160), height=160, padding=0),
        shown,
        index=2, note=f"Down, how far from rest; across, whose turn. Each has {SPREAD} s from the first letter setting out to the last. The pointer plays one large.",
        code="enter(index, time, move, …)")
