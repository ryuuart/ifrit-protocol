"""Japanese columns that part round a shape in their way, and columns that are cut short and end in a marker.

A shape in the way of a passage is stated once, by its outline. That is what
is filled, and that is what the columns give up: each one it crosses has a head
above it and a foot beneath. Pale red is the room no character took. It is found
by reading the columns as they were set, so it knows no shape and holds for any.
The same star is then taken out as its outline and as its box, and the same
disc keeps one side, both or neither, stands nearer and farther, grows until
columns have nothing left, and stands in the way of lines that run across.

Under that are columns of one length that have more to say than they have room
for. The marker, in red, is set as what it cut was set: upright after Japanese,
and turned with a Latin column.

Nothing moves, and every number is counted from what was set.

EDIT THESE FIRST
  LEAD: the size of the large passage, how many columns wide it is and how many ems deep.
  STANDING: what stands in it, a call each: the silhouette, how large it is and where it is, in ems. One more is one more shape.
    Any path is a silhouette: shapes.sector(inner_radius=0.7), shapes.blob(3), glyph("心").
    Any call takes wrap_flow="start", shape_margin="1em" or shape_outside="margin-box" too.
  SILHOUETTES, SIDES, STANDOFFS, SIZES, MODES: what is tried in each row of small specimens.
  CUTS, LENGTH: the columns that are cut, by their words and by text_overflow, max_lines or text_orientation; and how long they are.
  PASSAGE, FACE, PITCH: the words, their face, and how far one column stands from the next, in ems.
"""

from itertools import groupby, pairwise
from typing import NamedTuple

from sigil import Graphics, kit, on_mount, shapes, sketch
from sigil.elements import Element, Placed, box, canvas, paint, text
from sigil.signals import computed, signal
from sigil.text import TextLayout, layout

PASSAGE = (
    "縦組みの文章が障害物に出会うと、その列は頭と足に分かれる。文字は列の心に沿って落ちてゆき、形に触れる手前で止まり、"
    "形を過ぎたところからまた続いてゆく。除かれるのは箱ではなく形そのものだから、丸の四隅にも星の切れ込みにも字は入り込む。"
    "列は右から左へ進み、上と下に分かれたまま、次の列へと組み上がってゆく。行に対して働くものは、四分の一だけ回した列に対しても"
    "同じように働く。"
)
FACE = "'Hiragino Mincho ProN', 'Yu Mincho', 'Noto Serif CJK JP', serif"
PITCH = 1.5
CELL, INK, RED, ROSE, GREY = (getattr(kit.PALETTE, name) for name in ("cell", "figure", "warm", "rose", "ash"))


def glyph(character: str):
    """The outline of a character, to stand in the way of others."""
    return layout(character, font_family=FACE, font_size=100, font_weight=600).outline()


# What stands in the way, and the words it stands in.

def obstacle(silhouette, size: float, left: float,
             top: float, color=RED, **declared) -> Element:
    """A shape the columns part round. Its outline is stated once, and is both filled and taken out of them."""
    stated = {"wrap_flow": "both", "shape_margin": "0.5em",
              "shape_outside": "border-box"} | declared
    return box(border_shape=silhouette, background=color,
               width=f"{size}em", height=f"{size}em",
               left=f"{left}em", top=f"{top}em",
               position="absolute", **stated)


def block(em: float, columns: int, depth: int, *obstacles: Element, steps=(), clipped=True, **declared):
    """The passage in columns so many ems deep with the shapes that stand in it, and the passage by itself."""
    room = {"width": em * PITCH * columns, "height": em * depth}
    words = text(PASSAGE, font_family=FACE, lang="ja", line_height=PITCH, paint=[left_empty, *steps, inked],
                 **{"writing_mode": "vertical-rl"} | room | declared)
    return box(words, *obstacles, position="relative", font_size=em, overflow="hidden" if clipped else "visible", **room), words


LEAD = 32, 17, 16
STANDING = [
    lambda: obstacle(shapes.circle(), 8, 5.5, 3),
    lambda: obstacle(shapes.star(6), 5, 0, 10.5, INK),
]
SILHOUETTES = {
    "A ring": (lambda: shapes.sector(inner_radius=0.7), "Columns go on within it."),
    "A blob": (lambda: shapes.blob(3), "No side of it is straight."),
    "A triangle": (lambda: shapes.regular_polygon(3), "The heads go down its slopes."),
    "A character": (lambda: glyph("心"), "Columns go in between its strokes."),
}
SIDES = {"both": "Head and foot", "start": "The head alone", "end": "The foot alone", "clear": "Neither"}
STANDOFFS = {"0em": "Up to its edge", "1.5em": "Well clear"}
SIZES = 5, 8, 11
MODES = {"vertical-rl": "Columns, from the right", "vertical-lr": "Columns, from the left", "horizontal-tb": "Lines"}

