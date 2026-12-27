"""What stands in the way of columns: a shape stated once, which is what is filled and what the columns give up."""

from itertools import groupby, pairwise
from typing import NamedTuple

from japanese_page.figure import cat
from japanese_page.squares import DOWN, FACE, HAIR, INK, RED, ROSE, called, tall
from sigil import Graphics, kit, on_mount, shapes
from sigil.elements import Element, Placed, box, canvas, column, text
from sigil.signals import computed, signal
from sigil.text import Flow, TextLayout, layout

# Another cat of the same book, the black one of the rickshaw man's, as the narrator first sees him asleep in the sun.
PASSAGE = (
    "彼は純粋の黒猫である。わずかに午を過ぎたる太陽は、透明なる光線を彼の皮膚の上に抛げかけて、きらきらする柔毛の間より"
    "眼に見えぬ炎でも燃え出ずるように思われた。彼は猫中の大王とも云うべきほどの偉大なる体格を有している。"
    "吾輩の倍はたしかにある。吾輩は嘆賞の念と、好奇の心に前後を忘れて彼の前に佇立して余念もなく眺めていると、"
    "静かなる小春の風が、杉垣の上から出たる梧桐の枝を軽く誘ってばらばらと二三枚の葉が枯菊の茂みに落ちた。"
)
PITCH = 1.5

# What stands in the way in each row, and what is changed in each column.
SILHOUETTES = {
    "a cat": cat,
    "a ring": lambda: shapes.sector(inner_radius=0.7),
    "心": lambda: layout("心", font_family=FACE, font_size=100, font_weight=600).outline(),
    "a star": lambda: shapes.star(6),
}
WAYS = [
    ("both", {}, {}), ("start", dict(wrap_flow="start"), {}), ("end", dict(wrap_flow="end"), {}), ("clear", dict(wrap_flow="clear"), {}),
    ("margin 0", dict(shape_margin="0em"), {}), ("margin 1.5em", dict(shape_margin="1.5em"), {}),
    ("vertical-lr", {}, dict(writing_mode="vertical-lr")), ("horizontal-tb", {}, dict(writing_mode="horizontal-tb")),
]
SIZES = 5, 8, 11


def obstacle(silhouette, size, left, top, color=RED,
             **declared) -> Element:
    """A shape the columns part round. Its outline is stated once, and is both filled and taken out of them."""
    stated = {"wrap_flow": "both",
              "shape_margin": "0.5em",
              "shape_outside": "border-box"} | declared
    return box(border_shape=silhouette,
               background=color, position="absolute",
               width=f"{size}em", height=f"{size}em",
               left=f"{left}em", top=f"{top}em",
               **stated)


def block(em: float, columns: int, depth: int, *obstacles: Element, **declared) -> tuple[Element, Element]:
    """The passage in columns so many ems deep with the shapes that stand in it, and the passage by itself."""
    room = {"width": em * PITCH * columns, "height": em * depth}
    words = text(PASSAGE, font_family=FACE, lang="ja", line_height=PITCH, paint=[left_empty, inked], **{"writing_mode": DOWN} | room | declared)
    return box(words, *obstacles, position="relative", font_size=em, overflow="hidden", **room), words


class Column(NamedTuple):
    """A column as it was set, or a line where they run across: where it is, how many characters each piece has, and where none is."""

    across: float
    counts: list[int]
    gaps: list[tuple[float, float]]


def columns_of(made: TextLayout, em: float, length: float) -> list[Column]:
    """Every column in turn, those with no character in them among them."""
    found, pitch = [], PITCH * em
    for across, lines in groupby(made.lines, lambda line: line.left if made.vertical else line.top):
        lines = list(lines)
        while found and abs(across - found[-1].across) > 1.5 * pitch:
            step = pitch if across > found[-1].across else -pitch
            found.append(Column(found[-1].across + step, [], [(0, length)]))
        pieces = [(line.top, line.bottom) if made.vertical else (line.left, line.left + line.width) for line in lines]
        gaps = [(before, after) for (_, before), (after, _) in pairwise([(0, 0), *pieces]) if after - before > 0.01]
        # Past the last word nothing was wanted.
        if length - pieces[-1][1] > 0.01 and lines[-1] is not made.lines[-1]:
            gaps.append((pieces[-1][1], length))
        found.append(Column(across, [line.end - line.start for line in lines], gaps))
    return found


