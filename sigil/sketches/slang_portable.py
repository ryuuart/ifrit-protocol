"""One program, the bytes its numbers lie at as its compiler tells them, and the same draw written in 120 orders.

A program is handed numbers by name, and nobody keeps a list of where each of
them lies. The sheet asks. The type of a uniform is what the compiler says when
it is taken for another. Where one ends is what the compiler says when a struct
is put right after it, since a struct may begin only at a multiple of sixteen
bytes and a refusal names the byte. So every number in the table is out of the
compiler's own mouth, and the question being asked stands under it.

Every few seconds the same five values are given in another order. They go to
other bytes, holes open and close between them, and the program reads the same
numbers under the same names, bit for bit, in every order there is. A value that
no program reads is taken too: it costs its bytes, and moves nothing that is read.

Below are four surfaces, each of them one function that is compiled the same way,
and three programs that are refused.

The sketch is named for Slang, a language for programs of this kind whose
compiler tells their layout. The programs here are in WGSL, which is what the
library takes, and its compiler has to be asked.

EDIT THESE FIRST
  COVER, GIVEN: the program and the values it is given. Give one more, and see where it goes.
  STONE, TIMBER, LATTEN, BOARD: the four surfaces, with the numbers of each in SURFACES.
  WIPE, ASKING, REST: how many seconds an order takes to be laid, each question to be asked, and all of it to stand.
"""

import re
from collections import Counter
from itertools import permutations
from textwrap import wrap

from sigil import Frame, Graphics, Path, kit, shapes, sketch, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas, span, text
from sigil.motion import ease, sine
from sigil.signals import computed, signal
from slang_portable.asking import NOTHING, Inquiry, Layout, fault, handed, refusal
from slang_portable.surfaces import GRAIN, SURFACES

INK, RED, ROSE, GREY, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash", "rule"))
WIPE, ASKING, REST = 0.9, 0.6, 1.5

