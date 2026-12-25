"""Pieces of any shape that turn red as they touch: `one.intersects(other)`, asked of the pieces themselves.

The sketch keeps how fast a piece goes and nothing else of it. Where it is, how
large and how it lies is read of the piece, by the outline it is seen with, so
what passes through the hole of the ring meets nothing. A piece that is pressed
is held: it goes where the pointer goes until the button is let go, and drifts on.

EDIT THESE FIRST: the pieces, in collisions(), each with how fast it goes across, down and round, and its look.
"""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations, product
from math import cos, degrees, inf, sin

from sigil import Frame, Graphics, Path, brush, paths, shapes, sketch, use_frame, use_time
from sigil.elements import Element, box, canvas, grid, row, rule, text
from sigil.events import PointerEvent
from sigil.signals import Readable, Signal, computed, signal

INK, RED = "#141410", "#e4002b"
LOOKS = [
    rule(".room", position="absolute", inset=0, overflow="hidden"),
    rule(".piece", position="absolute", background=INK),
    rule(".piece.touching", background=RED),
]
RING = paths.subtract(shapes.circle(radius=100), shapes.circle(radius=68))
WEDGE = Path.polygon([(0, 0), (100, 100), (0, 100)])


@dataclass(eq=False)
class Piece:
    """A piece that drifts: how fast it goes across and down, in units a second, and round, in radians."""

    number: str
    name: str
    across: float
    down: float
    turning: float
    face: Element
    held: bool = False

    def drift(self, room: Element, seconds: float):
        """Moves it on, and turns it back from the sides of the room it was seen to pass."""
        if self.held:
            return
        self.face.translate_x += self.across * seconds
        self.face.translate_y += self.down * seconds
        self.face.rotate += self.turning * seconds
        left, top, width, height = self.face.shape.bounds()
        x, y, wide, high = room.shape.bounds()
        self.across = abs(self.across) if left < x else -abs(self.across) if left + width > x + wide else self.across
        self.down = abs(self.down) if top < y else -abs(self.down) if top + height > y + high else self.down

    def take(self, event: PointerEvent):
        """Holds it: the pointer is kept, so that it is heard of wherever it goes, and the piece behind is not taken too."""
        self.held = True
        event.set_pointer_capture()
        event.stop_propagation()

    def carry(self, event: PointerEvent):
        if self.held:
            self.face.translate_x += event.movement_x
            self.face.translate_y += event.movement_y

    def let_go(self):
        self.held = False


@sketch(size=(1440, 1186), capture_at=16.0)
def collisions():
    pieces = [
        Piece("01", "Ring", -37, 18, 0, box(left=490, top=230, width=216, height=216, border_shape=RING)),
        Piece("02", "Bar", 43, 26, 0.16, box(left=60, top=190, width=270, height=26, rotate=-0.55)),
        Piece("03", "Square", -41, -47, -0.3, box(left=410, top=110, width=104, height=104, rotate=0.3)),
        Piece("04", "Pill", -51, -19, 0, box(left=250, top=0, width=148, height=52, border_radius=26)),
        Piece("05", "Wedge", -28, -30, 0.22, box(left=690, top=240, width=128, height=128, border_shape=WEDGE)),
        Piece("06", "Disc", -17, -18, 0, box(left=90, top=150, width=64, height=64, border_radius=32)),
        Piece("07", "Leaf", 57, 17, 0.4, box(left=550, top=240, width=96, height=96, border_radius=(0, 96, 0, 96))),
    ]
    room = box((piece.face for piece in pieces), classes="room")
    touching = signal([])  # the pairs whose outlines overlap

    @use_frame(time_step=1 / 120)
    def drift(frame: Frame):
        for piece in pieces:
            piece.drift(room, frame.delta)
        touching.set([(one, other) for one, other in combinations(pieces, 2) if one.face.intersects(other.face)])

    for piece in pieces:
        piece.face.classes = ["piece", {"touching": touches(piece, touching)}]
        piece.face.on_pointer_down, piece.face.on_pointer_move = piece.take, piece.carry
        piece.face.on_pointer_up = piece.let_go
    return page(room, pieces, touching)


def touches(piece: Piece, touching: Signal[list]) -> Readable[bool]:
    return computed(lambda: any(piece in pair for pair in touching()))


# The page around it: nothing below is needed for pieces that meet.

PAPER, FIELD, CELL, GREY, HAIR = "#f4f2ed", "#dedad0", "#e6e2d9", "#66625a", "#c9c4b8"
SECONDS = 12                         # how much of the past the timeline shows
ROW, AXIS, BAR = 50, 30, 13          # its rows, the axis over them, and a bar
LANES = (18.5, 2.5, 34.5)            # where in a row the first, second and third of the bars at one time are