JAPANESE = dict(content="一行に収まらぬときは末に印を置き、続きは次の頁へ送る", font_family=FACE, font_size=20, lang="ja")
LATIN = dict(content="a Latin column turns a quarter turn and so does the marker that cuts it", font_family=kit.SANS, font_size=17)
CUTS = [
    ("Unmarked", "It stops.", JAPANESE, dict(text_overflow="clip")),
    ("Marked", "Dots, one below another.", JAPANESE, dict(text_overflow="ellipsis")),
    ("In words", "Their brackets lie across.", JAPANESE, dict(text_overflow="（続く）")),
    ("Two columns", "At the foot of the last.", JAPANESE, dict(text_overflow="ellipsis", max_lines=2)),
    ("On its side", "Dots turned with it.", LATIN, dict(text_overflow="ellipsis")),
    ("Upright", "Dots stood up with it.", LATIN, dict(text_overflow="ellipsis", text_orientation="upright")),
]
LENGTH = 180


# What is read from the columns as they were set. A line that runs across is read as a column is.

class Column(NamedTuple):
    """A column: how far across the page it is, where its pieces start and end, how many characters each has, and where none is."""

    across: float
    pieces: list[tuple[float, float]]
    counts: list[int]
    gaps: list[tuple[float, float]]


def columns_of(made: TextLayout, em: float, length: float) -> list[Column]:
    """Every column in turn, those with no character in them among them."""
    found, pitch = [], PITCH * em
    for across, lines in groupby(made.lines, lambda line: line.left if made.vertical else line.top):
        lines = list(lines)
        while found and abs(across - found[-1].across) > 1.5 * pitch:
            step = pitch if across > found[-1].across else -pitch
            found.append(Column(found[-1].across + step, [], [], [(0, length)]))
        pieces = [(line.top, line.bottom) if made.vertical else (line.left, line.left + line.width) for line in lines]
        gaps = [(before, after) for (_, before), (after, _) in pairwise([(0, 0), *pieces]) if after - before > 0.01]
        # A column ends up to two ems short by itself, where the next character may not start one; and the last where the words do.
        if length - pieces[-1][1] > 2.2 * em and lines[-1] is not made.lines[-1]:
            gaps.append((pieces[-1][1], length))
        found.append(Column(across, pieces, [line.end - line.start for line in lines], gaps))
    return found


def seen(words: Element) -> tuple[list[Column], float, float]:
    """The columns that a text has room for where it stands, with its em and how long a column may be."""
    em, inner = words.computed_style.font_size, words.place.inner
    length, across = (inner.height, inner.width) if words.text.vertical else (inner.width, inner.height)
    return columns_of(words.text, em, length)[:round(across / em / PITCH)], em, length


def empty(column: Column) -> float:
    return sum(end - start for start, end in column.gaps)


# What is painted by it.

def origin(placed: Placed) -> float:
    """How far in the layout starts: columns that stack from the right end at the right of their room."""
    lines = placed.text.lines
    return placed.inner.width - placed.text.width if placed.text.vertical and lines[0].left >= lines[-1].left else 0


def left_empty(pen: Graphics, placed: Placed):
    """The room no character took, in pale red."""
    made, em = placed.text, placed.inherited["font_size"]
    pen.no_stroke()
    pen.fill(ROSE)
    pen.translate(origin(placed), 0)
    wide = PITCH * em - 2
    for column in columns_of(made, em, placed.inner.height if made.vertical else placed.inner.width):
        for start, end in column.gaps:
            pen.rect(*((column.across + 1, start, wide, end - start) if made.vertical else
                       (start, column.across + 1, end - start, wide)))


def inked(pen: Graphics, placed: Placed):
    """The words, and in red what they are cut by."""
    made, cut_at = placed.text, placed.text.overflow_start
    pen.glyphs(made, [made.rest(glyph)._replace(fill=RED if cut_at is not None and glyph.character >= cut_at else None)
                      for glyph in made.glyphs], origin(placed), 0)