def seen(words: Element) -> list[Column]:
    """The columns that a text has room for where it stands."""
    em, inner = words.computed_style.font_size, words.place.inner
    length, across = (inner.height, inner.width) if words.text.vertical else (inner.width, inner.height)
    return columns_of(words.text, em, length)[:round(across / em / PITCH)]


def origin(placed: Placed) -> float:
    """How far in the layout starts: columns that stack from the right end at the right of their room."""
    lines = placed.text.lines
    return placed.inner.width - placed.text.width if placed.text.vertical and lines[0].left >= lines[-1].left else 0


def left_empty(pen: Graphics, placed: Placed):
    """The room no character took, in pale red: found from what was set, so it knows no shape and holds for any."""
    made, em = placed.text, placed.inherited["font_size"]
    pen.no_stroke()
    pen.fill(ROSE)
    pen.translate(origin(placed), 0)
    wide = PITCH * em - 1.5
    for each in columns_of(made, em, placed.inner.height if made.vertical else placed.inner.width):
        for start, end in each.gaps:
            pen.rect(*((each.across + 0.75, start, wide, end - start) if made.vertical else (start, each.across + 0.75, end - start, wide)))


def inked(pen: Graphics, placed: Placed):
    """The words, and in red what they are cut by."""
    made, at = placed.text, placed.text.overflow_start
    pen.glyphs(made, [made.rest(glyph)._replace(fill=RED if at is not None and glyph.character >= at else None) for glyph in made.glyphs],
               origin(placed), 0)


def held(words: Element):
    """How many characters stand in each column of a text, once it has been laid out."""
    counts = signal([0])
    on_mount(lambda: counts.set([sum(each.counts) for each in seen(words)]))
    return counts


def crossing():
    """Four shapes by eight ways of parting: how many characters are set round each."""
    # An element stands on whole units, and an em of so many puts the shape's edges there: at other sizes it may be moved
    # by a part of one, and part a column more on one side than on the other.
    em, columns, depth, size = 26 / 3, 9, 12, 7.5

    def cell(silhouette, stated: dict, declared: dict) -> Element:
        shown, words = block(em, columns, depth, obstacle(silhouette(), size, (columns * PITCH - size) / 2, (depth - size) / 2, INK, **stated), **declared)
        counts = held(words)
        return column([shown, text(computed(lambda: f"{sum(counts())} set"), classes="caption", font_size=11)], gap=5)
    rows = [(name, *(cell(silhouette, stated, declared) for _, stated, declared in WAYS)) for name, silhouette in SILHOUETTES.items()]
    return kit.section("Four shapes, eight ways", kit.table(rows, heads=("", *(name for name, *_ in WAYS)), left=range(1, 9),
                                                            grid_template_columns="56px repeat(8, minmax(0px, 1fr))"),
                       note="Pale red is room that no character took. Start, end and clear go by the box of a shape, and keep no margin.",
                       code="wrap_flow=…  shape_margin=…  writing_mode=…", minor=True)