STYLESHEET = [
    *LOOKS,
    rule(":root", background=PAPER, color=INK, font_family="Helvetica Neue", font_size=13,
         line_height=1.35, font_variant_numeric="tabular-nums", padding=(36, 40)),
    rule(".page", grid_template_columns="repeat(12, 1fr)", column_gap=24, row_gap=22),
    *(rule(f".span{columns}", grid_column=f"span {columns}") for columns in (2, 4, 8)),
    rule(".head", height=62, justify_content="flex-end"),
    rule(".title", font_size=72, font_weight=700, letter_spacing=-3, line_height=0.72, margin_left=-2),
    rule(".large", font_size=30, font_weight=700, letter_spacing=-0.6, line_height=0.72),
    rule(".numeral", font_size=212, font_weight=700, letter_spacing=-10, line_height=0.74),
    rule(".heading", font_weight=700),
    rule(".code", font_family="Menlo", font_size=11, color=GREY),
    rule(".section", border_top=(3, "solid", INK), padding_top=8),
    rule(".apart", justify_content="space-between"),
    rule(".titles", gap=8, align_items="baseline", height=30),
    rule(".halves", grid_template_columns="1fr 1fr", column_gap=24),
    rule(".line", height=25, align_items="center", border_top=(1, "solid", HAIR)),
    rule(".total", font_weight=700, border_top=(1, "solid", INK)),
    rule(".field", position="relative", width=860, height=520, margin_top=26, background=FIELD),
    rule(".matrix", grid_template_columns="repeat(7, 1fr)", grid_template_rows="repeat(7, 44px)", gap=2),
    rule(".cell", background=CELL, align_items="center", justify_content="center", font_weight=500),
    # The stripes of brush.hatch() in ground(), so that one sign says the same in both places.
    rule(".cell.crossed", background=f"repeating-linear-gradient(45deg, #8d887c 0 1.4px, {FIELD} 1.4px 5px)"),
    rule(".count.crossed", background=FIELD, padding=(0, 5)),
    rule(".cell.touching", background=RED, color=PAPER, font_weight=700),
    rule(".cell.self", background=INK, color=PAPER, font_weight=700),
    rule(".key", grid_column="4 / 8", margin_left=42, align_items="center", gap=10, border_top=(1, "solid", HAIR)),
    rule(".entry", grid_template_columns="33px repeat(4, 46px) 52px 62px 60px 46px", height=ROW,
         align_items="center", border_top=(1, "solid", HAIR)),
    rule(".entry.pointed", background=CELL),
    rule(".columns", height=AXIS, align_items="flex-start", border_top="none"),
    rule(".number", text_align="right", font_weight=500),
    rule(".met", color=RED),
]


@dataclass(eq=False)
class Meeting:
    """Two pieces that touched, from when until when, and the lane it has in the row of each."""

    pair: tuple[Piece, Piece]
    lanes: tuple[int, int]
    start: float
    end: float = inf


class Readings:
    """What the page shows, read of the pieces once for every picture. Lengths are counted from the field's corner."""

    def __init__(self, room: Element, pieces: list[Piece], touching: Signal[list]):
        self.pieces, self.touching = pieces, touching
        self.pairs = list(combinations(pieces, 2))
        self.shapes, self.turns = signal(dict.fromkeys(pieces, Path())), signal(dict.fromkeys(pieces, 0.0))
        self.shared, self.crossed = signal({}), signal({})  # what the shapes, and what the boxes, of each pair share
        self.point, self.held = signal((0.0, 0.0)), signal(False)  # where the lines cross, and whether by the pointer
        self.under = signal([])  # the pieces at that point, front first
        self.met, self.meetings = signal(Counter()), []  # how often each pair met, and what the timeline shows
        self.time = use_time()

        @use_frame
        def look(frame: Frame):
            x, y, inside, _ = frame.pointer
            if not inside:
                x, y = room.to_global(430 + 353 * cos(0.5 * frame.time + 0.51),
                                      260 + 192 * sin(0.7 * frame.time + 5.01))
            self.point.set(room.to_local(x, y))
            self.held.set(inside)
            found = room.elements_from_point(x, y)
            self.under.set([piece for thing in found for piece in pieces if piece.face is thing])
            left, top, _, _ = room.shape.bounds()
            outlines = {piece: piece.face.shape.transformed((1, 0, 0, 1, -left, -top)) for piece in pieces}
            self.shapes.set(outlines)
            self.turns.set({piece: piece.face.rotate for piece in pieces})
            self.shared.set({pair: paths.intersect(*(outlines[piece] for piece in pair)) for pair in touching()})
            boxes = {pair: paths.intersect(*(box_round(outlines[piece]) for piece in pair)) for pair in self.pairs}
            self.crossed.set({pair: common for pair, common in boxes.items() if common.area() > 0})
            self.note(frame.time)

    def note(self, now: float):
        """Writes down which meetings began and which ended."""
        going = {meeting.pair: meeting for meeting in self.meetings if meeting.end == inf}
        for pair in going.keys() - set(self.touching()):
            going[pair].end = now
        for pair in self.touching():
            if pair not in going:
                self.meetings[:] = [meeting for meeting in self.meetings if meeting.end > now - SECONDS]
                self.meetings.append(Meeting(pair, tuple(self.free_lane(piece, now) for piece in pair), now))
                self.met.set(self.met() + Counter([pair]))

    def free_lane(self, piece: Piece, now: float) -> int:
        """The first lane in the row of a piece that no meeting is in, nor was a moment ago, or the first of all."""
        taken = [meeting.lanes[meeting.pair.index(piece)] for meeting in self.meetings
                 if piece in meeting.pair and meeting.end > now - 0.4]
        return next((lane for lane in range(len(LANES)) if lane not in taken), 0)


