"""What is set beside a text and before it: readings and glosses, marks of stress, and letters several lines tall.

Each setting stands in a tinted room under the call that set it: a reading over
each character and one over a whole word, the side they are on, how the
narrower of the two is spread and what a wide one leans over; the marks CSS
names and one it does not; both of them beside columns; where a layout says it
has put them; and initials by where they stand and by how the lines beside
them go by their shape. The last line is in a font read from its file, which no
machine need have installed.

EDIT THESE FIRST
  RED — the colour of readings and marks that have one of their own.
  LINES — how many lines tall the initials are.
  AIR — the room kept after an initial besides its face's own.
  STORY — the text they open. The first letter is the initial: A, L and V show their shapes most.
"""

from pathlib import Path

from sigil import kit, sketch
from sigil.elements import Tree, box, canvas, row, rule, ruby, span, text
from sigil.text import layout, register_font

PAPER, INK, FAINT, RED, ROOM = "#f6f4ef", "#1d1b19", "#615c54", "#c74d33", "#e9e4d8"
SERIF = "'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif"
SANS = "'Helvetica Neue', Inter, Helvetica, Arial, sans-serif"
MINCHO = "'Hiragino Mincho ProN', 'Hiragino Mincho Pro', 'Yu Mincho', serif"
MEASURE, GAP = 560, 14
LINES = 3
AIR = 3
STORY = ("As the last boat came in the lamps were lit along the quay, one after another, and the whole of the "
         "harbour stood double in the water.")
OWN = Path(__file__).parents[1] / "assets" / "fonts" / "Variable.ttf"

STYLESHEET = [
    kit.stylesheet(kit.DARK, plain=True),
    rule(":root", font_family="system-ui", font_variation_settings="'opsz' 17"),
    rule(".stage", padding=(44, 64, 24, 48)),
    rule(".header", gap=8),
    rule(".paper", background=PAPER, color=INK, padding=22, gap=20, line_height="normal", font_variation_settings="",
         width=MEASURE + 44),
    rule(".rule", height=1, background=FAINT),
    rule(".figure", gap=10, align_items="flex-start"),
    rule(".label", font_family=SANS, font_size=15, letter_spacing=0.6, color=RED),
    rule(".code", font_family=SANS, font_size=12.5, color=FAINT, width=MEASURE, margin_bottom=2),
    rule(".japanese", font_family=MINCHO, font_size=25, lang="ja"),
    rule(".story", font_family=SERIF, font_size=14.5, line_height=1.3, lang="en"),
]
CALL = [rule(".figure", gap=6), rule(".label", font_family=SANS, font_size=10.5, font_weight=400, letter_spacing=0, color=FAINT)]


def share(columns: int) -> float:
    return (MEASURE - GAP * (columns - 1)) / columns


def room(call: str, content, columns: int, **declared):
    """Something in a tinted room a share of the measure wide, over the call that set it."""
    return kit.figure(box(content, background=ROOM, width="100%", **{"padding": (8, 10), **declared}),
                      label=call, stylesheet=CALL, width=share(columns))


def japanese(call: str, *words, columns: int = 4, **declared):
    return room(call, text(*words, classes="japanese", **declared), columns)


def story(call: str, initial, columns: int = 3, face: dict = {}, **declared):
    return room(call, text(span(STORY[0], initial_letter=initial, letter_spacing=AIR, **face), STORY[1:], classes="story", **declared),
                columns, padding=(8, 8))


def panel(label: str, code: str, *rows):
    return kit.figure([row(each, gap=GAP, align_items="flex-end") for each in rows], label=label, code=code)


def readings():
    each = [ruby(character, reading) for character, reading in (("紫", "むらさき"), ("陽", "よう"), ("花", "か"))]
    return panel(
        "A READING BESIDE ITS BASE", 'text(ruby("東京", "とうきょう"), …): half the size of its base, which it opens where it is wider.',
        [japanese("one for each character", *each, "が", columns=3),
         japanese("one for the word", ruby("紫陽花", "あじさい"), "が", columns=3),
         japanese("one that says what it means", ruby("紫陽花", "hydrangea", font_family=SERIF, font_style="italic",
                                                      font_size="0.56em", color=RED), "が", columns=3)])


def positions():
    word = lambda **own: (ruby("東京", "とうきょう", **own), "駅")
    return panel(
        "WHICH SIDE", "ruby_position of the text, of an element round it or of one ruby. Unasked, a second one goes under.",
        [japanese('"over"', *word(), ruby_position="over"), japanese('"under"', *word(), ruby_position="under"),
         japanese('"alternate", a ruby in a ruby', ruby(ruby("東京", "とうきょう"), "Tokyo", font_family=SERIF, color=RED),
                  "駅"),
         japanese('"over", both', ruby(ruby("東京", "とうきょう"), "Tokyo", font_family=SERIF, color=RED), "駅",
                  ruby_position="over")])


