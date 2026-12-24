"""How a paragraph holds together: seven controls over a block of text, each shown by the type it arranges.

Leading four ways, over the grid the fourth lands on; the room between
blocks, which is the larger of what the two ask for; the four indents;
justification that spends past its word gaps, and a line of one word; a
table on tab stops; where a frame deeper than its lines seats them; and the
same controls turned upright, where a line's pitch is a column's width.

EDIT THESE FIRST
  GRID — the rhythm the grid specimen lands on, and the rules drawn under it.
  MEASURE — how wide the panels are set. Narrower, and the justified lines have more to spend.
  PAPER, INK — what the panels are printed on, and in.
"""

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, text
from sigil.text import hyphenate, layout

GRID = 21
MEASURE = 360
HALF, THIRD = 0.48 * MEASURE, 0.31 * MEASURE

PAPER, INK, FAINT = "#f6f4ef", "#1d1b19", "#615c54"
MARK, RULE = "#c74d33", "rgb(199 77 51 / 28%)"

SERIF = "'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif"
SANS = "'Helvetica Neue', Inter, Helvetica, Arial, sans-serif"
MONO = "'SF Mono', Menlo, 'Courier New', monospace"
NATURAL = 1.365  # the line the serif asks for, in ems

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="system-ui", font_variation_settings="'opsz' 17"),
    rule(".stage", padding=(48, 48, 24)),
    rule(".header", gap=8),
    rule(".title", font_variation_settings="'opsz' 20"),
    rule(".paper", background=PAPER, color=INK, padding=10, gap=16, line_height="normal", font_variation_settings=""),
    rule(".rule", height=1, background=FAINT),
    rule(".figure", gap=9, align_items="flex-start"),
    rule(".label", font_family=SANS, font_size=17, letter_spacing=0.6, color=MARK),
    rule(".code", font_family=SANS, font_size=12.5, color=FAINT, width=MEASURE, margin_bottom=4),
    rule(".body", font_family=SERIF, font_size=15, lang="en-US"),
    rule(".figures", font_family=MONO, font_size=13.5),
]
# A specimen inside a panel: the call that set it, close over the setting.
CALL = [rule(".figure", gap=5), rule(".label", font_size=11, letter_spacing=0, color=FAINT)]


def specimen(call: str, *body, width: float):
    return kit.figure(body, label=call, width=width, stylesheet=CALL)


def leading():
    words = ("A block sets its own pitch. Extra leading opens above the line, "
             "keeping each baseline on its rhythm.")
    size = 13.5
    natural = NATURAL * size

    def pitched(call: str, pitch: float, *behind):
        lines = text(words, classes="body", font_size=size, line_margin=(pitch - natural, 0))
        return specimen(call, box(behind, lines, position="relative", width=HALF), width=HALF)

    rules = (box(position="absolute", left=0, right=0, top=GRID * line - 1, height=1, background=RULE)
             for line in range(1, 5))
    return kit.figure(
        kit.comparison(
            pitched("line_height = normal", natural),
            pitched("line_margin to 1.7 lines", 1.7 * natural),
            pitched("line_margin to 22px", 22),
            pitched(f"line_margin to a {GRID}px grid", GRID, *rules),
            grid_auto_flow="row", grid_template_columns="1fr 1fr", gap=(14, 18), width=MEASURE),
        label="LEADING",
        code="face · multiple · absolute · grid. The rules under the fourth are the grid it lands on.")


def spacing():
    # Margins that meet in a block come to the larger of the two.
    return kit.figure(
        box(text("after 26, before 10 — the gap under this block is twenty-six.", margin=(14, 0, 26)),
            text("after 6, before 24 — and the gap under THIS one is twenty-four.", margin=(10, 0, 6)),
            text("The block above claimed six and the one below claimed twenty-four, so twenty-four stands.",
                 margin=(24, 0, 0)),
            classes="body", display="block", width=MEASURE),
        label="SPACING",
        code="Between blocks, the larger of margin_bottom and margin_top wins: 26, then 24.")


def indents():
    closing = "A last-line indent pulls the closing line in, and it is the fit that decides which line that is."
    last = layout(closing, font_family=SERIF, font_size=15, width=MEASURE).lines[-1].start
    return kit.figure(
        box(text("A first-line indent moves the opening of the block and nothing else, which is the oldest way "
                 "to mark a paragraph.", text_indent=22),
            text("A hanging indent is the same field negative against a start indent, so the first line comes out "
                 "to the margin and the rest stay in.", text_indent="22px hanging"),
            text("Indenting both ends narrows the measure without moving the block, which is how a quotation "
                 "stands apart from the text around it.", margin=(0, 20)),
            box(text(closing[:last]), text(closing[last:], margin_left=40)),
            classes="body", gap=10, width=MEASURE),
        label="INDENTS",
        code="Start and end affect every line. First-line and last-line values adjust only those lines.")