def counted(pen: Graphics, placed: Placed):
    """Under each column, or before each line, how many characters each piece of it has."""
    made, em, inner = placed.text, placed.inherited["font_size"], placed.inner
    pen.translate(origin(placed), 0)
    pen.text_align("center")
    for column in columns_of(made, em, inner.height if made.vertical else inner.width):
        parted = len(column.pieces) > 1
        pen.text_style(kit.SANS, 12, font_weight=700 if parted else 400)
        pen.fill(RED if parted else GREY)
        middle = column.across + PITCH * em / 2
        pen.text(" + ".join(map(str, column.counts)), *((middle, inner.height + 26) if made.vertical else (-22, middle + 4)))


# The pieces of the sheet.

def called(**declared) -> str:
    return ",\n".join(f'{name}="{value}"' if isinstance(value, str) else f"{name}={value}" for name, value in declared.items())


def specimen(label: str, code: str, shown: tuple[Element, Element], height: float, remark: str = ""):
    """The passage round what stands in it, over what is counted there; and how many characters and empty ems each column has."""
    held, words = shown
    counts, said = signal([(0, 0.0)]), signal("")

    @on_mount
    def count():
        columns, em, _ = seen(words)
        counts.set([(sum(column.counts), empty(column) / em) for column in columns])
        parted, bare = sum(len(column.pieces) > 1 for column in columns), sum(not column.pieces for column in columns)
        characters, ems = map(sum, zip(*counts()))
        found = remark or f"{parted} of {len(columns)} parted{f', {bare} bare' if bare else ''}."
        said.set(f"{found}\n{characters} characters, {ems:.0f} ems empty.")

    return kit.figure(kit.well(held, height=height, padding=0), label=label, code=code, caption=said), counts


def small(label: str, code: str, *obstacles: Element, **declared) -> Element:
    return specimen(label, code, block(15, 8, 12, *obstacles, **declared), 208)[0]


def on_their_sides(words: Element, columns: int) -> Element:
    """Each column with its head at the left: its pieces in ink, what is empty in pale red, and how many ems that is."""
    found = signal(([], 1, 1))
    on_mount(lambda: found.set(seen(words)))

    def draw(pen: Graphics):
        standing, em, length = found()
        step, scale = pen.height / (columns + 1), (pen.width - 60) / length
        high = step - 7
        pen.no_stroke()
        pen.text_style(kit.SANS, 11)
        pen.fill(GREY)
        pen.text("column", 0, 10)
        pen.text_align("right")
        pen.text("ems empty", pen.width, 10)
        for number, column in enumerate(standing, 1):
            pen.translate(0, step)
            pen.fill(RED if column.gaps else GREY)
            pen.text(f"{number}", 13, high - 2)
            pen.text(f"{empty(column) / em:.1f}", pen.width, high - 2)
            for color, spans in (CELL, [(0, length)]), (ROSE, column.gaps), (INK, column.pieces):
                pen.fill(color)
                for start, end in spans:
                    pen.rect(24 + start * scale, 0, (end - start) * scale, high)

    return canvas(draw, height=22 * (columns + 1))


def cut(content: str, **declared) -> Element:
    """Words with no more room than LENGTH, and a heavy line where it ends."""
    def end(pen: Graphics, placed: Placed):
        width, height = placed.place[2:4]
        pen.no_stroke()
        pen.fill(INK)
        pen.rect(*((0, height, width, 2) if placed.text.vertical else (width, 0, 2, height)))

    stated = {"writing_mode": "vertical-rl", "max_lines": 1, "line_height": PITCH, "paint": [end, inked]} | declared
    return text(content, **{"height" if "vertical" in stated["writing_mode"] else "width": LENGTH}, **stated)


def characters_set(*texts: Element):
    """How many characters of each text are set before what cuts it, in words."""
    said = signal("")
    on_mount(lambda: said.set(" and ".join(
        f"{words.text.overflow_start or len(words.content)} of {len(words.content)}" for words in texts) + " set."))
    return said


def cut_short(label: str, remark: str, setting: dict, declared: dict) -> Element:
    words = cut(**setting, **declared)
    said = characters_set(words)
    others = {name: value for name, value in declared.items() if name != "text_overflow"}
    return kit.figure(kit.well(words, height=236), label=label, caption=computed(lambda: f"{remark}\n{said()}"),
                      code=f'"{declared["text_overflow"]}"\n{called(**others)}')


