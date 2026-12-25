"""Pieces of any shape that react as they touch, in a sketch that measures them and keeps no sizes of its own.

Seven pieces drift and turn in a field. Which of them touch is asked of the
pieces themselves, `one.intersects(other)`, by the outlines they are seen
with: what passes through the hole of the ring meets nothing. While two touch
they are red, and what they have in common is drawn over them in black. The
upright box round each is a hairline, and what two boxes have in common is
shaded, so the field shows what a test of boxes would have taken for a
meeting. What stands under the two long lines is asked of the field, front
first, and is ringed. The lines are the pointer's place while that is on the
frame, and go their own way until then.

The sketch says how fast a piece goes and nothing else of it: where it is,
how large and how it lies is read of the piece, after it was moved.

HOW IT IS WRITTEN
  drift() moves the pieces, asks which touch, and notes when that began and ended.
  look() reads each piece as it stands, once for every picture, and writes what it read into signals.
  All below look() only shows those signals: the field, what touches now, the pairs, the table and the score.

EDIT THESE FIRST
  pieces, in collisions(): each with its name, how fast it goes across, down and round, and its look.
  SECONDS: how much of the past the score shows.
  STYLESHEET: what each condition looks like.
"""

from dataclasses import dataclass, field
from itertools import combinations, product
from math import ceil, cos, degrees, inf, sin

from sigil import Frame, Graphics, Path, paths, shapes, sketch, use_frame, use_time
from sigil.elements import Element, box, canvas, grid, row, rule, span, text
from sigil.signals import Signal, computed, each, signal

INK, RED, PAPER, FIELD, CELL, GREY = "#14130f", "#e4002b", "#f4f2ec", "#dedad0", "#e6e2d9", "#67635a"
HAIR = "#c9c4b8"
SECONDS = 12
ROW, LANE = 36, 11.5

RING = paths.subtract(shapes.circle(radius=100), shapes.circle(radius=68))
WEDGE = Path.polygon([(0, 0), (100, 100), (0, 100)])

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family="Helvetica Neue", font_size=13, line_height=1.35,
         font_variant_numeric="tabular-nums", padding=(30, 36)),
    rule(".title", font_size=62, font_weight=700, letter_spacing=-2.6, line_height=0.9),
    rule(".large", font_size=30, font_weight=500, letter_spacing=-0.6, line_height=1.05),
    rule(".numeral", font_size=212, font_weight=700, letter_spacing=-10, line_height=0.78),
    rule(".heading", font_weight=700),
    rule(".code", font_family="Menlo", font_size=11, color=GREY),
    rule(".section", border_top=(2, "solid", INK), padding_top=8),
    rule(".aside", width=408),
    rule(".apart", justify_content="space-between"),
    rule(".titles", justify_content="space-between", align_items="baseline"),
    rule(".line", padding=(3, 0), border_top=(1, "solid", HAIR)),
    rule(".field", width=912, height=520, background=FIELD, position="relative", overflow="hidden"),
    rule(".piece", position="absolute", background=INK),
    rule(".piece.touching", background=RED),
    rule(".pointed", outline=(1.5, "solid", INK), outline_offset=5),
    rule(".cell", width=30, height=30, background=CELL, align_items="center", justify_content="center", font_size=12),
    rule(".cell.crossed", border=(1.5, "solid", INK)),
    rule(".cell.touching", background=RED, border=(1.5, "solid", RED)),
    rule(".cell.self", background=INK, color=PAPER, font_weight=700),
    rule(".matrix", grid_template_columns="repeat(7, 30px)", gap=2),
    rule(".swatch", width=14, height=14),
    rule(".entry", grid_template_columns="144px repeat(4, 44px) 52px 64px 56px 40px", width=532, height=ROW,
         align_items="center", border_top=(1, "solid", HAIR)),
    rule(".columns", height=40, align_items="flex-start", border_top="none"),
    rule(".name", align_items="center", font_weight=700),
    rule(".number", text_align="right"),
    rule(".head", align_items="flex-end"),
    rule(".met", color=RED),
]