def box_round(shape: Path) -> Path:
    """The upright box round a shape."""
    return Path.rect(*shape.bounds())


def page(room: Element, pieces: list[Piece], touching: Signal[list]) -> Element:
    seen = Readings(room, pieces, touching)
    return grid(
        box(text("Collisions", classes="title"), classes="head span4"),
        reading("The clock", "", "use_time()", lambda: f"{seen.time():.2f} s"),
        reading(computed(lambda: "The pointer" if seen.held() else "The point"),
                computed(lambda: "over " + (", ".join(piece.name for piece in seen.under()) or "nothing")),
                "elements_from_point(x, y)", lambda: "{:.0f}, {:.0f}".format(*seen.point())),
        box(text("Seven pieces drift and turn. The sketch keeps how fast each one goes and nothing else: where a piece "
                 "is, how it lies and what it touches is asked of it after it was moved.", margin_bottom=-5),
            classes="head span4"),
        box(titles("The field", "Black is what two shapes share, hatched what their boxes do.",
                   "paths.intersect(one, other)"),
            box(canvas(ground(seen), position="absolute", inset=0), room,
                canvas(annotations(seen), position="absolute", inset=(-26, -39, -10, -10)), classes="field"),
            classes="section span8"),
        box(touching_now(seen), all_pairs(seen), gap=22, classes="span4"),
        timeline(seen), table(seen),
        classes="page", stylesheet=STYLESHEET,
    )


def reading(name, says, code: str, value) -> Element:
    return box(row(text(name, classes="heading"), text(says), gap=5), text(code, classes="code", margin_bottom=9),
               text(computed(value), classes="large"), classes="head span2")


def titles(words: str, says: str, code: str) -> Element:
    return row(text(words, classes="heading"), text(says, flex_grow=1), text(code, classes="code"), classes="titles")


def touching_now(seen: Readings) -> Element:
    """The number of pairs that touch, and what the first four have in common, or the first three and the rest."""
    def lines() -> list[tuple[str, int]]:
        every = [(f"{one.number} {one.name} and {other.number} {other.name}", round(part.area()))
                 for (one, other), part in seen.shared().items()]
        rest = every[3:]
        return every if len(rest) < 2 else [*every[:3], (f"and {len(rest)} more", sum(area for _, area in rest))]

    def line(place: int) -> Element:
        return row(text(computed(lambda: "".join(words for words, _ in lines()[place:place + 1]))),
                   text(computed(lambda: "".join(f"{area:,}" for _, area in lines()[place:place + 1]))),
                   classes="line apart")

    touch = computed(lambda: bool(seen.shared()))
    together = computed(lambda: f"{sum(area for _, area in lines()):,}")
    return box(
        titles("Touching now", "", "one.intersects(other)"),
        grid(text(computed(lambda: len(seen.shared())), classes=["numeral", {"met": touch}]),
             box(row(text("In common"), text("square units"), classes="apart", height=25), map(line, range(4)),
                 row(text("Together"), text(together), classes="line total apart")),
             classes="halves"),
        classes="section", height=204)