def outline_or_box():
    def shown(outside: str):
        return block(12, 14, 15, obstacle(cat(), 12.4, 4.2, 1.6, INK, shape_outside=outside))
    outlines, boxes = shown("border-box"), shown("margin-box")
    counts = {"outline": held(outlines[1]), "box": held(boxes[1])}
    return kit.section(
        "Its outline, or its box",
        kit.columns(
            *(kit.figure(kit.well(each, height=12 * 15 + 30, padding=0), label=f"Its {name}", code=f'shape_outside="{outside}"',
                         caption=computed(lambda name=name: f"{sum(counts[name]())} characters in {len(counts[name]())} columns."))
              for (each, _), name, outside in ((outlines, "outline", "border-box"), (boxes, "box", "margin-box"))),
            kit.figure(kit.chart(computed(lambda: {name: dict(enumerate(count(), 1)) for name, count in counts.items()}), marked="outline", height=12 * 15 + 30),
                       label="Characters in each column", caption=computed(lambda: f"{sum(counts['outline']()) - sum(counts['box']())} more, by the outline.")),
            kit.figure(kit.well(kit.listing(kit.source(obstacle), marked=("border_shape", "wrap_flow", "shape_outside"), font_size=9.5), height=12 * 15 + 30, padding=0),
                       label="Stated once", caption="For what is filled, and for what the columns give up."),
            spans=(3, 3, 3, 3)),
        code="border_shape=cat()", minor=True)


def small(label: str, code: str, *obstacles: Element, said=None, **declared) -> Element:
    shown, words = block(11, 8, 12, *obstacles, **declared)
    counts = held(words)
    return kit.figure(kit.well(shown, height=160, padding=0), label=label, code=code, caption=said(words) if said else computed(
        lambda: f"{sum(counts())} characters, {sum(not count for count in counts())} columns bare."))


def pieces(words: Element):
    """How many pieces a text was cut after, for a head and a foot each count."""
    said = signal("")
    on_mount(lambda: said.set(f"{len(words.text.lines)} pieces, of {len(seen(words))} columns."))
    return said


def sizes():
    def standing(size: float):
        return obstacle(cat(), size, 6 - size / 2, 6 - size / 2, INK)
    return kit.section(
        "How large it is",
        kit.comparison([*(small(f"{size} ems", f"size={size}", standing(size)) for size in SIZES),
                        small("Cut", called(max_lines=9), standing(6), said=pieces, max_lines=9, text_overflow="ellipsis")]),
        note="Columns are twelve ems deep. Each head and each foot is a piece.", minor=True)


def beneath():
    def floated(label: str, code: str, **declared):
        words = text(PASSAGE[:45], font_family=FACE, font_size=11.5, lang="ja", line_height=PITCH, writing_mode=DOWN, height=136)
        return kit.figure(kit.well(box(box(float="right", width=76, height=76, background=INK, **declared), words, width=136, height=136),
                                   height=160, padding=0), label=label, code=code)
    return kit.section(
        "Beneath a float", kit.comparison(
            floated("Under its box", 'float="right"'),
            floated("Under its slope", "polygon(…)", border_shape=shapes.polygon([(0, 0), (76, 0), (76, 76)]), shape_outside="polygon(0 0, 100% 0, 100% 100%)")),
        minor=True)


def flows():
    """The same without elements: a flow with a shape taken out of it, and one of two tiers."""
    em, width, height = 11, 132, 136
    figure = cat(72, 34, 26)
    around = Flow(width, height, writing_mode=DOWN).exclude(figure, 6)
    two = Flow.columns(2, width, height, 2 * em, writing_mode=DOWN)

    def shown(label: str, code: str, flow: Flow, words: str, under):
        made = tall(words, em, flow=flow)

        def draw(pen: Graphics):
            under(pen)
            pen.no_stroke()
            pen.fill(INK)
            pen.text(made, 0, 0)
        return kit.figure(kit.well(canvas(draw, width=width, height=height), height=160, padding=0), label=label, code=code)

    def filled(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        pen.path(figure)

    def parted(pen: Graphics):
        pen.stroke(HAIR)
        pen.line(0, height / 2, width, height / 2)
    return kit.section("Without elements", kit.comparison(shown("A shape taken out", ".exclude(cat, 6)", around, PASSAGE[:45], filled),
                                                         shown("Two tiers", "Flow.columns(2, …)", two, PASSAGE[:70], parted)), minor=True)


def section():
    return kit.section(
        "What stands in the way",
        crossing(), outline_or_box(),
        kit.columns(sizes(), beneath(), flows(), spans=(6, 3, 3)),
        index=7, note="Each column it crosses has a head above it and a foot beneath. The words are of the book's other cat, the black one.")