@dataclass(eq=False)
class Piece:
    """A piece that drifts: how fast it goes across and down, in units a second, and round, in radians."""

    number: str
    name: str
    across: float
    down: float
    turning: float
    face: Element
    shape: Signal[Path] = field(default_factory=lambda: signal(Path()))
    turn: Signal[float] = field(default_factory=lambda: signal(0.0))

    def drift(self, room: Element, seconds: float):
        """Moves it on, and turns it back from the sides of the room it was seen to pass."""
        self.face.translate_x += self.across * seconds
        self.face.translate_y += self.down * seconds
        self.face.rotate += self.turning * seconds
        left, top, width, height = self.face.shape.bounds()
        x, y, wide, high = room.shape.bounds()
        self.across = abs(self.across) if left < x else -abs(self.across) if left + width > x + wide else self.across
        self.down = abs(self.down) if top < y else -abs(self.down) if top + height > y + high else self.down


@dataclass
class Meeting:
    """Two pieces that touched, from when until when, and the lane it has in the row of each."""

    pair: tuple[Piece, Piece]
    lanes: tuple[int, int]
    start: float
    end: float = inf


def box_round(shape: Path) -> Path:
    """The upright box round a shape."""
    return Path.rect(*shape.bounds())


@sketch(size=(1440, 1020), capture_at=16.0)
def collisions():
    pieces = [
        Piece("01", "Ring", -37, 18, 0, box(left=70, top=60, width=216, height=216, border_shape=RING)),
        Piece("02", "Bar", 43, 26, 0.16, box(left=470, top=90, width=270, height=26, rotate=-0.55)),
        Piece("03", "Square", -41, -47, -0.3, box(left=400, top=380, width=104, height=104, rotate=0.3)),
        Piece("04", "Pill", -51, -19, 0, box(left=690, top=420, width=148, height=52, border_radius=26)),
        Piece("05", "Wedge", -28, -30, 0.22, box(left=650, top=200, width=128, height=128, border_shape=WEDGE)),
        Piece("06", "Disc", -17, -18, 0, box(left=134, top=136, width=64, height=64, border_radius=32)),
        Piece("07", "Leaf", 57, 17, 0.4, box(left=60, top=390, width=96, height=96, border_radius=(0, 96, 0, 96))),
    ]
    pairs = list(combinations(pieces, 2))
    going, meetings = {}, []  # the meeting of each pair that touches, and all that the score shows
    met = signal(dict.fromkeys(pairs, 0))  # how often each pair has met
    shared, crossed = signal({}), signal({})  # what the shapes, and what the boxes, of each pair have in common
    point, under = signal((0.0, 0.0)), signal([])  # where the two lines cross, and the pieces there, front first
    edges = signal((0.0, 0.0, 0.0, 0.0))  # the field, on the page
    time = use_time()

    def free_lane(piece: Piece) -> int:
        """The first lane of the score that no meeting of this piece is in."""
        taken = [meeting.lanes[meeting.pair.index(piece)] for meeting in going.values() if piece in meeting.pair]
        return next(lane for lane in range(len(pieces)) if lane not in taken)

    @use_frame(time_step=1 / 120)
    def drift(frame: Frame):
        for piece in pieces:
            piece.drift(room, frame.delta)
        now = [pair for pair in pairs if pair[0].face.intersects(pair[1].face)]
        for pair in now:
            if pair not in going:
                going[pair] = Meeting(pair, (free_lane(pair[0]), free_lane(pair[1])), frame.time)
                meetings[:] = [*(old for old in meetings if old.end > frame.time - SECONDS), going[pair]]
                met.set({**met(), pair: met()[pair] + 1})
        for pair in [pair for pair in going if pair not in now]:
            going.pop(pair).end = frame.time

    @use_frame
    def look(frame: Frame):
        x, y, inside, _ = frame.pointer
        if not inside:
            x, y = 492 + 380 * cos(0.5 * frame.time + 0.25), 380 + 190 * sin(0.7 * frame.time + 2.28)
        point.set((x, y))
        found = room.elements_from_point(x, y)
        under.set([piece for thing in found for piece in pieces if piece.face is thing])
        edges.set(room.shape.bounds())
        for piece in pieces:
            piece.shape.set(piece.face.shape)
            piece.turn.set(piece.face.rotate)
        boxes = {(one, other): paths.intersect(box_round(one.shape()), box_round(other.shape()))
                 for one, other in pairs}
        crossed.set({pair: common for pair, common in boxes.items() if common.area() > 0})
        shared.set({(one, other): paths.intersect(one.shape(), other.shape()) for one, other in going})

    # The field.

    def touching(piece: Piece):
        return computed(lambda: any(piece in pair for pair in shared()))

    def in_front(piece: Piece):
        return computed(lambda: piece in under()[:1])

    def ground(pen: Graphics):
        """Under the pieces: a line at every hundred units of the page, and shaded what two boxes have in common."""
        x, y, width, height = edges()
        pen.translate(-x, -y)
        pen.stroke("#cdc8bc")
        for unit in range(ceil(x / 100) * 100, int(x + width), 100):
            pen.line(unit, y, unit, y + height)
        for unit in range(ceil(y / 100) * 100, int(y + height), 100):
            pen.line(x, unit, x + width, unit)
        pen.no_stroke()
        pen.fill("#14130f26")
        for common in crossed().values():
            pen.path(common)

    def tag(pen: Graphics, words: object, x: float, y: float, color: str, ground: str, width: float = 28):
        with pen.state():
            pen.no_stroke()
            pen.fill(ground)
            pen.rect(x - width / 2, y - 8, width, 16)
            pen.fill(color)
            pen.text(words, x, y)

    def annotate(pen: Graphics):
        """Over the pieces: black what two have in common, the box and the number of each, a scale and the point."""
        x, y, width, height = edges()
        pen.no_stroke()
        for part in shared().values():
            pen.path(part)
        pen.text_style("Helvetica Neue", 11, font_weight=700)
        pen.text_align("center", "middle")
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(0.75)
        for piece in pieces:
            left, top, _, high = piece.shape().bounds()
            pen.path(box_round(piece.shape()))
            tag(pen, piece.number, left + 11, top - 8 if top > y + 16 else top + high + 8, PAPER, INK, 22)
        pen.stroke_width(1)
        for unit in range(ceil(x / 20) * 20, int(x + width), 20):
            pen.line(unit, y - (4 if unit % 100 else 7), unit, y)
            if unit % 100 == 0:
                tag(pen, unit, unit, y - 15, GREY, PAPER)
        for unit in range(ceil(y / 20) * 20, int(y + height), 20):
            pen.line(x + width, unit, x + width + (4 if unit % 100 else 7), unit)
            if unit % 100 == 0:
                tag(pen, unit, x + width + 21, unit, GREY, PAPER)
        across, down = point()
        pen.line(across, y - 8, across, y + height)
        pen.line(x, down, x + width + 8, down)
        tag(pen, round(across), across, y - 15, PAPER, INK)
        tag(pen, round(down), x + width + 21, down, PAPER, INK)

    for piece in pieces:
        piece.face.classes = ["piece", {"touching": touching(piece), "pointed": in_front(piece)}]
    room = box(canvas(ground, position="absolute", inset=0), (piece.face for piece in pieces), classes="field")

    # Beside it: what touches now, and every pair.

    def titles(words: str, code: str) -> Element:
        return row(text(words, classes="heading"), text(code, classes="code"), classes="titles")

    def meets(pair: tuple[Piece, Piece]) -> Element:
        one, other = pair
        return row(text(f"{one.number} {one.name} and {other.number} {other.name}"),
                   text(computed(lambda: f"{shared()[pair].area():,.0f}")), classes="line apart")

    def cell(down: int, across: int) -> Element:
        if down == across:
            return box(text(pieces[down].number), classes="cell self")
        pair = (pieces[min(down, across)], pieces[max(down, across)])
        if across > down:
            return box(text(computed(lambda: met()[pair] or "")), classes="cell")
        return box(classes=["cell", {"crossed": computed(lambda: pair in crossed()),
                                     "touching": computed(lambda: pair in shared())}])

    def key(words: str, count, **swatch) -> Element:
        return row(box(classes="swatch", **swatch), text(words, flex_grow=1), text(computed(count)),
                   classes="line", gap=8, align_items="center")

    now = box(
        titles("Touching now", "one.intersects(other)"),
        row(text(computed(lambda: len(shared())), classes=["numeral", {"met": computed(lambda: shared())}]),
            box(text("In common, square units", padding_bottom=6),
                each(computed(lambda: list(shared())), meets), width=230),
            classes="apart", margin_top=12),
        classes="section", height=240)
    matrix = box(
        titles(f"All {len(pairs)} pairs", "combinations(pieces, 2)"),
        row(grid((cell(*place) for place in product(range(len(pieces)), repeat=2)), classes="matrix"),
            box(key("outlines overlap", lambda: len(shared()), background=RED),
                key("only boxes do", lambda: len(crossed().keys() - shared().keys()), border=(1.5, "solid", INK)),
                key("apart", lambda: len(pairs) - len(crossed().keys() | shared().keys()), background=CELL),
                text("Above the diagonal: how often the two have met. In the field black is what two shapes "
                     "share, grey what two boxes do.", padding_top=8), width=166),
            classes="apart", margin_top=8),
        classes="section")

    # Under it: a row for each piece, and its meetings.

    def outline(piece: Piece) -> Element:
        def drawn(pen: Graphics):
            left, top, wide, high = piece.shape().bounds()
            pen.no_stroke()
            pen.translate(pen.width / 2, pen.height / 2)
            pen.scale(26 / max(wide, high, 1))
            pen.translate(-left - wide / 2, -top - high / 2)
            pen.path(piece.shape())
        return canvas(drawn, width=28, height=28)

    def head(word: str, code: str = "", **look) -> Element:
        return box(text(word, classes="heading"), text(code, classes="code"), classes="head", **look)

    def entry(piece: Piece) -> Element:
        def number(value) -> Element:
            return text(computed(value), classes="number")

        return grid(
            row(text(piece.number, width=28), outline(piece), text(piece.name, padding_left=16),
                classes=["name", {"met": touching(piece)}]),
            (number(lambda index=index: f"{piece.shape().bounds()[index]:.0f}") for index in range(4)),
            number(lambda: f"{degrees(piece.turn()) % 360:.0f}°"),
            number(lambda: f"{piece.shape().area():,.0f}"),
            number(lambda: f"{piece.shape().area() / (box_round(piece.shape()).area() or 1):.0%}"),
            number(lambda: sum(count for pair, count in met().items() if piece in pair)),
            classes="entry")

    def score(pen: Graphics):
        """A row for each piece, and in it its meetings of the last seconds, each with the number of the other."""
        start, unit = time() - SECONDS, pen.width / SECONDS
        pen.stroke(HAIR)
        for index in range(len(pieces)):
            pen.line(0, index * ROW + 0.5, pen.width, index * ROW + 0.5)
        pen.text_style("Helvetica Neue", 11, font_weight=700)
        pen.text_align("center", "middle")
        for second in range(max(0, ceil(start)), int(time()) + 1):
            pen.line((second - start) * unit, 0, (second - start) * unit, ROW * len(pieces) + 4)
            tag(pen, second, (second - start) * unit, ROW * len(pieces) + 12, GREY, PAPER)
        pen.no_stroke()
        pen.text_style("Helvetica Neue", 10, font_weight=700)
        pen.text_align("left", "middle")
        for meeting in meetings:
            left, right = max(0, meeting.start - start) * unit, (min(meeting.end, time()) - start) * unit
            for piece, other, lane in zip(meeting.pair, meeting.pair[::-1], meeting.lanes):
                top = pieces.index(piece) * ROW + 2 + lane * LANE
                if right > 0:
                    pen.fill(RED if meeting.end == inf else INK)
                    pen.rect(left, top, max(right - left, 1), LANE - 1)
                if right - left > 18:
                    pen.fill(PAPER)
                    pen.text(other.number, left + 3, top + (LANE - 1) / 2)

    table = box(
        grid(head("Pieces", "piece.shape", align_items="flex-start"), head("x"), head("y"), head("wide", ".bounds()"),
             head("high"), head("turn", ".rotate"), head("area", ".area()"), head("of box"), head("met"),
             classes="entry columns"),
        map(entry, pieces))
    lately = box(
        box(text(f"Meetings of the last {SECONDS} seconds", classes="heading"),
            text("In the row of a piece, the number of what it met. Red goes on now."), height=41),
        canvas(score, height=ROW * len(pieces) + 20), flex_grow=1)

    return box(
        row(text("Collisions", classes="title", width=568),
            text("Seven pieces drift and turn. The sketch keeps how fast each one goes and nothing else: where a piece "
                 "is, how it lies and what it touches is asked of it after it was moved.", width=392, padding_right=48),
            row(box(text(computed(lambda: f"{time():.2f} s"), classes="large"), text("on the clock"), width=170),
                box(text(computed(lambda: "{:.0f}, {:.0f}".format(*point())), classes="large"),
                    text("over ", computed(lambda: ", then ".join(piece.name for piece in under()) or "nothing"))),
                classes="aside"),
            height=96),
        row(room, box(now, matrix, classes="aside"), classes="apart"),
        row(table, lately, classes="section", margin_top=20, gap=36),
        canvas(annotate, position="absolute", inset=0),
        stylesheet=STYLESHEET,
    )
