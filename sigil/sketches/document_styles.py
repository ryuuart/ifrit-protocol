"""One article in two voices: a stylesheet of its own restyles each column, and the words are written once.

article() names the parts of the text by class and says nothing of how
they look. Each well is given the stylesheet of one voice, a book face on warm
paper or an interface face on cool paper, and every part in it is set by
that. One phrase states its own ink and one note its own class, and both
keep them in either voice.

EDIT THESE FIRST
  article() — the content of both columns.
  voice() — what a voice sets: the face, the sizes and the inks.
"""

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, span, text

# The frame round the two columns, in the wide cut of the interface face that small sizes are read in.
FRAME = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="system-ui", font_variation_settings="'opsz' 17"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
]


def leaded(natural: float) -> dict:
    """Lines 1.4 times as tall as a face asks for, ``natural`` ems, with the room that adds all above the words."""
    return {"line_height": 1.4 * natural, "translate_y": f"{0.2 * natural}em"}


MONO = {"font_family": "Menlo, Consolas, monospace", "font_size": 10, **leaded(1.164)}


def article():
    return box(
        text("FIELD NOTES / 01", classes="eyebrow"),
        text("The shape of a page", classes="h1"),
        text("A few familiar elements give a thought its structure, before a design gives it a voice.", classes="lead"),
        box(classes="rule"),
        text("A paragraph is one shaped passage. ", span("This phrase keeps its own ink", color="#8c4561"),
             ", while the surrounding words follow the document. Changing the sheet changes its voice without "
             "rebuilding the content."),
        text("Room for a thought", classes="h2"),
        box(text("A useful default should leave the author room to make a different page."),
            text("A margin note, carried with its passage.", classes="caption"), classes="quote"),
        box((row(text("•", classes="marker"), text(words, classes="item"), align_items="baseline") for words in (
            "Headings name the structure.",
            "Paragraphs share the document's voice.",
            "Lists keep each marker with its text.")), classes="list"),
        text("This note wears the author class “accent”.", classes="caption accent"),
        text("One content tree. Two independent sheets.", classes="footer"),
        classes="article",
    )


def voice(family: str, natural: float, title: float, ink: str, muted: str, accent: str):
    """The stylesheet of one voice: its face, the line it asks for in ems, the size of its title and its three inks."""
    return [
        rule(".article", font_family=family, font_size=17, color=ink),
        rule("text", **leaded(natural)),
        rule(".article, .quote", gap=12),
        rule(".h1", font_size=title, color=accent),
        rule(".h2", font_size=22),
        rule(".lead", font_size=19, color=muted),
        rule(".eyebrow", **MONO, letter_spacing=1.1, color=accent),
        rule(".caption", font_size=13, color=muted),
        rule(".footer", **MONO, color=muted, margin_top=0),
        rule(".rule", border_top="1px solid", opacity=0.25),
        rule(".quote", padding=(0, "1em"), color=accent),
        rule(".list", gap=7),
        rule(".marker", width="1.5em", flex_shrink=0),
        rule(".item", flex_grow=1, flex_basis=0),
        rule(".accent", color=accent),
    ]


EDITORIAL = voice("'Iowan Old Style', Georgia, serif", 1.365, 32, "#352f29", "#776858", "#9e4c31")
TECHNICAL = voice("'Helvetica Neue', Arial, sans-serif", 1.193, 30, "#22333c", "#647984", "#246579")


def column(label: str, setting: str, paper: str, stylesheet: list):
    return kit.figure(kit.well(article(), height=768, padding=28, background=paper, stylesheet=stylesheet), label=label,
                      code=setting)


@sketch(size=(1100, 1010), capture_at=0.05)
class DocumentStyles:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=FRAME)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                column("01 / EDITORIAL", "Book face · warm paper", "#f3ebdd", EDITORIAL),
                column("02 / TECHNICAL", "Interface face · cool paper", "#e8eff0", TECHNICAL),
                gap=18,
            ),
            title="One document, two voices",
            subtitle="The same article uses headings, paragraphs, a quotation and a list. "
                     "Each column supplies a different role sheet.",
            footer="Role defaults → document stylesheet → author class → explicit font or inline style.",
            ruled=True,
        ))
        return self.tree
