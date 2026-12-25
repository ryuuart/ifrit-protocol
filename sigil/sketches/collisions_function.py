"""Pieces of any shape that react as they touch, in a sketch that measures them and keeps no sizes of its own.

Seven pieces drift and turn in a field. Which of them touch is asked of the
pieces themselves, `one.intersects(other)`, by the outlines they are seen
with: what passes through the hole of the ring meets nothing. While two touch
they are red, and what they have in common is drawn over them in black. The
upright box round each is a hairline, and what two boxes have in common is
shaded, so the field shows what a test of boxes would have taken for a
meeting. What stands where the two dashed lines cross is asked of the field,
front first, and is ringed. The lines are the pointer's place while that is on
the frame, and go their own way until then.

The sketch says how fast a piece goes and nothing else of it: where it is,
how large and how it lies is read of the piece, after it was moved.

HOW IT IS WRITTEN
  drift() moves the pieces, asks which touch, and notes when that began and ended.
  look() reads each piece as it stands, once for every picture, and writes what it read into signals.
  All below look() only shows those signals: the field, what touches now, the pairs, the table and the score.

EDIT THESE FIRST
  pieces, in collisions(): each with its name, how fast it goes across, down and round, and its look.
  SECONDS: how much of the past the score shows.
  STYLESHEET: what each condition looks like. The page is a grid of twelve columns, and a class says how many a part has.
"""

from dataclasses import dataclass, field
from itertools import combinations, product
from math import ceil, cos, degrees, inf, sin

from sigil import Frame, Graphics, Path, paths, shapes, sketch, use_frame, use_time
from sigil.elements import Element, box, canvas, grid, row, rule, text
from sigil.signals import Signal, computed, signal

INK, RED, PAPER, FIELD, CELL, GREY = "#141410", "#e4002b", "#f4f2ed", "#dedad0", "#e6e2d9", "#66625a"
HAIR = "#c9c4b8"
SECONDS = 12
ROW, LANES = 38, (15, 4, 26)  # the height of a row of the score, and where in it the first, second and third lane are

RING = paths.subtract(shapes.circle(radius=100), shapes.circle(radius=68))
WEDGE = Path.polygon([(0, 0), (100, 100), (0, 100)])

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family="Helvetica Neue", font_size=13,
         line_height=1.35, font_variant_numeric="tabular-nums", padding=(32, 40)),
    rule(".page", grid_template_columns="repeat(12, 1fr)", column_gap=24, row_gap=20),
    rule(".quarters", grid_template_columns="repeat(4, 1fr)", column_gap=24),
    *(rule(f".span{columns}", grid_column=f"span {columns}") for columns in (2, 3, 4, 5, 7, 8)),
    rule(".title", font_size=72, font_weight=700, letter_spacing=-3, line_height=0.9),
    rule(".lead", font_size=14, line_height=1.4),
    rule(".large", font_size=30, font_weight=700, letter_spacing=-0.6, line_height=1.05),
    rule(".numeral", font_size=212, font_weight=700, letter_spacing=-10, line_height=0.74),
    rule(".heading", font_weight=700),
    rule(".code", font_family="Menlo", font_size=11, color=GREY),
    rule(".section", border_top=(3, "solid", INK), padding_top=8),
    rule(".apart", justify_content="space-between"),
    rule(".titles", gap=8, align_items="baseline", margin_bottom=12),
    rule(".line", height=25, align_items="center", border_top=(1, "solid", HAIR)),
    rule(".total", font_weight=700, border_top=(1, "solid", INK)),
    rule(".field", width=860, height=520, margin_top=28, background=FIELD, position="relative", overflow="hidden"),
    rule(".piece", position="absolute", background=INK),
    rule(".piece.touching", background=RED),
    rule(".piece.pointed", outline=(2, "solid", INK), outline_offset=5),
    rule(".cell", height=44, background=CELL, align_items="center", justify_content="center", font_weight=500),
    rule(".cell.crossed", border=(1.5, "solid", INK)),
    rule(".cell.touching", background=RED, border=(1.5, "solid", RED)),
    rule(".cell.self", background=INK, color=PAPER, font_weight=700),
    rule(".matrix", grid_template_columns="repeat(7, 1fr)", gap=2),
    rule(".key", height=76, padding_top=6, border_top=(1, "solid", HAIR)),
    rule(".swatch", width=16, height=16),
    rule(".entry", grid_template_columns="142px repeat(4, 44px) 58px 66px 62px 48px", height=ROW,
         align_items="center", border_top=(1, "solid", HAIR)),
    rule(".entry.pointed", background=CELL, margin=(0, -8), padding=(0, 8)),
    rule(".columns", height=41, align_items="flex-start", border_top="none"),
    rule(".name", align_items="center", font_weight=700),
    rule(".number", text_align="right", font_weight=500),
    rule(".bracket", grid_column="span 4", margin=(-1, 0, 0, 16), border_top=(1, "solid", INK), text_align="center"),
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
    corner: int = 0  # the corner of its box that its number is at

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