def all_pairs(seen: Readings) -> Element:
    """A cell where the row of one piece crosses the column of another, as distances stand in a road atlas."""
    def cell(down: int, across: int) -> Element:
        place = {"grid_row": down + 1, "grid_column": across + 1}
        if down == across:
            return box(text(seen.pieces[down].number), classes="cell self", **place)
        pair = seen.pieces[across], seen.pieces[down]
        crossed = computed(lambda: pair in seen.crossed() and pair not in seen.shared())
        return box(text(computed(lambda: seen.met()[pair]), classes=["count", {"crossed": crossed}]), **place,
                   classes=["cell", {"crossed": crossed, "touching": computed(lambda: pair in seen.shared())}])

    def key(place: int, words: str, state: str, count) -> Element:
        return row(box(classes=f"cell {state}", width=16, height=16), text(words, flex_grow=1),
                   text(computed(count), classes="large"), classes="key", grid_row=place)

    return box(
        titles(f"All {len(seen.pairs)} pairs", "and how often each has met", "combinations(pieces, 2)"),
        grid((cell(down, across) for down, across in product(range(len(seen.pieces)), repeat=2) if across <= down),
             key(1, "outlines meet", "touching", lambda: len(seen.shared())),
             key(2, "only boxes do", "crossed", lambda: len(seen.crossed().keys() - seen.shared().keys())),
             key(3, "apart", "", lambda: len(seen.pairs) - len(seen.crossed().keys() | seen.shared().keys())),
             classes="matrix"),
        classes="section")


def table(seen: Readings) -> Element:
    def number(value) -> Element:
        return text(computed(value), classes="number")

    def entry(piece: Piece) -> Element:
        def shape() -> Path:
            return seen.shapes()[piece]

        return grid(
            text(piece.number, classes=["heading", {"met": touches(piece, seen.touching)}]),
            (number(lambda index=index: f"{shape().bounds()[index]:.0f}") for index in range(4)),
            number(lambda: f"{degrees(seen.turns()[piece]) % 360:.0f}°"),
            number(lambda: f"{shape().area():,.0f}"),
            number(lambda: f"{shape().area() / (box_round(shape()).area() or 1):.0%}"),
            number(lambda: sum(count for pair, count in seen.met().items() if piece in pair)),
            classes=["entry", {"pointed": computed(lambda: piece in seen.under()[:1])}])

    words = ("x", "y", "wide", "high", "turn", "area", "of box", "met")
    return box(
        titles("The pieces", "as they answer", "piece.face.shape.bounds()"),
        grid(box(), (text(word, classes="heading", text_align="right") for word in words), classes="entry columns"),
        map(entry, seen.pieces), classes="section span4")


def timeline(seen: Readings) -> Element:
    """A row for each piece, and in it its meetings of the last seconds, each with the other piece."""
    left_edge = 115.3  # a column of the page and the gap after it

    def outline(pen: Graphics, piece: Piece, x: float, y: float):
        left, top, wide, high = seen.shapes()[piece].bounds()
        with pen.state():
            pen.translate(x, y)
            pen.scale(26 / max(wide, high, 1))
            pen.translate(-left - wide / 2, -top - high / 2)
            pen.path(seen.shapes()[piece])

    def drawn(pen: Graphics):
        now = seen.time()
        start, unit = max(0.0, now - SECONDS), (pen.width - left_edge) / SECONDS
        tag_place = min(left_edge + (now - start) * unit, pen.width - 16)

        def across(second: float) -> float:
            return left_edge + (max(second, start) - start) * unit

        pen.text_style("Helvetica Neue", 11, font_weight=700)
        pen.text_align("center", "middle")
        for piece in seen.under()[:1]:
            pen.no_stroke()
            pen.fill(CELL)
            pen.rect(0, AXIS + seen.pieces.index(piece) * ROW, pen.width, ROW)
        for second in range(int(start), int(start) + SECONDS + 1):
            if start <= second <= start + SECONDS:
                pen.stroke(HAIR)
                pen.line(across(second), AXIS - 6, across(second), pen.height)
                pen.fill(GREY)
                if abs(across(second) - tag_place) > 26 and second < start + SECONDS:
                    pen.text(second, across(second), AXIS - 14)
        for index, piece in enumerate(seen.pieces):
            top = AXIS + index * ROW
            pen.stroke(HAIR)
            pen.line(0, top + 0.5, pen.width, top + 0.5)
            pen.no_stroke()
            pen.fill(RED if any(piece in pair for pair in seen.touching()) else INK)
            outline(pen, piece, 40, top + ROW / 2)
            pen.text_align("left", "middle")
            pen.text(piece.number, 0, top + ROW / 2, font_size=13)
            pen.text(piece.name, 60, top + ROW / 2, font_size=13)
        for meeting in seen.meetings:
            left, right = across(meeting.start), across(min(meeting.end, now))
            for piece, other, lane in zip(meeting.pair, meeting.pair[::-1], meeting.lanes):
                top = AXIS + seen.pieces.index(piece) * ROW + LANES[lane]
                if meeting.end > start:
                    pen.fill(RED if meeting.end == inf else INK)
                    pen.rect(left, top, max(right - left, 1), BAR)
                    # A bar too short for the number has it beside it, on the side where there is room.
                    inside, beside = right - left > 20, right + 3 if right + 18 < pen.width else left - 15
                    pen.fill(PAPER if inside else INK)
                    words = f"{other.number} {other.name}" if right - left > 70 else other.number
                    pen.text(words, left + 4 if inside else beside, top + BAR / 2)
        pen.text_align("center", "middle")
        pen.fill(INK)
        pen.rect(across(now) - 0.75, AXIS - 6, 1.5, pen.height - AXIS + 6)
        tag(pen, f"{now:.1f}", tag_place, AXIS - 14, 32)

    return box(titles(f"Meetings of the last {SECONDS} seconds", "A bar names the other piece.",
                      "Meeting(pair, lanes, start, end)"),
               canvas(drawn, height=AXIS + ROW * len(seen.pieces)), classes="section span8")


