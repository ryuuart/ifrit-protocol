"""Ways to open: five letters, each let into its lines by every rule there is, and how large such a letter is."""

from functools import cache
from math import ceil, cos, pi, sin
from operator import eq

from page_makeup.passages import PASSAGES
from page_makeup.spread import FACE, GREY, GROUND, INK, RED
from sigil import Graphics, Path, Transform, kit, on_mount, paths, shapes, use_frame
from sigil.elements import Element, box, canvas, rule, span, text
from sigil.motion import keyframes
from sigil.signals import computed, signal
from sigil.text import hyphenate, layout

SIZE, LEADING, MEASURE, LINES = 13, 17, 228, 6
#: What opens each passage. The last of them is a speech, whose mark opens it with the letter.
LETTERS = {"A": PASSAGES["cetology"][0], "L": PASSAGES["L"][0], "T": PASSAGES["T"][0], "W": PASSAGES["W"][0], "\u201cT": PASSAGES["\u201cT"][0]}

CAPITAL = layout("H", font_family=FACE, font_size=1000).outline().bounds()[3] / 1000          # how high one is, as a share of the size
ENLARGED, LEAD, TIMES = 15, 20, 3.4                                     # the type of the measured letter, and how many times as large it is drawn
TALL = keyframes([(0, 3), (5, 3), (6.2, 4), (11, 4), (12.2, 2.5), (17, 2.5), (18.2, 2), (23, 2), (24, 3)], easing="ease-in-out")
ROUND, EACH = 24.0, 6.0

STYLESHEET = [
    rule(".opening", font_family=FACE, font_size=SIZE, line_height=f"{LEADING}px", lang="en-US"),
    rule(".starts", font_family=kit.SANS, font_size=11, font_variant_numeric="tabular-nums", color=GREY),
]


def cell(letter: str, copy: str, rise: float = 0, **said) -> Element:
    """A passage opened by its letter, with a mark where each of the lines beside it begins."""
    initial = {"initial_letter": said.pop("initial_letter"), "letter_spacing": 3}
    passage = text(span(copy[:len(letter)], **initial), hyphenate(copy[len(letter):]), classes="opening", width=MEASURE, height=LINES * LEADING, column_count=1,
                   text_overflow="ellipsis", **said)
    return marked(passage, passage, rise)


def marked(passage: Element, shown: Element, rise: float = 0, live: bool = False, beside: int = 3) -> Element:
    """An opening in its well with a red mark at the start of each line beside the letter, and under it how far in they begin."""
    starts = signal([], equals=eq)

    def look(*_):
        corner = field.to_local(*passage.to_global(0, 0))
        starts.set([(corner[0] + line.left, corner[1] + line.baseline, line.left) for line in passage.text.lines[:beside + 1] if line.left > 1])
    if live:
        use_frame(look)
    else:
        on_mount(look)

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(RED)
        for x, y, _ in starts():
            pen.rect(x - 3, y - 10, 1.25, 12)
    field = kit.well(canvas(draw, position="absolute", inset=0, pointer_events="none"), shown, height=LINES * LEADING + 30, padding=(14, 12), place="start", position="relative")
    return box(field, text(computed(lambda: "   ".join(f"{left:.1f}" for _, _, left in starts()) or "0"), classes="starts"), gap=5)


def rose() -> tuple[Path, Path]:
    """The rose of a compass, eight points, and the half of each that lies in the dark."""
    dark = Path()
    for point in range(8):
        dark.extend(Path.polygon([(0, 0), (0, -1), (0.191, -0.462)]).transformed(Transform.rotate(point * pi / 4)))
    return shapes.star(8, inner_radius=0.5), dark


