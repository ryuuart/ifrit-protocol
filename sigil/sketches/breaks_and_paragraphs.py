"""Where lines break, what is left of white space, and how a paragraph starts, ends, reads and fills its measure.

Each setting stands in a tinted room as wide as its lines may be, under the
call that set it: words broken anywhere or nowhere, and what holds a hyphen
back; one source set by each value of white_space; two ways to read one
sentence; the indents; stops for a tab, with what stands at them and what
leads to them; lines kept to a grid; and a justified column before and after its
letters may give.

EDIT THESE FIRST
  NARROW — how wide the rooms of the first panels are. Narrower, and more of their words are broken.
  STEP — the grid the lines of the last panel but one keep to, and the rules drawn under them.
  LIMITS — how far a justified line goes with its spaces, the room between its letters and their width.
"""

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, span, text
from sigil.text import TabStop, hyphenate

PAPER, INK, FAINT, MARK, ROOM = "#f6f4ef", "#1d1b19", "#615c54", "#c74d33", "#e9e4d8"
SERIF = "'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif"
SANS = "'Helvetica Neue', Inter, Helvetica, Arial, sans-serif"
MONO = "'SF Mono', Menlo, 'Courier New', monospace"
MINCHO = "'Hiragino Mincho ProN', 'Hiragino Mincho Pro', serif"
HEBREW = "'Times New Roman', 'Arial Hebrew', serif"
MEASURE, GAP = 560, 14
NARROW = 129
STEP = 22
LIMITS = dict(word_spacing=(0.75, 1.3), letter_spacing=(-0.015, 0.035), horizontal_scale=(0.97, 1.03))

STYLESHEET = [
    kit.stylesheet(kit.DARK, plain=True),
    rule(":root", font_family="system-ui", font_variation_settings="'opsz' 17"),
    rule(".stage", padding=(44, 64, 24, 48)),
    rule(".header", gap=8),
    rule(".paper", background=PAPER, color=INK, padding=22, gap=20, line_height="normal", font_variation_settings="",
         width=MEASURE + 44),
    rule(".rule", height=1, background=FAINT),
    rule(".figure", gap=10, align_items="flex-start"),
    rule(".label", font_family=SANS, font_size=15, letter_spacing=0.6, color=MARK),
    rule(".code", font_family=SANS, font_size=12.5, color=FAINT, width=MEASURE, margin_bottom=2),
    rule(".shown", font_family=SERIF, font_size=15, lang="en"),
]
CALL = [rule(".figure", gap=6), rule(".label", font_family=SANS, font_size=10.5, font_weight=400, letter_spacing=0, color=FAINT)]


def share(columns: int) -> float:
    return (MEASURE - GAP * (columns - 1)) / columns


def shown(call: str, *words, columns: int = 4, **declared):
    """A text in a tinted room a share of the measure wide, over the call that set it."""
    return kit.figure(box(text(*words, classes="shown", **declared), background=ROOM, width="100%"),
                      label=call, stylesheet=CALL, width=share(columns))


def panel(label: str, code: str, *rows):
    return kit.figure([row(each, gap=GAP, align_items="flex-start") for each in rows], label=label, code=code)


def words_broken():
    mixed, long = "A 東京 station 日本語 and also unhurriedly", "Unquestionableness, or the lack of it"
    faces = dict(font_family=f"{SERIF}, {MINCHO}", lang="ja")
    return panel(
        "WHERE A WORD BREAKS", "word_break is for every word, overflow_wrap for one that no line has room for.",
        [shown('word_break="normal"', mixed, **faces), shown('"break-all"', mixed, word_break="break-all", **faces),
         shown('"keep-all"', mixed, word_break="keep-all", **faces),
         shown('text_wrap_mode="nowrap"\ntext_overflow="ellipsis"', mixed, text_wrap_mode="nowrap",
               text_overflow="ellipsis", **faces)],
        [shown('overflow_wrap="anywhere"', long, font_size=19, overflow_wrap="anywhere"),
         shown('"break-word" of a span', "It has ", span("unquestionableness", overflow_wrap="break-word", color=MARK),
               font_size=19),
         shown('"normal"', long, font_size=19)])


def words_hyphenated():
    words = hyphenate("Typographers disagree about consecutive hyphenated lines, particularly in narrow newspaper columns")

    def column(call: str, **declared):
        return shown(call, words, columns=5, font_size=12.5, **declared)

    return panel(
        "WHAT HOLDS A HYPHEN BACK", "The text has a soft hyphen wherever its language breaks a word.",
        [column("as the text\nhas them"), column('hyphenate_limit_\nchars="9 4 4"', hyphenate_limit_chars="9 4 4"),
         column("hyphenate_limit_\nlines=1", hyphenate_limit_lines=1),
         column('hyphenate_limit_\nzone="60%"', hyphenate_limit_zone="60%"),
         column('hyphenate_\ncharacter="~"', hyphenate_character="~")])