@sketch(size=(1440, 2796), pixel_ratio=2, capture_at=0.05)
def mawarikomi():
    lead, words = block(*LEAD, *(standing() for standing in STANDING), steps=[counted], clipped=False)

    def star(shape_outside: str):
        return specimen(f"Its {'outline' if shape_outside == 'border-box' else 'box'}", called(shape_outside=shape_outside),
                        block(20, 14, 15, obstacle(shapes.star(6), 12, 4.5, 1.5, shape_outside=shape_outside)), 340)

    def disc(size=6, **declared) -> Element:
        return obstacle(shapes.circle(), size, 6 - size / 2, 6 - size / 2, **declared)

    (outline, by_outline), (boxed, by_box) = star("border-box"), star("margin-box")
    ways = {"outline": by_outline, "box": by_box}

    def total(name: str, at: int) -> float:
        return sum(column[at] for column in ways[name]())

    across = [cut(**setting, writing_mode="horizontal-tb", text_overflow="ellipsis") for setting in (JAPANESE, LATIN)]
    both, meeting = block(15, 8, 12, disc(), max_lines=6, text_overflow="ellipsis")
    pieces = signal("")
    on_mount(lambda: pieces.set(f"Each head and each foot counts: {len(meeting.text.lines)} pieces, of {len(seen(meeting)[0])} columns."))

    return kit.stage(
        kit.columns(
            kit.section("The column parts", kit.well(lead, height=590, padding=(0, 0, 22)), index=1,
                        note="Read down, from the right. Pale red is room that no character took."),
            kit.section("Each column, on its side", on_their_sides(words, LEAD[1]),
                        kit.listing(kit.source(obstacle), marked=("border_shape", "wrap_flow", "shape_outside"), font_size=12)),
            spans=(8, 4)),
        kit.columns(
            kit.section("Its outline, or its box", kit.comparison(outline, boxed), index=2,
                        note="One star, one passage and one word changed.", code="shape_outside=…"),
            kit.section("What the notches hold", kit.numeral(
                computed(lambda: f"{total('outline', 0) - total('box', 0):+}"), caption="characters more, by the outline",
                aside=kit.table([(name, *(computed(lambda name=name, at=at: f"{total(name, at):.0f}") for at in (0, 1))) for name in ways],
                                heads=("", "characters", "ems empty"))),
                kit.figure(kit.chart(computed(lambda: {name: {place: held for place, (held, _) in enumerate(counts(), 1)}
                                                       for name, counts in ways.items()}), marked="outline", height=150),
                           caption="Characters in each column, from the first.")),
            spans=(8, 4)),
        kit.section("Any silhouette", kit.comparison(
            specimen(label, f"border_shape={kit.source(silhouette)}", block(16, 13, 13, obstacle(silhouette(), 10, 4.75, 1.5)), 240, remark)[0]
            for label, (silhouette, remark) in SILHOUETTES.items()), index=3, note="Stated once, for what is filled and what is taken out."),
        kit.columns(
            kit.section("Which side is kept", kit.comparison(
                small(label, called(wrap_flow=side), disc(wrap_flow=side)) for side, label in SIDES.items()), index=4),
            kit.section("How near they come", kit.comparison(
                small(label, called(shape_margin=near), disc(shape_margin=near)) for near, label in STANDOFFS.items()), index=5),
            spans=(8, 4)),
        kit.columns(
            kit.section("How large it is", kit.comparison(
                small(f"{size} ems", called(width=f"{size}em"), disc(size)) for size in SIZES), index=6,
                note="Columns 12 ems deep."),
            kit.section("Which way the words run", kit.comparison(
                small(label, called(writing_mode=mode), disc(), writing_mode=mode) for mode, label in MODES.items()), index=7)),
        kit.columns(
            kit.section("The column stops", kit.comparison((cut_short(*setting) for setting in CUTS),
                                                           grid_template_columns="repeat(5, 1fr) 176px"), index=8,
                        note="The heavy line is the end of the room.", code="max_lines=1, text_overflow=…"),
            kit.section("Turned, and round a shape", kit.comparison(
                kit.figure(kit.well(*across, gap=24, height=236, padding=0), label="Lines, in the same room",
                           code=called(writing_mode="horizontal-tb"), caption=characters_set(*across)),
                kit.figure(kit.well(both, height=236, padding=0), label="Cut at a head", code=called(max_lines=6), caption=pieces)), index=9),
            spans=(8, 4)),
        title="A column parts, and stops",
        subtitle="A shape in the way of a Japanese column leaves it a head and a foot. A column with no room left is cut, "
                 "and marked in its own script.",
        footer="回り込み, mawarikomi, is type that runs in round what stands in its way.",
        stylesheet=kit.STYLESHEET)