@cache
def ornaments() -> dict[str, tuple[Path, Path]]:
    """What a letter may stand in, from -1 to 1 either way: the outline of each, and what is tinted in it."""
    leaf = Path.from_svg("M 0.34 -0.34 C 0.38 -0.62 0.6 -0.78 0.8 -0.8 C 0.78 -0.6 0.62 -0.38 0.34 -0.34 Z")
    bud = Path.from_svg("M 0 -0.6 C 0.16 -0.68 0.14 -0.8 0 -0.86 C -0.14 -0.8 -0.16 -0.68 0 -0.6 Z")
    corners, beads, drops = Path(), Path(), Path()
    for quarter in range(4):
        corners.extend(leaf.transformed(Transform.rotate(quarter * pi / 2)))
        corners.extend(bud.transformed(Transform.rotate(quarter * pi / 2)))
        drops.extend(Path.polygon([(0, -0.88), (0.13, -0.72), (0, -0.56), (-0.13, -0.72)]).transformed(Transform.rotate(quarter * pi / 2)))
    for bead in range(18):
        beads.extend(Path.circle(0.77 * cos(bead * pi / 9), 0.77 * sin(bead * pi / 9), 0.075))
    shield = Path.from_svg("M -0.86 -0.92 L 0.86 -0.92 L 0.86 -0.1 C 0.86 0.46 0.46 0.8 0 1 C -0.46 0.8 -0.86 0.46 -0.86 -0.1 Z")
    rim = paths.subtract(shield.transformed((0.88, 0, 0, 0.88, 0, 0)), shield.transformed((0.78, 0, 0, 0.78, 0, 0)))
    return {"A factotum": (Path.rect(-0.94, -0.94, 1.88, 1.88), corners), "A roundel": (Path.circle(0, 0, 0.98), beads),
            "A lozenge": (Path.polygon([(0, -1), (1, 0), (0, 1), (-1, 0)]), drops), "A shield": (shield, rim), "A compass rose": rose()}


def ornament(name: str, time) -> Element:
    """The speech round an ornament that holds its letter. The rose turns, and the lines go into its notches as they come."""
    side, letter, copy = 76, "T", LETTERS["\u201cT"][1:]
    outline, tinted = ornaments()[name]
    turns = name == "A compass rose"
    turn = computed(lambda: (time() * 0.12) % (pi / 4) if turns else 0)

    def set_in(path: Path, size: float) -> Path:
        return path.transformed(Transform.translate(size / 2, size / 2) @ Transform.rotate(turn()) @ Transform.scale(size / 2))

    def edge():
        now = set_in(outline, side)
        return lambda width, height: now

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        pen.path(set_in(outline, side))
        pen.fill(kit.PALETTE.sky)
        pen.path(set_in(tinted, side))
        pen.fill(GROUND)
        pen.circle(side / 2, side / 2, 20)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1)
        pen.circle(side / 2, side / 2, 17.5)
    held = text(letter, font_family=FACE, font_size=26, line_height="26px", text_box_trim="trim-both", text_box_edge="cap alphabetic")
    block = box(canvas(draw, position="absolute", inset=0), held, position="relative", float="left", width=side, height=side, margin=(0, 9, 0, 0), display="flex", align_items="center",
                justify_content="center", border_shape=computed(edge), shape_outside="border-box", shape_margin=6)
    passage = text(hyphenate(copy[len(letter):]), classes="opening")
    # A float beside a text that has columns is not gone round by them, so what is too long is cut off by the box.
    return kit.figure(marked(passage, box(block, passage, width=MEASURE, height=LINES * LEADING, overflow="hidden"), live=turns, beside=4), label=name)


def crossing(time) -> Element:
    def row(name: str, note: str, **said) -> Element:
        return kit.section(name, kit.comparison(*(cell(letter, copy, **said) for letter, copy in LETTERS.items())), minor=True, gap=8, note=note)
    return kit.section(
        "Ways to open",
        row('initial_letter=3, initial_letter_wrap="none"', "Dropped: it stands on the third line. Each line begins past the widest of it", initial_letter=3, initial_letter_wrap="none"),
        row('initial_letter=3, initial_letter_wrap="first"', "The first line goes by the shape. An A and an L let it in, a T and a W are widest there", initial_letter=3, initial_letter_wrap="first"),
        row('initial_letter=3, initial_letter_wrap="all"', "All three do. Now the T and the W let in the lines under their arms", initial_letter=3, initial_letter_wrap="all"),
        row('initial_letter="4 3", initial_letter_wrap="first"', "Sunk: four lines tall and standing on the third, so it rises one over the first", initial_letter="4 3", initial_letter_wrap="first"),
        row('initial_letter="3 raise", initial_letter_wrap="first"', "Raised: it stands on the first line, and the room over the others is the price", initial_letter="3 raise", initial_letter_wrap="first"),
        kit.section("An ornament with its letter", kit.comparison(*(ornament(name, time) for name in ornaments())), minor=True, gap=8,
                    note="A float, and five outlines of it. The speech again: before an ornament printers leave out its mark. The letter and the rest of its word are two texts"),
        index=6, note="A red mark is where a line begins, and under each opening is how far in, in px. The mark of a speech is as large as its letter, and no word makes it less",
        code='span("A", initial_letter=3)')