def spaces():
    source = "Two  roads\n  part  in\n  a  fir wood"
    return panel(
        "WHITE SPACE", 'One source of three lines: "Two··roads↵··part··in↵··a··fir·wood".',
        [shown(f'white_space="{value}"', source, columns=3, white_space=value) for value in ("normal", "pre", "nowrap")],
        [shown(f'"{value}"', source, columns=3, white_space=value) for value in ("pre-wrap", "pre-line", "break-spaces")])


def tabs():
    code = "if lit:\n\tburn()\n\twait\t# a beat"
    contents = "Prologue\t1\nThe first of the roads\t9\nA yellow wood\t114"
    figures = "Ink\t12.5\t3\nPaper\t8.25\t140\nThread\t104\t12"
    width = share(2)
    return panel(
        "TABS", "tab_size sets a row of stops. tab_stops are places of your own, each with its alignment.",
        [shown(call, code, columns=3, font_family=MONO, font_size=12.5, tab_size=size)
         for call, size in (("tab_size=2", 2), ("tab_size=4", 4), ('tab_size="3em"', "3em"))],
        [shown('TabStop(273, "right", ".")', contents, columns=2, tab_stops=[TabStop(width, "right", ".")]),
         shown('TabStop(120, "decimal"), TabStop(273, "right", "·")', figures, columns=2,
               tab_stops=[TabStop(120, "decimal"), TabStop(width, "right", "\u00b7")])])


def indents():
    words = "The first line of a text opens it.\nA second paragraph opens again, and runs on a little."
    bullets = "–\tStand the dash at the edge of the room.\n–\tHang the words of each point beside it."
    return panel(
        "INDENTS", "text_indent is of the first line of the text, as CSS has it, until it says each-line.",
        [shown('text_indent="1.5em"', words, columns=3, text_indent="1.5em"),
         shown('"1.5em each-line"', words, columns=3, text_indent="1.5em each-line"),
         shown('"1.5em hanging"', words, columns=3, text_indent="1.5em hanging")],
        [shown('"16px hanging each-line", tab_stops=[16]', bullets, columns=2, text_indent="16px hanging each-line",
               tab_stops=[16]),
         shown('last_line_indent="4em"', "The closing line of a paragraph steps in to say that it closes.", columns=2,
               last_line_indent="4em")])


def directions():
    sentence = "Sigil 2 \u05d4\u05d5\u05d0 \u05de\u05e0\u05d5\u05e2."
    return panel(
        "WHICH WAY IT READS", "Unstated, the first letter says. It moves the edge a line starts at and the marks between words.",
        [shown("unstated", sentence, columns=3, font_family=HEBREW, font_size=19),
         shown('direction="rtl"', sentence, columns=3, font_family=HEBREW, font_size=19, direction="rtl"),
         shown('direction="ltr"', "\u05e9\u05dc\u05d5\u05dd, Sigil!", columns=3, font_family=HEBREW, font_size=19,
               direction="ltr")])


def steps():
    def on_grid(call: str, *words, **declared):
        rules = (box(position="absolute", left=0, right=0, top=STEP * line - 1, height=1, background="rgb(199 77 51 / 30%)")
                 for line in range(1, 6))
        return kit.figure(box(rules, text(*words, classes="shown", line_height=1.2, **declared), position="relative",
                              background=ROOM, width="100%", height=5 * STEP),
                          label=call, stylesheet=CALL, width=share(3))

    words = (span("Larger", font_size=25), " type opens its line and puts those under it out of step.")
    return panel(
        "LINES ON A GRID", f"line_height_step has each line as high as whole steps of {STEP}, so that columns stay level.",
        [on_grid("unstated", *words), on_grid(f"line_height_step={STEP}", *words, line_height_step=STEP),
         on_grid(f"line_height_step={STEP}", "A column of plain type beside it has its lines on the same rules.",
                 line_height_step=STEP)])


def justified():
    words = ("A justified line has more room than its words, or a little less. The spaces give first, then the room "
             "between the letters, and the letters last of all.")

    def column(call: str, **declared):
        return shown(call, words, columns=3, text_align="justify", font_size=14.5, **declared)

    return panel(
        "JUSTIFYING WITHIN LIMITS", "justification_limits: the least and the most of each thing that gives, as ratios.",
        [column("unstated: the spaces alone"), column("justification_limits=LIMITS", justification_limits=LIMITS),
         column('…, text_wrap="pretty"', justification_limits=LIMITS, text_wrap="pretty")])


def paper(first, *panels):
    """Panels one under another on one sheet of paper, ruled apart."""
    return box(first, ((box(classes="rule"), each) for each in panels), classes="paper")


@sketch(size=(1360, 1210))
class BreaksAndParagraphs:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            row(paper(words_broken(), words_hyphenated(), spaces(), directions()),
                paper(indents(), tabs(), steps(), justified()), gap=40, align_items="flex-start"),
            title="Breaks and paragraphs",
            subtitle="CSS's words for where a line ends and starts, and typesetting's where CSS has none"))

    def draw(self):
        return self.tree