COVER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = vec4<f32>(uv * params.size, 0.0, 1.0);
    let moved = vec2<f32>(dot(params.turn[0], at),
                          dot(params.turn[1], at));
    let cut = sample(input0, moved / params.size).a;
    let band = u32(uv.x * f32(params.stops_count));
    let ink = params.tint * params.stops[band] * params.gain;
    return vec4<f32>(ink.rgb * cut, cut);
}
""".strip()
GIVEN = {
    "turn": ((1, 0, 0, 5), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)),
    "tint": (0.25, 0.5, 0.75, 1),
    "stops": ((9, 3, 1, 6), (9, 8, 7, 6), (2, 6, 9, 6)),
    "gain": 0.125,
    "size": (430, 120),
}
UNREAD = (1, 2, 3, 4)
# Each with one fault and no other: they are given the values above, and the last has a `shade` that is in order.
REFUSED = [
    ("A program with no shade", "fn cover(uv: vec2<f32>) -> vec4<f32> {\n    return params.tint;\n}",
     "The function it is entered by is missed where the library calls it, past the end of the text."),
    ("A text that is no program", "this is not WGSL", "The first word that cannot be read, by its line and its letter."),
    ("Numbers too close together", "struct Own { weights: array<f32, 3> }\nvar<uniform> own: Own;\n" + NOTHING,
     "So a list of single numbers is handed to a program as rows of four, one number in each."),
]


def declaration(order, name: str | None):
    """The call and the program as they are written, with one name in the accent wherever it stands.

    `kit.listing` marks words that are settled when it is made, and here they change with the question."""
    lines = ["shader(COVER, stars,"]
    for each in order:
        # A line is broken between two rows of a list and not within one, whose spaces are held while it is wrapped.
        value = re.sub(r"\([^()]*\)", lambda row: row[0].replace(" ", "\u00a0"), repr(GIVEN[each]))
        lines += wrap(f"    {each}={value},", 62, subsequent_indent=" " * (6 + len(each)))
    whole = "\n".join((*lines, ")", "", COVER)).replace("\u00a0", " ")
    if name is None:
        return whole
    parts = re.split(rf"(params\.{name}\b|\b{name}=)", whole)
    return [span(part, color=RED, font_weight=700) if place % 2 else part for place, part in enumerate(parts)]


# The bytes of one draw, sixteen to a row, every number of four where the compiler put it.

LINE, LEFT, TOP = 34, 48, 20        # how high a row is, and where the first of them begins


class ByteMap:
    """What is drawn of a layout, on a pen of some width."""

    def __init__(self, pen: Graphics, numbers: dict, name: str | None):
        self.pen, self.numbers, self.name = pen, numbers, name
        self.wide = (pen.width - LEFT) / 4

    def corner(self, byte: int) -> tuple[float, float]:
        return LEFT + byte % 16 / 4 * self.wide, TOP + byte // 16 * LINE

    def heads(self):
        self.pen.text_style(kit.MONO, 11)
        self.pen.fill(GREY)
        for column in range(4):
            self.pen.text(f"+{4 * column}", LEFT + column * self.wide + 8, 11)

    def layout(self, layout: Layout, rows: int):
        """A layout whole, in a map that has room for so many rows."""
        filled = set()
        for member in layout.members:
            for place in range(member.size // 4):
                filled.add(member.at + 4 * place)
                self.number(member, place)
        for byte in range(0, layout.size, 4):
            if byte not in filled:
                self.hole(byte)
        self.pen.text_style(kit.MONO, 11, font_weight=400)
        self.pen.no_stroke()
        self.pen.fill(GREY)
        for row in range(layout.size // 16):
            self.pen.text(f"{16 * row}", 0, TOP + row * LINE + 21)
        for row in range(layout.size // 16, rows):
            _, top = self.corner(16 * row)
            if 16 * row == layout.size:
                self.pen.text(f"{layout.size}", 0, top + 21)
                self.pen.text("the end of what is handed over", LEFT + 8, top + 21)
            self.pen.fill(HAIR)
            self.pen.rect(LEFT, top + LINE - 2, self.pen.width - LEFT - 2, 1)
            self.pen.fill(GREY)

    def number(self, member, place: int):
        """One number over its four bytes. The first of a member has a bar before it, the first of a row its name."""
        pen, (x, y), spoken = self.pen, self.corner(member.at + 4 * place), member.name == self.name
        pen.no_stroke()
        pen.fill(ROSE if spoken else kit.PALETTE.cell)
        pen.rect(x, y, self.wide - 2, LINE - 2)
        spare = member.rows and place // 4 >= len(GIVEN[member.name])
        pen.fill(RED if spoken else GREY if spare else INK)
        if place == 0:
            pen.rect(x, y, 2, LINE - 2)
        pen.text_style(kit.SANS, 11, font_weight=600)
        if place % 4 == 0:
            pen.text(f"{member.name}[{place // 4}]" if member.rows else member.name, x + 8, y + 13)
        value, four = self.numbers[member.name, place]
        pen.text_align("right")
        pen.text(value, x + self.wide - 10, y + 13)
        pen.text_align("left")
        pen.text_style(kit.MONO, 11, font_weight=400)
        pen.fill(GREY)
        pen.text(four, x + 8, y + 26)

    def hole(self, byte: int):
        """Four bytes that hold nothing, hatched."""
        x, y = self.corner(byte)
        self.pen.stroke(HAIR)
        with self.pen.layer(clip=Path.rect(x, y, self.wide - 2, LINE - 2)):
            for across in range(-LINE, int(self.wide), 7):
                self.pen.line(x + across, y + LINE, x + across + LINE, y)


def byte_map(rows: int, earlier, layout, wiped, name, numbers):
    """The layout over the one before it, laid from the first row down as ``wiped`` goes from 0 to 1."""
    def draw(pen: Graphics):
        drawing, share = ByteMap(pen, numbers, name()), wiped()
        drawing.heads()
        if share >= 1:
            drawing.layout(layout(), rows)
            return
        line = TOP + share * rows * LINE
        for laid, top, bottom in ((layout(), 0, line), (earlier(), line, pen.height)):
            with pen.layer(clip=Path.rect(0, top, pen.width, bottom - top)):
                drawing.layout(laid, rows)
        pen.fill(RED)
        pen.no_stroke()
        pen.rect(0, line - 1, pen.width, 2)

    return canvas(draw, height=TOP + rows * LINE)


def surfaces(time):
    """The four of them, and the brass at a level that moves with the clock."""
    def piece(name, body, caption, given):
        def made(**moved):
            return shader(body + GRAIN, **{**given, **moved})

        ground = computed(lambda: made(level=sine(time(), 0.25, 0.8, period=7))) if "level" in given else made()
        taken = "refused" if refusal(body + GRAIN, **given) else "compiled"
        return kit.figure(kit.well(box(background=ground), height=180, padding=0, place="stretch"),
                          label=name, code=f"{len(given)} uniforms, {handed(given)} bytes, {taken}", caption=caption)
    return [piece(name, *stated) for name, stated in SURFACES.items()]


def cut_stars() -> Graphics:
    """What the program cuts its colours by."""
    pen, star = Graphics(*GIVEN["size"]), shapes.contain(shapes.star(8, corner_radius=0.06))
    pen.no_stroke()
    pen.fill("white")
    for index in range(7):
        side = 34 if index % 2 else 88
        with pen.state():
            pen.translate(50 + 55 * index - side / 2, 60 - side / 2)
            pen.path(star(side, side))
    return pen


@sketch(size=(1200, 1920), capture_at=16.5)
def slang_portable():
    time, stars = use_time(), cut_stars()
    inquiry = Inquiry(GIVEN)
    layouts = {order: inquiry.layout(order) for order in permutations(GIVEN)}
    orders, count = list(layouts), len(inquiry.types)
    held = inquiry.held(orders[0])
    # The same values and one more, which the program has no line about.
    larger = Inquiry({**GIVEN, "unread": UNREAD})
    cost = handed(larger.uniforms) - handed(GIVEN)
    unmoved = larger.held(tuple(larger.uniforms)).startswith(held)

    # The clock: an order is laid, each of its names is asked about, and it stands.
    cycle = WIPE + count * ASKING + REST

    def shown(step: float) -> tuple[str, ...]:
        """The order of a step of the sketch, far from the one before it."""
        return orders[int(max(0, step)) * 37 % len(orders)]

    order = computed(lambda: shown(time() // cycle))
    earlier, layout = computed(lambda: layouts[shown(time() // cycle - 1)]), computed(lambda: layouts[order()])
    wiped = computed(lambda: ease("cubic-in-out")(min(1, time() % cycle / WIPE)))
    step = computed(lambda: int((time() % cycle - WIPE) // ASKING))
    in_question = computed(lambda: step() if 0 <= step() < count else None)
    name = computed(lambda: None if in_question() is None else layout().members[in_question()].name)
    member = computed(lambda: layout().members[min(max(step(), 0), count - 1)])

    alike = signal(())

    @use_frame(time_step=0.1)
    def read_another(frame: Frame):
        """Gives the values in one order more, and has every bit of them read by its name."""
        tried = len(alike.peek())
        if tried < len(orders):
            alike.set((*alike.peek(), inquiry.held(orders[tried]) == held))

    deepest = max(each.holes for each in layouts.values())

    def mark(index: int, each: tuple[str, ...]):
        """How an order came out, in ink where every bit was alike, and how many bytes of it are empty."""
        read = alike()
        came_out = HAIR if index >= len(read) else INK if read[index] else ROSE
        return RED if each == order() else came_out, 0.1 + 0.9 * layouts[each].holes / deepest

    def second_stop() -> str:
        stops = layout()["stops"]
        return f"{stops.at} + {stops.stride}"

    sizes = sorted(Counter(each.size for each in layouts.values()).items())
    rows = sizes[-1][0] // 16
    return kit.stage(
        kit.columns(
            kit.section(
                "Declare the program",
                kit.figure(kit.well(text(computed(lambda: declaration(order(), name())),
                                         font_family=kit.MONO, font_size=11, line_height="17px"),
                                    place="start", padding=14),
                           caption="The values, in the order they are given now, and the program that reads them by name. "
                                   "input0 is the drawing handed over first, stars."),
                kit.well(box(background=computed(lambda: shader(COVER, stars, **{each: GIVEN[each] for each in order()})),
                             width=430, height=120), height=140, padding=10),
                index=1),
            kit.section(
                "Ask where everything is",
                kit.table(computed(lambda: [
                    (each.name, each.type, each.at, each.size, each.rows or 1, each.stride or "")
                    for each in layout().members]),
                    heads=("in the order given", "its type", "at byte", "bytes", "count", "stride"), left=[1],
                    grid_template_columns="140px 1fr 60px 50px 50px 50px", marked=in_question),
                kit.figure(kit.well(
                    text(computed(lambda: "\n".join(wrap(member().question, 86, subsequent_indent="    "))),
                         classes="code", white_space="pre"),
                    text(computed(lambda: member().answer), classes="code", color=RED),
                    place="start", padding=14, height=100, gap=10),
                    caption="What was asked, and the compiler’s own words. A struct may begin only at a multiple of 16. "
                            "Where the members end at one, a number of four bytes is put before it."),
                kit.table([
                    ("stops[1]", "where stops begins, and one stride", computed(second_stop),
                     computed(lambda: layout()["stops"].at + layout()["stops"].stride)),
                    ("turn[0].w", "the shift of 5, last in its row", computed(lambda: f"{layout()['turn'].at} + 12"),
                     computed(lambda: layout()["turn"].at + 12))],
                    heads=("to find one number", "is to add", "", "at byte"), left=[1],
                    grid_template_columns="140px 1fr 90px 60px"),
                text("A list is read by rows. A matrix that is kept in columns is transposed before it is given.",
                     classes="caption"),
                index=2),
            spans=(5, 7)),
        kit.columns(
            kit.section("Write one draw", kit.figure(
                byte_map(rows, earlier, layout, wiped, name, inquiry.numbers(orders[0])),
                caption="In grey, the room a list has for rows that were not given. Hatched, bytes that hold nothing."),
                index=3, note="Each number over its four bytes, read by the program under its name."),
            kit.section(
                "Bytes handed over",
                kit.numeral(computed(lambda: layout().size), "bytes", font_size=64,
                            caption=computed(lambda: f"of which {layout().holes} are holes in this order")),
                kit.figure(kit.strip(computed(lambda: [mark(*each) for each in enumerate(orders)]), height=70),
                           label=computed(lambda: f"{sum(alike())} of {len(orders)} orders, every bit alike"),
                           caption="One mark an order, as high as the bytes it leaves empty."),
                kit.table([(f"{size} bytes", many) for size, many in sizes], heads=("handed over", "in so many orders"),
                          marked=computed(lambda: [size for size, _ in sizes].index(layout().size))),
                kit.numeral(f"+{cost}", "bytes", minor=True, label="A value that no program reads",
                            caption=f"unread={UNREAD} is taken like any other and is not left out. It costs its bytes, and "
                                    + ("every bit of the rest is read as before." if unmoved else "the rest is read otherwise."))),
            spans=(8, 4)),
        kit.section("One function is a surface", kit.comparison(surfaces(time)), index=4,
                    note="The library writes all the rest of the program round it.", code="shader(STONE + GRAIN, …)"),
        kit.section("A refusal is the compiler’s own", kit.comparison(
            kit.figure(kit.well(kit.listing(*fault(program, 50, **GIVEN), font_size=11, color=RED),
                                place="start", padding=14, height=124),
                       label=title, caption=caption)
            for title, program, caption in REFUSED), index=5),
        title="The compiler defines the layout",
        subtitle="A program has its numbers by name. The byte each lies at is asked of the compiler, and nobody keeps a list.",
        footer="Edit the program or the values, and the rest is asked again.",
        stylesheet=kit.STYLESHEET,
    )