def upright(pen, across, top, bottom, said, ink):
    """A length from one line to another, ticked at both, with its number beside it."""
    pen.no_stroke()
    pen.fill(ink)
    pen.rect(across, top, 1, bottom - top)
    pen.rect(across - 4, top, 9, 1)
    pen.rect(across - 4, bottom, 9, 1)
    pen.text(said, across + 9, (top + bottom) / 2 + 4)


def measured(time) -> Element:
    """The letter enlarged on the lines it is set out by, and the sum that gives its size."""
    left, first, measure = 60, 78, 206
    right = left + measure * TIMES
    kind = {"font_family": FACE, "font_size": ENLARGED, "line_height": f"{LEAD}px"}
    copies = [LETTERS[letter] for letter in "ALTW"]
    copy = computed(lambda: copies[int((time() + EACH / 2) / EACH) % len(copies)])
    lines = computed(lambda: round(TALL(time() % ROUND), 3))
    foot, tall = computed(lambda: ceil(lines())), computed(lambda: (lines() - 1) * LEAD + CAPITAL * ENLARGED)

    # A letter that grows stands on the line it is to stand on, and reaches up until its head is as high as a capital.
    setting = computed(lambda: layout(
        copy(), width=measure, max_lines=4, initial_letter_wrap="all", **kind,
        spans=[(0, 1, dict(initial_letter=f"{lines()} {foot()}", letter_spacing=3))]))

    def draw(pen: Graphics):
        levels = [first + line * LEAD * TIMES for line in range(4)]
        standing, head = levels[foot() - 1], first - CAPITAL * ENLARGED * TIMES
        pen.no_stroke()
        pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
        for line, level in enumerate(levels, 1):
            pen.fill(RED if level == standing else GREY)
            pen.rect(left - 14, level, right - left + 14, 1 if level == standing else 0.5)
            pen.text(f"{line}", left - 32, level + 4)
        pen.fill(RED)
        pen.rect(left - 14, head, right - left + 14, 1)
        pen.push()
        pen.translate(left, first)
        pen.scale(TIMES)
        pen.fill(INK)
        pen.text(setting(), 0, 0)
        pen.pop()
        upright(pen, right + 14, head, first, f"{CAPITAL * ENLARGED:.1f}", INK)
        for above, below in zip(levels, levels[1:foot()]):
            upright(pen, right + 14, above, below, f"{LEAD:.1f}", INK)
        upright(pen, right + 66, standing - tall() * TIMES, standing, f"{tall():.1f}", RED)

    def said():
        return f"initial_letter={lines():g}" if lines() == foot() else f'initial_letter="{lines():g} {foot()}"' if lines() == 2.5 else f'initial_letter="{lines():.2f} {foot()}"'

    def summed():
        return [("lines under the first", f"{lines() - 1:.1f} \u00d7 {LEAD}", f"{(lines() - 1) * LEAD:.2f}"),
                ("and one capital", f"{CAPITAL:.4f} \u00d7 {ENLARGED}", f"{CAPITAL * ENLARGED:.2f}"),
                ("so it is tall", "", f"{tall():.2f}"),
                ("and its type is", f"{tall():.2f} / {CAPITAL:.4f}", f"{tall() / CAPITAL:.1f}")]
    return kit.section(
        "How large the letter is",
        kit.columns(
            kit.figure(kit.well(draw, height=first + 3 * LEAD * TIMES + 36, padding=0), code=computed(said),
                       caption="The foot is on a baseline, and the head comes up to the height of the first line\u2019s capitals. Neither is where the size of the type would put it."),
            box(kit.numeral(computed(lambda: f"{tall() / CAPITAL:.0f}"), "px", minor=True, font_size=120, caption="The size of the letter\u2019s type"),
                kit.table(computed(summed), marked=2), gap=18),
            spans=(8, 4)),
        index=7, note=f"{ENLARGED} on {LEAD} px, drawn {TIMES:g} times as large")