@sketch(size=(1440, 1092), capture_at=16.0)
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
    held = signal(False)  # whether that is the pointer's place
    edges = signal((0.0, 0.0, 0.0, 0.0))  # the field, on the page
    time = use_time()

    def free_lane(piece: Piece, now: float) -> int:
        """The first lane in the row of a piece that no meeting is in, nor was a moment ago."""
        taken = [meeting.lanes[meeting.pair.index(piece)] for meeting in meetings
                 if piece in meeting.pair and meeting.end > now - 0.4]
        return next((lane for lane in range(len(LANES)) if lane not in taken), 0)

    @use_frame(time_step=1 / 120)
    def drift(frame: Frame):
        for piece in pieces:
            piece.drift(room, frame.delta)
        now = [pair for pair in pairs if pair[0].face.intersects(pair[1].face)]
        for pair in now:
            if pair not in going:
                going[pair] = Meeting(pair, tuple(free_lane(piece, frame.time) for piece in pair), frame.time)
                meetings[:] = [*(old for old in meetings if old.end > frame.time - SECONDS), going[pair]]
                met.set({**met(), pair: met()[pair] + 1})
        for pair in [pair for pair in going if pair not in now]:
            going.pop(pair).end = frame.time

    @use_frame
    def look(frame: Frame):
        left, top, width, height = room.shape.bounds()
        x, y, inside, _ = frame.pointer
        if not inside:
            x = left + width * (0.5 + 0.41 * cos(0.5 * frame.time + 0.25))
            y = top + height * (0.5 + 0.37 * sin(0.7 * frame.time + 2.28))
        point.set((x, y))
        held.set(inside)
        found = room.elements_from_point(x, y)
        under.set([piece for thing in found for piece in pieces if piece.face is thing])
        edges.set((left, top, width, height))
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
        pen.fill("#14141026")
        for common in crossed().values():
            pen.path(common)

    def tag(pen: Graphics, words: object, x: float, y: float, width: float = 28):
        """White words on a black field with an edge of paper, so that it is parted from what is black under it."""
        with pen.state():
            pen.no_stroke()
            pen.fill(PAPER)
            pen.rect(x - width / 2 - 1, y - 9, width + 2, 18)
            pen.fill(INK)
            pen.rect(x - width / 2, y - 8, width, 16)
            pen.fill(PAPER)
            pen.text(words, x, y)

    def number_places() -> list[tuple[float, float]]:
        """Where the number of each piece stands: at the corner of its box that covers least, and it does not move for little."""
        x, y, width, height = edges()
        covered, places = paths.union(*(piece.shape() for piece in pieces)), []
        for piece in pieces:
            left, top, wide, high = piece.shape().bounds()
            corners = [(left, top - 16), (left + wide - 22, top - 16), (left, top + high), (left + wide - 22, top + high)]

            def cost(corner: int) -> float:
                across, down = corners[corner]
                outside = not (x <= across <= x + width - 22 and y <= down <= y + height - 16)
                others = sum(abs(across - a) < 24 and abs(down - b) < 18 for a, b in places)
                on = paths.intersect(covered, Path.rect(across, down, 22, 16)).area()
                return on + 400 * (outside + others) + 120 * (corner != piece.corner)

            piece.corner = min(range(4), key=cost)
            places.append(corners[piece.corner])
        return places

    def annotate(pen: Graphics):
        """Over the pieces: black what two have in common, the box and the number of each, a scale and the point."""
        x, y, width, height = edges()
        across, down = point()
        pen.no_stroke()
        pen.fill(INK)
        for part in shared().values():
            pen.path(part)
        pen.no_fill()
        pen.stroke("#14141073")
        for piece in pieces:
            pen.path(box_round(piece.shape()))
        pen.stroke(GREY)
        pen.stroke_dasharray((5, 4))
        pen.line(across, y, across, y + height)
        pen.line(x, down, x + width, down)
        pen.stroke_dasharray(None)
        pen.text_style("Helvetica Neue", 11, font_weight=700)
        pen.text_align("center", "middle")
        for piece, (left, top) in zip(pieces, number_places()):
            tag(pen, piece.number, left + 11, top + 8, 22)
        pen.stroke(INK)
        pen.fill(GREY)
        for unit in range(ceil(x / 20) * 20, int(x + width), 20):
            pen.line(unit, y - (4 if unit % 100 else 7), unit, y)
            if unit % 100 == 0 and abs(unit - across) > 30:
                pen.text(unit, unit, y - 15)
        for unit in range(ceil(y / 20) * 20, int(y + height), 20):
            pen.line(x + width, unit, x + width + (4 if unit % 100 else 7), unit)
            if unit % 100 == 0 and abs(unit - down) > 24:
                pen.text(unit, x + width + 22, unit)
        tag(pen, round(across), across, y - 15)
        tag(pen, round(down), x + width + 22, down)

    for piece in pieces:
        piece.face.classes = ["piece", {"touching": touching(piece), "pointed": in_front(piece)}]
    room = box(canvas(ground, position="absolute", inset=0), (piece.face for piece in pieces), classes="field")

    # Beside it: what touches now, and every pair.

    def titles(words: str, says: str, code: str) -> Element:
        return row(text(words, classes="heading"), text(says, flex_grow=1), text(code, classes="code"), classes="titles")

    def meets(place: int) -> Element:
        """A line for the pair that touches at this place of the list, empty while there are fewer."""
        def words() -> str:
            return "".join(f"{one.number} {one.name} and {other.number} {other.name}"
                           for one, other in [*shared()][place:place + 1])
        area = computed(lambda: "".join(f"{part.area():,.0f}" for part in [*shared().values()][place:place + 1]))
        return row(text(computed(words)), text(area), classes="line apart")

    def cell(down: int, across: int) -> Element:
        if down == across:
            return box(text(pieces[down].number), classes="cell self")
        pair = (pieces[min(down, across)], pieces[max(down, across)])
        if across > down:
            return box(text(computed(lambda: met()[pair] or "")), classes="cell")
        return box(classes=["cell", {"crossed": computed(lambda: pair in crossed()),
                                     "touching": computed(lambda: pair in shared())}])

    def key(words: str, count, **swatch) -> Element:
        return box(row(box(classes="swatch", **swatch), text(computed(count), classes="large"), classes="apart",
                       align_items="center"), text(words), classes="key")

    now = box(
        titles("Touching now", "", "one.intersects(other)"),
        grid(text(computed(lambda: len(shared())), classes=["numeral", "span2", {"met": computed(lambda: shared())}]),
             box(row(text("In common"), text("square units"), classes="apart", height=25),
                 map(meets, range(4)),
                 row(text("Together"), text(computed(lambda: f"{sum(part.area() for part in shared().values()):,.0f}")),
                     classes="line total apart"), classes="span2"),
             classes="quarters"),
        classes="section", height=228)
    matrix = box(
        titles(f"All {len(pairs)} pairs", "", "combinations(pieces, 2)"),
        grid(grid((cell(*place) for place in product(range(len(pieces)), repeat=2)), classes="matrix span3"),
             box(key("outlines meet", lambda: len(shared()), background=RED),
                 key("only boxes do", lambda: len(crossed().keys() - shared().keys()), border=(1.5, "solid", INK)),
                 key("apart", lambda: len(pairs) - len(crossed().keys() | shared().keys()), background=CELL),
                 box(text("Above the diagonal, how often the two have met."), classes="key")),
             classes="quarters"),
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
            classes=["entry", {"pointed": in_front(piece)}])

    def score(pen: Graphics):
        """A row for each piece, and in it its meetings of the last seconds, each with the number of the other."""
        start, left_edge = time() - SECONDS, 28
        unit, foot = (pen.width - left_edge) / SECONDS, ROW * len(pieces)

        def across(second: float) -> float:
            return left_edge + (max(second, start) - start) * unit

        pen.no_stroke()
        pen.fill(CELL)
        for piece in under()[:1]:
            pen.rect(0, pieces.index(piece) * ROW, pen.width, ROW)
        pen.text_style("Helvetica Neue", 11, font_weight=700)
        pen.text_align("center", "middle")
        for second in range(max(0, ceil(start / 2) * 2), int(time()) + 1, 2):
            pen.stroke(HAIR)
            pen.line(across(second), 0, across(second), foot + 4)
            pen.fill(GREY)
            pen.text(second, across(second), foot + 12)
        pen.text_align("left", "middle")
        for index, piece in enumerate(pieces):
            pen.stroke("#a39e92")
            pen.line(0, index * ROW + 0.5, pen.width, index * ROW + 0.5)
            pen.fill(RED if touching(piece)() else INK)
            pen.text(piece.number, 0, (index + 0.5) * ROW, font_size=13)
        pen.no_stroke()
        for meeting in meetings:
            left, right = across(meeting.start), across(min(meeting.end, time()))
            for piece, other, lane in zip(meeting.pair, meeting.pair[::-1], meeting.lanes):
                top = pieces.index(piece) * ROW + LANES[lane]
                if meeting.end > start:
                    pen.fill(RED if meeting.end == inf else INK)
                    pen.rect(left, top, max(right - left, 1), 9)
                    # A bar too short for the number has it beside it, on the side where there is room.
                    inside = right - left > 18
                    pen.fill(PAPER if inside else INK)
                    beside = right + 3 if right + 16 < pen.width else left - 15
                    pen.text(other.number, left + 3 if inside else beside, top + 4.5, font_size=10)

    table = box(
        grid(text("Pieces", classes="heading"),
             (text(word, classes="heading", text_align="right") for word in ("x", "y", "wide", "high", "turn", "area", "of box", "met")),
             text("piece.shape", classes="code"), text(".bounds()", classes="code bracket"),
             text(".rotate", classes="code number"), text(".area()", classes="code number"), classes="entry columns"),
        map(entry, pieces), classes="section span5")
    lately = box(
        titles(f"Meetings of the last {SECONDS} seconds", "", "Meeting(pair, lanes, start, end)"),
        canvas(score, height=ROW * len(pieces) + 20), classes="section span7")

    # The page.

    def reading(value, name, says, code: str) -> Element:
        return box(text(computed(value), classes="large"), text(name, classes="heading"), text(says),
                   text(code, classes="code"), classes="span2")

    return grid(
        text("Collisions", classes="title span4"),
        reading(lambda: f"{time():.2f} s", "The clock", "seconds of the sketch", "use_time()"),
        reading(lambda: "{:.0f}, {:.0f}".format(*point()),
                computed(lambda: "The pointer" if held() else "The point, until a pointer comes"),
                computed(lambda: "over " + (", then ".join(piece.name for piece in under()) or "nothing")),
                "elements_from_point(x, y)"),
        text("Seven pieces drift and turn. The sketch keeps how fast each one goes and nothing else: where a piece "
             "is, how it lies and what it touches is asked of it after it was moved.", classes="lead span4"),
        box(titles("The field", "Black is what two shapes share, grey what two boxes do.",
                   "paths.intersect(one, other)"), room, classes="section span8"),
        box(now, matrix, classes="span4"),
        table, lately,
        canvas(annotate, position="absolute", inset=0),
        classes="page", stylesheet=STYLESHEET,
    )