def ground(seen: Readings):
    """Under the pieces: a line at every hundred units, and hatched what two boxes have in common."""
    def drawn(pen: Graphics):
        pen.stroke("#cdc8bc")
        for unit in range(100, 860, 100):
            pen.line(unit, 0, unit, 520)
        for unit in range(100, 520, 100):
            pen.line(0, unit, 860, unit)
        for common in seen.crossed().values():
            pen.no_stroke()
            pen.fill("#14141018")
            pen.path(common)
            pen.no_fill()
            pen.stroke("#1414108c")
            pen.path(brush.hatch(common, 5, angle="45deg"))
    return drawn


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


def annotations(seen: Readings):
    """Over the pieces: black what two have in common, the box and the number of each, the scales and the point."""
    corners = dict.fromkeys(seen.pieces, 0)  # the corner of its box that the number of each is at

    def drawn(pen: Graphics):
        shapes, (across, down) = seen.shapes(), seen.point()
        pen.translate(10, 26)
        pen.no_stroke()
        pen.fill(INK)
        for part in seen.shared().values():
            pen.path(part)
        pen.no_fill()
        pen.stroke("#14141073")
        for shape in shapes.values():
            pen.path(box_round(shape))
        pen.stroke(INK)
        pen.stroke_width(2)
        for piece in seen.under()[:1]:
            pen.path(paths.offset(shapes[piece], 6))
        pen.stroke_width(1)
        pen.stroke(GREY)
        pen.stroke_dasharray((5, 4))
        pen.line(across, 0, across, 520)
        pen.line(0, down, 860, down)
        pen.stroke_dasharray(None)
        pen.text_style("Helvetica Neue", 11, font_weight=700)
        pen.text_align("center", "middle")
        for piece, (left, top) in number_places(shapes, corners).items():
            tag(pen, piece.number, left + 11, top + 8, 22)
        pen.stroke(INK)
        pen.fill(GREY)
        for unit in range(0, 861, 20):
            pen.line(unit, -(4 if unit % 100 else 7), unit, 0)
            if unit % 100 == 0 and abs(unit - across) > 30:
                pen.text(unit, unit, -15)
        for unit in range(0, 521, 20):
            pen.line(860, unit, 860 + (4 if unit % 100 else 7), unit)
            if unit % 100 == 0 and abs(unit - down) > 20:
                pen.text(unit, 882, unit)
        tag(pen, round(across), across, -15)
        tag(pen, round(down), 882, down)
    return drawn


def number_places(shapes: dict[Piece, Path], corners: dict[Piece, int]) -> dict[Piece, tuple[float, float]]:
    """Where the number of each piece stands: at the corner of its box that covers least, and not moved for little."""
    covered, places = paths.union(*shapes.values()), {}
    for piece, shape in shapes.items():
        left, top, wide, high = shape.bounds()
        choices = [(left, top - 16), (left + wide - 22, top - 16), (left, top + high), (left + wide - 22, top + high)]

        def cost(corner: int) -> float:
            across, down = choices[corner]
            outside = not (0 <= across <= 838 and 0 <= down <= 504)
            others = sum(abs(across - a) < 24 and abs(down - b) < 18 for a, b in places.values())
            on = paths.intersect(covered, Path.rect(across, down, 22, 16)).area()
            return on + 400 * (outside + others) + 120 * (corner != corners[piece])

        corners[piece] = min(range(4), key=cost)
        places[piece] = choices[corners[piece]]
    return places