def spent(words: str, width: float, size: float, letters: float, scale: float):
    """Text justified in three passes, each on what the one before could not spend.

    A word gap opens by up to half of itself, then the letters by up to
    ``letters`` ems, then the glyphs widen by up to ``scale``; what is left
    after all three goes back to the gaps.
    """
    setting = layout(words, font_family=SERIF, font_size=size, width=width, text_wrap="pretty")
    half_space = (layout("n n", font_family=SERIF, font_size=size).width
                  - layout("nn", font_family=SERIF, font_size=size).width) / 2
    lines = []
    for line in setting.lines:
        shown = words[line.start:line.end].rstrip()
        shown = shown.replace("\u00ad", "") + "-" * shown.endswith("\u00ad")
        gaps, room = shown.count(" "), 0 if line is setting.lines[-1] else width - line.width
        gap = min(room / gaps, half_space) if gaps else 0
        room -= gap * gaps
        letter = min(room / (len(shown) - 1), letters * size)
        room -= letter * (len(shown) - 1)
        # The scale widens the line as the first two passes have opened it.
        wider = min(room / (width - room), scale)
        room -= wider * (width - room)
        lines.append(text(shown, position="absolute", top=line.top, width=2 * width, letter_spacing=letter,
                          word_spacing=gap + (room / gaps / (1 + wider) if gaps else 0),
                          scale_x=1 + wider, transform_origin="left top"))
    return box(lines, classes="body", font_size=size, position="relative", height=setting.height)


def justified():
    passage = hyphenate("Justification spends in three passes, each on what the one before it could not: the word gaps "
                        "first, then the space between the letters, then a horizontal scale on the letters themselves.")
    size, alone = 13, "Alone."
    opened = (HALF - layout(alone, font_family=SERIF, font_size=size).width) / (len(alone) - 1)

    return kit.figure(
        row(specimen("gaps alone", text(passage, classes="body", font_size=size, width=THIRD, text_align="justify",
                                        text_wrap="pretty"), width=THIRD),
            specimen("+ letter spacing", spent(passage, THIRD, size, letters=0.06, scale=0), width=THIRD),
            specimen("+ glyph scale", spent(passage, THIRD, size, letters=0.06, scale=0.04), width=THIRD), gap=14),
        row(specimen("one word · text_align = start", text(alone, classes="body", font_size=size), width=HALF),
            specimen("one word · letter_spacing",
                     text(alone, classes="body", font_size=size, letter_spacing=opened, width=2 * HALF), width=HALF),
            gap=18, margin_top=7),
        label="JUSTIFIED",
        code="Word gaps, letter spacing, then glyph scale. Each pass takes only what the previous one cannot fit; "
             "a lone word can spend only letter spacing.")


def tabbed(line: str, stops):
    """A line whose cells stand on tab stops, each ``(position, align, leader)``."""
    def width(words: str) -> float:
        return layout(words, font_family=MONO, font_size=13.5).width if words else 0

    first, *cells = line.split("\t")
    set_cells, end = [text(first)], width(first)
    for cell, (stop, align, leader) in zip(cells, stops):
        wide = width(cell)
        before = {"start": 0, "center": wide / 2, "end": wide, ".": width(cell.partition(".")[0])}[align]
        led = leader * int((stop - before - end) / width(leader)) if leader else ""
        set_cells.append(text(led + cell, position="absolute", left=stop - before - width(led)))
        end = stop - before + wide
    return box(set_cells, position="relative")


def tabs():
    stops = ((110, "start", ""), (240, "center", ""), (360, ".", ""), (470, "end", " ."))
    return kit.figure(
        box((tabbed(line, stops) for line in (
            "folio\tquire\tcatch\t14.5\tI",
            "leaf\tgathering\tsignature\t9.25\tII",
            "recto\tsheet\tvolume\t128.75\tIII",
            "verso\tfold\tcodex\t3.5\tIV")), classes="figures", width=520),
        label="TABS",
        code="one stop each: start, centre, a decimal point, and an end with a leader set across the gap it opened.")


def seating():
    words, width, depth = "One passage, one measure; only where its lines sit changes.", 116, 104
    type_ = dict(font_family=SERIF, font_size=12.5)
    lines = [words[line.start:line.end] for line in layout(words, width=width, **type_).lines]

    def seated(call: str, *body, **declared):
        edges = (box(position="absolute", left=0, right=0, height=1, background=MARK, top=0),
                 box(position="absolute", left=0, right=0, height=1, background=FAINT, bottom=0))
        return specimen(call, box(edges, body, position="relative", height=depth, width=width, **type_, **declared),
                        width=width)

    return kit.figure(
        row(seated("ascent", text(words)),
            seated("cap height", text(words, text_box_trim="trim-start", text_box_edge="cap alphabetic")),
            seated("leave the room", text(words)),
            seated("spend the room", *map(text, lines), justify_content="space-between"), gap=14),
        label="SEATING",
        code="A frame deeper than its lines: the first baseline under the top, then the spare depth left below or "
             "spent between them.")


def columns():
    def block(words: str, leading: float, **declared):
        return text(words, writing_mode="vertical-rl", height=250, line_height=NATURAL,
                    line_margin=(f"{(leading - 1) * NATURAL}em", 0), **declared)

    return kit.figure(
        row(block("縦組み", 1.35),
            block("行の間隔は段落ごとに決まり、縦に組めばそれが列の幅になる。", 1.05, text_indent=26),
            classes="body", flex_direction="row-reverse", gap=18, width=210),
        label="COLUMNS",
        code="Turn the flow upright: pitch becomes column width, indents run downward, and block spacing crosses "
             "the page.")


def paper(first, *panels):
    """Panels one under another on one sheet of paper, ruled apart."""
    return box(first, ((box(classes="rule"), panel) for panel in panels), classes="paper")


@sketch(size=(1060, 1370), capture_at=0.4)
class ParagraphSheet:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            row(paper(leading(), spacing(), indents()),
                paper(justified(), tabs(), seating(), columns()), gap=40, align_items="flex-start"),
            title="How a paragraph holds together",
            subtitle="Seven block controls, shown through the type they arrange",
            footer="Blocks inherit alignment, justification, hyphenation and tab stops until they state their own "
                   "values."))

    def draw(self):
        return self.tree
