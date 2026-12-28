"""Where the numbers of one draw lie, as the compiler tells it: five values in every order they can be given in."""

import re
from collections import Counter
from itertools import permutations
from textwrap import wrap

from sigil import Frame, Graphics, Path, kit, use_frame
from sigil.compositor import shader
from sigil.elements import Element, box, canvas, span, text
from sigil.motion import ease
from sigil.signals import computed, signal

from shaders import tables
from shaders.asking import Inquiry, Layout, handed
from shaders.dial import DAY, NUMERALS, OVERHEAD, PATCH, PLAN, RING, dial, table, taken

INK, RED, ROSE, GREY, HAIR, CELL = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash", "rule", "cell"))
WIPE, ASKING, REST = 0.9, 0.6, 1.5       # seconds that an order takes to be laid, each question to be asked, and all of it to stand
SIZE = 440, 74

BAND = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = vec4(uv * params.size, 0.0, 1.0);
    let moved = vec2(dot(params.moved[0], at),
                     dot(params.moved[1], at));
    let cut = sample(input0, moved / params.size).a;
    let part = u32(uv.x * f32(params.metals_count));
    let ink = params.sun * params.metals[part] * params.gain;
    return vec4(ink.rgb * cut, cut);
}
""".strip()
GIVEN = {
    "moved": ((1, 0, 0, 5), (0, 1, 0, 0)),
    "sun": (1, 0.84, 0.63, 1),
    "metals": ((0.88, 0.42, 0.25), (0.75, 0.5, 0.125), (0.5, 0.5, 0.5)),
    "gain": 0.75,
    "size": SIZE,
}
UNREAD = (1, 2, 3, 4)


def _ring() -> Graphics:
    """The ring of the hours laid out straight, which the program cuts its colours by."""
    pen = Graphics(*SIZE)
    pen.no_stroke()
    pen.fill("white")
    pen.text_align("center")
    for each in range(29):
        pen.rect(5 + 15 * each, 0, 2, 20 if each % 2 == 0 else 10)
    pen.rect(0, 0, SIZE[0], 2)
    pen.text_style("Hoefler Text, Didot, serif", 30)
    for place, hour in enumerate(range(6, 19, 2)):
        pen.text(NUMERALS[(hour - 1) % 12], 36 + 60 * place, 54)
    return pen


# The bytes of one draw, sixteen to a row, every number of four where the compiler put it.

LINE, LEFT, TOP = 17, 26, 14


class ByteMap:
    """What is drawn of a layout, on a pen of some width."""

    def __init__(self, pen: Graphics, numbers: dict, name: str | None = None):
        self.pen, self.numbers, self.name = pen, numbers, name
        self.wide = (pen.width - LEFT) / 4

    def corner(self, byte: int) -> tuple[float, float]:
        return LEFT + byte % 16 / 4 * self.wide, TOP + byte // 16 * LINE

    def heads(self):
        self.pen.no_stroke()
        self.pen.text_style(kit.MONO, 9.5)
        self.pen.fill(GREY)
        for column in range(4):
            self.pen.text(f"+{4 * column}", LEFT + column * self.wide + 5, 9)

    def layout(self, layout: Layout):
        filled = set()
        for member in layout.members:
            for place in range(member.size // 4):
                filled.add(member.at + 4 * place)
                self.number(member, place)
        for byte in range(0, layout.size, 4):
            if byte not in filled:
                self.hole(byte)
        self.pen.text_style(kit.MONO, 9.5, font_weight=400)
        self.pen.no_stroke()
        self.pen.fill(GREY)
        for row in range(layout.size // 16 + 1):
            self.pen.text(f"{16 * row}", 0, TOP + row * LINE + 12)
        self.pen.text("the end of what is handed over", LEFT + 5, TOP + layout.size // 16 * LINE + 12)

    def number(self, member, place: int):
        """One number over its four bytes, and the bytes themselves of the name that is spoken of."""
        pen, (x, y), spoken = self.pen, self.corner(member.at + 4 * place), member.name == self.name
        pen.no_stroke()
        pen.fill(ROSE if spoken else CELL)
        pen.rect(x, y, self.wide - 1.5, LINE - 1.5)
        spare = member.rows and place // 4 >= len(GIVEN[member.name])
        ink = RED if spoken else GREY if spare else INK
        pen.fill(ink)
        if place == 0:
            pen.rect(x, y, 2, LINE - 1.5)
        value, four = self.numbers[member.name, place]
        pen.text_style(kit.SANS, 9.5, font_weight=600)
        if place % 4 == 0:
            pen.text(f"{member.name}[{place // 4}]" if member.rows else member.name.replace("_count", " count"), x + 6, y + 11.5)
        elif spoken:
            pen.text_style(kit.MONO, 8)
            pen.text(four.replace(" ", ""), x + 6, y + 11.5)
            pen.text_style(kit.SANS, 9.5, font_weight=600)
        pen.text_align("right")
        pen.text(value, x + self.wide - 7, y + 11.5)
        pen.text_align("left")

    def hole(self, byte: int):
        """Four bytes that hold nothing, hatched."""
        x, y = self.corner(byte)
        self.pen.stroke(HAIR)
        self.pen.stroke_width(1)
        with self.pen.layer(clip=Path.rect(x, y, self.wide - 1.5, LINE - 1.5)):
            for across in range(-LINE, int(self.wide), 6):
                self.pen.line(x + across, y + LINE, x + across + LINE, y)


def _declared(order, name: str | None):
    """The call and the program as they are written, with one name in the accent wherever it stands.

    kit.listing marks words that are settled when it is made, and here they change with the question."""
    lines = ["shader(BAND, ring,"]
    for each in order:
        value = re.sub(r"\([^()]*\)", lambda row: row[0].replace(" ", "\u00a0"), repr(GIVEN[each]))
        lines += wrap(f"    {each}={value},", 58, subsequent_indent=" " * (6 + len(each)))
    whole = "\n".join((*lines[:-1], lines[-1][:-1] + ")", "", BAND)).replace("\u00a0", " ")
    if name is None:
        return whole
    parts = re.split(rf"(params\.{name}\b|\b{name}=)", whole)
    return [span(part, color=RED, font_weight=700) if place % 2 else part for place, part in enumerate(parts)]


def section(time) -> list[Element]:
    ring = _ring()
    inquiry = Inquiry(GIVEN)
    layouts = {order: inquiry.layout(order) for order in permutations(GIVEN)}
    # The widest first. Of those that are as short as any, the last is the one with no hole before its end.
    orders, count = sorted(layouts, key=lambda order: (-layouts[order].size, -layouts[order].inside)), len(inquiry.types)
    held, numbers = inquiry.held(orders[0]), inquiry.numbers(orders[0])
    best = layouts[orders[-1]]
    rows = layouts[orders[0]].size // 16 + 1
    # The same values and one more, which the program has no line about.
    larger = Inquiry({**GIVEN, "unread": UNREAD})
    cost = handed(larger.uniforms) - handed(GIVEN)
    unmoved = larger.held(tuple(larger.uniforms)).startswith(inquiry.held(tuple(GIVEN)))

    # The clock: an order is laid, each of its names is asked about, and it stands.
    cycle = WIPE + count * ASKING + REST

    def shown(step: float) -> tuple[str, ...]:
        """The order of a step of the sketch, far from the one before it, and the widest first."""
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

    def standing(pen: Graphics):
        drawing = ByteMap(pen, numbers)
        drawing.heads()
        drawing.layout(best)

    def running(pen: Graphics):
        drawing, share = ByteMap(pen, numbers, name()), wiped()
        drawing.heads()
        line = TOP + share * rows * LINE
        for laid, top, bottom in ((layout(), 0, line), (earlier(), line, pen.height)):
            if bottom > top:
                with pen.layer(clip=Path.rect(0, top, pen.width, bottom - top)):
                    drawing.layout(laid)
        if share < 1:
            pen.no_stroke()
            pen.fill(RED)
            pen.rect(0, line - 1, pen.width, 2)

    high = TOP + rows * LINE
    sizes = sorted(Counter(each.size for each in layouts.values()).items())
    metals = computed(lambda: layout()["metals"])
    return [
        kit.columns(
            box(kit.figure(kit.well(text(computed(lambda: _declared(order(), name())), font_family=kit.MONO, font_size=10, line_height="14px",
                                         white_space="pre"), place="start", padding=12)),
                box(background=computed(lambda: shader(BAND, ring, **{each: GIVEN[each] for each in order()})), width=SIZE[0], height=SIZE[1]),
                gap=10),
            kit.figure(canvas(running, height=high), label=computed(lambda: f"In the order at the left: {layout().size} bytes, {layout().holes} of them holes"),
                       caption="Hatched bytes hold nothing. They are there since a vec4 and a list may begin only at a multiple of 16, and "
                               "a vec2 at one "
                               "of 8. In grey is room in a list for rows that were not given."),
            kit.figure(canvas(standing, height=high), label=f"In the best: {best.size} bytes, {best.holes} of them holes",
                       caption=["Short values are given one after another, so they share "
                                "a row: ", span(", ".join(orders[-1]), font_family=kit.MONO, font_size=10),
                                ". Only the end is empty."]),
            spans=(4, 4, 4)),
        kit.columns(
            box(kit.table(computed(lambda: [(each.name, each.type, each.at, each.size, each.rows or 1, each.stride or "") for each in layout().members]),
                          heads=("in the order given", "its type", "at byte", "bytes", "count", "stride"), left=[1],
                          grid_template_columns="120px 1fr 56px 50px 44px 44px", marked=in_question),
                kit.well(text(computed(lambda: "\n".join(wrap(member().question, 88, subsequent_indent="    "))), classes="code", white_space="pre", font_size=10),
                         text(computed(lambda: member().answer), classes="code", color=RED, font_size=10), place="start", padding=10, height=72, gap=6),
                text("The library does not say where a program’s numbers lie, so the compiler is asked. A struct may begin only at a multiple of "
                     "16. Put anywhere else it is refused, and the refusal names the byte.", classes="caption"),
                kit.columns(
                    kit.figure(kit.table([
                        ("metals[1]", computed(lambda: f"{metals().at} + {metals().stride}"), computed(lambda: metals().at + metals().stride)),
                        ("moved[0].w", computed(lambda: f"{layout()['moved'].at} + 12"), computed(lambda: layout()["moved"].at + 12))],
                        heads=("to find", "add", "at byte")),
                        caption="A matrix is given as a list of its rows. If yours is kept as columns, transpose it first."),
                    kit.numeral(f"+{cost}", "bytes", minor=True, label="A value that no line reads",
                                caption=f"unread={UNREAD} is accepted and handed over. "
                                        + ("Every other value is read as before, bit for bit." if unmoved else "The other values are read wrongly.")),
                    spans=(6, 6), margin_top=8), gap=10),
            box(kit.columns(
                    kit.figure(kit.strip(computed(lambda: [mark(*each) for each in enumerate(orders)]), height=54),
                               label=computed(lambda: f"{sum(alike())} of {len(orders)} orders, every bit read alike"),
                               caption="One mark for each order, as tall as its holes are large. A program reads its values by name, so all "
                                       "orders give the "
                                       "same picture."),
                    kit.table([(f"{size} bytes", many) for size, many in sizes], heads=("handed over", "orders"),
                              marked=computed(lambda: [size for size, _ in sizes].index(layout().size))), spans=(6, 6)),
                kit.table(_programs(), heads=("programs of this sheet", "lines", "told", "bytes", "drawings", ""), grid_template_columns="1fr 56px 50px 60px 70px 80px"),
                gap=22),
            spans=(6, 6)),
    ]


def _programs() -> list[tuple]:
    """Each program the sheet is drawn with: how long it is, what it is told and at what cost, and that the compiler takes it."""
    named = [("dial.wgsl and scene.wgsl", dial()), ("dial.wgsl and overhead.wgsl", dial(OVERHEAD, across=1)),
             ("dial.wgsl and plan.wgsl", dial(PLAN, across=1, paper="white", red="red")),
             ("dial.wgsl and day.wgsl", dial(DAY, first=0, last=24, at=-1, dark="black", pale="white")),
             ("dial.wgsl and ring.wgsl", dial(RING, first=0, last=24, dark="black", pale="white", ink="black")),
             ("dial.wgsl and patch.wgsl", dial(PATCH, is_brass=0, origin=(0, 0))),
             ("heights.wgsl", tables.chart), ("lookup.wgsl", tables.lookup(table("GREY"))), ("BAND, above", shader(BAND, _ring(), **GIVEN))]
    rows = []
    for name, node in named:
        taken(node, 8, 8)               # one that is refused stops the sheet here
        given = dict(node.uniforms)
        rows.append((name, len(node.wgsl.splitlines()), len(given), handed(given), len(node.inputs), "compiled"))
    return rows