def spread():
    aligned = [japanese(f'ruby_align="{value}"', ruby("国語辞典", "じてん"), ruby_align=value)
               for value in ("space-around", "space-between", "center", "start")]
    leaning = [japanese(f'ruby_overhang="{value}"', "この", ruby("志", "こころざし"), " を", columns=3, ruby_overhang=value)
               for value in ("auto", "spaces", "none")]
    return panel("THE NARROWER IN THE ROOM OF THE WIDER", "ruby_align spreads it, and ruby_overhang is what a wide one leans over.",
                 aligned, leaning)


def marks():
    word = "見逃す"
    named = [japanese(f'"{value}"', word, columns=5, text_emphasis=f"{value} {RED}")
             for value in ("dot", "circle", "double-circle", "triangle", "sesame")]
    others = [japanese('"open"', word, columns=5, text_emphasis=f"open {RED}"),
              japanese('"open triangle"', word, columns=5, text_emphasis=f"open triangle {RED}"),
              japanese("\"'×'\"", word, columns=5, text_emphasis=f"'×' {RED}"),
              japanese('position="under"', word, columns=5, text_emphasis="dot", text_emphasis_position="under"),
              japanese("of a span", "を", span("逃", text_emphasis=f"sesame {RED}"), "す", columns=5)]
    return panel("MARKS OF STRESS", f'text_emphasis="dot {RED}": a mark beside each character, and the colour of it.', named, others)


def columns():
    words = (ruby("東京", "とうきょう"), "の", span("夜", text_emphasis=f"sesame {RED}"),
             span("明かり", text_emphasis=f"sesame {RED}"), "を", ruby("見", "み"), "る。")

    def column(call: str, **declared):
        return room(call, text(*words, classes="japanese", writing_mode="vertical-rl", height=150, line_height=1.5,
                               **declared), 3)

    return panel(
        "BESIDE COLUMNS", "Over a line is at the right of a column, under it at the left, unless a mark is told which.",
        [column("unstated"), column('ruby_position="under"', ruby_position="under"),
         column('text_emphasis_position="over left"', text_emphasis_position="over left")])


def places():
    marked = layout("東京の夜を見る", font_family=MINCHO, font_size=34, lang="ja",
                    ruby=[(0, 2, "とうきょう"), (5, 6, "み", dict(ruby_position="under"))],
                    spans=[(3, 4, dict(text_emphasis=f"dot {RED}"))])

    def outlined(graphics):
        graphics.fill(INK)
        graphics.text(marked, 0, marked.lines[0].baseline)
        graphics.no_fill()
        graphics.stroke(RED)
        graphics.stroke_width(1)
        for note in marked.annotations:
            graphics.rect(note.x, note.y, note.width, note.height)

    said = "\n".join(f"{note.start}–{note.end}   {note.x:.0f}, {note.y:.0f}   {note.width:.0f} × {note.height:.0f}"
                     for note in marked.annotations)
    return panel(
        "WHERE THEY STAND", "layout.annotations: the characters each is beside and the room it takes, outlined at the left.",
        [room("graphics.text(layout), and a box for each", canvas(outlined, width=marked.width, height=marked.height), 2),
         room("start–end   x, y   width × height", text(said, font_family=SANS, font_size=13, line_height=1.5), 2)])


def initials():
    return panel(
        "INITIAL LETTERS", f"span({STORY[0]!r}, initial_letter={LINES}): so many lines tall, on the last of them, on another or on the first.",
        [story(f"initial_letter={LINES}", LINES), story(f'"{LINES} {LINES - 1}"', f"{LINES} {LINES - 1}"),
         story(f'"{LINES} raise"', f"{LINES} raise")])


def shapes():
    return panel(
        "BY THE SHAPE OF THE LETTER", "initial_letter_wrap, of the text: which of the lines beside it start where the letter ends.",
        [story(f'"{value}"', LINES, face=dict(font_family="Georgia, serif", color=RED), initial_letter_wrap=value)
         for value in ("none", "first", "all")])


def carried():
    family, = register_font(OWN, family="Carried Along")
    return panel(
        "A FONT FROM ITS FILE", 'register_font(path, family="Carried Along"): then a font_family like any other.',
        [room(f"font_weight={weight}", text("signal", font_family=f"'{family}'", font_size=22, font_weight=weight), 3)
         for weight in (100, 500, 900)])


def paper(first, *panels):
    """Panels one under another on one sheet of paper, ruled apart."""
    return box(first, ((box(classes="rule"), each) for each in panels), classes="paper")


@sketch(size=(1360, 1240))
class NotesAndInitials:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            row(paper(readings(), positions(), spread(), marks(), places()),
                paper(columns(), initials(), shapes(), carried()), gap=40, align_items="flex-start"),
            title="Notes and initials",
            subtitle="Ruby, emphasis marks and initial letters by CSS's words, and a font a sketch brings along"))

    def draw(self):
        return self.tree
