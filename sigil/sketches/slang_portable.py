"""One program, the bytes its numbers lie at as its compiler tells them, and the same draw written in 120 orders.

A program is handed numbers by name, and nobody keeps a list of where each of
them lies. The sheet asks. The type of a uniform is what the compiler says when
it is taken for another. Where one ends is what the compiler says when a struct
is put right after it, since a struct may begin only at a multiple of sixteen
bytes and a refusal names the byte. So every number in the table is out of the
compiler's own mouth, and the question being asked stands under it.

Every few seconds the same five values are given in another order. They go to
other bytes, holes open and close between them, and the program reads the same
numbers under the same names, bit for bit, in every order there is.

Below are four surfaces, each of them one function that is compiled the same way,
and three programs that are refused.

EDIT THESE FIRST
  COVER, GIVEN: the program and the values it is given. Give one more, and see where it goes.
  STONE, TIMBER, LATTEN, BOARD: the four surfaces, with the numbers of each in SURFACES.
  GLIDE, ASKING, REST: how many seconds an order takes to be laid, each question to be asked, and all of it to stand.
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
from slang_portable.asking import NOTHING, Asked, Layout, handed, refusal
from slang_portable.surfaces import GRAIN, SURFACES

INK, RED, ROSE, GREY, HAIR = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash", "rule"))
GLIDE, ASKING, REST = 0.9, 0.6, 1.5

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
REFUSED = [
    ("A program with no shade", "fn cover(uv: vec2<f32>) -> vec4<f32> {\n    return params.tint;\n}",
     "The function it is entered by is missed where the library calls it, past the end of the text."),
    ("A text that is no program", "this is not WGSL", "The first word that cannot be read, by its line and its letter."),
    ("Numbers too close together", "struct Own { weights: array<f32, 3> }\nvar<uniform> own: Own;\n" + NOTHING,
     "So a list of single numbers is handed to a program as rows of four, one number in each."),
]
LINE, LEFT, TOP = 34, 48, 20  # how high a row of sixteen bytes is, and where the first of them begins


def program(asked):
    """The program as it is written, with the name that is asked for in the accent."""
    parts = re.split(r"(params\.\w+)", COVER)
    return text(computed(lambda: [span(part, color=RED, font_weight=700) if part == f"params.{asked()}" else part for part in parts]),
                font_family=kit.MONO, font_size=11, line_height="19px")


def buffer_map(rows: int, before, layout, gone, asked, numbers):
    """The bytes of one draw, sixteen to a row, every number of four where the compiler put it."""
    def corner(byte, wide):
        return LEFT + byte % 16 / 4 * wide, TOP + byte // 16 * LINE

    def draw(pen: Graphics):
        now, words, wide = layout(), before().words, (pen.width - LEFT) / 4
        pen.text_style(kit.MONO, 11)
        pen.no_stroke()
        pen.fill(GREY)
        for column in range(4):
            pen.text(f"+{4 * column}", LEFT + column * wide + 8, 11)
        for row in range(now.size // 16):
            pen.text(f"{16 * row}", 0, TOP + row * LINE + 21)
        with pen.layer(opacity=gone()):
            pen.stroke(HAIR)
            for byte in set(range(0, now.size, 4)) - set(now.words.values()):
                x, y = corner(byte, wide)
                with pen.layer(clip=Path.rect(x, y, wide - 2, LINE - 2)):
                    for across in range(-LINE, int(wide), 7):
                        pen.line(x + across, y + LINE, x + across + LINE, y)
        pen.no_stroke()
        # The least of them last, so that on their way they pass over the long ones and are not lost.
        for member in sorted(now.members, key=lambda member: -member.size):
            spoken, given = member.name == asked(), GIVEN.get(member.name)
            for place in range(member.size // 4):
                x, y = (start + (end - start) * gone() for start, end in zip(
                    corner(words[member.name, place], wide), corner(member.at + 4 * place, wide)))
                pen.fill(ROSE if spoken else kit.PALETTE.cell)
                pen.rect(x, y, wide - 2, LINE - 2)
                spare = member.rows and place // 4 >= len(given)
                pen.fill(RED if spoken else GREY if spare else INK)
                if place == 0:
                    pen.rect(x, y, 2, LINE - 2)
                pen.text_style(kit.SANS, 11, font_weight=600)
                if place % 4 == 0:
                    pen.text(f"{member.name}[{place // 4}]" if member.rows else member.name, x + 8, y + 13)
                value, four = numbers[member.name, place]
                pen.text_align("right")
                pen.text(value, x + wide - 10, y + 13)
                pen.text_align("left")
                pen.text_style(kit.MONO, 11, font_weight=400)
                pen.fill(GREY)
                pen.text(four, x + 8, y + 26)

    return canvas(draw, height=TOP + rows * LINE)


def surfaces(time):
    """The four of them, and the brass at a level that moves with the clock."""
    def piece(name, body, caption, given):
        def made(**moved):
            return shader(body + GRAIN, **{**given, **moved})
        return kit.figure(
            kit.well(box(background=computed(lambda: made(level=sine(time(), 0.25, 0.8, period=7))) if "level" in given else made()),
                     height=180, padding=0, place="stretch"),
            label=name, code=f"{len(given)} uniforms, {handed(given)} bytes", caption=caption)
    return [piece(name, *stated) for name, stated in SURFACES.items()]


def said(program: str, width: int = 50) -> list[str]:
    """What the compiler says of a program: its sentence, the place it points at, and the last reason it gives."""
    told = refusal(program, **GIVEN).split("Shader ", 1)[1].split("\n\n\n")[0].splitlines()
    sentence, reasons = told[0].split("error: ", 1)[1].split(" (`")[0], [line for line in told if line.startswith("  = ")]
    pointed = [line[:line.rindex("^") + 1] if "^" in line else line for line in told[1:5] if line.strip(" │")]
    return [*wrap(sentence, width), *pointed, *(wrap(reasons[-1], width, subsequent_indent="    ") if reasons else ())]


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


@sketch(size=(1200, 1780), capture_at=16.5)
def slang_portable():
    time, stars = use_time(), cut_stars()
    of, beside = Asked(GIVEN), Asked({**GIVEN, "unread": (1, 2, 3, 4)})
    layouts = {order: of.layout(order) for order in permutations(GIVEN)}
    orders, names = list(layouts), len(of.types)
    first, more = of.held(orders[0]), beside.held(tuple(beside.uniforms))
    cycle = GLIDE + names * ASKING + REST

    def shown(step: float) -> tuple[str, ...]:
        """The order of a step of the sketch, far from the one before it."""
        return orders[int(max(0, step)) * 37 % len(orders)]

    order = computed(lambda: shown(time() // cycle))
    before, layout = computed(lambda: layouts[shown(time() // cycle - 1)]), computed(lambda: layouts[order()])
    gone = computed(lambda: ease("cubic-in-out")(min(1, time() % cycle / GLIDE)))
    place = computed(lambda: int((time() % cycle - GLIDE) // ASKING))
    asked = computed(lambda: layout().members[place()].name if 0 <= place() < names else None)
    question = computed(lambda: layout().members[min(max(place(), 0), names - 1)])
    sizes = sorted(Counter(each.size for each in layouts.values()).items())

    alike = signal(())

    @use_frame(time_step=0.1)
    def read_another(frame: Frame):
        """Gives the values in one order more, and has every bit of them read by its name."""
        tried = len(alike.peek())
        if tried < len(orders):
            alike.set((*alike.peek(), of.held(orders[tried]) == first))

    deepest = max(each.holes for each in layouts.values())
    marks = computed(lambda: [
        (RED if each == order() else INK if index < len(alike()) else HAIR, 0.1 + 0.9 * layouts[each].holes / deepest)
        for index, each in enumerate(orders)])

    return kit.stage(
        kit.columns(
            kit.section(
                "Declare the program",
                kit.figure(kit.well(program(asked), place="start", padding=14),
                           code="shader(COVER, stars, turn=…, tint=…, …)"),
                kit.well(box(background=computed(lambda: shader(COVER, stars, **{name: GIVEN[name] for name in order()})),
                             width=430, height=120), height=140, padding=10),
                index=1),
            kit.section(
                "Ask where everything is",
                kit.table(computed(lambda: [
                    (member.name, member.type, member.at, member.size, member.size // member.rows if member.rows else "")
                    for member in layout().members]),
                    heads=("in the order given", "its type", "at byte", "bytes", "a row"), left=[1],
                    grid_template_columns="150px 1fr 70px 60px 60px",
                    marked=computed(lambda: place() if asked() else None)),
                kit.figure(kit.well(
                    text(computed(lambda: "\n".join(wrap(question().asked, 86, subsequent_indent="    "))), classes="code", white_space="pre"),
                    text(computed(lambda: question().said), classes="code", color=RED),
                    place="start", padding=14, height=110, gap=10),
                    caption="What was asked, and the compiler’s own words. A struct may begin only at a multiple of 16. "
                            "Where the members end at one, a number of four bytes is put before it."),
                index=2),
            spans=(5, 7)),
        kit.columns(
            kit.section("Write one draw", kit.figure(
                buffer_map(sizes[-1][0] // 16, before, layout, gone, asked, of.numbers(orders[0])),
                caption="In grey, the room a list has for rows that were not given. Hatched, bytes that hold nothing."),
                index=3, note="Each number over its four bytes, read by the program under its name."),
            kit.section(
                "Bytes handed over",
                kit.numeral(computed(lambda: layout().size),
                            caption=computed(lambda: f"of which {layout().holes} are holes in this order")),
                kit.figure(kit.strip(marks, height=70),
                           label=computed(lambda: f"{sum(alike())} of {len(orders)} orders, every bit alike"),
                           caption="One mark an order, as high as the bytes it leaves empty."),
                kit.table([(f"{size} bytes", many) for size, many in sizes], heads=("handed over", "in so many orders"),
                          marked=computed(lambda: [size for size, _ in sizes].index(layout().size))),
                kit.table([("unread=(1, 2, 3, 4)", f"{handed(beside.uniforms) - handed(GIVEN)} bytes more",
                            "every bit alike" if more.startswith(first) else "not alike")],
                          heads=("one that no program reads", "it takes", "and leaves the rest"))),
            spans=(8, 4)),
        kit.section("One function is a surface", kit.comparison(surfaces(time)), index=4,
                    note="The library writes all the rest of the program round it.", code="shader(STONE + GRAIN, …)"),
        kit.section("A refusal is the compiler’s own", kit.comparison(
            kit.figure(kit.well(kit.listing(*said(program), font_size=11), place="start", padding=14, height=124),
                       label=name, caption=caption)
            for name, program, caption in REFUSED), index=5),
        title="The compiler defines the layout",
        subtitle="A program has its numbers by name. The byte each lies at is asked of the compiler, and nobody keeps a list.",
        footer="Edit the program or the values, and the rest is asked again.",
        stylesheet=kit.STYLESHEET,
    )
